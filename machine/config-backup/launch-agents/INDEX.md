# LaunchAgents 索引

生成日期：2026-12-23；共 23 个文件（含 `.disabled` 与 `.bak`，均只做快照，**恢复脚本不会执行 launchctl**）。

| 文件 | Label | 调度 | 用途 |
|---|---|---|---|
| [plists/com.chief.dsh-plugin-doctor.plist](plists/com.chief.dsh-plugin-doctor.plist) | `com.chief.dsh-plugin-doctor` | 每 300 秒 | DSH 插件自愈医生（每 5 分钟） |
| [plists/com.google.GoogleUpdater.wake.plist](plists/com.google.GoogleUpdater.wake.plist) | `com.google.GoogleUpdater.wake` | 每 3600 秒 | Google 更新器唤醒（Google 软件自带） |
| [plists/com.google.keystone.agent.plist](plists/com.google.keystone.agent.plist) | `—` | 无调度触发器（空壳/仅占位） | Google Keystone 更新代理（空壳占位） |
| [plists/com.google.keystone.xpcservice.plist](plists/com.google.keystone.xpcservice.plist) | `—` | 无调度触发器（空壳/仅占位） | Google Keystone XPC 服务（空壳占位） |
| [plists/com.mossdock.mn-sync.plist](plists/com.mossdock.mn-sync.plist) | `com.mossdock.mn-sync` | RunAtLoad（登录/加载时）；KeepAlive（常驻） | MarginNote ↔ 学习站同步 watcher |
| [plists/com.mossdock.strmsync.plist](plists/com.mossdock.strmsync.plist) | `com.mossdock.strmsync` | 每天 04:17、每天 16:17 | NAS strm 同步（docker 一次性任务） |
| [plists/com.mossdock.study-outline-sync.plist](plists/com.mossdock.study-outline-sync.plist) | `com.mossdock.study-outline-sync` | RunAtLoad（登录/加载时）；KeepAlive（常驻） | 学习站目录/大纲同步 watcher |
| [plists/com.shimily.115-desktop.plist](plists/com.shimily.115-desktop.plist) | `com.shimily.115-desktop` | RunAtLoad（登录/加载时） | 115 桌面端自启 |
| [plists/com.shimily.115-desktop.plist.bak-122825](plists/com.shimily.115-desktop.plist.bak-122825) | `com.shimily.115-desktop` | 无调度触发器（空壳/仅占位） | 115 桌面端自启的旧备份（不生效） |
| [plists/io.github.clash-verge-rev.clash-verge-rev.plist](plists/io.github.clash-verge-rev.clash-verge-rev.plist) | `io.github.clash-verge-rev.clash-verge-rev` | RunAtLoad（登录/加载时） | Clash Verge 登录自启 |
| [plists/local.audiobookshelf.auto-import.plist](plists/local.audiobookshelf.auto-import.plist) | `local.audiobookshelf.auto-import` | RunAtLoad（登录/加载时）；每 300 秒 | Audiobookshelf 自动导入 |
| [plists/local.audiobookshelf.native-asr.plist](plists/local.audiobookshelf.native-asr.plist) | `local.audiobookshelf.native-asr` | RunAtLoad（登录/加载时）；KeepAlive（常驻） | Audiobookshelf 本地 ASR 服务 |
| [plists/local.audiobookshelf.nightly-batch.plist](plists/local.audiobookshelf.nightly-batch.plist) | `local.audiobookshelf.nightly-batch` | 每天 03:30 | Audiobookshelf 每晚批处理 |
| [plists/local.economist.audio.weekly.plist](plists/local.economist.audio.weekly.plist) | `local.economist.audio.weekly` | RunAtLoad（登录/加载时）；周六 09:30 | 经济学人周刊音频同步 |
| [plists/local.economist.learning.weekly.plist.disabled](plists/local.economist.learning.weekly.plist.disabled) | `local.economist.learning.weekly` | 每 259200 秒 | 经济学人学习（已禁用，不生效） |
| [plists/local.economist.magazine.fetch.plist](plists/local.economist.magazine.fetch.plist) | `local.economist.magazine.fetch` | 每天 09:15、每天 21:15 | 经济学人杂志抓取 |
| [plists/local.mossdock.guardian.plist](plists/local.mossdock.guardian.plist) | `local.mossdock.guardian` | RunAtLoad（登录/加载时）；每 120 秒 | mossdock 服务守护/自愈 |
| [plists/local.mossdock.ipv6-maintenance.plist](plists/local.mossdock.ipv6-maintenance.plist) | `local.mossdock.ipv6-maintenance` | RunAtLoad（登录/加载时）；每 900 秒 | IPv6 维护 |
| [plists/local.mossdock.ipv6-relay.plist](plists/local.mossdock.ipv6-relay.plist) | `local.mossdock.ipv6-relay` | RunAtLoad（登录/加载时）；KeepAlive（常驻） | IPv6 中继 |
| [plists/local.mossdock.playproxy.plist](plists/local.mossdock.playproxy.plist) | `local.mossdock.playproxy` | RunAtLoad（登录/加载时）；KeepAlive（常驻） | playproxy 代理（端口 11503） |
| [plists/local.natgeo.audio.weekly.plist](plists/local.natgeo.audio.weekly.plist) | `local.natgeo.audio.weekly` | 周三 07:30 | 国家地理周刊音频同步 |
| [plists/org.webcodex.webcodex-runner-501.plist](plists/org.webcodex.webcodex-runner-501.plist) | `org.webcodex.webcodex-runner-501` | RunAtLoad（登录/加载时）；KeepAlive（常驻） | WebCodex runner（登录常驻） |
| [plists/org.webcodex.webcodex.plist](plists/org.webcodex.webcodex.plist) | `org.webcodex.webcodex` | RunAtLoad（登录/加载时）；KeepAlive（常驻） | WebCodex server（登录常驻） |

提示：`*.disabled` 与 `*.bak-*` 是历史文件，原样保存，不加载。原机 plist 里的 `/Users/a997` 路径在恢复时会被重写为当前 `$HOME`。
