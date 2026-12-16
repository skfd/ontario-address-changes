# Daily refresh: update all datasets in parallel, then commit and push the
# regenerated site. Called by the kk-ontario-update scheduled task.
# Commits docs/ even when some cities failed (their reports are simply stale).

$projectDir = $PSScriptRoot
Set-Location $projectDir

# Python block-buffers stdout on a pipe (~8KB), which would leave the console
# and log silent for minutes; unbuffered output streams line by line. Set as
# an env var so the per-city run.py subprocesses inherit it too.
$env:PYTHONUNBUFFERED = '1'

# The script writes its own log (instead of relying on the scheduled task's
# output redirection) so manual reruns show up in progress.ps1 too.
$logDir  = "$projectDir\logs"
$logFile = "$logDir\update.log"
if (-not (Test-Path $logDir)) { New-Item -ItemType Directory -Path $logDir | Out-Null }

# Tees a line to the log and the console.
function Log([string]$msg) {
    Add-Content $logFile $msg
    Write-Host $msg
}

# Runs a native command with stdout+stderr merged at the cmd level (keeps
# stderr plain text, no ErrorRecord wrapping) and tees each line to the log
# and the console. $LASTEXITCODE afterwards is the command's exit code.
function Invoke-Logged([string]$commandLine) {
    cmd /c "$commandLine 2>&1" | ForEach-Object { Add-Content $logFile $_; Write-Host $_ }
}

# Probes anchor IPs over TCP 443 -- no DNS involved -- so "offline" means this
# machine has no internet at all. A city server that won't resolve or connect
# while the anchors answer still counts as a real failure, not offline.
function Test-Online {
    foreach ($ip in '1.1.1.1', '8.8.8.8', '9.9.9.9') {
        $tcp = [System.Net.Sockets.TcpClient]::new()
        try {
            if ($tcp.ConnectAsync($ip, 443).Wait(4000) -and $tcp.Connected) { return $true }
        } catch {} finally { $tcp.Dispose() }
    }
    return $false
}

# Asks Windows whether the internet connection is metered (cellular/tethering,
# or a wifi marked "Metered connection" in Settings). Runs the WinRT call in a
# Windows PowerShell 5.1 subprocess because the projection syntax doesn't load
# under pwsh 7; any detection failure fails open (unmetered) so a broken API
# never silently blocks updates.
function Test-Metered {
    $probe = '[Windows.Networking.Connectivity.NetworkInformation,Windows.Networking.Connectivity,ContentType=WindowsRuntime]::GetInternetConnectionProfile().GetConnectionCost().NetworkCostType'
    $cost = powershell -NoProfile -Command "try { $probe } catch {}"
    return $cost -in 'Fixed', 'Variable'
}

# Waits up to $Minutes for connectivity (wifi lags behind wake-from-sleep).
function Wait-Online {
    param([int]$Minutes)
    $deadline = (Get-Date).AddMinutes($Minutes)
    while (-not (Test-Online)) {
        if ((Get-Date) -ge $deadline) { return $false }
        Start-Sleep -Seconds 30
    }
    return $true
}

# First log line is the run anchor progress.ps1 uses for elapsed/ETA.
# Set-Content truncates the previous run's log: one run per file.
$startLine = "START $(Get-Date -Format o) jobs=6"
Set-Content $logFile $startLine
Write-Host $startLine
$runStart = Get-Date

# Retry budget. The task's ExecutionTimeLimit (3 h, schedule-add.ps1) is the
# backstop; this gate keeps the run well inside it so the site is always
# rendered and published. A city that hangs instead of answering is the case:
# the arcgis fetcher waits out F5-style blocks itself (3 x 15 min, resuming
# from the last OID -- worth keeping, the outer loop can't resume), so one
# attempt can cost ~55 min. Before sleeping for another attempt, ask whether
# the run could still finish: elapsed + sleep + an attempt as long as the
# LONGEST one so far + the render (34-36 min at 890 pages in 2026-09, grows
# with history) + vault report and git. If not, stop retrying and go render:
# the failed city gets a red day and tomorrow's run, instead of the kill that
# took the whole site with it (2026-09-08). Longest, not last: a slow first
# attempt followed by a 2 min retry must not talk the gate into a third that
# hangs. 130 lets a legitimately slow 31 min first attempt still retry, and
# the worst sequence the gate can be fooled into (13 + 20 min attempts, then
# a 60 min hang) still ends ~170 min, inside the backstop.
$budgetMinutes = 130
$retrySleepMinutes = 15
$renderMinutes = 45
# One retry, not two. Of the 18 retry days 2026-10-16..12-01, attempt 2 turned
# 3 runs green and attempt 3 none (it rescued one city once, simcoe 2026-12-01,
# in a run that still failed), while 14 days paid its 15 min sleep for nothing.
# A city that misses the retry is pulled tomorrow; its change lands a day late.
# Every recovery came after the first 15 min sleep, so that stays.
$maxAttempts = 2

