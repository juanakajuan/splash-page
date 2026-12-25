#!/bin/bash
# record_ults.sh [hero ...]: records the hero select clips into assets/clips, off screen, away from the real save.
# Run it again whenever an ultimate changes. Needs gamescope and ffmpeg.
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
fps=30
work="$(mktemp -d)"; trap 'rm -rf "$work"' EXIT
mkdir -p "$here/assets/clips"

record() {
	local hero="$1" dir="$work/$1" log="$work/$1.log" out="$here/assets/clips/$1.ogv" first last
	mkdir "$dir"
	XDG_DATA_HOME="$dir/data" gamescope --backend headless -W 1280 -H 720 -w 1280 -h 720 -- \
		godot --audio-driver Dummy --path "$here" --resolution 1280x720 --fixed-fps "$fps" \
		--write-movie "$dir/f.png" res://tests/record_ults.tscn -- --hero="$hero" >"$log" 2>&1 || true
	if grep -q "SCRIPT ERROR" "$log" || ! grep -q "^CLIP" "$log"; then
		tail -20 "$log"; echo "Could not record $hero" >&2; return 1
	fi
	read -r _ first last < <(grep "^CLIP" "$log")
	ffmpeg -nostdin -v error -y -framerate "$fps" -start_number "$first" -i "$dir/f%08d.png" \
		-ss "$((first * 1000 / fps))ms" -i "$dir/f.wav" -frames:v $((last - first)) -shortest \
		-c:v libtheora -q:v 5 -g 30 -pix_fmt yuv420p -c:a libvorbis -q:a 4 "$out" || return 1
	echo "$hero: $((last - first)) frames, $(du -h "$out" | cut -f1)"
}

[ $# -gt 0 ] || set -- halftone ampere moth granite
jobs=()
for hero in "$@"; do record "$hero" & jobs+=($!); done
bad=0
for job in "${jobs[@]}"; do wait "$job" || bad=1; done
exit "$bad"
