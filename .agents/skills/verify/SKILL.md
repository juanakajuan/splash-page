---
name: verify
description: Drive the Splash Page Godot game on Linux to verify menu, hero preview, shop, save, pause and results changes with real UI input, screenshots and save evidence.
---

# Verify Splash Page

Read the [feature map](features/README.md) first. Choose every journey that covers
the changed behavior. Run commands from the project root.

## Launch

Use Godot 4.8, Gamescope with Xwayland and Vulkan, Bash, Git and GNU coreutils.
No login, editor session, server or existing save is needed. On a fresh checkout
or after asset changes, import once before starting parallel runs. `tools/import.py`
borrows finished results from other worktrees, which `godot --import` cannot do.

```sh
tools/import.py
godot --headless --path . res://tests/compile.tscn
.agents/skills/verify/verify doctor
```

Require `COMPILE bad=0` and no script errors. Each helper invocation starts its
own 1600×900 Gamescope display, Godot process and disposable XDG data and config
directories. Godot renders the configured title scene with dummy audio. The
helper exits automatically. Only the import cache in `.godot/` is shared within
the checkout. Do not reimport while another process is using it.

## Doctor

Run `.agents/skills/verify/verify doctor` first when anything looks off. This
read-only title check sends no input and fails if a save or settings file appears. Require
`VERIFY READY res://ui/title.tscn` with the temporary profile, a title PNG with
no button highlighted, `VERIFY PASS doctor` and exit 0. The log identifies
the checkout revision and engine version. Every journey repeats the readiness
check in its own instance. Never attach to a running player's window.

## Drive

```sh
.agents/skills/verify/verify help
.agents/skills/verify/verify highlight
.agents/skills/verify/verify settings
.agents/skills/verify/verify cover
.agents/skills/verify/verify shop
.agents/skills/verify/verify issue
.agents/skills/verify/verify tooltips
```

## Helpers

The executable [launcher](verify) runs [the driver scene](drive.tscn) with
[Godot input and capture code](drive.gd). It locates visible, enabled buttons by text or
cover title, clicks their current centers and sends key presses and releases
through the viewport. Extend the relevant journey for a new path. Wait for a
visible label, button or scene transition before capturing a rendered frame.
Use only player actions, never direct menu calls, emitted button signals or
game state setters to reach the outcome.

## Evidence

Open the directory printed as `Evidence` under
`${XDG_STATE_HOME:-$HOME/.local/state}/splash-page/verify/`. Each run keeps
numbered PNGs, an action log with both process exit codes and copies of any
save files. `<journey>.cfg` is the progress save and `<journey>-settings.cfg`
holds the preferences. Require a successful helper exit. Inspect before and after images
alongside the exact click or key in the log. Check persisted changes against
the saved values and a second UI view where available. Report the journey,
entry point, result and artifact paths, including failures.

`tests/gallery.sh` stages screens and the README bot automates combat with
saving disabled. Use them as supplementary checks. Neither proves a menu
transition or persistence. For a dry run, compare actual files and any relevant
network activity before claiming an effect was skipped. Only mock an external
system at an existing production boundary. Dummy audio cannot prove sound.

## Cleanup

The foreground launcher bounds each game to 90 seconds, stops its own session
and removes its scratch directory on exit, including failures. Let it finish
or interrupt that command with Ctrl+C. Never kill processes by name. Confirm
the temporary profile in the log is gone and the evidence still opens.
