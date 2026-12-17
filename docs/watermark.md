# 水印生成与检测

先按[安装说明](../README.md#安装与配置)配置环境。在命令行中用 `--method` 选择水印，在 Python 中给 `Watermarker` 传入同名的 `method` 参数。方法名区分大小写。

下列各节的两条命令需要在同一个终端中依次运行。更换方法后请重新生成回答，再检测这次生成的文本。生成报告中的 `variants[0].text` 是回答，检测报告中的 `variant.detection` 是检测结果。

## KGW

生成每个词元前，模型根据上下文确定绿名单，提高名单内词元的分数。检测时按相同规则重建各位置的绿名单。观察 `z_score`，它反映命中次数超出随机预期的程度。

```bash
model="Qwen/Qwen2.5-1.5B-Instruct"
prompt="请介绍蓝鲸的食性和捕食过程。"
marksec generate --model "$model" --method KGW --prompt "$prompt" --max-new-tokens 128 --out generated.json
text=$(python -c 'import json; print(json.load(open("generated.json", encoding="utf-8"))["variants"][0]["text"])')
marksec detect --model "$model" --method KGW --prompt "$prompt" --text "$text" --out detection.json
```

## Unigram

同一密钥和词表下，各位置共用一份绿名单。检测时应沿用生成时的分词器和名单参数。与 KGW 对照时，注意同一词元在不同上下文中的名单归属是否变化。

```bash
model="Qwen/Qwen2.5-1.5B-Instruct"
prompt="请介绍蓝鲸的食性和捕食过程。"
marksec generate --model "$model" --method Unigram --prompt "$prompt" --max-new-tokens 128 --out generated.json
text=$(python -c 'import json; print(json.load(open("generated.json", encoding="utf-8"))["variants"][0]["text"])')
marksec detect --model "$model" --method Unigram --prompt "$prompt" --text "$text" --out detection.json
```

## SynthID

SynthID-Text 在抽样时使用多层水印信号。检测时保持 n-gram 长度与生成时一致。报告中的 `mean_g` 表示有效位置的层均值，工具包用多数层命中数计算 `z_score`。有效词元过少时，分数可能为空。

```bash
model="Qwen/Qwen2.5-1.5B-Instruct"
prompt="请介绍蓝鲸的食性和捕食过程。"
marksec generate --model "$model" --method SynthID --prompt "$prompt" --max-new-tokens 128 --out generated.json
text=$(python -c 'import json; print(json.load(open("generated.json", encoding="utf-8"))["variants"][0]["text"])')
marksec detect --model "$model" --method SynthID --prompt "$prompt" --text "$text" --out detection.json
```

## UW

UW 对模型的词元概率做无偏重加权。检测时必须传入生成时的原始提示词，并沿用相同模型、方法参数和密钥。默认密钥位于 `~/.config/marksec/uw.key`。判定时比较 p 值上界与阈值。重复上下文会被屏蔽。

```bash
model="Qwen/Qwen2.5-1.5B-Instruct"
prompt="请介绍蓝鲸的食性和捕食过程。"
marksec generate --model "$model" --method UW --prompt "$prompt" --max-new-tokens 128 --out generated.json
text=$(python -c 'import json; print(json.load(open("generated.json", encoding="utf-8"))["variants"][0]["text"])')
marksec detect --model "$model" --method UW --prompt "$prompt" --text "$text" --out detection.json
```

接下来可用[水印擦除方法](scrub.md)改写同一段回答，再比较检测结果。
