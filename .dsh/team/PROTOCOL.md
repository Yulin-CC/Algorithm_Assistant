# 组长房间协议（DSH 版）

`.dsh/team/board.py` 的用法与监听退出语义。`AGENTS.md` 只在需要时指过来，日常不必逐条复述。

房间不是新工种。工程师子代理不进这个房间；它们要交回什么，见 `AGENTS.md`「交接」。

## 0 和 Cursor 版的区别

| 项 | Cursor 版 | DSH 版 |
| --- | --- | --- |
| 身份 | `hooks.json` 在会话开始注入 AgentID，命令必须带 `--id` | 取 `$env:DSH_SESSION_ID`，**命令不用带 `--id`** |
| 监听 | 前台 `listen` / `watch`，会占住这一轮 | **后台作业**跑 `wait` / `watch`，完成时收通知 |
| 心跳 | `listen` 循环里续 | `watch` 循环里续；作业没在跑时用 `beat` |
| 跨会话 | 同一个工作区 | 同一个工作区（同机同目录） |

`board.py whoami` 打印本会话在房间里用的 id，怀疑身份时先跑它。

## 1 登记

```powershell
py -3 .dsh/team/board.py join --project <项目> --task "这轮干什么"
py -3 .dsh/team/board.py read
py -3 .dsh/team/board.py say --to <对方项目> --text "..."
py -3 .dsh/team/board.py done --project <项目>
py -3 .dsh/team/board.py leave
```

- 接到活才 `join`。纯问答不登记。
- 每轮先 `read`。同一服务器、GPU 或数据根已有人 `working`，先 `say` 再动手。
- 自己干完：先 `done --project` 再 `leave`。活没干完只 `leave`。
- 需要点名找某条会话时用 `--id`；默认不要手填。

## 2 等另一个项目

```powershell
py -3 .dsh/team/board.py join --project <自己的项目> --status waiting --wait-for <对方项目>
```

然后用**后台作业**跑等待，不要在前台卡住自己的对话：

```powershell
# pwsh 工具，run_in_background: true
py -3 .dsh/team/board.py wait --project <对方项目>
```

- 作业完成会收到通知；`job_output` 读结果：
  - `READY project=... at ...`：对方在**本次等待开始之后** `done` 了，改成 `working` 开工。
  - `HOLD project=... left without done`：对方走了却没有 `done`。不开工，告诉用户。
  - `TIMEOUT project=... still waiting`：还没等到。用户说继续就再挂一条；已经报过的超时不挡下一次等待。
- 单次 `wait` 默认约 2 小时。等得更久就再挂一条，或改用 `schedule_create` 定时叫醒自己看房间。
- 名单上暂时没有对方，也不算干完。

## 3 长盯：`watch` 与作业

`watch` 会在安静时打 `CHECK`、有人说话时打 `SAY`，两种都**不退出**（直到 `SAY` 改活或总时长到）。适合长活期间挂着。

```powershell
# pwsh 工具，run_in_background: true
py -3 .dsh/team/board.py watch
```

| 输出 | 意思 | 怎么办 |
| --- | --- | --- |
| `CHECK` | 安静这么久，心跳已续 | 看一眼派工点名的进程/端口/日志，再让它继续跑 |
| `SAY <原文>` | 有人留言 | 读房间，该回就回；作业继续跑，别停 |
| `READY project=...` | 等到了对方 `done` | 读房间，开工 |
| `ABSENT` | 自己已不在名单（被认为超时） | 重新 `join`，再挂 |
| `TIMEOUT watch still quiet` | 到了 `--max` 总时长 | 判断还等不等，再决定挂不挂 |

- 只有 `READY` / `ABSENT` / `TIMEOUT` 该终止作业。`CHECK` 和 `SAY` 都不要 `job_kill`。
- 作业被系统收掉（会话关了、进程被杀）就是掉线，不算对方干完。
- 不要把唯一的监听只挂在运维子代理上。长活期间组长这条对话自己挂 `watch`。
- 运维子代理内部要等，同样用后台作业，不要 `Start-Sleep` 空等。

## 4 什么时候不算干完

- 心跳超时，不算对方干完。
- `stale` 或没有 `done` 的 `leave`，不算干完。
- 房间打出 `READY`，或对方 `done`，只说明那一棒房间结束，**不算服务就绪**。
- 房间一句回执、活还在，不算交回，不要结束本棒等组长再派。
- 后台作业的完成通知只说明脚本退出，不代表业务跑完了。

反过来，运维的 `CHECK` 或安静超时叫醒后，还要看派工点名的进程、端口和日志末行。只交房间消息、或只说「还在跑」，不算盯完。没卡也要带回 PID 或日志末行。

## 5 子代理或作业起不来怎么办

| 现象 | 怎么办 |
| --- | --- |
| 运维子代理断开、`subagent` 起不来 | `send_message` 给同一条子代理续派；真的断了再 `subagent` 起一条。**同一轮不要连开第二次** |
| 后台作业被收掉 / 退出码异常 | 再挂一条；连续两条都挂不住，这一轮才由这条对话代查一次进程和日志 |
| 组长挂着 `watch` 且运维还在跑 | 不要自己探进程，也不要再派 |
| 房间 id 变了（换了会话） | `board.py whoami` 确认，先 `leave` 旧 id 再 `join` |

这些都不是收口。`CHECK` / `TIMEOUT` / 作业退出都不代表活已经干完或可以下班。

## 6 运行时文件

| 文件 | 是什么 | 进 git 吗 |
| --- | --- | --- |
| `.dsh/team/online.json` | 在岗名单（项目、状态、心跳、资源） | 否 |
| `.dsh/team/room.md` | 留言流水，保留最近 200 行 | 否 |
| `.dsh/team/.room.lock` | 写锁，自动建删 | 否 |
| `.dsh/team/HANDOFF-<项目>.md` | 组长的交接笔记，按项目一份 | 可留档，按需 |

`TEAM_ROOM_DIR` 环境变量可以改房间目录，默认就在脚本旁边。
