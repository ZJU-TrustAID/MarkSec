# MarkSec: Text Watermarking Toolkit

[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-167E82)](LICENSE)

[中文](README.md)

MarkSec accompanies Chapter 7 of *Trustworthy LLMs: Models*. It provides text watermark generation, detection and scrubbing through a Python API, a CLI, and an interactive workbench. The original research repository is [MarkSec-Paper](https://github.com/ZJU-TrustAID/MarkSec-Paper).

The interactive engine supports KGW, Unigram, SynthID and UW, and the LLMP, SIRA and SA scrubbing methods. SA currently supports KGW and Unigram; SIRA requires an instruction model with a chat template. See [the benchmark guide](docs/benchmark.md) for the batch experiment engine and its additional dependencies.

## Installation

Repository access, Conda, and Python 3.11 or 3.12 are required.

```bash
git clone https://github.com/ZJU-TrustAID/MarkSec.git
cd MarkSec
conda create -n marksec python=3.11 -y
conda activate marksec
```

For CPU-only use, you can first install the CPU build of PyTorch. For NVIDIA GPUs, choose a compatible build using the [official PyTorch instructions](https://pytorch.org/get-started/locally/). MarkSec supports PyTorch 2.4 and 2.5.

```bash
# Run this step for a CPU-only installation
python -m pip install torch==2.5.1 --index-url https://download.pytorch.org/whl/cpu
```

Then install the toolkit:

```bash
python -m pip install -e ".[api]"
```

If PyTorch is not already installed, pip selects a version that satisfies the toolkit's dependencies; on Linux this can include large CUDA packages. The Qwen model below requires about 3 GB for its weights, so allow enough space for both dependencies and models.

Preset replay does not load a model. Real calls check the local model snapshot first and download missing Hugging Face models under the model directory as `<org>/<name>`. A standalone checkout defaults to its own `models/`; Hub integration uses the Hub's shared directory. `TRUSTLLM_MODELS_ROOT` sets the model directory and takes precedence over the compatible `HF_MODELS_ROOT` variable. The default download endpoint is `https://hf-mirror.com`; set `HF_ENDPOINT` before starting to use another endpoint. The first download may take time. A local model directory also works as `--model`.

## Code Usage

### CLI

```bash
prompt="What do blue whales eat?"
model="Qwen/Qwen2.5-1.5B-Instruct"
marksec generate --model "$model" --method KGW \
  --prompt "$prompt" --max-new-tokens 128 --out generated.json

text=$(python -c 'import json; print(json.load(open("generated.json", encoding="utf-8"))["variants"][0]["text"])')
marksec detect --model "$model" --method KGW --text "$text" --out detection.json

marksec scrub --model "$model" --method KGW --attack LLMP \
  --prompt "$prompt" --text "$text" --max-new-tokens 128 --out scrubbed.json
```

Run these commands in the same terminal. They read the generated answer from the report and use it for detection and rewriting; the scrub report includes detection of the rewritten text. A short text may not provide enough evidence for a reliable decision. Omit `--out` to print JSON. Use `--device auto`, `cpu`, or `cuda:0`; see `marksec --help` and each subcommand's help for options. UW detection requires the original prompt, model, key, and matching method parameters. The existing configuration-driven `marksec` command remains available for batch experiments.

### Python

```python
from marksec import Watermarker

watermarker = Watermarker(model="Qwen/Qwen2.5-1.5B-Instruct", method="KGW")
generated = watermarker.generate("What do blue whales eat?", max_new_tokens=128)
text = generated["variants"][0]["text"]
generated.save("generated.json")
print(watermarker.detect(text)["variant"]["detection"])
watermarker.scrub(text, prompt="What do blue whales eat?", attack="LLMP", max_new_tokens=128).save("scrubbed.json")
```

Models are released after each call by default. Use `keep_model=True` to reuse a model, then call `close()` or use a `with` block. Reports are dictionaries with `to_dict()` and `save(path)`. Detection and scrubbing must use the same method and parameters as generation. For UW, retain the original prompt, model and key; its default key is stored in `~/.config/marksec/uw.key`, configurable with `MARKSEC_UW_KEY` or `MARKSEC_UW_KEY_FILE`.

## Interactive Demo

```bash
marksec-api --host 127.0.0.1 --port 8000
```

Open <http://127.0.0.1:8000/>. Preset replay uses bundled teaching examples without loading a model. Live mode uses a configured model and supports manual release or a timed resident period. The standalone page provides language switching and reset; when embedded, it follows TrustLLM Hub settings. See [integration documentation](docs/integration.md) and `/docs` on the running service. `chapter.yaml` and `setup.sh` provide Hub integration; standalone use does not require Hub or Node.js.

## License

[Apache-2.0](LICENSE); third-party notices are in [NOTICE](NOTICE). Model and dataset licenses apply separately.
