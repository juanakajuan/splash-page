#!/bin/bash
# record_ults.sh [hero ...]: records the hero select clips into assets/clips, off screen, away from the real save.
# Run it again whenever an ultimate changes. Needs gamescope and ffmpeg.
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
fps=30
# Drawn at 4K and scaled down to what the hero select screen shows on a 4K monitor, so clips stay sharp there.
width=3840 height=2160 clip=2304:1296
cache="${XDG_CACHE_HOME:-$HOME/.cache}"; mkdir -p "$cache" "$here/assets/clips"
work="$(mktemp -d -p "$cache" splash-clips.XXXXXX)"; trap 'rm -rf "$work"' EXIT

# The movie writer only records at the project's own window size, so run a linked copy that asks for a bigger one.
# Write high-quality MJPEG AVI instead of per-frame 4K PNGs: ~4x faster to capture and ~8x less disk I/O.
mkdir "$work/project"
find "$here" -mindepth 1 -maxdepth 1 ! -name .git ! -name override.cfg -exec ln -s -t "$work/project" {} +
cat >"$work/project/override.cfg" <<EOF
[display]
window/size/viewport_width=$width
window/size/viewport_height=$height

[editor]
movie_writer/mjpeg_quality=0.95
EOF

record() {
	local hero="$1" dir="$work/$1" log="$work/$1.log" out="$here/assets/clips/$1.ogv" first last
	mkdir "$dir"
	XDG_DATA_HOME="$dir/data" timeout 180 gamescope --backend headless -W "$width" -H "$height" -w "$width" -h "$height" -- \
		godot --audio-driver Dummy --path "$work/project" --fixed-fps "$fps" \
		--write-movie "$dir/f.avi" res://tests/record_ults.tscn -- --hero="$hero" >"$log" 2>&1 || true
	if grep -q "SCRIPT ERROR" "$log" || ! grep -q "^CLIP" "$log"; then
		tail -20 "$log"; echo "Could not record $hero" >&2; return 1
	fi
	read -r _ first last < <(grep "^CLIP" "$log")
	local start_ms=$((first * 1000 / fps))
	ffmpeg -nostdin -v error -y -ss "${start_ms}ms" -i "$dir/f.avi" \
		-frames:v $((last - first)) -shortest \
		-vf "scale=$clip:flags=lanczos" -c:v libtheora -q:v 6 -g 30 -pix_fmt yuv444p -c:a libvorbis -q:a 4 "$out" || return 1
	echo "$hero: $((last - first)) frames, $(du -h "$out" | cut -f1)"
}

[ $# -gt 0 ] || set -- halftone ampere moth granite
jobs=()
for hero in "$@"; do record "$hero" & jobs+=($!); done
bad=0
for job in "${jobs[@]}"; do wait "$job" || bad=1; done
exit "$bad"
