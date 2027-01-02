# 📡 IPTV_LXQ

本项目自动汇总互联网公开的 IPTV 节目源，借助 GitHub Actions 逐条验活测速、剔除标清与失效链接，按频道归一并排序后生成 `IPTV_LXQ.m3u` 与 `IPTV_lxq.txt`，**每 6 小时自动更新一次**。

检测由 GitHub Actions 海外节点执行，测速结果不代表国内宽带实际体验。

---

## ⏱️ 最近更新时间

<!-- Last Run Time --> 待首次自动运行写入（工作流提交信息中亦含北京时间）

## 🔗 订阅地址

**M3U**

<!-- Generated File Link M3U -->
```text
https://raw.githubusercontent.com/iptv-lxq-2023/iptv/main/IPTV_LXQ.m3u
```

**TXT**

<!-- Generated File Link TXT -->
```text
https://raw.githubusercontent.com/iptv-lxq-2023/iptv/main/IPTV_lxq.txt
```

**jsDelivr CDN 镜像**（`raw.githubusercontent.com` 访问不畅时可用，更新可能有几分钟延迟）

```text
https://cdn.jsdelivr.net/gh/iptv-lxq-2023/iptv@main/IPTV_LXQ.m3u
```

```text
https://cdn.jsdelivr.net/gh/iptv-lxq-2023/iptv@main/IPTV_lxq.txt
```

**国内代理加速**：

可将 `https://gh-proxy.org/`、`https://gh-proxy.com/`、`https://ghproxy.net/` 拼在官方 raw 地址前，例如：

```text
https://ghproxy.net/https://raw.githubusercontent.com/iptv-lxq-2023/iptv/main/IPTV_LXQ.m3u
```

`raw.githubusercontent.com` 有约 5 分钟缓存，刚更新后看不到新内容可在地址末尾加 `?t=随机数`。点击代码框右上角复制按钮即可复制。

## 📡 节目源

当前使用的上游节目源（定义在 `config.json` 的 `sources`，列出官方 raw 地址；实际运行时自动补齐镜像并竞速下载）：

