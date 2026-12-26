#!/bin/bash
# run.sh <build args per process, one quoted group each>: parallel blender workers, only useful lines shown
cd "$(dirname "$0")"
set -o pipefail; pids=(); bad=0
cores=$(nproc 2>/dev/null || echo 4)
per=$(( cores / ($# > 0 ? $# : 1) ))
(( per < 2 )) && per=2
export SPLASH_THREADS="${SPLASH_THREADS:-$per}"
for g in "$@"; do (blender -b --python-exit-code 1 -P "${SCRIPT:-build.py}" -- $g 2>&1 | { grep -vE "^([0-9:.]+  |Fra:|Saved|Blender|$)" || true; }) & pids+=($!); done
for p in "${pids[@]}"; do wait "$p" || bad=1; done; exit $bad
