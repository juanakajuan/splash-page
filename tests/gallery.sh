#!/bin/bash
# gallery.sh <out folder> [width] [height] [only,these,names]: photographs the game off screen, away from the real save.
set -eu
here="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$1"; out="$(cd "$1" && pwd)"; w="${2:-3840}"; h="${3:-2160}"
data="$(mktemp -d)"; trap 'rm -rf "$data"' EXIT
XDG_DATA_HOME="$data" gamescope --backend headless -W "$w" -H "$h" -w "$w" -h "$h" -- \
	godot --audio-driver Dummy --path "$here" --resolution "${w}x${h}" res://tests/gallery.tscn -- --out="$out" ${4:+--only="$4"} 2>&1 | grep -E "GALLERY|ERROR|SCRIPT|WARN.*gd|at:" || true
