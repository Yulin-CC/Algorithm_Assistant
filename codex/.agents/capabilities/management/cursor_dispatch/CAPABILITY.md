# Cursor 团队调度

## 已有 Cursor 项目和组长轮换

用户指定对接 Cursor 组长或延续已有团队项目时，优先通过对方仓 README 指定的 TeamLeader 房间联系当前 IDE 对话。只给组长一份任务，由组长安排各工种。不要用房间 ID 执行 cursor-agent --resume。以下命令在 Codex 根目录运行，路径按实际工作地图核对。

1. 先核对本票需求、todo 的当前阶段和最新交接，查看 ROOM-PROTOCOL.md。每次联系重新定位，项目名取房间登记值。只读查询不会签到或消费对方消息。

```powershell
$room = '../cursor/.cursor/agents/TeamLeader'
$lookup = '.agents/capabilities/management/cursor_dispatch/room_status.py'
$me = $env:CODEX_THREAD_ID
$target = py -3 -X utf8 $lookup --room $room --project $project | ConvertFrom-Json
```

2. 仅 listening 表示近期有监听文件，仍需回执，也不能证明该组长已接手当前任务。absent、ambiguous、hold、no_listener、changed 时暂停派发，核对在岗、交接与在途工作。retry 重新读取。只用本线程真实 ID，缺失时只读。不要替组长签到、读信、退群或标 done。
3. 有授权时才发消息。需等回复时用独立联络项目名临时 join，先核实名单中没有自己及同名项目，确保 TEAM_ROOM_DIR 未被重定向。已有自己登记时保留原身份和监听。每次生成唯一编号，正文写明票号、阶段、范围、停点和回执要求。可分工的复杂开发应明确要求组长分派合适工程师，并回传工程师角色、实际任务范围和回执；只有组长直接实施时须说明原因，不能把计划分工当成已派工。回执还要说明当前在途任务、验收安排和停点。不传密钥、私有文件或超范围指令。下列片段仅演示本轮新登记后的联络，join 成功后才进入 try。

```powershell
if (!$me -or $env:TEAM_ROOM_DIR -or $target.state -ne 'listening') { throw '暂停联络' }
$code = [guid]::NewGuid().ToString('N')
$id = $target.leader
py -3 -X utf8 "$room/room.py" join --id $me --project "Codex-Link-$code" --task "短时联络 $project"
if ($LASTEXITCODE) { throw '未登记' }
try {
    py -3 -X utf8 $lookup --room $room --project $project --expect $id
    if ($LASTEXITCODE) { throw '重新核对接手人' }
    py -3 -X utf8 "$room/room.py" say --id $me --to $id --text "$code $message 请定向回复 ACK-$code 及当前阶段"
    if ($LASTEXITCODE) { throw '检查房间记录' }
    py -3 -X utf8 "$room/room.py" listen --id $me --timeout 180
    py -3 -X utf8 $lookup --room $room --project $project --expect $id --ack $code
} finally {
    py -3 -X utf8 "$room/room.py" leave --id $me --reason '短时联络结束'
}
```

4. SAID 仅说明写入。listen 也会被广播唤醒。ack 只证明找到请求后原组长定向回的编号，需读正文判断是否接单。pending 或超时先查 room.md 和工单，必要时继续监听，不自动重发。派工后的首次接单回执不代表任务完成。Codex 负责在任务结束前持续监听并检查工单和实际产物，收到消息或 listen 超时后按协议重新挂起监听。每次唤醒先重挂 listen，再处理消息，最终验收和交接完成才退出。后台监听只在当前工具任务存活时有效，不能把一次短时回执等待当作持续跟进。
5. 用户要求轮换、阶段结束或上下文过长时，请原组长先在 todo 和房间交接已验项、未完成项、在途工程师和进程、产物、禁止操作与下一步。未完只 leave，不能用 done 放行依赖。新对话自行登记并挂 listen 后重新查名单，先要求复述接手范围，核清旧任务再续作。无人登记不自动新开重复任务。最终由 Codex 核对产物和测试。

## 独立 CLI 副本

在本仓会话里按实际工作量判断。咨询、轻微调整、最终验收由 Codex 直接处理。用户希望委派或复杂开发、独立模块、耗上下文的分析可以拆分时，优先把目标明确的部分交给 Cursor。尊重当轮指定，用户要求独立执行时不派单。无需每次对话启动进程。

1. 从助手根检查 cursor-agent --version 和登录状态，不显示账号。用独立的 .tmp/<Job>/work/ 准备经审查的最少文件副本。Job 是以字母或数字开头的英文、数字、下划线和短横线组合。界面、脚本和工程师角色按需复制，角色放 work/.cursor/agents/。禁止复制账号、环境配置、真实图片、私有工单、未经允许的客户材料。CLI 会使用 Cursor 服务和额度。目录隔离便于审查，不是操作系统沙箱。
2. 在 work 的父目录写 order.txt，明确目标、输入、可写文件、验收、禁止操作和停点。要求只通过编辑工具修改副本，不访问其它目录、网络或外部服务。检查副本无链接、自动运行配置或未审查的指令。需要工程师时指明角色和交接格式，核实 Task 回执，不能把角色描述当成已派工。
3. Windows PowerShell 7 预览后加 -Run 执行。修改 order.txt 后加 -Run -Resume 可在原会话返工。脚本信任此次副本，沿用 CLI 的操作权限，不启用全局放行。

```powershell
pwsh -File .agents/capabilities/management/cursor_dispatch/dispatch.ps1 -Job myjob
pwsh -File .agents/capabilities/management/cursor_dispatch/dispatch.ps1 -Job myjob -Run
pwsh -File .agents/capabilities/management/cursor_dispatch/dispatch.ps1 -Job myjob -Run -Resume
```

4. session.txt 只保存会话 ID，receipt-*.jsonl 记录工具状态和最终回报。单个 Job 串行运行。中断、失败先检查副本及回执，再决定续作或由当前会话接手。不同任务不能并写同一文件。未登录时不猜凭据。
5. 逐项审查新增、删除与差异，独立运行测试，核对原文件基线后只合入通过的改动。失败时将可复现证据退回原会话。有票只在 todo.md 追加结果。调度不扩展用户对远程、原件、发布和外发的授权。
