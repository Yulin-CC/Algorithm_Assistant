<div align="center">

# 🧭 视觉算法助手 · DeepSeek Harness

**在 DeepSeek Harness 中由主会话拆解任务，按角色卡派给子代理，再汇总验收结果。**

| 📁 工作区 | 📚 项目技能 | 🔄 公共更新 |
| :---: | :---: | :---: |
| `dsh/` | **6** 项 | [跨助手更新](.dsh/capabilities/management/assistant_sync/CAPABILITY.md) |

[项目首页](../README.md) · [Cursor](../cursor/README.md) · [DeepSeek Harness](../dsh/README.md) · [Codex](../codex/README.md) · [Shared](../shared/README.md)

</div>

**从这里开始**　默认分支 `main` 同时包含三个助手。首次下载后，用 DeepSeek Harness 打开 **`Algorithm_Assistant/dsh/`**。已有仓库可直接选择该子目录，无需切换分支。

```bash
git clone https://github.com/Yulin-CC/Algorithm_Assistant.git
cd Algorithm_Assistant/dsh
```

在新会话中说「请进行项目初始化，只配置本机」。数据、算法仓和算力环境按需登记。下面的路径和命令均以 `dsh/` 为工作区根目录。

<p>
  <a href="#what">🧭 这是什么</a>　·　<a href="#start">🚀 怎么开始</a>　·　<a href="#layout">📁 仓库结构</a>　·　<a href="#team">👥 团队架构</a>　·　<a href="#flow">🔀 请求流程</a>
  <br>
  <a href="#room">💬 组长房间</a>　·　<a href="#engineers">👷 工程师</a>　·　<a href="#skills">📚 技能</a>　·　<a href="#engines">⚙️ 数据引擎</a>　·　<a href="#tickets">🎫 客户票</a>　·　<a href="#dsh">🧩 DSH 能力</a>
</p>



---

<a id="what"></a>

## 🧭 这是什么

DeepSeek Harness 从 [AGENTS.md](AGENTS.md) 加载常驻规则，主会话按 [角色卡](.dsh/roles/) 派工。子代理接收任务所需的路径和验收标准，完成后把结果交回主会话。

> 例如「先抽 12 张 LabelMe 样本转成 YOLO 检测框，输出到新目录，叠图检查后再决定是否批量转换。」

处理数据时提供实际路径。训练与推理使用你指定的算法仓和算力环境。客户工单、工作地图和服务配置由各工作区独立维护。

<a id="start"></a>

## 🚀 0 怎么开始

### 0.1 初始化需要哪些信息

| 问什么 | 举例 | 没给会怎样 |
| --- | --- | --- |
| **数据根** | 你的数据目录 | 数据活不开工。禁止猜盘 |
| **项目根** | 算法仓所在的根目录 | 只接纯数据活 |
| **文档路径** | 交付文档放哪 | 可以空着，先留占位 |
| **要不要连服务器** | 主机名或 IP | 只做本机活，训练推理往后放 |

地图是空表时一次问齐；已经写下具体路径时，它只念出来请你确认或改口。**你点头之前不扫盘，也不沿用别的机器。**

### 0.2 然后它会自己往下走

1. **写地图** —— 按你给的根展开 `workarea/env-local/`。数据按「到数据集」停，项目只到仓库一层。
2. **探服务器** —— 要连服务器时先做密钥探测，用 `BatchMode`，**不向你要密码**。`link.md` 的确认列还是「待确认」时，不把它当成你已经点头。
3. **请你过一眼** —— 把 `workarea/README.md` 摊开给你看，等你点头。点头之后，才把 `link.md` 里的启动脚本写进 `engine/server/ledger/runs.md`。
4. **探服务** —— 在工作区根跑 `py -3 engine/server/util/probe.py`，按条记进 `engine/server/README.md` 与 `engine/server/services/`。没起来的只登记、不擅自搭，**Windows 不起 vLLM / SAM**。服务固定是 Qwen / GroundingPI / Triton SAM 那几个，初始化只更新端口、API 和现状；装法在 `engine/buildenv/0-VLM/`，初始化不动它。
5. **最后问两项** —— 要不要顺手整理某个算法仓、缺的服务现在搭不搭。**说「先不做」就跳过，跳过同样算完成。**

### 0.3 怎么算初始化好了

助手会说出这一句：

> 嗨！初次见面，我是你的算法助手！...

