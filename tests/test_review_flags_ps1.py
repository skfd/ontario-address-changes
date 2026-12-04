"""review-flags.ps1 runs unattended at 07:00 and 17:00 under Windows
PowerShell 5.1. These check it parses, that its timeout helper really stops a
run, and where the source-alert steps sit -- without running the script,
which writes to GitHub and pushes."""

import os
import re
import shutil
import subprocess

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PS1 = os.path.join(ROOT, "review-flags.ps1")
# The scheduled task runs powershell.exe (5.1); prefer it over pwsh.
PWSH = shutil.which("powershell") or shutil.which("pwsh")

needs_ps = pytest.mark.skipif(not PWSH, reason="no PowerShell on this machine")


def _pwsh(script, timeout=60):
    out = subprocess.run([PWSH, "-NoProfile", "-NonInteractive", "-Command", script],
                         capture_output=True, text=True, timeout=timeout)
    assert out.returncode == 0, out.stderr
    return out.stdout.strip()


def _text():
    return open(PS1, encoding="utf-8").read()


def _block(name):
    m = re.search(rf"# BEGIN {name}\n(.*?)# END {name}", _text(), re.S)
    assert m, f"{name} markers missing from review-flags.ps1"
    return m.group(1)


@needs_ps
def test_the_script_parses():
    path = PS1.replace("'", "''")
    out = _pwsh(
        "$e = $null; [System.Management.Automation.Language.Parser]::ParseFile("
        f"'{path}', [ref]$null, [ref]$e) | Out-Null; "
        "if ($e) { $e | ForEach-Object { $_.ToString() } } else { 'ok' }")
    assert out == "ok"


def test_the_script_is_ascii():
    # Windows PowerShell 5.1 reads a BOM-less file as the ANSI code page.
    assert _text().isascii()


@needs_ps
@pytest.mark.skipif(os.name != "nt", reason="taskkill / ping -n are Windows")
def test_the_timeout_helper_kills_a_run_that_overstays(tmp_path):
    base = str(tmp_path / "run").replace("'", "''")
    out = _pwsh(_block("Invoke-WithTimeout")
                + f"\n$t = Get-Date; $c = Invoke-WithTimeout 'ping.exe' @('-n', '30', '127.0.0.1') "
                f"$null '{base}' 2; \"$c $([int]((Get-Date) - $t).TotalSeconds)\"")
    code, secs = out.split()
    assert code == "-1" and int(secs) < 20


@needs_ps
@pytest.mark.skipif(os.name != "nt", reason="cmd.exe is Windows")
def test_the_timeout_helper_returns_the_exit_code_feeds_stdin_and_keeps_the_cwd(tmp_path):
    stdin = tmp_path / "in.txt"
    stdin.write_text("hello\n", encoding="ascii")
    base = str(tmp_path / "run")
    out = _pwsh(_block("Invoke-WithTimeout")
                + f"\nInvoke-WithTimeout 'cmd.exe' @('/c', 'findstr hello & cd & exit 3') "
                f"'{stdin}' '{base}' 30")
    assert out == "3"
    got = open(base + ".out.txt", encoding="ascii", errors="replace").read()
    assert "hello" in got
    assert os.getcwd().lower() in got.lower()  # runs where the script stands


def test_alert_answers_are_acked_right_after_sync_and_discoveries_run_after_publish():
    t = _text()
    sync = t.index("source_alerts.py sync")
    ack = t.index("source_alerts.py ack")
    apply = t.index("flag_issues.py apply")
    publish = t.index("flag_issues.py publish")
    queue = t.index("source_alerts.py discover-queue --json --limit 2")
    assert sync < ack < apply < publish < queue < t.rindex("Finish 'publish' 'done' 0")
    # Not fatal: neither step may end the pass.
    assert re.search(r"FAILED alert-ack exit=\$LASTEXITCODE \(continuing\)", t)
    assert "--permission-mode', 'dontAsk', '--allowedTools', $discoverTools" in t
    assert "$discoverTools = 'Read,Grep,Glob,Bash,WebFetch,WebSearch,Write'" in t
    assert ".claude/skills/data-integrity/discover-source.md" in t


def test_the_auto_pass_runs_after_standing_before_claude_and_is_not_fatal():
    t = _text()
    apply = t.index("flag_issues.py apply")
    standing = t.index("flag_issues.py standing")
    auto = t.index("flag_issues.py auto")
    inbox = t.index("flag_issues.py inbox --json")
    assert apply < standing < auto < inbox
    assert re.search(r"FAILED auto exit=\$LASTEXITCODE \(continuing\)", t)
    assert "flag_issues.py auto --dry-run" not in t  # the real pass, not a rehearsal


def test_threads_are_re_muted_after_the_owner_s_comments_are_read():
    t = _text()
    auto = t.index("flag_issues.py auto")
    quiet = t.index("flag_issues.py quiet")
    inbox = t.index("flag_issues.py inbox --json")
    publish = t.index("flag_issues.py publish")
    assert auto < quiet < inbox < publish
    assert re.search(r"FAILED quiet exit=\$LASTEXITCODE \(continuing\)", t)
    assert "flag_issues.py quiet --dry-run" not in t


def test_the_brief_exists_and_is_read_only():
    brief = open(os.path.join(ROOT, ".claude", "skills", "data-integrity", "discover-source.md"),
                 encoding="utf-8").read()
    for word in ("<slug>", "<output>", "Read-only", "returnCountOnly", "`go`"):
        assert word in brief
