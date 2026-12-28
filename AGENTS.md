# Agent instructions

## Always open a pull request

When you change files in this repository, open a pull request as the last step of the task. Do not wait to be asked, and do not ask for permission: this rule is the standing request to commit, push, and open it.

1. Work on a branch, never directly on `main`. Create one from `origin/main` if needed.
2. Verify the change, then commit only the files that belong to the task.
3. Push the branch and open a ready-for-review pull request against `main`.
4. Put the pull request link in your final reply.

If the branch already has an open pull request, push follow-up changes to it instead of opening another. If its pull request was merged or closed, start a new branch from `origin/main`.

Skip the pull request only when no files changed or the user says not to open one. Do not merge it unless the user asks. If pushing or opening it fails, report the error.

Subagents leave this to the agent that started them, unless told otherwise.

## Import assets with `tools/import.py`

Never run `godot --import` directly. In a new worktree it compresses every texture again: about 300 CPU-seconds and
5.6 GB of memory. `tools/import.py` borrows matching results from other worktrees first, which takes about 4 CPU-seconds.

## Check balance against real runs

The player's own runs are logged. Before you suggest or make a balance change, run `tools/runs.py` and use what it shows.
Compare runs with the same build, printing and shop ranks: `defs.gd` may have changed between commits. Say how many runs
back each conclusion, since a few runs show little. Bot runs cover gaps, but a bot does not play like a person.

Damage needs a `source` name to be counted, so give every new attack its own.
