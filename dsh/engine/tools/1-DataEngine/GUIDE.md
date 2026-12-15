# 为 DataEngine 作业选择整理、分类、检测或分割后端

> 本端适配：文中旧名按助手入口表查找。叶包未附 .skill/SKILL.md 时，先读本目录说明及实际脚本的参数、依赖与输出逻辑，再核对 --help。无法确认覆盖行为或服务目标时暂停该分支。

1. 从 engine/tools/1-DataEngine/ 分流。转换与划分用 0-Data-Organize/util/，按 vision-data 核对格式。整图分类用 1-Image-Classify/qwen。
2. 框或掩码任务检查 2-Image-DetSeg/ 下 groundingpi、sam3、wevisone、yolo26 的入口，根据提示类型、权重和实际支持的输出选后端。不要用矩形冒充分割结果。
3. 按本端 standard-leaf-run 基础能力试跑。核对逐图结果、空预测、失败与跳过项，再汇总类别计数、路径和重试清单。

## 后端选择

先核对 data_root、类别顺序、提示形式、框或掩码、允许使用的服务和落盘根。纯文件整理不启动模型。整图语义分类优先核对 Qwen。文字定位检查 GroundingPI，提示分割检查 SAM3，已有检测权重检查 YOLO26，视觉样例提示检查 WeVisionE。以入口实际参数和可用模型为准。先验证指定服务与模型匹配，禁止擅自切换外部服务。

交接记录后端、选择依据、样本数、耗时、失败路径和预计全量规模。框转掩码另存结果，核对实例对应关系。


## 入口与交接

分类核对 qwen/util/classify.py，YOLO26 和 SAM3 核对各自 util/batch_prelabel_json.py，GroundingPI 核对 util/detect_segment.py。服务型任务先按 engine/server/README.md 用 probe.py 检查指定服务，再以小样验证。记录原始输出、异常和计数，需定档时转 [SmartImage](../0-General/0-SmartImage/GUIDE.md)。只用工单 todo.md 记录恢复入口。

---

## 操作详解

执行前核对当前仓的 AGENTS.md 和本地工具。旧名按入口表解析。示例中的路径、版本、设备和工单须替换，外部仓脚本先核实。当前授权、原件保护和本端规范优先。

# ⚙️ Agent-DataEngine（调度 `1-DataEngine`）

  - **概述**: 用户说「数据引擎 / 整理数据集 / 预标注 / 图像分类 / YOLO26 / SAM3 / GroundingPI 检测 / WeVisOne 检测」时触发。本卡 **只做调度**：确认能力与后端 →（classify / GroundingPI / WeVisOne 先探测服务）→ Read 叶包 `.skill` 并执行。**职责到出框为止**：质检、过滤、定档归 `agent-smart-image`，出框完交回组长。当前接线 **organize**、**classify**、**yolo26**、**sam3**、**groundingpi**、**wevisone**（DetSeg）。未点名后端默认仍 GroundingPI。旧说法「Qwen 检测」改走 GroundingPI。
  - **日期**: 2026-11-24

---

