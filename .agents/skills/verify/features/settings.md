# Settings

Players can configure Display, Audio, Gameplay, and Controls preferences (or
reset them to defaults) from the title or while an issue is paused.

## Sub-features

- `settings-tabs` provides **Display** (window mode, resolution, V-Sync, frame
  rate limit, anti-aliasing, shadow quality, brightness, show frame rate),
  **Audio** (master, music, SFX, menu sounds, mute in background), **Gameplay**
  (crosshair size, menu cursor size, screen shake, damage numbers, pause in
  background), **Controls** (9 rebindable actions), and two-click **Reset to defaults**.
- `numbers-title` toggles the default `<   On   >` Damage numbers stepper and saves on Back.
- `numbers-restart` restores `<   Off   >` in a new game process.
- `numbers-pause` changes the same preference during an issue.

## How to get to it (user POV)

Choose **Settings** at the title, or press **P** or **Escape** in an issue.
Open the **Gameplay** tab. Click the `<   On   >` stepper beside **Damage numbers**.

## Driving it with verify

Preconditions: Doctor passed. Each entry starts with the default On value.

- **Title and restart.** Run `.agents/skills/verify/verify settings`. The
  Gameplay tab must show `<   On   >`, then `<   Off   >`, then the title after Back. Read
  `numbers=false` under `[gameplay]` in `settings-settings.cfg`. The automatic
  second launch opens the same tab and must show `<   Off   >` in
  `reload-02-restored.png` before Escape returns to the title.
- **In game.** Run `.agents/skills/verify/verify issue`. P opens the pause
  panel. The stepper on the Gameplay tab changes to `<   Off   >`. After Back to the
  action, read `numbers=false` in `issue-settings.cfg`. Escape pauses again,
  and the Gameplay tab must still show `<   Off   >` in `issue-09-retained.png`.

## Gotchas

Settings always opens on the Display tab. The game keeps preferences in
`settings.cfg`, apart from progress in `save.cfg`. Option changes apply immediately
and write `settings.cfg` when closing the panel (`Back`, `Escape`, `P`,
`Back to the action`, or `End this issue`), while **Reset to defaults** and the
global `F11` fullscreen key save immediately. A screenshot of a control alone
cannot prove persistence. `verify settings` and `verify issue` exercise `Damage
numbers` only; Display, Audio, Controls, the other Gameplay controls, `Reset to
defaults`, and combat hit text are not driven by these journeys.
