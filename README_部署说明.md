# IPTV_LXQ 自动更新部署包

目标仓库：`https://github.com/iptv-lxq-2023/iptv`（默认分支 `main`）

## 一、压缩包解压后的上传路径

把 zip 解压到任意空目录，按下列对应关系上传到仓库：

| 本地文件 | 仓库路径 |
|---|---|
| `config.json` | 根目录 `config.json` |
| `requirements.txt` | 根目录 `requirements.txt` |
| `sources.py` | 根目录 `sources.py` |
| `normalize.py` | 根目录 `normalize.py` |
| `speedtest.py` | 根目录 `speedtest.py` |
| `main.py` | 根目录 `main.py` |
| `.github/workflows/update.yml` | `.github/workflows/update.yml` |
| `IPTV_LXQ.m3u` | 根目录 `IPTV_LXQ.m3u` |
| `IPTV_lxq.txt` | 根目录 `IPTV_lxq.txt` |
| `README_部署说明.md` | 根目录（可选，可不上传） |

## 二、网页上传步骤

1. 打开 `https://github.com/iptv-lxq-2023/iptv`。
2. `Add file` → `Upload files`，把根目录 8 个文件上传（可全选拖入）。
3. 新建路径：点击 `Add file` → `Create new file`，文件名填 `.github/workflows/update.yml`，把压缩包里该文件的内容粘贴进去，点 `Commit new file`。
4. `Settings` → `Actions` → `General` → 底部 `Workflow permissions` 选 **Read and write permissions**，勾选 `Allow GitHub Actions to create and approve pull requests`（可选），点 `Save`。
5. `Actions` 标签 → 左侧选 `Auto Update IPTV_LXQ` → 右侧 `Run workflow` → `Run workflow`，手动跑一次。约 3–8 分钟后应看到 `IPTV_LXQ.m3u` 与 `IPTV_lxq.txt` 被 bot 提交更新。
6. 之后自动按 cron `0 */6 * * *`（UTC，即北京时间 08/14/20/02 点）每 6 小时运行一次。

## 三、订阅地址

- M3U：`https://raw.githubusercontent.com/iptv-lxq-2023/iptv/main/IPTV_LXQ.m3u`
- TXT：`https://raw.githubusercontent.com/iptv-lxq-2023/iptv/main/IPTV_lxq.txt`
- 国内加速前缀：`https://gh-proxy.org/` 或 `https://gh-proxy.com/` 或 `https://ghproxy.net/` 拼在 `https://raw.githubusercontent.com/...` 前。

## 四、可调参数（config.json）

| 字段 | 默认 | 说明 |
|---|---|---|
| `speedtest.timeout_sec` | `5.0` | 单条地址总耗时上限（秒），超过即剔除 |
| `speedtest.min_speed_mbps` | `0.5` | 最低实测吞吐（Mbps），低于即剔除 |
| `speedtest.sample_bytes` | `262144` | 每个流最多采样 256 KB |
| `speedtest.max_workers` | `48` | 并发测速线程数 |
| `speedtest.exclude_sd` | `true` | 剔除所有标清频道/地址 |
| `sources[].urls` | 见文件 | 每路上游及镜像，竞速取最快可用的一份 |

## 五、重要说明

GitHub Actions Runner 位于海外，测速结果反映海外访问速度，与国内宽带实际体验可能存在差异。若需「国内实际最快」，把同一套文件上传到国内 NAS / 软路由 / VPS 定时运行 `python main.py` 即可。
