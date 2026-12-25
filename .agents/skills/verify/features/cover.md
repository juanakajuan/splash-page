# Cover selection

Players can start as any unlocked hero directly or watch their ultimate before playing.

## Sub-features

- `cover-roster` shows all five playable heroes unlocked (Captain Halftone, Lady Ampere, The Night Moth, Gran Granite, and Speedline).
- `cover-preview` plays Full Bleed and Hyper-Blitz and returns to the roster.
- `cover-start` enters page one from either the cover or the preview.

## How to get to it (user POV)

Choose **Start a new issue**. Click a hero cover (such as **Captain Halftone** or **Speedline**), or
choose **Watch ultimate** below them and then **Play as <Hero>**.

## Driving it with verify

Preconditions: Doctor passed. Use the fresh roster and imported video clips.

- **Preview.** Run `.agents/skills/verify/verify cover`. Check the five-hero roster,
  the `FULL BLEED!` preview, Escape return, and Speedline's `HYPER-BLITZ!` preview.
  Compare the preview and playing frames and require advancing playback time.
- **Play from preview.** The same run clicks Play as Speedline from the preview.
  Expect the page-one arena with Speedline's HUD portrait, health bar, and `seen_intro=true`.
- **Play directly.** Run `.agents/skills/verify/verify issue`. The cover click
  must reach the same arena without opening the clip. Check the first arena
  frame and the saved intro flag.

## Gotchas

A fresh profile has no Printing selector. All heroes currently start unlocked for
testing; unlock requirements will be re-added later.
