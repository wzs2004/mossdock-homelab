# 协作日志（原始证据）

> 每条一次事件；格式固定，便于日后回看与提炼。由 scripts/log_lesson.py 追加，也可手写。
> 只记长期有效的模式，不记一次性的任务细节；不写密钥与隐私。

## 2026-12-07 19:21 · correction · homelab 的指代被我想窄了
- 场景：用户说「配置好并在 homelab 里」，我以为指本地 ~/Documents/Codex/mossdock-homelab。
- 我的做法：只改了本地仓库的 AGENTS.md 就收工。
- 用户反馈：homelab 在 GitHub 上也有仓库，目的是新电脑一键复现全部环境。
- 规则：涉及「某个仓库/环境」时，先确认本地路径 + 远端 + 用途，再动手。

## 2026-12-07 19:12 · self-correction · 新目录没先看既有约定
- 场景：给研究协议建技能目录，我建在 agent/skills/。
- 问题：仓库已有根级 skills/ 约定（zotero 技能包），我的结构重复了。
- 规则：新增目录/文件结构前，先读仓库 AGENTS.md 与现有目录，沿用既有约定。

## 2026-12-07 19:05 · risk-caught · 差点把播放密钥推到公开仓库
- 场景：准备推送本地改动，site.json 里有真实 play.path_secret，生成的 Caddyfile 也内嵌它。
- 处理：密钥迁到 gitignore 的 site.local.json，生成版 Caddyfile 不再入库，推送前扫历史。
- 规则：任何 push 到公开仓库前，必须扫工作区 + 历史的密钥；含密钥的生成物不入库。

## 2026-12-07 19:20 · success · 干净环境端到端验证
- 场景：声称「新电脑一键部署」。
- 做法：全新 clone + 临时 HOME 跑 bootstrap.sh，确认随机密钥、渲染、技能安装全部成功。
- 规则：对外宣称「一键可用」前，必须在干净环境实际跑通，而不是在本机已配置好的环境里「看起来没问题」。

## 2026-12-07 19:23 · preference · test entry
- 场景/我的做法：（未记录）
- 用户反馈/结果：（未记录）
- 规则：test rule
## 2026-12-07 19:24 · preference · 要求每次对话学习用户画像并沉淀
- 场景/我的做法：用户希望每次协作都学习其思路、语言与经验，并上传到 homelab 持续迭代
- 用户反馈/结果：明确要求写进记忆与仓库
- 规则：任务收尾按 skill user-profile 追加日志；同类规律≥2次后沉淀画像并推送

## 2026-12-11 11:58 · playbook · DSH 插件"装了没用"的四层诊断法
- 场景/我的做法：排查 22 个已装插件，按四层逐一实测：① 配置层 cordis.patch.yml 的行 config 是否指向真实存在的 provider；② 二进制层 插件依赖的 CLI 是否在 PATH（bsk/mo/ov 本机全缺）；③ 凭据层 token 文件是否存在（~/.hindsight/coding-agent.json、~/.openviking/ovcli.conf 本机都不存在）；④ 网络层 curl 出口矩阵。不靠读文档下结论。
- 用户反馈/结果：22 个里 14 个开箱可用、4 个缺件、3 个真坏。
- 规则：判"插件能不能用"必须四层实测，不看 enabled 标志；plugin_manager list_plugins 要翻到 offset=200 那页，失败条目在那儿。

