#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

BLEND_FILE="${1:-${REPO_ROOT}/output/scene_001.blend}"
BLEND_BASENAME="$(basename "${BLEND_FILE}" .blend)"
OUTPUT_VIDEO="${2:-${REPO_ROOT}/output/${BLEND_BASENAME}_preview.mp4}"

if [[ ! -f "${BLEND_FILE}" ]]; then
  cat >&2 <<EOF
ERROR: Blend file not found: ${BLEND_FILE}
Run ./scripts/build_scene.sh first.
EOF
  exit 1
fi

"${SCRIPT_DIR}/blender.sh" --background "${BLEND_FILE}" --python-exit-code 1 --python "${REPO_ROOT}/blender/render.py" -- --output "${OUTPUT_VIDEO}"
