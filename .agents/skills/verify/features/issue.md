# Pause and results

Players can interrupt an issue, resume it or end it and choose what to do next.

## Sub-features

- `issue-pause` opens pause using P and Escape.
- `issue-resume` returns to the live page via Back to the action, Escape, or P.
- `issue-end` shows cancellation and saves the best page.
- `issue-next` replays or returns to the title from results.

## How to get to it (user POV)

Start a new issue as Captain Halftone. Press **P** or **Escape** during play.
Choose **Back to the action** (or press **Escape** / **P**) to resume, or
**End this issue** for results.

## Driving it with verify

Preconditions: Doctor passed. Start with no previous best page.

- **Pause and resume.** Run `.agents/skills/verify/verify issue`. The first
  arena frame shows page one. P brings up `TO BE CONTINUED...`. After turning
  damage numbers off on the Gameplay tab, Back to the action restores the
  unobstructed arena and writes `numbers=false` in `issue-settings.cfg`.
- **End.** Escape reopens pause (retaining `Damage numbers = Off` on Gameplay).
  End this issue leads to `CANCELLED!` with page one, run stats and royalties.
  Check `best_page=1` in `issue.cfg`.
- **Replay and return.** Next issue launches another live page one. The run
  pauses again, ends it and clicks Back to the comic shop. Check the returned
  title for `Best: page 1 of 8, 0 villains` and the Comic shop button, then the
  final `post-issue-shop` frame showing `THE COMIC SHOP`.

## Gotchas

Cancellation takes a few seconds. Wait for results before trying either exit.
Back to the comic shop lands at the title. Pause shows a side **Pins this issue**
panel when the hero holds pins. This path covers voluntary cancellation and
button resume only; keyboard resume, focus-out auto-pause, pins, victory, and
combat death need their own proof.
