#!/bin/bash
# gallery.sh <out folder> [width] [height] [only,these,names]: photographs the game off screen, away from the real save.
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$1"; out="$(cd "$1" && pwd)"; w="${2:-3840}"; h="${3:-2160}"; only="${4:-}"
work="$(mktemp -d)"; trap 'rm -rf "$work"' EXIT

shoot() {
	local data="$work/d_$1"
	local log="$work/g_$1.log"
	local filter="$2"
	local rc=0
	mkdir -p "$data"
	XDG_DATA_HOME="$data" gamescope --backend headless -W "$w" -H "$h" -w "$w" -h "$h" -- \
		godot --audio-driver Dummy --path "$here" --resolution "${w}x${h}" \
		res://tests/gallery.tscn -- --out="$out" ${filter:+--only="$filter"} >"$log" 2>&1 || rc=$?
	grep -E "GALLERY|ERROR|SCRIPT|WARN.*gd|at:" "$log" || true
	if (( rc != 0 )); then
		echo "FAIL gallery $1 (exit $rc)" >&2
		return "$rc"
	fi
	if [[ -n "$filter" ]]; then
		local IFS=,
		local name
		for name in $filter; do
			if ! grep -qE "^GALLERY ${name} .* OK$" "$log"; then
				echo "FAIL gallery missing OK for ${name}" >&2
				return 1
			fi
		done
	fi
}

if [[ -n "$only" ]]; then
	shoot one "$only"
else
	groups=(
		"title,heroes,ultimate,shop,help,settings,settings_audio,settings_gameplay,settings_controls"
		"open,early,warning,tight,crowd,melee,lineup"
		"pins,pins_pause,drops,drops_krak,collectors_edition"
		"primate,tyrant,editor"
		"draft,box,notes,pause,cut_in,results,won"
	)
	pids=()
	for i in "${!groups[@]}"; do
		shoot "$i" "${groups[$i]}" &
		pids+=($!)
	done
	bad=0
	for p in "${pids[@]}"; do wait "$p" || bad=1; done
	exit "$bad"
fi
