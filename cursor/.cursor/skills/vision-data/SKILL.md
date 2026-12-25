---
name: vision-data
description: >-
  判断数据转换、划分、质检和视觉预标后端，识别同源泄漏。
  Use when 整理数据集, 数据引擎, 预标注, 图像分类, YOLO26, SAM3,
  GroundingPI, WeVisOne 检测, classify, detseg, jsons-det-pre,
  数据集合并, or the user names vision-data, agent-data_engine,
  standard-dataset_merge.
---

# 数据来源与处理策略

| 判断依据 | 参考 |
|---|---|
| 多源合并先比较语义再对齐类别 ID。同名异图保留映射，同图异标隔离复核，同源视频和时相组不跨划分 | [整理与划分](../../../engine/workflows/organize-merge/WORKFLOW.md) |
| 已有 YOLO 检测框可用 audit。多边形按分割规范检查。缺标和确认无目标分别计数 | [格式选择](../../../.cursor/standards/dataset/general.md) |
| 整图分类用 Qwen，文字定位考虑 GroundingPI，视觉示例考虑 WeVisOne，提示分割考虑 SAM3，已有检测权重考虑 YOLO26。最终取决于可用后端和交付形状 | [后端核验](../../../engine/tools/1-DataEngine/GUIDE.md) |
| 已有预测与真值冲突，需区分漏标和误检 | [弱标签复核](../../../engine/tools/references/annotation-gt_rectify.md) |
| 只查询 YOLOE 验证集目录，不跑合并 | [YOLOE val](../../../.cursor/standards/dataset/yoloe-val.md) |
| 整理或清洗后要人看图片数、已标注数和类别时，打开本机平台统计页。目录须是 `images/` + `jsons-bbox/` | [本机平台看图页](../../../engine/tools/references/annotation-platform_view.md) |

相邻反例：`data_root` 必须来自用户或派工，禁止猜盘。未接线的 GD 行停住，不用别的叶子顶替。旧说法「Qwen 检测」改走 GroundingPI。WeVisOne 不通时不改走 Qwen 或 GroundingPI。出框即止，定档和 `jsons-det-pre` 落盘走标注决策。本机整理叶含 `cd_register.py`、`cd_image_tiling.py`，配准与切片可按环境核实，不要当成缺失。
