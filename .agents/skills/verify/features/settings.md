# Damage numbers

Players can turn off damage numbers from the title or while an issue is paused.

## Sub-features

- `numbers-title` toggles the default On setting and saves on Back.
- `numbers-restart` restores Off in a new game process.
- `numbers-pause` changes the same preference during an issue.

## How to get to it (user POV)

Choose **Settings** at the title, or press **P** or **Escape** in an issue.
Click **Damage numbers: On**.

## Driving it with verify

Preconditions: Doctor passed. Each entry starts with the default On value.

- **Title and restart.** Run `.agents/skills/verify/verify settings`. Expect On,
  then Off, then the title after Back. Read `numbers=false` in `settings.cfg`.
  The automatic second launch must show Off in `reload-02-restored.png`
  before Escape returns to the title.
- **In game.** Run `.agents/skills/verify/verify issue`. P opens the pause
  panel. The toggle changes to Off. After Back to the action, check the save
  log and the second pause via Escape. Both must retain Off.

## Gotchas

The label changes before leaving the menu writes the preference. A screenshot
of the toggle alone cannot prove persistence. These checks cover the preference,
not combat text drawn during a hit.
