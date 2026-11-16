"""常驻 MLX Parakeet 识别进程：stdin 收一行 JSON，stdout 回一行 JSON。

单独放在 Python 3.12 venv 里跑（parakeet-mlx 要求 >=3.10），由 native_asr.py
按需启动；一次加载模型后重复使用，避免每个分段重新加载。

支持 8-bit 量化模型目录（含 quantized.json）：常驻内存从 ~1.2GB 降到 ~0.75GB，
对 8GB 机器更友好。
"""
import json
import os
import sys
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
import numpy as np
import soundfile as sf

from parakeet_mlx import from_pretrained
from parakeet_mlx.utils import from_config
import parakeet_mlx.audio as parakeet_audio
import parakeet_mlx.parakeet as parakeet_core


def load_audio(path, sampling_rate, dtype=mx.bfloat16):
    # 宿主没有 ffmpeg，输入本来就是 16kHz 单声道 WAV，直接用 soundfile 解码。
    data, rate = sf.read(str(path), dtype="float32", always_2d=False)
    if rate != sampling_rate:
        raise RuntimeError(f"需要 {sampling_rate}Hz 音频，实际 {rate}Hz")
    return mx.array(np.ascontiguousarray(data), dtype=mx.float32)


parakeet_audio.load_audio = load_audio
parakeet_core.load_audio = load_audio


def emit(payload):
    sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def load_model(model_dir):
    marker = Path(model_dir) / "quantized.json"
    if marker.exists():
        meta = json.loads(marker.read_text())
        config = json.loads((Path(model_dir) / "config.json").read_text())
        model = from_config(config)
        nn.quantize(model, group_size=int(meta.get("group_size", 64)), bits=int(meta.get("bits", 8)))
        model.load_weights(str(Path(model_dir) / "model.safetensors"))
        mx.eval(model.parameters())
        return model, f"{meta.get('bits', 8)}bit"
    return from_pretrained(model_dir), "bf16"


def main():
    if len(sys.argv) < 2:
        emit({"ok": False, "error": "缺少模型目录参数"})
        return 2
    model_dir = sys.argv[1]
    # 限制 MLX 的缓存池，避免和 Docker/桌面抢内存。
    mx.set_cache_limit(256 * 2 ** 20)
    try:
        model, precision = load_model(model_dir)
    except Exception as exc:  # noqa: BLE001
        emit({"ok": False, "error": f"Parakeet 模型加载失败：{exc}"})
        return 1
    emit({"ready": True, "model": os.path.basename(model_dir), "precision": precision,
          "memory_mb": round(mx.get_active_memory() / 2 ** 20, 1)})
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
            result = model.transcribe(request["wav"])
            tokens = [{"text": token.text, "start": token.start, "end": token.end,
                       "confidence": token.confidence} for token in result.tokens]
            emit({"ok": True, "tokens": tokens, "text": result.text})
        except Exception as exc:  # noqa: BLE001
            emit({"ok": False, "error": str(exc)})
        finally:
            mx.clear_cache()
    return 0


if __name__ == "__main__":
    sys.exit(main())
