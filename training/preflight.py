#!/usr/bin/env python3
"""Read-only hardware and dependency preflight for SuSu AI training."""
import importlib.util
import platform
import shutil
import sys

def main() -> int:
    print("SuSu AI training preflight")
    print(f"Python: {sys.version.split()[0]}")
    print(f"Platform: {platform.platform()}")
    for name in ("torch", "transformers", "datasets", "peft", "bitsandbytes"):
        print(f"{name}: {'installed' if importlib.util.find_spec(name) else 'missing'}")
    print(f"git: {shutil.which('git') or 'missing'}")
    try:
        import torch
        print(f"PyTorch: {torch.__version__}")
        print(f"CUDA available: {torch.cuda.is_available()}")
        if torch.cuda.is_available():
            print(f"CUDA runtime: {torch.version.cuda}")
            for i in range(torch.cuda.device_count()):
                p = torch.cuda.get_device_properties(i)
                print(f"GPU {i}: {p.name}; VRAM={p.total_memory / (1024**3):.1f} GiB")
            print("BF16 supported:", torch.cuda.is_bf16_supported())
        else:
            print("No CUDA GPU detected. This check does not start training.")
    except Exception as exc:
        print(f"PyTorch inspection failed: {type(exc).__name__}: {exc}")
        return 2
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
