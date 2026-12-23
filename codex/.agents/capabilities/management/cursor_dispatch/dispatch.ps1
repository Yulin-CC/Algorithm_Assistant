# @Author: Yullin
# @Date: 2026-12-21
# @Description: 派发独立副本内的任务，保留精简回执。默认预览。
# @Command: pwsh -File .agents/capabilities/management/cursor_dispatch/dispatch.ps1 -Job demo -Run
param([Parameter(Mandatory)][ValidatePattern('^[a-zA-Z0-9][a-zA-Z0-9_-]*$')][string]$Job,
      [switch]$Run,[switch]$Resume)
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/../../../..").Path
$dir=Join-Path $root ".tmp/$Job"
$work=Join-Path $dir 'work'
foreach($p in @("$root/.tmp",$dir,$work)){
    $item=Get-Item -LiteralPath $p
    if(!$item.PSIsContainer -or $item.LinkType){throw '需要独立的普通目录'}
}
$order=(Get-Content -LiteralPath "$dir/order.txt" -Raw -Encoding utf8).Trim()
if(!$order){throw '任务为空'}
$sessionFile="$dir/session.txt"
$options=@('-p','--trust','--output-format','stream-json')
if($Resume){
    $session=([guid](Get-Content $sessionFile -Raw).Trim()).ToString()
    $options+=@('--resume',$session)
}elseif(Test-Path $sessionFile){throw '已有会话。续作请用 -Resume，新任务请换 Job'}
if(!$Run){Write-Output "预览 $work / $($order.Length) 字符";return}
$receipt=Join-Path $dir ("receipt-"+[guid]::NewGuid()+".jsonl")
$ok=$false
Push-Location $work
try{
    & cursor-agent @options $order | ForEach-Object {
        $e=$_|ConvertFrom-Json
        if($e.type -eq 'system' -and $e.subtype -eq 'init'){
            $sid=([guid]$e.session_id).ToString()
            if($Resume -and $session -ne $sid){throw '会话不一致'}
            if(!$Resume){Set-Content $sessionFile $sid -Encoding ascii}
        }
        if($e.type -eq 'result'){
            $ok=($e.subtype -eq 'success' -and !$e.is_error)
            $e | Select-Object session_id,subtype,result,duration_ms,usage | ConvertTo-Json -Depth 6 -Compress | Add-Content $receipt
            Write-Output $e.result
        }elseif($e.type -eq 'tool_call' -and $e.subtype -eq 'completed'){
            $tool=$e.tool_call.PSObject.Properties | Where-Object Name -like '*ToolCall' | Select-Object -First 1
            [pscustomobject]@{tool=$tool.Name;status=$tool.Value.result.PSObject.Properties.Name;role=$tool.Value.args.subagentType.custom.name} | ConvertTo-Json -Compress | Add-Content $receipt
        }
    }
    if($LASTEXITCODE -or !$ok){throw '未收到成功回执，先检查副本与回执'}
    Write-Output $receipt
}finally{Pop-Location}
