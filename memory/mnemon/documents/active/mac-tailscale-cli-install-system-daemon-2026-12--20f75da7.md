---
id: "20f75da7-9e73-4e90-9411-ed605ef54c23"
title: "无头 Mac 编译安装并常驻 Tailscale CLI：install-system-daemon 自删坑与验证（2026-12-25）"
description: "997 Mac mini 无头 Tailscale CLI 实施交接：源码编译、LaunchDaemon 验证、install-system-daemon 自删导致的 EX_CONFIG 失败根因与修复，以及仍需用户完成的授权步骤。"
status: "active"
created_at: "2026-12-25T08:49:08.311Z"
updated_at: "2026-12-25T08:49:08.311Z"
content_hash: "f608fa14e437d15c081f29debde7d4430bfe2f1389090bd764f05a87d7f95a52"
source_paths:
  []
session_ids:
  - "mnemon-review-v1-9dd6adad-e0cd-4478-a0fe-5984e8e396b2"
memory_body_ids:
  []
---

# 无头 Mac 编译安装并常驻 Tailscale CLI（997 Mac mini，2026-12-25）

## 范围与结果

本记录是远程接入落地的实施交接，前置研究见文档 `35c628cf-4032-4b2c-8b6e-810175560aa8`（Tailscale 安装方式、macOS Remote Login 与登录流程）和 `a755bb24-d7d1-43b9-9569-8e78cbbd38a3`（DSH Go 接入路径盘点）。只记录不随会话失效的操作知识与排障依据；一次性授权链接、密码、启动令牌不写入本记录。

- 启用并核对 macOS Remote Login：`sudo systemsetup -setremotelogin on` 返回已开启；此前 “远程登录已打开” 是配置事实，`sshd` 实际尚未运行。检查 launchd 的 `com.openssh.sshd` 并验证 `127.0.0.1:22` 可连后，才把 SSH 视为可用。当前 22 监听所有网卡，尚未用 pf/Tailscale ACL 收紧。
- 从官方源码编译并安装开源 CLI `tailscale` 与 `tailscaled` v1.106.7，Go 1.27.5；安装 `/usr/local/bin/tailscale`、`/usr/local/bin/tailscaled`（root:wheel 0755）。
- `sudo ~/go/bin/tailscaled install-system-daemon` 注册并启动 LaunchDaemon。最终验证 `launchctl print system/com.tailscale.tailscaled` 为 `state = running`，`/var/run/tailscaled.socket` 存在，`tailscaled` 由 root 运行。
- `tailscale up --hostname=997` 已请求登录，但检查点时仍为 `BackendState: NeedsLogin`。必须由用户本人打开当次认证 URL 并在手机批准；链接在授权前是凭据，不写入文档、不转发。授权后执行 `/usr/local/bin/tailscale ip -4` 取 `100.x` 地址，再继续 DSH Go。
- 未改 DSH profile 或已有实例。DSH Web 仍由桌面主进程监听 `127.0.0.1:59056`。DSH Go 选 Existing DSH 时填该端口和当前启动令牌；令牌只在 Host 进程内存/设置页的 “Remote connection → Copy link” 中取得，随 Host 重启变化，不能写入项目记录。Managed DSH 未实测：可能争用同一 profile，且当时尚未配置免密 SSH。

## 可复用安装步骤

1. 用 Go 工具链安装官方 CLI 与守护进程，例如固定版本 `v1.106.7`：

   ```sh
   go install tailscale.com/cmd/tailscale@v1.106.7
   go install tailscale.com/cmd/tailscaled@v1.106.7
   ```

2. 以 root 注册系统 LaunchDaemon，但**必须从仍存在的 Go 构建产物路径启动**：

   ```sh
   sudo "$HOME/go/bin/tailscaled" install-system-daemon
   ```

   plist 写入 `/Library/LaunchDaemons/com.tailscale.tailscaled.plist`，`ProgramArguments` 指向 `/usr/local/bin/tailscaled`，`RunAtLoad=true`。

3. 验证真实运行状态与守护进程 socket：

   ```sh
   launchctl print system/com.tailscale.tailscaled
   ls -l /var/run/tailscaled.socket
   /usr/local/bin/tailscale status
   ```

4. 发起交互登录，让用户本人在自己的设备完成浏览器授权：

   ```sh
   /usr/local/bin/tailscale up --hostname=997
   ```

   状态为 `NeedsLogin` 表示认证尚未完成，不能宣称节点已上线。授权后以 `tailscale ip -4` 和 `tailscale status` 为准。认证链接及任何临时保存链接的文件属于凭据，授权后应清理，不能贴入文档或群聊。

## 关键坑：`install-system-daemon` 自删后复制失败

首次直接从 `/usr/local/bin/tailscaled` 执行安装，LaunchDaemon 显示 `spawn scheduled`，退出码 `78: EX_CONFIG`，随后 `/usr/local/bin/tailscaled` 不存在。对照该版本源码：`installSystemDaemonDarwin` 先执行 best-effort 卸载；`uninstallSystemDaemonDarwin` 在目标不是符号链接时会删除 `/usr/local/bin/tailscaled`。之后安装器再取 `os.Executable()` 并把自身复制到目标，而若它正是从这个目标启动，源文件已经被删，复制失败，留下指向缺失二进制的 plist。

修复不是手写 plist，而是从还没被删除的 `~/go/bin/tailscaled` 运行同一个安装子命令。此时 `os.Executable()` 指向 Go 构建产物，安装器可完成复制、写 plist、加载并启动服务。这个坑也说明：语法成功或 plist 存在不等于服务可用，应以 `launchctl` 的 `running`/退出码、二进制存在性和 socket 三项交叉验证。

## 适用边界

这是开源 CLI + 系统 LaunchDaemon 路径，不依赖 Tailscale GUI App 或 System Extension。macOS 仍可能要求本机管理员授权 sudo；不能把 “CLI-only” 当成绕过管理员授权的办法。SSH 目前密码认证可用，后续接入 Tailscale 后可再按管理员确认的范围用 pf 和 SSH 配置收紧。