看到这句，就说明地图已经按你的确认落盘，服务地址也写进了 `engine/server/config/`。**服务没全部探通也算成功**，缺的记在 `engine/server/ledger/runs.md`，不挡开工；以后想搭再喊一声。

### 0.4 初始化完能直接说什么

说了就派工，不用自己挑技能或脚本。

| 你说 | 会发生什么 | 产出落在 |
| --- | --- | --- |
| 「整理这个数据根」 | 数据处理工程师把已有标签整理成可训练布局 | `labels/`、`jsons/`、`train.txt` / `val.txt` |
| 「这批图先预标一下」 | 默认 GroundingPI 出框，**先出 sample 给你看**，点头后再全量 | `jsons-det-pre` / `jsons-seg-pre` |
| 「帮我看看这几张图的标注质量」 | 逐图打 `fit` / `adjust` / `wrong` 三档，附叠图 | `draft/` |
| 「这个算法仓开训」 | 运维先核对或新建 `0-Agent-demo` 三槽，再派模型工程师 | 槽里的权重、配置、日志 |
| 「测一下这个权重」 | 测试工程师出报告和误漏检清单，并建议下一棒补数还是改配 | `draft/analysis/` |
| 「按这个目标文件拆任务」 | 项目工程师对一下盘上已有的，再出工单。点头后才按步骤派 | `customer/proj-<日期>-<名>/` |
| 「客户任务」 | 开一张客户票，之后的进度只写这张票 | `customer/<票>/todo.md` |
| 「服务都通不通」 | 跑一遍探活，按条说明哪里不通、会影响哪块 | `engine/server/` |

---

<a id="layout"></a>

## 📁 1 仓库里有什么

根上只有四个文件，`.dsh/` 放 DSH 胶水、基础能力与规范；跑脚本、对服务、看装法都在 `engine/`。

```
./
├── AGENTS.md                         # 常驻规则，DSH 每条会话自动加载
├── README.md                         # 本文件
├── .gitignore / .gitattributes
├── docs/                             # 文档：迁移对照、开发日志、结构图
│   ├── README.md                     # 文档索引
│   ├── MIGRATION.md                  # Cursor 版 → DSH 版对照
│   ├── 开发日志.md                    # 每次迭代改了什么、为什么
│   └── 三层技术结构.html
├── engine/                           # 产线：业务卡、叶子、服务、蓝图
│   ├── workflows/                # 业务卡与人审停点
│   ├── tools/                        # 叶子脚本（0-General、1-DataEngine）
│   ├── server/                       # 服务端口、模型名、客户端、台账
│   └── buildenv/                     # 施工蓝图：每个算法仓、每种服务怎么从零搭起来
├── customer/                         # 客户票。开票后才有，不进库
├── workarea/                         # 这台机器的工作地图。克隆下来是待确认
│   ├── link.md                       # 主机、目录、启动脚本、权重目录
│   ├── habits.md                     # 个人习惯画像：已确认的长期偏好
│   └── env-local/                    # 本机数据根、项目根、文档
├── .tmp/                             # 临时文件只写这里，不进库
└── .dsh/                             # 平台胶水、能力与规范
    ├── README.md                     # 工作区分册：分层、技能、角色卡、房间
    ├── onboarding.md                 # 「请进行项目初始化」的执行脚本
    ├── roles/                        # 五名工程师的角色卡（子代理开场读）
    ├── skills/                       # 六项专业决策
    ├── capabilities/                 # 基础能力：工单、环境、Git、建槽等
    ├── standards/                    # 共享工程规范的本地快照
    └── team/                         # 组长房间：board.py + PROTOCOL.md
```

**技能发现**：DSH 扫 `<工作区>/.dsh/skills/`，一个目录一个 `SKILL.md`，改完即生效，不用重开会话。项目根取最近的 `.git` 祖先；没有 `.git` 时就按当前工作目录算，所以**要用这个目录当工作区打开**。

---

<a id="team"></a>

## 👥 2 团队架构

每条 Agent 对话都是组长，不另建 lead。五名工程师的角色卡在 `.dsh/roles/`，派工时按卡指定。长列表先派项目工程师出工单；项目整理、装环境和盯这轮有没有卡点派运维。

```mermaid
flowchart TD
  user[用户] --> lead[组长]
  lead --> projEng["project-engineer 项目"]
  lead --> dataEng["data-engineer 数据"]
  lead --> trainEng["train-engineer 模型"]
  lead --> testEng["test-engineer 测试"]
  lead --> opsEng["ops-engineer 运维"]
  lead --> room[组长房间]
```

