# Agent Installation and Run Protocol

This file is written for local coding agents. The intended user experience is:

1. the user gives the agent this repository URL once;
2. the agent installs and verifies the project;
3. later, the user gives the same agent a video URL or local file path;
4. the agent builds the evidence package and produces the analysis.

Do not make the user manually install Python packages or copy a long dependency checklist. Perform the terminal work yourself when your environment has permission.

## Capability gate

Continue only if you can access the user's local filesystem, run terminal commands, and access GitHub. If you cannot, explain that this workflow requires a local coding agent such as Codex or another agent with terminal access.

Never bypass UAC, macOS administrator authentication, CAPTCHA, login restrictions, platform risk controls, or content permissions. It is acceptable to pause for the user to approve an operating-system prompt.

## Installation

Clone the repository into a normal user-owned project directory unless it is already present. Do not overwrite an unrelated or modified directory.

### Windows

From the repository root, run:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\install-windows.ps1
```

The installer checks `winget`, Python 3.12, Git, FFmpeg, and FFprobe; installs missing dependencies; builds `.venv`; downloads the pinned upstream parser; and runs `pip check`.

Verify:

```powershell
.\.venv\Scripts\python.exe .\scripts\video_pipeline.py --help
.\.venv\Scripts\python.exe -m pytest -q
```

### macOS

From the repository root, run:

```bash
bash ./install-macos.sh
```

The installer checks Homebrew, Python 3.12, Git, FFmpeg, and FFprobe; installs missing dependencies; builds `.venv`; downloads the pinned upstream parser; and runs `pip check`. Homebrew's official installer may require the user to enter a macOS administrator password.

Verify:

```bash
./.venv/bin/python ./scripts/video_pipeline.py --help
./.venv/bin/python -m pytest -q
```

## Optional Codex Skill installation

When the current agent is Codex and the user wants the workflow available across future tasks, install the bundled Skill. Do not overwrite an existing same-name Skill without explicit approval.

Windows:

```powershell
.\scripts\install-codex-skills.ps1
```

macOS:

```bash
bash ./scripts/install-codex-skills.sh
```

Other agent systems can read `skills/analyze-viral-video/SKILL.md` and follow it as a repository-local workflow without copying it into Codex's Skill directory.

## When the user gives a video

Treat the supplied URL or file path as the source value. Process only public content or content the user is authorized to access.

Windows:

```powershell
.\run-windows.ps1 "SOURCE_URL_OR_FILE"
```

macOS:

```bash
./run-macos.sh "SOURCE_URL_OR_FILE"
```

The command prints the evidence directory when successful. Inspect at least:

- `source-metadata.json`
- `media-probe.json`
- `transcript.json` or `transcript.srt`
- `contact-sheet.jpg`
- `frames/`
- `analysis-input.md`

Then read `skills/analyze-viral-video/SKILL.md` completely and follow `skills/analyze-viral-video/references/report-schema.md`. Produce `viral-analysis-report.md` and `adapted-script.md` in the evidence directory unless the user asks for another location.

Keep observed facts, analysis inferences, and unknowns separate. Never invent performance data or claim that the workflow proves why a video became popular.

## Completion response

After installation, report only:

- installation succeeded or the exact blocking step;
- the project path;
- the verification performed;
- one sentence telling the user they can now send a video URL or local path.

Do not make the user read the install log unless something failed.
