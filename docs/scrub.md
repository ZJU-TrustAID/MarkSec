# 水印擦除

先运行[生成与检测示例](watermark.md#kgw)，在同一终端保留 `model`、`prompt` 和 `text`。下面各命令都从原回答开始，结果分别保存。若使用其他水印，请同步替换 `--method`。

命令行用 `--attack` 指定擦除方法。Python 中可调用 `wm.scrub(text, prompt=prompt, attack="LLMP", max_new_tokens=128)`，其中 `wm` 是生成时的 Watermarker 实例。改写报告的 `text` 是新回答，`detection` 是重新检测的结果。

## LLMP

用大语言模型改写原回答。先检查食物种类和捕食步骤是否保留，再比较改写前后的水印分数。如果回答在句中截断，可增大 `--max-new-tokens`。

```bash
marksec scrub --model "$model" --method KGW --attack LLMP --prompt "$prompt" --text "$text" --max-new-tokens 128 --out llmp.json
```

## SIRA

依据词元自信息进行两阶段改写。请选择支持聊天模板的指令模型。比较原回答和改写结果时，重点检查专有名词、数量和因果关系。

```bash
marksec scrub --model "$model" --method KGW --attack SIRA --prompt "$prompt" --text "$text" --max-new-tokens 128 --out sira.json
```

## SA

通过概率平滑和重采样削弱水印信号。当前仅支持 KGW 与 Unigram。使用 Unigram 时，先运行 [Unigram 示例](watermark.md#unigram)，并把下面的 KGW 改为 Unigram。

```bash
marksec scrub --model "$model" --method KGW --attack SA --prompt "$prompt" --text "$text" --max-new-tokens 128 --out sa.json
```

请将原始报告 `detection.json` 的 `variant.detection` 与各改写报告的 `detection` 对照。分数下降后仍可能达到检出阈值。多样本比较见[批量实验指南](benchmark.md)。
