# Cursor 版 → DeepSeek Harness 版：迁移对照

本文件回答一个问题：**同样的团队、技能和房间，换成 DSH 之后哪些文件动了、为什么动。**
只写差异与理由；日常怎么干活看 [AGENTS.md](../AGENTS.md) 和 [README.md](../README.md)。

- 源：`../../cursor/`（Cursor 版，仍在用）
- 目标：本仓根（DSH 版；本文件在 `docs/` 下）
- 日期：2026-11-25（2026-12-14 两轮目录整理，见 §2 末注）

---

## 1 一句话结论

**原样能搬的是内容**：技能正文、叶子脚本、服务客户端、施工蓝图、工作地图。
**必须换的是三样胶水**：常驻规则（`rules/*.mdc` → `AGENTS.md`）、工程师定义（子代理 `.md` → `roles/*.md` + 派工 prompt）、组长房间（hook 注入身份 + 前台监听 → 环境变量身份 + 后台作业）。

---

## 2 目录映射

| Cursor 版 | DSH 版 | 说明 |
| --- | --- | --- |
| `.cursor/rules/algorithm-assistant.mdc` | `AGENTS.md` | 规则正文搬过去；去掉 `alwaysApply` 头，补 DSH 派工节 |
| `.cursor/skills/<name>/SKILL.md` | `.dsh/skills/<name>/SKILL.md` | 正文不变；目录名统一成连字符，与 YAML `name` 一致 |
| `.cursor/agents/<工种>.md` | `.dsh/roles/<工种>.md` | 去掉 YAML 头和 `/工种` 点名；补「谁读、怎么被派」 |
| `.cursor/agents/require.md` | `.dsh/onboarding.md` | 初始化脚本，路径改 `.dsh`；提问方式改 DSH 的 `ask_user_question` |
| `.cursor/agents/TeamLeader/room.py` | `.dsh/team/board.py` | 身份默认取 `$env:DSH_SESSION_ID`，新增 `whoami` |
| `.cursor/agents/TeamLeader/ROOM-PROTOCOL.md` | `.dsh/team/PROTOCOL.md` | 前台 `listen` → 后台作业；新增和 Cursor 版的差异表 |
| `.cursor/agents/hooks/team_room.py` | —（删除） | DSH 没有会话开始 hook；身份从环境变量拿 |
| `.cursor/hooks.json` | —（删除） | 同上 |
| `.cursor/agents/TeamLeader/HANDOFF-*.md`、`room.md`、`online.json` | —（不带） | 历史运行时状态，不属结构 |
| `.cursor/customer/<23 张历史票>` | `customer/`（工作区根） | 历史票留在隔壁；这里三张 `proj` 票是客户现场 |
| `.cursor/tools/` | `engine/tools/` | 原样搬；叶子路径引用已改 `engine/` |
| `.cursor/server/` | `engine/server/` | 原样搬；服务地址与台账不动 |
| `.cursor/README.md` | `.dsh/README.md` | 改写：附录 B 从「Cursor 怎么扫技能」换成「DSH 怎么发现技能和角色卡」 |
| `workarea/` | `workarea/` | 原样搬；路径里的 `.cursor` 改 `.dsh`，服务器侧地址保留 |
| `buildenv/` | `engine/buildenv/` | 原样搬；2026-12-14 收进 `engine/` |
| `三层技术结构.html` | `docs/三层技术结构.html` | 原样搬 |
| `README.md` | `README.md` | 改写：怎么开始、结构树、编制、房间、新增 §9 DSH 能力 |
| `开发日志.md` | `docs/开发日志.md` | 历史不动，末尾追加本次移植一条 |
| `MIGRATION.md`（本文件） | `docs/MIGRATION.md` | 2026-12-14 与开发日志、结构图一起收进 `docs/` |
| `tmp/`（108 MB 现场） | `.tmp/`（空） | 临时文件不搬；2026-12-14 目录改名 `.tmp/`，`.gitignore` 同步 |

**2026-12-14 整理（第一轮）**：仓库根只留 `AGENTS.md`、`README.md`、`.gitignore`、`.gitattributes` 四个文件；说明类文档收进 `docs/`，临时目录由 `tmp/` 改名 `.tmp/`。

