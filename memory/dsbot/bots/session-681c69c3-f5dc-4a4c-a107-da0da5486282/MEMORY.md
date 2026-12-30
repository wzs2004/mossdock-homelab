# Memory

- 用户名下任务主要有四类：做实验、文献整理、写文献、写软件 [id: 5871; source: part 1 #64; added: 2026-12-09]
- DSH 宿主会随自动更新换代（2026-12-12 已到 0.3.0-rc.1）；判断或安装插件版本前必须先读 /Applications/DeepSeek Harness.app/Contents/Info.plist，不能依赖记忆里的版本号。 [id: a740; source: part 1 #564; added: 2026-12-09; updated: 2026-12-12]
- 重启 DSH 不要用 launchctl submit 提交脚本，它会把脚本反复拉起形成循环重启；正确做法是独立脚本里 quit 后 open -a，并且只跑一次。 [id: 31a2; source: part 1 #927; added: 2026-12-09]
- 用户用网易 UU 远控控制这台 Mac；设备 ID 是 475031945，UU 的屏幕录制与辅助功能权限已授权有效，「允许被协助」开关已打开。 [id: 7665; source: part 1 #1081; added: 2026-12-09]
- UU 远控的临时验证码会刷新变化，不要当作长期信息保存；连接前需现取验证码。 [id: 37ca; source: part 1 #1081; added: 2026-12-09]
- 用户要求：DSH 各类故障（插件不兼容、模型供应商网络超时、崩溃重启等）都要由 Chief 自动排查修复并恢复，不要等用户催；修复经验沉淀成可复用的自动处理流程。已部署 LaunchAgent com.chief.dsh-plugin-doctor，每 5 分钟检查一次。 [id: 06a2; source: part 2 #59; added: 2026-12-12; updated: 2026-12-16]
- 迁移要求：新机上的 DeepSeek Harness（~/.dsh：模型/供应商配置、插件、会话、Bot 记忆）与 ChatGPT/Codex（~/.codex：config、auth、memories、plugins、skills）必须与旧机完全一致地原样恢复；这些只放 NAS 整机备份，公开的 GitHub 仓库只放脚本和文档，绝不放密钥、登录态或记忆。 [id: 4aec; source: part 4 #1438; added: 2026-12-27]

## Index
- [[备份]]
- [[ds-bot]]
