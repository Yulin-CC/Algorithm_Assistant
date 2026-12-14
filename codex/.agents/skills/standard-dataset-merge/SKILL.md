---
name: standard-dataset-merge
description: 合并多源数据或规范化 YOLO、YOLOE、变化检测数据集时使用。
---

# 合并多源数据或规范化 YOLO、YOLOE、变化检测数据集

1. 逐源统计图像、标注、空样本和类别表。先冻结验证集，按来源和相对路径解决同名冲突，内容去重并保留旧 ID 到新 ID 的映射。
2. 在新目录按 vision-data 转换。YOLO 检测按类别数 audit。变化检测用 cd_pair.py 核对前后时相、尺寸和掩码，按组划分。
3. YOLOE 开集核对 caption 与 tokens_positive 的字符范围，按目标加载器生成 train_segm.json 和缓存。排除与验证集同名或重复的训练样本后重建缓存。逐源对账并抽查叠图。

转换前明确是否成对重命名，未指定时保留原名并列出选择。选用团队格式时确认 Train-[project_name]-[date]-xxxxx 和扩展名，先生成映射预览。下方所有整理与去重仅在独立输出执行，按实际工具核实参数。

执行前读[对应格式和完整示例](references/formats.md)，只选本次涉及的部分。
