# Menu highlight

With the mouse, only the button under the pointer is highlighted. With keys or a gamepad, the focused one is.

## Sub-features

- `highlight-idle` leaves every button plain until the mouse hovers one.
- `highlight-keys` shows focus on the first navigation key when the pointer is not already hovering the focused button, then moves it.
- `highlight-switch` drops the focus highlight on non-zero mouse movement or a mouse click.

## How to get to it (user POV)

Move the mouse on and off the title buttons, then use the arrow keys.
Choose **Start a new issue** by key, switch back to the mouse and hover a cover.

## Driving it with verify

Preconditions: Doctor passed.

- **Title and covers.** Run `.agents/skills/verify/verify highlight`. Each
  `VERIFY highlight` line names the only lit button, or none. Compare the
  `title`, `hovered`, `left`, `revealed`, `moved`, `mouse-again` and `roster-*`
  frames with those lines.

## Gotchas

Focus still exists while the mouse is in use, only hidden. If the pointer is
already hovering the focused button, the first navigation key moves or activates
immediately. This journey does not test keyboard reveal/move on the roster,
gamepad input, or in-run overlays.
