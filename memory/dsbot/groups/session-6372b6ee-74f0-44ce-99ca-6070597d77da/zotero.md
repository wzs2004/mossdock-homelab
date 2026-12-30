# zotero

- 用户订阅《经济学人》，只要美国版，不要英国版等其他版本；没下到的期就从 freemagazines.top 补下，别用旧的 freemagazinepdf.com（现跳广告页）。 [id: 3912; source: group "学习三组" #36; added: 2026-12-10]
- 判断《经济学人》是美国版的依据：页面不带 uk-edition 前缀，目录里有 United States 栏目和 Lexington 专栏，封面期号对得上。 [id: 9ca6; source: group "学习三组" #36; added: 2026-12-10]
- 用户 Zotero 里存《经济学人》的文件夹路径是「英语 → abc」（也写作「英语ABC」），补期前先查这个文件夹最后到哪一期。 [id: 76b5; source: group "学习三组" #36; added: 2026-12-10]
- 论文链接匹配库内条目的做法：pubmed/PMC 链接先用 NCBI eutils esummary 和 PMC idconv 取 DOI/标题，再与库内 DOI（先 URL 解码再比对）或规范化标题匹配；匹配率约 20/21。 [id: b5b4; source: group "学习三组" #20; by: Guide; added: 2026-12-10]
- 改 Zotero 笔记库的固定流程：先退出 Zotero → 备份 zotero.sqlite 为 zotero.sqlite.pre-links-MMDDHHMM → 单事务 UPDATE itemNotes.note 并把 items 置 synced=0、更新 dateModified → 重启 Zotero → 用本地 API（127.0.0.1:23119/api/users/0/items/KEY）回读逐条校验。 [id: bf33; source: group "学习三组" #20; by: Guide; added: 2026-12-10]
- Zotero 笔记里的链接固定按三档处理：库内已有论文 → 改成 zotero://select/library/items/KEY 直连条目（锚文案「📄 库内：短标题」）；视频 → 「▶ 播放（平台）」按钮；其他网页 → 「↗ 打开网页」按钮。绝不留纯文字 URL，锚点 title 属性保留原始链接。 [id: a848; source: group "学习三组" #20; by: Guide; added: 2026-12-10]
- Zotero 笔记是受限 HTML：不能内嵌 iframe 播放器或网页预览，附件预览只支持图片（attachmentPreview.js 里 video/audio 仍是 TODO）。所以不做「内嵌播放/内嵌预览」承诺，改给超链接，或另存网页快照/本地视频文件。 [id: c285; source: group "学习三组" #20; by: Guide; added: 2026-12-10]
