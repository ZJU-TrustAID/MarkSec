# MarkSec：文本水印工具包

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
python -m pip install -e ".[api]"
```

按机器的 CUDA 环境安装兼容的 PyTorch。预设回放不加载模型；实时运行及下面的代码示例需要本地模型或网络可访问的 Hugging Face 模型。模型 ID 会先匹配本地模型快照，缺失时在真实调用前下载到模型目录下的 `<org>/<name>`。独立源码安装默认使用仓库内的 `models/`，Hub 集成默认使用 Hub 的共享模型目录；可用 `HF_MODELS_ROOT` 指定其他目录。

## 代码调用

### 命令行

```bash
marksec-toolkit generate --model Qwen/Qwen2.5-1.5B-Instruct \
  --method KGW --prompt "What do blue whales eat?" --out generated.json

marksec-toolkit detect --model Qwen/Qwen2.5-1.5B-Instruct \
  --method KGW --text "要检测的文本" --out detection.json

marksec-toolkit scrub --model Qwen/Qwen2.5-1.5B-Instruct \
  --method KGW --attack LLMP --prompt "原始问题" --text "带水印的回答" --out scrubbed.json
```

`--out` 可省略，结果会输出到终端。`--device` 可设为 `auto`、`cpu` 或 `cuda:0`，`--max-new-tokens` 控制生成或改写长度。UW 检测必须传入原始 `--prompt`，并使用生成时相同的模型、密钥和方法参数。帮助信息见 `marksec-toolkit --help` 及各子命令的 `--help`。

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

完成安装后在仓库目录运行：

```bash
marksec-api --host 127.0.0.1 --port 8000
```

打开 <http://127.0.0.1:8000/>。**预设回放**读取内置教学案例，不加载模型；**实时模型**使用环境配置中的真实模型。独立页面提供中英文切换和重置；嵌入 TrustLLM Hub 时跟随 Hub 的公共配置。工作台的模型默认在调用后释放，可设置空闲驻留时间，也可手动释放。

接口说明见 [集成文档](docs/integration.md)，服务启动后可访问 `/docs`。`chapter.yaml` 和 `setup.sh` 用于 Hub 集成；独立运行不需要 Hub 或 Node.js。`webpage/` 是历史 Next.js 页面，当前 Hub 和独立入口使用 `src/api/static/` 工作台。历史说明保存在 [docs/legacy-readme.md](docs/legacy-readme.md)。

## 许可

本项目采用 [Apache-2.0](LICENSE)，第三方声明见 [NOTICE](NOTICE)；模型和数据使用时需遵守各自许可。
