from pathlib import Path
from runpy import run_path
from unittest.mock import patch
import subprocess

import pytest

inventory = run_path(str(Path(__file__).resolve().parents[1] / "marksec/api/device_inventory.py"))["inventory"]
CARDS = "00000000:38:00.0, GPU-b123, L40, 0, 1024\n00000000:16:00.0, GPU-a123, A100, 512, 2048\n"


@pytest.mark.parametrize("mask,names", [
    (None, ["A100", "L40"]), ("1,0", ["L40", "A100"]), ("GPU-b, GPU-a123", ["L40", "A100"]),
    ("", []), ("-1", []), ("0,-1,1", ["A100"]),
])
def test_visible_order(monkeypatch, mask, names):
    monkeypatch.setattr("sys.platform", "linux")
    monkeypatch.delenv("CUDA_VISIBLE_DEVICES", raising=False)
    if mask is not None:
        monkeypatch.setenv("CUDA_VISIBLE_DEVICES", mask)
    with patch("subprocess.run") as run:
        run.return_value.stdout = CARDS
        result = inventory()
    if names:
        run.assert_called_once()
        assert run.call_args.args[0][0] == "nvidia-smi"
    assert "warning" not in result
    assert [(g["index"], g["name"]) for g in result["gpus"]] == list(enumerate(names))
    for gpu in result["gpus"]:
        assert gpu["memory_free_mb"] == (0 if gpu["name"] == "L40" else 512)


def test_timeout(monkeypatch):
    monkeypatch.setattr("sys.platform", "linux")
    monkeypatch.delenv("CUDA_VISIBLE_DEVICES", raising=False)
    with patch("subprocess.run", side_effect=subprocess.TimeoutExpired("nvidia-smi", 5)):
        assert inventory() == {"gpus": [], "mps": False, "warning": "probe_failed"}


def test_apple_silicon_without_torch_or_cuda(monkeypatch):
    monkeypatch.setattr("sys.platform", "darwin")
    monkeypatch.setenv("CUDA_VISIBLE_DEVICES", "-1")
    inventory.__globals__["apple_silicon"].cache_clear()
    with patch("platform.machine", return_value="arm64"), patch("subprocess.run") as run:
        assert inventory() == {"gpus": [], "mps": True}
        run.assert_not_called()
    inventory.__globals__["apple_silicon"].cache_clear()


def test_no_nvidia_utility(monkeypatch):
    monkeypatch.setattr("sys.platform", "linux")
    monkeypatch.delenv("CUDA_VISIBLE_DEVICES", raising=False)
    with patch("subprocess.run", side_effect=FileNotFoundError):
        assert inventory() == {"gpus": [], "mps": False}
