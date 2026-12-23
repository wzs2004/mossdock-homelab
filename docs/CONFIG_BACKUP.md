# 本机配置备份与恢复（machine/config-backup）

> 目标：换新 Mac 时，把「能带走的配置」以**脱敏、可重复生成**的形式放进仓库，并用一个
> **默认 dry-run、覆盖前先备份**的脚本恢复；真实密钥、登录态、Keychain 永远不进仓库。

快照生成日期：**2026-12-23**（源机 macOS 15.8 build 24H23，arm64，`$HOME=/Users/a997`）。
快照目录：[machine/config-backup/README.md](../machine/config-backup/README.md)。
生成脚本：[scripts/backup_machine_config.sh](../scripts/backup_machine_config.sh)（1049 行）。
恢复脚本：[install/restore_machine_config.sh](../install/restore_machine_config.sh)（373 行）。

**覆盖规模**：8 类、**37 个可自动还原文件**（其中 23 个 LaunchAgents）、56 个快照文件、13 家 CC Switch 供应商骨架、28 个 DSH 插件/依赖条目、2 个 npm 全局包。
**本机缺失的可选来源**：`~/.gitconfig`、`~/.ssh/config`、`~/.config/opencode`（快照里如实记为缺失，不编造）。

---

## 1. 覆盖表（源 → 快照 → 脱敏 → 恢复）

| 类别 | 旧机来源 | 快照（可点击） | 脱敏 / 处理 | 恢复方式 |
|---|---|---|---|---|
| DSH desktop | `~/.dsh/profiles/desktop/package.json`、`cordis.yml`、`cordis.patch.yml` | [package.json](../machine/config-backup/dsh/package.json) · [cordis.yml](../machine/config-backup/dsh/cordis.yml) · [cordis.patch.yml](../machine/config-backup/dsh/cordis.patch.yml) | 仅 `headers.x-opencode-session` → `<REDACTED:DSH_X_OPENCODE_SESSION>`；其余原样 | 自动（3 个文件；`cordis.patch.yml` 0600，其余 0644） |
| CC Switch 设置 | `~/.cc-switch/settings.json` | [settings.json](../machine/config-backup/cc-switch/settings.json) | `webdavSync.password` → `<REDACTED:CC_SWITCH_PASSWORD>`；两个 `last*ManifestHash` → `<REDACTED>` | 自动（1 个文件） |
| CC Switch 数据库 | `~/.cc-switch/cc-switch.db`（**不复制**） | [providers.json](../machine/config-backup/cc-switch/providers.json) · [mcp-servers.json](../machine/config-backup/cc-switch/mcp-servers.json) · [schema.sql](../machine/config-backup/cc-switch/schema.sql) · [README](../machine/config-backup/cc-switch/README.md) | 13 条 providers 的 `settings_config` / `meta`、4 个 MCP server 的 `server_config` 中所有敏感键 → `<REDACTED:...>`；只留结构与派生 `base_urls` / `models` | **手动**：在 CC Switch UI 里逐个重建（DB 原文件含明文与请求日志，绝不入库） |
| Codex | `~/.codex/config.toml`、`AGENTS.md`；`~/.codex-chatgpt-web/config.json`；`~/.codex/skills` | [config.toml](../machine/config-backup/codex/config.toml) · [AGENTS.md](../machine/config-backup/codex/AGENTS.md) · [chatgpt-web.config.json](../machine/config-backup/codex/chatgpt-web.config.json) · [skills-tree.txt](../machine/config-backup/codex/skills-tree.txt) | `experimental_bearer_token` → `<REDACTED:CODEX_EXPERIMENTAL_BEARER_TOKEN>`；`trusted_hash` 的 64 位 hex → `<REDACTED>`；chatgpt：`controlToken` / `tunnelId` → 命名占位符；skills 只导出结构树与符号链接目标 | 前 3 个自动；skills 手动 |
| Claude | `~/.claude/settings.json`、`~/.claude.json` | [settings.json](../machine/config-backup/claude/settings.json) · [claude.json](../machine/config-backup/claude/claude.json) | `ANTHROPIC_AUTH_TOKEN` → `<REDACTED:CLAUDE_ANTHROPIC_AUTH_TOKEN>`；base URL / 模型名保留 | 自动（2 个文件） |
| Grok | `~/.grok/config.toml` | [config.toml](../machine/config-backup/grok/config.toml) | `api_key` → `<REDACTED:GROK_API_KEY>` | 自动（1 个文件） |
| OpenCode 桌面 UI 状态 | `~/Library/Application Support/ai.opencode.desktop/opencode.settings` | [opencode.settings.json](../machine/config-backup/opencode-desktop/opencode.settings.json) | 未发现密钥；只快照 UI 状态（供应商在 CC Switch DB，不在这个文件） | 自动（1 个文件） |
| Shell | `~/.zshrc`、`~/.zprofile`、`~/.zshenv` | [.zshrc](../machine/config-backup/shell/.zshrc) · [.zprofile](../machine/config-backup/shell/.zprofile) · [.zshenv](../machine/config-backup/shell/.zshenv) | 无密钥；路径里的 `/Users/a997` 恢复时改写为当前 `$HOME` | 自动（3 个文件） |
| LaunchAgents | `~/Library/LaunchAgents/*`（21 个 `.plist` + `.disabled` + `.bak-122825`） | [INDEX.md](../machine/config-backup/launch-agents/INDEX.md) · [plists/](../machine/config-backup/launch-agents/plists/) | 逐个 plist 解析后按敏感键脱敏；**不加载**；含 `/Users/a997` 的路径恢复时重写 | 自动写文件（23 个），启用要手动 `launchctl bootstrap` |
| 机器清单 | `sw_vers`、`uname`、`/Applications`、`~/Applications`、`npm ls -g`、`pip list`、`brew`（无） | [system.txt](../machine/config-backup/manifests/system.txt) · [applications.txt](../machine/config-backup/manifests/applications.txt) · [dsh-plugins.tsv](../machine/config-backup/manifests/dsh-plugins.tsv) · [npm-global.txt](../machine/config-backup/manifests/npm-global.txt) · [pip.txt](../machine/config-backup/manifests/pip.txt) · [brew-leaves.txt](../machine/config-backup/manifests/brew-leaves.txt) · [brew-casks.txt](../machine/config-backup/manifests/brew-casks.txt) | 版本、包名、应用名；没有密钥 | 只读参考，手动重装 |
| SSH | `~/.ssh/config` **不存在** | [ssh/README.md](../machine/config-backup/ssh/README.md) | 不复制私钥 / known_hosts；只写「不存在」的说明 | 手动 `ssh-keygen` + 手动写 config |

