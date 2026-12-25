---
name: vision-annotation
description: >-
  根据现有标注、审核目标和人审安排选择预标、复核或迭代方案。
  Use when 识图, 描述图像, 误检过滤, 叠图质检, 掩膜分析, 漏检,
  标签调整, 改标签, 换类别, 金字塔, 伪标, WeVisOne OCR,
  or the user names vision-annotation, agent-smart_image,
  agent-pyramidlabel, tool-annotation.
---

# 标注审核策略

| 判断依据 | 参考 |
|---|---|
| 已有伪框，只判类别。位置偏差不判错，无法辨认留待复核，保护其他标注 | [伪标签类别审核](../../../engine/workflows/clean-class/WORKFLOW.md) |
| 人工通过移动裁图换类。缺图、重名、下划线目录可能丢框或错类，人审未完成禁止回写 | [人工改类](../../../engine/tools/references/annotation-box_relabel.md) |
| 需要判断覆盖范围、位置、漏标或修正形状 | [分级与查漏](../../../engine/tools/0-General/0-SmartImage/GUIDE.md) |
| 没有初始标注，需要模型生成待审候选 | [预标注](../../../engine/tools/references/annotation-prelabel.md) |
| 有种子金标、可分轮训练且有人工验收资源。未授权伪标入库时选择全量人审 | [金字塔标注](../../../engine/tools/references/annotation-pyramid_label.md) |
| 人要校验标注或看图文产物时，打开本机平台独立页。校验走副本，不改原标 | [本机平台看图页](../../../engine/tools/references/annotation-platform_view.md) |
| 要在本机逐框保留、改框或剔除误检，且不改原 LabelMe | [矩形框审阅](../../../engine/tools/2-VisualEngine/GUIDE.md) |

相邻反例：本端由数据工程师执行，不另开标注进程。`analysis.py` 测试报告归测试工程师。不改原 LabelMe。变化检测漏检须先确认提示词再开跑，不走 GroundingPI。`label_grade` 的 wrong 不能直接当伪框类别误检。为具体目标挖负样本窗时，中心偏移须组长定，不擅自加减。
