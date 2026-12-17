from pathlib import Path
from runpy import run_path
from unittest.mock import Mock, patch


def test_visible_order_and_zero_free_memory():
    detect = run_path(str(Path(__file__).resolve().parents[1] / "marksec/api/device_inventory.py"))["detect"]
    torch = Mock()
    torch.cuda.device_count.return_value = 2
    torch.cuda.get_device_properties.side_effect = [Mock(uuid="b"), Mock(uuid="a")]
    with patch("shutil.which", return_value="nvidia-smi"), patch(
        "subprocess.check_output", return_value="GPU-a, 512, 2048\nGPU-b, 0, 1024\n"
    ):
        result = detect(torch)
    assert "warning" not in result
    assert [(g["index"], g["memory_free_mb"], g["memory_total_mb"])
            for g in result["gpus"]] == [(0, 0, 1024), (1, 512, 2048)]
    torch.cuda.mem_get_info.assert_not_called()


def test_fallback_isolates_one_failed_query():
    detect = run_path(str(Path(__file__).resolve().parents[1] / "marksec/api/device_inventory.py"))["detect"]
    torch = Mock()
    torch.cuda.device_count.return_value = 2
    torch.cuda.mem_get_info.side_effect = [RuntimeError("out of memory"), (512 << 20, 1024 << 20)]
    with patch("shutil.which", return_value=None):
        result = detect(torch)
    assert "warning" not in result
    assert [gpu["memory_free_mb"] for gpu in result["gpus"]] == [None, 512]