> 覆盖的**源叶节点**还包括：`~/.dsh/profiles/desktop` 之外的状态不在范围；`~/.cc-switch/skills` 的 4 个技能目录只有 Codex 侧结构树，**内容未进入本快照**（见 §4）。

### 占位符约定

- **`<REDACTED:NAME>`**：命名占位符（共 18 个，见 [placeholders.tsv](../machine/config-backup/placeholders.tsv) 与 [restore-secrets.template](../machine/config-backup/restore-secrets.template)）。`restore --secrets <仓库外文件>` 用 `NAME=value` 行替换。还原涉及的 37 个文件里实际用到 7 个：`CC_SWITCH_PASSWORD`、`DSH_X_OPENCODE_SESSION`、`CODEX_EXPERIMENTAL_BEARER_TOKEN`、`CODEX_CHATGPT_WEB_CONTROL_TOKEN`、`CODEX_CHATGPT_WEB_TUNNEL_ID`、`CLAUDE_ANTHROPIC_AUTH_TOKEN`、`GROK_API_KEY`；其余 11 个只在 `providers.json` 骨架里（CC Switch 手动重建时用）。
- **`<REDACTED>`**（无名字）：旧机派生的值，不能枚举成名字。全快照共 **3 处**：`.codex/config.toml` 的 `trusted_hash` 1 处、`.cc-switch/settings.json` 的 `lastLocalManifestHash` / `lastRemoteManifestHash` 2 处。它们不是密钥；恢复后让对应 App 重新生成/重新同步即可，或先 `--allow-placeholders` 落盘后手工修。
- 真实值**从不写入仓库**；填好的 secrets 文件放仓库外（`~/.config/machine-config-secrets.env`，chmod 600），不要 commit。凭据的权威存放位置见 [docs/SECRETS.md](SECRETS.md)。

---

## 2. 换机恢复步骤

> 前置：新机按 [docs/DEPLOY_NEW_MACHINE.md](DEPLOY_NEW_MACHINE.md) 装好基础环境（Xcode CLT、Docker、Node、DSH 等），并已 clone 本仓库。

