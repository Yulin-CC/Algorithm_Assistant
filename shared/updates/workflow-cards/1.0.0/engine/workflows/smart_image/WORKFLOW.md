# 用 SmartImage 做图片描述、目标定位、标注分级和漏标分析

1. 在 engine/tools/0-General/0-SmartImage/ 下按需找 describe.py、locate.py、overlay.py。先用本地叠图核对坐标系、方向和类别，再决定是否需要模型。
2. 按 vision-annotation 核对授权与服务。label_grade.py 分级已有标注，label_miss.py 查缺失目标。按图和对象保留原始回答、解析结果与失败原因。
3. 分别抽查 fit、adjust、wrong 和未判定样例，区分服务失败与无目标。输出建议改动及证据图，保留原标。

## Qwen 工具选择

先检查 qwen/util/ 的实际入口。整图描述用 describe.py，定位用 wevisone/util/locate.py，坐标检查用 overlay.py。已有框逐框定档用 label_grade.py，复核后需要过滤才用 label_filter.py 对副本过滤 wrong。查漏走 label_miss.py。分别汇总原始数、各档数、过滤数与未判定数，解析失败不得计入 wrong。


## 按复核结果选择分支

先核实对应服务和实际入口参数。仅过滤时预览副本和逐项差异，fit 和 adjust 都表示目标存在。保存原响应，出现 present 与 wrong 冲突时复核位置，不自动删框。定档、补标、修正与结果分析分别留证。
- 查漏使用 label_miss.py，遮住已有区域再找漏点。导出 draft/miss/ 与 crop/，密集点按上下文裁图。补标用 opt_fill.py，核对 box 或 mask、定位后端与 SAM 修边。明确要求直出时才关闭修边，写 draft/fill/。
- 调整普通实例用 opt_adjust.py，以框中心作为提示。变化检测用 --masks 和已确认提示让 Qwen 重新报点，再交 SAM，写 draft/adjust/。调度前核对模型服务，脚本不代替服务切换。
- 分析用 analysis.py，只有预测时不伪造 GT。区分未查漏与零漏检。区分模型裁图、整图证据和结果 JSON。汇报 summary.md、待核目录及 wrong、adjust 数量，续跑按模型与输入核查原结果。
