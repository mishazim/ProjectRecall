# Refreshes the index, for use from a scheduled task that wakes the computer.
#
# The computer is put back to sleep afterwards only if this run is what woke it:
# it resumed from sleep in the last few minutes and nobody has touched it since.
# A machine that was already awake (someone working, a long job running) is left alone.
#
#   -NoSleep   never sleep; for running by hand
param([switch]$NoSleep)

$repo = Split-Path -Parent $PSScriptRoot
$dataDir = if ($env:RECALL_HOME) { $env:RECALL_HOME } else { Join-Path $env:LOCALAPPDATA 'ProjectRecall' }
$log = Join-Path $dataDir 'nightly_index.log'
$ollamaUrl = if ($env:RECALL_OLLAMA_URL) { $env:RECALL_OLLAMA_URL } else { 'http://127.0.0.1:11434' }
$wokeWithinMinutes = 10
$idleMinutes = 5
$started = Get-Date

Add-Type -Namespace Recall -Name Native -MemberDefinition @'
[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint flags);
[DllImport("user32.dll")] public static extern bool GetLastInputInfo(ref LASTINPUTINFO info);
[StructLayout(LayoutKind.Sequential)] public struct LASTINPUTINFO { public uint cbSize; public uint dwTime; }
public static double IdleSeconds() {
    LASTINPUTINFO info = new LASTINPUTINFO();
    info.cbSize = (uint)Marshal.SizeOf(info);
    GetLastInputInfo(ref info);
    return unchecked((uint)Environment.TickCount - info.dwTime) / 1000.0;
}
'@

function Write-Log($message) {
    Add-Content -Path $log -Value ("{0:yyyy-MM-dd HH:mm:ss}  {1}" -f (Get-Date), $message) -Encoding utf8
}

function Test-Ollama {
    try { Invoke-WebRequest "$ollamaUrl/api/version" -UseBasicParsing -TimeoutSec 3 | Out-Null; $true } catch { $false }
}

New-Item -ItemType Directory -Force $dataDir | Out-Null

# Was the computer asleep until just now?
$woke = $false
try {
    $woke = [bool](Get-WinEvent -FilterHashtable @{
        LogName = 'System'; ProviderName = 'Microsoft-Windows-Power-Troubleshooter'; Id = 1
        StartTime = $started.AddMinutes(-$wokeWithinMinutes) } -MaxEvents 1 -ErrorAction Stop)
} catch {}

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
Write-Log ("index exit={0} woke={1}  {2}" -f $exit, $woke, (($output | Select-Object -Last 1) -join ''))

[Recall.Native]::SetThreadExecutionState([uint32]2147483648) | Out-Null

# Keep the log short.
$lines = Get-Content $log
if ($lines.Count -gt 200) { $lines | Select-Object -Last 200 | Set-Content $log -Encoding utf8 }

$idle = [Recall.Native]::IdleSeconds()
if ($NoSleep) {
    Write-Log 'staying awake: -NoSleep'
} elseif (-not $woke) {
    Write-Log 'staying awake: the computer was not asleep before this run'
} elseif ($idle -lt $idleMinutes * 60) {
    Write-Log ("staying awake: keyboard or mouse used {0:n0} s ago" -f $idle)
} else {
    Write-Log 'going back to sleep'
    Add-Type -AssemblyName System.Windows.Forms
    [System.Windows.Forms.Application]::SetSuspendState('Suspend', $false, $false) | Out-Null
}
exit $exit
