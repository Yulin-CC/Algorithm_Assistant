# 🧰 Agent Skills 工作区（DSH 版）

给标注 / 数据产线用的 Agent 工作区：组长加五名工程师。人说话 → `.dsh/skills/` 决策 → `.dsh/capabilities/` 基础能力与 `engine/workflows/` 业务卡 → `engine/tools/` 叶子干活。叶子不下载权重、不私自写正式 `labels/` / `jsons/`（整理叶除外）。环境默认 **uv**（`tool-build-env`，由运维装）。产线总览在仓库根 [README.md](../README.md)，常驻规则在 [AGENTS.md](../AGENTS.md)。

本目录**放 DSH 平台胶水、基础能力与规范**：`skills/`、`roles/`、`capabilities/`、`standards/`、`team/`、`onboarding.md`。业务卡、叶子、服务、蓝图都在工作区 `engine/`，工单在根上 `customer/`。

- [1 怎么分层](#1-怎么分层)
- [2 调度技能（`skills/`）](#2-调度技能skills)
- [3 角色卡（`roles/`）](#3-角色卡roles)
- [4 通用工具（`engine/tools/0-General`）](#4-通用工具engine-tools-0-general)
- [5 数据引擎（`engine/tools/1-DataEngine`）](#5-数据引擎engine-tools-1-dataengine)
- [6 客户票（根上 `customer/`）](#6-客户票customer)
- [7 模型服务（`engine/server/`）](#7-模型服务engine-server)
- [8 组长房间（`team/`）](#8-组长房间team)
- [附录 A 真沙箱（暂未接入）](#附录-a-真沙箱暂未接入)
- [附录 B DSH 怎么发现技能和角色卡](#附录-b-dsh-怎么发现技能和角色卡)

---

## 1 怎么分层

```
工作区根/
├── AGENTS.md                     # 常驻规则（不在 .dsh 里）
├── engine/                       # 产线：业务卡、叶子、服务、蓝图
│   ├── workflows/                # 业务卡与人审停点
│   ├── tools/                    # 叶子脚本
│   │   ├── 0-General/            # 本机手眼：状态、文件、识图
│   │   └── 1-DataEngine/         # 产线：整理、分类、检测/分割预标
│   ├── server/                   # 服务：端口、模型名、客户端、台账
│   └── buildenv/                 # 施工蓝图：服务与算法仓怎么从零搭
├── customer/                     # 客户票：工单 + 进度，不复制引擎
└── .dsh/                         # 平台胶水、能力与规范
    ├── onboarding.md             # 「请进行项目初始化」的执行脚本
    ├── skills/                   # 六项专业决策
    ├── roles/                    # 五名工程师的角色卡；子代理开场读
    ├── capabilities/             # 基础能力：工单、环境、Git、建槽等
    ├── standards/                # 共享工程规范的本地快照
    ├── team/                     # 组长房间：board.py + PROTOCOL.md
    └── README.md                 # 本文件
```

| 层 | 干什么 | 不干什么 |
| --- | --- | --- |
| `skills/` | 专业判断与选路 | 不写具体转换/推理代码 |
| `roles/` | 一个工种的职责、必读技能、禁止、交接 | 不复述产线通则（在 `AGENTS.md`） |
| `capabilities/` | 基础能力：工单、环境、Git、建槽等完整说明 | 不复述业务卡细节 |
| `standards/` | 共享工程规范快照 | 不改写本端规则 |
| `engine/tools/` 叶 | `.skill` + `util/` 真跑脚本 | 不拷进 customer；Qwen 叶不下权重 |
| `customer/` | 类名、路径、点位、GoldSet、todo | 不复制 classify/detseg 引擎 |
| `engine/server/` | 服务表 + HTTP/gRPC 客户端 + probe | 不在本仓库起 vLLM/SAM 进程；不写启动脚本路径（那在 `workarea/link.md`）；不写装法（那在 `engine/buildenv/`） |
| `engine/buildenv/` | 一仓一蓝图，换机器不重写 | 不记这台机器的现状（那在 `workarea/`） |
| `team/` | 跨会话的在岗、留言、`wait` / `watch` | 不是工种，工程师不进 |

约定：

- 数据根目录必须用户给，禁止猜盘。
- 预标 / 分类只写 `draft/`、`jsons-det-pre` 等；正式 `jsons/` / `labels/` 要用户另开 **整理** 或合并。
- 有客户票时进度只写该票 `todo.md`，不要在数据集 `draft/todo-*.md` 再写一份。
- 未经同意不要动 `Y:\sample-library\`。

---

## 2 调度技能（`skills/`）
见[路由表](../AGENTS.md)、[本地规范](standards/README.md)和[业务卡](../engine/workflows/README.md)。以下为旧名速查，只读对应文档，不作为 skill 加载。

技能首行必须为 YAML 起始符，结尾同样用三条短横线。name 与目录一致，限小写字母、数字和连字符，最长 64 字符。description 用第三人称写用途和触发条件，最长 1024 字符。保持自动调度。叶包和票内 .skill 不参与发现。


目录名 = YAML `name`。用 `skill` 工具按名字加载。

| Skill | 功能 |
| --- | --- |
| `agent-data-engine` | 数据引擎总调度。已接线：整理、Qwen 分类、YOLO26、SAM3、GroundingPI。预标没点名后端时默认 GroundingPI；旧说法「Qwen 检测」也改走它。分类与 GroundingPI 先 probe。出框后交回组长，质检与落盘归 `agent-smart-image`。GD 叶未接线则停。 |
| `agent-customer-task` | 在 `customer/<kind>-<yymmdd>-<slug>/` 建票：`.skill` + `require` + `util` + `todo.md`。`kind` 含 `proj`（项目工单，不绑叶子）。 |
| `agent-pyramidlabel` | 金字塔迭代扩标。 |
| `agent-auto-demo` | 各算法仓 `0-Agent-demo` 三槽训练 / 验证 / 推理。三槽由运维在派工前核对或新建，结论写入派工。确认 `Customer.md` 再开跑。 |
| `agent-source-adapt` | 把上游一个功能切进指定仓库。派工写明仓库、commit、功能名。不整包升级，不开训。日常三槽仍不改上游。 |
| `agent-smart-image` | 图像理解、掩膜/框三档质量判断、漏检补标和 adjust 调整。叶子 `0-General/0-SmartImage`。不改原标注。 |
| `tool-build-env` | 给任意叶配 Python：uv 建 venv → 按需 CUDA/torch → 再装 `PKGS`。conda / 裸 pip 仅备选。 |
| `tool-remote` | 本机 Windows ↔ 远端 Ubuntu。主机以 `workarea/link.md` 已确认行为准。SSH、上传核对。 |
| `standard-git-repo` | Git 一条线：建仓 / `git init` 走分类、`.gitignore` 三分法、首次基线；推远程走凭据校验、脱敏（占位符进 index、工作区还原）、推送。含密钥红线、日常快照与回滚。取代原 `tool-git-remote`。 |
| `standard-*` | README / 脚本 / skill 写法、数据集合并等规范。给 git 克隆看的项目首页只用 `standard-create-readme-git`，平时 README 仍用 `standard-create-readme`。 |

图像理解、掩膜/框质量判断、漏检补标和 adjust 调整走 `agent-smart-image` → `tools/0-General/0-SmartImage`（不走 DataEngine）。不改原标注。

工程师（`.dsh/roles/`）：`project-engineer` 先对在岗落盘再拆单，盘上已有的（如 `dsample`）不问不挖，执行决策找组长、不逐步问用户；`data-engineer` 数据处理；`train-engineer` 模型（训练、验证、推理；派工写明时做源码适配）；`test-engineer` 测试（Testdir 指标 + Testdir/Feedback 可视化；新版本对照上一版）；`ops-engineer` 项目整理、装环境（`tool-build-env`）、未归类杂活，以及盯这轮工作有没有卡点。五名工程师不钉模型，跟随组长这条对话当前的模型。

---

## 3 角色卡（`roles/`）

| 卡片 | 谁读 | 什么时候 |
| --- | --- | --- |
| `project-engineer.md` | 被派的项目工程师 + 组长 | 用户给目标文件、说拆任务 / 出工单 |
| `data-engineer.md` | 被派的数据工程师 + 组长 | 整理、预标、识图、定档、补标、金字塔 |
| `train-engineer.md` | 被派的模型工程师 + 组长 | 开训、验证、推理、源码适配 |
| `test-engineer.md` | 被派的测试工程师 + 组长 | 测试报告、指标、误检漏检 |
| `ops-engineer.md` | 被派的运维工程师 + 组长 | 项目整理、装环境、盯卡点、起服务 |

- 角色卡是**普通 Markdown**，不进技能目录，不被自动调度。派工时由组长在 prompt 里点名，子代理开场 `read` 一次。
- 加一名工程师：`AGENTS.md`「编制」表加一行 + 新增 `roles/<name>.md`；两份 README 的编制表一起改。
- 角色卡里不写 `model`（DSH 派工没有 `model` 参数），也不复述 `AGENTS.md` 的通则。

---

## 4 通用工具（`engine/tools/0-General`）

### 4.1 图像理解 · `0-SmartImage`

调度技能 `agent-smart-image`。服务读 `engine/server/config/vllm_server.json` 的 default（当前 Qwen3.8-27B / 8081）；不下 Qwen 权重。DetSeg 的 `--gate` 不是入口。

| # | 能力 | 落点 | 状态 |
| --- | --- | --- | --- |
| 1 | 图像理解 / 描述 | `util/describe.py` | 已实现。单张 stdout；数据集 `draft/describe/result/jsons/{stem}.json`。两期拼图在 `draft/describe/model/` |
| 2 | 图像掩膜 / 框的分析 | `util/analysis.py` | 已实现，归测试工程师。测试可视化：`--pred`、省略 `--gt`。变化检测写 `repro/<版本>/analysis/`。缺结果时问 Qwen。有 `draft/miss/` 时计入漏检。不改写原标注 |
| 3 | 图像掩膜 / 框的三档质量判断 | `util/label_grade.py` | 已实现。`fit` 贴合，`adjust` 过大、不完整或错位，`wrong` 误检。叠图在 `util/overlay.py`，不调用模型。预标过滤写 `draft/overlay/`，`wrong` 和 `adjust` 的裁图另抄到 `draft/to_check/<类别>/`。变化检测 `--masks` 另抄 `fit`。漏检和差检先确认提示词，再走 Qwen 报点加 Triton SAM，不走 GroundingPI。不改写原标注 |
| 4 | 图像掩膜 / 框的调整 | `util/opt_adjust.py` | 已实现。定档 `adjust` 的框中心当报点，再走补标链，写 `draft/adjust/`。漏检 `label_miss.py`，补标 `opt_fill.py`。不改原标注 |

### 4.2 本机工具 · `1-LocalMachine`

任意 Agent 可调的本机原语（CLI / `class Tools` / 函数）。无第三方依赖。

| 模块 | 功能 |
| --- | --- |
| `util/system.py` | CPU/内存、GPU（nvidia-smi）、占用进程、磁盘、开机时长 |
| `util/files.py` | 列目录、搜索、读写追加替换、建删、mv/cp、zip/unzip（防 zip-slip） |
| `util/run.py` | 在允许路径内跑 `.py` / `.sh`，超时并截断输出 |
| `util/paths.py` | **路径白名单**（不是容器沙箱） |

默认允许根：家目录、临时目录、已存在的 `D:/data` `D:/projects` `D:/docs` `/home/example/user` `/home/example/user` `/tmp`。再加 `LOCALMACHINE_ROOTS`。

```bash
python engine/tools/0-General/1-LocalMachine/util/system.py gpu
python engine/tools/0-General/1-LocalMachine/util/files.py ls "D:/data"
```

---

## 5 数据引擎（`engine/tools/1-DataEngine`）

由 `agent-data-engine` 调度。预标默认流程：**确认 → sample 给人看 → 全量 run**。权重目录约定：`engine/tools/1-DataEngine/_weights/`（叶 skill 写具体名）。

### 5.1 整理 · `0-Data-Organize`（已接线）

把**已有标签**整理成可训练布局。不预标、不训练。

| 目标规范 | 能做什么 |
| --- | --- |
| YOLO | LabelMe/VOC/COCO ↔ txt、`labels/`、`train.txt`/`val.txt` |
| Grounding | 每图 COCO / caption、可选 ultralytics cache |
| 变化检测 | 配准、切片、json→mask、CD 划分 |
| YOLOE val | 校验用划分 |

可选按 `Train-[project]-[date]-xxxxx` 成对重命名。须用户确认后才覆盖写盘。

### 5.2 图像分类 · `1-Image-Classify/qwen`（已接线）

Qwen 视觉二/多分类。不写正式 `labels/`。

- `sample`：抽图拷到 `draft/classify/cache/sample/<类>/` 给人改文件夹
- `run`：高置信进 `draft/classify/result/<类>/`，低置信进 `_待审/`
- 类名、提示、knowledge 在票 `require` 或运行参数里，不写死在叶 skill

### 5.3 检测 / 分割预标 · `2-Image-DetSeg`（已接线）

调度默认后端是 **GroundingPI**。落盘形态对齐：sample 叠图 + LabelMe；全量 `jsons-det-pre`（框）或 `jsons-seg-pre`（多边形）。**不覆盖**正式 `jsons/` / `labels/`。GroundingPI 出框后默认再走 `0-SmartImage` 叠图校验。

| 后端 | 怎么出框 | 适用 |
| --- | --- | --- |
| `groundingpi` | vLLM GroundingPI 给框；分割再交 Triton SAM | 预标默认。旧说法「Qwen 检测 / 分割」走这里 |
| `yolo26` | 本地 YOLO26 权重 | 闭集、已有权重。用户点名才走 |
| `sam3` | 本地 `sam3.pt` + 文本提示 | 开放词汇概念。用户点名才走 |

旧的 `2-Image-DetSeg/qwen` 叶已删除。检测/分割另支持 WeVisOne，按本地叶包确认；门控、识图、误检过滤由 `agent-smart-image` 的 `label_grade.py` 承担。

### 5.4 Grounding 数据集引擎（未接线）

`3-GD-YOLOE` / `4-GD-SAM3` / `5-GD-QWEN` 占位。调度表里未接线则不要用别的叶顶替。

---

## 6 客户票（根上 `customer/`）

不在 `.dsh/` 里，也不在 `workarea/` 里。一张活一个目录：`<kind>-<yymmdd>-<ascii-slug>/`（`kind` = `image` / `cd` / `gd` / `proj`）。

```
customer/<票>/
├── .skill/SKILL.md      # 通用流程：读 require → 走哪片叶 → 确认 → 交付
├── require/             # 本单：类、路径、点、GoldSet、yaml
├── todo.md              # 进度
└── util/                # 仅本单胶水，禁止复制叶引擎
```

本机现有三张历史 `proj` 票（客户现场，不进库）；Cursor 版那 23 张留在隔壁仓，需要时按票名对照。开新票走 `agent-customer-task`，进度在各票 `todo.md`。换类/换路径只改 `require/`，不要改票内 `.skill`。

票里的 `.skill/` 是说明文件，**不是 DSH 技能**，不进 `skills/` 扫描。

---

## 7 模型服务（`engine/server/`）

叶子连**已经在跑**的服务，不在本仓库起服务。服务本身（端口、模型名）与装法分别在 `engine/server/` 和 `engine/buildenv/0-VLM/`，启动脚本在哪台机器上、叫什么，在 `workarea/link.md`。

| 路径 | 功能 |
| --- | --- |
| `engine/server/README.md` | 服务总表与边界说明 |
| `engine/server/services/*.md` | 一服务一篇：端口、模型名、请求注意点 |
| `engine/buildenv/0-VLM/vllm.md` | vLLM 装法、版本约束、Qwen / GroundingPI 权重来源与启动参数 |
| `engine/buildenv/0-VLM/triton-sam.md` | Triton 镜像、ONNX 权重、起容器 |
| `engine/server/config/vllm_server.json` | 多路 vLLM。地址和模型名以这个文件为准。`default: true` 是分类和识图用的 Qwen。GroundingPI 不是默认。FP8 不是默认 |
| `engine/server/config/sam.json` | Triton SAM。地址以这个文件的 `url` 为准。另一台容器不作为默认 |
| `engine/server/util/vllm_client.py` / `groundingpi_client.py` / `sam_client.py` | OpenAI 兼容 chat、GroundingPI、SAM gRPC |
| `engine/server/util/probe.py` | 调度侧探活（`--skip-sam` 只探 vLLM） |
| `engine/server/util/servers_io.py` | 读配置、解析 default |
| `engine/server/ledger/runs.md` | 起停台账：谁何时起了哪个服务、PID、日志 |

分类、识图、误检过滤探 default vLLM。GroundingPI 检测/分割探 name=`GroundingPI`，不要改用 default Qwen；分割再探 `sam.json` 的 TCP。organize / yolo26 / sam3 不探 vLLM。

---

## 8 组长房间（`team/`）

跨会话协调用，不是工种。

| 文件 | 是什么 |
| --- | --- |
| `team/board.py` | 登记 / 留言 / 干完 / 等待 / 监听；身份默认取 `$env:DSH_SESSION_ID` |
| `team/PROTOCOL.md` | 命令、退出语义、后台作业怎么挂、掉了怎么办 |
| `team/online.json` / `team/room.md` | 运行时文件，进 git 时忽略 |

```powershell
py -3 .dsh/team/board.py read
py -3 .dsh/team/board.py whoami
```

---

## 附录 A 真沙箱（暂未接入）

`1-LocalMachine` 的 `safe_path` 是**路径白名单**：路径必须落在允许根下。它**不是**进程/容器隔离——白名单里的脚本仍可能访问环境其余部分。

DSH 自身另有文件沙箱（`danger-full-access` / `workspace-write` / `read-only`）与命令沙箱，能在会话层收一道，但仍不是「模型生成的代码碰不到宿主」。以后若要强隔离，优先接：

| 项目 | 用途 | 链接 |
| --- | --- | --- |
| AgentScope Runtime Sandbox | 代码 / 浏览器 / 文件系统隔离；Docker 或阿里云 AgentRun | https://runtime.agentscope.io/zh/sandbox/sandbox_service.html |
| AIO Sandbox（All-in-One） | 代码解释器 + 无头浏览器；REST / MCP；云上对应阿里云函数计算 | https://github.com/agent-infra/sandbox |

**状态：未接入。** 本机改 `D:\data` 的产线继续只用白名单。

---

## 附录 B DSH 怎么发现技能和角色卡

| 项 | 位置 | 规则 |
| --- | --- | --- |
| 常驻规则 | `<工作区>/AGENTS.md` | 首次请求自动加载；子目录里还有 `AGENTS.md` 时，按目录由粗到细叠加 |
| 技能 | `<工作区>/.dsh/skills/<name>/SKILL.md` | 只认一级；`name` 用连字符；`description` 必填；目录有监听，改动即生效 |
| 技能（共用） | `~/.dsh/skills/`、`~/.agents/skills/` | 用户级，跨工作区 |
| 角色卡 | `<工作区>/.dsh/roles/*.md` | **不自动发现**。派工时点名，子代理自己 `read` |
| 客户票说明 | `<票>/.skill/SKILL.md` | 不扫描，只按路径读 |

项目根取最近的 `.git` 祖先；没有 `.git` 就按当前工作目录算。所以换机时：**用本目录当工作区打开**，或先 `git init` 把根钉住。

不要把 `.dsh/skills/` 链到 `~/.dsh/skills/`：各 SKILL 用「本文件上三级」当 `REPO`（工作区根），链过去会指到用户家目录。叶子脚本另有一套：它们从自身位置上溯四层得到 `_REPO`，那指的是 `engine/`，所以 `engine/tools/` 与 `engine/server/` 必须同级。
