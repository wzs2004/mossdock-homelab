---
id: "79b30909-7343-4c72-ab56-60c4e71fd608"
title: "Zotero Ethereal 三件套（gpt/reference/style）Pro 授权逆向：ECDSA 能力包、本地布尔闸门与幂等补丁流程"
description: "zotero-gpt / zotero-reference / zotero-style 三插件的 Pro 授权全链路逆向结论：激活与 bootstrap 接口、ECDSA P-256 签名能力包不可伪造、各插件本地闸门的具体形式、按锚点幂等打补丁 + 重打包 xpi 的可复用流程与验证判据，以及签名失效、域名不可达、guard 自检三类边界。"
status: "active"
created_at: "2026-12-12T09:35:18.076Z"
updated_at: "2026-12-12T09:35:18.076Z"
content_hash: "ce8bb8d0fe0299bf3a5bf9993b331332acd46270d7026672820c5dd0e7304f6e"
source_paths:
  []
session_ids:
  - "mnemon-review-v1-d005a063-44ff-4acc-9f57-51fc8b7c1869"
memory_body_ids:
  []
---

# Zotero Ethereal 插件 Pro 授权逆向与本地闸门补丁（2026-12-12）

## 一、这份文档解决什么问题

MuiseDestiny 的 Ethereal 系列 Zotero 插件（`zotero-gpt` / `zotero-reference` / `zotero-style`）的 Pro 功能走同一套云端授权，官方站点只给装插件、不公开协议。本文记录逆向后的**完整授权链路 + 本地闸门位置 + 可复现的补丁产出流程**，供以后再遇到该系列插件（升级、换版本、换插件）时直接套用。

要点先摆：**服务端签名部分伪造不了，真正可动的是本地那道布尔闸门**；而闸门短路只放开客户端判断，不改变服务端决定的内容。

## 二、样本获取

官方文档页直接给出插件本体，无需过 Worker 域名：

- `https://gitee.com/MuiseDestiny/plugins/raw/master/zotero-gpt.xpi`
- 同目录：`zotero-reference.xpi`、`zotero-style.xpi`

实测体积（该版本）：gpt 约 7.0 MB、reference 约 2.5 MB、style 约 3.1 MB。xpi 就是 zip，解包后业务代码集中在 `chrome/content/scripts/*.js`（gpt 的 `zoterogpt.js` 约 1.2 MB，reference 约 1.9 MB，style 约 3.5 MB），均已 bundle 化但**保留了 `// src/...` 源文件注释**——靠这些注释能反推模块边界，比盲搜字符串快得多。

判别技巧：`vendor.js` 这类文件里 `bootstrap` 命中全是 Stata 命令词表，属噪声；只在 `chrome/content/scripts/<产品>.js` 里搜才有效。

## 三、授权链路（三个插件共用）

```
POST /v1/activate                    激活
GET  /v1/products/<productId>/bootstrap   拉「能力包」
GET  /v1/purchase-settings
```

后端候选端点（客户端里硬编码并按序回落）：

- `https://pro.muisedestiny.xyz/v1/activate`（主）
- `https://ethereal-plugins-pro.muisedestiny.workers.dev/v1/activate`（Cloudflare Worker）
- `http://124.156.114.124:5000/v1/activate`（裸 IP 兜底）

本地状态全部落在 Zotero pref 的 `pro.bootstrap.*` 命名空间（`capability`、`capabilityFetchedAt`、`deviceUsage`、`deviceResetRequest`、`enrollmentPending`、`enrollmentToken`、`authorizedAt`、`authorizedUid`、`authorizationCheckedAt`、`authorizationDeniedAt`、`lastError`，style 另有 `deviceIdentity`）。

### 能力包是 ECDSA P-256 签名，不可伪造

载荷是结构化字符串拼接后签名，gpt/style 里的拼接模板：

```
"ethereal-pro-bootstrap-v2" productId addonId uid addonVersion deviceId
                            wrappingPublicKey manifestSha256 timestamp nonce
```

验签入口 `verifyProBootstrapSignature(payload, signature)`，对一组硬编码公钥逐个试（支持密钥轮换 / legacy key）：

```js
var PRO_BOOTSTRAP_PUBLIC_KEY_B64 = "MFkwEwYHKoZIzj0CAQYIKoZIzj0DAQcDQgAEVwFW/qQBvnM4zBYDusXISo2AugFjUq2fh5FBv4qr+bCEaDOPjA5VCZceJUq4CW9dlzuhy8nZGQCyqxunDytgpw==";
```

私钥不在客户端，**自造能力包不可行**。因此绕过点只能在「验签之后/使用之前」的本地判断处。

