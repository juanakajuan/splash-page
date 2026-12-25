#!/bin/bash
# Rebuild the heroes, or just the ones named: every direction of a hero is spread over three workers, then packed.
cd "$(dirname "$0")"; set -e
[ $# -eq 0 ] && set -- halftone ampere moth granite speedline
runner_chunk=24
flier_chunk=16
while [ $# -gt 0 ]; do
	jobs=(); packs=()
	for h in "${@:1:3}"; do
		case $h in ampere|granite|speedline) n=$runner_chunk;; *) n=$flier_chunk;; esac
		jobs+=("$h:0-$((n - 1))" "$h:$n-$((2 * n - 1))" "$h:$((2 * n))-$((3 * n - 1))"); packs+=("$h pack=1")
	done
	./run.sh "${jobs[@]}"; ./run.sh "${packs[@]}"; shift $(($# < 3 ? $# : 3))
done
