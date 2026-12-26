#!/usr/bin/env bash
# run.sh: runs every headless check in parallel, each with its own throwaway save folder.
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

G=(godot --headless --audio-driver Dummy --path "$here")

names=(compile drops aim settings rules-a rules-b rules-c)
pids=()

launch() {
	local i="$1"
	shift
	local data="$work/data_$i"
	mkdir -p "$data"
	XDG_DATA_HOME="$data" timeout 60 "$@" >"$work/$i.out" 2>"$work/$i.err" &
	pids+=($!)
}

launch 0 "${G[@]}" res://tests/compile.tscn
launch 1 "${G[@]}" res://tests/drops.tscn -- --bot
launch 2 "${G[@]}" res://tests/aim.tscn
launch 3 "$here/tests/settings.sh"
launch 4 "${G[@]}" res://tests/rules.tscn -- --only=ultimate,powers,fuse,death
launch 5 "${G[@]}" res://tests/rules.tscn -- --only=late_win,ending,page_turn
launch 6 "${G[@]}" res://tests/rules.tscn -- --only=primate,beam,controls

bad=0
for i in "${!names[@]}"; do
	rc=0
	wait "${pids[$i]}" || rc=$?
	summary=$(grep -E '^(COMPILE|DROPS|AIM|SETTINGS|RULES) ' "$work/$i.out" | tail -1 || true)
	if (( rc != 0 )) || [[ ! "$summary" =~ ^(COMPILE|DROPS|AIM|SETTINGS|RULES)(\ .*)?\ bad=0$ ]] || grep -q "SCRIPT ERROR" "$work/$i.out" "$work/$i.err"; then
		echo "FAIL ${names[$i]} (exit $rc)" >&2
		cat "$work/$i.out" "$work/$i.err" >&2
		bad=1
	else
		echo "PASS ${names[$i]}: $summary"
	fi
done
exit "$bad"
