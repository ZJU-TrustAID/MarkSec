"""Probe the worker interpreter without retaining CUDA contexts in the web server."""
import json
import shutil
import subprocess
import sys


def detect(torch):
    gpus = []
    if torch.cuda.is_available():
        for index in range(torch.cuda.device_count()):
            free, total = torch.cuda.mem_get_info(index)
            gpus.append(dict(index=index, name=torch.cuda.get_device_name(index),
                             memory_free_mb=free // 2**20, memory_total_mb=total // 2**20,
                             memory_used_mb=(total - free) // 2**20))
    mps = getattr(torch.backends, "mps", None)
    result = {"gpus": gpus, "mps": bool(mps and mps.is_available())}
    if not gpus and shutil.which("nvidia-smi"):
        try:
            cards = subprocess.run(["nvidia-smi", "-L"], timeout=4, capture_output=True)
            if cards.returncode == 0 and b"GPU " in cards.stdout:
                result["warning"] = "cuda_unavailable"
        except (OSError, subprocess.SubprocessError):
            pass
    return result


def inventory():
    try:
        process = subprocess.run([sys.executable, __file__], capture_output=True,
                                 timeout=30, check=True)
        return json.loads(process.stdout)
    except (OSError, ValueError, subprocess.SubprocessError):
        return {"gpus": [], "mps": False, "warning": "probe_failed"}


if __name__ == "__main__":
    import torch

    print(json.dumps(detect(torch)))
