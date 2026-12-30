---
id: "aeb939c0-8adb-4c79-a536-a15693f3b164"
title: "TL-WDR5620 V8 / 固件 3.0.2 后台实测：无「IPv6 防火墙」与 IPv6 端口映射，LAN 入站只能靠改拓扑"
description: "拿到 TP-LINK 管理员密码后的后台逐项清点结论：TL-WDR5620 千兆易展版 V8 / 3.0.2 Build 220512 的 IPv6 页面、应用管理、设备管理与后端 JSON 均无 IPv6 入站控制字段（仅 enable 与 switch_status），PD 前缀授权模式下 LAN 设备入站被默认丢弃且无处放行；含「三层证据法」清点口径、登录自动化已知答案差分自证法、以及 A/B/C 三条改拓扑方案与验收口径。"
status: "active"
created_at: "2026-12-10T16:30:16.666Z"
updated_at: "2026-12-10T16:30:16.666Z"
content_hash: "eac5fe9b95cf97fbf3297b5a8fa6e0d43fdbe6ef0b9ebf879e147d227e56a74d"
source_paths:
  []
session_ids:
  - "mnemon-review-v1-15f02de7-7f1f-4449-9477-d8b096f9777f"
memory_body_ids:
  []
---

# TL-WDR5620 V8 / 固件 3.0.2：IPv6 入站在本机无法放行（后台实测）

承接文档：`9d291024-2e1d-4ddb-8940-2104f8516163`（relay.py 卡死 + 双层 IPv6 防火墙，判据表）、`82c59e75-845c-4b39-80ab-8b72857c40ca`（光猫 HX5-9saLite 双开关实测为关，瓶颈收窄到 TP-LINK，当时卡在口令）。
本文只补「拿到 TP-LINK 管理员口令之后的后台实测」，不推翻上位文档任何结论。现场探测脚本写在 `/private/tmp/ontui/tp{6..11}.js`（临时文件，已删口令、不含凭据）。

## 场景与现场

```
外部 IPv6 → 光猫 HX5-9saLite (192.168.1.1) → TP-LINK TL-WDR5620 (192.168.0.1)
        → Mac 192.168.0.112:443 relay.py [::]:443 → 127.0.0.1:18443 Caddy
```

- TP-LINK WAN 实测为 DHCP 从光猫取得 `192.168.1.3`，网关 `192.168.1.1`（即本机 IPv6 默认网关落在 TP-LINK 上，多了一跳）。
- 目标：公网经 `dav6.mossdock.autos` 直连 Mac 上的 WebDAV（`ddns.py` 每 15 分钟把 AAAA 更新为本机当前 GUA）。

## 登录与「错 vs 锁」判定

- 入口 `http://192.168.0.1/`（`tl.html`）：`#lgUsr` 隐藏文本域、`#lgPwd` 密码框、`#loginSub` 确定。
- 前三次口令均回「密码错误，请重新输入」，**全程没有锁定提示**；第四次（用户新给出的口令）成功 → 结论：这几次都是口令值不对，不是冷却/锁定。以后遇到同款页面的「密码错误」先判值错。
- 成功判据：页面出现 `[退出]`、左侧 `网络状态 / 设备管理 / 应用管理 / 路由设置` 全套菜单与 `已连设备：6个`。

## 可复用手法一：登录自动化的「已知答案差分自证」

该页面在提交前会先加密口令再 POST（`{"method":"do","login":{"password":"<密文>"}}`）。用两个不同的 8 字符假口令做差分：

| 输入 | 实际发往路由器的密文 |
|---|---|
| `AAAAAAAA` | `40ivgNwQ9TefbwK` |
| `BBBBBBBB` | `RzUaK3L89TefbwK` |

密文前段随输入变化、末尾固定 → 证明「输入确实进了页面、确实被加密发出」。这比读回 DOM 值更硬：可以把「脚本没填进去」与「设备拒绝该值」彻底分开，避免在自动化上瞎改。

## 可复用手法二：三层证据法判定「设备到底有没有这个功能」

1. **页面文本关键词**：整页 `innerText` 里 grep「防火墙」→ `false`，尾部文本里也没有任何相关项。
2. **抓登录后全部 POST/GET 响应原文**：一次会话收到 **46 个 POST 响应**，直接捞后端 JSON。
3. **能力表 `module_list`**：`{"function":{"new_module_spec":{"module_list":["lan_config","modify_password","dhcp_server","software_upgrade","restore_factory","backup_and_restore","system_log","reboot","wan_config","mac_config","ept_manage","wlan_2g","wlan_5g","cloud","plugin_manage"],...}}` —— 只有这些模块，没有 firewall / pinhole / IPv6 port-mapping 类模块。

三层都为空的才下「固件不支持」的结论；只做第 1 层容易把「入口藏在别的页」误判成「不支持」。

## 后台能力清点（固件 3.0.2 Build 220512 Rel.67770n / 硬件 V8）

