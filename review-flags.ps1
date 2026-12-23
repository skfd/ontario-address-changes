# Flag review, daily 07:00 and 17:00: mirror the open flag queue to GitHub
# issues, file what the operator answered there, let headless Claude triage
# the rest, then re-render, push and close what is settled. Called by the
# kk-ontario-flags scheduled task; safe to run by hand.
#
#   mark     label issues where the owner asked something that is no command
#   open     one issue per open flag-day (ledger or vault) that has none
#   apply    the operator's business / vault / hold answers, filed directly
#   standing open days a standing ruling covers, filed if the checks pass
#   auto     business filed by the tool itself on three classes of day
#            (tools/auto_business.py), when every check passes
#   claude  technical/bug answers that need a config rule, and days nobody
#            has looked at -- the review-flags skill, in print mode
#   publish  render filed cities, commit flags.toml + datasets + docs, push,
#            reply on each issue with the commit, close it
#   answer   the owner's questions, each by a read-only headless run
#
# Skipped whole (exit 0, SKIP line) when offline, when the noon update or the
# article task is mid-run (both commit from this tree), or when a previous
# pass of this script has not finished. Outcomes (END line + runs CSV):
# done, nothing, offline, busy, failed.

param([switch]$NoClaude)

$projectDir = $PSScriptRoot
Set-Location $projectDir
$env:PYTHONUNBUFFERED = '1'
$env:PYTHONIOENCODING = 'utf-8'

$logDir  = "$projectDir\logs"
$logFile = "$logDir\flags-review.log"
$runsCsv = "$logDir\flags-review-runs.csv"
if (-not (Test-Path $logDir)) { New-Item -ItemType Directory -Path $logDir | Out-Null }

$claude = "$env:USERPROFILE\.local\bin\claude.exe"
# This repo's files, the store, gh through tools/flag_issues.py, and the web
# for a proposal that wants a municipal news page. Print mode denies the rest.
$claudeTools = 'Skill,Bash,Read,Write,Edit,Grep,Glob,WebSearch,WebFetch'

function Log([string]$msg) {
    Add-Content $logFile $msg
    Write-Host $msg
}

function Invoke-Logged([string]$commandLine) {
    cmd /c "$commandLine 2>&1" | ForEach-Object { Add-Content $logFile $_; Write-Host $_ }
}

# BEGIN Invoke-WithTimeout
# Run $exe with stdin from $inFile, stdout/stderr to "$outBase.out.txt" and
# "$outBase.err.txt". Returns the exit code, or -1 when it was still running
# after $seconds and was killed with its whole process tree (Stop-Process
# would leave claude's children behind). Prints nothing itself.
function Invoke-WithTimeout([string]$exe, [string[]]$argList, [string]$inFile, [string]$outBase, [int]$seconds) {
    $sp = @{
        FilePath               = $exe
        ArgumentList           = $argList
        RedirectStandardOutput = "$outBase.out.txt"
        RedirectStandardError  = "$outBase.err.txt"
        WorkingDirectory       = (Get-Location).Path  # the brief is named by relative path
        NoNewWindow            = $true
        PassThru               = $true
    }
    if ($inFile) { $sp.RedirectStandardInput = $inFile }
    $p = Start-Process @sp
    $null = $p.Handle  # without it, ExitCode reads empty once the process is gone
    if ($p.WaitForExit($seconds * 1000)) {
        $p.WaitForExit()
        return $p.ExitCode
    }
    & taskkill.exe /PID $p.Id /T /F 2>&1 | Out-Null
    $null = $p.WaitForExit(10000)
    return -1
}
# END Invoke-WithTimeout

function Test-Online {
    foreach ($ip in '1.1.1.1', '8.8.8.8', '9.9.9.9') {
        $tcp = [System.Net.Sockets.TcpClient]::new()
        try {
            if ($tcp.ConnectAsync($ip, 443).Wait(4000) -and $tcp.Connected) { return $true }
        } catch {} finally { $tcp.Dispose() }
    }
    return $false
}

