# MarkSec: Text Watermarking Toolkit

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
python -m pip install -e ".[api]"
```

Install a PyTorch build compatible with your CUDA environment if using a GPU. Preset replay does not load a model. Real calls check the local model snapshot first and download missing Hugging Face models under the model directory as `<org>/<name>`. An editable standalone checkout defaults to its own `models/`; Hub integration uses the Hub's shared model directory. Set `HF_MODELS_ROOT` to use another directory.

## Code Usage

### CLI

```bash
marksec-toolkit generate --model Qwen/Qwen2.5-1.5B-Instruct --method KGW \
  --prompt "What do blue whales eat?" --out generated.json
marksec-toolkit detect --model Qwen/Qwen2.5-1.5B-Instruct --method KGW \
  --text "Text to check" --out detection.json
marksec-toolkit scrub --model Qwen/Qwen2.5-1.5B-Instruct --method KGW \
  --attack LLMP --prompt "Original prompt" --text "Watermarked answer" --out scrubbed.json
```

Omit `--out` to print JSON. Use `--device auto`, `cpu`, or `cuda:0`; see `marksec-toolkit --help` and each subcommand's help for options. UW detection requires the original prompt, model, key, and matching method parameters. The existing configuration-driven `marksec` command remains available for batch experiments.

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
