#!/bin/bash
# settings.sh: checks the options, away from the real save.
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
data="$(mktemp -d)"; trap 'rm -rf "$data"' EXIT
mkdir -p "$data/godot/app_userdata/Splash Page"
printf '[settings]\n\nmusic=0.25\nfullscreen=false\n' >"$data/godot/app_userdata/Splash Page/save.cfg"
XDG_DATA_HOME="$data" godot --headless --audio-driver Dummy --path "$here" res://tests/settings.tscn
