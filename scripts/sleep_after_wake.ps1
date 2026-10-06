# Puts the computer back to sleep after scheduled tasks woke it and have finished.
#
# Meant to run from a scheduled task triggered by the "resumed from sleep" event, so
# it covers every task that wakes the computer, not just the index refresh.
#
# It sleeps the computer only when all of these hold:
#   - the last wake was caused by a wake timer (a scheduled task), not by a person;
#   - no wake-capable scheduled task is still running;
#   - nobody has used the keyboard or mouse since the wake.
# A computer that was already awake never resumes, so this never runs and a long job
# or a person at the desk is left alone.
#
#   -DryRun            log the decision but do not sleep
#   -AssumeTimerWake   treat the last wake as a timer wake; for testing with -DryRun
param([switch]$DryRun, [switch]$AssumeTimerWake)

$dataDir = if ($env:RECALL_HOME) { $env:RECALL_HOME } else { Join-Path $env:LOCALAPPDATA 'ProjectRecall' }
$log = Join-Path $dataDir 'sleep_after_wake.log'
$self = 'SleepAfterWakeTasks'
$settleSeconds = 45       # give the tasks that asked for the wake time to start
$pollSeconds = 10
$quietPolls = 2           # consecutive polls with nothing running before sleeping
$inputGraceSeconds = 15   # the wake itself registers as input; ignore that moment
$maxWaitMinutes = 90

Add-Type -Namespace SleepAfterWake -Name Native -MemberDefinition @'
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

function Get-ResumeTime {
    try {
        (Get-WinEvent -FilterHashtable @{
            LogName = 'System'; ProviderName = 'Microsoft-Windows-Power-Troubleshooter'; Id = 1
        } -MaxEvents 1 -ErrorAction Stop).TimeCreated
    } catch { $null }
}

# "Wake Timer" for a scheduled task; a device name when a person woke the computer.
function Get-WakeReason {
    $text = (powercfg /lastwake) -join "`n"
    $timer = $text -match 'Type:\s*(Presume )?Wake Timer'
    $task = if ($text -match "NT TASK\\([^']+)'") { $Matches[1] } else { '' }
    [pscustomobject]@{ Timer = [bool]$timer; Task = $task }
}

function Get-RunningWakeTasks {
    Get-ScheduledTask | Where-Object {
        $_.State -eq 'Running' -and $_.Settings.WakeToRun -and $_.TaskName -ne $self
    } | ForEach-Object TaskName
}

function Test-UserActiveSince($resume) {
    $lastInput = (Get-Date).AddSeconds(-[SleepAfterWake.Native]::IdleSeconds())
    $lastInput -gt $resume.AddSeconds($inputGraceSeconds)
}

New-Item -ItemType Directory -Force $dataDir | Out-Null
$lines = if (Test-Path $log) { Get-Content $log } else { @() }
if ($lines.Count -gt 300) { $lines | Select-Object -Last 300 | Set-Content $log -Encoding utf8 }

$resume = Get-ResumeTime
if (-not $resume) { Write-Log 'no resume event found; leaving the computer on'; exit 0 }
if ($AssumeTimerWake) { $resume = Get-Date }
if (((Get-Date) - $resume).TotalMinutes -gt 5) {
    Write-Log ("last resume was at {0:HH:mm:ss}, too long ago to act on; leaving the computer on" -f $resume)
    exit 0
}

$reason = Get-WakeReason
if (-not ($reason.Timer -or $AssumeTimerWake)) {
    Write-Log 'woken by a person or a device, not a scheduled task; leaving the computer on'
    exit 0
}
Write-Log ("woken by a scheduled task ({0}); waiting for wake tasks to finish" -f $reason.Task)

# ES_CONTINUOUS | ES_SYSTEM_REQUIRED: keep Windows from sleeping mid-task while we wait.
[SleepAfterWake.Native]::SetThreadExecutionState([uint32]2147483649) | Out-Null

$deadline = (Get-Date).AddMinutes($maxWaitMinutes)
$quiet = 0
$seen = @()
Start-Sleep -Seconds ([Math]::Max(0, $settleSeconds - ((Get-Date) - $resume).TotalSeconds))
while ($true) {
    # If the computer slept and woke again while this was waiting, that wake started
    # its own copy of this script; this one is out of date.
    $latest = Get-ResumeTime
    if ($latest -and $latest -gt $resume -and -not $AssumeTimerWake) { break }
    if (Test-UserActiveSince $resume) {
        Write-Log 'keyboard or mouse used since the wake; leaving the computer on'
        break
    }
    $running = @(Get-RunningWakeTasks)
    $seen = @($seen + $running | Select-Object -Unique)
    $quiet = if ($running.Count) { 0 } else { $quiet + 1 }
    if ($quiet -ge $quietPolls) {
        $ran = if ($seen.Count) { $seen -join ', ' } else { 'none still running when checked' }
        if ($DryRun) {
            Write-Log "dry run: would sleep now (tasks seen: $ran)"
        } else {
            Write-Log "tasks finished (seen: $ran); going back to sleep"
            [SleepAfterWake.Native]::SetThreadExecutionState([uint32]2147483648) | Out-Null
            Add-Type -AssemblyName System.Windows.Forms
            [System.Windows.Forms.Application]::SetSuspendState('Suspend', $false, $false) | Out-Null
        }
        break
    }
    if ((Get-Date) -gt $deadline) {
        Write-Log ("still running after {0} minutes ({1}); leaving the computer on" -f $maxWaitMinutes, ($running -join ', '))
        break
    }
    Start-Sleep -Seconds $pollSeconds
}
[SleepAfterWake.Native]::SetThreadExecutionState([uint32]2147483648) | Out-Null
