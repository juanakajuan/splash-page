#!/bin/bash
# Rebuild every sprite atlas: the heroes, then the rest with eight workers.
cd "$(dirname "$0")"; set -e
./heroes.sh
./run.sh "sidekick civilian" "fuse goon" "slime ninja" "robot jetgoon" "brute blank" "primate" "tyrant" "editor"
