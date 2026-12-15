# 在指定 Windows 与 Linux 环境间通过 SSH 传输和验收数据

1. 按 vision-ops 定位已指定主机与目标目录。检查图片传输授权，使用已配置的 SSH 别名、BatchMode 和连接超时，保留主机身份校验。认证失败停止并报告。
2. 核对目标挂载点、可用空间和写权限，打包时计入解压峰值。单文件可用 scp，大批量用双方支持的断点传输或分包，先传入独立暂存目录，设置任务超时。
3. 比较源与目标清单、字节数和校验和，解包后检查层级、中文路径与图像与标注配对。差异只重传缺损项，核验通过后交付路径，保留源数据。

## 执行细节与验收

逐数据集记录源和目标、文件数、总字节、最大文件、目标挂载点、剩余空间、分包号和校验值。能放下整包时先打包再传，空间紧张时分批或用双方支持的流式传输，检查两端退出码。连接超时与整体任务超时分别设置。中断后对照清单续传，部分文件不得当成完件。保留源与失败记录。


## 传输中断

区分连接超时和任务总超时。记录本次启动的任务、暂存路径和分包清单。仅对已确认可重入的传输重试，写入中断先核对远端状态。空间不足以存整包时使用可校验的分卷或流式传输。按包记录退出码与双方摘要，再核销总数和字节。

DSH 子代理用 `engine/tools/0-General/remote/rssh.ps1 -HostId <user@host> -Script <本地脚本> -TimeoutSec <秒> -Retries 1`，主机只取 workarea/link.md 已确认项。非幂等任务禁止自动重试。

---

## 操作详解

执行前核对当前仓的 AGENTS.md 和本地工具。旧名按入口表解析。示例中的路径、版本、设备和工单须替换，外部仓脚本先核实。当前授权、原件保护和本端规范优先。

> 本端适配：文中旧名按助手入口表查找。叶包未附 .skill/SKILL.md 时，先读本目录说明及实际脚本的参数、依赖与输出逻辑，再核对 --help。无法确认覆盖行为或服务目标时暂停该分支。

主机登记只写 workarea/link.md。历史表不作为授权或默认目标。使用 [硬超时脚本](../../../../engine/tools/0-General/remote/rssh.ps1) 时显式传 -HostId，非幂等命令只尝试一次。超时后核对远端是否仍在执行。

# Remote `<已确认主机>`

## 主机与路径

仅用 workarea/link.md 已确认的主机、账户、挂载点和对应关系。新主机先请用户确认，再以 BatchMode、身份校验与连接超时核实，探测成功不代表授权写入。工作区保留主机别名、SSH 目标和路径映射，本手册不存实例。

## Server IDs

主机别名、SSH 目标、数据根与确认状态从 workarea/link.md 及对应地图取值，不沿用示例机器。登记时保留原有条目，未确认的主机不得作为默认值。

## New server

新主机先核验用户指定的地址与主机身份，再执行 Connection 节只读探测。核对返回的主机名、账户与预期一致后才允许在已授权范围内传输。未通过时停止，不索取密码、私钥或代输密码。用户完成访问配置后重新探测，成功且用户确认后才登记别名和路径。

## Connection

```bash
ssh -o BatchMode=yes -o ConnectTimeout=15 <用户@已确认主机> "<cmd>"
```

长传加保活：

```text
-o ServerAliveInterval=30 -o ServerAliveCountMax=120
```

- 先验证已登记主机的访问状态，**不要**交互输密码
- 非默认主机先走 [New server]，通过后再把上面的 `<用户@已确认主机>` 换成新 ID
- Windows PowerShell 下远程命令用单引号包住整段。不要在双引号里写 `\"`，竖线会被拆开。避免 `$(...)` 被本地展开

```powershell
ssh -o BatchMode=yes -o ConnectTimeout=15 <用户@已确认主机> 'echo OK && hostname && whoami'
```

## 硬超时（子代理里必须加）

`ConnectTimeout` 只管 TCP 建连。链路丢包时 ssh 会卡在 banner 交换或等远端输出，`ConnectTimeout` 管不到这个阶段，进程就一直挂着。实测这个挂起会让本机子代理在等工具结果时被判定「没有进展」而整轮掐掉，活干完了也交不回。

在**子代理**里跑 ssh / scp，一律包一层作业 + 硬超时。单条命令 20 秒，长脚本按预期耗时的两倍、最多 10 分钟：

```powershell
$job = Start-Job -ScriptBlock {
    param($h, $c)
    (& ssh -o BatchMode=yes -o ConnectTimeout=8 -o ConnectionAttempts=1 $h $c 2>&1) | Out-String
} -ArgumentList '<用户@已确认主机>', $cmd

if (Wait-Job -Job $job -Timeout 20) {
    $out = Receive-Job -Job $job
} else {
    Stop-Job -Job $job -ErrorAction SilentlyContinue
    $out = $null   # 当作一次失败，重试
}
Remove-Job -Job $job -Force -ErrorAction SilentlyContinue
# 仅结束本次作业派生的进程，使用下方封装。
```

配套口径：

