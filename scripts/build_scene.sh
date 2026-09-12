#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

SCENE_JSON="${1:-${REPO_ROOT}/scenes/scene_001.json}"
SCENE_BASENAME="$(basename "${SCENE_JSON}" .json)"
OUTPUT_BLEND="${2:-${REPO_ROOT}/output/${SCENE_BASENAME}.blend}"

if [[ ! -f "${SCENE_JSON}" ]]; then
  echo "ERROR: Scene JSON not found: ${SCENE_JSON}" >&2
  exit 1
fi

"${SCRIPT_DIR}/blender.sh" --background --factory-startup --python-exit-code 1 --python "${REPO_ROOT}/blender/build_scene.py" -- --scene "${SCENE_JSON}" --output "${OUTPUT_BLEND}"