```bash
cd ~/Documents/Codex/mossdock-homelab

# 1) 先看会做什么（默认就是 dry-run；不会写任何文件）
bash install/restore_machine_config.sh

# 2) 在仓库外准备 secrets 文件（模板只有占位符名字，不含真实值）
mkdir -p ~/.config
cp machine/config-backup/restore-secrets.template ~/.config/machine-config-secrets.env
chmod 600 ~/.config/machine-config-secrets.env
#    编辑它，把 NAME= 后面填成真实值（从旧机/密码管理器拿；见 docs/SECRETS.md）

# 3) 正式还原（先 --only 小步试，再全量）
bash install/restore_machine_config.sh --only shell --apply
bash install/restore_machine_config.sh --apply --secrets ~/.config/machine-config-secrets.env

# 4) 若脚本以退出码 3 停下：说明还有 <REDACTED> 通用占位符（3 处），见下方「手动清单」。
#    可先加 --allow-placeholders 落盘，再修这 3 处；或先手工补好快照值再 apply（不推荐改仓库）。
bash install/restore_machine_config.sh --apply --secrets ~/.config/machine-config-secrets.env --allow-placeholders
```

脚本行为：

| 行为 | 说明 |
|---|---|
| 默认 dry-run | 逐行打印 `WOULD WRITE / WOULD OVERWRITE / UNCHANGED / REFUSE`、未填占位符；**不加 `--apply` 不落盘** |
| 覆盖前备份 | 已有文件先复制到 `~/Library/Application Support/machine-config-restore/backups/<时间戳>/<原相对路径>`，并写 `backup-manifest.tsv` |
| 拒绝危险覆盖 | 目标文件含疑似明文密钥（`sk-` / `eyJ...` / `Bearer ...` 等）且未 `--force` → 整批不写；目标是符号链接/非普通文件 → 同样拒绝 |
| 占位符门禁 | `--apply` 时只要仍有 `<REDACTED:名字>` 或 `<REDACTED>` 且未 `--allow-placeholders` → 退出码 3，**0 文件写入** |
| secrets 位置 | `--secrets` 文件若在仓库目录内 → 直接拒绝；文件权限对 group/other 可读会警告（建议 600） |
| 不启动服务 | **不执行 `launchctl`**；只写 plist 文件。需要启用的按 §4 手动 bootstrap |
| 只写清单内文件 | 只写 `restore-manifest.tsv` 的 37 行；参考文件（providers.json/schema.sql/skills-tree/manifests 等）不会被写入 `$HOME` |

其它选项：`--snapshot DIR`（换快照目录）、`--only 类别[,类别|快照相对路径前缀]`、`--home DIR`（测试用，指向临时 HOME）、`--force`（目标含明文时强行覆盖，仍先备份）。
退出码：`0` 成功或 dry-run；`1` 拒绝/出错；`2` 参数错误；`3` apply 遇到未解析占位符。

---

## 3. 不迁移的东西（必须手动）

- **Keychain / 系统钥匙串与证书**（Wi-Fi 密码、TLS 证书、App 保存的密码）。
- **Apple ID / iCloud / App Store 登录与许可证**；所有需要登录的 App 登录态。
- **OAuth 登录态、Cookie、浏览器 storage-state**（如 `~/.codex-chatgpt-web/browser/storage-state.json`）。
- **DSH 的 `~/.dsh/.credentials.yaml` 与运行状态目录**；`~/.codex/auth.json`、`~/.codex/.env`、sessions 历史。
- **CC Switch 的 `cc-switch.db` 原库**（含明文凭据与 1.5 万条请求日志）与 `~/.cc-switch/skills` 技能内容。
- **SSH 私钥 / known_hosts**；任何真实的 API key / token / password。
- **插件授权 / 账号登录态**（DSH 插件市场授权、Zotero 登录等）。
- **LaunchAgents 的运行状态**（没有 `launchctl load`），以及与 plist 配套的实际脚本/数据（如 `~/Library/Application Support/study-sync/`、`Mossdock IPv6/`、`Economist*`、`AudiobookshelfImport/` 等**不在本快照内**——plist 只是启动器，脚本本体需从旧机另迁 / Time Machine）。
- **Homebrew**：旧机没装 brew，所以没有 Brewfile；`brew-leaves.txt` / `brew-casks.txt` 如实写「not installed」。
- **应用版本**：`applications.txt` 只有 `/Applications` 与 `~/Applications` 的顶层名字；版本、安装包、许可仍要手动处理。

---

## 4. 手动恢复清单（换机后照这个勾）