## 2026-12-11 11:58 · playbook · 两个插件抢同一 patch 行 → provider not registered
- 场景/我的做法：web_search 报 configured web provider "ddg" is not registered。根因：ds-bot 的 web-search-auto/web-fetch-auto 用 overrides:[web] 接管了 web 行，而 profile patch 把 searchProvider 写成 dsh-free-search 注册的 id（源码里 provider.id 字面就是 ddg）。靠读 node_modules/<pkg>/cordis.patch.yml 的 overrides 字段 + 源码 registerSearchProvider 才定案。
- 用户反馈/结果：改成 auto/auto 后错误从"配置不存在"变成"网络失败"，证明配置链已通。
- 规则：遇到 *not registered*，先查哪一行被抢占：grep -n -B2 -A4 overrides node_modules/*/cordis.patch.yml；override 会替换整行 config，覆写时必须重述所有字段（含 fetchProvider）。

## 2026-12-11 11:58 · failure · 只看 enabled=true 就汇报"插件已装好"
- 场景/我的做法：一开始用 list_plugins 前 100 条，看到一排 enabled:true 就差点报"都装好了"。
- 用户反馈/结果：翻到 offset=200 才发现 win-pilot 是 fiberPhase:"failed"（诊断：computer use provider "dsh-cua" is already registered），openviking 的 pending/ 已堆 3113 条事件空转。
- 规则：enabled 只是开关，fiberPhase 才是运行态。汇报状态前必须确认 fiberPhase=active，并实际调一次该插件的工具。

## 2026-12-11 11:58 · playbook · 判断"搜不到"是配置问题还是网络问题
- 场景/我的做法：curl -s -o /dev/null -w %{http_code} --max-time 7 逐站实测。本机结果：www.bing.com / html.duckduckgo.com / mcp.exa.ai / api.tavily.com / google.com 全部 000；baidu / sogou / so.com / cn.bing.com / registry.npmjs.org 全部 200。
- 用户反馈/结果：结论是"配置对、出口不对"，改配置再多次也没用。
- 规则：搜索或抓取失败，先跑这条 curl 矩阵再动配置：000=连不上，200=通，302=跳转正常。别把网络问题当配置问题修。

## 2026-12-11 11:58 · playbook · 生物医学文献检索走 PubMed eutils，Crossref 只做补充
- 场景/我的做法：Crossref query.bibliographic 的相关性差（返回图表条目、无关主题）。改走 PubMed eutils 两步：esearch(db=pubmed&sort=relevance) 拿 idlist → esummary 拿标题/期刊/年份/DOI/PMCID。关键：term 必须用 urllib.parse.quote 编码，带 [tiab]/[ti] 标签不编码会返回空结果。
- 用户反馈/结果：五组检索式（成骨衰老、senolytics 与骨、部分重编程、OM 形态、支原体）全部命中权威文献，19 篇 DOI 全部可核验。
- 规则：查生物医学文献：esearch→esummary 两步 + quote 编码；Europe PMC 在本机返回 000 不可用；Crossref 只用来补 DOI 验证，不用来做主题检索。

## 2026-12-11 11:58 · playbook · 从 PMC 全文拿可嵌入的图片直链
- 场景/我的做法：web_fetch https://pmc.ncbi.nlm.nih.gov/articles/PMCxxxxxxx/ ，正文 HTML 里的图是 https://cdn.ncbi.nlm.nih.gov/pmc/blobs/<hash>/<hash>/<name>.jpg 绝对地址，可整条嵌进 Markdown；图注 caption 会一起返回，可直接用来解释图。
- 用户反馈/结果：拿到支原体 DAPI 染色图、酚红变色图、ALP/茜素红染色图共 4 张，curl 验证均 200，已嵌进交付文档。
- 规则：用户要看图时走 PMC 的 web_fetch 提 blobs 直链；拿到后必须 curl 验 200 再放进交付物，不能只看 URL 像就写进去。

## 2026-12-11 11:58 · playbook · Zotero 批量入库的可靠做法（本地 API + 逐条回读）
- 场景/我的做法：用 ~/.dsh/bot/workspace/tools/zotero_import.py 导入给定 DOI 清单，挂到 学习/二组/<主题> 分类；写完逐条 GET /api/users/0/items/<key> 核对 DOI、标题、collections 三项一致才算成功。
- 用户反馈/结果：17 条一次全成功、零替代；回读发现两处年份与清单不一致，只 PATCH date 字段（返回 204），其余字段未动。
- 规则：入库只导给定清单、不许自行增补替换改写 DOI；必须回读三项核对；元数据冲突只改冲突字段，并在清单留改前/改后记录。

## 2026-12-11 11:58 · correction · 文献年份口径要统一到正式卷期年
- 场景/我的做法：入库清单给 2016 / 2001，Zotero 从 Crossref 取到 2015 / 1998（在线首发年）。
- 用户反馈/结果：用户要的是能直接写进引用的年份。
- 规则：生物医学文献年份用 PubMed 的正式卷期年（如 Nat Med 2016;22(1):78-83），不用 Crossref 在线首发年；发现差异记进清单的修订记录，不悄悄改。