function Test-RetryBudget([double]$elapsedMin, [double]$longestAttemptMin) {
    return ($elapsedMin + $retrySleepMinutes + $longestAttemptMin + $renderMinutes) -le $budgetMinutes
}

# What an attempt's `run.py update` exit code says about trying again.
#   0 done     -- everything updated.
#   3 outage   -- only known outages failed (run.py KNOWN_OUTAGE_DAYS). Retrying
#                 cannot help them and is what turned every run since 2026-09-24
#                 into a three-attempt, exit-1 day; tools/source_alerts.py
#                 reports them instead.
#   4 refused  -- something new failed, but only import refusals (and maybe
#                 known outages). The vault does not re-pull a slug the same
#                 day, so a retry re-imports the same file and is refused again
#                 (wellington 2026-12-01, refused on all three attempts). On a
#                 day nothing else failed that is ~45 min of sleeps and reruns
#                 saved. Still a failed run -- mapped to 1 after the loop.
#   else retry -- a transient fetch failure (a 503 that clears: simcoe
#                 2026-12-01 recovered on attempt 3) or a crash. On the retry
#                 a city that already failed today gets one 30 s flake
#                 retry, not the 7.5 min ladder (run.py _probe_tiers): the
#                 15 min sleep above is its wait.
# BEGIN Get-RetryVerdict
function Get-RetryVerdict([int]$updateExit) {
    switch ($updateExit) {
        0       { return 'done' }
        3       { return 'outage' }
        4       { return 'refused' }
        default { return 'retry' }
    }
}
# END Get-RetryVerdict

# Retry here, not in Task Scheduler: RestartCount never fires on a nonzero
# exit code (it only covers launch failures). Reruns are cheap because
# already-updated cities short-circuit (cached download + already-imported)
# and --no-report keeps the site render out of the loop: rendering every
# report page takes ~30 min for 53 datasets, and doing it after each attempt
# (observed 2026-09-08, simcoe 503 all day) ran past the task's 2 h limit,
# so attempt 3 was killed mid-render with no END line and no commit.
$updateExit = 1
$ranUpdate  = $false
$skipReason = 'offline'
$longestMin = 0
foreach ($attempt in 1..$maxAttempts) {
    if ($attempt -gt 1) {
        Log "RETRY attempt $attempt $(Get-Date -Format o)"
        Start-Sleep -Seconds (60 * $retrySleepMinutes)
    }
    # No internet is handled like the laptop being off: skip the attempt
    # instead of letting every city fail and be recorded as a run failure.
    if (-not (Wait-Online -Minutes 10)) {
        Log "OFFLINE $(Get-Date -Format o) attempt $attempt skipped"
        $skipReason = 'offline'
        continue
    }
    # Metered connections (tethering/hotspot) are unreliable and cost data:
    # don't even try. Later attempts re-check, so a hotspot that ends within
    # ~30 min still gets that day's update.
    if (Test-Metered) {
        Log "METERED $(Get-Date -Format o) attempt $attempt skipped"
        $skipReason = 'metered'
        continue
    }
    $attemptStart = Get-Date
    Invoke-Logged "python run.py update --all --jobs 6 --no-report"
    $updateExit = $LASTEXITCODE
    $ranUpdate  = $true
    $verdict = Get-RetryVerdict $updateExit
    if ($verdict -eq 'refused') {
        Log "NO-RETRY $(Get-Date -Format o) reason=refused (import refusals repeat on a same-day retry)"
    }
    if ($verdict -ne 'retry') { break }
    # Checked here, at the bottom, so $attempt still counts attempts that ran.
    $elapsedMin = ((Get-Date) - $runStart).TotalMinutes
    $longestMin = [math]::Max($longestMin, ((Get-Date) - $attemptStart).TotalMinutes)
    if ($attempt -lt $maxAttempts -and -not (Test-RetryBudget $elapsedMin $longestMin)) {
        Log ("NO-RETRY $(Get-Date -Format o) reason=budget elapsed={0:0}m longest={1:0}m budget={2}m" -f $elapsedMin, $longestMin, $budgetMinutes)
        break
    }
}
# 4 (refused) is a fresh failure like 1; it only differed in not being worth a
# retry. Task Scheduler, runs.csv and the skill's runs.md all read 1.
if ($updateExit -eq 4) { $updateExit = 1 }

