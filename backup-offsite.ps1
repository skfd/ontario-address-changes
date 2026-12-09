# Off-machine backup to a private Cloudflare R2 bucket, the same account and
# token as sc-open-quests's archive backup. The bucket holds one restic repo
# that gets the vault's restic archive copied in, plus the state the archive
# does not hold (catalog.db, hot geojson files, data\*.db stores; not data\nar,
# which is rebuilt from the NAR zips). Called by
# the kk-ontario-backup scheduled task after the noon run; safe to run by hand.
#
# Why a restic repo and not sc-open-quests's rclone copy of files: the stores
# are SQLite files the daily run rewrites, and a file copy keeping each old
# version would put GBs a day into the bucket. restic packs never change once
# written, so `restic copy` and `restic backup` only upload what is new.
#
# The token: CLOUDFLARE_API_TOKEN and CLOUDFLARE_ACCOUNT_ID in
# ~/.config/sc-open-quests/cloudflare.env (override: $env:ONTARIO_CLOUDFLARE_ENV).
# R2's S3 keys come from the token as sc-open-quests's rclone_env() makes them:
# key id = the token's id, secret = sha256 of the token. They are set only
# inside this process.
#
# Cost and the spend breaker: R2 bills $0.015 per GB-month past 10 GB free per
# account (sc-open-quests's tools/spend_breaker.py, prices read 2026-11-19),
# so ~26 GB growing ~5 GB a month is cents to about a dollar a month. That
# breaker watches the whole account and trips at $40; while its latch
# (~/.config/sc-open-quests/spend-breaker.json) is set, this script writes
# nothing to R2 and records 'spend-latched'.
#
# The password: .address-cache\restic.pass, the same as the local repo. That
# file is deliberately NOT backed up -- keep it in the password manager, or
# neither copy can be opened.
#
# Setup, once:
#   .\backup-offsite.ps1 -Init     makes the bucket and the repo, with the local
#                                  repo's chunker params so dedup carries over
#   first run by hand, detached (~26 GB up, hours on home upload):
#     Start-Process powershell -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File','backup-offsite.ps1'
#   schedule-add.ps1 then registers kk-ontario-backup (daily 14:20).
#
# Check:  .\backup-offsite.ps1 -Check   restic check, and the vault snapshot
#         count in R2 against the local repo's; changes nothing.
#
# Restore drill (after `.\backup-offsite.ps1 -Env` prints the variables to set):
#   restic snapshots
#   restic dump latest --tag slug=<slug>,date=<date> /<slug>-<date>.geojson   (a vault pull)
#   restic restore latest --tag kind=state --target <dir>                     (catalog + stores)

param(
    [string]$VaultDir = $(if ($env:ADDRESSVAULT_DIR) { $env:ADDRESSVAULT_DIR } else { 'C:\Users\kk\Code\.address-cache' }),
    [string]$DataDir  = "$PSScriptRoot\data",
    # Override the destination: "name=repo" (tests against a local stand-in,
    # one-off runs). Skips the token, the bucket and the spend latch.
    [string]$Repos,
    [int]$WaitMinutes = 150,
    [switch]$ListDestinations,
    [switch]$Init,
    [switch]$Check,
    [switch]$Env
)

$projectDir = $PSScriptRoot
$logDir     = "$projectDir\logs"
$logFile    = "$logDir\backup.log"
$csvFile    = "$logDir\backup.csv"
if (-not (Test-Path $logDir)) { New-Item -ItemType Directory -Path $logDir | Out-Null }

$localRepo = "$VaultDir\restic"
$passFile  = "$VaultDir\restic.pass"
$env:RESTIC_PASSWORD_FILE = $passFile
# Keep restic's own env override (used by the vault) from redirecting -r.
$env:RESTIC_REPOSITORY = $null

$cfEnvFile = if ($env:ONTARIO_CLOUDFLARE_ENV) { $env:ONTARIO_CLOUDFLARE_ENV } else { Join-Path $HOME '.config\sc-open-quests\cloudflare.env' }
$latchFile = if ($env:SC_OPEN_QUESTS_SPEND_LATCH) { $env:SC_OPEN_QUESTS_SPEND_LATCH } else { Join-Path $HOME '.config\sc-open-quests\spend-breaker.json' }
$bucket    = 'ontario-address-changes-backup'
$prefix    = 'address-vault'
# Never one of sc-open-quests's buckets: its site bucket is pruned daily.
if ($bucket -like 'sc-open-quests*') { throw "refusing bucket $bucket" }

