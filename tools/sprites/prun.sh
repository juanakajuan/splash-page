#!/bin/bash
# prun.sh "<portrait names and ss=N>" ...: one blender per group
SCRIPT=portraits.py exec "$(dirname "$0")/run.sh" "$@"
