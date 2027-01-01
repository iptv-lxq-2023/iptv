# -*- coding: utf-8 -*-
"""频道名归一与标清剔除。

规则：
- CCTV-1 / CCTV1综合 / cctv1[HD] -> CCTV1
- CCTV-5+ / CCTV5+体育赛事 -> CCTV5+
- CCTV16 / CCTV-16 -> CCTV16-4K
- CCTV-1 4K / CCTV1-4K -> CCTV1-4K（独立，不与 CCTV1 合并）
- 北京卫视4K / 北京卫视-4K超高清 -> 北京卫视-4K
- CCTV4K / CCTV8K 为独立超高清频道名，保留 CCTV4K / CCTV8K
- 所有标清（SD / 480p 及以下 / 标清字样 / URL 标清路径）剔除
"""
import re

# 名称里的标清特征（HD 为 720p 及以上，予以保留）
_SD_NAME_RE = re.compile(
    r"标清|普清|低清|流畅|(?<![A-Za-z])SD(?![A-Za-z])|"
    r"(?<![0-9])(?:240|270|360|480|576|600)p?i?(?![0-9])",
    re.I,
)
# URL 路径里的标清特征（只看 ? 之前，避免误伤参数）
_SD_URL_RE = re.compile(
    r"(?:^|[/_\-. ])(?:sd|240p|270p|360p|480p|480i|576p|576i|600p|标清)(?:$|[/_\-. ])",
    re.I,
)
_UHD_8K_RE = re.compile(r"8\s*K|8K超高清|超高清8K", re.I)
_UHD_4K_RE = re.compile(r"4\s*K|超高清|UHD", re.I)
_HD_NOISE_RE = re.compile(
    r"\[[^\]]*\]|\([^)]*\)|【[^】]*】|（[^）]*）|"
    r"(?<![A-Za-z0-9])(?:HD|HDTV|FHD|1080P|720P|1080I|IPV4|IPV6|SD)(?![A-Za-z0-9])|"
    r"蓝光|高清|超清|主频|备频|线路|直播|高清频道",
    re.I,
)
_EMOJI_PREFIX = re.compile(r"^[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D\s|｜·•]+")
_TAIL_NOISE = re.compile(r"[\s\-_|｜]+$")


def is_sd(name, url):
    if _SD_NAME_RE.search(name or ""):
        return True
    path = (url or "").split("?", 1)[0]
    return bool(_SD_URL_RE.search(path))


def _strip_quality(s):
    s = re.sub(r"#genre#", "", s, flags=re.I)
    s = _EMOJI_PREFIX.sub("", s)
    s = _HD_NOISE_RE.sub("", s)
    s = re.sub(r"\s+", " ", s).strip()
    return _TAIL_NOISE.sub("", s).strip()


def normalize_name(raw, url=""):
    """返回规范频道名；无法识别时返回空串。"""
    s = re.sub(r"#genre#", "", raw or "", flags=re.I)
    s = _EMOJI_PREFIX.sub("", s).strip()
    if not s or s.startswith("#"):
        return ""

    # 独立 4K/8K 频道，不是 CCTV4/CCTV8 的 4K 版
    if re.fullmatch(r"CCTV[\s\-_]*[48]\s*K", s, re.I):
        return "CCTV4K" if "4" in s else "CCTV8K"

    # 先提取超高清标签
    tag = ""
    if _UHD_8K_RE.search(s):
        tag = "-8K"
    elif _UHD_4K_RE.search(s):
        tag = "-4K"
    base = _UHD_8K_RE.sub("", s)
    base = _UHD_4K_RE.sub("", base)
    base = _strip_quality(base)
    if not base:
        return ""

    # CCTV 数字频道归一（含 CCTV5+、CCTV1综合 等）
    m = re.match(r"^CCTV[\s\-_]*(\d{1,2})(\+?)[\s\-_]*(.*)$", base, re.I)
    if m:
        num, plus, rest = m.group(1), m.group(2), m.group(3).strip()
        # 地区分频保留：CCTV4欧洲 / CCTV4美洲
        region = re.match(r"^(欧洲|美洲|亚洲)", rest)
        core = f"CCTV{num}{plus}"
        if region:
            core += region.group(1)
        # CCTV16 本身是 4K 超高清频道
        if num == "16" and not plus and not region and not tag:
            tag = "-4K"
        return core + tag

    # 普通频道：清理后缀词，保留主体名称
    base = re.sub(r"[\s\-_]+(?:高清|HD|1080P|720P|标清|SD)$", "", base, flags=re.I)
    base = _TAIL_NOISE.sub("", base).strip()
    if not base:
        return ""
    return base + tag


def normalize_entries(entries, exclude_sd=True):
    """返回 [(规范频道名, entry), ...]，已剔除标清与空名。"""
    out, dropped_sd, dropped_name = [], 0, 0
    for e in entries:
        name = e["name"]
        url = e["url"]
        if exclude_sd and is_sd(name, url):
            dropped_sd += 1
            continue
        canon = normalize_name(name, url)
        if not canon:
            dropped_name += 1
            continue
        out.append((canon, e))
    print(f"归一化: {len(entries)} -> {len(out)} 条 | 剔除标清 {dropped_sd}，无效名 {dropped_name}", flush=True)
    return out


def channel_sort_key(name):
    """CCTV 数字自然序 -> 4K/8K -> 卫视 -> 其他。"""
    m = re.match(r"^(CCTV)(\d{1,2})(\+?)(?:-4K|-8K)?(.*)$", name)
    if m:
        num = int(m.group(2))
        plus = 1 if m.group(3) else 0
        uhd = 1 if name.endswith("-4K") else (2 if name.endswith("-8K") else 0)
        return (0, num, plus, uhd, name)
    if name.endswith("-4K") or name.endswith("-8K"):
        return (1, 0, 0, 0, name)
    if "卫视" in name:
        return (2, 0, 0, 0, name)
    return (3, 0, 0, 0, name)
