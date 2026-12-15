# 用 SmartImage 做图片描述、目标定位、标注分级和漏标分析

> 本端适配：文中旧名按助手入口表查找。叶包未附 .skill/SKILL.md 时，先读本目录说明及实际脚本的参数、依赖与输出逻辑，再核对 --help。无法确认覆盖行为或服务目标时暂停该分支。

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

---

## 操作详解

执行前核对当前仓的 .cursor/rules/algorithm-assistant.mdc 和本地工具。旧技能名按入口表解析。示例中的路径、版本、设备和工单须替换，外部仓脚本先核实。当前授权、原件保护和本端规范优先。

# 图像理解

  - **概述**: 调度到叶子 `engine/tools/0-General/0-SmartImage`。按模型分目录，**默认 Qwen**（`qwen/`）。理解图像，逐框定档。漏检和 adjust 都先落到一个点再裁图，然后由 GroundingPI、WeVisOne 或 SAM3 定位，Triton SAM 修边。切服务在这两步之间，由组长做。不改原标注。点名 WeVisOne 的 OCR/点/指代走 `wevisone/`（指代掩膜：WeVisOne 框 + Triton SAM）。
  - **日期**: 2026-12-09

## 1 能力

  | # | 能力 | 落点 | 状态 |
  | --- | --- | --- | --- |
  | 1 | 理解图像 | `qwen/util/describe.py` | 已实现，归数据工程师，由组长派 `data-engineer`。默认模型 Qwen。单图写可见内容。有 `A/` 与 `B/` 时左前右后拼在一起，描述两期变化 |
  | 2 | 搭配掩膜/框做误检过滤 | `qwen/util/label_grade.py` | 已实现，归数据工程师，由组长派 `data-engineer`。框和掩膜同一套 `grade`：`fit` 贴合，`adjust` 目标在但区域过大、不完整或错位，`wrong` 是误检。叠图在 `qwen/util/overlay.py`。产物 `draft/<slug>/result/`，`wrong` 和 `adjust` 的裁图抄到 `draft/to_check/<类别>/`。变化检测 `--masks` 另抄 `fit`。**不改写**原标注 |
  | 2b | 按定档过滤误检 | `qwen/util/label_filter.py` | 已实现，归数据工程师。读定档结果，去掉 `grade=wrong` 写进新目录（默认 `<原目录>-drop`），源标注不动。预标链的落盘由本手册做，不交回数据引擎 |
  | 4 | 掩膜/框结果分析 | `qwen/util/analysis.py` | 已实现，归测试工程师，由组长派 `test-engineer`。测试可视化：`--pred`、**省略 `--gt`**。变化检测写 `repro/<版本>/analysis/`（jsons + analysis.json），裁图用 `crop/1-edgeopt_crop/`（修边后；`0-samcd_crop/` 为直出）。写报告才打 Qwen。缺结果时问 Qwen；已有 json 且不 `--force` 则不重问。`wrong` 是误检，`adjust` 单列。变化检测有 `repro/<版本>/draft/miss/` 时计入漏检，没有就写未做 |
  | 3 | 按理解调整掩膜和框 | `qwen/util/opt_adjust.py` | 已实现，归数据工程师，由组长派 `data-engineer`。检测分割：定档 `adjust` 的框中心当作报点，再走补标链。变化检测 `--masks` 由 Qwen 按确认过的提示词重新报点，再交 Triton SAM，不走 GroundingPI。跑前先确认定位什么。不改原标注 |
  | 5 | 文字定位/OCR | `wevisone/util/locate.py ocr` / `ocr_grounding` | 已实现，归数据工程师。全图框字或按给定文字找。产物 `draft/smartimage-wevisone/<task>/`。空地址读 WeVisOne-VL |
  | 6 | 点定位/计数 | `wevisone/util/locate.py point` / `count_box` / `count_point` | 已实现，归数据工程师。点或框计数。不写 `labels/` |
  | 7 | 指代定位/分割 | `wevisone/util/locate.py referring` | 已实现，归数据工程师。`--shape box` 出框；`mask` 为 WeVisOne 框 + Triton SAM。补标也可 `qwen/util/opt_fill.py --locate wevisone` |

  分类、出框、分割预标不走这里（数据引擎）。**预标之后的质检与落盘归本手册**：GroundingPI / Qwen / YOLO26 / SAM3 出完框交回组长后，组长派 `data-engineer` 走本手册做定档、过滤、写 `jsons-det-pre` / `jsons-seg-pre`。本手册自己读叶说明，不反向依赖 `agent-data_engine` 的调度节。框和掩膜都记 `grade=fit|adjust|wrong`。模型先答 `present`：目标在却给 `wrong` 时改成 `adjust`。`wrong` 是误检；`adjust` 是目标在但区域要改，交给 `opt_adjust.py`。定档这一步不改形状。`verdict=ok` 覆盖 `fit` 和 `adjust`。本手册不改原标注。DetSeg 的 `--gate` 不是本手册入口。