# A log whose last START has no END after it is a run still going (or one
# killed by its time limit, which looks the same and is just as unsafe to
# commit over -- it clears on that task's next run).
function Test-Unfinished([string]$log, [int]$staleHours) {
    if (-not (Test-Path $log)) { return $false }
    $lines = Get-Content $log
    $start = ($lines | Select-String -Pattern '^START ' | Select-Object -Last 1)
    $end   = ($lines | Select-String -Pattern '^END '   | Select-Object -Last 1)
    if (-not $start) { return $false }
    if ($end -and $end.LineNumber -gt $start.LineNumber) { return $false }
    # Killed runs never write END; past the task's own time limit, it is over.
    $stamp = ($start.Line -split ' ')[1]
    try { $t = [datetime]::Parse($stamp) } catch { return $true }
    return ((Get-Date) - $t).TotalHours -lt $staleHours
}

$runStart = Get-Date
function Finish([string]$phase, [string]$outcome, [int]$exitCode) {
    Log "END $(Get-Date -Format o) phase=$phase outcome=$outcome"
    $row = [pscustomobject]@{
        started  = $runStart.ToString('o')
        finished = (Get-Date).ToString('o')
        phase    = $phase
        outcome  = $outcome
    }
    if (Test-Path $runsCsv) { $row | Export-Csv $runsCsv -NoTypeInformation -Append }
    else                    { $row | Export-Csv $runsCsv -NoTypeInformation }
    exit $exitCode
}

# The previous pass of this script is the first thing to check -- before we
# overwrite its log.
if (Test-Unfinished $logFile 1) {
    Add-Content $logFile "SKIP $(Get-Date -Format o) previous pass unfinished"
    exit 0
}
Set-Content $logFile "START $(Get-Date -Format o)"
Write-Host "START $(Get-Date -Format o)"

if (Test-Unfinished "$logDir\update.log" 3)  { Log "BUSY update";  Finish 'check' 'busy' 0 }
if (Test-Unfinished "$logDir\article.log" 5) { Log "BUSY article"; Finish 'check' 'busy' 0 }
if (-not (Test-Online)) { Log "OFFLINE"; Finish 'check' 'offline' 0 }

# The daily run pushes from this same tree, so there is nothing to pull. A
# stale git lock would stall publish the way it stalled the 08-05 daily run;
# sweep the hour-old ones, as daily-update.ps1 does.
$gitDir = Join-Path $projectDir '.git'
foreach ($lock in @(Get-ChildItem $gitDir -Filter '*.lock' -Recurse -Force -File -ErrorAction SilentlyContinue)) {
    if (((Get-Date) - $lock.LastWriteTime).TotalMinutes -gt 60) {
        Log "STALE-LOCK removing $($lock.FullName.Substring($projectDir.Length + 1))"
        Remove-Item -Force $lock.FullName
    }
}

# Writes to GitHub go out under the bot account when its token is set (a
# user env var; see README, Flags), so the owner gets notified. Python reads
# it and hands it to gh per write; this line only records which it was.
Log "GH-WRITES $(if ("$env:FLAG_BOT_GH_TOKEN".Trim()) { 'bot' } else { 'owner' })"

# The owner's questions (comments that are no command word) are labelled before
# anything else can comment on those issues: a later bot reply would make them
# look answered. The answers are written after publish. Not fatal: an unmarked
# question is seen again next pass.
Log "QUESTIONS $(Get-Date -Format o)"
Invoke-Logged "python tools\issue_questions.py mark"
if ($LASTEXITCODE -ne 0) { Log "FAILED questions exit=$LASTEXITCODE (continuing)" }

Log "OPEN $(Get-Date -Format o)"
Invoke-Logged "python tools\flag_issues.py open"
if ($LASTEXITCODE -ne 0) { Log "FAILED open exit=$LASTEXITCODE"; Finish 'open' 'failed' 1 }

# Sources down for days, or frozen for months, as their own issues -- opened
# once, closed when the source recovers. Hourly so a recovery closes the same
# afternoon. Not fatal: a failed alert pass must not hold up the flag queue.
Log "ALERTS $(Get-Date -Format o)"
Invoke-Logged "python tools\source_alerts.py sync"
if ($LASTEXITCODE -ne 0) { Log "FAILED alerts exit=$LASTEXITCODE (continuing)" }

# The owner's discover / hold / go on those issues: labelled and replied to
# now, so each comment is consumed in the pass that read it. A discover is
# only queued here (label discovering); the runs happen after publish.
Log "ALERT-ACK $(Get-Date -Format o)"
Invoke-Logged "python tools\source_alerts.py ack"
if ($LASTEXITCODE -ne 0) { Log "FAILED alert-ack exit=$LASTEXITCODE (continuing)" }

