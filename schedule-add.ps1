# Registers the scheduled tasks (see each block below for the rest):
#   kk-ontario-update   daily 12:00  daily-update.ps1 (parallel update of all
#                       datasets, then commit + push docs). New cities in
#                       datasets\*.toml are picked up automatically.
#   kk-ontario-article  daily 15:00  monthly-article.ps1 (from the 3rd of each
#                       month, write the monthly newsletter pieces due across
#                       every publishable city: quiet months from a fixed shape,
#                       the rest with headless Claude up to a daily cap; render,
#                       commit + push after each city). Exits at once before the
#                       3rd; 15:00 keeps it clear of the noon run's git.

$projectDir = $PSScriptRoot
$taskName   = "kk-ontario-update"
$runAt      = Get-Date "12:00"
$logFile    = "$projectDir\logs\update.log"

# No output redirection here: daily-update.ps1 writes its own log, so manual
# reruns are tracked by progress.ps1 the same way as scheduled ones.
$action = New-ScheduledTaskAction `
    -Execute "powershell.exe" `
    -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$projectDir\daily-update.ps1`""

$trigger = New-ScheduledTaskTrigger -Daily -At $runAt

# RestartCount does NOT fire on a nonzero exit code (only on launch failures) --
# observed 2026-07-16, when an all-cities failure never retried. daily-update.ps1
# retries failed runs itself; RestartCount stays only to cover launch failures.
# 3 h is a backstop: daily-update.ps1 budgets its own retries to finish inside
# ~2 h (a killed run leaves no END line and no commit, 2026-09-08), and the
# 15:00 article task waits up to 90 min for a live update anyway.
$settings = New-ScheduledTaskSettingsSet `
    -ExecutionTimeLimit (New-TimeSpan -Hours 3) `
    -StartWhenAvailable `
    -RestartCount 3 `
    -RestartInterval (New-TimeSpan -Minutes 30)

Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Settings $settings -Force | Out-Null

Write-Host ("Registered {0}: daily {1:HH:mm} via daily-update.ps1, log: {2}" -f $taskName, $runAt, $logFile)
Write-Host "Retry: daily-update.ps1 itself reruns up to 3 attempts, 15 min apart, on failure."

# The article writer. Long limit: each researched article is a headless Claude
# run with web research, 40-60 min, and a day's run writes several before its
# own budget stops it. No RestartCount: a failed or deferred city is retried by
# the next day's run, which resumes from whatever is missing.
$articleTask  = "kk-ontario-article"
$articleAt    = Get-Date "15:00"
$articleLog   = "$projectDir\logs\article.log"

$articleAction = New-ScheduledTaskAction `
    -Execute "powershell.exe" `
    -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$projectDir\monthly-article.ps1`""

$articleTrigger = New-ScheduledTaskTrigger -Daily -At $articleAt

$articleSettings = New-ScheduledTaskSettingsSet `
    -ExecutionTimeLimit (New-TimeSpan -Hours 4) `
    -StartWhenAvailable

Register-ScheduledTask -TaskName $articleTask -Action $articleAction -Trigger $articleTrigger -Settings $articleSettings -Force | Out-Null

Write-Host ("Registered {0}: daily {1:HH:mm} via monthly-article.ps1 (acts from the 3rd), log: {2}" -f $articleTask, $articleAt, $articleLog)

# The flag review, twice a day: 07:00 files what the operator answered on the
# issues the evening before, 17:00 opens the day's new flags before the operator
# is home. It ran hourly 18:00-22:00 until 2026-12-02 and moved so the evenings
# stay quiet. A pass that lands on the noon update or the article task skips
# itself (both commit from this tree). Short limit: a pass is a few gh calls
# plus, at most, one headless Claude triage.
$flagsTask = "kk-ontario-flags"
$flagsTimes = '07:00', '17:00'
$flagsLog  = "$projectDir\logs\flags-review.log"