**2026-12-14 整理（第二轮，与 Cursor 版对齐）**：`.dsh/` 只留平台胶水（`skills/`、`roles/`、`team/`、`onboarding.md`、`README.md`），`tools/`、`server/`、`buildenv/` 收进 `engine/`，工单出到工作区根 `customer/`，`.dsh/tmp/` 并进根上 `.tmp/`。同时把 `REPO` 从「`.dsh/`」改成「工作区根」。两边的目录形状从此一致：

```
dsh/                        cursor/
  AGENTS.md                   README.md
  .dsh/   skills roles team   .cursor/  rules skills agents
  engine/ tools server buildenv
  customer/  workarea/  docs/  .tmp/
```

脚本不受影响：叶子 `.skill` 与 `util/` 里的 `_REPO` 是从自身位置上溯四层得到的，落在 `engine/`，与搬前的 `.dsh/` 同层，`_REPO/server/util`、`_REPO/tools/...` 都还成立。真正需要改的只有文档和相对的 markdown 链接。

---

## 3 机制映射

### 3.1 常驻规则

| 项 | Cursor | DSH |
| --- | --- | --- |
| 触发 | `.mdc` 的 `alwaysApply: true` | 仓库根 `AGENTS.md` 首次请求自动注入 |
| 作用范围 | 会话 + 该会话派出的子代理 | 每个会话（含子代理）各自加载 |
| 分层 | 单文件 | 按目录由粗到细叠加；子目录再放 `AGENTS.md` 会自动接管更细的规则 |
| 大小限制 | 无硬限 | 默认 64 KB 预算，超了先丢宽范围的、再截断最具体的一份 |

所以本仓只放**一份** `AGENTS.md`：组长和工程师都要遵守的产线、派工、交接、答复规则。工种细节留在 `roles/`，不塞进常驻上下文。

### 3.2 技能

| 项 | Cursor | DSH |
| --- | --- | --- |
| 扫描目录 | `.cursor/skills/` | `.dsh/skills/`（工作区级） |
| 目录名 | 下划线可用 | 目录名与 `name` 都建议连字符 |
| 调用 | 按 `description` 自动调度 | `skill` 工具按名字加载，或直接 `read` |
| 刷新 | 开新对话 | 目录有监听，改完下一步就生效 |
| 元数据 | `name` / `description` | 同上，另有 `whenToUse`、`disable-model-invocation`、`user-invocable` |

**一处顺手修掉的旧毛病**：`agent-data_engine/SKILL.md` 的 YAML 收尾行被写坏成 `    10|---`，在 Cursor 下可能导致整份技能不被识别；DSH 的解析更严格（无合法 frontmatter 直接跳过并告警），所以移植时改成正常 `---`，并把 `name` 从 `agent-dataengine` 统一成 `agent-data-engine`。

### 3.3 工程师与派工

| 项 | Cursor | DSH |
| --- | --- | --- |
| 定义 | `.cursor/agents/<工种>.md`，可斜杠点名 | `.dsh/roles/<工种>.md`，普通 Markdown，不自动发现 |
| 派工 | 子代理定义 + prompt | `subagent` 工具，prompt 自包含 + 一句「开场先 Read 角色卡」 |
| 续派 | 再派一次 | `send_message` 给同一条子代理 |
| 看状态 | 无统一入口 | `list_agents` |
| 层级 | 可配 | 默认 `maxDepth=1`，工程师起不了下级（正好和「工程师不互相派工」一致） |
| 模型 | 子代理可钉模型 | 工具没有 `model` 参数，天然跟随组长这条对话 |

### 3.4 组长房间

| 项 | Cursor | DSH |
| --- | --- | --- |
| 身份 | `hooks.json` → `team_room.py` 在开场注入 AgentID，命令必须带 `--id` | `$env:DSH_SESSION_ID`，`--id` 省略即用它 |
| 等待 | 前台 `room.py wait/listen` 占住这一轮 | `board.py wait` 放后台作业，完成时收通知 |
| 长盯 | 前台 `watch` 循环 | 后台作业 `watch`；`CHECK` / `SAY` 不退，`READY` / `ABSENT` / `TIMEOUT` 才退 |
| 心跳 | `listen` 循环里续 | `watch` 循环里续；空闲时 `beat` |
| 超长等待 | 再挂一次 | 再挂一条作业，或 `schedule_create` 定时叫醒看房间 |

