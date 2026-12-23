# MarkSec：文本水印工具包

[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-167E82)](LICENSE)

[English](README.en.md)

MarkSec 是《可信大模型·模型篇》第七章配套工具包，提供文本水印生成、检测与擦除。代码调用支持命令行和 Python；在线工作台提供预设回放与实时模型两种模式。论文相关的原仓库见 [MarkSec-Paper](https://github.com/ZJU-TrustAID/MarkSec-Paper)。

交互接口支持 KGW、Unigram、SynthID、UW 水印，以及 LLMP、SIRA、SA 擦除。SA 当前仅支持 KGW 和 Unigram；SIRA 需要支持聊天模板的指令模型。批量实验的算法和依赖见 [benchmark 文档](docs/benchmark.md)。单次回放或运行结果不能代表方法的整体性能。

## 安装与配置

需要有仓库访问权限、Conda 和 Python 3.11 或 3.12。克隆后在仓库目录执行：

```bash
git clone https://github.com/ZJU-TrustAID/MarkSec.git
cd MarkSec
conda create -n marksec python=3.11 -y
conda activate marksec
```

如需只在 CPU 上运行，可先安装 PyTorch 的 CPU 版本。使用 NVIDIA GPU 时，请先按照 [PyTorch 官方说明](https://pytorch.org/get-started/locally/)选择与机器兼容的版本。MarkSec 支持 PyTorch 2.4 或 2.5。

```bash
# 仅 CPU 安装时执行
python -m pip install torch==2.5.1 --index-url https://download.pytorch.org/whl/cpu
```

然后安装工具包：

```bash
python -m pip install -e ".[api]"
```

如果未预先安装 PyTorch，pip 会选择符合依赖条件的版本；Linux 上的默认安装可能包含较大的 CUDA 依赖。下面的 Qwen 模型权重约 3 GB，请为依赖与模型预留空间。

预设回放不加载模型；实时运行及下面的代码示例需要本地模型或网络可访问的 Hugging Face 模型。模型 ID 会先匹配本地模型快照，缺失时在真实调用前下载到模型目录下的 `<org>/<name>`。独立源码安装默认使用仓库内的 `models/`，Hub 集成默认使用 Hub 的共享模型目录。`TRUSTLLM_MODELS_ROOT` 可指定模型目录，优先级高于兼容变量 `HF_MODELS_ROOT`。默认下载端点为 `https://hf-mirror.com`；如需使用其他端点，请在启动前设置 `HF_ENDPOINT`。首次下载可能耗时，也可将 `--model` 换成本地模型目录。

## 代码调用

### 命令行

```bash
prompt="What do blue whales eat?"
model="Qwen/Qwen2.5-1.5B-Instruct"
marksec generate --model "$model" \
  --method KGW --prompt "$prompt" --max-new-tokens 128 --out generated.json

text=$(python -c 'import json; print(json.load(open("generated.json", encoding="utf-8"))["variants"][0]["text"])')
marksec detect --model "$model" \
  --method KGW --text "$text" --out detection.json

marksec scrub --model "$model" \
  --method KGW --attack LLMP --prompt "$prompt" --text "$text" \
  --max-new-tokens 128 --out scrubbed.json
```

请在同一个终端依次运行这些命令。示例从生成报告中读取回答，再对同一段文本检测和改写；改写报告也包含改写后的检测结果。短文本可能无法得到有把握的检测结论。`--out` 可省略，结果会输出到终端。`--device` 可设为 `auto`、`cpu` 或 `cuda:0`，`--max-new-tokens` 控制生成或改写长度。UW 检测必须传入原始 `--prompt`，并使用生成时相同的模型、密钥和方法参数。帮助信息见 `marksec --help` 及各子命令的 `--help`。

已有的 `marksec -g configs/general.yaml -c <实验配置>` 保留用于配置驱动的批量实验，详见 [benchmark 文档](docs/benchmark.md)。

### Python

```python
from marksec import Watermarker

watermarker = Watermarker(model="Qwen/Qwen2.5-1.5B-Instruct", method="KGW")
generated = watermarker.generate("What do blue whales eat?", max_new_tokens=128)
text = generated["variants"][0]["text"]
generated.save("generated.json")

detection = watermarker.detect(text)
print(detection["variant"]["detection"])

scrubbed = watermarker.scrub(text, prompt="What do blue whales eat?", attack="LLMP", max_new_tokens=128)
scrubbed.save("scrubbed.json")
```

默认每次调用结束释放模型。需要多次复用时，可使用 `Watermarker(..., keep_model=True)`，结束时调用 `close()`，或在 `with` 语句中使用。`generate`、`detect` 和 `scrub` 返回可当字典使用的报告，支持 `to_dict()` 和 `save(path)`。检测和擦除必须与生成使用一致的方法及参数。UW 需要相同模型、密钥和原始问题；默认密钥保存在 `~/.config/marksec/uw.key`，也可通过 `MARKSEC_UW_KEY` 或 `MARKSEC_UW_KEY_FILE` 配置。

## 在线演示

完成安装后在仓库目录运行以下命令。源码入口为 `python -m web_demo.server`，Hub 通过同一入口传入配置。

```bash
marksec-api --host 127.0.0.1 --port 8000
```

打开 <http://127.0.0.1:8000/>。**预设回放**读取内置教学案例，不加载模型；**实时模型**使用环境配置中的真实模型。独立页面提供中英文切换和重置；嵌入 TrustLLM Hub 时跟随 Hub 的公共配置。工作台的模型默认在调用后释放，可设置空闲驻留时间，也可手动释放。

接口说明见 [集成文档](docs/integration.md)，服务启动后可访问 `/docs`。`chapter.yaml` 和 `setup.sh` 用于 Hub 集成；独立运行不需要 Hub 或 Node.js。`webpage/` 是历史 Next.js 页面，当前 Hub 和独立入口使用 `marksec/api/static/` 工作台。历史说明保存在 [docs/legacy-readme.md](docs/legacy-readme.md)。

## 许可

本项目采用 [Apache-2.0](LICENSE)，第三方声明见 [NOTICE](NOTICE)；模型和数据使用时需遵守各自许可。
