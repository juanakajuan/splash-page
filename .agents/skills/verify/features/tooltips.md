# Tooltips

Hovering over abilities and icons shows a comic-styled tooltip explaining what
the element is, while self-explanatory buttons and modal panels stay clear.

## Sub-features

- `tooltips-roster` shows the starting power on a hero card badge and the
  ultimate on the footer and **Watch ultimate** button, and hides on keyboard navigation.
- `tooltips-hud` shows tooltips for Leap, Ultimate, owned powers and gear,
  colour plates, counters, revives and the hero portrait during a run.
- `tooltips-pause` keeps visible HUD edge icons hoverable behind the dim pause
  scrim without leaking through the pause panel.
- `tooltips-results` shows power and gear tooltips on the results loadout icons
  while blocking obscured HUD tooltips.

## How to get to it (user POV)

Open **Start a new issue** and rest the pointer on a hero's power badge,
footer, or **Watch ultimate**. Start an issue and hover the bottom-right
abilities, bottom-left loadout, or top-right plates, both live and while paused.
End the issue and hover the loadout icons on the results panel.

## Driving it with verify

Preconditions: Doctor passed.

- **Roster, HUD, pause and results.** Run `.agents/skills/verify/verify tooltips`.
  Check each `VERIFY tip` line and inspect the `hero-badge`, `hud-leap`,
  `hud-ult`, `hud-power`, `hud-plate`, `pause-hud-power`, and `results-kit`
  screenshots for contrast, wrapping and viewport clamping.

## Gotchas

In live play tooltips wait briefly (`0.22s`) so swinging the crosshair past a
corner does not flash them. Switching to keyboard navigation hides the tooltip.
