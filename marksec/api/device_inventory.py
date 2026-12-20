"""Identify Apple Silicon and visible NVIDIA GPUs without starting a Python worker or loading torch."""
import csv
from functools import lru_cache
import os
import platform
import subprocess
import sys


@lru_cache(maxsize=1)
def apple_silicon() -> bool:
    """Hardware hint only. Check PyTorch MPS in the model process."""
    if platform.machine().lower() == "arm64":
        return True
    # Python under Rosetta reports x86_64 on Apple Silicon.
    try:
        result = subprocess.run(
            ["/usr/sbin/sysctl", "-in", "sysctl.proc_translated"],
            capture_output=True, text=True, timeout=1, check=True,
        )
        return result.stdout.strip() == "1"
    except (OSError, subprocess.SubprocessError):
        return False


def _visible(cards, mask):
    # Workers use CUDA_DEVICE_ORDER=PCI_BUS_ID before applying the same mask.
    cards.sort(key=lambda row: row[0])
    if mask is None:
        return cards
    selected = []
    for item in mask.split(","):
        token = item.strip()
        if token in ("", "-1"):
            break
        if token.isdecimal() and int(token) < len(cards):
            card = cards[int(token)]
        elif token.startswith("GPU-"):
            matches = [row for row in cards if row[1].startswith(token)]
            if len(matches) != 1:
                raise ValueError("Unknown or ambiguous GPU UUID")
            card = matches[0]
        else:
            break  # CUDA stops enumerating at an invalid ordinal.
        if card in selected:
            raise ValueError("Duplicate GPU")
        selected.append(card)
    return selected


def inventory():
    if sys.platform == "darwin":
        return {"gpus": [], "mps": apple_silicon()}
    mask = os.getenv("CUDA_VISIBLE_DEVICES")
    if mask in ("", "-1"):
        return {"gpus": [], "mps": False}
    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=pci.bus_id,uuid,name,memory.free,memory.total",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, check=True, timeout=5,
        )
        cards = list(csv.reader(result.stdout.splitlines(), skipinitialspace=True))
        gpus = []
        for index, (_, _, name, free, total) in enumerate(_visible(cards, mask)):
            free = int(free) if free.isdecimal() else None
            total = int(total) if total.isdecimal() else None
            used = total - free if free is not None and total is not None else None
            gpus.append(dict(index=index, name=name, memory_free_mb=free,
                             memory_total_mb=total, memory_used_mb=used))
        return {"gpus": gpus, "mps": False}
    except FileNotFoundError:
        # CPU-only machines normally have no NVIDIA utility.
        return {"gpus": [], "mps": False}
    except (OSError, subprocess.SubprocessError, ValueError, csv.Error, IndexError):
        return {"gpus": [], "mps": False, "warning": "probe_failed"}
