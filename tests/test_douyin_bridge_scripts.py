from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
START = ROOT / "scripts" / "start-douyin-login-bridge.ps1"
STOP = ROOT / "scripts" / "stop-douyin-login-bridge.ps1"


def test_start_script_binds_loopback_and_clears_parent_token():
    source = START.read_text(encoding="utf-8")
    assert '"127.0.0.1"' in source
    assert "DOUYIN_BRIDGE_TOKEN" in source
    assert "Remove-Item Env:DOUYIN_BRIDGE_TOKEN" in source
    assert "-WindowStyle Hidden" in source
    assert "RandomNumberGenerator" in source


def test_start_script_uses_project_python_and_bridge_module():
    source = START.read_text(encoding="utf-8")
    assert '".venv"' in source
    assert '"Scripts\\python.exe"' in source
    assert "scripts.douyin_login_bridge:app" in source
    assert '"127.0.0.1", "--port"' in source


def test_stop_script_verifies_process_identity_before_stopping():
    source = STOP.read_text(encoding="utf-8")
    assert "Get-CimInstance Win32_Process" in source
    assert "ExecutablePath" in source
    assert "scripts.douyin_login_bridge:app" in source
    assert source.index("CommandLine") < source.index("Stop-Process")


def test_runtime_pid_is_kept_under_ignored_tools_directory():
    start = START.read_text(encoding="utf-8")
    stop = STOP.read_text(encoding="utf-8")
    assert "douyin-login-bridge.pid" in start
    assert "douyin-login-bridge.pid" in stop
    assert ".tools/" in (ROOT / ".gitignore").read_text(encoding="utf-8")


@pytest.mark.parametrize("script", [START, STOP])
def test_windows_powershell_can_parse_script(script: Path):
    parser = (
        "$tokens=$null; $errors=$null; "
        "[System.Management.Automation.Language.Parser]::ParseFile("
        "$env:SCRIPT_TO_PARSE,[ref]$tokens,[ref]$errors) | Out-Null; "
        "if ($errors.Count -gt 0) { $errors | ForEach-Object { Write-Error $_ }; exit 1 }"
    )
    environment = os.environ.copy()
    environment["SCRIPT_TO_PARSE"] = str(script)
    result = subprocess.run(
        ["powershell", "-NoProfile", "-Command", parser],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=environment,
    )
    assert result.returncode == 0, result.stderr
