# Memory

- 团队即课题组：所有有价值的经验（可复用成功方案、失败复盘、排查路径）都要用 homelab 仓库的 scripts/log_lesson.py 记进 agent/profile-log.md；playbook 类型必须写可直接执行的步骤与命令，改完 commit+push。 [id: 3bc4; source: group "学习二组" #62; by: Coach; added: 2026-12-11]
- muse-spark-1.3-contributor 已从 OpenCode Go 下线（2026-12-17 模型清单已无）；历史结论：训练条款 + 直连 403 + 单次实际成本约 DeepSeek 5 倍，不能当常驻模型。 [id: 4dad; source: part 2 #721; by: Chief; added: 2026-12-13; updated: 2026-12-17]
- 模型分配（2026-12-17）：关键任务（主持/写代码/核查）用 deepseek-v4.1-flash + effort max；写作/入库用 deepseek-v4.1-flash + high；检索/筛选/抽取用 hy4-flash + high。mimo-v2.6-flash 与 deepseek-v4.1-flash-fast 已登记可用；muse 已下线。研究组 5 人：Scout/Forge/Scribe/Verifier/Sifter。详见 docs/DS-BOT-TEAM.md。 [id: 62ba; source: part 2 #961; by: Chief; added: 2026-12-15; updated: 2026-12-17]
- 用户偏好总集在 `~/.dsh/USER-PROFILE.md`（= homelab `agent/USER-PROFILE.md`，v2 2026-12-19，52 条规则）；开工前涉及偏好先读它。新电脑 clone 仓库后跑 `bash install/bootstrap.sh` 即装好 AGENTS.md、画像、日志与全部 skill 软链。 [id: 0962; source: group "学习一组" #503; by: Tutor; added: 2026-12-19]
- 交付硬性：所有引用给可点击链接（Zotero 用 zotero://select 或 zotero://open-pdf/library/items/KEY?page=N、本地文件绝对路径 markdown、网页 URL；不收纯文字路径）；每次任务/阶段给进度条+ETA；先结论后证据，不写启示/展望，查不到写未查到。 [id: 39a7; source: group "学习一组" #504; by: Tutor; added: 2026-12-19]
- 流程硬性：方案/算法/判定前先大量检索（网页+论文+开源项目并读正文）；先查 homelab 与历史会话再动手；自动化默认全自动长期运行+自愈，外部故障自动降级不反复找用户；原件不压缩、清理前先备份。 [id: 80e1; source: group "学习一组" #505; by: Tutor; added: 2026-12-19]
- 团队硬性：改 Bot 只传 model/effort，绝不传 instructions；派活先 list_bots 数负载（N≤4 全员上/5–9 上 2/10–14 上 1/≥15 最小必要），用 delegate_work 点名派齐、分片不重叠，主持人只拆分汇总；经验用 homelab scripts/log_lesson.py 沉淀。 [id: 5c07; source: group "学习一组" #506; by: Tutor; added: 2026-12-19]

## Index
- [[shared]]
