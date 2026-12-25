# Menu highlight

With the mouse, only the button under the pointer is highlighted. With keys or a gamepad, the focused one is.

## Sub-features

- `highlight-idle` leaves every button plain until the mouse hovers one.
- `highlight-keys` shows focus on the first navigation key, then moves it.
- `highlight-switch` drops the focus highlight as soon as the mouse moves.

## How to get to it (user POV)

Move the mouse on and off the title buttons, then use the arrow keys.
Choose **Start a new issue** and do the same with the covers.

## Driving it with verify

Preconditions: Doctor passed.

- **Title and covers.** Run `.agents/skills/verify/verify highlight`. Each
  `VERIFY highlight` line names the only lit button, or none. Compare the
  `left`, `revealed`, `moved` and `roster-*` frames with those lines.

## Gotchas

Focus still exists while the mouse is in use, only hidden. This journey does
not send gamepad input or open the draft during a run.
