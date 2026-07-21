#!/usr/bin/env bash
set -euo pipefail

repo_url="https://github.com/lzmzz/ai-video-breakdown-workflow.git"
script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
install_skill=0

if [[ "${1:-}" == "--install-skill" ]]; then
  install_skill=1
elif [[ -n "${1:-}" ]]; then
  echo "Usage: bash install-macos.sh [--install-skill]" >&2
  exit 2
fi

load_brew() {
  if [[ -x /opt/homebrew/bin/brew ]]; then
    eval "$(/opt/homebrew/bin/brew shellenv)"
  elif [[ -x /usr/local/bin/brew ]]; then
    eval "$(/usr/local/bin/brew shellenv)"
  fi
}

load_brew
if ! command -v brew >/dev/null 2>&1; then
  echo "Homebrew is missing. Starting the official Homebrew installer..."
  /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
  load_brew
fi
if ! command -v brew >/dev/null 2>&1; then
  echo "Homebrew installation finished but brew is not on PATH. Follow the Homebrew post-install instructions, then rerun this script." >&2
  exit 1
fi

if ! command -v python3.12 >/dev/null 2>&1; then
  echo "Installing Python 3.12..."
  brew install python@3.12
fi
if ! git --version >/dev/null 2>&1; then
  echo "Installing Git..."
  brew install git
fi
if ! command -v ffmpeg >/dev/null 2>&1 || ! command -v ffprobe >/dev/null 2>&1; then
  echo "Installing FFmpeg..."
  brew install ffmpeg
fi

hash -r
python3.12 --version
git --version
ffmpeg -version | head -n 1
ffprobe -version | head -n 1

if [[ -f "$script_dir/scripts/setup-video-intelligence.sh" ]]; then
  repo_root="$script_dir"
else
  repo_root="${AI_VIDEO_INSTALL_DIR:-$HOME/ai-video-breakdown-workflow}"
  if [[ -e "$repo_root" ]]; then
    if [[ ! -f "$repo_root/scripts/setup-video-intelligence.sh" ]]; then
      echo "Install directory already exists but is not this project: $repo_root" >&2
      exit 1
    fi
    echo "Using the existing project directory: $repo_root"
  else
    echo "Downloading the public repository..."
    git clone "$repo_url" "$repo_root"
  fi
fi

bash "$repo_root/scripts/setup-video-intelligence.sh"

if [[ "$install_skill" -eq 1 ]]; then
  bash "$repo_root/scripts/install-codex-skills.sh"
fi

printf '\nAll checks passed. The project is ready: %s\n' "$repo_root"
printf 'Run a video with:\n  cd %q\n  ./run-macos.sh "VIDEO_URL"\n' "$repo_root"
if [[ "$install_skill" -eq 0 ]]; then
  echo "Optional Codex skill: bash ./scripts/install-codex-skills.sh"
fi
