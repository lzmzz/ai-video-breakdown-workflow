#!/usr/bin/env bash
set -euo pipefail

root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
tools="$root/.tools"
source_root="$tools/Douyin_TikTok_Download_API"
venv="$root/.venv"
commit="42784ffc83a72a516bfe952153ad7e2a3998d16c"

for command_name in python3.12 curl unzip ffmpeg ffprobe; do
  if ! command -v "$command_name" >/dev/null 2>&1; then
    echo "Missing required command: $command_name. Run ./install-macos.sh first." >&2
    exit 1
  fi
done

mkdir -p "$tools"
if [[ ! -d "$source_root" ]]; then
  archive="$tools/douyin-api-$commit.zip"
  expanded="$tools/Douyin_TikTok_Download_API-$commit"
  echo "Downloading the pinned Douyin/TikTok downloader source..."
  curl -fL "https://codeload.github.com/Evil0ctal/Douyin_TikTok_Download_API/zip/$commit" -o "$archive"
  unzip -q "$archive" -d "$tools"
  mv "$expanded" "$source_root"
  rm -f -- "$archive"
fi

if [[ ! -d "$venv" ]]; then
  echo "Creating the Python 3.12 virtual environment..."
  python3.12 -m venv "$venv"
fi

venv_python="$venv/bin/python"
filtered_requirements="$(mktemp "$tools/upstream-requirements.XXXXXX")"
trap 'rm -f -- "$filtered_requirements"' EXIT
grep -vE '^click==' "$source_root/requirements.txt" > "$filtered_requirements"

echo "Upgrading pip..."
"$venv_python" -m pip install --upgrade pip
echo "Installing downloader dependencies..."
"$venv_python" -m pip install -r "$filtered_requirements"
echo "Installing transcription and video-analysis dependencies..."
"$venv_python" -m pip install -r "$root/requirements-video-intelligence.txt"
echo "Checking the installed dependency set..."
"$venv_python" -m pip check

echo "Installation complete."
echo './run-macos.sh "VIDEO_URL"'
