# 远端单条命令（带硬超时）
#
# 为什么要有这个文件：
#   ssh 的 ConnectTimeout 只管 TCP 建连。链路丢包时会卡在 banner 交换或等远端输出，
#   这时 ssh 子进程无限期挂住，本机子代理在等工具结果时会被判定「没有进展」整轮掐掉，
#   活干完了也交不回。所有子代理里的 ssh / scp 都走这里，超时按失败重试。
#
# 用法（PowerShell）：
#   powershell -NoProfile -File engine\tools\0-General\remote\rssh.ps1 -HostId <user@host> -Cmd 'hostname'
#   powershell -NoProfile -File ... -Script .tmp\probe.sh -TimeoutSec 120
#
# 退出码：
#   0   成功，远端输出在 stdout
#   1   全部重试都失败或超时（stdout 为空，原因在 stderr）
param(
    [Parameter(Mandatory=$true)][string]$HostId,
    [string]$Cmd,
    [string]$Script,
    [string[]]$ScriptArgs = @(),
    [int]$TimeoutSec = 20,
    [int]$Retries = 3
)

$ErrorActionPreference = 'Continue'
$sshOpts = @(
    '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8', '-o', 'ConnectionAttempts=1',
    '-o', 'ServerAliveInterval=5', '-o', 'ServerAliveCountMax=3',
    '-o', 'LogLevel=ERROR'
)

if ($Script) {
    if (-not (Test-Path $Script)) { [Console]::Error.WriteLine("script not found: $Script"); exit 1 }
    # 本机脚本常是 CRLF，远端 bash 会把 \r 当成参数的一部分（`exit: 0` 这种怪错），先统一成 LF
    $text = [System.IO.File]::ReadAllText((Resolve-Path $Script))
    $text = $text -replace "`r`n", "`n" -replace "`r", "`n"
    $b64 = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($text))
    $quoted = ($ScriptArgs | ForEach-Object { "'" + ($_ -replace "'", "'\''") + "'" }) -join ' '
    $inner = "echo $b64 | base64 -d > /tmp/_rssh_`$`$.sh && bash /tmp/_rssh_`$`$.sh $quoted; rc=`$?; rm -f /tmp/_rssh_`$`$.sh; exit `$rc"
}
elseif ($Cmd) { $inner = $Cmd }
else { [Console]::Error.WriteLine('need -Cmd or -Script'); exit 1 }

function Clear-Stray {
    Get-CimInstance Win32_Process -Filter "Name='ssh.exe'" -ErrorAction SilentlyContinue |
        Where-Object { $_.CommandLine -and $_.CommandLine -like "*$HostId*" } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
}

# ssh 自己会把远端命令的退出码带回来；不要靠远端 echo 标记，
# 远端 `exit N` 会在打印标记之前就退出，标记永远看不到。
for ($i = 1; $i -le $Retries; $i++) {
    $job = Start-Job -ScriptBlock {
        param($opts, $h, $c)
        $text = (& ssh @opts $h $c 2>&1 | Out-String)
        $code = $LASTEXITCODE
        "RSHCODE=$code`n$text"
    } -ArgumentList $sshOpts, $HostId, $inner

    if (Wait-Job -Job $job -Timeout $TimeoutSec) {
        $out = Receive-Job -Job $job
        Remove-Job -Job $job -Force -ErrorAction SilentlyContinue
        if ($null -ne $out) {
            $rc = 1
            if ($out -match '^RSHCODE=(\d+)\r?\n') {
                $rc = [int]$matches[1]
                $out = $out.Substring($matches[0].Length)
            }
            if ($out.Trim()) { [Console]::Out.Write($out.TrimEnd() + "`n") }
            exit $rc
        }
    }
    else {
        Stop-Job -Job $job -ErrorAction SilentlyContinue
        Remove-Job -Job $job -Force -ErrorAction SilentlyContinue
        Clear-Stray
        [Console]::Error.WriteLine("timeout after ${TimeoutSec}s (try $i/$Retries)")
    }
    Start-Sleep -Seconds 2
}

[Console]::Error.WriteLine("all $Retries attempts failed for $HostId")
exit 1
