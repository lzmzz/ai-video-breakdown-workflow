from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
WINDOWS_INSTALLER = ROOT / "install-windows.ps1"
WINDOWS_RUNNER = ROOT / "run-windows.ps1"
MACOS_INSTALLER = ROOT / "install-macos.sh"
MACOS_RUNNER = ROOT / "run-macos.sh"
MACOS_SETUP = ROOT / "scripts" / "setup-video-intelligence.sh"
MACOS_SKILL_INSTALLER = ROOT / "scripts" / "install-codex-skills.sh"
AGENT_PROTOCOL = ROOT / "AGENT_INSTALL.md"


def test_windows_installer_checks_and_installs_all_runtime_dependencies():
    source = WINDOWS_INSTALLER.read_text(encoding="utf-8")
    assert "Python.Python.3.12" in source
    assert "Git.Git" in source
    assert "Gyan.FFmpeg" in source
    assert 'Test-NativeCommand "ffprobe"' in source
    assert "setup-video-intelligence.ps1" in source
    assert "--accept-package-agreements" in source
    assert "--accept-source-agreements" in source


def test_macos_installer_checks_and_installs_all_runtime_dependencies():
    source = MACOS_INSTALLER.read_text(encoding="utf-8")
    assert "Homebrew/install/HEAD/install.sh" in source
    assert "brew install python@3.12" in source
    assert "brew install git" in source
    assert "brew install ffmpeg" in source
    assert "ffprobe -version" in source
    assert "setup-video-intelligence.sh" in source


def test_platform_runners_use_their_own_virtual_environment():
    windows = WINDOWS_RUNNER.read_text(encoding="utf-8")
    macos = MACOS_RUNNER.read_text(encoding="utf-8")
    assert ".venv\\Scripts\\python.exe" in windows
    assert ".venv/bin/python" in macos
    assert "video_pipeline.py" in windows
    assert "video_pipeline.py" in macos


@pytest.mark.parametrize("script", [WINDOWS_INSTALLER, WINDOWS_RUNNER])
def test_windows_powershell_can_parse_public_entrypoints(script: Path):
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


@pytest.mark.parametrize(
    "script", [MACOS_INSTALLER, MACOS_RUNNER, MACOS_SETUP, MACOS_SKILL_INSTALLER]
)
def test_macos_shell_scripts_parse(script: Path):
    bash = shutil.which("bash")
    if bash is None:
        pytest.skip("bash is not available on this test host")
    result = subprocess.run(
        [bash, "-n", str(script)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    assert result.returncode == 0, result.stderr


def test_readme_exposes_one_line_install_commands_for_both_platforms():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "install-windows.ps1 -OutFile install-windows.ps1" in readme
    assert "install-macos.sh -o install-macos.sh" in readme
    assert '.\\run-windows.ps1 "视频链接或本地文件路径"' in readme
    assert './run-macos.sh "视频链接或本地文件路径"' in readme


def test_agent_protocol_routes_install_and_video_without_manual_dependencies():
    protocol = AGENT_PROTOCOL.read_text(encoding="utf-8")
    agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert "install-windows.ps1" in protocol
    assert "install-macos.sh" in protocol
    assert "run-windows.ps1" in protocol
    assert "run-macos.sh" in protocol
    assert "video URL or local media path" in agents
    assert "Do not make the user manually install Python packages" in protocol
    assert "Never bypass UAC" in protocol