# The destination, without touching the network (schedule-add.ps1 calls
# -ListDestinations). Empty until the token file exists.
function Get-Destinations {
    if ($Repos) {
        return @($Repos -split ';' | Where-Object { $_ } | ForEach-Object {
            $name, $repo = $_ -split '=', 2
            [pscustomobject]@{ Name = $name; Repo = $repo; R2 = $false }
        })
    }
    $cf = Read-CfEnv
    if (-not $cf) { return @() }
    $repo = "s3:https://$($cf.CLOUDFLARE_ACCOUNT_ID).r2.cloudflarestorage.com/$bucket/$prefix"
    return @([pscustomobject]@{ Name = 'r2'; Repo = $repo; R2 = $true })
}

function Read-CfEnv {
    if (-not (Test-Path $cfEnvFile)) { return $null }
    $cf = @{}
    foreach ($line in Get-Content $cfEnvFile) {
        $line = $line.Trim()
        if ($line -and -not $line.StartsWith('#') -and $line.Contains('=')) {
            $k, $v = $line -split '=', 2
            $cf[$k.Trim()] = $v.Trim()
        }
    }
    if (-not $cf.CLOUDFLARE_API_TOKEN -or -not $cf.CLOUDFLARE_ACCOUNT_ID) { return $null }
    return $cf
}

# R2's S3 keys from the API token, into this process only. Throws when the
# token is not active or Cloudflare cannot be reached.
function Set-R2Keys {
    $cf = Read-CfEnv
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    $headers = @{ Authorization = "Bearer $($cf.CLOUDFLARE_API_TOKEN)" }
    $v = Invoke-RestMethod -Uri 'https://api.cloudflare.com/client/v4/user/tokens/verify' -Headers $headers -TimeoutSec 30
    if (-not $v.success -or $v.result.status -ne 'active') { throw "Cloudflare token not active" }
    $sha = [System.Security.Cryptography.SHA256]::Create()
    $hash = $sha.ComputeHash([System.Text.Encoding]::UTF8.GetBytes($cf.CLOUDFLARE_API_TOKEN))
    $env:AWS_ACCESS_KEY_ID     = $v.result.id
    $env:AWS_SECRET_ACCESS_KEY = -join ($hash | ForEach-Object { $_.ToString('x2') })
    $env:AWS_DEFAULT_REGION    = 'auto'
    return $cf
}

# Makes the bucket if the account lacks it, as sc-open-quests's ensure_bucket.
function New-R2Bucket($cf) {
    $base = "https://api.cloudflare.com/client/v4/accounts/$($cf.CLOUDFLARE_ACCOUNT_ID)/r2/buckets"
    $headers = @{ Authorization = "Bearer $($cf.CLOUDFLARE_API_TOKEN)" }
    try {
        Invoke-RestMethod -Uri "$base/$bucket" -Headers $headers -TimeoutSec 30 | Out-Null
        Write-Host "bucket ${bucket}: already there"
        return
    } catch {
        if ($_.Exception.Response.StatusCode.value__ -ne 404) { throw }
    }
    $body = @{ name = $bucket; locationHint = 'enam' } | ConvertTo-Json
    $r = Invoke-RestMethod -Uri $base -Method Post -Headers $headers -ContentType 'application/json' -Body $body -TimeoutSec 30
    if (-not $r.success) { throw "making bucket $bucket did not succeed" }
    Write-Host "bucket ${bucket}: made"
}

function Log([string]$msg) {
    Add-Content $logFile $msg
    Write-Host $msg
}

# Same shape as daily-update.ps1: stdout+stderr merged at the cmd level, teed
# to log and console; $LASTEXITCODE is the command's exit code.
function Invoke-Logged([string]$commandLine) {
    Log "> $commandLine"
    cmd /c "$commandLine 2>&1" | ForEach-Object { Add-Content $logFile $_; Write-Host $_ }
}

# restic exits 10 when the repo does not exist (0.17+), 0 when it opens.
function Get-RepoState([string]$repo) {
    cmd /c "restic -r $repo cat config >nul 2>&1"
    switch ($LASTEXITCODE) { 0 { 'ready' } 10 { 'missing' } default { 'unreachable' } }
}

# Copied from daily-update.ps1 (keep in step): TCP-by-IP anchors, no DNS.
function Test-Online {
    foreach ($ip in '1.1.1.1', '8.8.8.8', '9.9.9.9') {
        $tcp = [System.Net.Sockets.TcpClient]::new()
        try {
            if ($tcp.ConnectAsync($ip, 443).Wait(4000) -and $tcp.Connected) { return $true }
        } catch {} finally { $tcp.Dispose() }
    }
    return $false
}

# Copied from daily-update.ps1 (keep in step): WinRT via a 5.1 subprocess,
# fails open.
function Test-Metered {
    $probe = '[Windows.Networking.Connectivity.NetworkInformation,Windows.Networking.Connectivity,ContentType=WindowsRuntime]::GetInternetConnectionProfile().GetConnectionCost().NetworkCostType'
    $cost = powershell -NoProfile -Command "try { $probe } catch {}"
    return $cost -in 'Fixed', 'Variable'
}

