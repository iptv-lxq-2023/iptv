# -*- coding: utf-8 -*-
"""多镜像竞速拉取四路上游，并按 APTV 规则展开 Kimentanm 的真实直链。"""
import concurrent.futures
import re
import time
from urllib.parse import urljoin

import requests

UA_DEFAULT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"


def auto_mirrors(urls, prefixes):
    """为 raw.githubusercontent.com 地址自动补齐镜像与 jsDelivr 备选。"""
    out = list(urls)
    seen = set(out)
    for u in list(urls):
        m = re.search(r"githubusercontent\.com/([^/]+)/([^/]+)/(?:refs/heads/)?([^/]+)/(.+)$", u)
        if not m:
            continue
        owner, repo, branch, path = m.groups()
        # 去掉可能Already存在的镜像前缀后再拼
        raw = f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/{path}"
        cands = [prefix + raw for prefix in prefixes]
        cands.append(f"https://cdn.jsdelivr.net/gh/{owner}/{repo}@{branch}/{path}")
        for c in cands:
            if c not in seen:
                seen.add(c)
                out.append(c)
    return out


def _get_text(url, timeout, expect):
    try:
        r = requests.get(
            url,
            headers={"User-Agent": UA_DEFAULT, "Accept": "*/*"},
            timeout=timeout,
            allow_redirects=True,
        )
        if r.status_code != 200:
            return None, f"HTTP {r.status_code}"
        r.encoding = r.apparent_encoding or "utf-8"
        text = r.text
        if len(text) < 100:
            return None, "too short"
        if expect == "m3u":
            if "#EXTM3U" not in text[:500]:
                return None, "not m3u"
        else:
            if "#EXTM3U" in text[:100]:
                return None, "m3u not txt"
            if "," not in text[:2000]:
                return None, "not csv"
        return text, "ok"
    except Exception as e:
        return None, type(e).__name__


def fetch_fastest(urls, expect, timeout=20):
    """竞速拉取全部镜像，返回最先通过内容校验的那一份。"""
    errors = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(8, len(urls))) as ex:
        futs = {ex.submit(_get_text, u, timeout, expect): u for u in urls}
        for fut in concurrent.futures.as_completed(futs):
            u = futs[fut]
            text, err = fut.result()
            if text is not None:
                print(f"  [OK] {err} <- {u} ({len(text)} chars)", flush=True)
                ex.shutdown(wait=False, cancel_futures=True)
                return text, u
            errors.append(f"{err}: {u}")
    raise RuntimeError("全部镜像拉取失败: " + " | ".join(errors[:4]))


def _attrs_from_extinf(line):
    return dict(re.findall(r'([\w-]+)="([^"]*)"', line))


