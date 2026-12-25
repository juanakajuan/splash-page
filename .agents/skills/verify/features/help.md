# How to play

Players can read the rules and controls without starting an issue.

## Sub-features

- `help-read` presents the goal, six illustrated tips and keyboard/gamepad control legend.
- `help-return` closes the guide with Back, Escape, P, or gamepad B/Start.

## How to get to it (user POV)

Choose **How to play** on the title screen.

## Driving it with verify

Preconditions: Doctor passed on a fresh title screen.

- **Read.** Run `.agents/skills/verify/verify help`. The first click opens
  `HOW TO PLAY`. Check the eight-page goal, Splash page, Tight panel, Powers,
  Comic stashes, Editor's Notes, Ultimate and the control legend for move, aim
  (`Mouse / right stick`), leap, ultimate and pause (showing current `Settings`
  keys alongside gamepad bindings).
- **Return.** The same run clicks Back, opens the guide again and presses
  Escape. Both returned frames must show `Start a new issue`.

## Gotchas

Reading the guide writes no save or settings file, which `verify help` enforces
on exit. Check that the returned title still has no best-page record. `verify help`
does not exercise `P`/gamepad return or rebound control legend updates.
