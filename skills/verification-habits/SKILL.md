---
name: verification-habits
description: 干活与汇报的自检习惯：先读真实版本/当前状态、自己数数、干净环境验证、查全范围两端、区分“声明状态”与“运行状态”、用黑盒证据、把教训写回仓库。做任何排查、改动、交付前都适用。
---

# 验证习惯

## 先读当前真实值，不信记忆/文档里的旧值

- 版本类：`/usr/libexec/PlistBuddy -c "Print :CFBundleShortVersionString" "/Applications/DeepSeek Harness.app/Contents/Info.plist"`、`cordis_inspect Runtime.getVersion`、包 `package.json`。
- 任何“版本对不上”类排查，第一个命令必须读当前真实版本。曾按记忆里的旧宿主版本装插件，装错整条线。

## 自己数，不沿用别人的数字

- 传给他人或写进交付的**数量类断言**（条数、文件数、页数）必须自己先数一遍；对方核出不一致以实测为准并立刻更正。
- 汇报状态前确认**运行态**而不是开关：插件 `enabled:true` 不等于能跑，`fiberPhase:active` 才是；实际调一次工具才算通。
- “已提交”不等于“已生效”：改完用读接口复核（如 `list_bots` 的 model 字段、`list_models` 返回）。

## 覆盖完整范围

- 全站/全库核查要覆盖范围两端（sitemap 最小与最大 ID），判断标准用各年份/各类目分布是否均衡，而不是“我扫的段内命中率高”。
- 用户按年份条目数一眼看穿缺漏（2026 才 10 条）；不要用自洽的错误证据自证完整。

## 最简单路径先试

- 疑似要登录的资源先裸 curl 试；疑似是配置问题先跑网络 curl 矩阵（000 vs 200）。
- 不要先上重型手段（解 Cookie、起 CDP、改配置）再回头发现直链公开。
- 有现成官方修复/自检脚本先跑（插件自带 `scripts/check-profile-host-tree.mjs` 之类）。

## 干净环境验证

- 宣称“一键可用/换机可复现”前，必须全新 clone + 临时 HOME 真跑 bootstrap 成功，不能在本机已配置好的环境里看起来没问题。

## 证据与汇报

- 用可复核的黑盒证据：curl 状态码、工具调用回执、`wc -l`、`Bash` 输出；不要只凭推断。
- 错误原文贴出来；失败项写清原因与下一步；未验证的不要写成已验证。
- 提前告诉用户会中断的操作（重启 DSH/关应用），重启前先把结论写给用户。

## 教训沉淀闭环

- 任务收尾/被纠正/做成功后：用 `~/.dsh/homelab/scripts/log_lesson.py` 追加一条到 `~/.dsh/homelab/agent/profile-log.md`
  （type：playbook/failure/correction/success/risk-caught…；playbook 必须写可执行步骤与命令），并更新对应的 `skills/<name>/SKILL.md`。
- 提交并推送：`git add … && git commit -m "docs(profile): …" && git push`；GitHub 直连失败时加 `-c http.proxy=http://127.0.0.1:7897`。
- 同一规律第 2 次出现再写进 `~/.dsh/USER-PROFILE.md`；冲突时新规则覆盖旧规则并注明日期。
- 不记密钥、隐私、一次性任务细节。
