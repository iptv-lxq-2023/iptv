# IPTV_LXQ 自动更新部署包（v2 · 四上游版）

目标仓库：`https://github.com/iptv-lxq-2023/iptv`（默认分支 `main`）

## 一、压缩包解压后的上传路径

 zip 解压到任意空目录，按下列对应关系上传到仓库（**同名文件直接覆盖，不要删除原有的 `IPTV_LXQ.m3u` / `IPTV_lxq.txt`**）：

| 本地文件 | 仓库路径 | 操作 |
|---|---|---|
| `config.json` | 根目录 `config.json` | 覆盖 |
| `requirements.txt` | 根目录 `requirements.txt` | 保持不变，可不传 |
| `sources.py` | 根目录 `sources.py` | 覆盖 |
| `normalize.py` | 根目录 `normalize.py` | 覆盖 |
| `speedtest.py` | 根目录 `speedtest.py` | 保持不变，可不传 |
| `main.py` | 根目录 `main.py` | 覆盖 |
| `.github/workflows/update.yml` | `.github/workflows/update.yml` | 覆盖 |
| `README_部署说明.md` | 根目录（可选，可不上传） | 可选覆盖 |
| `修改说明.md` | **仅本地参考，不必上传** | — |

`IPTV_LXQ.m3u` 与 `IPTV_lxq.txt`（注意第二个是小写 `xq`）由 workflow 首次运行自动生成并提交，无需预传、无需删除。

## 二、网页上传步骤

1. 打开 `https://github.com/iptv-lxq-2023/iptv`。
2. 逐个点开根目录的 `config.json`、`sources.py`、`normalize.py`、`main.py` → 右上角铅笔图标（Edit）→ 全选粘贴 zip 中对应文件内容 → `Commit changes`（保持 `Commit directly to the main branch`）。
   或 `Add file` → `Upload files` → 拖入上述文件，同名文件确认覆盖。
3. 点开 `.github` → `workflows` → `update.yml` → 铅笔图标 → 粘贴 zip 中 `.github/workflows/update.yml` 内容 → `Commit changes`。**不要删除该文件**，否则定时任务失效。
4. `Settings` → `Actions` → `General` → `Workflow permissions` 选 **Read and write permissions** → `Save`（此前已设置可跳过）。
5. `Actions` 标签 → 左侧选 `Auto Update IPTV_LXQ` → 右侧 `Run workflow` → `Run workflow`，手动跑一次。约 3–8 分钟后应看到 `IPTV_LXQ.m3u` 与 `IPTV_lxq.txt` 被 `github-actions[bot]` 提交更新。
6. 之后自动按 cron `18 */6 * * *`（UTC，即北京时间 **08:18 / 14:18 / 20:18 / 02:18**）每 6 小时运行一次，非整点错开 GitHub 高负载时段。

## 三、订阅地址

- M3U：`https://raw.githubusercontent.com/iptv-lxq-2023/iptv/main/IPTV_LXQ.m3u`
- TXT：`https://raw.githubusercontent.com/iptv-lxq-2023/iptv/main/IPTV_lxq.txt`
- 国内加速前缀：`https://gh-proxy.org/` 或 `https://gh-proxy.com/` 或 `https://ghproxy.net/` 拼在 `https://raw.githubusercontent.com/...` 前。
- `raw.githubusercontent.com` 有约 5 分钟缓存，刚更新后看不到新内容可加 `?t=随机数`。

## 四、四上游与排序规则（v2）

| 源 | 名称 | 优先级 | 处理方式 |
|---|---|---|---|
| 直播源一 | `Supprise` | 1 | TXT 直解析，6 个镜像竞速 |
| 直播源二 | `Kimentanm` | 1 | M3U，5 入口竞速 + 按 `http-user-agent`/`http-referer` 展开 302 得真实直链，绝不输出 `live.php?id=` |
| 直播源三 | `shocklele` | 1 | M3U，7 个镜像竞速 |
| 直播源四 | `kakaxi-1` | **0（最高）** | TXT，7 个镜像竞速，自动剔除 `$线路备注` 与 `Disclaimer.mp4` |

- 频道名归一：`CCTV-1`→`CCTV1`，`CCTV16`/`CCTV16-4K`→`CCTV16`，`CCTV5+` 保留，`CCTV1-4K`/`CCTV1-8K`/`北京卫视-4K`/`CCTV4K` 独立；全部标清剔除。
- 凤凰映射：`凤凰中文...`/`凤凰卫视中文..`→`凤凰卫视中文台`；`凤凰资讯...`/`凤凰...资讯`→`凤凰卫视资讯台`；`凤凰香港...`→`凤凰卫视香港台`；`香港卫视...`→`香港卫视`；其余 `凤凰...` 保留原名，全部归入「卫视频道」。
- 频道顺序：央视频道（`CCTV1`–`CCTV5` → `CCTV5+` → `CCTV6`–`CCTV17` → `CCTV4K` → `CCTV8K` → 央视衍生）→ 卫视频道（凤凰四连块 `凤凰卫视中文台`/`凤凰卫视资讯台`/`凤凰卫视香港台`/`香港卫视` 紧挨置顶 → 其余凤凰 → 其他卫视）→ 其他频道。
- 同频道地址顺序：`kakaxi-1` 全部地址按速度降序排最前；`Supprise`+`Kimentanm`+`shocklele` 三源合并按速度降序排后。每条实测值写入 `x-speed` / `x-latency`。

## 五、可调参数（config.json）

| 字段 | 默认 | 说明 |
|---|---|---|
| `speedtest.timeout_sec` | `5.0` | 单条地址总耗时上限（秒），超过即剔除 |
| `speedtest.min_speed_mbps` | `0.5` | 最低实测吞吐（Mbps），低于即剔除 |
| `speedtest.sample_bytes` | `262144` | 每个流最多采样 256 KB |
| `speedtest.max_workers` | `48` | 并发测速线程数（Actions 海外 Runner 实测 2.5–5 分钟） |
| `speedtest.exclude_sd` | `true` | 剔除所有标清频道/地址 |
| `sources[].priority` | `0` / `1` | `kakaxi-1=0` 排最前；其余三源 `=1` 合并排后 |
| `sources[].urls` | 见文件 | 每路上游及镜像，竞速取最快通过内容校验的一份 |

## 六、重要说明

GitHub Actions Runner 位于海外，测速结果反映海外访问速度，与国内宽带实际体验可能存在差异。若需「国内实际最快」，把同一套文件上传到国内 NAS / 软路由 / VPS 定时运行 `python main.py` 即可。Kimentanm 展开出的央视/咪咕直链带一次性签名（约 1–4.7 小时失效），超时/失效链由测速自动剔除。
