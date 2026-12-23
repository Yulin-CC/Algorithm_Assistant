# V2 工程交接检查

母智能体在派工前、断线后和收尾时，用当前任务快照核对依赖、写路径、资源和实际文件。脚本仅输出建议，进度仍只记在工单 todo.md。

---

## 1 环境与输入

在助手仓根目录使用 Python 3.10+，仅依赖标准库。[handoff.py](handoff.py) 接受 `--root` 指定的现有本地产物目录和 UTF-8 JSON 数组。快照可以从标准输入传入，或将命令末尾的 `-` 换成清单文件路径。

每个交付文件单列一个任务。母智能体先核实原执行者、进程和日志，按实际物理资源统一命名。快照必须包含同一范围内所有在途任务及其占用，脚本不探测进程、不加锁，派工前仍需核实可用席位与资源。

---

## 2 最小示例

在 PowerShell 中运行以下合成示例。输入通过管道传递，脚本不会创建文件或启动任务。

```powershell
@'
[
  {"id":"A","owner":"alice","output":"sample-a.json","state":"running","resources":["node1/gpu0"],"depends":[]},
  {"id":"B","owner":"bob","output":"sample-b.json","state":"stopped","resources":["node1/gpu0"],"depends":[]},
  {"id":"C","owner":"cam","output":"summary.json","state":"stopped","resources":[],"depends":["A","B"]}
]
'@ | py -3 -X utf8 .agents/capabilities/management/agent_dispatch/handoff.py --root . -
$LASTEXITCODE
```

预期 A 为 `monitor`，B 因资源占用而 `wait`，C 等待上游验收，退出码为 1。只对自己已确认停止或从未启动的任务填写 `stopped`，缺省状态为 `unknown`。资源数组和依赖数组须显式填写。独占路径使用相对文件名，重名、父子路径冲突、越界或链接重定向均拒绝。

---

## 3 复核与恢复

| 建议 | 后续动作 |
| --- | --- |
| monitor / hold | 继续跟踪在途工作。状态不明、在途冲突或非独立文件先人工核对，不重派 |
| wait | 等上游通过，或按 conflicts 列出的任务释放资源后重新核对 |
| ready | 仅当前缺文件且无冲突，可按剩余席位分批补缺 |
| review | 已有文件须复核。摘要变化、未通过或自审均保留现有产物，禁止自动覆盖 |
| accepted | 独立复核声明和当前文件摘要、直接依赖摘要一致，母智能体核查证据后保留 |

独立复核者检查原始需求并出具证据。母智能体确认身份和证据后，将以下形式的 `review` 对象并入本次快照中 C 的任务项，替换占位文字。无依赖时省略 `inputs`。文件摘要使用脚本给出的 SHA-256。输入、任务目标或验收标准变化时撤销相关旧复核并重新检查。

```json
{
  "reviewer": "dana",
  "passed": true,
  "evidence": "逐项核对 A、B 的样本 ID，汇总无重复、无遗漏",
  "sha256": "<C 的摘要>",
  "inputs": {"A": "<A 的摘要>", "B": "<B 的摘要>"}
}
```

退出码 0 表示全部已验，1 表示仍有事项，2 表示清单或读取错误。错误先处理再派工。工具不会证明审核者身份、判断证据真伪或修复产物。参见[母智能体调度约定](CAPABILITY.md)。
