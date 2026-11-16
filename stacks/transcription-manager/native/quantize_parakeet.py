#!/usr/bin/env python3
"""把 Parakeet/MLX 模型量化成 8-bit，供 8GB 内存的机器使用。

用法（在 parakeet-venv 里跑一次）：
    parakeet-venv/bin/python quantize_parakeet.py <原模型目录> <输出目录> [--bits 8] [--group-size 64]

输出目录会带 config/tokenizer 和 quantized.json 标记；parakeet_worker.py
看到 quantized.json 就会用 from_config + nn.quantize + load_weights 加载，
避免像 bf16 那样常驻 1.2GB 以上显存。
"""
import argparse
import json
import shutil
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
from parakeet_mlx import from_pretrained
from parakeet_mlx.utils import from_config


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source")
    parser.add_argument("target")
    parser.add_argument("--bits", type=int, default=8)
    parser.add_argument("--group-size", type=int, default=64)
    args = parser.parse_args()
    source, target = Path(args.source), Path(args.target)
    target.mkdir(parents=True, exist_ok=True)
    for name in ("config.json", "tokenizer.model", "tokenizer.vocab", "vocab.txt"):
        if (source / name).exists():
            shutil.copy2(source / name, target / name)

    model = from_pretrained(str(source))
    nn.quantize(model, group_size=args.group_size, bits=args.bits)
    mx.eval(model.parameters())
    weights = target / "model.safetensors"
    model.save_weights(str(weights))
    (target / "quantized.json").write_text(json.dumps(
        {"bits": args.bits, "group_size": args.group_size}, indent=1))
    size = weights.stat().st_size / 2 ** 20
    print(f"quantized {args.bits}-bit -> {weights} ({size:.0f} MB)")


if __name__ == "__main__":
    main()
