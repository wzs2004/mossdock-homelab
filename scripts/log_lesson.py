#!/usr/bin/env python3
"""追加一条协作日志到 agent/profile-log.md（原始证据层，不直接改画像）。

用法:
  python3 scripts/log_lesson.py --type correction --title 标题 \
      --what 我做了什么 --feedback 用户反馈/结果 --rule 以后怎么做

  --type: correction | success | preference | style | risk-caught | self-correction
          | playbook（可复用的任务成功方案）| failure（失败的坑与复盘）
  --title 必填；其余省略时写（未记录）。

  说明：preference/style 记「用户想要什么」，playbook/failure 记「这类任务怎么干成/怎么干砸」，
  两者都进同一个 profile-log.md，保持单一事实来源。
"""
import argparse
import datetime as dt
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
LOG = ROOT / 'agent' / 'profile-log.md'
HEADER = ('# 协作日志（原始证据）\n\n'
          '> 每条一次事件；格式固定，便于日后回看与提炼。由 scripts/log_lesson.py 追加，也可手写。\n'
          '> 只记长期有效的模式，不记一次性的任务细节；不写密钥与隐私。\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--type', required=True,
                    choices=['correction', 'success', 'preference', 'style',
                             'risk-caught', 'self-correction',
                             'playbook', 'failure'])
    ap.add_argument('--title', required=True)
    ap.add_argument('--what', default='（未记录）')
    ap.add_argument('--feedback', default='（未记录）')
    ap.add_argument('--rule', default='（未记录）')
    args = ap.parse_args()

    LOG.parent.mkdir(parents=True, exist_ok=True)
    if not LOG.exists():
        LOG.write_text(HEADER, encoding='utf-8')

    stamp = dt.datetime.now().strftime('%Y-%m-%d %H:%M')
    entry = (f"\n## {stamp} · {args.type} · {args.title}\n"
             f"- 场景/我的做法：{args.what}\n"
             f"- 用户反馈/结果：{args.feedback}\n"
             f"- 规则：{args.rule}\n")
    with LOG.open('a', encoding='utf-8') as f:
        f.write(entry)
    print(f'appended -> {LOG}')
    print(entry.strip())
    return 0


if __name__ == '__main__':
    sys.exit(main())
