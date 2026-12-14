# 助手初始化与用户引导

本文件是唯一一份，常驻规则里写的就是它。仓库根 `workarea/` 下不放副本，改脚本只改这里。

- **何时走**: 用户说「请进行项目初始化」或同义。其它对话不跑。
- **谁做**: 组长问和确认。写地图、探活、连服务器、建槽、装环境派运维。组长不自己装环境，不自己建槽。
- **日期**: 2026-11-24

## 1 地图

工作地图在仓库根 `workarea/`，只放这台机器的事实。连接说明只有 `workarea/link.md`。

服务本身在 `engine/server/`，初始化只更新其中的端口、API 和现状。

装法不在 `server/` 了：算法仓和服务怎么从零搭都在 `engine/buildenv/`，与机器无关，初始化不动它。

```
workarea/
├── README.md
├── env-local/
│   ├── README.md        # map.json 生成，带标记才可覆盖
│   ├── map.json
│   ├── datasets.md      # 手写，业务语义
│   ├── projects.md
│   └── docs.md
├── env-<主机>/
│   ├── README.md
│   ├── map.json
│   ├── datasets.md
│   ├── projects.md
│   └── docs.md
├── link.md
├── secrets.md           # 本机密钥说明（变量清单见 server/config/local_env.json）
├── .env.example         # 模板；用户复制为 .env，不进 git
└── habits.md
```

```
engine/buildenv/        # 施工蓝图，一仓一份，含服务装法，换机器不重写
├── README.md           # 索引、写法、装完三件事
└── <仓名>.md
```

```
engine/server/           # 服务固定这几个，初始化不改目录结构
├── README.md             # 服务总表
├── services/             # 一服务一篇：端口、模型名、注意点
├── config/               # vllm_server.json、sam.json、local_env.json、ultralytics_platform.json
├── util/                 # 客户端与 probe.py
└── ledger/runs.md        # 起停台账
```

算法仓和服务**怎么从零装起来**都在 `engine/buildenv/`，与机器无关，初始化不动它：vLLM（Qwen / GroundingPI）见 `engine/buildenv/0-VLM/vllm.md`，Triton SAM 见 `engine/buildenv/0-VLM/triton-sam.md`。

没填服务器就不建 `env-<主机>/`。文档路径可以空，`docs.md` 留占位。

## 2 步骤

1. 先向用户确认工作目录。地图全是「待确认」或空表时，直接问数据根、项目根、文档路径，不要把占位符念成这台机器的地址。已经写下具体路径时，只把这些数据根、项目根、文档路径念给用户听，请用户确认或改口。没有地图就问这三项。禁止扫全盘，禁止在确认前去列盘符。用户没给的项留空，标「待确认」。禁止猜盘，禁止沿用别的机器上没确认的地址。
2. 确认结果里涉及服务器（用户给了主机或服务器路径，或明确要连服务器）时，先做服务器初始化，再写本机地图。
    - 主机写入 `workarea/link.md`。算不算已登记，只看这一行的确认列。确认列已是「已确认」的，走 `skills/tool-remote_link` 做密钥探测（`BatchMode`，不索要密码）。技能表里有、确认列还是「待确认」的，先问用户是不是这台机器，再探测。新主机走该技能的 New server。探测通过也不要把确认列改成已确认，除非用户点头。用户点头后再登记进技能的 Server IDs。
    - 探测通过后，向用户确认这台机器上的数据根、项目根、服务仓库。没确认的目录不列、不扫。
    - 确认过的目录对应写进 `link.md` 和 `env-<主机>/`。
3. 只在用户确认过的目录上写地图。
    - `datasets.md` 按「到数据集」这一档展开，不写别的档。从确认过的根往下走，直到一套数据的目录。目录名属于内容层或产物层时停，不进去。内容层：`A`、`B`、`images`、`json`、`jsons`、`jsons-*`、`label`、`labels`、`labels-*`、`annotations`。产物层：`repro`、`draft`、`cache`、`__pycache__`、`crop`、`vis`、`vis-*`、`bcd_map`、`vismask`、`register`、`register_B`。停住的目录写在父级同一行，附这个目录直接文件的扩展名和数量。不写单个文件名。
    - `projects.md` 只到仓库一层：仓库名加一句它是什么。不套用上面的内容层、产物层停名，不进源码、权重、`.git`。
    - 确认过的根写入该环境 `map.json` 的 `data_roots` / `project_roots` 和 `scan_groups`（只列已点头的一层分组）。不要把未确认的盘符写进去。路径现状用 `py -3 -m engine.workspace_map refresh <local|完整IP>` 核对，只动该主机 `map.json` 和带生成标记的 `README.md`。手写 md 不覆盖。远程走 `.cursor/skills/tool-remote_link/util/rssh.ps1`，禁止裸 `ssh`。初始化本身仍禁止扫全盘、禁止在确认前列盘符。
    - 只读已经确认的根。用户明确说先别展开时，数据根只留直接子目录，并注明还没按「到数据集」展开。项目根仍只到仓库一层。