# One CSV row per destination per run; dest '*' for a run that stopped before
# reaching any destination.
function Write-Row([string]$dest, [datetime]$from, [string]$outcome, $copyExit, $stateExit, $maintExit) {
    $mins = [math]::Round(((Get-Date) - $from).TotalMinutes, 1)
    if (-not (Test-Path $csvFile)) { Add-Content $csvFile 'start,dest,minutes,outcome,copy_exit,state_exit,maint_exit' }
    Add-Content $csvFile ("{0},{1},{2},{3},{4},{5},{6}" -f $from.ToString('s'), $dest, $mins, $outcome, $copyExit, $stateExit, $maintExit)
    Log "  [$dest] outcome=$outcome minutes=$mins"
}

function Finish([string]$outcome, [int]$code) {
    $mins = [math]::Round(((Get-Date) - $start).TotalMinutes, 1)
    Log "END $(Get-Date -Format o) outcome=$outcome minutes=$mins"
    exit $code
}

# Snapshots in a repo, as objects; $null when restic fails.
function Get-Snapshots([string]$repo) {
    $json = cmd /c "restic -r `"$repo`" snapshots --json 2>nul"
    if ($LASTEXITCODE -ne 0) { return $null }
    $list = $json | ConvertFrom-Json
    if ($null -eq $list) { return @() }
    return ,@($list)
}

# Copy the vault archive and back up the rest into one destination. Returns its
# outcome: ok / partial / FAILED / repo-unreachable / not-initialized.
function Backup-To($dest) {
    $from = Get-Date
    $r = $dest.Repo
    Log "-- $($dest.Name) $(Get-Date -Format o) repo=$r"

    $state = Get-RepoState $r
    if ($state -eq 'missing')     { Write-Row $dest.Name $from 'not-initialized' '' '' ''; return 'not-initialized' }
    if ($state -eq 'unreachable') { Write-Row $dest.Name $from 'repo-unreachable' '' '' ''; return 'repo-unreachable' }

    # Clears only locks left by a killed run (restic leaves live ones alone).
    Invoke-Logged "restic -r $r unlock"

    # 1. Every vault snapshot not yet there. Same password both sides.
    Invoke-Logged "restic -r $r copy --from-repo `"$localRepo`" --from-password-file `"$passFile`""
    $copyExit = $LASTEXITCODE

    # 2. What the archive does not hold: catalog, hot pulls, city stores. The
    # password file stays out on purpose (see header), and _download is scratch.
    # data\nar (the NAR tier store, ~10 GB) stays out too: it is rebuilt from the
    # NAR release zips, which kk-backups keeps (owner, 2026-12-07).
    Invoke-Logged ("restic -r $r backup --tag kind=state --host ontario-backup " +
        "`"$VaultDir`" `"$DataDir`" " +
        "--exclude `"$localRepo`" --exclude `"$passFile`" --exclude `"$VaultDir\_download`" " +
        "--exclude `"$DataDir\nar`"")
    $stateExit = $LASTEXITCODE   # 3 = some files unreadable, snapshot still made

    # 3. Maintenance. Only kind=state snapshots are ever forgotten: the vault's
    # own snapshots are kept forever, as they are locally.
    $maintExit = 0
    if ($from.Day -eq 1) {
        Invoke-Logged "restic -r $r forget --tag kind=state --keep-daily 14 --keep-weekly 8 --keep-monthly 36 --prune"
        $maintExit = $LASTEXITCODE
    }
    if ($from.DayOfWeek -eq 'Sunday') {
        Invoke-Logged "restic -r $r check --read-data-subset=5%"
        if ($LASTEXITCODE -ne 0) { $maintExit = $LASTEXITCODE }
    }

    $outcome = 'ok'
    if (($copyExit -ne 0) -or ($stateExit -notin @(0, 3)) -or ($maintExit -ne 0)) { $outcome = 'FAILED' }
    elseif ($stateExit -eq 3) { $outcome = 'partial' }
    Write-Row $dest.Name $from $outcome $copyExit $stateExit $maintExit
    return $outcome
}

$destinations = @(Get-Destinations)

if ($ListDestinations) {
    $destinations | ForEach-Object { "{0}`t{1}" -f $_.Name, $_.Repo }
    exit 0
}

if (-not $destinations) {
    Write-Host "No destination: no Cloudflare token file at $cfEnvFile (see the header)."
    if (-not ($Init -or $Check -or $Env)) {
        $start = Get-Date
        Write-Row '*' $start 'not-configured' '' '' ''
        Finish 'not-configured' 1
    }
    exit 1
}

$needsR2 = [bool]($destinations | Where-Object { $_.R2 })
$cf = $null
if ($needsR2) {
    try { $cf = Set-R2Keys } catch {
        if ($Init -or $Check -or $Env) { Write-Host "Cloudflare: $($_.Exception.Message)"; exit 1 }
        $start = Get-Date
        Log "BEGIN $(Get-Date -Format o) Cloudflare: $($_.Exception.Message)"
        $outcome = if (Test-Online) { 'token-failed' } else { 'offline' }
        Write-Row '*' $start $outcome '' '' ''
        Finish $outcome $(if ($outcome -eq 'offline') { 0 } else { 1 })
    }
}

if ($Env) {
    # For a restore drill in a fresh shell: PowerShell lines to paste.
    foreach ($d in $destinations) { "`$env:RESTIC_REPOSITORY = '$($d.Repo)'" }
    "`$env:RESTIC_PASSWORD_FILE = '$passFile'"
    if ($needsR2) {
        "`$env:AWS_ACCESS_KEY_ID = '$($env:AWS_ACCESS_KEY_ID)'"
        "`$env:AWS_SECRET_ACCESS_KEY = '$($env:AWS_SECRET_ACCESS_KEY)'"
        "`$env:AWS_DEFAULT_REGION = 'auto'"
    }
    exit 0
}

if ($Init) {
    $bad = 0
    if ($needsR2) { try { New-R2Bucket $cf } catch { Write-Host "bucket: $($_.Exception.Message)"; exit 1 } }
    foreach ($d in $destinations) {
        $state = Get-RepoState $d.Repo
        if ($state -eq 'ready') { Write-Host "$($d.Name): already initialised"; continue }
        if ($state -eq 'unreachable') { Write-Host "$($d.Name): unreachable, check the bucket / token"; $bad = 1; continue }
        restic -r $d.Repo init --copy-chunker-params --from-repo $localRepo --from-password-file $passFile
        if ($LASTEXITCODE -ne 0) { $bad = 1 }
    }
    exit $bad
}

if ($Check) {
    $bad = 0
    $local = Get-Snapshots $localRepo
    foreach ($d in $destinations) {
        restic -r $d.Repo check
        if ($LASTEXITCODE -ne 0) { Write-Host "$($d.Name): restic check FAILED"; $bad = 1 }
        $remote = Get-Snapshots $d.Repo
        if ($null -eq $local -or $null -eq $remote) { Write-Host "$($d.Name): could not list snapshots"; $bad = 1; continue }
        $vault = @($remote | Where-Object { -not ($_.tags -contains 'kind=state') })
        $state = @($remote | Where-Object { $_.tags -contains 'kind=state' })
        Write-Host ("{0}: {1} vault snapshots (local {2}), {3} state snapshots, latest state {4}" -f
            $d.Name, $vault.Count, $local.Count, $state.Count, $(if ($state) { ($state | Sort-Object time | Select-Object -Last 1).time } else { 'none' }))
        if ($vault.Count -lt $local.Count) { Write-Host "$($d.Name): $($local.Count - $vault.Count) vault snapshots not copied yet"; $bad = 1 }
    }
    exit $bad
}

$start = Get-Date
Log "BEGIN $(Get-Date -Format o) destinations=$(($destinations | ForEach-Object Name) -join ',')"

if (-not (Test-Path $passFile)) { Write-Row '*' $start 'no-password' '' '' ''; Finish 'no-password' 1 }
if ($needsR2 -and (Test-Path $latchFile)) {
    Log "  sc-open-quests's spend breaker is latched ($latchFile): no R2 writes until its owner resets it"
    Write-Row '*' $start 'spend-latched' '' '' ''
    Finish 'spend-latched' 1
}

# The noon run writes the stores, the catalog and the local repo. Copying a
# SQLite file mid-write captures a torn page, so wait for it to finish.
$deadline = $start.AddMinutes($WaitMinutes)
$task = Get-ScheduledTask -TaskName 'kk-ontario-update' -ErrorAction SilentlyContinue
while ($task -and $task.State -eq 'Running') {
    if ((Get-Date) -gt $deadline) { Write-Row '*' $start 'busy' '' '' ''; Finish 'busy' 1 }
    Start-Sleep -Seconds 60
    $task = Get-ScheduledTask -TaskName 'kk-ontario-update' -ErrorAction SilentlyContinue
}

if (-not (Test-Online)) { Write-Row '*' $start 'offline' '' '' ''; Finish 'offline' 0 }
if (Test-Metered)       { Write-Row '*' $start 'metered' '' '' ''; Finish 'metered' 0 }

$outcomes = @(foreach ($d in $destinations) { Backup-To $d })
if ($outcomes | Where-Object { $_ -ne 'ok' }) { Finish ($outcomes -join ',') 1 }
Finish 'ok' 0