| 顺序 | 上游 | 官方 raw 地址 | 优先级 |
|---|---|---|---|
| 1 | [Supprise0901/TVBox_live](https://github.com/Supprise0901/TVBox_live) | `https://raw.githubusercontent.com/Supprise0901/TVBox_live/main/live.txt` | 1 |
| 2 | [Kimentanm/aptv](https://github.com/Kimentanm/aptv) | `https://raw.githubusercontent.com/Kimentanm/aptv/master/m3u/iptv.m3u` | 1 |
| 3 | [shocklele/Collect-IPTV](https://github.com/shocklele/Collect-IPTV) | `https://raw.githubusercontent.com/shocklele/Collect-IPTV/main/best_sorted.m3u` | 1 |
| 4 | [kakaxi-1/IPTV](https://github.com/kakaxi-1/IPTV) | `https://raw.githubusercontent.com/kakaxi-1/IPTV/main/iptv.txt` | **0（最高）** |

- 同频道排序：`kakaxi-1` 按实测速度降序排最前；其余三源合并后按速度降序排后。
- 频道名统一归一，全部标清剔除；单条地址超过 5 秒或吞吐低于 0.5 Mbps 一律剔除。
- `Kimentanm` 中转地址按 APTV 属性展开 302 得真实直链，绝不输出 `live.php?id=`；带一次性签名的央视/咪咕链接过期后会被自动过滤。
- 脚本只采集 `http://` / `https://` 地址，纯 `rtp://` 组播或仅运营商内网可用的源不会产出频道。
- 下载失败或返回非 200 的镜像会被跳过，不影响其余镜像；可在 Actions 日志中查看实际命中地址。

## 🛠️ 维护说明

- **手动更新**：仓库 **Actions → Auto Update IPTV_LXQ → Run workflow**。约 3–8 分钟后应看到 `IPTV_LXQ.m3u` 与 `IPTV_lxq.txt` 被 `github-actions[bot]` 提交更新。
- **写权限**：如自动提交报 403，到 **Settings → Actions → General → Workflow permissions** 选择 **Read and write permissions** 并保存。`[设置一次即可，之后可跳过]`

- **修改 / 增减节目源和镜像代理地址**：编辑根目录 `config.json`。

  **修改镜像代理前缀**（`mirror_prefixes` 对全部节目源同时生效，代码会自动为每个官方 raw 地址补齐镜像与 jsDelivr 备选）：

  ```json
  "mirror_prefixes": [
    "https://gh-proxy.org/",
    "https://gh-proxy.com/",
    "https://ghproxy.net/"
  ],
  ```

  前缀须以 `/` 结尾；某代理失效时直接替换该行即可，无需改 Python 代码。

  **修改 / 增减节目源**（改 `sources` 数组；通常每源只保留一条官方 raw 地址，镜像由代码按照前述 mirror_prefixes 自动补齐，同时增加 jsDelivr 备用地址）： 

  ```json
  "sources": [
    {
      "name": "Supprise",
      "type": "txt",
      "priority": 1,
      "urls": [
        "https://cdn.jsdelivr.net/gh/Supprise0901/TVBox_live@main/live.txt",
        "https://raw.githubusercontent.com/Supprise0901/TVBox_live/main/live.txt"
      ]
    }
  ]
  ```

  | 字段 | 必填 | 说明 |
  |---|---|---|
  | `name` | 是 | 仅用于日志和 `x-source` 标注，任意取名 |
  | `type` | 是 | `txt` 或 `m3u` 或 `aptv` （txt地址格式为`频道名,URL`; m3u格式为`#EXTINF` ; `aptv` 需额外加 `"expand": true`**填错会被内容校验拒绝**（"not m3u" / "not csv"） |
  | `urls` | 是 | 至少一个；GitHub raw 地址会自动按 `mirror_prefixes` 补齐镜像 + jsDelivr |
  | `priority` | 否 | 默认 `1`。 数字越小越靠前：`kakaxi-1` 为 `0`，其余三源为 `1` |
  | `expand` | 否 | 仅 APTV 中转链需要（`"expand": true`），普通直链不要加 |

  **增删**：直接增删掉对应 `{ ... }` 对象即可，注意 JSON 数组最后一个对象后不能留逗号， 且不要删到空数组 。
            每个源是一个完整 JSON 对象，放在 `"sources": [ ... ]` 内：
  
     - 增减源后同步更新上方[节目源](#-节目源)表格。

  **四个必须知道的边界**

  **1、任一源全部镜像拉取失败 → 整轮中止**。sources.py:73 的 fetch_fastest() 全部失败会抛 RuntimeError，不会跳过该源。新增源务必写对地址、配足镜像；不确定可用性时先本地验证。

  **2、非 GitHub raw 地址不自动补镜像**。`sources.py`的 auto_mirrors() 函数只匹配含 githubusercontent.com 的 URL；其他地址原样使用，需自己填可直连的地址。

  **3、只有一处静态文字不同步**：main.py:44 写出的 M3U 头注释 # Source-Priority: kakaxi-1 > (Supprise, Kimentanm, shocklele); speed desc within group 是固定字符串，增删源后这行文字仍显示旧源名。纯注释，不影响排序和输出，按「零改动」原则未动。

  最终同频道的各个节目源地址，优先级与排序逻辑不变：先 priority 升序（kakaxi-1 等 priority=0 置顶），同组内按 -speed_mbps → elapsed 排，最后按 final_url 去重、剔标清、5s / 0.5Mbps 门限全部照旧

- **调整更新时间间隔**：编辑 `.github/workflows/update.yml` 的 `schedule`：

  ```yaml
  on:
    schedule:
      - cron: '18 */6 * * *'    # 每 6 小时（UTC 18 分）；可改为 '18 */3 * * *' 每 3 小时更新一次
  ```

  - cron 使用 **UTC**，且**分与 `*/N` 之间必须有空格**；`'18 */6 * * *'` 对应北京时间 **08:18 / 14:18 / 20:18 / 02:18**，改 `'18 */3 * * *'` 即每 3 小时一次。
  - 分钟数取非整点（如 `18`）可避开整点高负载漏跑。
  - 保留 `permissions: contents: write`，否则无法自动提交产物。

---

## 📢 免责声明

本项目仅用于个人学习与技术研究，汇总互联网公开链接并做可用性检测，不生产、存储或转发任何视听内容，不对链接内容的合法性、准确性与可用性负责。直播源数据均来自网络，代码全部由AI完成，所有内容版权归原权利人所有。使用者须遵守所在地区法律法规，不得用于商业传播或其他违规用途。因使用本项目产生的任何法律责任或纠纷乃至所有后果均由使用者自行承担，与项目作者无关；**请认真阅读本条款，使用本项目意味着默认同意并遵守上述全部内容**。如涉及侵权，可通过 Issue 反馈移除。

## 🙏 致谢

- 节目源：见上方[节目源](#-节目源)列出的各上游项目
