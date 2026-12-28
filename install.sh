#!/usr/bin/env bash
set -euo pipefail

DRY_RUN=0
FORCE=0
TARGET_DIR=".claude/skills/poise-ui"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    --force)
      FORCE=1
      shift
      ;;
    --target)
      if [[ $# -lt 2 ]]; then
        echo "Error: --target requires a directory argument" >&2
        exit 2
      fi
      TARGET_DIR="$2"
      shift 2
      ;;
    --target=*)
      TARGET_DIR="${1#*=}"
      shift
      ;;
    -h|--help)
      echo "Usage: ./install.sh [--dry-run] [--force] [--target <dir>]"
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      exit 2
      ;;
  esac
done

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC_DIR="${SCRIPT_DIR}/.agents/skills/poise-ui"

if [[ ! -d "${SRC_DIR}" ]]; then
  echo "Error: skill source directory not found: ${SRC_DIR}" >&2
  exit 1
fi

case "${TARGET_DIR}" in
  ""|"/"|"."|".."|"~"|"${HOME:-/nonexistent}"|"${HOME:-/nonexistent}/")
    echo "Error: refusing unsafe --target directory: '${TARGET_DIR}'" >&2
    exit 2
    ;;
esac

if [[ "${DRY_RUN}" -eq 1 ]]; then
  echo "[dry-run] Would copy '${SRC_DIR}' -> '${TARGET_DIR}'"
  exit 0
fi

if [[ -e "${TARGET_DIR}" && "${FORCE}" -ne 1 && ! -f "${TARGET_DIR}/SKILL.md" ]]; then
  echo "Error: target '${TARGET_DIR}' already exists and is not a skill directory (pass --force to overwrite)" >&2
  exit 2
fi

mkdir -p "$(dirname "${TARGET_DIR}")"
rm -rf "${TARGET_DIR}"
cp -R "${SRC_DIR}" "${TARGET_DIR}"
echo "Installed poise-ui to ${TARGET_DIR}"