## 0 执行前检查

  - **触发**：数据引擎、整理数据集、转 YOLO、Grounding 整理、预标注、图像分类、YOLO26、SAM3、GroundingPI 检测/分割、WeVisOne 检测/分割、Qwen 检测（改走 GroundingPI）、classify、detseg、`jsons-det-pre`、指定 `1-DataEngine`。
  - **仓库根 `REPO`**：DSH 工作区根（含 AGENTS.md）。
  - **工具根 `DE_ROOT`**：`REPO/engine/tools/1-DataEngine`。
  - **模型服务**：`REPO/engine/server/config/vllm_server.json`、`REPO/engine/server/config/sam.json`。classify、groundingpi、wevisone 必须先 [§2.1] 探测通过。GroundingPI 不通时按该节在服务器拉起，不改走别的 vLLM。WeVisOne 不通时不改走 Qwen / GroundingPI。Agent 自己开关的服务记在 `REPO/engine/server/ledger/runs.md`。organize / yolo26 / sam3 不探测。
  - **数据根目录 `data_root`**：必须由用户给出，**禁止猜测**。
  - **进度台账**：无 customer 票时 `<data_root>/draft/todo-dataengine.md`。有客户票时以该票 `todo.md` 为准，不要在数据集 draft 再写一份。
  - **不做**：不落地 `4-Agent-label/`；不训练、不金字塔、不基类互补（互补 → `customer/image-<date>-<slug>/` 流程；实单如 `image-<date>-<slug>/`。开单先请用户把矩阵贴进该票 `require/require.md` 的「## 互补矩阵」）。**质检、过滤、补标、落盘 `jsons-det-pre` / `jsons-seg-pre` 都归 `agent-smart-image`**，本卡出框即止，见 [§2.2]。
  - **写回边界**：预标/分类只写叶声明的 draft 与 `jsons-det-pre` 等，**不写回**正式 `jsons/` / `labels/`，除非用户另开整理或合并。`capability=organize` 按叶规范写 `labels/`、`train.txt` 等训练文件。

  当前可调度（未接线的行：**停**，不要用别的叶顶替）：

  | 能力 | 后端 | 叶包 | 状态 |
  | --- | --- | --- | --- |
  | 整理 | — | `DE_ROOT/0-Data-Organize/` | **已接线** |
  | 分类 | `qwen` | `DE_ROOT/1-Image-Classify/qwen/` | **已接线** |
  | 检测/分割 | `yolo26` | `DE_ROOT/2-Image-DetSeg/yolo26/` | **已接线** |
  | 检测/分割 | `sam3` | `DE_ROOT/2-Image-DetSeg/sam3/` | **已接线** |
  | 检测/分割 | `groundingpi` | `DE_ROOT/2-Image-DetSeg/groundingpi/` | **已接线** |
  | 检测/分割 | `wevisone` | `DE_ROOT/2-Image-DetSeg/wevisone/` | **已接线** |
  | 图像理解 / 误检过滤 / 定档 / 补标 / 落盘 | `qwen` | `0-General/0-SmartImage/qwen/` | 不属本卡，走 `agent-smart-image`。本卡出框后交回组长 |
  | GD | YOLOE / SAM3 / QWEN | `3-GD-*` / `4-GD-*` / `5-GD-*` | 未接线 |

---

## 1 进度台账（todo-dataengine.md）

  - **路径**：`<data_root>/draft/todo-dataengine.md`
  - **目的**：跨会话续跑；对话与文件冲突时以 **台账 + 磁盘产物** 为准。

### 1.1 何时读写

  **(1)** 开跑 / 续跑前先 Read；禁止无故重做已 `done`。
  **(2)** 每完成一个可恢复节点立即更新。
  **(3)** 用户说「继续 / check 进度」：读台账 → 摘要 → 执行 `next`。
  **(4)** 文件不存在：按 [1.2] 新建后再开跑。

### 1.2 模板（可增行，勿删节字段）

  状态：`pending` / `in_progress` / `done` / `blocked` / `skipped`。
  `leaf`：`organize` | `yolo26` | `sam3` | `groundingpi` | `wevisone` | `classify`。

    ```markdown
    # Agent-dataengine TODO

    - **updated**: YYYY-MM-DD HH:MM
    - **capability**: organize | detseg | classify
    - **backend**: yolo26 | sam3 | groundingpi | wevisone | qwen | —
    - **leaf**: organize | yolo26 | sam3 | groundingpi | wevisone | classify
    - **data_root**: /path/to/data
    - **work_dir**: engine/tools/1-DataEngine/...
    - **task**: detect | segment | classify
    - **phase**: route | probe | confirm | sample | run | handoff | deliver
    - **current**: ...
    - **next**: ...
    - **blocked**: 无

    ## Meta
    - weights: ...
    - prompt: （仅 sam3）
    - classes: （classify / detseg-groundingpi / detseg-wevisone）
    - conf: 0.35 | 0.45
    - n_sample: 12
    - device: 0 | cpu
    - service: （classify / groundingpi / wevisone）name / base_url / model
    - sam: （仅 detseg-groundingpi 且 segment）url

    ## Checklist
    - [ ] §2 路由后端
    - [ ] §2.1 探测服务（classify / groundingpi / wevisone；organize 跳过）
    - [ ] §3 确认后 Read 叶 Skill
    - [ ] 叶步骤
    - [ ] §2.2 出框后交回组长（质检与落盘归 smart_image）
    - [ ] §5 交付

    ## Notes
    - ...
    ```

