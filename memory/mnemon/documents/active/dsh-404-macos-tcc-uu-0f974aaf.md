---
id: "0f974aaf-04c3-4c1c-b1eb-9e5692d68870"
title: "本机 DSH 插件市场 404 根因与 macOS TCC 权限核验（UU远程案例）"
description: "0.2.2-rc.3 宿主下插件市场 Discover 404 / 提示手动添加索引源的两条根因与修复步骤、验证清单、launchctl submit 陷阱；以及 macOS 15 TCC 授权核验方法（csreq 提取比对、系统库只读、UU远程 uuyc-cli 被控开关）。"
status: "active"
created_at: "2026-12-09T13:15:59.433Z"
updated_at: "2026-12-09T13:15:59.433Z"
content_hash: "886bbddd62bb8deb551535d33a6cbc65090cc8fedc7594f229b487da6c4bc242"
source_paths:
  []
session_ids:
  - "mnemon-review-v1-0deb3599-8ed4-4c08-bfaf-a41c91b94b93"
memory_body_ids:
  []
---

本机（macOS 15.8 / 用户 a997）两项一次性排查的结论沉淀，供后续同类问题复用。不含一次性凭据（设备 ID、临时验证码已略）。

## 一、DSH 插件市场 404 / “请手动添加索引源”

现象：宿主 0.2.2-rc.3，打开插件页 Discover 标签前端模块 404；Open Market 界面反复提示手动添加索引源。

两条独立根因，需同时修：

1. **版本错配（404 直接原因）**
   - 市场 bundle 实际装的是 `0.2.1-alpha.4`：npm 的 `latest` dist-tag 仍指向该旧版本，直接 `install @latest` 会拿到旧包。
   - 旧版与 0.2.2-rc.3 宿主使用的浏览器模块命名不一致，前端加载即 404。
   - 修复：三个子包统一到 `0.2.2-rc.3` —— `@deepseek-ai/dsh-experimental-plugin-market-bundle`、`@deepseek-ai/dsh-plugin-market`、`@deepseek-ai/dsh-client-ui-plugin-market`。
   - 客户端模块重新生成后旧缓存会继续渲染上一版界面，需 **⌘R** 强制刷新。

2. **索引源从未真正写入（“总让我手动添加”的原因）**
   - 自愈脚本写了 `~/.dsh-open-market.json`，把 `added` 标成“已添加”，但没把索引写进市场配置；插件启动时见标记即跳过添加。
   - 修复：把索引写进 `cordis.patch.yml` 的 `plugin-market.config.indexes`，最终形态 `{'indexes': ['https://dshopen.org/index.json']}`。
   - 曾怀疑 schemastery 的 `volatile()` 会丢弃传入配置值；读 `schemastery` 包产物（`lib/index.cjs`）确认：`volatile()` 只保证默认值稳定引用，**不影响传入值**，配置会被正常读取。

另需清理：`dshmarket` 需从依赖、bundles、`node_modules` 三处彻底移除，避免与新版 bundle 并存。

### 验证清单（修复后逐项过）
- 三个包版本一致（0.2.2-rc.3）
- `dshmarket` 在 deps / bundles / node_modules 全部清除
- `plugin-market` 与 `ui-plugin-market` 运行时均 active，且 market 带索引配置加载
- `dsh-open-market` active，`sidebarMarket: on`
- 索引源可达：HTTP 200、约 2.6MB、1630 个插件
- 进程稳定（同 PID 无反复重启）、近 20 分钟无崩溃日志、无残留重启任务

### 踩坑：不要用 launchctl submit 做验证性重启
`launchctl submit` 注册的任务会被 KeepAlive 反复拉起，约 30 秒一轮，与历史上的 `dshrepair` 是同一坑。需要重启宿主时用正常退出/启动路径，收尾前确认 launchctl 中已无自建任务。

## 二、macOS TCC 权限核验（案例：网易 UU 远程 `com.netease.uuremote`）

用户诉求是“装上就能被远控”，而 App 一直提示去系统设置授权。核验结论：**两个核心权限早已授权且签名有效**，卡点在别处。

### 核查手法
- 用户库 `/Users/<user>/Library/Application Support/com.apple.TCC/TCC.db` 可直接读；系统库 `/Library/Application Support/com.apple.TCC/TCC.db` 在 SIP enabled 下**只读**，写入报 `attempt to write a readonly database (8)`，不要试图直接改库。
- 记录字段形如 `client|service|auth_value|...|csreq_blob`，`auth_value = 2` 即允许。本例 Accessibility、ScreenCapture 均为 2。
- 取 TCC 中的 `csreq` DER 后与当前 App 比对（`csreq -r <der> -t binary` / `codesign` 验 requirement），退出码 0 说明签名要求仍被满足 —— 排除“App 更新后授权失效”这一常见猜测。
- 时间线交叉验证：授权时间应晚于 App 安装/修改时间。
- 若怀疑屏幕录制被拒，用 `log show --predicate 'subsystem == "com.apple.TCC"' --last 1h` 抓 `AUTHREQ_*` 与 `com.apple.replayd` 的检查记录；**空 = 无拒绝**。
- 其他常见干扰项先排掉：防火墙状态（本例 disabled）、`/Library/LaunchAgents|LaunchDaemons` 的 `RunAtLoad + KeepAlive` 服务是否在跑。

### UU 远程的具体结构
- Bundle `com.netease.uuremote`，Team `PU9BNSBJW7`；四个进程：`UURemoteDaemon`、`UURemoteService`、`UURemote`、`Helpers/UURemoteServer`；daemon 由 root/launchd 拉起，普通用户 `pkill` 会被拒（Operation not permitted），杀掉后由 launchd 重建属预期。
- App 自带 `Contents/Helpers/uuyc-cli`，通过 XPC 操作主程序，输出 JSON：`status`、`user info`、`device list`、`assist id`、`assist reset-code`、`assist set-code`、`assist allow on|off`、`term`/`lterm` 系列。
- **`assist allow on`（允许被协助）才是“能否被远控”的总开关**，权限项只是前置条件；改完开关后需重启 UU 进程让权限重新绑定，再抓 TCC 日志确认零拒绝。

### 结论模式
权限库里状态为允许、签名比对通过、防火墙关闭、后台服务在跑时，**不要再往授权失效方向查**；优先检查应用自身的被协助/远程开关状态与进程是否已重启。若连上后远端黑屏，才是屏幕录制未真正生效。