| 角色 | 做什么 |
| --- | --- |
| 👤 组长 | 听意图，派工，按轻重汇总答复。长列表先派项目工程师。房间身份是这条会话的 `DSH_SESSION_ID` |
| 📋 项目 | 先对在岗落盘。工单要的目录已经在盘上就写成已齐，不问。再写可执行步骤 |
| 🗂️ 数据处理 | 整理、预标、识图、定档、补标、改标签。金字塔扩标内部那轮训也在这里 |
| 🏋️ 模型 | 训练、验证、推理。工作区由运维核对或建好后再派来 |
| 🧪 测试 | 测试报告、误检漏检分析 |
| 🛠️ 运维 | 项目整理、装环境、未归类杂活。盯这轮有没有卡点：进程没了、心跳超时没有 done、资源被占、服务口开了但业务没接上 |
| 💬 组长房间 | 各项目组长登记在岗、互相等活。不是工程师 |

工程师子代理不互相派工（DSH 默认 `maxDepth=1`，也起不了下级）。缺环境、要换工种或碰到杂活，写入票或槽的 `todo.md`，交回组长。缺环境由组长派运维装好再派回。

---

<a id="flow"></a>

## 🔀 3 一条请求怎么走

数据、模型、测试、运维都派对应工程师，单模块也派。用户给了目标文件或要拆任务，先派项目工程师开 `proj` 票，点头后再按步骤派。没有算法仓的纯数据活跳过 `0-Agent-demo`，`data_root` 仍须用户给。服务器协同先看 `workarea/link.md`。git 推远程要你开口才做。目标已经确认后，障碍由组长派工消化；这轮有没有卡点派运维先查组长房间，再看进程、端口和日志。对用户先单独一句结论，再按轻重分块分点，最后收一句已经想好的下一步。口吻像跟同事说。坏图坏标签移到缓存目录，不直接删。

```mermaid
flowchart TD
  userIntent[用户意图] --> leadIn[组长听意图]
  leadIn --> needPlan{要拆长列表吗}
  needPlan -->|目标文件或拆任务| pe[project-engineer]
  pe --> confirm["组长说流程和工单路径"]
  confirm --> leadIn
  needPlan -->|一句话能派| kind{归哪一类}
  kind -->|算法仓上的数据训练测试| opsCheck["运维核对或新建 0-Agent-demo"]
  opsCheck --> dispatch[派对应工程师]
  kind -->|纯数据| dispatch
  kind -->|整理环境或盯卡住| opsEng[ops-engineer]
  dispatch --> dataEng[data-engineer]
  dispatch --> trainEng[train-engineer]
  dispatch --> testEng[test-engineer]
  dispatch --> opsEng
  dataEng --> handoff[产物写入 todo 交回组长]
  trainEng --> handoff
  testEng --> handoff
  opsEng --> handoff
  handoff --> leadIn
```

| 步 | 落点 | 做什么 |
| --- | --- | --- |
| 1 听意图 | 组长 | 长列表先派项目工程师；单句活归成数据、模型、测试、运维 |
| 2 进场 | 运维，算法仓 `0-Agent-demo` | 有则按标准确认，无则新建，不开训。读仓库 README 和 `SKILL.md`，没核实的交回组长 |
| 3 确认 | 票 `require/` 或用户原话 | `data_root` 必须人给。已确认的项写进派工，不重复追问 |
| 4 派工 | 五名工程师 | prompt 自包含：路径、票或槽、交付物、工作区已齐或已构建。盯卡点还要写进程、端口或日志。子代理看不到这条对话 |
| 5 叶子 | `engine/tools/` | 分类和 GroundingPI 先探服务。sample 给人看，再全量。预标写 `draft/` 或 `jsons-pre` |
| 6 交回 | 票或槽 `todo.md` | 数据交产物路径，模型交权重，测试交报告和下一棒建议，运维交卡在哪一侧。没卡也要带 PID 或日志末行 |

---

<a id="room"></a>

## 💬 4 组长房间

每个项目一条对话，各自是组长。房间承担两件事：**串联**——上游 `done` 后，登记等待的下游才开工；**协调**——同一台服务器、GPU 或数据根已被占用时，先 `say` 协商再启动。留言写在房间文件里，对方那条对话要挂着监听（DSH 里是后台作业）才会被唤醒读取；未挂上时留言保留在文件中，待对方读取。

