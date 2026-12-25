# Tooltips

Hovering over abilities, icons, and mid-run card badges/footers shows a
comic-styled tooltip explaining what the element is, while self-explanatory
buttons and the pause settings panel stay clear.

## Sub-features

- `tooltips-roster` shows the starting power on a hero card badge and the
  ultimate on the footer and **Watch ultimate** button, and hides on keyboard navigation.
- `tooltips-hud` shows tooltips for Leap, Ultimate, owned powers and gear,
  colour plates, pins, counters, revives and the hero portrait during a run.
- `tooltips-overlays` keeps visible HUD edge icons hoverable behind mid-run
  scrim overlays (pause, level-up draft, comic stash/fan mail, Editor's Notes)
  without leaking through modal panels, and shows evolution/pair tooltips on
  draft and stash/fan mail cards plus a `"Double Royalties"` badge tooltip on
  bonus Editor's Notes.
- `tooltips-results` shows power and gear tooltips on the results loadout icons
  while blocking obscured HUD tooltips (ultimate cut-ins also block HUD tooltips).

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

Tooltips wait `0.10s` in menus/modals and `0.22s` in live play (then fade in
over `0.08s`) so swinging the crosshair past a corner does not flash them.
Switching to keyboard or gamepad navigation hides tooltips in menus and modals
(not while aiming in live play). `verify tooltips` covers roster, 4 run-start
HUD hotspots (`Leap`, `Ultimate`, `Power Punch`, `Cyan Plate`), pause scrim
pass-through, and results power icon + HUD blocking; it does not cover the
`HERO`/`KILLS`/`COINS`/`GEAR`/`REVIVE`/`PIN` HUD hotspots or draft, stash/fan
mail, and Editor's Notes card tooltips.
