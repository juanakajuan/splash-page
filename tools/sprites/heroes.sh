#!/bin/bash
# Rebuild the heroes, or just the ones named: spread directions across workers, then pack with plain python3.
cd "$(dirname "$0")"; set -euo pipefail
[ $# -eq 0 ] && set -- halftone ampere moth granite
cores=$(nproc 2>/dev/null || echo 4)
# Split each hero into enough shards to keep every CPU core busy in one wave.
shards=$(( cores / $# ))
(( shards < 3 )) && shards=3
(( shards > 8 )) && shards=8
jobs=()
for h in "$@"; do
	case $h in ampere|granite) total=72;; *) total=48;; esac
	step=$(( (total + shards - 1) / shards ))
	for ((s=0; s<total; s+=step)); do
		e=$(( s + step - 1 ))
		(( e >= total )) && e=$(( total - 1 ))
		jobs+=("$h:$s-$e")
	done
done
./run.sh "${jobs[@]}"
pids=(); bad=0
for h in "$@"; do python3 build.py -- "$h" pack=1 & pids+=($!); done
for p in "${pids[@]}"; do wait "$p" || bad=1; done
exit "$bad"