# A failed run on a machine that is (or went) offline/metered is not "FAILED":
# same as if the laptop had been off, the update just didn't happen.
$outcome = $updateExit
if ($updateExit -ne 0) {
    if (-not $ranUpdate)        { $outcome = $skipReason }
    elseif (-not (Test-Online)) { $outcome = 'offline' }
    elseif (Test-Metered)       { $outcome = 'metered' }
    elseif ($updateExit -eq 3)  { $outcome = 'outage' }
}

# Render the site once, after the retry loop. Skipped when no attempt ran
# (offline/metered all day): docs\ stays untouched and the commit gate below
# keeps the day commit-free, as before. A partially failed day still renders:
# `report --all` re-renders the failed cities too (from their last good
# snapshot, so every page still shows its snapshot's date). Rendering is
# deterministic -- the footer stamp is the snapshot's download time, not the
# clock -- so an unchanged page is byte-identical and the commit below
# touches only pages whose content moved. A render failure
# leaves the cities updated but the site stale, i.e. publish-failed.
$renderExit = 0
if ($ranUpdate) {
    Log "RENDER $(Get-Date -Format o)"
    Invoke-Logged "python run.py report --all"
    $renderExit = $LASTEXITCODE
    if ($renderExit -ne 0) { Log "RENDER-FAILED $(Get-Date -Format o) exit=$renderExit" }
}

# The vault's status page, regenerated from the catalog the update just wrote.
# Runs on every outcome, including offline/metered: it reads only the catalog
# and the vault on disk, so a day when nothing was pulled is exactly when the
# "no attempt" gaps are worth looking at. It is a local artifact under the vault
# root -- nothing here commits or publishes it -- and a render failure leaves
# $outcome alone, since a stale status page is not a failed update.
Invoke-Logged "python -m addressvault.cli report"
if ($LASTEXITCODE -ne 0) { Log "REPORT-FAILED $(Get-Date -Format o) exit=$LASTEXITCODE" }

# A crashed git process can leave a stale .lock behind, and any of them stalls
# the publish: index.lock fails the add (nothing staged, commit silently
# skipped), while a ref lock fails the commit or the push's ref update
# (observed 2026-08-05: refs\remotes\origin\main.lock left the day's docs staged
# and the site a day stale). So sweep every lock under .git, not just index.lock.
# An hour-old lock during a noon run is never a live one.
$gitDir = Join-Path $projectDir '.git'
foreach ($lock in @(Get-ChildItem $gitDir -Filter '*.lock' -Recurse -Force -File -ErrorAction SilentlyContinue)) {
    if (((Get-Date) - $lock.LastWriteTime).TotalMinutes -gt 60) {
        Log "STALE-LOCK $(Get-Date -Format o) removing $($lock.FullName.Substring($projectDir.Length + 1))"
        Remove-Item -Force $lock.FullName
    }
}

# The commit message says what the day published, so `git log --oneline` reads
# without --stat. Only report pages count: cards and city indexes move every
# day the update ran (their "checked" date), which is not news. New pages are
# the day's events; a modified or deleted page is a re-render (a flag verdict,
# a class or ignore-field change) and worth a look in the log.
# BEGIN Get-DailyMessage
function Get-DailyMessage([string[]]$nameStatus, [string[]]$down = @()) {
    $date = Get-Date -Format yyyy-MM-dd
    $new = [System.Collections.Generic.List[string]]::new()
    $rerendered = [System.Collections.Generic.List[string]]::new()
    $removed = 0
    foreach ($line in $nameStatus) {
        if ($line -match '^([AMD])\s+docs/([^/]+)/report-') {
            $kind, $city = $Matches[1], $Matches[2]
            if ($kind -eq 'A') { if (-not $new.Contains($city)) { $new.Add($city) } }
            elseif ($kind -eq 'M') { if (-not $rerendered.Contains($city)) { $rerendered.Add($city) } }
            else { $removed++ }
        }
    }
    $parts = @()
    if ($new.Count)        { $parts += "$($new.Count) new report$(if ($new.Count -ne 1) { 's' })" }
    if ($rerendered.Count) { $parts += "$($rerendered.Count) re-rendered" }
    if ($removed)          { $parts += "$removed removed" }
    if (-not $parts)       { $parts += 'no new reports' }
    $lines = @("daily update ${date}: $($parts -join ', ')")
    if ($new.Count)        { $lines += ''; $lines += "new: $($new -join ', ')" }
    if ($rerendered.Count) { if ($lines.Count -eq 1) { $lines += '' }; $lines += "re-rendered: $($rerendered -join ', ')" }
    # Known outages, so `git log` shows a source that has been down for weeks
    # even on a day the run itself counted as fine.
    $down = @($down | Where-Object { $_ })
    if ($down.Count) { if ($lines.Count -eq 1) { $lines += '' }; $lines += "down: $($down -join ', ')" }
    return $lines
}
# END Get-DailyMessage