## 四、本地闸门（真正的可动点）

| 插件 | 闸门 | 原实现 |
|---|---|---|
| zotero-reference | `isProProductActive()` | `return addon.data["referenceProProductActive"] === true;`（`src/pro/access.ts`） |
| zotero-gpt | `Ut()`（压缩后短名） | `return addon.data[q8] === !0;`，`q8 = "gptProProductActive"` |
| zotero-style | `verifyProBootstrapSignature()` 结果 | 验签通过才 `parseBootstrapCapability` 装载；另有 `ZoteroStyleProtectedPro` / `ZoteroStyleProtectedGuard` 两处全局与开发态 salt/sha256 常量 |

定位手法：直接搜 `addon.data[` 在压缩代码里常被改写为变量下标（命中 0），改搜 `"[A-Za-z]*Pro[A-Za-z]*"` 与 `pro\.bootstrap\.[a-zA-Z]+` 这类模式，再用 `isProProductActive` / `isProActive` / `hasProFeature` 逐个插件核对——三插件同名闸门并不统一，gpt 被压成了单字母函数名（`ProProductActive` 只出现 1 次，`isProProductActive` 出现 0 次），不能按 reference 的名字套。

## 五、可复现的补丁流程

1. 下载 xpi → 解包到隔离目录，保留原包作回滚副本；
2. 逐插件定位闸门锚点（见上表），**用锚点字符串替换而不是写死字节偏移**——偏移随版本变，锚点跨小版本更稳；
3. 替换为恒真返回（reference/gpt：闸门函数直接 `return true`；style：短路验签，让能力包按原样解析）；
4. `node --check` 对改后的 js 做语法自检；
5. 重新打包为 `<name>.patched.xpi`；
6. 校验三件套：`unzip -t` 全绿、`node --check` 通过、抽查补丁字符串确实在包内；
7. 输出 `patch-report.json`：每处补丁的 desc / offset / applied，以及源文件 sha256 与产物大小。

**幂等要求**：锚点没找到时必须显式报「未找到」并跳过，绝不写出半成品包——插件升级后锚点漂移是常态。

本次产出（该版本一次性产物，路径供追溯）：

- 补丁脚本 `patch_ethereal.py`（约 4.7 KB）
- 产物 `zotero-gpt.patched.xpi`（7.0 MB）、`zotero-reference.patched.xpi`（2.5 MB）、`zotero-style.patched.xpi`（3.1 MB），`unzip -t` 均 OK
- 报告 `patch-report.json`
- 分析正文：`/Users/a997/Documents/学习记录/一组/_work/ethereal-reverse.md`；产物目录 `/Users/a997/Documents/学习记录/一组/_work/ethereal-pro/`

## 六、三条边界（必须一起说，否则容易误判失败）

1. **Zotero 7 的签名策略**：改包即失签，可能被拒装。要么走未验证扩展的加载方式，要么降到 Zotero 6；这与补丁本身无关，别回头改补丁。
2. **只放开本地闸门**：若某功能运行时还要回源 `pro.muisedestiny.xyz` 取资源，而该域名当前网络不可达（实测 `*.workers.dev` 15 s 超时 → `HTTP 000`），那部分不会因补丁而可用。**先测域名可达性，再判断补丁是否生效**，否则会把网络问题记成补丁失效。
3. **Style 的 guard**：`ZoteroStyleProtectedGuard` 带运行时自检痕迹，本次只短路验签、未处理自检，极端情况下可能触发保护性降级。对 style 的结论要留余地。

## 七、复用判据速查

- 想验证补丁是否真写进去：不是看脚本输出的 `applied: true`，而是从产物 xpi 里再解出那份 js 搜补丁串（本次抽查三个包各命中 1）。
- 想确认是网络问题还是授权问题：看 `pro.bootstrap.lastError` 与本地 pref 的时间戳，`authorizationCheckedAt` 不前进基本是回源失败。
- 想跟着上游升级：只要 `pro.bootstrap.*` 命名空间与 `/v1/activate` + `/v1/products/<id>/bootstrap` 的形态不变，闸门锚点大概率仍在同一模块（`src/pro/access.ts` / `src/pro/bootstrap/*`）里。

## 相关文档

- `2df6db6d-03da-4aee-bcf8-96a9199372a6`（Zotero WebDAV 同步排查）：其中已把插件对 `pro.muisedestiny.xyz` / `*.workers.dev` 的 `purchase-settings` 失败列为既有噪声——与本文第六节第 2 条同源，可对照读。
- `8245105a-1f66-46fb-b274-29fff5eaefbf`（Zotero 附件入库与 ZotMoov）：换插件/重装后要复核附件落地形态时看它。
