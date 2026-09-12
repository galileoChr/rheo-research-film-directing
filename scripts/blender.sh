#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
CONFIG_PATH="${REPO_ROOT}/config/project.json"
DEFAULT_BLENDER="/Applications/Blender.app/Contents/MacOS/Blender"

configured_blender() {
  if [[ -n "${BLENDER_BIN:-}" ]]; then
    printf '%s\n' "${BLENDER_BIN}"
    return
  fi

  if [[ -f "${CONFIG_PATH}" ]] && command -v python3 >/dev/null 2>&1; then
    python3 - "${CONFIG_PATH}" <<'PY'
import json
import sys
from pathlib import Path

config_path = Path(sys.argv[1])
try:
    print(json.loads(config_path.read_text(encoding="utf-8")).get("blender_executable", ""))
except Exception:
    print("")
PY
    return
  fi

  printf '%s\n' "${DEFAULT_BLENDER}"
}

BLENDER_EXECUTABLE="$(configured_blender)"
if [[ -z "${BLENDER_EXECUTABLE}" ]]; then
  BLENDER_EXECUTABLE="${DEFAULT_BLENDER}"
fi

if [[ ! -x "${BLENDER_EXECUTABLE}" ]]; then
  cat >&2 <<EOF
ERROR: Blender executable not found or not executable.
Checked: ${BLENDER_EXECUTABLE}

Set BLENDER_BIN or update config/project.json.
EOF
  exit 1
fi

export AI_FILM_ENGINE_ROOT="${REPO_ROOT}"
exec "${BLENDER_EXECUTABLE}" "$@"
