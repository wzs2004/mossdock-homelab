#!/bin/bash
# 双击运行：启动本机 127.0.0.1:8765 的手动同步网页（需 macOS 自带 python3）
cd "$(dirname "$0")" || exit 1
exec /usr/bin/env python3 manual_sync.py "$@"
