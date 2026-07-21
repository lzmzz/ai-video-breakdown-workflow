#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 1 || $# -gt 3 ]]; then
  echo 'Usage: ./run-macos.sh "VIDEO_URL_OR_FILE" [MODEL] [--skip-transcript]' >&2
  exit 2
fi

root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
python="$root/.venv/bin/python"
if [[ ! -x "$python" ]]; then
  echo "Project environment is missing. Run ./install-macos.sh first." >&2
  exit 1
fi

source_value="$1"
model="${2:-base}"
extra_args=()
if [[ "${3:-}" == "--skip-transcript" ]]; then
  extra_args+=("--skip-transcript")
elif [[ -n "${3:-}" ]]; then
  echo "Unknown option: $3" >&2
  exit 2
fi
exec "$python" "$root/scripts/video_pipeline.py" --source "$source_value" --model "$model" "${extra_args[@]}"
