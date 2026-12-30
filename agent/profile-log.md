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

## 2026-12-11 12:14 · playbook · 单机 homelab 自愈：探测/修复分离 + 依赖归因 + 有界重试
- 场景/我的做法：Mac+Docker 边缘栈（relay→Caddy→rclone）反复出现「进程在跑但服务不可用」：relay 事件循环卡死 23 天、Caddy 单文件 bind 挂载掉挂。写了 guardian.py：12 项检查（含经 relay 带 SNI 的真请求、容器内配置存在性、DNS 漂移、证书天数）、白名单修复动作、flock 单实例、10 分钟冷却、每小时 6 次预算、连续 3 次失败升级人工、依赖归因、就绪等待、修复后全局复检、JSONL 事件流。launchd 每 120 秒跑一轮。
- 用户反馈/结果：用户要求「发现问题自动修复 + 防御」，并明确要参考开源实践；Sleuth 调研证实 Docker restart 不处理 unhealthy、autoheal 无冷却、watchtower 已归档
- 规则：做自愈必须先分层：探测（黑盒端到端断言）→ 归因（依赖失败不误伤下游）→ 修复（白名单+冷却+预算）→ 复检（以修复后结果为准）→ 升级（连续失败停止重试并通知）。绝不用「容器 running」当健康，绝不无冷却重启。launchd 上下文与终端权限不同（网络卷写测会被 EPERM 拒），检查项要按上下文设计。

