# quicknote 🎙

语音备忘录：说话 → 自动转写 → 存档。随手记录想法，为播客积累素材。

## 功能

- 终端里敲 `quicknote`，开始说话，按 Enter 停止
- 自动用 faster-whisper（small 模型）转写为中文文本
- 保存为 Markdown 文件到指定目录，带日期和 frontmatter
- 支持定时录制：`quicknote -d 120`（录制 120 秒）

## 安装

```bash
# 1. 安装依赖
pip install sounddevice numpy faster-whisper

# 2. 添加别名到 ~/.zshrc
echo 'alias quicknote="/opt/homebrew/bin/python3.11 ~/dev/quicknote/quicknote.py"' >> ~/.zshrc
source ~/.zshrc
```

## 用法

```bash
quicknote              # 开始录音，按 Enter 停止
quicknote -d 60        # 录制 60 秒后自动停止
quicknote --list       # 列出最近的录音记录
quicknote --devices    # 列出可用音频设备
```

## 配置

修改 `quicknote.py` 顶部的常量：

```python
PODCAST_DIR = "~/your/output/dir"  # 输出目录
MODEL_SIZE = "small"               # tiny/base/small/medium
SAMPLE_RATE = 16000                # 采样率
```

## 依赖

- Python 3.11+
- faster-whisper（本地转写，不需要网络）
- sounddevice + numpy（录音）

## 许可证

MIT
