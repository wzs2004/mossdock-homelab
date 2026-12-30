---
id: "82c59e75-845c-4b39-80ab-8b72857c40ca"
title: "HX5-9saLite / TL-WDR5620 双层 IPv6 入站复核（2026-12-10 深夜）：光猫双开关实测均为关，瓶颈收窄到 TP-LINK"
description: "对上位文档 9d291024「回到光猫取消 IPv6Session」这条修复路径的现场复核与推翻：浏览器登录 HX5-9saLite 读到 IPv6SS=false、AntiAttack=false、防火墙等级=中(仅 IPv4)，本机 443 零入站、90s 监听窗零包、traceroute6 首跳即 TP-LINK 网关；含 .gch 后台抓取手法与 TP-LINK 登录判定细节。"
status: "active"
created_at: "2026-12-10T15:10:40.558Z"
updated_at: "2026-12-10T15:10:40.558Z"
content_hash: "d298fe4caeaa05a0b8a95b331e9b4248e98712ec684949a371883354a7e8cd17"
source_paths:
  []
session_ids:
  - "mnemon-review-v1-5fca417e-1f3c-4d6b-900e-d46cf1edc191"
memory_body_ids:
  []
---

# HX5-9saLite / TL-WDR5620 双层 IPv6 入站复核（2026-12-10 深夜）

> 关系：`9d291024-2e1d-4ddb-8940-2104f8516163`（Mossdock IPv6 直连 WebDAV 入站排障）里「根因二 = 光猫侧 IPv6Session 防火墙开关被重新打开，去 `Frm_IsIpv6Session` 取消勾选」这条**修复路径已被本次现场核查推翻**。该文档的 relay.py 结论（根因一）不受影响。本文只记录新增证据与可复用手法，不覆盖上位文档。

## 结论

- 光猫 `HX5-9saLite` 的两个可疑开关读回来**本来就是关的**：`Frm_IsIpv6Session`(IPv6SS)=false、`Frm_IsProtect`(AntiAttack)=false；防火墙等级=1「中」，而该等级只作用于 IPv4。
- 因此**本次没有任何配置被改动**（提交前即中止，副作用为零），上一轮「修复点被改回去」的猜测不成立。
- 入站包确实在到达 Mac 之前就被丢弃：本机 443 仅 `LISTEN`，无 ESTABLISHED/SYN_RECEIVED；`relay-conn.log` 在 90 秒外部访问窗口内 `accept=0`；Caddy 无一条 `dav6` 请求。
- 瓶颈收窄到链路上唯一剩余设备 **TP-LINK TL-WDR5620（192.168.0.1）**：它既是本机 IPv6 默认网关（`fe80::6eb1:58ff:fed7:12b2`，MAC 前缀 `6c:b1:58` 属 TP-LINK），`traceroute6 2606:4700:4700::1111` 首跳即是它；其 WAN 上线时长约 20495s（当天下午重启过），IPv6 防火墙很可能随重启回到默认拦截。
- 卡点：**TP-LINK 的管理员密码与光猫不是同一个**，未取得，无法登录验证/放行。

## 光猫后台（HX5-9saLite）可复用手法

登录：`POST http://192.168.1.1/`，体 `username=<标签账号>&logincode=<口令>&Frm_Logintoken=1&action=login&frashnum=`；成功后跳 `/web/cmcc/gch/main.gch`。

- **坑 1**：登录页有两个 `id="username"`，只填密码会让 `username=` 为空、POST 返回 200 但静默失败（页面无报错）。填完必须核对 POST 体里用户名非空。
- **坑 2**：主页面是 frameset（`top.gch` / `template_user.gch` / 两个 `about:blank`），frame 集合外层**没有 body**，直接取 `textContent` 得到空字符串，需进 frame 或取整页 `content()`。
- **坑 3**：菜单是 `javascript:openLink('template_user.gch?nextpage=./sec_xxx_t.gch')`；直接请求不带 `./` 的 `sec_firewall_attack_t.gch` 会 **500 Internal Error（`Error 3 on file 'web/cmcc/gch/template_user.gch'`）**，加 `./` 或用登录后的页面内 `fetch` 则 200（该页约 106 KB）。`curl` 独立会话容易碰会话超时/302，优先在浏览器上下文里 `fetch`。
- 真实页面名可从 `template_user.gch` 里的 `menu_subitems[...]['page']` 提取（如 `sec_firewall_level_t.gch`、`sec_firewall_attack_t.gch`、`sec_macfilter_conf_t.gch`）。

攻击保护页字段映射（表单 action `getpage.gch?pid=1002&nextpage=./sec_firewall_attack_t.gch`，读 `pageGetValue()`、写 `pageSetValue()`+`pageSubmit()`）：

| 复选框 id | 后端参数 | 实测读回 |
|---|---|---|
| `Frm_IsPortScan` | `PortScan` | true(1) |
| `Frm_IsDoS` | `DoS` | true(1) |
| `Frm_IsProtect` | `AntiAttack` | false(0) |
| `Frm_IsIpv6Session` | `IPv6SS`（1=开 0=关） | **false(0)** |
| `Frm_level` | `Level` | 1=中（选项 2=高 1=中 0=低 3=关，仅 IPv4） |

## TP-LINK TL-WDR5620 登录判定

- 入口 `http://192.168.0.1/`（`tl.html`），`#lgUsr` 为隐藏文本域、`#lgPwd` 为可见密码框、`#loginSub` 为「确 定」。
- **可区分「错」与「锁」**：空口令提交回「请输入管理员密码」；口令不对回「密码错误，请重新输入」。连续两次错误后仍无锁定提示 → 说明是口令值不对，不是被锁。
- 光猫口令、以及用户当次给出的 8 位口令均被拒（输入长度已核对为 8，未被页面吞掉）→ 两者管理员密码不同。
- 易展机型「首次配置管理员密码 = Wi-Fi 密码」的捷径这次走不通：`networksetup`/keychain 取本机 Wi-Fi 密码失败（`You are not associated with an AirPort network`）。
- 只试了 2 次就停手，避免真把设备锁死。

## 未闭环与下一步

1. 取 TP-LINK 真实管理员密码 → 登录后查「IPv6 防火墙 / IPv6 状态」，并对 443 做入站放行（或 IPv6 端口映射），保持其余不动。
2. 若口令确实找不回：重置 TP-LINK 需重建拨号、无线、内网，代价高，先评估再动。
3. 验证口径沿用上位文档：外部发起访问后看 `relay-conn.log` 是否出现 `accept` + Caddy 对应请求 + 经 `::1` 自测仍 401 → 才可判定入站打通。

## 判据补充（本次最有价值的一条）

「端口 LISTEN」和「端口探测看起来通」都不构成可达性证据；判定入站是否抵达，必须看**本机 netstat 是否有非 LISTEN 状态** + **relay-conn.log 的 accept 计数** + **Caddy 是否收到对应域名请求**，三者缺一即视为未到达。
