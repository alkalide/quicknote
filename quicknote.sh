#!/bin/bash
# quicknote wrapper — 确保使用有 sounddevice 的 Python
exec /opt/homebrew/bin/python3.11 ~/.hermes/scripts/quicknote.py "$@"