## 2 执行

  对上后 Read `REPO/engine/tools/0-General/0-SmartImage/.skill/SKILL.md`（按模型路由，默认 `qwen`）。识图/定档再 Read `REPO/engine/tools/0-General/0-SmartImage/qwen/.skill/SKILL.md`。点名 WeVisOne OCR/点/指代再 Read `wevisone/.skill/SKILL.md`。闸门 `standard-leaf_run`。理解图像、定档和漏检定位都先 `probe.py --skip-sam`。WeVisOne 框任务先 `probe.py --service WeVisOne-VL --skip-sam`；指代 `--shape mask` 或 `--locate wevisone` 且要掩膜时去掉 `--skip-sam`。结果分析复用已有结果，不另开模型。视觉提示本叶不做。类别整图预标不走本手册（数据引擎）。

  **预标链（出框 → 定档 → 过滤 → 落盘）**：`agent-data_engine` 出完框交回组长后，由本手册接手。这条链分两步，都归本手册：

  ```bash
  # 1 定档：逐框判 fit / adjust / wrong
  "$PY" qwen/util/label_grade.py --dataset "<data_root>" --jsons jsons-det-pre-car --mode instance --workers 2

  # 2 过滤：去掉 wrong，写进新目录（源目录不动）
  "$PY" qwen/util/label_filter.py --dataset "<data_root>" --jsons jsons-det-pre-car --out jsons-det-pre-car-keep
  ```

  `label_filter.py` 默认输出 `<原目录>-drop`，建议显式给 `--out` 写明目标名。先 `--dry-run` 看会删多少条，再实跑。定档与过滤之间可以切服务；`label_grade` 要 Qwen（default vLLM），`label_filter` 不联网。**落盘目录由本手册写，不回给数据引擎**。

  其余落盘口径：变化检测测试分析写 `repro/<版本>/analysis/`，Qwen 用 `crop/1-edgeopt_crop/`；漏检/补标/调整拢在 `repro/<版本>/draft/`（`miss/`、`fill/`、`adjust/`）。目标框仍写数据集根 `draft/analysis/`。预标过滤写 `draft/<slug>/`：`model/` 发给模型的裁图（变化检测连通域裁窗 4.5 倍），`vis/` 给人看的整图和 `summary.md`，`result/` 是判定 json。`wrong` 和 `adjust` 抄到 `draft/to_check/<类别>/`。检测分割抄裁图，`fit` 不抄。变化检测 `to_check` 全景只画当前连通域，一块一张，并另抄 `fit`。叠图不写编号也不写 T1/T2，小于 32 像素的碎斑不送模型，也不决定这张图进负样本还是正样本。不小于 32 像素的才问模型。漏检整图在 `draft/miss/`，已有目标盖成灰色掩膜后再报点。矩形默认经 Triton SAM 收成掩膜，`--sam off` 时直接涂整框。挨在一起的点并成一张裁图，不在图像边上就放大到车身完整，放不下再拆开。裁图在 `draft/miss/crop/`。灰色区域不落点。补标结果在 `draft/fill/`。`label_miss` 只用 Qwen。跑完后由组长切到定位服务。跑 `opt_fill` 前先问用户要补标框还是掩膜。掩膜传 `--shape mask`，结果是 Triton SAM 多边形。框传 `--shape box`，默认仍是 GroundingPI 加 Triton SAM，再取掩膜的水平最小外接矩形。只有用户明确说定位模型直出框时才加 `--refine off`。`grade=adjust` 不另问 Qwen：框中心就是报点，写 `draft/adjust/`，命令是 `opt_adjust.py`，形状确认和补标相同。脚本自己不切服务，也不启动 vLLM / SAM。跑完定档后，把 `draft/<slug>/vis/summary.md` 的逐条表格贴回给用户，并给出该文件路径和 `draft/to_check/`。

  变化检测的漏检和差检不走 GroundingPI。开跑前先贴确认单，用户回复「按此开跑」才执行。`--prompt` 与 `--prompt-file` 都空则脚本退出。

  ```markdown
  请确认后回复「按此开跑」：

  1. 数据集目录：
  2. 本单要定位的变化：（用户原话，例如新建或拆除的建筑、耕地占用）
  3. 提示词正文：
  4. 链路：Qwen 报点，Triton SAM 出掩膜，不走 GroundingPI
  5. 不覆盖原来的 png。漏检在 `draft/miss/` 与 `draft/fill/`，差检在 `draft/adjust/`
  ```

  漏检：`qwen/util/label_miss.py --dataset <cd_root> --masks label --prompt "<确认过的句子>"`。补标：`qwen/util/opt_fill.py --dataset <cd_root> --shape mask --locate off --refine sam`。差检：`qwen/util/opt_adjust.py --dataset <cd_root> --masks label --prompt "<确认过的句子>"`。工作目录可在 `0-SmartImage/`（用 `qwen/util/...`）或 `qwen/`（用 `util/...`）。
