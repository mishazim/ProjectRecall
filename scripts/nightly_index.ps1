# Refreshes the index, for use from a scheduled task that wakes the computer.
#
# This script only indexes. Putting the computer back to sleep afterwards is the job
# of sleep_after_wake.ps1, which does it for every task that wakes the computer.

$repo = Split-Path -Parent $PSScriptRoot
$dataDir = if ($env:RECALL_HOME) { $env:RECALL_HOME } else { Join-Path $env:LOCALAPPDATA 'ProjectRecall' }
$log = Join-Path $dataDir 'nightly_index.log'
$ollamaUrl = if ($env:RECALL_OLLAMA_URL) { $env:RECALL_OLLAMA_URL } else { 'http://127.0.0.1:11434' }

Add-Type -Namespace Recall -Name Native -MemberDefinition @'
[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint flags);
'@

function Write-Log($message) {
    Add-Content -Path $log -Value ("{0:yyyy-MM-dd HH:mm:ss}  {1}" -f (Get-Date), $message) -Encoding utf8
}

function Test-Ollama {
    try { Invoke-WebRequest "$ollamaUrl/api/version" -UseBasicParsing -TimeoutSec 3 | Out-Null; $true } catch { $false }
}

New-Item -ItemType Directory -Force $dataDir | Out-Null

# Windows sends an unattended, timer-woken machine back to sleep after about two minutes.
# ES_CONTINUOUS | ES_SYSTEM_REQUIRED (0x80000001) holds it awake until indexing is done.
[Recall.Native]::SetThreadExecutionState([uint32]2147483649) | Out-Null

if (-not (Test-Ollama)) {
    Start-Process ollama -ArgumentList 'serve' -WindowStyle Hidden
    foreach ($i in 1..30) { if (Test-Ollama) { break }; Start-Sleep -Seconds 1 }
}

$recall = Join-Path $repo '.venv\Scripts\recall.exe'
$output = cmd /c "`"$recall`" index 2>&1"
$exit = $LASTEXITCODE
Write-Log ("index exit={0}  {1}" -f $exit, (($output | Select-Object -Last 1) -join ''))

[Recall.Native]::SetThreadExecutionState([uint32]2147483648) | Out-Null

# Keep the log short.
$lines = Get-Content $log
if ($lines.Count -gt 200) { $lines | Select-Object -Last 200 | Set-Content $log -Encoding utf8 }
exit $exit