$flagsAction = New-ScheduledTaskAction `
    -Execute "powershell.exe" `
    -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$projectDir\review-flags.ps1`""

# StartBoundary without an offset: -At alone pins today's UTC offset, and this
# task ran an hour early all winter that way.
$flagsTrigger = foreach ($at in $flagsTimes) {
    $t = New-ScheduledTaskTrigger -Daily -At $at
    $t.StartBoundary = (Get-Date $at).ToString('yyyy-MM-ddTHH:mm:ss')
    $t
}

$flagsSettings = New-ScheduledTaskSettingsSet `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 50) `
    -StartWhenAvailable

Register-ScheduledTask -TaskName $flagsTask -Action $flagsAction -Trigger $flagsTrigger -Settings $flagsSettings -Force | Out-Null

Write-Host ("Registered {0}: daily {1} via review-flags.ps1, log: {2}" -f $flagsTask, ($flagsTimes -join ' and '), $flagsLog)

# The off-machine backup: vault restic repo + catalog + stores to a restic repo
# in a private Cloudflare R2 bucket (sc-open-quests's account and token). 14:20
# sits after the noon run's retry budget (~2 h), and backup-offsite.ps1 waits
# for it anyway if it is still going. Skipped until the token file exists (see
# the header of backup-offsite.ps1), so a fresh machine does not fail every day.
$backupTask   = "kk-ontario-backup"
$backupAt     = Get-Date "14:20"
$backupLog    = "$projectDir\logs\backup.log"
$backupScript = "$projectDir\backup-offsite.ps1"
$backupDests  = @(& powershell -NoProfile -ExecutionPolicy Bypass -File $backupScript -ListDestinations)

if ($backupDests) {
    $backupAction = New-ScheduledTaskAction `
        -Execute "powershell.exe" `
        -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$backupScript`""

    $backupTrigger = New-ScheduledTaskTrigger -Daily -At $backupAt

    # Long limit: a day's delta is small, but a laptop off for a week, or a
    # Sunday check of the repo, can take a while over home upload speeds.
    $backupSettings = New-ScheduledTaskSettingsSet `
        -ExecutionTimeLimit (New-TimeSpan -Hours 6) `
        -StartWhenAvailable

    Register-ScheduledTask -TaskName $backupTask -Action $backupAction -Trigger $backupTrigger -Settings $backupSettings -Force | Out-Null

    $names = ($backupDests | ForEach-Object { ($_ -split "`t")[0] }) -join ', '
    Write-Host ("Registered {0}: daily {1:HH:mm} via backup-offsite.ps1 to {2}, log: {3}" -f $backupTask, $backupAt, $names, $backupLog)
} else {
    Write-Host "Skipped $backupTask`: no backup destination configured yet (see backup-offsite.ps1 header)."
}

# The monthly discussion: an interactive session opened on the last Sunday of
# the month at 18:30 (owner's evening window), already working on
# .claude\monthly-discussion.md - file answers, work `go` approvals, reply on
# the open issues, write discussions\<yyyy-mm>.md - then waiting for the owner,
# reachable from the phone. A daily trigger, because Task Scheduler's "last
# Sunday" monthly trigger has no cmdlet; the script exits at once on other
# days and opens at most one session a month.
$discussTask = "kk-ontario-discussion"
$discussAt   = '18:30'
$discussLog  = "$projectDir\logs\discussion.log"

$discussAction = New-ScheduledTaskAction `
    -Execute "powershell.exe" `
    -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$projectDir\monthly-discussion.ps1`""

$discussTrigger = New-ScheduledTaskTrigger -Daily -At $discussAt
$discussTrigger.StartBoundary = (Get-Date $discussAt).ToString('yyyy-MM-ddTHH:mm:ss')

# Short limit: the script only launches the session (SessionCli returns once it
# registers); the session itself runs in its own terminal, outside the task.
$discussSettings = New-ScheduledTaskSettingsSet `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 10) `
    -StartWhenAvailable

Register-ScheduledTask -TaskName $discussTask -Action $discussAction -Trigger $discussTrigger -Settings $discussSettings -Force | Out-Null

Write-Host ("Registered {0}: daily {1} via monthly-discussion.ps1 (acts on the last Sunday), log: {2}" -f $discussTask, $discussAt, $discussLog)