```mermaid
flowchart TD
  userWait["用户说等 SAMCD 干完再开工"] --> waiting["join status=waiting project=YOLOE"]
  waiting --> poll["后台作业跑 wait，续心跳并听 say 和 done"]
  samcd[SAMCD 组长干完] --> doneMark["done project=SAMCD 然后 leave"]
  doneMark --> poll
  poll -->|见到 SAMCD 的 done| startWork[改成 working 并开工]
  poll -->|对方只是退出或心跳超时| hold[不开工 告诉用户]
  startWork --> finish["自己干完也先 done 再 leave"]
```

- 接到活才登记，每轮先 `read`。纯问答不进房间。身份取 `$env:DSH_SESSION_ID`，**不用手填 id**。
- 只有本次等待开始之后的 `done` 才开工。关掉对话、心跳超过 45 分钟、或退出时没有 `done`，等待方不开工并告诉用户。
- 对方还没进房间也可以等。单次 `wait` 约 2 小时，到点说明还在等，用户说继续就再挂。长盯用 `watch`：安静打 `CHECK` 不退。已经报过的那次退出不会再次挡下这次等待。
- 自己干完先 `done` 再 `leave`。活没干完只 `leave`。同一服务器、GPU 或数据根已有人在干活，先在房间里说一声。长活期间这条对话自己挂 `watch`，运维另盯进程。运维子代理掉线立刻再派，不要等用户问。

脚本在 `.dsh/team/board.py`，协议在 `.dsh/team/PROTOCOL.md`，在岗名单和留言是运行时文件。

---

<a id="engineers"></a>

## 👷 5 五名工程师

项目、数据、模型、测试、运维含单模块都由组长派。派工时写「你是<工种>，开场先 Read `.dsh/roles/<工种>.md`」，子代理就按那张卡执行。子代理看不到主对话，交接靠文件。五名工程师不钉模型，跟随组长这条对话当前的模型；DSH 的派工本来就没有 `model` 参数，派工时也不用另指定。

| 工程师 | 角色卡 | 负责 | 交回组长 |
| --- | --- | --- | --- |
| 📋 项目 | `roles/project-engineer.md` | 先对在岗落盘。工单要的目录已在盘上就写成已齐，不问。再写可执行步骤 | 票路径、产物对照、请组长定、现在拍板 |
| 🗂️ 数据处理 | `roles/data-engineer.md` | 整理、预标、识图、叠图质检、裁框改类、金字塔扩标 | 票 todo、产物路径、类名、是否人审 |
| 🏋️ 模型 | `roles/train-engineer.md` | 算法仓三槽开训、验证、推理。派工写明源码适配时，按 `agent-source-adapt` 把上游一个功能切进指定仓库。日常三槽不改上游源码 | 槽路径、权重、配置、日志；源码适配交移植说明 |
| 🧪 测试 | `roles/test-engineer.md` | 测指定版本，写 testlog。新版本同一套数据对照上一版。误检漏检分析汇总定档 `wrong` 和已有漏检，写入 `draft/analysis/` | 报告路径、指标（含新旧对照）、误漏检清单、补数还是改配 |
| 🛠️ 运维 | `roles/ops-engineer.md` | 项目整理、装环境、杂活。盯这轮有没有卡点：进程没了、心跳超时没有 done、资源被占、服务口开了但业务没接上 | 卡在哪一侧、已齐或已构建、建议的下一棒。没卡写「这轮没卡」并带 PID 或日志末行 |

共同约定：
- 缺环境不自己装，写进 `todo.md` 交回组长，由运维装好再派回去。
- 拿不准就停：没给路径、没给数据、版本对不上，写清现象交回，不猜。
- 质检和预标只写 `draft/`，正式标注留到整理那一步。

---

<a id="skills"></a>

## 📚 6 专业决策、基础能力与业务卡

组长按[路由表](AGENTS.md)选择 vision-project、vision-data、vision-annotation、vision-train、vision-eval 或 vision-ops。数据工程师兼标注。旧名用于查表。
[工程规范](.dsh/standards/README.md)保留本地快照；基础能力在 `.dsh/capabilities/`，业务卡在[业务卡索引](engine/workflows/README.md)，负责串联工具、确认和恢复。只审核已有伪框类别走 [类别审核](engine/workflows/annotation-pseudo_label_verify/WORKFLOW.md)。

