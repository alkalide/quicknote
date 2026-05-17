#!/usr/bin/env python3.11
"""quicknote — 语音备忘录：录音 → 转写 → 存档到播客素材目录

用法:
    quicknote              # 开始录音，按 Enter 停止
    quicknote -d 120       # 录制 120 秒后自动停止
    quicknote --list       # 列出最近的录音记录
"""

import argparse
import os
import sys
import time
import threading
import wave
from datetime import datetime

import sounddevice as sd
import numpy as np

PODCAST_DIR = os.path.expanduser(
    "~/Library/Mobile Documents/com~apple~CloudDocs/Claude/Podcast"
)
SAMPLE_RATE = 16000
CHANNELS = 1
MODEL_SIZE = "small"  # tiny/base/small/medium/large-v3


def list_devices():
    """列出所有音频设备。"""
    devices = sd.query_devices()
    print("音频设备:\n")
    for i, d in enumerate(devices):
        icon = "🎤" if d["max_input_channels"] > 0 else "🔊"
        label = f"[默认输入]" if i == sd.default.device[0] else ""
        label2 = f"[默认输出]" if i == sd.default.device[1] else ""
        print(f"  {icon} {i}: {d['name']} {label}{label2}")
        print(f"      输入: {d['max_input_channels']}ch, 输出: {d['max_output_channels']}ch")
        if d["max_input_channels"] > 0:
            print(f"      采样率: {d['default_samplerate']:.0f} Hz")
        print()


def find_input_device():
    """找到第一个可用的输入设备。"""
    devices = sd.query_devices()
    # 先试默认输入
    try:
        default_in = sd.default.device[0]
        if default_in is not None and default_in >= 0:
            info = sd.query_devices(default_in)
            if info["max_input_channels"] > 0:
                return default_in
    except Exception:
        pass
    # 遍历找第一个输入设备
    for i, d in enumerate(devices):
        if d["max_input_channels"] > 0:
            return i
    return None


def record_audio(duration=None) -> str:
    """录音，返回临时 WAV 文件路径。按 Enter 停止，或到达 duration 秒自动停止。"""
    temp_path = f"/tmp/quicknote_{int(time.time())}.wav"
    recording = []
    stop_event = threading.Event()

    def callback(indata, frames, time_info, status):
        if status:
            print(f"  ⚠ {status}", file=sys.stderr)
        recording.append(indata.copy())

    print("🎙 正在录音... (按 Enter 停止)" if not duration else f"🎙 录制 {duration} 秒...")
    
    device = find_input_device()
    if device is None:
        print("❌ 未找到麦克风设备！请插入耳机或 USB 麦克风后重试。", file=sys.stderr)
        print("   用 quicknote --devices 查看设备列表。", file=sys.stderr)
        sys.exit(1)

    stream = sd.InputStream(
        samplerate=SAMPLE_RATE,
        channels=CHANNELS,
        callback=callback,
        blocksize=1600,
    )

    def wait_enter():
        input()
        stop_event.set()

    with stream:
        if duration is None:
            t = threading.Thread(target=wait_enter, daemon=True)
            t.start()
            stop_event.wait()
        else:
            sd.sleep(duration * 1000)

    print("✅ 录音结束")

    if not recording:
        print("❌ 没有录到任何声音", file=sys.stderr)
        sys.exit(1)

    audio = np.concatenate(recording, axis=0)

    with wave.open(temp_path, "wb") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes((audio * 32767).astype(np.int16).tobytes())

    return temp_path


def transcribe(audio_path: str) -> str:
    """使用 faster-whisper 转写音频。"""
    from faster_whisper import WhisperModel

    print("📝 正在转写...")
    model = WhisperModel(MODEL_SIZE, device="cpu", compute_type="int8")
    segments, info = model.transcribe(audio_path, beam_size=5, language="zh")
    print(f"  检测语言: {info.language} (概率: {info.language_probability:.2f})")

    text_parts = []
    for seg in segments:
        text_parts.append(seg.text.strip())

    return " ".join(text_parts)


def save_transcript(text: str) -> str:
    """保存转写结果到播客素材目录。"""
    os.makedirs(PODCAST_DIR, exist_ok=True)
    now = datetime.now()
    filename = f"quicknote_{now.strftime('%Y%m%d_%H%M%S')}.md"
    filepath = os.path.join(PODCAST_DIR, filename)

    content = f"""---
date: {now.strftime('%Y-%m-%d %H:%M:%S')}
type: voice-memo
status: raw
---

# 语音记录 {now.strftime('%Y-%m-%d %H:%M')}

{text}
"""
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)

    return filepath


def list_notes():
    """列出最近的语音记录。"""
    if not os.path.isdir(PODCAST_DIR):
        print("还没有语音记录。")
        return

    files = sorted(
        [f for f in os.listdir(PODCAST_DIR) if f.startswith("quicknote_")],
        reverse=True,
    )
    if not files:
        print("还没有语音记录。")
        return

    print(f"最近 {min(len(files), 10)} 条语音记录:\n")
    for f in files[:10]:
        path = os.path.join(PODCAST_DIR, f)
        mtime = os.path.getmtime(path)
        size = os.path.getsize(path)
        dt = datetime.fromtimestamp(mtime).strftime("%m/%d %H:%M")
        print(f"  {f}  ({dt}, {size}B)")


def main():
    parser = argparse.ArgumentParser(description="quicknote — 语音备忘录")
    parser.add_argument("-d", "--duration", type=int, help="录音时长（秒），不指定则按 Enter 停止")
    parser.add_argument("--devices", action="store_true", help="列出音频设备")
    parser.add_argument("--list", action="store_true", help="列出最近的录音")
    args = parser.parse_args()

    if args.list:
        list_notes()
        return

    if args.devices:
        list_devices()
        return

    try:
        audio_path = record_audio(duration=args.duration)
        text = transcribe(audio_path)
        filepath = save_transcript(text)

        print(f"\n📄 已保存: {filepath}")
        print(f"\n--- 转写内容 ---\n{text}\n---")

        # 清理临时文件
        os.remove(audio_path)

    except KeyboardInterrupt:
        print("\n⏹ 已取消")
        sys.exit(0)


if __name__ == "__main__":
    main()
