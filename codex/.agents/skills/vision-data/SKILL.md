---
name: vision-data
description: 检查 YOLO 框、转换 LabelMe 或 COCO、合并数据集、裁剪或划分训练验证集时使用。
---

# 数据整理与质检

1. 确认检测、分割、分类或变化检测任务，抽查相对路径、尺寸、类别表、空标语义与划分。对 YOLO 检测集执行 `py -3 assistant.py audit "数据集根" --classes 类别数`。缺失标签单列，空文件是候选负样本。多边形不走该命令。
2. 脚本在 engine/tools/1-DataEngine/0-Data-Organize/util/。先读相应脚本参数。LabelMe 转 YOLO 用 convert_json2txt.py，显式指定 --dataset、--json-dir、--txt-dir、--yaml、--task detect 或 segment。names 索引应从 0 连续，检查跳过的类别与形状。反向用 convert_txt2json.py。
3. 合并前建立来源到目标的类别和文件名映射，按场景或视频分组，跨集合查重，记录划分种子。先写新目录，核对转换前后文件数、实例数、类别分布、异常清单与抽样叠图。不要把丢标当成负样本。