目录名与 YAML `name` 一致，都用连字符，例如 `vision-annotation`。加载用 DSH 的 `skill` 工具按名字取，也可以直接 Read `.dsh/skills/<名字>/SKILL.md`。

---

<a id="engines"></a>

## ⚙️ 7 数据引擎接线

以 `engine/tools/1-DataEngine/GUIDE.md` 的调度表为准。未接线的行停住，不用别的叶子顶替。GroundingPI 出框后默认再走 SmartImage 叠图校验。定档之后的漏检、补标和调整都在 SmartImage。

| 能力 | 后端 | 落点 | 调度 |
| --- | --- | --- | --- |
| 📦 整理数据集 | — | `1-DataEngine/0-Data-Organize` | ✅ 已接线，可写 `labels/` |
| 🖼️ 图像分类 | Qwen | `1-Image-Classify/qwen` | ✅ 已接线，先探 vLLM |
| 🎯 检测 / 分割 | YOLO26 | `2-Image-DetSeg/yolo26` | ✅ 已接线，本地权重 |
| 🎯 检测 / 分割 | SAM3 | `2-Image-DetSeg/sam3` | ✅ 已接线，文本提示 |
| 🎯 检测 / 分割 | GroundingPI | `2-Image-DetSeg/groundingpi` | ✅ 已接线，预标默认 |
| 🔍 识图 / 定档 / 过滤 / 补标 / 调整 | Qwen + SAM | `0-General/0-SmartImage` | 走 [SmartImage 指南](engine/tools/0-General/0-SmartImage/GUIDE.md)。定档 `fit/adjust/wrong`，`label_filter` 过滤误检，adjust 用框中心 |
| 📭 Grounding 数据集 | YOLOE / SAM3 / Qwen | `3-GD` / `4-GD` / `5-GD` | 占位，未接线 |

---

<a id="tickets"></a>

## 🎫 8 客户票

工单保存在当前工作区的 `customer/`，不随 Git 分发。要开新票就说「客户任务」。要拆长列表就给目标文件，项目工程师开 `customer/proj-<yymmdd>-<slug>/`。助手按客户任务能力（`.dsh/capabilities/management/customer_task/CAPABILITY.md`）建 `.skill`、`require/`、`util/` 和 `todo.md`。进度只写该票 `todo.md`。票里的路径必须人给，不要猜。

票内 `.skill/SKILL.md` 是**说明文件**，不是 DSH 技能，不进目录扫描；要跑就走票里的 `require/` 和 `util/`。

---

<a id="dsh"></a>

## 🧩 9 DeepSeek Harness 上多出来的能力

同样的编制，换成 DSH 之后有几处可以更省事：

| 能力 | 怎么用 | 替代了 Cursor 版的什么 |
| --- | --- | --- |
| `AGENTS.md` | 工作区根常驻规则，自动加载，子代理同享 | `rules/*.mdc` 的 `alwaysApply` |
| 技能热发现 | 改 `.dsh/skills/` 即刻生效 | 重开对话才刷新技能列表 |
| `subagent` / `send_message` | 派工；同一棒续派不用重开 | 再派一次 |
| `list_agents` | 看子代理在不在跑 | 无 |
| 后台作业 | 训练、起服务、房间 `wait` / `watch` 都不占对话 | 前台阻塞的 `listen` |
| `schedule_create` | 定时叫醒自己查房间或查进度 | 无 |
| `create_goal` | 「一直盯到跑完」这类跨轮目标 | 无 |
| `present` | 报告、表格、图挂成卡片给用户 | 只给路径 |
| `todo_write` | 长目标当场列步骤 | 无 |

细节和边界见 [AGENTS.md](AGENTS.md) §10 与 [docs/MIGRATION.md](docs/MIGRATION.md)。

## 工作地图与公共更新

| 目的 | 在当前工作区运行 |
| --- | --- |
| 查看本机已登记的环境 | `py -3 -m engine.workspace_map list` |
| 检查当前助手的公共组件 | `py -3 ../shared/tools/sync.py check` |
| 比较三端已登记组件 | `py -3 ../shared/tools/sync.py matrix` |

以上命令只读。使用公共更新时保留同级的 `shared/`，比较三端还需保留三个助手目录。新克隆的仓库可能显示“未登记”，验收与回退方法见 [Shared 协作协议](../shared/PROTOCOL.md)。
