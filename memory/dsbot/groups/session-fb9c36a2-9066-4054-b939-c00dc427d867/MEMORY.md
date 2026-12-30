# Memory

- 学习一组的 Zotero 入库结构：分类按「学习/一组/主题」建，每个主题一份父条目承载富文本笔记；笔记里的跳转用 zotero:// 链接（select 定位分类/条目、open-pdf?page= 翻开教材页） [id: efd3; source: group "学习一组" #49; added: 2026-12-09]
- 用户遇到历史配置问题时要求先查 homelab 文档和之前的会话记录，按已有做法来，弄好再找用户。 [id: de62; source: group "学习一组" #148; added: 2026-12-11]
- 用户要求 home lab 与播放链等做到端到端自动巡检+自愈：定时检查、发现问题自动修复，遇到异常能防御并自动维修（guardian.py 已在跑，launchd 每 120 秒一轮）；修不了的外部故障（如 115 CDN 封锁）自动降级回退、不打扰用户，并明确划出自动修与修不了的边界，同类问题不要反复来找他。 [id: 1a54; source: group "学习一组" #160; added: 2026-12-11; updated: 2026-12-14; merged: 1a54 e362]
- 用户要求自动定期下载《经济学人》杂志：流程参照之前 freemagazines.top → easyupload.us 的下载链，原样下载、不得压缩文件大小；原件存 ~/Documents/学习记录/三组/经济学人原件/。 [id: ceda; source: group "学习一组" #238; added: 2026-12-12]
- 经济学人 PDF 归档规范：命名须能稳定排序、可被脚本解析出期号；校验 %PDF- 首字节、%%EOF、PyMuPDF 可解析、页数合理区间与大小下限，区分图片版/OCR 版，并标明美国版/英国版；同一期在 Zotero 可能是 OCR 版、原件目录是图片版，两版并存，索引里标明版本与画质，不覆盖原件。 [id: b62b; source: group "学习一组" #238; added: 2026-12-12; updated: 2026-12-13; merged: b62b abde]
- 用户需要的是 AI 大纲、AI 摘要，以及 Style 插件的全部视觉与美化功能；Tutor 决定不碰原插件代码，自写独立 Zotero 插件（ai-palette.xpi）实现，自带 OpenAI 兼容 API 调用。 [id: 5b15; source: group "学习一组" #298; added: 2026-12-12]
- 模型分配规则（2026-12-13 起）：以后新建群聊或 Bot 都按工作内容分配模型，并考虑不同模型提示词差异一并配置；调研/读 PDF 类 Bot 用 cc-switch-open-code-go/hy4-flash（effort=high），交付/写作类保留 deepseek-v4.1-flash；改模型只传 model + effort，绝不传 instructions（update_bot 的 instructions 是整段替换，拿不到现有全文）。 [id: 1c11; source: group "学习一组" #309; added: 2026-12-13; updated: 2026-12-16; merged: 1c11 c9d3]
- 用户要求把 DS Bot 项目组的全部现状（已有成果、人员配置、各类方案预设）整理进 homelab 仓库，方便他换电脑后立刻复现。 [id: 229d; source: group "学习一组" #309; added: 2026-12-13]
- Zotero 文库附件失联现状（2026-12-16 只做诊断，未修）：全库 linkMode=2 的 linked_file 共 2291 个，目标文件存在的仅 11 个、缺失 2280 个；原因是库里存的是旧绝对路径（/Users/a997/115网盘/CloudDrive/115open/Zotero文库，少一层 CloudDrive），baseAttachmentPath 已指向新路径但数据库路径未批量更新。其中 81 个指向 115 网盘。 [id: 5714; source: group "学习一组" #374; added: 2026-12-16]
- Zotero 的 prefs.js 在 ~/Library/Application Support/Zotero/Profiles/j5qak6bo.default/，不在 ~/Zotero/；dataDir=~/Zotero。 [id: 6bf5; source: group "学习一组" #374; added: 2026-12-16]
- 用户要求 Zotero WebDAV 入口尽量保住 dav6.mossdock.autos（直连家里 IPv6，快、不经第三方、无大小限制），只有确认设备所在网络确实无可用 IPv6 时才降级改用 dav4.mossdock.autos。 [id: 9008; source: group "学习一组" #454; added: 2026-12-17]
- 用户要求把全部对话里的喜好、要求与明令禁止统一整理进 homelab 仓库（USER-PROFILE.md 等单一来源），让另一台电脑克隆后跑 bootstrap 就能得到与本机完全一致的协作配置。 [id: a794; source: group "学习一组" #479; added: 2026-12-19]

## Index
- [[模型路由]]
- [[网络]]
