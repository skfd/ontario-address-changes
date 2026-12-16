"""daily-update.ps1 runs unattended at 11:00; nothing else exercises it before
then. These check it parses and that its retry decision reads run.py's exit
codes the way run.py means them -- without running the script, which pulls,
imports and publishes."""

import os
import re
import shutil
import subprocess

import pytest

import run

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PS1 = os.path.join(ROOT, "daily-update.ps1")
PWSH = shutil.which("pwsh") or shutil.which("powershell")

pytestmark = pytest.mark.skipif(not PWSH, reason="no PowerShell on this machine")


def _pwsh(script):
    out = subprocess.run([PWSH, "-NoProfile", "-NonInteractive", "-Command", script],
                         capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    return out.stdout.strip()


def _block(name):
    text = open(PS1, encoding="utf-8").read()
    m = re.search(rf"# BEGIN {name}\n(.*?)# END {name}", text, re.S)
    assert m, f"{name} markers missing from daily-update.ps1"
    return m.group(1)


def test_the_script_parses():
    path = PS1.replace("'", "''")
    out = _pwsh(
        "$e = $null; [System.Management.Automation.Language.Parser]::ParseFile("
        f"'{path}', [ref]$null, [ref]$e) | Out-Null; "
        "if ($e) { $e | ForEach-Object { $_.ToString() } } else { 'ok' }")
    assert out == "ok"


@pytest.mark.parametrize("code, verdict", [
    (0, "done"),
    (run.EXIT_OUTAGE_ONLY, "outage"),
    (run.EXIT_REFUSED_ONLY, "refused"),
    (1, "retry"),      # sys.exit("update failed for: ...")
    (2, "retry"),      # argparse error / crash: worth another go
])
def test_retry_verdict_matches_run_py_exit_codes(code, verdict):
    assert _pwsh(_block("Get-RetryVerdict") + f"\nGet-RetryVerdict {code}") == verdict


def test_a_refused_run_still_exits_nonzero():
    # The mapping after the loop: a refusal-only day must still fail the run.
    text = open(PS1, encoding="utf-8").read()
    assert "if ($updateExit -eq 4) { $updateExit = 1 }" in text
    assert run.EXIT_REFUSED_ONLY == 4


@pytest.mark.parametrize("lines, cities", [
    # A worker prints its own city, the parent's summary comes last.
    (["update failed for: york", "update failed for: guelph, york"], "guelph,york"),
    # A city the retry rescued is not named.
    (["update failed for: guelph, york", "RETRY attempt 2", "update failed for: york"], "york"),
    (["update failed for: simcoe (import refused; a same-day retry would refuse it again)"], "simcoe"),
    (["known outage (failing 3+ pull days, not failing the run): wellington (15 days)"], ""),
    ([], ""),
])
def test_failed_cities_come_from_the_last_summary(lines, cities):
    arg = ", ".join("'" + x + "'" for x in lines)
    assert _pwsh(_block("Get-FailedCities") + f"\nGet-FailedCities @({arg})") == cities


def test_the_loop_runs_at_most_max_attempts():
    text = open(PS1, encoding="utf-8").read()
    assert "$maxAttempts = 2" in text
    assert "foreach ($attempt in 1..$maxAttempts)" in text
    assert "$attempt -lt $maxAttempts" in text