`board.py` 的命令名和输出字（`READY` / `HOLD` / `TIMEOUT` / `CHECK` / `SAY`）与 Cursor 版保持一致，两边经验可以互抄。

### 3.5 另外几处顺手的替换

| 场景 | DSH 里更合适的做法 |
| --- | --- |
| 训练 / 起服务 / 盯盘 | 带 `run_in_background` 的 pwsh 作业 + `job_output`，不要前台阻塞 |
| 「一直盯到跑完」 | `create_goal` 建跨轮目标 |
| 定时查进度 | `schedule_create` |
| 交付报告 / 表格 / 图 | `present` 挂卡片，不只给路径 |
| 长目标列步骤 | `todo_write` |
| 初始化四问 | `ask_user_question` 一次抛多个问题 |

---

## 4 服务器侧怎么迁（还没做）

本机 DSH 版跑通之后，服务器仓库（`user@192.0.2.10`）再按同样办法迁一次：

1. 在服务器仓复制一份 `.dsh/` + `engine/` 结构（或直接在原仓加 `.dsh/`，与 `.cursor/` 并存一段时间）。
2. `workarea/link.md`：Agent 行的本地列改工作区根（胶水在 `.dsh/`），服务器列保留原仓路径；产线根那一行从 `/home/user/.cursor` 改成迁移后的位置。
3. `workarea/env-<主机>/docs.md` 里的 `REPO` 两处一起改。
4. 干净仓 `.gitignore` 补 `team/online.json`、`team/room.md`、`.room.lock`。
5. 迁完先跑 `py -3 engine/server/util/probe.py` 与 `py -3 .dsh/team/board.py whoami`，确认服务地址和房间身份都对，再让组长派活。

**在迁完之前**：本目录的 `workarea/link.md` 里服务器路径仍指 `.cursor`，这是事实，不是遗漏。

---

## 5 没搬的东西与理由

| 没搬 | 理由 |
| --- | --- |
| 13 张客户票与票内 `util/` | 是一次次任务的现场，不是结构；需要时从隔壁按票名取 |
| `tmp/`（108 MB 样本、冒烟脚本） | 临时资产，不属结构；本仓用 `.tmp/` |
| `HANDOFF-*.md`、`room.md`、`online.json` | 上一个运行周期的房间状态 |
| `.cursor/hooks.json`、`agents/hooks/` | DSH 无对应机制 |
| `.cursor/rules/*.mdc` 的 `alwaysApply` 头 | 由 `AGENTS.md` 的位置本身表达 |
| `.cursor/skills/tool-git_remote/requi.md` | 早期草稿，内容已并入同目录 `SKILL.md`，不再带。2026-11-26 隔壁把 git 相关合成 `standard-git-repo` 后，本仓已同步该技能，`requi.md` 作为「需求原文」一并带上 |

---

## 6 遗留与注意

- `py -3` 是命令前缀；机器上只有 `python` 时，把 `PROTOCOL.md` 与 `board.py` 注释里的命令一起换掉。
- 本目录没有 `.git`：DSH 按「最近 `.git` 祖先」找项目根，找不到就用当前目录。**换机或换打开方式后，确认 `.dsh/skills` 被扫到**（新会话里看技能目录即可）。
- `REPO` 有两个口径，别混：文档里的 `REPO` 是**工作区根**；叶子 `.skill` 与脚本里的 `REPO` / `_REPO` 是 **`engine/`**（脚本上溯四层得到）。所以 `_REPO/server/util`、`_REPO/tools/...` 成立，而文档里写 `engine/server/...`、`engine/tools/...`。
- 叶子脚本靠目录层数定位 `_REPO`，所以 `engine/tools/` 与 `engine/server/` 必须同级；以后再加产线子目录也放 `engine/` 下同一层，别插一层。
- 技能目录名与 YAML `name` 已统一，但票内 `.skill/SKILL.md` 仍用旧写法——那是说明文件，不参与扫描。
- `standard-create-skills` 正文已改成 DSH 口径（`.dsh/skills/`、连字符目录名）；旧仓里那份仍是 Cursor 口径，两边各自维护。
- 角色卡不写模型；如果以后在 DSH 里开了子代理模型选择，也不要在派工里钉模型，保持「跟随组长」。