# flags.toml rides along: report generation appends newly flagged events to it,
# and the append is only durable history once committed.
Invoke-Logged "git add docs flags.toml"
$publishExit = $LASTEXITCODE
if ($publishExit -eq 0) {
    git diff --cached --quiet
    if ($LASTEXITCODE -ne 0) {
        # The message goes through a file: Invoke-Logged runs under cmd, where a
        # multi-line quoted argument has no reliable form. logs\ is gitignored.
        $msgFile = "$logDir\commit-msg.txt"
        $downLines = @(python tools\source_alerts.py down 2>$null)
        Set-Content $msgFile (Get-DailyMessage @(git diff --cached --name-status --no-renames) $downLines)
        Invoke-Logged "git commit -F `"$msgFile`""
        $publishExit = $LASTEXITCODE
        # Nothing new to push if the commit never landed, and pushing anyway
        # reports "Everything up-to-date" -- a success that hides the failure.
        if ($publishExit -eq 0) {
            Invoke-Logged "git push"
            $publishExit = $LASTEXITCODE
        }
    }
}

# A failed render or add/commit/push leaves the site stale, but every step
# above is fire-and-forget, so the run used to exit 0 and look healthy
# (observed 2026-08-05). Report it -- but never over-write a real update
# failure or an offline/metered skip: those are the bigger news, and the first
# already exits nonzero.
if (($renderExit -ne 0 -or $publishExit -ne 0) -and ($outcome -eq 0 -or $outcome -eq 'outage')) { $outcome = 'publish-failed' }

# The cities behind an exit 1, from the last "update failed for:" line run.py
# printed. Empty when there is none, e.g. when run.py crashed.
# BEGIN Get-FailedCities
function Get-FailedCities([string[]]$lines) {
    $last = $lines -match '^update failed for: ' | Select-Object -Last 1
    if (-not $last) { return '' }
    return $last -replace '^update failed for: ' -replace ' \(import refused.*$' -replace ',\s+', ','
}
# END Get-FailedCities

# Final log line marks the run as over for progress.ps1. It names the failed
# cities because it is all the morning brief sees of a failed run.
$endLine = "END $(Get-Date -Format o) exit=$outcome attempts=$attempt"
if ($outcome -eq 1) {
    $failedCities = Get-FailedCities @(Get-Content $logFile)
    if ($failedCities) { $endLine += " failed=$failedCities" }
}
Log $endLine

# One summary row per run; survives update.log being overwritten next run.
$runsCsv = "$projectDir\logs\runs.csv"
$row = [pscustomobject]@{
    started  = $runStart.ToString('o')
    finished = (Get-Date).ToString('o')
    attempts = $attempt
    exit     = $outcome
}
if (Test-Path $runsCsv) { $row | Export-Csv $runsCsv -NoTypeInformation -Append }
else                    { $row | Export-Csv $runsCsv -NoTypeInformation }

# Offline/metered exits 0: nothing is wrong with the pipeline, there was just
# no (usable) network.
if ($outcome -in 'offline', 'metered') { exit 0 }
# Only known outages failed: nothing new broke, so Task Scheduler sees success.
# runs.csv keeps 'outage' and tools/source_alerts.py carries the alert.
if ($outcome -eq 'outage') { exit 0 }
# The cities updated but the site did not: $updateExit is 0 here, so this needs
# its own nonzero exit to reach Task Scheduler as a failure.
if ($outcome -eq 'publish-failed') { exit 1 }
exit $updateExit
