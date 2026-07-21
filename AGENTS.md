# Repository Guidelines

This repository packages a single-video evidence workflow and the `analyze-viral-video` Codex skill.

## User-facing task routing

When a user asks you to install this repository, read `AGENT_INSTALL.md` and complete the installation yourself. Detect Windows or macOS, run the matching installer, verify the result, and report the installed path. Do not turn the installer into a list of manual dependency steps for the user. The user may still need to approve an OS permission prompt or enter a macOS administrator password; never bypass that boundary.

When an installed user gives you a video URL or local media path, run the matching `run-windows.ps1` or `run-macos.sh` entrypoint, locate the evidence directory printed by the command, then read `skills/analyze-viral-video/SKILL.md` and its referenced report schema before analyzing the evidence. If your agent system has no local filesystem and terminal access, say so plainly instead of pretending installation succeeded.

- Keep observed facts, analysis inferences, and unknowns separate.
- Do not add bulk account or comment scraping features.
- Do not bypass authentication, CAPTCHA, platform risk controls, or access restrictions.
- Never commit cookies, tokens, browser profiles, generated evidence, media, transcripts, personal paths, or private project material.
- Keep optional third-party tools external and preserve their license boundaries.
- Run the focused test suite after changes to collection, login bridge, pipeline, extension, or installer code.
