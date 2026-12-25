# Cover selection

Players can start as Captain Halftone directly or watch his ultimate before playing.

## Sub-features

- `cover-roster` shows one playable hero and three locked heroes.
- `cover-preview` plays Full Bleed and returns to the roster.
- `cover-start` enters page one from either the cover or the preview.

## How to get to it (user POV)

Choose **Start a new issue**. Click **Captain Halftone** on the cover, or
choose **Watch ultimate** below him and then **Play as Captain Halftone**.

## Driving it with verify

Preconditions: Doctor passed. Use the fresh roster and the `.ogv` video clips in `assets/clips/`.

- **Preview.** Run `.agents/skills/verify/verify cover`. Check the roster
  locks and the `FULL BLEED!` heading. Compare the preview and playing frames
  and require advancing playback time. Escape returns to the roster.
- **Play from preview.** The same run reopens the clip and clicks Play as
  Captain Halftone. Expect the page-one arena, health bar and `seen_intro=true`.
- **Play directly.** Run `.agents/skills/verify/verify issue`. The cover click
  must reach the same arena without opening the clip. Check the first arena
  frame and the saved intro flag.

## Gotchas

The disabled covers show unlock requirements. A fresh profile has no Printing
selector. These journeys do not prove unlocks, higher printings, the preview
Back button, or returning from the roster to the title.