## 2026-12-12 10:24 · playbook · 从 SPA 试题站批量下载 PDF：先找 CDN 直链，别先解登录
- 场景/我的做法：zgkao.com 是 Nuxt SPA，/api/ 全 401、__NUXT__ 只有 config。真正的通路是：① 列表数据在 SSR 渲染的 <table> 里（fetch 页面 HTML 再解析，不要用 API）；② PDF 是 CDN 公开直链 cdn.zgkao.com/zixunzhan/*.pdf，Referer 带站点即可 200；③ 部分 PDF 无 .pdf 后缀，正则需要先抓 zixunzhan/ 全路径再按 %PDF 魔数判断。
- 用户反馈/结果：两个汇总页 + 36 个区页 → 127 个详情页 → 120 份 PDF / 843 MB，全部真 PDF（%PDF-1.7 开头）。
- 规则：碰到 SPA 站要批量取文件，顺序是：先 curl 页面 HTML 找 CDN 直链 → 不行再找 API → 最后才考虑浏览器。解析时：抓表格用 HTML 正则，PDF 链接允许无扩展名，中文文件名下 urllib 必须 quote(safe=":/?&=#%")，否则 UnicodeEncodeError。

## 2026-12-12 10:24 · failure · 没先验证资源是否公开，就上了解 Cookie 和起 CDP 的重型手段
- 场景/我的做法：用户说"Chrome 已登录可以下载"，我先解密 Chrome Cookies（Keychain → PBKDF2 → AES-128-CBC，成功拿到 CONTENT_TOKEN），又复制 profile 起 headless Chrome + CDP 抓请求，结果 headless 被 WAF 403，最后发现 PDF 是公开 CDN 直链，跟登录毫无关系。
- 用户反馈/结果：多花约 15 分钟，最终有用的仍是裸 curl。
- 规则：拿到"需要登录才能下载"的信息时，先用裸 curl 试一次目标文件 URL（带 Referer）。能 200 就不要解 Cookie、不要起浏览器。登录态只在确认资源真的鉴权后再上。

## 2026-12-12 10:24 · playbook · Zotero 装 ZotMoov 时的附件校验口径
- 场景/我的做法：导入 74 份 PDF 后，ZotMoov 自动把附件从 storage 搬到 dst_dir（~/115网盘/.../Zotero文库）、按模板改名、转成 linked_file，条目带 zotmoov 标签。初期按"storage 内文件"校验会全部误判失败。
- 用户反馈/结果：改成核对 linked_file 的目标路径 + 字节数比对后，74/74 通过，0 字节 0 个。
- 规则：校验附件要按机制分支：先看条目是否有 zotmoov 标签 → 有就查 linked_file 的实际路径与字节数，不要查 storage；源目录文件名不要当校验依据（会被插件改名）。

## 2026-12-12 11:07 · playbook · 全站抓取核查：必须覆盖 ID 时间轴两端，不能只扫中间一段
- 场景/我的做法：核查 zgkao.com 漏抓时，第一遍只扫 sitemap 里 /shitiku/ ID 84000–89000 段（3253 篇），结论是"初三只漏 3 条"。用户质疑"2026 才 10 条咋可能"。放宽到 80000–96000（5529 篇）后，新发现 27 条、其中 2026 的 13 条，直接推翻上一轮结论。
- 用户反馈/结果：用户按年份条目数判断完整性，一眼看出 2026 偏少；而我按"扫描段内命中率"自证完整，属于自洽的错误。
- 规则：核查抓取完整性，扫描范围要卡到 sitemap 的最大 ID（时间轴最新端），并同时覆盖最早端；不要用"段内命中率"证明整体完整。判断标准用"各年份条目数是否均衡"，而不是"我已抓的是否占候选多数"。

## 2026-12-12 11:07 · failure · 沿用了上游给的数字，没自己数一遍
- 场景/我的做法：我告诉 Scriber "带（第二套）的应有 15 条"，它照此执行前停下核对，发现实际只有 12 条（源目录 _2 文件正好 12 个）。是我先把数报错了。
- 用户反馈/结果：Scriber 的核对挡下了这次错误，否则会多删或空转。
- 规则：传给他人的数量类断言（条数、文件数、页数）必须自己先数一遍再给；对方要是核出不一致，以对方实测为准并立刻更正，不要坚持自己的数。

## 2026-12-12 11:46 · playbook · 补下载前先核对库内已有，别只做本地去重
- 场景/我的做法：用户要"东城其他年份卷子"。我从站上下了 12 个东城 PDF，本地按 MD5 去了重，就以为补齐了。Scriber 入库前先查 Zotero，结果 12 个里 11 个库里早就有且字节完全一致，真正新增只有 1 条（2024 东城数学答案）。
- 用户反馈/结果：白下了 10 个文件（约 60MB），但对账时反而发现三条错误标题：原「2023 数学（第二套）」实际是答案文件，差点被"删除所有第二套"误删。
- 规则：补下载前先拉库内清单做差集（标题 + 字节数），再决定下哪些；本地去重只能防止自己重复，防不了"库里已有"。核对时同时校验内容类型——文件名和标题都可能把答案标成试卷。

## 2026-12-12 14:20 · playbook · WoS 无 API：导出 savedrecs 必须勾 Abstract，否则整批摘要为空
- 场景/我的做法：文献检索主库 PubMed+WoS。WoS 走导出制：高级检索→Record Content 选 Full Record+Abstract→Tab-delimited 导出到 ~/Downloads。写了 wos_ingest.py 解析 9 个旧导出：4,840 条去重 2,873，其中 4 个文件（999/168/293/1,000 条）AB 字段全空。
- 用户反馈/结果：用户要求主检索库只有 PubMed 和 WoS；上一轮 WoS 84 条无摘要的根因就是导出时没勾 Abstract。
- 规则：做 WoS：①检索式用 TS= 加字段限定，排除词 NOT TS=(soybean OR postharvest OR spore OR bacillus OR asphalt OR oilfield)；②导出必须勾 Abstract（AB），分批 1-500；③解析用 wos_ingest.py（Tab-delimited UTF-8，BOM 兼容）；④Europe PMC 在本机返回 000 不可用，Crossref 只做补 DOI。

## 2026-12-12 16:27 · playbook · 经济学人杂志每周自动下载（freemagazines.top → easyupload）
- 场景/我的做法：用户要求每周自动下载 The Economist，且不要压缩文件大小。实测链路：站点搜索/RSS 找期号页 → 页面取 easyupload 预览 → GET 取 csrf-token → POST /<fileId>/download/create（必带 Origin: https://easyupload.us，否则 307 回环）→ JSON 得 /download/<idA>/<idB>/<name>.pdf → curl 原样下载 → 校验(%PDF-、%%EOF、PyMuPDF 页数、KB/页) → 落盘+索引。launchd 每天 09:15/21:15 探测。
- 用户反馈/结果：用户强调不要压缩；源站个别期只提供压缩版(116KB/页)，脚本改为合法性/画质分开判定并在索引标注 compressed
- 规则：抓这类网盘直链：①不要缓存直链（idB 会轮换，旧链 404），只缓存页面 URL；②必须带 Origin 的 POST 才能拿 JSON；③不支持 Range，别用 curl -C -；④同日多版本要按 slug 区分；⑤把「源站压缩」与「本地压缩」分开记录；⑥串行、低频，别并发轰。

## 2026-12-12 23:19 · playbook · DSH 升级后插件静默失效：诊断与修复流程
- 场景/我的做法：DSH 自动升到 0.3.0-rc.1 后，dsh-better-sidebar 0.33.0（engines >=0.2.2-rc.3 <0.3.0）被甩出范围，启动时静默失败：enabled=true 但 fiberPhase=null，侧边栏整体不显示，用户感知为插件报错、啥都坏了。旧配置段也随之消失。
- 用户反馈/结果：用户要求：插件出问题要自动修复并恢复，不要等他催。
- 规则：1) 先读真实宿主版本，不要信记忆：/usr/libexec/PlistBuddy -c 'Print :CFBundleShortVersionString' '/Applications/DeepSeek Harness.app/Contents/Info.plist'；2) plugin_manager list_bundles 找 error.code=incompatible-version（被自动停用的），plugin_manager list_plugins 找 enabled:true 但 fiberPhase:null（静默加载失败）；3) 对该行 set_plugin enabled:false 再 true，返回的 diagnostic 会给出真实 import 错误；4) 用 npm view <pkg>@latest engines --json 判断有无兼容版本；5) 换版本必须 remove_bundle 再 install_bundle <pkg>@<ver>，install_bundle 不支持原地换版；6) 无兼容版本就从 dsh.profile.bundles 摘除该包，先保住整体界面；7) 验证看 install 返回 application=applied。坑：macOS 上 pgrep -f 匹配长路径会失败，判进程用 ps -Axo pid=,command=。判 engines 用纯语义比较：<0.3.0-0 不含 0.3.0-rc.1，<0.3.0 含。自动化见 tools/dsh-plugin-doctor/doctor.py + LaunchAgent com.chief.dsh-plugin-doctor。不适用：插件自身 bug、网络或账号问题。

## 2026-12-12 23:19 · self-correction · 凭记忆里的旧宿主版本装插件，必然装错
- 场景/我的做法：看到插件 404/加载失败，我先按记忆认定宿主是 0.2.2-rc.3，据此装了 0.2.2 线的前端包；实际宿主早已是 0.3.0-rc.1。这次同样先按旧版本假设排查 better-sidebar，直到读了 Info.plist 才发现版本线已经变了。
- 用户反馈/结果：用户：给修好啊，你刚才就给我退出了然后啥都坏了
- 规则：任何版本对不上类排查，第一个命令必须是读当前真实版本（Info.plist / cordis_inspect Runtime.getVersion / 包 package.json），确认之后再选版本、再动手；关掉应用/重启前先把结论写给用户，避免重启后会话中断、用户只看到啥都坏了。

## 2026-12-13 23:23 · playbook · 按工作内容给 DS Bot 团队分配模型（OpenCode Go 三模型）
- 场景/我的做法：用户要求把 20 个 Bot 按工作内容分到 hy4 flash / muse spark 1.3 / deepseek v4 flash 上。做法：①不用记忆，直接取供应商元数据 curl https://opencode.ai/zen/go/v1/models（带 key + UA，/inference/ 路径会 403）；②读 go.monthly_usage / go.training / go.zdr / go.limited_regions 四个字段定生死；③每个模型发一次 8 token 冒烟请求确认 200 与 reasoning_content；④按「读多写少→Hy4、判断/交付/工具链→DeepSeek」分配，effort 用 high/max；⑤非 Main Bot 改不了别人，把 Chief 临时加进群再 delegate_work，或让用户在 设置→模型→Bot 模型 批量切；⑥改完 list_bots 复核 model 字段。
- 用户反馈/结果：用户要的是直接配好，不是给建议；还要求换电脑能复现
- 规则：1) 模型能力以供应商接口为准，不要信 display name；2) 必看 training/zdr/limited_regions：Muse Spark Contributor 会拿数据训练且境内 403；3) Hy4 只出 65k 且只有 none/high 两档，长文写作不要给；4) update_bot 的 instructions 是整段替换，拿不到全文时只传 model/effort；5) 换模型必须同步换提示词（见 skills/dsbot-model-routing）。

## 2026-12-13 23:23 · risk-caught · Muse Spark 1.3 Contributor：便宜是因为拿你的数据训练，且境内不可用
- 场景/我的做法：调研 OpenCode Go 三模型时，Muse Spark 1.3 Contributor 的 go 字段是 training:true / zdr:false / limited_regions:true；实测直连 403 RegionError，走代理后卡在「工作区需允许用训练数据的端点」。它的价格从 $1.25/$4.25 砍到 $0.10/$0.20，正是拿提示与输出换的。
- 用户反馈/结果：差点把它当成「能力强就该给主持用」
- 规则：凡是 Contributor/Free 档，先看 training 与 zdr 两个字段：会训练数据的档位绝不接私有内容（Zotero 原文、病历、家庭网络配置）；受限区域的模型不要放进常驻配置，只在代理+显式开关下临时用。

## 2026-12-15 10:16 · playbook · 判断该不该用某个模型：测单次成本，别只看单价
- 场景/我的做法：用户认为 Muse Spark 比 DeepSeek 便宜所以可以多用。实测：直连 403，走本机 Clash 7897 可通、工具调用正常；但同一问题的真实账单是 2362 token / 35.8 秒 / $4.75e-04，DeepSeek 是 $8.8e-05 / 1.8 秒——单价低但单次贵约 5 倍，因为它会把大量 token 烧在推理上。
- 用户反馈/结果：用户最终决定：先不接，保持现状。
- 规则：选型判据用『单次任务成本 + 耗时』，不是每 M token 单价。测法：同一 prompt（含 tools）分别打 /zen/go/v1/chat/completions，读返回里的 usage.opencode.list_cost 与 time_total 对比；注意 reasoning 型模型要给足 max_tokens（800 会被推理吃光、正文为空、finish_reason=length 是假失败）。另外：单价便宜但 reasoning 长的模型，在批量任务上反而更贵。

## 2026-12-15 10:48 · playbook · Zotero 同步报 Error 400 Cannot change attachment linkMode 的定位与修复
- 场景/我的做法：用户说 Zotero 同步报错。WebDAV 栈健康（guardian 全 OK、PROPFIND 401）。用 /Applications/Zotero.app/Contents/MacOS/zotero -ZoteroDebugText > /tmp/zotero-debug.log 重启抓日志，看到 Error 400 for item CEEMU3FA: Cannot change attachment linkMode，卡住整个数据同步。用 Zotero 自带 Run JavaScript 调 API 对比：本地 linkMode=imported_file(0)，服务器 imported_url(1)。用 Zotero 本地 API(127.0.0.1:23119，tools/.zotero_local_key + .zotero_local_sid) PATCH /api/users/12827726/items/CEEMU3FA 传 {"linkMode":"imported_url"}（必须带 If-Unmodified-Since-Version，否则 428），204 成功；随后自动同步 Done syncing，全库 synced=0 归零。
- 用户反馈/结果：用户只报了同步报错，没给报错原文
- 规则：1) 先分数据同步还是文件同步：看日志里有没有 api.zotero.org 的 400 与 webdav 请求；2) 抓日志用 -ZoteroDebugText 起进程，30 秒内会看到 Sync 流程，别等自动同步；3) 跨端 linkMode 不一致时以服务器为准，用本地 API PATCH 改本地，改前必须带 If-Unmodified-Since-Version；4) 改完查 items where synced=0 应为 0。

## 2026-12-15 20:53 · playbook · 让群组多人并行真正生效：规则必须写成「先 list_bots → 用 delegate_work 派人」的强制步骤
- 场景/我的做法：四个主持人的角色指令里明明写着自适应并发规则，但只有原则（「N≤4 全员上」），没写用什么工具怎么叫人。结果管理员读完后仍自己一个人把检索、写作、入库全干完，成员一直 idle。重写为强制协议后：第一个工具调用必须是 list_bots；按 N 定人数；用 delegate_work(to=..., goal=...) 一次把该派的人派齐；主持人只做拆分/口径/仲裁/汇总，不包揽执行活；回复第一句写明负载与派人。学习三组实测：Guide 首句「当前负载 6/20 → 本组上 2 人」，随后分别派 Rover 和 Notary 并行，两人回报后 Guide 汇总。
- 用户反馈/结果：（未记录）
- 规则：给群组装并发/分工机制时：1) 规则里必须点名工具 delegate_work 与调用顺序，不能只写原则；2) 必须写「先派活再自己干」和「主持人只做统筹汇总、不包揽执行活」；3) 写清每个成员适合接什么片、分片互不重叠；4) 同时更新主持人角色指令（主保障）和群公告（单行，备份）；5) 部署后必须用真实小任务实测：看主持人是否调 list_bots、是否 delegate_work 派人、成员是否并行干、首句是否写明负载。只写规则不实测等于没装。

## 2026-12-16 21:00 · playbook · 模型调用 Connect Timeout(10s) 的排查与自愈兜底
- 场景/我的做法：Bot 报 Code: TIMEOUT / Connect Timeout Error (attempted address: opencode.ai:443, timeout: 10000ms). 实测直连 5/5 HTTP 200（建连 0.2–0.4s），代理 7897 也通；DSH 的 llm-pi-ai retryPolicy 默认已重试 TIMEOUT/TRANSPORT 5 次。属偶发直连抖动，重试后仍失败才冒出来。
- 用户反馈/结果：（未记录）
- 规则：排查：先 curl --max-time 12 直连与 -x http://127.0.0.1:7897 各测 https://opencode.ai/zen/go/v1/models；查进程是否带代理环境（ps eww）。兜底：doctor.py 新增 check_network()：直连 TCP 不通且 Clash(127.0.0.1:7897) 能用时，用 open -a --env NODE_USE_ENV_PROXY=1 --env HTTPS_PROXY=http://127.0.0.1:7897 重启 DSH（Electron 44=Node 24.22，支持 NODE_USE_ENV_PROXY）；直连恢复再切回。另加：应用未运行且 20 分钟内有崩溃日志→自动重新启动。只对 DSH 传 env，不改全局 launchctl setenv。

## 2026-12-17 17:03 · playbook · 给 homelab 加一个新容器 + Caddy 路由的四步（不改 site.json）
- 场景/我的做法：给学习网页加登录同步：新起 stacks/study-api/（python:3.12-alpine + 标准库 http.server + SQLite，挂 /Volumes/NAS/Apps/study-progress），Caddy 在两份模板的 /lr/* 之前插 handle_path /{{play_secret}}/lr/study/api/* { reverse_proxy study-api:8000 }，用同源 Cookie。
- 用户反馈/结果：注册/登录/PUT 进度/GET 回读/未登录 401 全通过；play 与 dav6 两条域名都 200。
- 规则：步骤：① 建 stack compose 并 up（先验证 image 在本地）② 模板改两处（accelerator + ipv6）③ 已渲染文件同步插入真实 secret 的同样块 ④ 重启容器让配置生效。API 块必须在 static 块之前。

## 2026-12-17 17:03 · risk-caught · 两个 homelab 陷阱：render 漂移 + 单文件 bind 换 inode
- 场景/我的做法：① 跑 render.py 会把两份手改过的文件冲掉：ipv6 Caddyfile 的 play 端口 11503→11500、cloudflared 里的 dav4 域名消失——我立即从 /tmp 备份恢复了。② 用 Python write_text 改 stacks/edge/Caddyfile 会换 inode，导致 accelerator 容器里 /etc/caddy/Caddyfile 变成 "no such file"（单文件 bind mount 跟旧 inode）；docker restart 后恢复，而 ipv6 挂的是目录所以没事。
- 用户反馈/结果：两处都当场恢复/修复，服务没断。
- 规则：改 homelab 生成物前先备份并用 diff 对比 render 结果；发现手工漂移就恢复原状别硬覆盖。单文件 bind mount 的配置，改内容要么原地改写保持 inode，要么改完 restart 容器。

## 2026-12-17 18:52 · playbook · 一个书 → 学习网页的完整落地（多书书架 + 进度隔离 + CF 缓存）
- 场景/我的做法：把《口腔修复学》OCR 后的 502 页 PDF 变成 /lr/study/oral-prosthodontics/：413 节点 3 层目录（章→节→一、二、三），建了 books.json 书架、slug 命名空间进度（study:<slug>:/服务端 {books:{<slug>}}）、修了生成脚本两个 bug（同文件 SameFileError、notes 里误报 OCR 字样）、补了 4 处重复前缀并修回 1 处过度清洗。
- 用户反馈/结果：页面 413 节点全显示；dav6 与 play 都可访问；CF 缓存用 toc.js?v= 破掉。
- 规则：加新书：读 skills/zotero-book-study/SKILL.md → 从 PDF 目录页重建 toc.json（能到多深到多深，不编）→ build_study_site.py --check → 写入部署 → 给 toc.js 引用加 ?v= 版本。

## 2026-12-17 19:39 · playbook · OpenCode Go 2026-12-17 模型更新后的核对、登记与重新分配
- 场景/我的做法：供应商模型清单变成 4 个：deepseek-v4.1-flash(1214更新)、deepseek-v4.1-flash-fast（2倍价/1.6s/额度20）、hy4-flash、mimo-v2.6-flash（新，131k输出/多模态/额度60）；muse 已下线。实测带工具调用全通。DSH profile cordis.patch.yml 的 llm-pi-ai.models 更新后 list_bot_models 热生效。按用户要求：关键任务(主持/代码/核查) effort=max，其他 high；研究组从 10 人精简到 5 人（Scout/Forge/Scribe/Verifier/Sifter），移出 Ledger/Winnower/Miner/Gleaner/Culler，同步改主持人指令、Sifter 角色(筛选+抽取)与群公告。
- 用户反馈/结果：（未记录）
- 规则：1) 先 curl /zen/go/v1/models 拿真实元数据（limit/go.monthly_usage/training/zdr/limited_regions/成本）；2) 同一带工具请求测四模型看 time_total 与 usage.opencode.list_cost；3) 新模型写进 profile cordis.patch.yml 的 llm-pi-ai.config.providers.<id>.models（id/name/contextWindow/maxTokens/input/reasoningEfforts），删已下线模型，改前备份，改后 list_bot_models 复核是否热生效；4) update_bot 只传 model/effort，先试点再批量，改一个 list_bots 复核一个；5) 精简群成员用 update_group(remove_members=[...])，同步重写主持人指令里的成员表/分档与群公告（单行），删 Bot 只能由用户做；6) 经验全部落入 homelab/skills/<name>/SKILL.md 并软链到 ~/.agents/skills，docs/DS-BOT-TEAM.md 记名册与模型；7) GitHub 直连推不上就 git -c http.proxy=http://127.0.0.1:7897 push。

## 2026-12-17 19:45 · playbook · 学习站 AI 学习页 + 双向目录同步（2026-12-17）
- 场景/我的做法：study-api 加 /chat（cc-switch key + x-opencode-session + UA）、/annotations（Zotero 本地 API 需 Host: 127.0.0.1:23119 从容器访问）、/records、/note、/section；前端 AI 学习 tab（每节点 AI 按钮出题、划线出题、语音、错题回传 Zotero）；study_outline_sync.py 双向同步 PDF 书签↔toc.json（nohup 常驻，3s 轮询）。
- 用户反馈/结果：出题/判分/记录/写 Zotero 全部实测通过；v2 目录 1541 节点 5 层已上线并写进 PDF 书签。
- 规则：改 toc.json 的 watcher 必须同时重建 toc.js（否则网站不更新）；PDF 书签像原书书签（含「目录」/节点<50）要拒绝覆盖 toc.json。容器调 Zotero 本地 API 要加 Host: 127.0.0.1:23119。

## 2026-12-17 20:51 · failure · 学习站 AI 出题全 404：前端 API 基址多写一层 study
- 场景/我的做法：oral-prosthodontics/index.html 里 const API = new URL("../study/api/", location.href)；页面在 /lr/study/oral-prosthodontics/，../ 已到 /lr/study/，再拼 study/api/ 变成 /lr/study/study/api/ → /me /section /chat /records 全 404。用户表现为“AI 出题得不来”。Prober 外网黑盒实测确认前后端与 CF 均正常，只是前端 URL 错。
- 用户反馈/结果：Scriber 改为 new URL("../api/", location.href) 后浏览器实测：注册→点节点 AI→3 题→作答→判分→记录 全通，控制台 0 错误。
- 规则：前端同源 API 基址一律用相对当前页的 ../api/；改完用外网 URL 在浏览器实测按钮链路，并检查控制台 404；部署后让用户强制刷新旧缓存页。

## 2026-12-17 20:51 · playbook · 学习站登录页 + 名词解释/简答题题库（2026-12-17）
- 场景/我的做法：新增 /lr/study/login.html（登录/注册，?next= 跳回；书架页顶部也加入口）；口腔修复学学习页加第 5 个 tab「名词 / 简答」读 <slug>/quiz.json（按类型/章筛选、搜索、显示答案、已掌握同步进 quizKnown）。书里无自带题库（Prober 全文搜 0），用章节原文 LLM 生成 126 条（84 术语 + 42 简答，14 章×9）。
- 用户反馈/结果：浏览器实测登录+出题+判分+记录全通；题库 tab 显示共 126 条、126 卡渲染。
- 规则：新书模板已存 skills/zotero-book-study/templates/book-index.html 与 login.html；题库 JSON schema {type:"term"|"short",q,a,chapter,nodeId,page,source}；生成用章节原文并隔段抽检、勿编造。牙科材料学因 Zotero 附件 PDF 缺失暂缓，需用户给 PDF。

## 2026-12-17 23:05 · correction · 方案判定必须先大量检索既定做法，不能只照用户例子拍脑袋
- 场景/我的做法：做名词解释/简答题判定时，团队只按用户举的“xxx 是 xxx / xxx 指 xxx”句式加规则+LLM复核，没先查开源项目/论文里的定义抽取做法；用户批评并要求重新来：要看开源项目、网上的既定方案并大量搜索后再定。
- 用户反馈/结果：用户原话：“关于名词解释和简答题，你的算法也就是你怎么判定它是一个东西，不能光靠我说的呀。你要去看有什么开源项目告诉你，或者是网上的一些定这个方案的东西，你要去大量搜索呀。记住这个事儿，之后咱们弄什么事，你都要大量搜索再去定，不要瞎弄，知道吗？你重新来。”
- 规则：收到算法/判定/方案类任务：先走前置研究——multi_search/web_search 查既定做法+开源项目、domain_search 查论文、platform_search github 查现成实现；读选中的 1–3 个来源正文；写出“现状共识/开源实现/差异与采用方案”再动手；引用真实链接并说明验证；结论里区分查到的与推断的。

## 2026-12-18 16:05 · preference · 学习站自动化必须全自动长期运行（用户 2026-12-18 让记住）
- 场景/我的做法：用户明确要求：之后类似学习站自动同步/清理的工作全部自动弄好，不需要用户手动跑或点。已实现：MN 本地库 watcher 每 10s 读改动→网站自动更新→回写 Zotero 附件+WebDAV 推送；每次改动后清旧版本库（mn_version_cleanup.py 挂 watcher 循环，MN 关闭时清 BackupSnapshots_v4.sqlite+BackupStorage）；本地快照写 /tmp 用完即删；旧测试本/旧本和本地 .marginnotes 副本已清理只留 Zotero 附件。
- 用户反馈/结果：用户原话：「之后自动弄好，加入记忆」。
- 规则：以后同类自动化任务默认做到全自动（常驻 watcher/自启、自动清理、失败自愈），不要给用户留手动步骤；涉及系统权限时 Bot 自己用界面自动化点，仅密码留给用户；但清理/删除类操作先备份。

## 2026-12-18 16:57 · playbook · MN5 整体库：黄色名词卡 + 多根分组 + 新版替换旧本
- 场景/我的做法：用户要求学习站→MN 整体库中名词解释卡片为黄色、目录保持现状、在 MN 里分成不同思维导图。实测 ZHIGHLIGHT_STYLE 末位十六进制=颜色索引-1（1=Light Yellow…16=Light Purple），默认 2f；名词卡写 mbooks-annotation20 在 MN 中显示黄色填充。真子脑图（ZCHILDMAPNOTEID）离线生成拿不到持久化字段，改为同一学习集多棵根树：目录根不动，名词/简答分别收进根「名词解释」「简答题」。mn_build.py 的 build 与 build_from_mn 同时支持；watcher 跳过空的纯分组根，避免进网站目录/题库。流程：改 scripts/mn_build.py → 生成到 /tmp/study-sync-build → open -a "MarginNote 5" 自动导入（约 8-15 秒）→ 停 watcher、退 MN、备份 /tmp、删同名旧正式本与测试本、VACUUM、清版本库、重启回读 → 重启 watcher 观察 changed=True 与 Zotero/WebDAV md5 对齐 → 验证 /study/api/mn/<slug>。
- 用户反馈/结果：成功：口腔 1775 notes / 16 根（186 黄名词卡 + 46 简答），牙科 789 notes / 23 根（235 + 78）；助手分工上 Prober 的色值编码与多处 UI 实测证据是关键，Scriber 的导入/清库/回写验证闭环完成。
- 规则：以后新书/重生成 MN 整体库默认：名词卡 mbooks-annotation20，简答与目录 2f；目录章节根保持原样、名词/简答各自挂到同名根树；旧正式本与测试本在导入核对后彻底删除（先备份退 MN），版本库随 watcher 在 MN 关闭时清空；真子脑图列表切换暂不能离线生成，不要对外承诺。另：模板路径含空格时 sqlite3 不要用 file:...?mode=ro URI，直接传路径。

## 2026-12-18 17:48 · playbook · MN5 真子脑图主/子脑图（ZZINDEX 0x08000000）与同名旧本自动清理
- 场景/我的做法：用户否定多根树方案，要求主脑图（目录）+子脑图（名词解释框成一个整体）。Prober 从 WebViewerKernel 前端反出：子脑图根 = ZBOOKNOTE.ZZINDEX 带 0x08000000(134217728) 位；实测小库导入后根变 ZTYPE=1、ZZINDEX=134217729、MN 自动给成员卡片填 ZCHILDMAPNOTEID，主脑图下拉出现「名词解释」可切换。mn_build.py 增加 CHILD_MAP_BIT：build()/build_from_mn() 对根【名词解释】【简答题】写 ZZINDEX=bit|序号，卡片以该根为父节点用 ZMINDLINKS 挂其下；目录章节根不动。重做两本：口腔 1775（1541+2+232；186 黄卡/46 简答）、牙科 789（474+2+313；235/78），旧本自动删。另新增 scripts/mn_duplicate_cleanup.py 接入 watcher（仅 MN 未运行时）：同名本保留 ZDATE 最新且有内容一本，删除其余并备份到 /tmp/mn_dup_cleanup_backup（只留 2 份）；zotero_mn_writeback.trigger_sync() 找不到窗口时先 activate Zotero 再重试。流程：生成 /tmp → open -a 导入（避免重复 open 防弹替换/合并对话框）→ 关 MN → watcher 自动删旧同名本/版本库 → 回读验证 ZZINDEX 与 ZCHILDMAPNOTEID → 检查 Zotero/WebDAV md5。
- 用户反馈/结果：成功：真子脑图在 MN 顶级「主脑图」下拉出现并可切换、名词解释子脑图里 235/186 张全是黄色卡；watcher 自动清理掉旧正式本（日志 keep_pk 48/49）且不误伤示例本；修复后回写 syncTriggered=True，口腔/牙科本地与 WebDAV zip md5 对齐；此前多根树方案作废，教训是源码字段必须用真实导入+UI 验证。
- 规则：以后新书/重生成 MN 整体库默认：目录根不动；名词解释/简答各作为一个子脑图根（ZZINDEX=0x08000000|序号，卡片以根为父节点挂在 ZMINDLINKS 下，分类全挂到同名根）；名词卡 mbooks-annotation20 黄、其余 2f。不要让卡片散成根级；不要用多根树替代真子脑图。同名旧本交给 watcher 在 MN 关闭时自动清（只留 ZDATE 最新有内容本，保留示例本）；覆盖导入后旧本清掉再回读。Zotero 同步按钮找不到窗口时先 activate 再点。

## 2026-12-19 09:43 · playbook · 可移植手动同步工具：Zotero 本地 API 写操作必须带 Server-ID + 直推 WebDAV
- 场景/我的做法：另一台 Mac 无 DSH/NAS 路径假设，做单文件 manual_sync.py（仅标准库）：复制 MN 库+wal/shm 解析所选学习集→模板重建 .marginnotes（保留黄色名词卡与 0x08000000 子脑图根）→~Zotero/storage 按标题找同名附件并备份→Zotero 本地 API authorize/upload/register 同一附件→AppleScript 点同步→直写 /Volumes/NAS/WebDAV/zotero/<key>.zip+.prop（可用 ZOTERO_WEBDAV_DIR 改）→MN 退出时清理同名旧本与版本库。本机实测牙科附件 9FXTY7VQ 两次 md5 65bc→94c3→cf44，云端 prop/zip 一致。
- 用户反馈/结果：端到端可用；实测两个坑：只带 Zotero-API-Key 写操作报 428 Zotero-Server-ID not provided，Server-ID 在 Zotero zotero.sqlite 的 settings(localAPI,serverID)；仅触发 Zotero 同步不会重传被本地 API 覆盖的附件到 WebDAV（云端 prop 仍旧），必须直写 zip/prop 或保证云端目录可达。
- 规则：以后本机 Zotero 写操作统一读 key + zotero.sqlite settings.localAPI.serverID；改附件后若云端要更新，直接写 WebDAV zotero/<key>.zip 与 .prop（zip 内同名文件；prop 为 mtime+md5），别只依赖「与 zotero.org 同步」。

## 2026-12-19 09:50 · playbook · 用户偏好总集 v2 与换机一键复现（USER-PROFILE + bootstrap 装画像/日志/homelab 软链）
- 场景/我的做法：用户要求把全部对话里的喜好/要求/禁止整理进记忆并同步 homelab，让另一台电脑 clone 后一模一样。做法：Sleuth 汇总 USER-PROFILE v1 + profile-log 214 行 + 记忆 + skills 规范 → user-prefs-master.md（52 条，硬性36/偏好16）；Inker 重写 agent/USER-PROFILE.md 为 v2（11 主题183行）；主持人用 bot_remember(scope=team,always) 写 4 条硬性摘要；改 install/bootstrap.sh 增装 ~/.dsh/USER-PROFILE.md、~/.dsh/profile-log.md、~/.dsh/homelab→$ROOT；AGENTS.md/README/user-profile/deliverable-conventions/verification-habits 路径统一 ~/.dsh/...；补链本机缺失 4 个 skill（definition-extraction、marginnote-sync、short-answer-generation、zotero-book-study）。验收：bash -n；临时 HOME 复制仓库跑 bootstrap → ~/.dsh 4 软链 + 15 skill 软链；git push 走本机代理 -c http.proxy=http://127.0.0.1:7897（直连被 hosts 挡）。
- 用户反馈/结果：一次性通过；换机同步链路补齐：clone 任意目录 + bootstrap = AGENTS/画像/日志/15 skill。相关：DS Bot 名册/记忆/密钥、/etc/hosts ::1 不在仓库，需手工。
- 规则：以后要「新电脑跟我一模一样」：git clone → bash install/bootstrap.sh → 验证 ~/.dsh 下 AGENTS.md/USER-PROFILE.md/profile-log.md/homelab 4 个软链与 ~/.agents/skills 与仓库 skills 数一致；仓库文档统一写 ~/.dsh/... 路径而非固定 clone 位置。偏好只能从已有证据汇总，不编造；硬性/偏好分栏；写进 USER-PROFILE 后同步写入 team memory（重点 3-5 条即可）。改动只提交本任务文件，别混入他人未提交工作。

## 2026-12-19 10:17 · playbook · MN5 把 PDF 挂进学习集并生成摘录坐标：大 PDF 用 MN 文档 ID（侧车 .<pdf>.md5），不是文件 MD5
- 场景/我的做法：mn_build.py/manual_sync.py 写 ZBOOK/ZBOOKCONFIG/ZTOPIC.ZLOCALBOOKMD5/note ZBOOKMD5+ZSTARTPAGE/ZENDPAGE+ZSTARTPOS/ZENDPOS(ZHIGHLIGHT_TEXT)；PDF 复制到 MN 容器 Data/Documents；pdf_meta 优先读 .<pdf>.md5 侧车，其次内置两本映射，再否则标准 md5*2（ZMD5=长 ID 前 32 位）。大 PDF(>100MB) MN 文档 ID 与文件 MD5×2 不同；用错会主题 ZLOCALBOOKMD5 与 ZBOOK 不一致、学习集文档 tab 空白。watcher note_text 只取 ZNOTES_TEXT，不能回退 ZHIGHLIGHT_TEXT（否则目录节点全变卡）。
- 用户反馈/结果：实测两本：口腔 1775 notes(1541+2+232)/牙科 789(474+2+313)，卡片字段缺失 0，文档 tab 显示 PDF；本机附件/WebDAV zip md5 对齐。
- 规则：以后生成含 PDF 的 MN 快照：先读 Documents/.<PDF文件名>.md5 侧车；没有就先让 MN 打开 PDF 一次生成侧车（或加映射），别假设 ZMD5LONG=文件md5*2；ZNOTES_TEXT=正文、ZHIGHLIGHT_TEXT=摘录分开；页/坐标用 PyMuPDF 验证。

## 2026-12-19 11:13 · playbook · MN 卡片摘录在整本 PDF 内重定位
- 场景/我的做法：题库/卡片的页码是出处概览页，直接用该页搜 evidence 会把坐标 fallback 到页首错误段落。改为 PdfLocator.locate(search_all=True)：全 PDF 精确搜 evidence，失败再试 20/12/8 字前缀与 12/8 字滑窗（步长 4）就近原页，再取 bbox；写回 ZSTARTPAGE/ZENDPAGE/ZSTARTPOS/ZENDPOS/ZHIGHLIGHT_TEXT。两本 545 卡全部重算命中，261 卡页码变化，UI 403 页看到正确黄高亮。
- 用户反馈/结果：用户要求名词卡显示无前缀名词标题、点开能在 PDF 对应位置看到黄色原文高亮；简答卡是否去前缀待确认。
- 规则：卡片摘录依赖页码前，先全 PDF 搜原文并验证 bbox；重定位后同步更新 MN 主库与 .marginnotes 快照再回写 Zotero/WebDAV。

## 2026-12-19 13:35 · playbook · MN解释note直接写主库并回写快照
- 场景/我的做法：在每张名词/简答卡下挂黄色解释note（ZNOTES_TEXT=a、ZHIGHLIGHT_TEXT=证据原句、父=卡ZMINDLINKS、ZCHILDMAPNOTEID=子脑图根noteID），卡背追加[解释](marginnote4app://note/ID)；落库流程：备份→退出MN→单事务INSERT+重排有子节点ZZINDEX为1..K→integrity_check→重启MN；watcher导出explains并由build_from_mn回写Zotero/WebDAV。
- 用户反馈/结果：545卡全部生成（口腔232/牙科313），Zotero+WebDAV md5一致，MN UI可见解释卡；口腔9张证据未命中只建note不写坐标。
- 规则：改MN主库必须退出MN并备份；带解释链接的卡片正文不能用 in 判断清空，只有 startswith('marginnote4app://') 才清空。

## 2026-12-19 14:23 · risk-caught · MN 重开后会改写解释 note 的样式：活库 2f、快照 20 不一致
- 场景/我的做法：13:28 用 patch_live.py 写活库：232 条口腔解释 note 设 ZHIGHLIGHT_STYLE=mbooks-annotation20（黄）。重启 MN 后 14:00 回查活库：232 条解释 note 全部变成 mbooks-annotation2f（淡紫，ZNOTE_DATE 仍是写入时刻），而 build_from_mn 重建的回写快照/Zotero 附件仍是 20（232 条）。UI 点「解释：比色」→ 文档位置 P133 → 跳到 PDF 并高亮，但颜色是淡紫（RGB≈207,175,227）不是黄。
- 用户反馈/结果：用户要求解释高亮标黄；快照对、活库错，不能只看快照 md5/JSON 就报通过。
- 规则：直接改 MN 活库后必须退出重开 MN 再回读 ZHIGHLIGHT_STYLE；发现 MN 会重写 ZTYPE=256 子 note 样式时，修复方案要先实测能否保持颜色，别按 20 写完就宣称黄高亮。

## 2026-12-19 15:44 · playbook · MN 解释 note 重开变淡紫 + 幽灵本清理
- 场景/我的做法：直接给已有正式本补 ZTYPE=256 解释 note，重开 MN 后 ZHIGHLIGHT_STYLE 从 annotation20 变回 annotation2f；SQL 删测试本后学习库仍显示幽灵本
- 用户反馈/结果：整本用 mn_build 重新生成（全新 UUID、解释 note 挂卡片下）导入后 20 保持；幽灵来自 mindbooks_uistatus.mdb plist 里残留的旧 topic UUID
- 规则：改 MN 卡片样式要整本重建导入而不是补字段；删测试本后若 UI 有幽灵，备份并清理 mindbooks_uistatus.mdb 中旧 UUID；详见 skills/marginnote-sync/SKILL.md

## 2026-12-22 10:01 · playbook · M1 Pro 无头降级 macOS 26→15（DFU 指定 IPSW）
- 场景/我的做法：目标：2021 款 MacBook Pro M1 Pro/Max（MacBookPro18,1–18,4）无显示器从 macOS 26/27 降到 15。步骤：1) 宿主机需另一台 macOS 14+ Mac、USB-C 数据线（非雷雳 3）、联网、60GB 空间；目标机关查找我的 Mac/退 Apple 账户、接电源；2) 下载 15.6.1 24G90 IPSW（16.8GB，Apple CDN 直链，ipsw.me 2026-12-22 核四型号 signed=true；15.6.1 是最后可 DFU 的 15.x，最新完整安装器是 15.8.5，装完再升级）；3) 目标机按住电源 10 秒关机；4) 接 DFU 口（机身左侧最靠外 USB-C，其它口清空）；按一下电源，立即同时按住 左Ctrl+左Option+右Shift+电源 约 10 秒，松开三键只留电源，继续按 ≤10 秒到宿主机 Finder 出现 Mac DFU 模式（目标机全程黑屏正常）；5) 宿主机按住 Option 点 Restore Mac… 选 15.6.1 IPSW（不按 Option 会装最新版），等 10–30 分钟；6) 装完进 Setup Assistant，必须临时接一块真显示器+键鼠一次（HDMI 虚拟头只骗系统有屏，看不到画面），过完后开远程登录+屏幕共享再拔屏；7) 常驻防睡 pmset -c sleep 0 disksleep 0 displaysleep 30 womp 1 autorestart 1。为什么：安装/恢复不需要显示器，会卡是合盖睡眠或没人过 Setup Assistant；U 盘+Recovery 要屏选启动盘，EACS 不降版本，startosinstall 需本地管理员/SecureToken 且仍进 Setup Assistant。
- 用户反馈/结果：用户问 M1 Pro 无头从 26 降 15 是否因无显示器卡进度条；追查 Apple 108900、Addigy 2025-12-31 指南、Apple Configurator 指南、ipsw.me API、clamshell.dev、Apple 102501/102655/102551/ADE 自动推进文档。新增核验：2021 款四个机型 15.6.1 IPSW 均 signed；Finder 恢复指定 IPSW 需 Option+Restore；15.8.5 只有完整安装器。
- 规则：无头降级 Mac 首选 DFU Restore 指定已签名 IPSW；无显示器不是卡进度条原因，查宿主机休眠/VPN、线材（非 TB3）、DFU 口、激活锁；Setup Assistant 是唯一必须真屏的环节；恢复前关查找/退账户并备份。

## 2026-12-23 13:10 · playbook · MN 学习本卡片去「简答：」前缀（SQL patch + watcher 回写）
- 场景/我的做法：备份主库 → osascript 退出 MarginNote 5 → 事务 UPDATE ZBOOKNOTE SET ZNOTETITLE=substr(ZNOTETITLE,4), ZNOTE_DATE=time.time()-978307200, Z_OPT=Z_OPT+1 WHERE ZNOTETITLE LIKE '简答：%'（口腔46/牙科78）→ integrity_check → 重开 → 复制库校验 → mn_sync_watch.py --once 触发 JSON/snapshot/Zotero/WebDAV 回写。同步改 mn_build.py build() 与 build_from_mn() 去掉前缀。
- 用户反馈/结果：用户明确卡片标题不带类型前缀；实测重开保留，2007/1103 笔记数、annotation20/2f 颜色数不变；NAS JSON 前缀 0；site/源站无前缀。
- 规则：以后增删卡片前缀类字段：先备份+退出 MN，只改 ZNOTETITLE，watcher 靠子脑图根判类型（不靠前缀）；改后必跑 --once 并查 mn/*.json、Zotero 附件 mtime/md5、WebDAV zip。

## 2026-12-23 13:10 · playbook · MN5「目录→转化成脑图」原生按钮实测入口与 DB 字段
- 场景/我的做法：打开 PDF → 顶部书本图标开目录视图 → 底栏左侧 … → 转化成脑图 → 弹窗确认是。生成根 ZTYPE=256 ZZINDEX=4096 + 目录节点 ZTYPE=6 ZZINDEX=20480，ZMINDLINKS 子节点 UUID，ZTOPIC.ZFORUMOWNER.bookGroupNotes[docmd5×2]={noteid,tocEntrySources,tocNoteIds}；再点一次幂等无新增。
- 用户反馈/结果：测试本 toc-test 6页8书签验证；正式本无 bookGroupNotes，直接点会重复（推断，未实测）不可直接点。
- 规则：新书目录骨架交给 MN 原生生成；正式本要切换必须重建（去旧目录节点再点）。点击用 /tmp/scriber_20261223/click2，不靠 System Events。

## 2026-12-23 13:10 · preference · 卡片标题不带类型前缀
- 场景/我的做法：名词解释卡标题=名词本身，简答卡标题=题干本身；MN 与网站一致，不写「名词：」「简答：」「名词解释：」。
- 用户反馈/结果：用户 2026-12-23 要求去掉简答卡「简答：」前缀；12-19 已定名词卡去前缀。
- 规则：生成或同步任何卡片/题库标题时默认不加类型前缀。

## 2026-12-23 13:47 · playbook · 物质卡上线：学习站材料卡 tab + MN 第三子脑图「物质」+ 重存后正文漂移
- 场景/我的做法：12-23 给 dental-materials 学习站加 materials.json/assets + 物质卡 tab（详情/筛选/搜索/图片放大），并用 mn_build 在牙科本加第三子脑图根 物质（annotation22 浅蓝，20 卡，ZZINDEX 134217731），新本 1124 notes；旧本/测试本与 uistatus 一起清掉后重开校验。
- 用户反馈/结果：失败点：全新导入的蓝色卡重开 MN 后 ZTYPE 256→5，正文从 ZNOTES_TEXT 漂到 ZHIGHLIGHT_TEXT，watcher 只读 ZNOTES_TEXT 会把 20 张物质卡正文同步成空；launchd 的 mn-sync 读容器 DB 报 PermissionError。
- 规则：物质卡流水线：materials-cards.json（+candidates name_en）→ NAS dental-materials/materials.json + assets/materials + index.html 物质卡 tab；MN 用 mn_build.py 加 物质 root（0x08000000|3）/annotation22，不建解释 note；watcher 保留特例 if not content and t=='material': content=excerpt；导入后退出 MN 删旧本+uistatus 旧 UUID，重开验证 口腔 2007/牙科 1124；launchd TCC 报错就 bootout 后 nohup 跑 Application Support 副本并同步脚本副本。

## 2026-12-23 13:47 · failure · mn-sync launchd 读 MN 容器 DB 被 TCC 拒：Operation not permitted
- 场景/我的做法：launchctl bootstrap com.mossdock.mn-sync 后进程 95919 立即报 PermissionError: [Errno 1] Operation not permitted: …/MarginNotes.sqlite，日志 /tmp/mn_sync_watch.err。
- 用户反馈/结果：launchd 的 Python3.9 没拿到容器目录 FDA；同一脚本在当前 shell nohup 起就正常读库（95945）。
- 规则：不要反复重载 LaunchAgent；bootout 后用当前会话 nohup python3 <Application Support>/mn_sync_watch.py --watch 起，并确认日志出现 watching 与 changed=False；改动 mn_build/mn_sync_watch 后先 cp 到 Application Support/study-sync/scripts 再起。

## 2026-12-23 14:07 · playbook · 物质卡 20→83：学习站 + MN 物质子脑图 + 全链路同步
- 场景/我的做法：materials-cards.json 83 张→ 合入 candidates 的 name_en/aliases 写回 NAS materials.json + 全量复制 assets/materials 95 文件 → index.html 图片加 ?v= → mn_build.py 重建牙科快照（1186 notes，Z_PK78）→ quit/backup/import → 删旧 topic 76 → 重开校验 → watcher--once + trigger_sync。
- 用户反馈/结果：成功：线上 83 卡/13 chips/两图/搜索/分类全过，图片 83 URL 全 200；MN 牙科 20 类 548 / 22 类 83 / 2f 类 555，口腔 2007 不变；Zotero 9FXTY7VQ md5 f51fbfadc8eee02ad2a1dae1375b157d 与 WebDAV .prop 一致。期间修了口腔/牙科 index.html 的 SLUG 取错位 bug 和 toc-test 复活。
- 规则：以后扩展物质卡：先合 name_en/aliases 再发布 materials.json（card_count 同步）；图片必带版本查询串；重建 MN 用 mn_build.py --slug dental-materials，导入后核对 20/22/2f 三色计数与口腔 2007 不动；同步后核对 JSON stats、Zotero 附件 md5 与 WebDAV prop hash 三者一致。

## 2026-12-23 14:07 · failure · MN 测试本 toc-test 删 DB 后仍复活：uistatus plist + Documents PDF 未清
- 场景/我的做法：只删 ZTOPIC/ZBOOKNOTE/ZBOOK/ZBOOKCONFIG 后，MN 重启反复生成 toc-test（Z_PK 77、79，0 notes）。根因：mindbooks_uistatus.mdb 里 TopicStatusMap/BookViewStatus key CBDAE0FB-E98F-4777-8A22-A0F65091CB35 → md5 a23984…，MindMapScrollPosEx 同理；且 Documents/toc-test.pdf 与 .md5 侧车还在，MN 启动/打开文档会重建 topic。
- 用户反馈/结果：清完 DB 仍复活；改用 UID 解引用 plist dict 删键/值含 a23984/CBDAE0FB/2CB326EA 的 7 对 + 删 Documents 里 toc-test.pdf 与侧车后，重开只剩 口腔/牙科/引导 三本。
- 规则：以后删 MN 测试/临时本必须四件套一起清：ZTOPIC/ZBOOKNOTE/ZBOOK/ZBOOKCONFIG 行 + mindbooks_uistatus.mdb 所有引用该 topic UUID 与 PDF md5 的键值对（plistlib.UID 解引用，NS.keys/NS.objects 成对删）+ Container Documents 里对应 PDF 与 .md5 侧车 + 备份在前；重开 2 次校验不复活。

## 2026-12-23 15:03 · playbook · MarginNote 正式本目录切换为原生「转化成脑图」标准流程
- 场景/我的做法：2026-12-23 把口腔/牙科两本正式本目录从 mn_build 手写 ZTYPE=256 换成 MN 原生 ZTYPE=6：1) 备份主库+wal/shm+uistatus+JSON+Zotero 附件；2) mn_build.py --slug <slug> --out /tmp/x.marginnotes（默认 skip_toc，只导卡片+组根）；3) open -a MarginNote 5 /tmp/x.marginnotes 得新 topic，SQL 删旧同书本(ZBOOKNOTE by 旧 ZTOPICID + ZTOPIC + uistatus plist 含旧 UUID 键值对)，重开 MN；4) 点顶部「打开的书」→底栏…→转化成脑图→是；5) watcher --once 同步 JSON/Zotero/WebDAV。验证用 toc_native_baseline_20261223.json 对比 title/level/page 多重集+DFS 序列：口腔 1543/1543 全等，牙科 473/474（1 条 MN 去尾分号）。
- 用户反馈/结果：口腔停在主脑图时 MN 自建 4096 根且 16 个一级章正确；牙科停在「物质」子脑图时 MN 不建根、把 21 章混进物质根、ZZINDEX=16384，需退出 MN 后 SQL 新建 4096 根并移挂、改 bookGroupNotes.noteid、ZTOPIC.ZMINDLINKS、Z_PRIMARYKEY Z_MAX，重开 UI 验证。
- 规则：验收：目录节点 ZTYPE=6 且 ZSTARTPAGE not null；ZZINDEX 16384/20480 都接受；根 4096 不进 nodes；watcher 顶层 parent 置 None。不适用：旧手写目录本（无 bookGroupNotes）不要直接点转化成脑图；不适用：不备份不退出 MN。

## 2026-12-23 15:03 · failure · MN 转化成脑图挂进子脑图根 + ZTYPE=6 一码两用
- 场景/我的做法：12-23 牙科本上次使用停在「物质」子脑图，MN 原生转化把 21 个章节点直接接进物质根（ZMINDLINKS=21章+83卡），bookGroupNotes.noteid 指向物质根，目录节点 ZZINDEX=16384 而非测试本的 20480。旧版物质卡也曾是 ZTYPE=6，watcher 只按 ZTYPE=6 判目录会混入。
- 用户反馈/结果：Prober 验证脚本(verify_toc_native_20261223.py)假设 ZZINDEX=20480 和 ZTOCENTRY 表，实际 MN 5.0.4 无 ZTOCENTRY，且子脑图落点 ZZINDEX=16384，脚本会误报。
- 规则：watcher 目录判定必须 ZTYPE==6 且 ZSTARTPAGE is not None；校验脚本同时接受 16384/20480，不查 ZTOCENTRY；转化前先让 MN 回到主脑图（左上「主脑图」下拉选主脑图）或转化后检查 bookGroupNotes.noteid 是否 4096 根，否则按修复脚本移挂。

## 2026-12-23 15:03 · risk-caught · mn-sync LaunchAgent TCC 越权失败，watcher 用双 fork setsid 启动
- 场景/我的做法：launchctl bootstrap com.mossdock.mn-sync 后 launchd 进程读 MarginNotes.sqlite 报 PermissionError: Operation not permitted（无 Full Disk Access）；普通 nohup & 也会在工具命令结束时被回收。
- 用户反馈/结果：Python 双 fork + os.setsid + 重定向 stdout/stderr 后 exec python3 mn_sync_watch.py --watch，进程脱离工具会话存活（本次 pid 3033）。
- 规则：此机重启后 watcher 需手动启动或在系统设置给 Python 授权 FDA 后再 bootstrap LaunchAgent；不要反复 bootstrap 失败 agent。

## 2026-12-23 17:10 · failure · MN 物质卡内嵌图 v2：ZMEDIA_LIST 写了也不显示（v2 UI 验收失败）
- 场景/我的做法：按 Prober patch notes 给 mn_build 加 ZMEDIA+ZMEDIA_LIST（fe3fdd5），离线校验 29/29 全过；导入 MN 5.0.4 后学习集不列出。定位：topic.ZMINDLINKS 顶层必须指向 ZTYPE=256 脑图节点，指向 ZTYPE=6 卡片则笔记在库但不计入。手工补 256 根节点后学习集可见（9 个），卡片 893 字完整，但脑图卡片/行内编辑/卡片编辑器均不显示结构图与产品图。再查：ZMEDIA_LIST 是评论媒体的派生缓存（添加文本评论后 app 会把它清空，ZNOTES 写 NSMutableArray[NSMutableDictionary{type:'TextNote',text}]），显示图片应是评论对象 PaintNote{type:'PaintNote', paint:md5, size:NSValue}（文档推断，全库无实物）。手工塞猜测 PaintNote 后脑图右栏空白，已还原备份。正式 80/81 未动。
- 用户反馈/结果：离线字段校验 ≠ UI 显示验收；ZMEDIA/ZMEDIA_LIST 只证明媒体入库，不证明卡片会渲染图片。
- 规则：后续作 MN 快照验收必须包含『导入→重开→在脑图卡片背/卡片编辑器看到图片』；在 PaintNote bplist 格式被 MN 亲手插入的评论图片证实前，正式同步用 mn_build --no-media，不要宣称内嵌图已可用。；测试本 ZMINDLINKS 只能连 ZTYPE=256 节点（否则学习集列表不计）。

## 2026-12-23 17:33 · success · MN5 图片评论 PaintNote 黄金样本：只有 编辑器「…→粘贴」有效
- 场景/我的做法：在测试本 topic 83 的卡片编辑器里：Preview 打开 bis-gma.png→⌘A→⌘C→编辑器底部「…」→粘贴 → 评论区与卡背都出现结构图。解析 DB：ZNOTES 是 NSKeyedArchiver bplist，NSMutableArray 内含 {type:'PaintNote', paint:'5cd556e0…', size:NSValue{NS.sizeval:'{300, 300}', NS.special:2}}；paint == ZMEDIA.ZMD5 == md5(ZDATA 内 NS.data)（MN 把 300×300 P PNG 1797B 重编码成 300×300 RGBA 5873B）；ZMEDIA_LIST='5cd556e0…-'；Z_PRIMARYKEY Media Z_MAX 319→320。无效路径：评论输入框直接⌘V、Finder 拖拽、照片库（TCC 拒绝）。黄金样本存 _work/mn_golden_paintnote_20261223/。另外已把 mn_build.py 的 with_media 默认改回 False（CLI --with-media 才开），运行副本同步、watcher 重启后 changed=False。
- 用户反馈/结果：（成功）取得了可复刻的 PaintNote 结构
- 规则：MN 图片评论走 编辑器「…」→粘贴；zoid ZNOTES NSMutableArray 里添 {type:'PaintNote',paint:md5(ZMEDIA bytes),size:NSValue{NS.sizeval:'{w, h}',NS.special:2}}。待 v3 验证前，with_media 默认保持关。

## 2026-12-23 18:09 · failure · MN 一条评论放两张 PaintNote：只显示第一张
- 场景/我的做法：v3 测试本：卡片 ZNOTES 用 NSKeyedArchiver NSMutableArray 放 2 个 PaintNote（结构图+产品图），导入后学习集可见、结构图正常显示；产品图不显示（脑图区中央一直转圈）。v3 原字节（产品图 124006B）被 app 外置到 MarginNotes.sqlite.files/<md5>（ZDATA 置 NULL）；v3b 把产品图重编码为 560x420 JPEG 24.7KB 内联 ZDATA，仍只显示第一张。app 打开编辑后只给第一个 PaintNote 加 mnCommentId/mnCommentDisplay，评论计数=1。
- 用户反馈/结果：Coach 指令：测试本 UI 不过就不上正式 80，已停止并回报
- 规则：ZNOTES 的 PaintNote 多图结构尚未验证：一条评论数组里放 2 个 PaintNote 只渲染第一个；要补第二张图需另取「第二条评论」的黄金样本（app 自己写入的 mnCommentId 分组），不要仅凭数组推断

## 2026-12-23 19:07 · playbook · Marginnote 物质卡多图内嵌：v5 配方与正式牙科 70 卡写入
- 场景/我的做法：v2 (ZMEDIA_LIST only) 不显示图；v3 (PaintNote+JPEG) 只显示结构图；v5 = 产品图转 PNG + 每条 PaintNote 带 mnCommentId(UUID)+mnCommentDisplay{v:1,collapsed:False} + ZMEDIA_LIST 列两条 paint + 新 ZTOPICID → 结构图与产品图都显示且重启持久。用于正式 topic 80：83 张 annotation22 物质卡中 70 张写入 ZNOTES/ZMEDIA_LIST，新增 ZMEDIA 81 行，Z_PRIMARYKEY Media 修正 414，integrity ok，重开牙科 1187 / 口腔 2010 不变。
- 用户反馈/结果：Coach 验收通过，UI 搜索 Bis-GMA 两图可见；watcher changed=False 三端 md5 未变（同步快照仍无图）。
- 规则：步骤：读 mn_image_v3_20261223/install_formal_dental_images_20261223.py；先 quit MN + cp 备份 MarginNotes.sqlite* 和 .files 到 ~/Documents/学习站同步备份/<ts>-pre-formal-images；确认 annotation22 的 83 张 title 匹配；产品 960×720 JPG→PIL convert RGB→PNG；ZNOTES = NSKeyedArchiver bplist NSMutableArray of {type,PaintNote,paint,size,mnCommentId,mnCommentDisplay}；ZMEDIA 行用 make_media_zdata(raw)；Z_PRIMARYKEY Media=MAX(Z_PK)；重开后 DB 查 70 张 ZNOTES/1187 notes，UI 搜索 Bis-GMA。验证失败就 cp 备份回去。不适用：如果产品图仍用 JPEG 或复用旧 ZTOPICID（会弹替换/合并）。

## 2026-12-23 19:07 · failure · MN 清理测试本时别只删 ZTOPIC/ZBOOK：app 会按 freed Z_PK 自建幽灵本
- 场景/我的做法：清理 topic 82–90、ZBOOK 25、ZBOOKCONFIG 55/59 并重算 Z_PRIMARYKEY 后，重启 MN 又自动建了 Z_PK 82 'Bis-GMA-image-embed-test'（ZMINDLINKS NULL、0 笔记），来自已删 ZBOOK 25 的残留状态；另外重开首屏脑图右栏空白只见蓝虚线，切学习集再切回→脑图▾→主脑图即恢复，不是数据坏。
- 用户反馈/结果：清理后牙科 1187/70 张带图仍好，学习集剩 3 本 + 4 张历史版本灰卡。
- 规则：清理前先备份；清理后必须重开并在 DB 确认是否又生成了测试 topic（查 ZTOPIC 是否有非 80/81 的新行）并二次删除；同时清 mindbooks_uistatus.mdb 的 TopicStatusMap/BookViewStatus 键，否则残留。验证：重开后 ZTOPIC 只应 16/19-25/80/81，dental 1187、70 张 ZNOTES、口腔 2010。

## 2026-12-23 19:20 · success · mn_build v5 配方并库：默认带图，Zotero+WebDAV 快照带图落地
- 场景/我的做法：把 v5 PaintNote 配方（产品 JPEG→PNG 原尺寸、每条 mnCommentId 大写 UUID+mnCommentDisplay{v:1,collapsed:False}、ZMEDIA_LIST 只列真实 paint）搬进 mn_build.py 的 build() 与 build_from_mn()，两条路径默认 with_media=True、--no-media 保留；口腔无 materials 配置自动零媒体。from-mn 用 dental-materials.json 重建牙科：24,776,704B md5 2577a1ace30d30cbb0bfcf6af2f8fbd4，1187 notes / ZMEDIA 179 / 70 卡 106 PaintNote（36 双 34 单）/ 13 无图卡保持模板占位；离线脚本 ALL_PASS（与活库 70 卡 paints、83 卡 ZMEDIA_LIST 零差异）。update_from_snapshot 强制回写 9FXTY7VQ 与 WebDAV（zip 内文件同 md5），prop hash 同步；运行副本同步、watcher 重启后 --once 两本 changed=False。
- 用户反馈/结果：离线结构与活库一致；Zotero/WebDAV 附件已换成带图版。
- 规则：以后物质卡带图走 mn_build 默认（v5）；from-mn 必须用对应书的 JSON，写完先 verify_v5_snapshot.py ALL_PASS 再 update_from_snapshot；JSON 不变时 changed=False 属正常，需手动 update_from_snapshot 强推。

## 2026-12-23 23:09 · playbook · 全机文明交接：GitHub 装大脑 + NAS 存身体（2026-12-23）
- 场景/我的做法：2026-12-23 全机交接：读 493 个 DSH zstd 会话、65 个 Codex rollout、CC Switch/Codex/Claude/DSH 配置，产出 docs/AI_HISTORY_DSH*.md、AI_HISTORY_CODEX.md、WORKFLOW_CATALOG.md、USER_THINKING.md、CONFIG_BACKUP.md、MACHINE_INVENTORY.md、RESTORE_MATRIX.md、AI_START_HERE.md；machine/ 为脱敏配置模板；新增 backup_machine_config.sh / restore_machine_config.sh / backup_civilization.sh；NAS 全量备份 48G（home 23G + Library 22G + 9 个 Docker 卷 3.3G）。
- 用户反馈/结果：用户要「像文明传承」：所有电脑资料、AI 聊天史、配置都尽可能留下；换新 Mac 时对一个 AI 说一句「读 AI_START_HERE.md 然后照它部署这台电脑」。
- 规则：playbook：新机 clone https://github.com/wzs2004/mossdock-homelab.git → 读 AI_START_HERE.md → bash install/bootstrap.sh → python3 scripts/render.py --check → bash install/restore_machine_config.sh --dry-run/--apply（填 18 个 <REDACTED:...> 占位符）→ 挂 /Volumes/NAS → docs/RESTORE_MATRIX.md 恢复 home/Library/docker-volumes。全量备份：bash scripts/backup_civilization.sh <DEST>。坑：openrsync 不认 --sparse 且遇 unix socket 报 mkstempsock（加 --no-specials）；Docker.raw 228G 逻辑 12G 实占，rsync 会写爆、跨卷 cp 0.4MB/s，必须排除后改用 docker run -v vol:/v:ro alpine:3.20 tar 导出各卷；最后 os.path.lexists 核 MANIFEST、tar -tf 核 9 卷、干净 clone + bootstrap（HOME 指向临时目录）+ render --check 验证。不入 Git：原文/Tracker、密钥、Docker.raw；不适用于没挂 NAS 的机器。

## 2026-12-24 23:12 · playbook · 新 Mac 一键部署（GitHub 仓库 + NAS 文明备份）
- 场景/我的做法：触发：换新 Mac 要对 AI 说一句就装好 App/填好配置/跑起 Docker 与网站。步骤：git clone https://github.com/wzs2004/mossdock-homelab.git ~/mossdock-homelab；cd 后 bash install/deploy_new_mac.sh --dry-run（只打印计划）→ bash install/deploy_new_mac.sh --apply。前置硬检查：macOS 用户名必须 a997、uname -m=arm64、xcode-select -p 成功、NAS 挂在 /Volumes/NAS（备份 civilization-* 含 home/Library/Applications/docker-images/docker-volumes）、HOME 可用 ≥30 GiB。6 阶段：install_apps.sh（21 App，5 个 online 下载失败回退备份，核心 6 个缺一即停）→ restore_civilization.sh（白名单 + 13 个 gitignore 仓库密钥）→ bootstrap.sh → docker load mossdock-images.tar（20 tag）+ restore_docker_volumes.sh --force（9 卷，挂容器即拒绝）→ NO_BUILD=1 scripts/deploy.sh → healthcheck 最多 6 次。已知坑：两个基础镜像不能 pull，不能 rebuild，必须 docker load；openrsync 目录要 --checksum；成功后不要再整跑 --apply（卷被容器占用会停在 4/6），用 --apply --skip-apps --skip-data --skip-docker。
- 用户反馈/结果：已 push 到 GitHub（commit cdf80e2），fresh clone 后 bash -n 与 --dry-run 通过；沙箱 fake docker 跑通 orchestrator；组件级实测 apps/restore/docker 卷通过。未在全新 Mac 真机 --apply（会覆盖在用机器），汇报时须说明边界。
- 规则：能用 / 不能用：用户名不是 a997、非 Apple 芯片、无 NAS 备份时会中止或只能在线装 5 个 App。验收：日志出现「部署完成」且退出 0、bash scripts/healthcheck.sh FAIL=0、python3 scripts/render.py --check 无漂移。仍须人工：Keychain、TCC、Docker 首次条款/登录、系统级 LaunchDaemons（iSecSP/UURemote/CleanMyMac/macFUSE）。

## 2026-12-24 23:24 · failure · Bash 3.2 下 set -u 展开空数组会报 unbound variable
- 场景/我的做法：新机部署 wrapper 的 --no-force-volumes 路径先 VOL_ARGS=() 再展开 "${VOL_ARGS[@]}"，macOS 自带 /bin/bash 3.2.57 在 set -u 下展开空数组直接退出；改为 if/else 两条显式调用。
- 用户反馈/结果：Verifier 独立复核复现，属 HIGH；修后 /bin/bash -n、dry-run 与显式分支测试通过。
- 规则：给 macOS 写 Bash 兼容脚本时不用空数组展开传参；按条件写显式分支（或 ${arr[@]+"${arr[@]}"} 保护），并始终用 /bin/bash 3.2 验证。

## 2026-12-24 23:24 · risk-caught · docker 卷恢复 --force 先删旧卷，导入失败或中断不可回滚
- 场景/我的做法：restore_docker_volumes.sh --force 在导入前删除旧卷；实测导入失败只清半成品新卷、旧数据已丢。本轮补 EXIT/INT/TERM 清理 trap，并在 DEPLOY_NEW_MACHINE.md 写明不可回滚。
- 用户反馈/结果：Verifier W20 的 M1；fake docker 实测 SIGTERM 与导入失败均会 volume rm 新卷。
- 规则：有数据的卷替换前先单独备份；--force 仅在明确接受不可回滚时使用；改动后用 fake docker 测导入失败和 SIGTERM 两条路径。

## 2026-12-25 12:32 · playbook · DS Bot 手机端自建 relay（relay.mossdock.autos）+ 无头 Mac 坑
- 场景/我的做法：在 homelab 部署 DS Bot 自建 link relay：vendor Fei-Craft/DS-Bot link/ 到 stacks/dsbot-relay/app；stacks/edge/compose.yaml 加 mossdock-relay（node:24-alpine，只挂 mossdock-abs 网络、不发布端口，命令 node server/main.ts，数据卷 /data）；cloudflared 模板加 relay_tunnel -> http://mossdock-relay:8787；site.json 加 relay_tunnel 与 ports.relay；Cloudflare API 建 CNAME relay.mossdock.autos -> <tunnel_id>.cfargotunnel.com（proxied）；render.py 渲染后 force-recreate tunnel。验证 https://relay.mossdock.autos/healthz=ok、/v1/auth-info={"authMode":"off"}。
- 用户反馈/结果：踩坑：1) cloudflared compose 里 dns 覆盖 Docker DNS，host.docker.internal 解析失败 502，必须同网络容器；2) 用 launchd 直接跑 node 且源码在 ~/Documents 会被 macOS 隐私保护卡在 open()，进程 running 但不监听；3) DSBOT_LINK_DATA 若是空文件会 JSON.parse 报错；4) render 前有手改漂移（ipv6 play 11503、dav4 CNAME），改模板对齐后再 render，render --check 全 OK。
- 规则：以后加 relay/后台服务：优先容器放 mossdock-abs 网络由 tunnel 反代；不要 host.docker.internal；render 前先 --check 并保留手改；手机扫码仍需用户在 DS Bot Settings→Connect→Phone 选 custom-relay 填 wss://relay.mossdock.autos/v1/link 后自己点 Show QR code。触发：DS Bot 手机自定义中继部署或同类 wss 服务。步骤见 stacks/dsbot-relay/README.md；不适用：需要账号鉴权(JWT)或要浏览器 /web/ 的场景。

## 2026-12-26 23:08 · playbook · 迁移前补齐新服务部署链并刷新全量备份
- 场景/我的做法：用户说「现在把所有的东西该弄到 homelab 的弄好，我要开始迁移了」后盘点：12-25 上线的 dsbot-relay 没进一键迁移（新机 clone 无 node_modules、deploy.sh 不装、旧备份无 relay-data 卷和 node:24-alpine 镜像），备份停在 12-23。修 scripts/deploy.sh（edge 前 ensure_relay_deps：缺 node_modules 用 node:24-alpine 跑 npm ci --omit=dev）、install/restore_civilization.sh（从备份补 node_modules；rsync 源路径必须带尾斜杠，否则嵌套成 node_modules/node_modules）、scripts/healthcheck.sh（docker exec mossdock-relay node fetch /healthz）；更新文档。备份：cp -cR 旧备份到新目录（APFS 克隆 59G 约 17 分钟），再 bash scripts/backup_civilization.sh 新目录 增量刷新约 35 分钟；得到 10 个卷 tar、21 个镜像 tag、node_modules，全部 tar -tf 通过，deploy_new_mac.sh --dry-run 自动选到新备份。
- 用户反馈/结果：用户要开始迁移，等结果。
- 规则：迁移前 checklist：① git log --since=上次交接 找新 stack；② grep deploy/restore/backup 看是否覆盖其依赖（node_modules、数据卷、镜像）；③ healthcheck 加新服务检查；④ 备份用 cp -cR 旧备份 新目录 && bash scripts/backup_civilization.sh 新目录（不删旧备份；旧备份里删掉的文件会留在新目录）；⑤ 核验 VOLUMES.txt/卷 tar 数、逐个 tar -tf、IMAGES.txt、node_modules、dry-run 的 backup 行；⑥ 用 restore_civilization.sh --home <tmp> --repo <tmp> --backup <fake> --apply 做隔离测试。

## 2026-12-27 21:10 · playbook · 整机迁移 100% 还原 DSH + ChatGPT(Codex) 整软件状态
- 场景/我的做法：2026-12-27 用户要求把 DSH（~/.dsh：cordis.patch.yml 模型/provider、22 插件、493 会话、记忆）与 ChatGPT/Codex（~/.codex：config/auth/memories_1.sqlite/plugins/skills/sessions）完全同步到新机。检查发现整份目录已在 home 备份，但 restore_civilization.sh 的 Library 白名单漏了 HTTPStorages、Sky Group Container/Application Scripts、prefs；绝对软链在新 HOME 会断；备份需刷新到 12-27。
- 用户反馈/结果：已修 restore：加 9 个 Library 项（HTTPStorages com.deepseek.dsh/com.openai.codex/com.openai.sky.CUAService 及其 binarycookies、Sky Group Container/App Scripts、prefs），新增 4/4 软链重指向（.dsh/.agents/.codex 等到旧 HOME 的绝对软链改到本机）；支持 --old-home/--home/--repo。隔离测试 pass=16 fail=0（真实 cordis.patch.yml 与 .codex/config.toml cmp 一致、Library 9 项、软链、secret、rescue）。刷新备份 60G（.dsh 3.4G、.codex 1.0G、10 卷、21 images），dry-run rc=0，commit 819bddc 已 push。
- 规则：迁移 DSH/Codex 要完全一样要同时做：1) 备份整份 ~/.dsh 与 ~/.codex 留 NAS，永不入 git；2) restore 的 Library 项补齐 Application Support/@deepseek-ai、DeepSeek Harness、Codex、Codex Web GPT、OpenAI、com.openai.codex、Preferences/HTTPStorages 及 binarycookies、Sky 的 Group Container/Application Scripts；3) restore 后扫绝对软链把旧 HOME/旧仓库前缀改到新位置。文本内 /Users/a997 不改写（.codex/config.toml 9 处、.dsh/workspace.json 等）：要 100% 原样短用户名须 a997；Keychains/TCC 需手动授权登录。验证：bash -n、隔离 --home/--repo 测试、主文件 cmp、backup README/计数/`--dry-run`。

## 2026-12-30 09:34 · playbook · 记忆系统跨机迁移：repo 文本快照 + NAS 原始副本
- 场景/我的做法：用户要求把记忆系统备份并可导新机、传到 homelab。盘点：~/.mnemon(runtime 3 文件/27 条 + documents 104 篇)、~/.dsh/bot/memory(96 文件) 是可读记忆；~/.openviking(51M 旧 pending 队列)与 ~/.hindsight(仅日志)不宜进公开库；全量备份已含 .mnemon/.openviking/.hindsight/.dsh 但到 12-27。新建 memory/（204 个文本记忆文件 + manifest + README）与 scripts/export_memory_snapshot.sh、install/restore_memory.sh（--dry-run 默认，--apply 先 rescue）。临时 HOME 实测：dry-run 不写；apply 后 diff -rq 三组件全等；重跑先 rescue 再覆盖。NAS 另存 /Volumes/NAS/Backups/memory-20261230-093144/（mnemon/dsbot-memory/openviking/hindsight，未脱敏）。commit 791acb6 已 push。
- 用户反馈/结果：用户要求“能够导入新电脑，传到 homelab”；repo 快照已推送、NAS 原始副本已校验；只在临时 HOME 实测导入，未在真实新机重跑。
- 规则：记忆跨机迁移：在 homelab 跑 bash scripts/export_memory_snapshot.sh 生成 memory/（Mnemon runtime+documents + DS Bot memory + manifest）；原始文件 rsync 到 /Volumes/NAS/Backups/memory-<YYYYMMDD-HHMMSS>/（含 .openviking/.hindsight，chmod 700）。新机 bash install/restore_memory.sh --dry-run 后 --apply（建议 DSH 首次启动前；目标已有记忆会 rescue）。验收 diff -rq memory/mnemon/runtime ~/.mnemon/runtime 等三组全等。不要将 OpenViking pending、Hindsight 日志、.dsh/sessions、secrets 提交公开仓库；全量 deploy 已恢复 12-27 备份，repo 快照为单独的 12-30 文本版本。

## 2026-12-31 00:55 · playbook · 迁移终极形态：整份 Library + sudo 系统层 + 62G 备份复核
- 场景/我的做法：2026-12-31 用户要求「新机只靠 NAS+GitHub 就全部恢复」。落地：scripts/backup_civilization.sh 增 home/go 与 system/Users/Shared → 产出 /Volumes/NAS/Backups/civilization-20261231-002018（62G/68 项：home 24G、Library 23G、Applications 10G、docker-volumes 3.1G、docker-images 1.4G、system 268M）；restore_civilization.sh 默认整份合并 ~/Library（排除 Keychains/Caches/旧 Docker 容器，--whitelist-only 可退回旧白名单）；新增 install/restore_system.sh --apply --backup $B（sudo）恢复 system/；deploy_new_mac.sh 2/6 调它、0/6 空间阈值 30→70 GiB。
- 用户反馈/结果：验证：deploy_new_mac.sh --dry-run 自动选中最新备份；restore_civilization.sh --dry-run --backup B rc0；restore_system.sh --dry-run rc0；bash -n 4 脚本 + git diff --check 过；commit 01e9ef4 push。如实边界：未在新机真跑 --apply；root-only 读不到的 Tailscale plist 与 com.docker.socket 不在备份（分别用 tailscaled install-system-daemon / Docker Desktop 首启管理员授权重建），/Library/Tailscale 只是空目录；~/Library 3 个 TCC 文件读不到；Keychain 本就不复制。
- 规则：换机备份刷新流程：1) 先 bash scripts/backup_civilization.sh --dry-run 看新增项；2) 用 nohup bash scripts/backup_civilization.sh /Volumes/NAS/Backups/civilization-YYYYMMDD-HHMMSS > /tmp/backup.log 2>&1 & 跑实体备份（单会话后台 job 可能被后续消息打断，长备份要独立进程）；3) 读 WARNINGS.txt 逐条确认 root-only 失项与补偿路径；4) 跑 deploy_new_mac.sh --dry-run、restore_civilization.sh --dry-run --backup B、restore_system.sh --dry-run --backup B；5) 阈值必须 ≥ 备份大小+10 GiB（62G→70GiB）；6) 同步文档并把 backup 时间戳全改；改完 bash -n + git diff --check + commit push。
