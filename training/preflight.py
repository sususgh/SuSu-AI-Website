#!/usr/bin/env python3
"""Read-only SuSu AI workstation inventory; does not download or train anything."""
import importlib.util
import os
import platform
import shutil
import subprocess
import sys

def run_command(args):
    try:
        p = subprocess.run(args, capture_output=True, text=True, timeout=15)
        return (p.stdout or p.stderr).strip()
    except Exception as exc:
        return f"unavailable: {type(exc).__name__}: {exc}"

def main() -> int:
    print("=== SuSu AI workstation preflight (read-only) ===")
    print(f"OS: {platform.platform()}")
    print(f"Architecture: {platform.machine()}")
    print(f"Python: {sys.version.split()[0]}")
    print(f"CPU: {platform.processor() or 'not reported'}")
    print(f"Logical CPU cores: {os.cpu_count() or 'unknown'}")
    try:
        if os.name == "nt":
            mem = run_command(["powershell", "-NoProfile", "-Command",
                "(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory"])
            print(f"RAM bytes: {mem or 'unknown'}")
        else:
            mem = run_command(["sh", "-lc", "awk '/MemTotal/ {print $2 \" kB\"}' /proc/meminfo"])
            print(f"RAM: {mem or 'unknown'}")
    except Exception:
        print("RAM: unavailable")

    print("\n--- GPU inventory ---")
    if shutil.which("nvidia-smi"):
        print(run_command(["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv"]))
    else:
        print("NVIDIA GPU: nvidia-smi not found (this does not prove there is no GPU).")
    if shutil.which("rocm-smi"):
        print("AMD ROCm:")
        print(run_command(["rocm-smi", "--showproductname", "--showmeminfo", "vram"]))
    elif platform.system() == "Linux":
        print("AMD ROCm: rocm-smi not found.")
    if platform.system() == "Darwin":
        print("Apple GPU:")
        print(run_command(["system_profiler", "SPDisplaysDataType"]))

    print("\n--- Python packages ---")
    for name in ("torch", "transformers", "datasets", "peft", "bitsandbytes"):
        print(f"{name}: {'installed' if importlib.util.find_spec(name) else 'missing'}")
    print(f"git: {shutil.which('git') or 'missing'}")

    if importlib.util.find_spec("torch"):
        try:
            import torch
            print("\n--- PyTorch GPU visibility ---")
            print(f"PyTorch: {torch.__version__}")
            print(f"CUDA available: {torch.cuda.is_available()}")
            if torch.cuda.is_available():
                print(f"CUDA runtime: {torch.version.cuda}")
                for i in range(torch.cuda.device_count()):
                    p = torch.cuda.get_device_properties(i)
                    print(f"GPU {i}: {p.name}; VRAM={p.total_memory / (1024**3):.1f} GiB")
                print(f"BF16 supported: {torch.cuda.is_bf16_supported()}")
            if hasattr(torch.backends, "mps"):
                print(f"Apple MPS available: {torch.backends.mps.is_available()}")
        except Exception as exc:
            print(f"PyTorch GPU inspection failed: {type(exc).__name__}: {exc}")
    else:
        print("\nPyTorch not installed; hardware inventory above still works.")
    print("\nNo model was downloaded. No training was started.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