---

## 2 路由后端

  **(1)** 整理数据集 / 转 YOLO / Grounding 整理 / CD 划分 / YOLOE val 整理 → `capability=organize`，`leaf=organize`，`work_dir=DE_ROOT/0-Data-Organize`。
  **(2)** 图像分类 / 二分类 / 多分类 / classify → `capability=classify`，`backend=qwen`，`leaf=classify`，`work_dir=DE_ROOT/1-Image-Classify/qwen`。
  **(3)** YOLO26 / yolo 出框 / 权重推理打框 → `capability=detseg`，`backend=yolo26`。
  **(4)** SAM3 / sam3 出框 / 文本提示分割 → `capability=detseg`，`backend=sam3`。
  **(5)** GroundingPI 检测/分割、给框预标、以及旧说法「Qwen 检测/分割」→ `capability=detseg`，`backend=groundingpi`，`work_dir=DE_ROOT/2-Image-DetSeg/groundingpi`。检测/分割叶：groundingpi、yolo26、sam3、wevisone。旧的 qwen 叶已删除。
  **(6)** 点名 WeVisOne 检测/分割 → `capability=detseg`，`backend=wevisone`，`work_dir=DE_ROOT/2-Image-DetSeg/wevisone`。`detect` 矩形；`segment` 为 WeVisOne 框 + Triton SAM 多边形（对齐 GroundingPI）。
  **(7)** 只说「预标注 / 标一下」且没点名后端 → 默认 `capability=detseg`，`backend=groundingpi`，`task=detect`。**未点名后端默认仍 groundingpi**，不要改成 wevisone。用户点名 yolo26、sam3、wevisone 或 segment 时按点名走。只说「数据引擎」且没指定能力 → 列出 **organize / classify / detseg**，未选则停。
  **(8)** 识图、描述、图像理解、误检过滤、叠图质检、定档、补标、adjust 改形 → 全部转 `agent-smart-image`（`engine/tools/0-General/0-SmartImage`），本卡不接手。GD 引擎 → 未接线，停。
  **(9)** 「autolabel / 4-Agent-label」→ 过时，改走本调度；不要落地 `4-Agent-label/`。

  classify / groundingpi / wevisone → [§2.1]；organize / yolo26 / sam3 → `phase=confirm`。出框完成后走 [§2.2] 交回组长，不要自己接线做定档。