- [ ] **安装应用**：对照 [applications.txt](../machine/config-backup/manifests/applications.txt) 重装（115-Desktop、CC Switch、ChatGPT、Clash Verge、Docker、MarginNote 5、Codex Web GPT、DeepSeek Harness、WebCodex、Zotero 等）。`applications.txt` 不含版本。
- [ ] **CC Switch 供应商**：打开 CC Switch → 按 [cc-switch/README.md](../machine/config-backup/cc-switch/README.md) 的 13 行表重建供应商（`app_type`/`id`/`name`/baseURL/模型/`settings_config` 结构都以 [providers.json](../machine/config-backup/cc-switch/providers.json) 为准），把 `<REDACTED:...>` 换成真实密钥。**不要**拷 `cc-switch.db`。
- [ ] **MCP / 其它 CC Switch 配置**：对照 [mcp-servers.json](../machine/config-backup/cc-switch/mcp-servers.json) 与 [schema.sql](../machine/config-backup/cc-switch/schema.sql)。（本机 4 个 mcp_server；数据库表结构只作参考。）
- [ ] **Codex skills**：[skills-tree.txt](../machine/config-backup/codex/skills-tree.txt) 记录 4 个符号链接指向 `~/.cc-switch/skills/{bazi-skill,clinical-flowchart,clinical-literature-teaching,presentation-editability}`，这些技能**内容未在快照里**，需从旧机/来源重装；`.system` 是 Codex 自带的，装完 Codex 就有。
- [ ] **补齐 3 处通用 `<REDACTED>`**：`.codex/config.toml` 的 `trusted_hash` 在钩子重新信任后生成；`.cc-switch/settings.json` 的 `lastLocalManifestHash` / `lastRemoteManifestHash` 在 CC Switch 重新同步后生成（或手工清空/修正）。它们不是密钥。
- [ ] **DSH 插件**：`package.json` 已还原；对照 [dsh-plugins.tsv](../machine/config-backup/manifests/dsh-plugins.tsv)（28 行，bundles + deps）确认插件/依赖齐了，缺的按 DSH 插件市场重装；`~/.dsh/profiles/desktop` 之外的状态不在快照。
- [ ] **LaunchAgents**：23 个文件已写入 `~/Library/LaunchAgents/`（含 `.disabled` 与 `.bak`，**没有加载**）。确认配套脚本/数据已迁入后，按需启用，例如：`launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.chief.dsh-plugin-doctor.plist`。索引与调度见 [INDEX.md](../machine/config-backup/launch-agents/INDEX.md)。`.disabled`/`.bak` 不启用。
- [ ] **全局包**：`npm i -g @deepseek-ai/dsh@0.2.2-rc.5 @openai/codex@0.171.0`；Python 顶层包见 [pip.txt](../machine/config-backup/manifests/pip.txt)（`pip3 install -r` 可读 freeze 格式；按需换虚拟环境）。
- [ ] **Shell**：还原的 `.zshrc` / `.zprofile` / `.zshenv` 里的 `/Users/a997` 已改写为新 `$HOME`；重新开终端确认 `PATH` 有 `~/.local/bin`、Docker 补全路径存在（Docker 未装则先装）。
- [ ] **缺失来源**：旧机就没有 `~/.gitconfig`、`~/.ssh/config`、`~/.config/opencode` → 按需新建；SSH 先 `ssh-keygen -t ed25519`，再把公钥加回 GitHub/服务器。见 [ssh/README.md](../machine/config-backup/ssh/README.md)。
- [ ] **重新登录**：Apple ID、iCloud、各 App 账号、DSH/插件授权；Keychain 条目只能手工重新输入或迁移。
- [ ] **收尾**：确认真实密钥没进 git：`git status --short` 里不应有 `*-secrets.env` 或填好的 secret 文件；`bash scripts/backup_machine_config.sh --scan-only` 应 PASS。

---

## 5. 以后怎么维护

- 改了 DSH / CC Switch / Codex / Claude / Grok / shell / LaunchAgents 配置后，重跑 `bash scripts/backup_machine_config.sh`；生成是**幂等的**（同一天重复生成，全部文件字节一致，见 §6）。
- 脚本输出会显示 `secret scan: PASS (n files)`；**扫描一旦发现疑似明文（TOKEN_RE 或敏感键有值）就不发布**，旧快照原样保留。生成过程先写 `machine/.config-backup.tmp.*`，成功后才原子替换快照目录；若目标目录不是快照（没有 manifest.json 且非空）会拒绝替换。
- `--scan-only` 可随时自检（`grep` 层面的双保险见 §6）。
- 新增/变更占位符名字后，`restore-secrets.template` 与 `placeholders.tsv` 会自动更新；secrets 文件里多余的键会被提示但无害。

---

## 6. VERIFY（2026-12-23 实测记录）

以下均为本机实际运行输出（临时 HOME 在 `/tmp`，测试完删除；未改任何原始配置）：

