---
name: agent-smart-image
description: 用 SmartImage 做图片描述、目标定位、标注分级和漏标分析时使用。
---

# 用 SmartImage 做图片描述、目标定位、标注分级和漏标分析

1. 在 engine/tools/0-General/0-SmartImage/ 下按需找 describe.py、locate.py、overlay.py。先用本地叠图核对坐标系、方向和类别，再决定是否需要模型。
2. 按 vision-annotation 核对授权与服务。label_grade.py 分级已有标注，label_miss.py 查缺失目标。按图和对象保留原始回答、解析结果与失败原因。
3. 分别抽查 fit、adjust、wrong 和未判定样例，区分服务失败与无目标。输出建议改动及证据图，保留原标。

## Qwen 工具选择

先检查 qwen/util/ 的实际入口。整图描述用 describe.py，定位用 wevisone/util/locate.py，坐标检查用 overlay.py。已有框逐框定档用 label_grade.py，复核后需要过滤才用 label_filter.py 对副本过滤 wrong。查漏走 label_miss.py。分别汇总原始数、各档数、过滤数与未判定数，解析失败不得计入 wrong。
