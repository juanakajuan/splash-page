#!/bin/bash
# prun.sh "<portrait names and ss=N>" ...: one blender per group
cd "$(dirname "$0")"
for g in "$@"; do (blender -b --python-exit-code 1 -P portraits.py -- $g 2>&1 | grep -vE "^(00:|Fra:|Saved|Blender|$)") & done; wait
