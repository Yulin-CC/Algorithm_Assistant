---
name: vision-data
description: 判断数据转换、划分、质检和视觉预标后端，识别同源泄漏。
---

# 数据来源与处理策略

| 判断依据 | 参考 |
|---|---|
| 多源合并先比较语义再对齐类别 ID。同名异图保留映射，同图异标隔离复核，同源视频和时相组不跨划分 | [整理与划分](../../../engine/workflows/dataset-merge/WORKFLOW.md) |
| 已有 YOLO 检测框可用 audit。多边形按分割规范检查。缺标和确认无目标分别计数 | [格式选择](../../../.dsh/standards/dataset/general.md) |
| 整图分类用 Qwen，文字定位考虑 GroundingPI，视觉示例考虑 WeVisionE，提示分割考虑 SAM3，已有检测权重考虑 YOLO26。最终取决于可用后端和交付形状 | [后端核验](../../../engine/tools/1-DataEngine/GUIDE.md) |
| 已有预测与真值冲突，需区分漏标和误检 | [弱标签复核](../../../engine/workflows/annotation-gt_rectify/WORKFLOW.md) |
