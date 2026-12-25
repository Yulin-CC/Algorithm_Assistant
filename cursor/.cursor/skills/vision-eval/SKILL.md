---
name: vision-eval
description: >-
  判断有无真值、版本是否可比以及如何区分模型问题与标注问题。
  Use when 验证, 推理, 指标, 可视化分析, 误检漏检, FP/FN,
  testlog, or the user names vision-eval.
---

# 评测口径与误差归因

| 判断依据 | 参考 |
|---|---|
| 无可靠真值时只报告预测和抽样观察。有真值时按任务选择检测、分类或掩码指标 | [评测与推理](../../../engine/tools/references/experiment-evaluate.md) |
| 版本对比要求同一划分、预处理和阈值。条件不一致时标出差异，不直接归因为模型改进 | [对照约定](../../../.cursor/standards/project/experiments.md) |
| 重复预测和未匹配真值先按评测口径计数。疑似漏标保留独立复核清单，不回改当前评测基准 | [漏标复核](../../../engine/tools/references/annotation-gt_rectify.md) |
| 目标存在但形状不准时单列定位问题 | [区域质量分析](../../../engine/tools/0-General/0-SmartImage/GUIDE.md) |
| 推理和叠图已由助手写出、要给人翻看时，打开本机只读看图页。指标仍由助手算，指标可视化本轮不接 | [本机平台看图页](../../../engine/tools/references/annotation-platform_view.md) |

相邻反例：指标只出 `1-Testdir`，禁止用 `0-Feedback` 算精确率。新版本默认同一套数据对照上一版，派工没写上一版就停。YOLOE 不套 Feedback / Testdir 目录名，以该仓 `0-Agent-demo/SKILL.md` 为准。`label_grade` 挖负样本归数据工程师。变化检测 png 掩膜不套框的弱标签流程。
