# -*- coding: utf-8 -*-
"""并发验活与测速：总耗时 >5s、失效、超时、低带宽、非视频内容一律剔除。

对 HLS 主清单/媒体清单会继续请求首个分片，按「请求开始 -> 拿到首段媒体数据」
的总耗时与实测吞吐评估，避免把只有几 KB 的 m3u8 索引误判为低速。
"""
import concurrent.futures
import re
import time
from urllib.parse import urljoin

import requests

from sources import UA_DEFAULT


def _headers(entry):
    h = {"User-Agent": entry.get("ua") or UA_DEFAULT, "Accept": "*/*"}
    ref = entry.get("referer") or ""
    if ref and ref.startswith("http"):
        h["Referer"] = ref
    return h


def _read_sample(resp, limit, deadline):
    buf = bytearray()
    try:
        for chunk in resp.iter_content(chunk_size=8192):
            if not chunk:
                continue
            buf.extend(chunk)
            if len(buf) >= limit or time.monotonic() >= deadline:
                break
    except Exception:
        pass
    return bytes(buf)


def _valid_media(head):
    if not head:
        return False, "empty"
    low = head[:512].lstrip(b"\xef\xbb\xbf \r\n").lower()
    if low.startswith(b"#extm3u"):
        text = head.decode("utf-8", errors="replace")
        if "#EXT-X-STREAM-INF" in text:
            return True, "master"
        if b"#extinf" in low or b".ts" in low or b".m4s" in low or b"#ext-x-" in low:
            return True, "hls"
        return False, "hls-invalid"
    if low.startswith(b"flv"):
        return True, "flv"
    if len(head) > 188 and head[0] == 0x47 and head[188] == 0x47:
        return True, "ts"
    if head[0] == 0x47 and len(head) >= 564 and head[376] == 0x47:
        return True, "ts"
    if low.lstrip().startswith((b"<!doctype", b"<html", b"<head", b"{", b"<?xml")):
        return False, "error-page"
    return False, "unknown"


def _next_url(text, base, master):
    """从 HLS 清单里挑下一个要请求的地址：最高码率子清单 / 首个媒体分片。"""
    if master:
        variants, bw = [], 0
        for line in text.splitlines():
            if line.startswith("#EXT-X-STREAM-INF"):
                m = re.search(r"BANDWIDTH=(\d+)", line)
                bw = int(m.group(1)) if m else 0
            elif line.strip() and not line.startswith("#"):
                variants.append((bw, urljoin(base, line.strip())))
        variants.sort(reverse=True)
        return variants[0][1] if variants else None

    m = re.search(r'(?im)^#EXT-X-MAP:.*URI="([^"]+)"', text)
    if m:
        return urljoin(base, m.group(1).strip())
    for line in text.splitlines():
        s = line.strip()
        if s and not s.startswith("#"):
            return urljoin(base, s)
    return None


def probe(entry, cfg):
    timeout = float(cfg["timeout_sec"])
    connect_timeout = float(cfg.get("connect_timeout_sec", 2.0))
    sample_bytes = int(cfg.get("sample_bytes", 262144))
    min_mbps = float(cfg.get("min_speed_mbps", 0.5))
    max_redirects = int(cfg.get("max_redirects", 5))

    t0 = time.monotonic()
    deadline = t0 + timeout
    url = entry["url"]
    playlist_url = ""
    total_bytes = 0
    kind = ""
    try:
        for _ in range(max_redirects + 2):
            left = deadline - time.monotonic()
            if left <= 0.05:
                return None, "TIMEOUT"
            r = requests.get(
                url, headers=_headers(entry), stream=True,
                allow_redirects=False, timeout=(min(connect_timeout, left), max(0.2, left)),
            )
            if r.status_code in (301, 302, 303, 307, 308):
                loc = r.headers.get("Location", "").strip()
                r.close()
                if not loc:
                    return None, "BAD_REDIRECT"
                url = urljoin(url, loc)
                continue
            if r.status_code != 200:
                r.close()
                return None, f"HTTP_{r.status_code}"
            buf = _read_sample(r, sample_bytes, deadline)
            r.close()
            total_bytes += len(buf)
            ok, kind = _valid_media(buf)
            if not ok:
                return None, kind
            if kind in ("master", "hls"):
                playlist_url = url  # 输出播放地址始终是 m3u8 清单，而非单个分片
                nxt = _next_url(buf.decode("utf-8", errors="replace"), url, kind == "master")
                if not nxt:
                    return None, "NO_MEDIA_URL"
                url = nxt
                continue
            break
        else:
            return None, "TOO_MANY_STEPS"
    except requests.Timeout:
        return None, "TIMEOUT"
    except Exception as e:
        return None, type(e).__name__

    elapsed = time.monotonic() - t0
    if elapsed > timeout or elapsed <= 0:
        return None, "TIMEOUT"
    mb_s = (total_bytes * 8) / elapsed / 1_000_000.0
    if mb_s < min_mbps:
        return None, f"SLOW_{mb_s:.2f}M"

    out = dict(entry)
    out.update({
        "final_url": playlist_url or url,
        "elapsed": round(elapsed, 3),
        "speed_mbps": round(mb_s, 3),
        "bytes": total_bytes,
        "kind": kind,
    })
    return out, "OK"


def probe_all(entries, cfg):
    workers = int(cfg.get("max_workers", 48))
    ok, stats = [], {}
    total = len(entries)
    print(f"开始并发测速: {total} 条 | 超时 {cfg['timeout_sec']}s | 最低 {cfg['min_speed_mbps']} Mbps | 并发 {workers}", flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(probe, e, cfg): e for e in entries}
        for i, fut in enumerate(concurrent.futures.as_completed(futs), 1):
            res, status = fut.result()
            key = status.split("_")[0]
            stats[key] = stats.get(key, 0) + 1
            if res:
                ok.append(res)
            if i % 300 == 0 or i == total:
                print(f"  进度 {i}/{total} | 通过 {len(ok)}", flush=True)
    print("测速结果:", stats, flush=True)
    # 同一频道内按速度排序：吞吐高者在前，同吞吐取延迟低者
    ok.sort(key=lambda x: (-x["speed_mbps"], x["elapsed"]))
    return ok
