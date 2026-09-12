#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
OUTPUT_PATH="${1:-${REPO_ROOT}/output/visual_feedback.png}"

mkdir -p "$(dirname "${OUTPUT_PATH}")"
/usr/sbin/screencapture -x "${OUTPUT_PATH}"

if [[ ! -s "${OUTPUT_PATH}" ]]; then
  echo "Screenshot capture failed: ${OUTPUT_PATH}" >&2
  exit 1
fi

echo "Saved visual feedback: ${OUTPUT_PATH}"
