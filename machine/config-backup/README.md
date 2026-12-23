# 本机配置脱敏快照

生成日期：2026-12-23。来源：`/Users/a997`（macOS 15.8 / arm64）。
生成器：`scripts/backup_machine_config.sh`（可重复执行，结果确定；先写临时目录，密钥扫描通过后才替换本目录）。

## 这个目录是什么

- **可自动还原的脱敏配置**：`restore-manifest.tsv` 列出的 37 个文件（8 类），真实密钥全部替换为 `<REDACTED:NAME>` 或 `<REDACTED>` 占位符。
- **只读参考的结构骨架**：`cc-switch/providers.json`（13 个供应商的 settings_config / meta 脱敏骨架）、`cc-switch/schema.sql`、`codex/skills-tree.txt`、`launch-agents/INDEX.md`、`manifests/*`。
- **不含**：任何真实的 key / token / password / cookie；CC Switch 的 `.db` 文件；ssh 私钥；Codex auth.json；浏览器登录态。

## 重新生成

```bash
bash scripts/backup_machine_config.sh             # 生成 / 刷新
bash scripts/backup_machine_config.sh --scan-only # 只扫描
```

## 恢复（先读 docs/CONFIG_BACKUP.md）

```bash
bash install/restore_machine_config.sh                 # 默认 dry-run
cp machine/config-backup/restore-secrets.template ~/.config/machine-config-secrets.env   # 仓库外
# 填实际密钥后：
bash install/restore_machine_config.sh --apply --secrets ~/.config/machine-config-secrets.env
```

## 占位符

- 命名占位符 `<REDACTED:NAME>`：`restore --secrets` 用 `NAME=value` 行替换；清单见 `placeholders.tsv` 与 `restore-secrets.template`。
- 通用占位符 `<REDACTED>`（如 trusted_hash 等旧机派生值，共 3 处）：无法枚举名字，恢复脚本默认会列出未解析项并拒绝落盘，需人工补值或显式 `--allow-placeholders`。

## 还原清单（37 个文件）

| 类别 | 数量 |
|---|---|
| cc-switch | 1 |
| claude | 2 |
| codex | 3 |
| dsh | 3 |
| grok | 1 |
| launch-agents | 23 |
| opencode-desktop | 1 |
| shell | 3 |

## 参考文件

- [cc-switch/providers.json](cc-switch/providers.json) — 13 家供应商骨架（含 base_urls / models 派生字段）
- [cc-switch/schema.sql](cc-switch/schema.sql) — CC Switch 数据库结构
- [cc-switch/mcp-servers.json](cc-switch/mcp-servers.json) — MCP 服务器脱敏配置
- [codex/skills-tree.txt](codex/skills-tree.txt) — Codex skills 结构与符号链接
- [launch-agents/INDEX.md](launch-agents/INDEX.md) — 23 个 LaunchAgents 文件索引
- [manifests/system.txt](manifests/system.txt)、[applications.txt](manifests/applications.txt)、[dsh-plugins.tsv](manifests/dsh-plugins.tsv)、[npm-global.txt](manifests/npm-global.txt)、[pip.txt](manifests/pip.txt)

## 缺失的可选来源（本机不存在）

- `~/.config/opencode`
- `~/.gitconfig`
- `~/.ssh/config`

## 不迁移的内容

- Keychain / 系统钥匙串与证书
- Apple ID / iCloud / App Store 登录与许可证
- OAuth 登录态、Cookie、浏览器 storage-state（含 ~/.codex-chatgpt-web 的登录态）
- DSH 的 ~/.dsh/.credentials.yaml 与运行状态目录
- Codex ~/.codex/auth.json、~/.codex/.env、sessions 历史
- CC Switch 的 cc-switch.db 原库（含明文凭据与请求日志）
- ssh 私钥 / known_hosts
- 所有真实 API key / token / password
- LaunchAgents 的运行状态（未执行 launchctl load）

完整说明（逐来源覆盖表、恢复步骤、手动项、验证记录）见 [docs/CONFIG_BACKUP.md](../../docs/CONFIG_BACKUP.md)。
