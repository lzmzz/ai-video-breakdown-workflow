#!/usr/bin/env bash
set -euo pipefail

force=0
if [[ "${1:-}" == "--force" ]]; then
  force=1
elif [[ -n "${1:-}" ]]; then
  echo "Usage: bash scripts/install-codex-skills.sh [--force]" >&2
  exit 2
fi

root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
source_root="$root/skills"
destination_root="${CODEX_HOME:-$HOME/.codex}/skills"
skill_name="analyze-viral-video"
source_path="$source_root/$skill_name"

if [[ ! -f "$source_path/SKILL.md" ]]; then
  echo "Skill snapshot is incomplete: $source_path" >&2
  exit 1
fi

mkdir -p "$destination_root"
destination_root="$(cd -- "$destination_root" && pwd -P)"
destination="$destination_root/$skill_name"

if [[ -e "$destination" ]]; then
  if [[ "$force" -ne 1 ]]; then
    echo "Skill already exists: $destination. Rerun with --force to replace it." >&2
    exit 1
  fi
  case "$destination" in
    "$destination_root"/*) rm -rf -- "$destination" ;;
    *) echo "Refusing to replace a path outside the Codex skills directory: $destination" >&2; exit 1 ;;
  esac
fi

cp -R "$source_path" "$destination"
echo "Installed $skill_name to $destination"
echo "Restart Codex or begin a new task before invoking the installed skill."