Log "APPLY $(Get-Date -Format o)"
Invoke-Logged "python tools\flag_issues.py apply"
if ($LASTEXITCODE -ne 0) { Log "FAILED apply exit=$LASTEXITCODE"; Finish 'apply' 'failed' 1 }

# The owner's standing rulings (standing.toml) file the open days they cover
# when every safety check passes; a day that fails one gets a reply and stays
# in the inbox below. Before Claude, so it does not triage what a ruling
# files. Not fatal: a failed pass leaves those days to ordinary triage.
Log "STANDING $(Get-Date -Format o)"
Invoke-Logged "python tools\flag_issues.py standing"
if ($LASTEXITCODE -ne 0) { Log "FAILED standing exit=$LASTEXITCODE (continuing)" }

# The owner's 2026-12-04 decision: point corrections, units listed and
# subdivision adds are filed business by the tool itself when every
# deterministic check passes (publish now, undo after). A near miss (the day
# has a class's shape but fails a check) gets one reply; every day it does not
# file stays in the inbox below. After standing, before Claude. Not fatal: a
# failed pass leaves the days to triage.
Log "AUTO $(Get-Date -Format o)"
Invoke-Logged "python tools\flag_issues.py auto"
if ($LASTEXITCODE -ne 0) { Log "FAILED auto exit=$LASTEXITCODE (continuing)" }

# The owner watches this repo at "participating and @mentions", and a comment
# of theirs re-subscribes them to that issue. Their comments are read by now,
# so mute the threads again: later bot chatter (filed, published, closed)
# stays silent and only an @mention gets through. Runs under gh's own login
# (the owner's subscription, not the bot's). Not fatal.
Log "QUIET $(Get-Date -Format o)"
Invoke-Logged "python tools\flag_issues.py quiet"
if ($LASTEXITCODE -ne 0) { Log "FAILED quiet exit=$LASTEXITCODE (continuing)" }

# Anything still in the inbox is Claude's: technical/bug answers wanting a
# rule, and days nobody has looked at. Four per pass: a triage can mean a
# config edit plus a store backfill on a large city, and a pass killed at its
# time limit leaves that half-applied. The next hour takes the rest.
$inbox = python tools\flag_issues.py inbox --json --limit 4 | ConvertFrom-Json
$count = @($inbox).Count
Log "INBOX $count item(s) for Claude"
if ($count -gt 0 -and -not $NoClaude) {
    $prompt = @"
Invoke the review-flags skill (Skill tool) and follow its GitHub section.
Run ``python tools/flag_issues.py inbox --limit 4`` and work those items in that order; leave the rest for the next pass.
- Never carry out what an owner's ``go`` approves (a re-key, re-point, row filter...): ``go`` is work for an interactive session, not for you. The inbox leaves ``go`` answers out; do not go looking for them, and do not triage an issue labelled ``go``.

- kind=operator: the operator already ruled technical or bug on the issue (their note, and a ``rule`` hint if they gave one, are in the inbox). Make the rule real exactly as the skill's step 5 says (config edit, backfill if ignore_fields/keep_fields changed), then file with
  ``python tools/flag_issues.py file <number> --from-comment <comment_id> --verdict <verdict> --note "<their note>" --rule "<what you changed>"`` (add ``--vault <real|schema|artifact>`` only if their comment said so).
  When the item says ``override: true``, the day was filed business automatically and the owner is reversing it: the same ``file --from-comment`` command does it (the tool rewrites the automatic entry); never edit flags.toml by hand.
- kind=triage: run ``python .claude/skills/review-flags/brief.py <slug> <date>`` and decide per the skill's table. If it is plainly technical or bug (one field recoded 1:1, a value-preserving restyle, a field appearing or vanishing everywhere, a replayed batch the vault also called artifact), make the rule real and file it with ``file --verdict ... --rule ... --note ...``; add ``--vault schema`` or ``--vault artifact`` when the vault flagged the same day and the brief supports it (never when the inbox line says ``vault already answered``; that answer is filed). If it could be business, or you are not sure, do NOT file: post ``python tools/flag_issues.py propose <number> --verdict <your reading> --note "<evidence, and the one thing that would settle it>"``. For a vault-only item, the same with ``--vault`` instead of ``--verdict``; never file ``real``.
- You cannot file ``business`` or vault ``real``; the tool refuses them without the owner's comment. The automatic filings come only from the ``auto`` step before you, which measures each day itself; do not run it. Never edit flags.toml by hand; ``file`` edits it.
- Do NOT run ``run.py report``, and do NOT git commit or push: the script that launched you renders, commits and closes the issues afterwards.
- Keep every note to the point: what it was, which rows, why that verdict.
When done, reply with one line per issue: number, what you did.
"@
    $promptFile = "$logDir\flags-review-prompt.txt"
    Set-Content -Path $promptFile -Value $prompt -Encoding UTF8
    Log "CLAUDE $(Get-Date -Format o)"
    Invoke-Logged "type `"$promptFile`" | `"$claude`" -p --no-session-persistence --permission-mode dontAsk --allowedTools $claudeTools"
    if ($LASTEXITCODE -ne 0) { Log "CLAUDE-FAILED exit=$LASTEXITCODE" }
}

