---
name: vision-annotation
description: 根据现有标注、审核目标和人审安排选择预标、复核或迭代方案。
---

# 标注审核策略

| 判断依据 | 参考 |
|---|---|
| 已有伪框，只判类别。位置偏差不判错，无法辨认留待复核，保护其他标注 | [伪标签类别审核](../../../engine/workflows/annotation-pseudo_label_verify/WORKFLOW.md) |
| 人工通过移动裁图换类。缺图、重名、下划线目录可能丢框或错类，人审未完成禁止回写 | [人工改类](../../../engine/workflows/annotation-box_relabel/WORKFLOW.md) |
| 需要判断覆盖范围、位置、漏标或修正形状 | [分级与查漏](../../../engine/tools/0-General/0-SmartImage/GUIDE.md) |
| 没有初始标注，需要模型生成待审候选 | [预标注](../../../engine/workflows/annotation-prelabel/WORKFLOW.md) |
| 有种子金标、可分轮训练且有人工验收资源。未授权伪标入库时选择全量人审 | [金字塔标注](../../../engine/workflows/annotation-pyramid_label/WORKFLOW.md) |