### 2.1 探测模型服务（classify / groundingpi / wevisone，未通过不得进叶）

  系统 Python（stdlib），不要为探测装 torch / 下权重。

    ```bash
    # classify：只测 default vLLM
    python "engine/server/util/probe.py" --skip-sam
    # detseg-groundingpi detect：GroundingPI，不测 SAM
    python "engine/server/util/probe.py" --service GroundingPI --skip-sam
    # detseg-groundingpi segment：GroundingPI + SAM TCP
    python "engine/server/util/probe.py" --service GroundingPI
    # detseg-wevisone detect：WeVisOne-VL，不测 SAM
    python "engine/server/util/probe.py" --service WeVisOne-VL --skip-sam
    # detseg-wevisone segment：WeVisOne-VL + SAM TCP
    python "engine/server/util/probe.py" --service WeVisOne-VL
    ```

  **(1)** classify：default vLLM `GET {base_url}/models` 须 2xx。groundingpi：name=`GroundingPI` 须 2xx（不要改用 default Qwen）。segment 另须 SAM `url` TCP 通。wevisone：name=`WeVisOne-VL` 须 2xx（不要改用 default Qwen）；detect 加 `--skip-sam`，segment 另须 SAM TCP。同端口多条配置只算实际 `/v1/models` 返回的那一个 model id。
  **(2)** groundingpi 目标不通：不要换别的 vLLM，不要下模型。先看 `workarea/link.md` 里填写的那台服务器上还有没有别的 vLLM 进程。没填主机就问，不要沿用别的机器。另一台机器上的服务不算这台在用。
    - 没有其它 vLLM → 按 `workarea/link.md` 的 GroundingPI 启动脚本拉起，复探通过再进叶。
    - 有其它 vLLM → 读 `engine/server/ledger/runs.md`。正在跑的每一条都是 `by=agent` 且 `user_requested=no` → 不询问，停掉再开 GroundingPI。用户本轮已经在跑这条 GroundingPI 任务（含「连起来 / 标完校验」）→ 占用的 Qwen 也可直接停，不必再问。其它对不上（没记录，或用户点名开着且本轮没授权换掉）→ 暂停，列占用；未确认不得停、不得开。
    - Agent 自己拉起或停掉 vLLM 后立刻改这份台账：`name`、`base_url`、`model`、`script`、时间、`by=agent`、`user_requested`。文件不存在就先建。
  **(3)** classify 目标不通：不自动开服务。其它条目 ok → 列给用户选，未选不得跑。全部不通 → `blocked=服务不可用`，停止。
  **(4)** 通过后写入台账 `service`（及 segment 的 `sam`），`phase=confirm`。用户本轮已说继续，且类别与 hint 已齐 → 按叶开 sample，不要把同一张确认单再问一遍。

  organize / yolo26 / sam3 **跳过**本节。wevisone 不通：不要改走 Qwen 或 GroundingPI。`blocked=服务不可用`，停回组长。segment 时 SAM TCP 不通同样停回，不要为了 SAM 去换 WeVisOne。

### 2.2 出框后交回组长

GroundingPI **detect**（矩形）或 **detect + Triton SAM segment**（多边形）、以及 WeVisOne **detect**（矩形）/ **detect + Triton SAM segment**（多边形）完成，本卡的工作就结束了。**质检、过滤、定档归 `agent-smart-image`**，不在本卡里做。wevisone 叶本身也不质检。

  **(1)** 出框完只汇报叶的产物：临时目录、框数、`sample` 的 vis 路径。台账 `phase=run`。
  **(2)** 交回组长，写明「预标已出框，下一步需定档 + 过滤 + 落盘」。组长派 `data-engineer` 走 `agent-smart-image`。
  **(3)** 若用户开跑时就说了「连起来 / 标完就校验」，仍按 (1)(2) 交回，不要自己接手定档。技能边界不因一句话改变，链条由组长串。
  **(4)** 本卡不再读 `agent-smart-image` 的说明，也不调 `label_grade.py` / `label_filter.py`。需要这些能力就走 `agent-smart-image`。

---

## 3 确认后移交叶包

  **只 Read 并遵循** `work_dir/.skill/SKILL.md`。配环境先 Read `.dsh/capabilities/infrastructure/build_env/CAPABILITY.md`。

  | leaf | 叶 Skill |
  | --- | --- |
  | organize | `DE_ROOT/0-Data-Organize/.skill/SKILL.md` |
  | classify | `DE_ROOT/1-Image-Classify/qwen/.skill/SKILL.md` |
  | yolo26 | `DE_ROOT/2-Image-DetSeg/yolo26/.skill/SKILL.md` |
  | sam3 | `DE_ROOT/2-Image-DetSeg/sam3/.skill/SKILL.md` |
  | groundingpi | `DE_ROOT/2-Image-DetSeg/groundingpi/.skill/SKILL.md` |
  | wevisone | `DE_ROOT/2-Image-DetSeg/wevisone/.skill/SKILL.md` |

  调度层只盯：

  - `data_root` 须由用户给出。
  - organize：无 sample/run 叠图；按叶规范转换/划分；**可以**写 `labels/`、`train.txt`。
  - 预标/分类 **先小后全**：sample 给人看完再 run。
  - detseg：detect → `jsons-det-pre/`；segment → `jsons-seg-pre/`。
  - classify：产物在 `draft/classify/`。
  - sam3 必须 `--prompt`；缺 `sam3.pt` 把百度云链接给用户。
  - classify / groundingpi / wevisone **不下模型**；叶只 check 环境。GroundingPI 与 WeVisOne 请求须 `skip_special_tokens=false`（叶客户端已带）。wevisone 空 `--base_url` / `--model` 读 **WeVisOne-VL**，不是 default Qwen。wevisone **segment** 调 `sam_client`（与 GroundingPI 相同）。
  - 预标不写正式 `jsons/` / `labels/`（整理叶除外）。
  - 出框后走 [§2.2] 交回组长。质检、过滤、落盘 `jsons-det-pre` / `jsons-seg-pre` 由 `agent-smart-image` 做，本卡不碰。