设备标识（后端 JSON）：`device_info: WDR5620千兆易展版V8 Wireless Router`、`product_id 1444978728`、`domain_name tplogin.cn`。

**路由设置菜单**：TP-LINK ID / 上网设置 / 无线设置 / LAN口设置 / 硬件NAT / IPv6设置 / DHCP服务器 / 易展按键 / 软件升级 / 修改管理员密码 / 备份和载入配置 / 重启和恢复出厂 / 指示灯开关 / 系统日志。

**IPv6 设置页实际只有**：IPv6 功能开关（`#ipv6On`/`#ipv6Off`）、WAN 连接类型、IPv6 地址、网关、首选/备用 DNS、`#connect`/`#save`、IPv6 地址获取协议（自动 / DHCPv6 / SLAAC）、前缀授权开关、DNS 自动/手动、WAN MAC（路由器/当前管理 PC/自定义）、局域网 DHCPv6 前缀与租期（1–2880 分钟，默认 1440）、LAN 口 IPv6 全球/本地地址。
→ **整页没有「防火墙」字样**，也没有入站规则/端口映射类控件。

**应用管理 / 已装应用**：访客网络、无线设备接入控制、无线桥接、信号调节、IP与MAC绑定、管理员身份限定、AP隔离、虚拟服务器、DDNS、DMZ主机、自动清理、无线定时开关。
→ 虚拟服务器与 DMZ 都是 **IPv4 only**；「AP/桥接」关键词命中的只是「无线桥接」应用，**没有把路由器降级为 AP/交换机的开关**。

**设备管理页**：主人网络 / 已禁设备 / 已连设备 / 上网时间规则 / 禁止访问网站 / 匿名主机 —— 无防火墙项。

**后端 JSON 原文（界面没画出来的字段也没有）**：

```json
{"protocol":{"ipv6_info":{"enable":"on"}},"error_code":0}
{"network":{"ipv6_switch_status":{"status":"0"}},"error_code":0}
```

IPv6 在协议层只有 `enable`，网络层只有一个开关状态位；没有任何 `firewall` / `inbound` / `spi` / `session` 字段。WAN 状态里可见 `{"wan_status":{"ipaddr":"192.168.1.3","netmask":"255.255.255.0","gateway":"192.168.1.1","proto":"dhcp",...}}`。

## 为什么必然不通：前缀授权（PD）路由模式

- WAN 侧 GUA：`2409:xxxx:xxxx:6b20::/64`；网关 `fe80::fee6:c6ff:fedf:514e`；首选 DNS `fe80::1`，备用 `240c::6666`。
- LAN 侧：前缀授权开，分到 `2409:xxxx:xxxx:6b24::/64`；LAN 口 GUA `…:6b24:…:12b2/64`、LLA `fe80::…:12b2`。
- 即路由器在 WAN/LAN 之间做 PD 转发：LAN 设备的入站包在路由器这一跳被默认丢弃，而固件不提供放行 UI → **不换拓扑就无法从公网直连 LAN 内的 Mac**。这与上位文档「relay-conn.log 零 accept、Caddy 零外部请求」完全自洽。

## 三条出路与取舍

**A（推荐，1 分钟，不动路由器）**：Mac 网线插**光猫 LAN 口**（Mac IPv4 变 `192.168.1.x`）。光猫 `Frm_IsIpv6Session`(IPv6SS) 与 `Frm_IsProtect`(AntiAttack) 已实测为 false，插上即通；`ddns.py` 15 分钟一轮自动更新 AAAA，验证口径：外部访问后看 `relay-conn.log` 是否出现 `accept` + Caddy 对应请求。TP-LINK 继续当 Wi-Fi，零影响。

**B（不动 Mac 网线，改路由器接法）**：把 TP-LINK 降级成「交换机 + AP」——先远程关 DHCP 服务器（路由设置 → DHCP服务器 → 关），再把 **光猫 LAN → TP-LINK 的 LAN 口**（不是 WAN 口）。IPv6 由光猫直管，入站恢复，Wi-Fi 照常。代价：管理地址变成光猫分配的 `192.168.1.x`，需重新定位；DDNS 逻辑不用改（仍读本机 GUA）。

**C**：Cloudflare Tunnel（已有 `dav.mossdock.autos`）——能用但异地访问慢，不作为直连的替代方案。

## 未闭环

- 等用户选 A 或 B；选 B 时的执行顺序要先关 DHCP 再换线，否则换线后无法定位管理地址。
- 换到 A/B 之后仍需按上位文档口径验收：外部发起 → `relay-conn.log` 出现 `accept` → Caddy 出现对应 `dav6` 请求 → `::1` 自测仍 401/207。

## 相关文档

- `9d291024-2e1d-4ddb-8940-2104f8516163` — relay.py 事件循环卡死 + 双层 IPv6 防火墙（判据表、自愈脚本）
- `82c59e75-845c-4b39-80ab-8b72857c40ca` — 光猫双开关实测复核（含 `.gch` 后台抓取手法、TP-LINK 登录判定）
