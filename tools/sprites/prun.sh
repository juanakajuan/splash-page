#!/bin/bash
# prun.sh "<portrait names and ss=N>" ...: one blender per group
cd "$(dirname "$0")"
set -o pipefail; pids=(); bad=0
for g in "$@"; do (blender -b --python-exit-code 1 -P portraits.py -- $g 2>&1 | { grep -vE "^([0-9:.]+  |Fra:|Saved|Blender|$)" || true; }) & pids+=($!); done
for p in "${pids[@]}"; do wait "$p" || bad=1; done; exit $bad