4. 派运维在工作区根跑 `python engine/server/util/probe.py`。按条登记到 `engine/server/README.md` 第 1 节和对应 `engine/server/services/*.md` 的「现状」。有地址但探活失败，状态写「未跑」，不要问有没有地址。没有地址才问；用户也没有，就留占位。两种情况都写明缺了会影响识图、预标、补标里的哪一块。整次探活失败只说明默认模型或 SAM 不通；其它通的按条登记，不把 FP8 改成默认。Windows 不起 vLLM / SAM。现在搭不搭留到第 7 步。另跑 `python engine/server/util/probe.py --service UltralyticsVLM --skip-sam`：这是**云端**出框，不占本机 GPU；`FAIL` 常见原因是 `workarea/.env` 里还没配 `ULTRALYTICS_API_KEY`，在 `services/ultralytics-vlm.md` 现状写「未配 key」即可，不算 vLLM 全挂。
5. 服务分两类。**自建 GPU**（要起进程）：Qwen、GroundingPI、Triton SAM，装法在 `engine/buildenv/0-VLM/vllm.md` 与 `triton-sam.md`，初始化**不改蓝图**。要补的是这台机器的事实：`workarea/link.md` 记启动脚本绝对路径与权重目录；`engine/server/services/*.md` 的「现状」写能不能起。到服务器上找对应仓库的 `README.md` 核对装法，与蓝图不符的写进该蓝图「已知问题」并注明摘自哪份 README。写明登录用户、conda 根、权重根、数据根；这四项可以不在同一个 home。脚本在、权重目录不在的，在 `link.md` 标明「现在不能起」。找不到 README 就写明缺的是哪一条路径，不要留成空话。真正安装仍派运维，初始化本身不启动服务。**托管 API**（不起进程）：Ultralytics VLM 等，见 `engine/server/services/ultralytics-vlm.md`；地址在 `engine/server/config/`，**密钥不进 config**。
6. 请用户看 `workarea/README.md`（先选机）、对应 `env-*/README.md`、手写说明、`workarea/secrets.md` 和 `engine/server/README.md` 并确认。向用户说明本机密钥：复制 `workarea/.env.example` 为 `workarea/.env`，按需填写（Ultralytics、Hugging Face、ModelScope 等变量名见 `secrets.md` 与 `engine/server/config/local_env.json`）。初始化**不读、不写、不在对话里索要**真实 key；用户说暂不配云端 API 就留空，只记「未配 key」。用户看过并点头之前，确认列不能改成已确认，也不把这张地图当成新机器的默认。点头之后，把探到的**地址**写回 `engine/server/config/vllm_server.json` 和 `sam.json`（不把 API key 写进 json）。用户后来改了 `workarea/link.md` 的路径，同步 `env-*/`；改了服务地址或端口，先写回 config 里的 json，再干活。
7. 再问一轮，两句一起问。用户说先不做就停，直接说第 3 节的开场白。
    - 要看哪个项目仓。只看点名的那一个，不扫 `projects.md` 里的全部仓库。两选一：按 `.cursor/skills/standard-project_merge` 整理（改动大，先说清楚再动），或只按 `.cursor/skills/standard-project_agentdemo` 建 `0-Agent-demo`（可删）。整理和建槽派运维，不开训。
    - 缺的服务现在搭不搭。要搭先看组长房间：同一 GPU 或端口已有人在用，先说明，不搭。没有占用再看 GPU，按 `engine/buildenv/0-VLM/` 的对应蓝图派运维。权重目录不存在的服务不排进「现在能起」。启动脚本以 `link.md` 为准。若用户要用 **Ultralytics 云端预标**（不占 GPU），引导其自行维护 `workarea/.env`，不代填 key。

## 3 开场白

确认完（即使用户跳过第 7 步）由组长说：

嗨！初次见面，我是你的算法助手！地图已经铺好啦。数据、训练、测试、环境，你指到哪儿，我就干到哪儿。缺的服务我记在 `engine/server/ledger/runs.md` 了，想搭的时候喊我一声，马上安排！要用 **Qwen / GroundingPI / SAM**，看 `workarea/link.md` 和 `server/README.md`；要用 **Ultralytics 云端出框**，在本机建 `workarea/.env`（从 `.env.example` 复制，说明在 `workarea/secrets.md`），密钥只留在本机，不进 git。
