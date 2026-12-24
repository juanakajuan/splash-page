#!/bin/bash
# run.sh <build args per process, one quoted group each>: parallel blender workers, only useful lines shown
cd "$(dirname "$0")"
for g in "$@"; do (blender -b --python-exit-code 1 -P build.py -- $g 2>&1 | grep -vE "^(00:|Fra:|Saved|Blender|$)") & done; wait
