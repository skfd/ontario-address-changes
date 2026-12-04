# Monthly discussion: on the last Sunday of each month at 18:30, open an
# interactive Claude session in this repo, already working on
# .claude\monthly-discussion.md. The session files the owner's answers, works
# the `go`-approved fixes, replies on the open issues, writes the month's
# summary to discussions\<yyyy-mm>.md, and then waits for the owner. It opens
# through SessionCli, so it answers the phone (Remote Control) like any session
# Sky starts. Called daily at 18:30 by the kk-ontario-discussion scheduled
# task; on any other day it exits at once.
#
# Manual use:  .\monthly-discussion.ps1 -Force     open one now, whatever the date
#
# Outcomes (END line + logs\discussion-runs.csv): not-today, already, opened,
# failed.

param([switch]$Force)

$projectDir = $PSScriptRoot
Set-Location $projectDir

$logDir  = "$projectDir\logs"
$logFile = "$logDir\discussion.log"
$runsCsv = "$logDir\discussion-runs.csv"
if (-not (Test-Path $logDir)) { New-Item -ItemType Directory -Path $logDir | Out-Null }

$sessionCli = "$env:LOCALAPPDATA\Programs\SkySessionClaude\SessionCli.exe"
$brief      = "$projectDir\.claude\monthly-discussion.md"

function Log([string]$msg) {
    Add-Content $logFile $msg
    Write-Host $msg
}

$runStart = Get-Date
function Finish([string]$outcome, [int]$exitCode) {
    Log "END $(Get-Date -Format o) outcome=$outcome"
    $row = [pscustomobject]@{
        started  = $runStart.ToString('o')
        month    = $runStart.ToString('yyyy-MM')
        outcome  = $outcome
    }
    if (Test-Path $runsCsv) { $row | Export-Csv $runsCsv -NoTypeInformation -Append }
    else                    { $row | Export-Csv $runsCsv -NoTypeInformation }
    exit $exitCode
}

# The last Sunday of this month: a Sunday with no Sunday after it in the month.
function Test-LastSunday([datetime]$d) {
    return $d.DayOfWeek -eq [DayOfWeek]::Sunday -and $d.AddDays(7).Month -ne $d.Month
}

$today = Get-Date
if (-not $Force -and -not (Test-LastSunday $today)) {
    exit 0   # silent: this runs daily and acts once a month
}

Add-Content $logFile "START $(Get-Date -Format o)"

# Once a month: a rerun the same evening (StartWhenAvailable after a reboot,
# say) must not open a second session.
$month = $today.ToString('yyyy-MM')
if (-not $Force -and (Test-Path $runsCsv)) {
    $done = Import-Csv $runsCsv | Where-Object { $_.month -eq $month -and $_.outcome -eq 'opened' }
    if ($done) { Log "ALREADY opened for $month"; Finish 'already' 0 }
}

if (-not (Test-Path $sessionCli)) { Log "FAILED SessionCli missing: $sessionCli"; Finish 'failed' 1 }
if (-not (Test-Path $brief))      { Log "FAILED brief missing: $brief"; Finish 'failed' 1 }

$prompt = "Read .claude/monthly-discussion.md and follow it. This is the monthly discussion for $month."
$dash   = [char]0x2014   # an em dash; PowerShell 5.1 reads this file as ANSI
$name   = "Monthly discussion $month $dash ontario-address-changes"
$out = & $sessionCli new --in $projectDir --prompt $prompt --name $name --window kk-discussion 2>&1
$out | ForEach-Object { Add-Content $logFile $_ }
if ($LASTEXITCODE -ne 0) { Log "FAILED SessionCli exit=$LASTEXITCODE"; Finish 'failed' 1 }

Log "OPENED $name"
Finish 'opened' 0