Log "PUBLISH $(Get-Date -Format o)"
Invoke-Logged "python tools\flag_issues.py publish"
if ($LASTEXITCODE -ne 0) { Log "FAILED publish exit=$LASTEXITCODE"; Finish 'publish' 'failed' 1 }

# The owner's questions, labelled by QUESTIONS above: one headless read-only
# run each, three per pass, 10 minutes at most, the answer posted on the issue.
# After publish, so a slow answer cannot hold up filing; before discoveries,
# which share the same 45-minute budget and can wait. A run that writes no
# answer says so on the issue. Never fatal, and nothing before 07:00.
if (-not $NoClaude -and (Get-Date).Hour -ge 7) {
    $asked = @()
    try {
        $askedJson = python tools\issue_questions.py queue --json --limit 3 | Out-String
        if ($LASTEXITCODE -ne 0) { throw "exit $LASTEXITCODE" }
        # Assigned first, as for the discover queue below.
        $parsed = $askedJson | ConvertFrom-Json
        $asked = @($parsed)
    } catch { Log "FAILED question-queue: $_ (continuing)" }
    Log "QUESTION-QUEUE $($asked.Count) item(s)"
    $answerTools = 'Read,Grep,Glob,Bash,WebFetch,WebSearch,Write'
    foreach ($q in $asked) {
        $elapsed = ((Get-Date) - $runStart).TotalMinutes
        $minutes = [Math]::Min(10, [int][Math]::Floor(45 - $elapsed))
        if ($minutes -lt 4) {
            Log "ANSWER-DEFERRED #$($q.number): $([int]$elapsed) min into the pass"
            break
        }
        $answer = "$logDir\answer-$($q.number).md"
        Remove-Item $answer -ErrorAction SilentlyContinue  # a dead run must not post the last answer
        $prompt = @"
Read .claude/skills/review-flags/answer-question.md and follow it exactly. It is read-only: the only file you may write is the answer.
Its values: <number> = $($q.number), <output> = $answer
"@
        $promptFile = "$logDir\answer-prompt.txt"
        Set-Content -Path $promptFile -Value $prompt -Encoding UTF8
        Log "ANSWER $(Get-Date -Format o) #$($q.number) (limit $minutes min)"
        try {
            $code = Invoke-WithTimeout $claude @('-p', '--no-session-persistence', '--permission-mode', 'dontAsk', '--allowedTools', $answerTools) `
                $promptFile "$logDir\answer-$($q.number)" ($minutes * 60)
            foreach ($f in "$logDir\answer-$($q.number).out.txt", "$logDir\answer-$($q.number).err.txt") {
                if (Test-Path $f) { Get-Content $f | ForEach-Object { Add-Content $logFile $_; Write-Host $_ } }
            }
            if ((Test-Path $answer) -and ((Get-Item $answer).Length -gt 0)) {
                Invoke-Logged "python tools\issue_questions.py post $($q.number) `"$answer`""
            } else {
                $why = "the run ended (exit $code) without writing an answer"
                if ($code -eq -1) { $why = "the run hit its $minutes-minute limit" }
                Log "ANSWER-FAILED #$($q.number): $why"
                Invoke-Logged "python tools\issue_questions.py post $($q.number) --failed `"$why`""
            }
            if ($LASTEXITCODE -ne 0) { Log "FAILED post-answer #$($q.number) exit=$LASTEXITCODE (continuing)" }
        } catch { Log "ANSWER-FAILED #$($q.number): $_ (continuing)" }
    }
}

# Discoveries the owner asked for with `discover` on a source-alert issue
# (queued by ALERT-ACK above): headless and read-only, two per pass, the
# report posted on the issue. Last, so a run killed at the task's 50-minute
# limit cannot hold up filing or publishing; each run is capped at 15 minutes
# and none starts with less than 5 left of a 45-minute budget (one took 5-9
# minutes interactively). The deferred ones stay queued for the next pass. A
# run that ends without a report says so on the issue and is unqueued, so a
# city that always times out does not eat every pass. Never fatal. Nothing
# before 07:00 (a catch-up pass at night must not ping), as for the alerts.
if (-not $NoClaude -and (Get-Date).Hour -ge 7) {
    $queue = @()
    try {
        $queueJson = python tools\source_alerts.py discover-queue --json --limit 2 | Out-String
        if ($LASTEXITCODE -ne 0) { throw "exit $LASTEXITCODE" }
        # Assigned first: Windows PowerShell's ConvertFrom-Json emits a JSON
        # array as one object, so @(... | ConvertFrom-Json) would nest it.
        $parsed = $queueJson | ConvertFrom-Json
        $queue = @($parsed)
    } catch { Log "FAILED discover-queue: $_ (continuing)" }
    Log "DISCOVER-QUEUE $($queue.Count) item(s)"
    $discoverTools = 'Read,Grep,Glob,Bash,WebFetch,WebSearch,Write'
    foreach ($q in $queue) {
        $elapsed = ((Get-Date) - $runStart).TotalMinutes
        $minutes = [Math]::Min(15, [int][Math]::Floor(45 - $elapsed))
        if ($minutes -lt 5) {
            Log "DISCOVER-DEFERRED #$($q.number) $($q.slug): $([int]$elapsed) min into the pass"
            break
        }
        $slug = $q.slug
        $report = "$logDir\discover-$slug.md"
        Remove-Item $report -ErrorAction SilentlyContinue  # a dead run must not post the last report
        $note = if ($q.note) { "The owner's note on the issue: $($q.note)" } else { "The owner left no note." }
        $prompt = @"
Read .claude/skills/data-integrity/discover-source.md and follow it exactly. It is read-only: the only file you may write is the report.
Its values: <slug> = $slug, <number> = $($q.number), <kind> = $($q.kind), <output> = $report
$note
"@
        $promptFile = "$logDir\discover-prompt.txt"
        Set-Content -Path $promptFile -Value $prompt -Encoding UTF8
        Log "DISCOVER $(Get-Date -Format o) #$($q.number) $slug (limit $minutes min)"
        try {
            $code = Invoke-WithTimeout $claude @('-p', '--no-session-persistence', '--permission-mode', 'dontAsk', '--allowedTools', $discoverTools) `
                $promptFile "$logDir\discover-$slug" ($minutes * 60)
            foreach ($f in "$logDir\discover-$slug.out.txt", "$logDir\discover-$slug.err.txt") {
                if (Test-Path $f) { Get-Content $f | ForEach-Object { Add-Content $logFile $_; Write-Host $_ } }
            }
            $haveReport = (Test-Path $report) -and ((Get-Item $report).Length -gt 0)
            if ($haveReport) {
                if ($code -ne 0) { Log "DISCOVER-PARTIAL #$($q.number) exit=$code (posting what it wrote)" }
                Invoke-Logged "python tools\source_alerts.py post-discovery $($q.number) `"$report`""
            } else {
                $why = "the run ended (exit $code) without writing a report"
                if ($code -eq -1) { $why = "the run hit its $minutes-minute limit before writing a report" }
                Log "DISCOVER-FAILED #$($q.number) $slug`: $why"
                Invoke-Logged "python tools\source_alerts.py post-discovery $($q.number) --failed `"$why`""
            }
            if ($LASTEXITCODE -ne 0) { Log "FAILED post-discovery #$($q.number) exit=$LASTEXITCODE (continuing)" }
        } catch { Log "DISCOVER-FAILED #$($q.number) $slug`: $_ (continuing)" }
    }
}

Finish 'publish' 'done' 0