- 超时就是一次失败，仅幂等命令按派工指定次数重试（通常 2–3 次），**不要**一直等下去，也不要改成只挂 `listen`。
- 多行远端脚本先写本地文件、base64 传，别在 PowerShell 里堆 `\"`；脚本本身用 `set -u`，失败早退。
- 历史客户端的本机 `sleep` / `AwaitShell` 空等超过 5 分钟，也会被当成没进展。仅具备房间机制的客户端使用房间 `listen --timeout 7200`，或用 `Start-Job` + `Wait-Job -Timeout` 分段等，每段之后必须回一次结果。不写 `--timeout` 的门铃不会自己到点。

使用 `engine/tools/0-General/remote/rssh.ps1`，默认只尝试一次：

```powershell
# 单条命令，20 秒超时，默认仅一次，幂等任务可传 -Retries 3；成功退出 0，输出在 stdout
powershell -NoProfile -File engine/tools/0-General/remote/rssh.ps1 -HostId <已确认目标> -Cmd 'nvidia-smi --query-gpu=index,memory.used --format=csv'

# 本地脚本传上去跑（自动 base64，不碰引号），长脚本给足超时
powershell -NoProfile -File engine/tools/0-General/remote/rssh.ps1 -HostId <已确认目标> -Script .tmp\probe.sh -TimeoutSec 120
```

始终显式传入目标主机。

## Disk rule（强制）

本机 D: 经常空间紧。原则：

1. **一次只处理一个数据集**
2. 确认完整后立刻删临时包（本地 + 远端）
3. 大体量（本地放不下整包）→ 用**方案 B 流式**，禁止先打满盘的本地大包

**禁止**：未经用户明确同意，移动/删除/改写 `Y:\sample-library\`（团队备份）。

## Upload strategies

### A. 小/中包（本地放得下）

适合：源数据 + 压缩包峰值 < 本地剩余空间（留余量）。

1. 本地压缩（JPEG 为主时 gzip 几乎不缩，仍可用 `tar.gz` 便于管理）
   ```bash
   tar -czf _upload_tmp/<EnglishName>.tar.gz -C "<中文源目录>" images jsons train.txt
   ```
   直接打成英文名内容，避免中文路径在 tar/scp 上踩坑。
2. `scp` 到远端目标父目录
3. 远端：`mkdir -p <EnglishName> && tar -xzf <EnglishName>.tar.gz -C <EnglishName>`
4. **核对**（见下）通过后：删远端 zip + 本地 zip
5. 再下一个

### B. 流式（本地放不下整包）— 默认用于百 GB 级

本地**不落**大包，边打包边经 SSH 解压：

```bash
# Windows cmd 管道示例（JPEG 已压缩：用 -cf 即可，别盲目 -czf）
tar -cf - -C "<中文源目录>" images jsons train.txt ^
| ssh -o BatchMode=yes -o ServerAliveInterval=30 -o ServerAliveCountMax=120 ^
    <用户@已确认主机> "mkdir -p '<远端英文目录>' && tar -xf - -C '<远端英文目录>'"
```

PowerShell 注意：二进制管道优先走 `cmd /c "tar ... | ssh ..."`，减少 PS 管道捣乱。

传完后同样做数量/stem 核对。无本地/远端大 zip 可删。

监控建议：每几分钟查远端 `images`/`jsons` 计数；进程应能看到本地 `tar.exe` + 对应 `ssh.exe`。

## Verify（上传完成标准）

远端目标目录内：

- `images` 文件数 == 本地
- `jsons` 中 `.json` 数 == 本地（忽略 cache）
- stem 一一对应：`missing_json == 0` 且 `extra_json == 0`
- 若有 `train.txt`，确认存在

Python 核对示例：

```python
from pathlib import Path
base = Path("/path/to/EnglishName")
imgs = {p.stem for p in (base/"images").iterdir() if p.is_file()}
js = {p.stem for p in (base/"jsons").iterdir() if p.is_file() and p.suffix == ".json"}
print(len(imgs), len(js), len(imgs-js), len(js-imgs))
```

## Naming（当前约定）

中文目录 → 英文目录（与 `GEOAI-<Prefix>-` 或用户指定一致）。已知安防示例：

| 中文 | 英文 |
|------|------|
| 5-焚烧痕迹 | `5-BurnTrace` |
| 7-人员_船只_车辆 | `7-PersonShipVehicle` |
| 10-烟火 | `10-FireSmoke`（用户指定，非 Firework） |
| 11-工程车 | `11-ConstructionVehicle` |

已有远端：`1-Car` … `9-HeighTrestrictionBar` 等，新增时对齐风格。

## Known roots（路径核对）

从对应机器地图逐项取本地数据根、源图与标注目录、暂存包、远端目标父目录。按映射核对层级，不把客户路径写入手册。

## Checklist（每个数据集）

```
- [ ] 选 A 或 B（看本地剩余空间）
- [ ] 远端父目录空间足够
- [ ] 传/解到英文目录名
- [ ] images/jsons/stem 核对通过
- [ ] 删临时包（若有）
- [ ] 更新项目 TODO（若有）后再做下一个
```
