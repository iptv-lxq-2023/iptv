# -*- coding: utf-8 -*-
"""IPTV_LXQ 自动拉取 / 归一化 / 测速优选 / 排序输出。"""
import datetime
import json
import os
import re
from collections import defaultdict

from normalize import channel_sort_key, is_phoenix, is_sd, normalize_entries
from sources import collect
from speedtest import probe_all

BASE = os.path.dirname(os.path.abspath(__file__))


def group_title(channel):
    if channel.startswith("CCTV"):
        return "央视频道"
    # 所有“凤凰...”频道及香港卫视均归入卫视频道
    if is_phoenix(channel) or "卫视" in channel:
        return "卫视频道"
    return "其他频道"


def entry_sort_key(e):
    """直播源四(kakaxi-1, priority=0)全在前，其余三源合并在后；组内按速度降序。"""
    return (int(e.get("priority", 1)), -e["speed_mbps"], e["elapsed"], e.get("source", ""))


def write_outputs(groups, cfg, stats):
    m3u_path = os.path.join(BASE, cfg["output"]["m3u"])
    txt_path = os.path.join(BASE, cfg["output"]["txt"])
    channels = sorted(groups.keys(), key=channel_sort_key)
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime("%Y-%m-%d %H:%M:%S CST")
    total = sum(len(v) for v in groups.values())

    with open(m3u_path, "w", encoding="utf-8", newline="\n") as fm, \
         open(txt_path, "w", encoding="utf-8", newline="\n") as ft:
        fm.write("#EXTM3U\n")
        fm.write(f"# Generated-Time: {now}\n")
        fm.write(f"# Channel-Count: {len(channels)}\n")
        fm.write(f"# Stream-Count: {total}\n")
        fm.write(f"# Filter: timeout>{cfg['speedtest']['timeout_sec']}s, min<{cfg['speedtest']['min_speed_mbps']}Mbps, SD excluded\n")
        fm.write("# Source-Priority: kakaxi-1 > (Supprise, Kimentanm, shocklele); speed desc within group\n")
        for ch in channels:
            # 输出前再次强制：kakaxi-1 在前，其余三源在后；组内按速度降序
            for e in sorted(groups[ch], key=entry_sort_key):
                url = e["final_url"]
                spd = f"{e['speed_mbps']:.3f}Mbps"
                lat = f"{e['elapsed']:.3f}s"
                fm.write(f'#EXTINF:-1 tvg-name="{ch}" group-title="{group_title(ch)}" '
                         f'x-speed="{spd}" x-latency="{lat}" x-source="{e["source"]}",{ch}\n')
                fm.write(url + "\n")
                ft.write(f"{ch},{url}\n")

    print(f"输出完成: {m3u_path} ({len(channels)} 频道 / {total} 条)")
    print(f"输出完成: {txt_path}")
    stats["channels"] = len(channels)
    stats["streams"] = total
    with open(os.path.join(BASE, "last_report.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)


def main():
    with open(os.path.join(BASE, "config.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    stats = {"generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat()}

    # 1. 四上游多镜像拉取 + Kimentanm 展开
    candidates = collect(cfg)
    stats["candidates"] = len(candidates)

    # 2. 频道名归一 + 剔除全部标清
    norm = normalize_entries(candidates, exclude_sd=cfg["speedtest"].get("exclude_sd", True))
    stats["after_normalize"] = len(norm)
    for ch, e in norm:
        e["canon"] = ch

    # 3. 逐条并发测速、验活，剔除超时/失效/低速
    good = probe_all([e for _, e in norm], cfg["speedtest"])
    # 二次防标清：跳转后的最终地址若落到 /sd/ 等标清路径，同样剔除
    if cfg["speedtest"].get("exclude_sd", True):
        good = [e for e in good if not is_sd("", e["final_url"])]
    stats["after_speedtest"] = len(good)

    # 4. 按最终播放地址去重（优先 kakaxi-1，再按速度降序），按频道分组
    good.sort(key=entry_sort_key)
    seen = set()
    groups = defaultdict(list)
    for e in good:
        u = e["final_url"]
        if u in seen or not e.get("canon"):
            continue
        seen.add(u)
        groups[e["canon"]].append(e)

    write_outputs(groups, cfg, stats)


if __name__ == "__main__":
    main()
