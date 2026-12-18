# study.sync — MN5 自用同步 addon（已写好，被 MN5 签名机制拦截）

## 状态

MVP 代码完成，但**装不上**：MarginNote 5.0.4 打开 `.mnaddon` 时报「无法加载未经认证的插件」。用户同意装未签名插件也没用——App 层面直接拒绝，界面只有「确定」。

- 证据：`open -a "MarginNote 5" study-sync.mnaddon` → 弹窗「无法加载未经认证的插件」（截图 OCR 坐标 0.500/0.553），点确定后无 addon 日志。
- 试过 `defaults write QReader.MarginStudy.easy mn_immersiveAllowedAddonIDs -array study.sync` 并重启 MN，仍同样弹窗。
- 官方开发文档：[插件基础](https://dev.marginnote.com.cn/zh/plugin-base) 说明插件需经「设置右侧三个点 → 插件 → 导入」安装，未签名插件会触发安全警告；要正式使用需申请官方签名。

## 代码做了什么

`main.js` 是一个经典 addon（`JSB.defineClass('StudySyncAddon : JSExtension')`）：

1. 每 20 秒用 `NSTimer.scheduledTimerWithTimeInterval` 轮询 `Application.sharedInstance().tempPath + '/study-sync-inbox.json'`。
2. 按 `notebooks[].title` 在 `Database.sharedInstance().allNotebooks()` 里找笔记本。
3. 用 `Note.createWithTitleNotebookDocument(title, nb, doc)` 在该笔记本里新建卡片（建卡代码来自 MN5 自带 `zotero-connector-v1.0.0-beta.mnaddon` 的真实实现），`appendTextComment` 写正文，`refreshAfterDBChanged` + `savedb` 落库。
4. 用 `study-sync-seen.json` 去重，所有结果写 `study-sync-addon.log`。
5. 输入文件示例：
   ```json
   {"notebooks":[{"title":"口腔修复学（学习站）","cards":[{"q":"【同步测试】标题","a":"正文"}]}]}
   ```

## 如果拿到官方签名

1. 在 `mnaddon.json` 填 `cert_key`（官方签名后给）。
2. `cd addon && zip -r study-sync.mnaddon main.js mnaddon.json`
3. 在 MN5：设置右侧三个点 → 插件 → 导入 → 选 `study-sync.mnaddon`。
4. 把上面的 inbox JSON 写到 `~/Library/Containers/QReader.MarginStudy.easy/Data/tmp/study-sync-inbox.json`。
5. 查 `Data/tmp/study-sync-addon.log` 验证。

## 不用 addon 的替代（当前已上线）

- MN → 网站：`scripts/mn_sync_watch.py` 每 10 秒只读本地库并写 `/Volumes/NAS/Apps/study-progress/mn/<slug>.json`，网站自动读；**已通**。
- 网站 → MN：用 `scripts/mn_build.py` 生成新版 `.marginnotes` 并导入（新建同名本，删旧本）；**手工但可重复**。
- 全自动反向更新需 addon 签名或官方合作通道。