---

## 4 通用执行约定

  - 预标/分类：未看 sample 不得 `run`。organize 不走 sample。
  - 已有非空结果默认跳过；覆盖须用户说 force。
  - 长任务后台跑，阶段结束再汇报。
  - 只改已确认叶包。禁止顺手改未确认叶。

---

## 5 交付

  **(1)** 摘要：`capability`、`backend`、路径与计数。
  **(2)** 预标/分类：声明未写正式 `jsons/` / `labels/`。预标只交出框产物与临时目录，质检和落盘由 `agent-smart-image` 接，本卡不写 `jsons-det-pre` / `jsons-seg-pre`。organize：列出已写的 `labels/`、`train.txt`、`val.txt`、`train_segm.json` 等。
  **(3)** 台账：`phase=deliver`。

---

## 6 工具索引

  - 工具根目录：`engine/tools/1-DataEngine/`（相对 `REPO`）

  | 分类 | 工具路径 | 用途 |
  | --- | --- | --- |
  | 环境 | `.dsh/capabilities/infrastructure/build_env/CAPABILITY.md` | uv 配环境 |
  | 探测 | `engine/server/util/probe.py` | vLLM；可选 SAM TCP |
  | 叶 | `0-Data-Organize/.skill/SKILL.md` | 整理步骤 |
  | 入口 | `0-Data-Organize/util/` | 转换 / `split.py` / CD |
  | 叶 | `1-Image-Classify/qwen/.skill/SKILL.md` | 分类步骤 |
  | 入口 | `1-Image-Classify/qwen/util/classify.py` | sample / review / knowledge / run / hold |
  | 叶 | `2-Image-DetSeg/yolo26/.skill/SKILL.md` | yolo26 |
  | 入口 | `2-Image-DetSeg/yolo26/util/batch_prelabel_json.py` | sample / run |
  | 叶 | `2-Image-DetSeg/sam3/.skill/SKILL.md` | sam3 |
  | 入口 | `2-Image-DetSeg/sam3/util/batch_prelabel_json.py` | sample / run |
  | 叶 | `2-Image-DetSeg/groundingpi/.skill/SKILL.md` | GroundingPI detseg |
  | 入口 | `2-Image-DetSeg/groundingpi/util/detect_segment.py` | sample / run |
  | 叶 | `2-Image-DetSeg/wevisone/.skill/SKILL.md` | WeVisOne detseg（segment 接 Triton SAM） |
  | 入口 | `2-Image-DetSeg/wevisone/util/detect_segment.py` | sample / run |
  | 交接 | `engine/tools/0-General/0-SmartImage/GUIDE.md` | 出框后质检、过滤、落盘归该技能，本卡只交回组长 |
  | 权重 | `_weights/` | yolo26 / sam3（classify / groundingpi / wevisone 不用） |
  | 台账 | `<data_root>/draft/todo-dataengine.md` | 断点续跑 |
  | 台账 | `engine/server/ledger/runs.md` | Agent 自己开关的 vLLM |

  调用方式：进入已确认叶包根目录，用该叶 `$PY` 跑该叶 CLI。

---