1. **生成 + 密钥扫描**
   - `bash scripts/backup_machine_config.sh` → `snapshot written: …/machine/config-backup`；`restore files: 37 in 8 categories`；`providers: 13; launch agents: 23; named placeholders: 18; generic <REDACTED>: 3`；`secret scan: PASS (56 files)`。
   - `bash scripts/backup_machine_config.sh --scan-only` → `scan: PASS — 56 files checked, 0 secret patterns found`。
2. **幂等**：连续两次全量生成后，对 56 个快照文件按路径排序做 `shasum -a 256`，`diff` 为空（`IDEMPOTENT_OK`）。
3. **dry-run**（空临时 HOME）：`summary: 37 new, 0 overwrite, 0 unchanged, 0 refused`；列出未填命名占位符 7 个（`CC_SWITCH_PASSWORD, CLAUDE_ANTHROPIC_AUTH_TOKEN, CODEX_CHATGPT_WEB_CONTROL_TOKEN, CODEX_CHATGPT_WEB_TUNNEL_ID, CODEX_EXPERIMENTAL_BEARER_TOKEN, DSH_X_OPENCODE_SESSION, GROK_API_KEY`）与通用占位符 3 处；最后 `(dry-run: 没有写任何文件)`，退出码 0。
4. **apply**（同一临时 HOME，预置了一份旧 `.zshrc` 以验证备份；secrets 文件为 dummy 值，加 `--allow-placeholders`）：
   - `summary: 36 new, 1 overwrite, 0 unchanged, 0 refused` → `APPLY OK: wrote 37 file(s)`。
   - 备份目录生成，`backups/<ts>/.zshrc` 内容等于旧 `.zshrc`，`backup-manifest.tsv` 记录 `.zshrc	.zshrc	644`。
   - 还原后：命名占位符 0 个；通用 `<REDACTED>` 只剩 3 处（`.cc-switch/settings.json` 2、`.codex/config.toml` 1）；所有还原文件中 `/Users/a997` 残留 **0** 个；`stat` 显示 `.zshrc` 644、`.codex/config.toml` 600、`cordis.patch.yml` 600、`settings.json` 600（取原始模式）。
   - 5 个 JSON 配置全部 `json.load` 通过；23 个 plist 全部 `plutil -lint … OK`；`plutil` 检查中 Rewrite 后的 `com.chief.dsh-plugin-doctor.plist` 指向临时 `$HOME`。
5. **重复 apply**：`APPLY OK: wrote 0 file(s); 37 already identical; backups: none`；备份目录仍只有 1 个（没有多出空备份）。
6. **门禁**：
   - 空临时 HOME 直接 `--apply`（无 secrets）→ 退出码 **3**，提示 `还有 10 处未解析占位符，拒绝 --apply`，临时 HOME 下 0 个文件写入。
   - 预置 `.zshrc` 含假 token（`sk-…`）→ 退出码 **1**，`REFUSE: ~/.zshrc: 目标文件里已有疑似明文密钥（未脱敏）；拒绝覆盖…`，目标文件字节未变；加 `--force` 后可写且先备份了旧内容。
   - `--secrets` 指向仓库内文件 → 退出码 **1**，`--secrets 文件不能放在仓库目录里…`。
7. **秘密扫描双保险**（可复制）：
   ```bash
   grep -rInE 'sk-[A-Za-z0-9_-]{8,}|[a-z0-9]{1,8}_sk_[A-Za-z0-9_-]{10,}|gho_[A-Za-z0-9]{10,}|eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}|Bearer [A-Za-z0-9._-]{8,}' machine/config-backup \
     && echo '有命中，需检查' || echo 'no token-shaped hits'
   ```
   本快照预期只有 `<REDACTED:...>` 占位符，没有真实值；`manifest.json.safety_scan` 记录 `status: pass, files_scanned: 56`。

   **审计补记（初次生成后复核）**：用高熵字符串扫描发现一家 provider 的 `settings_config.auth.OPENAI_API_KEY` 曾漏脱敏（键名带下划线，早期敏感键判断没覆盖）；已将敏感键判断扩展到 `api_key`/`api-key`，并把通用 token 正则扩展到 `xxx_sk_…` 形态。重生成后该值已是 `<REDACTED:...>`，命名占位符 17→18，复扫 0 命中。

**未验证/仍需人工的部分**：CC Switch 无法用脚本自动重建（没碰它的 DB，也没有可用的导入 CLI）；真实密钥填充后的各 App 能否启动需在新机首次启动时逐个确认；`launchctl bootstrap` 后的实际调度未在临时 HOME 环境验证（不能也不该在原机重放）；LaunchAgents 配套脚本的数据不在本快照范围。**下次换机前请重新跑一次生成 + dry-run**，本文的数字随快照生成日期变化。