def parse_m3u(text, source):
    """解析 M3U，保留 http-user-agent / http-referer 等鉴权属性。"""
    entries = []
    name, tvg_name, attrs = "", "", {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#EXTINF"):
            attrs = _attrs_from_extinf(line)
            m = re.search(r",\s*(.+)$", line)
            name = m.group(1).strip() if m else attrs.get("tvg-name", "")
            tvg_name = attrs.get("tvg-name", name)
            continue
        if line.startswith("#"):
            continue
        url = line.split("$", 1)[0].strip()
        if not url.startswith(("http://", "https://")):
            continue
        ref = attrs.get("http-referer") or ""
        if not ref:
            hdr = attrs.get("http-header", "")
            m = re.search(r"(?i)referer\s*=\s*(\S+)", hdr)
            if m:
                ref = m.group(1).strip()
        entries.append({
            "name": name or tvg_name,
            "url": url,
            "ua": attrs.get("http-user-agent", ""),
            "referer": ref,
            "source": source,
            "attrs": attrs,
        })
        name, tvg_name, attrs = "", "", {}
    return entries


def parse_txt(text, source):
    """解析 TVBox 风格 TXT：频道名,URL；跳过 #genre# 分组行。"""
    entries = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "#genre#" in line:
            continue
        if "," not in line:
            continue
        name, url = line.split(",", 1)
        url = url.split("$", 1)[0].strip()  # 去掉 kakaxi-1 等源的 $线路备注 后缀
        if not url.startswith(("http://", "https://")):
            continue
        if "Disclaimer.mp4" in url:
            continue
        entries.append({
            "name": name.strip(),
            "url": url,
            "ua": "",
            "referer": "",
            "source": source,
            "attrs": {},
        })
    return entries


def _ws_expired(url):
    m = re.search(r"[?&]wsTime=([0-9a-fA-F]+)", url)
    if not m:
        return False
    v = m.group(1)
    try:
        ts = int(v, 16) if re.fullmatch(r"[0-9a-fA-F]+", v) and any(c in v.upper() for c in "ABCDEF") else int(v)
        return ts < int(time.time()) - 5
    except ValueError:
        return False


def _resolve_one(entry, timeout=10, max_redirects=5):
    """按 APTV 属性逐跳跟随 302，得到最终直链；失败则丢弃。"""
    ua = entry["ua"] or UA_DEFAULT
    ref = entry["referer"]
    url = entry["url"]
    seen = set()
    for _ in range(max_redirects + 1):
        if url in seen:
            return None
        seen.add(url)
        headers = {"User-Agent": ua}
        if ref and ref.startswith("http"):
            headers["Referer"] = ref
        try:
            r = requests.get(
                url, headers=headers, timeout=(3, timeout),
                allow_redirects=False, stream=True,
            )
        except Exception:
            return None
        if r.status_code in (301, 302, 303, 307, 308):
            loc = r.headers.get("Location", "").strip()
            r.close()
            if not loc:
                return None
            url = urljoin(url, loc)
            continue
        # 200：检查是否嵌套 master playlist
        try:
            chunk = next(r.iter_content(4096), b"")
        except Exception:
            r.close()
            return None
        text = chunk.decode("utf-8", errors="replace")
        if "#EXT-X-STREAM-INF" in text and "#EXTM3U" in text:
            body = text + r.content.decode("utf-8", errors="replace")
            r.close()
            variants = []
            lines = body.splitlines()
            bw = 0
            for line in lines:
                if line.startswith("#EXT-X-STREAM-INF"):
                    m = re.search(r"BANDWIDTH=(\d+)", line)
                    bw = int(m.group(1)) if m else 0
                elif line.strip() and not line.startswith("#"):
                    variants.append((bw, urljoin(url, line.strip())))
            if not variants:
                return None
            variants.sort(reverse=True)
            url = variants[0][1]
            continue
        r.close()
        if r.status_code != 200 or _ws_expired(url):
            return None
        out = dict(entry)
        out["url"] = url
        out["expanded"] = True
        return out
    return None


def expand_aptv(entries, timeout=10, max_workers=24):
    """展开 Kimentanm 中转地址；绝不把 live.php?id= 原样输出。"""
    ok = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as ex:
        for res in ex.map(lambda e: _resolve_one(e, timeout=timeout), entries):
            if res:
                ok.append(res)
    print(f"  [Kimentanm 展开] {len(entries)} -> {len(ok)} 条真实直链", flush=True)
    return ok


def collect(cfg):
    """拉取四路并按优先级合并候选池（kakaxi-1 优先，同优先级保留带 UA 的版本）。"""
    mirrors = cfg.get("mirror_prefixes", [])
    ordered = sorted(cfg["sources"], key=lambda s: int(s.get("priority", 1)))
    merged = {}
    for src in ordered:
        priority = int(src.get("priority", 1))
        urls = auto_mirrors(src["urls"], mirrors)
        expect = "m3u" if src["type"] in ("m3u", "aptv") else "txt"
        print(f"拉取上游 [{src['name']}] 共 {len(urls)} 个镜像...", flush=True)
        text, used = fetch_fastest(urls, expect, cfg.get("fetch_timeout_sec", 20))
        entries = parse_m3u(text, src["name"]) if expect == "m3u" else parse_txt(text, src["name"])
        print(f"  -> 解析 {len(entries)} 条", flush=True)
        if src.get("expand"):
            entries = expand_aptv(entries, timeout=10)
        for e in entries:
            e["priority"] = priority
            key = e["url"]
            prev = merged.get(key)
            # 低优先级（数字大）不得覆盖高优先级（数字小）；同优先级内优先保留带 UA 的版本
            if prev is None or (prev["priority"] == priority and not prev["ua"] and e["ua"]):
                merged[key] = e
    all_entries = list(merged.values())
    print(f"合并去重后候选池: {len(all_entries)} 条", flush=True)
    return all_entries
