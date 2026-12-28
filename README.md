# Splash Page

A 2.5D superhero survivors roguelike, made in Godot 4.8. You play inside a comic book that is being cancelled.

The comic panel is the arena. On a **splash page** the whole city is open: rescue civilians, find comic stashes and colour
plates. Then the page is cut to a **tight panel**, and anything outside it gets erased. Survive eight pages and beat The Editor.

## Play

Run `builds/splash-page.x86_64`, or open the project in Godot and press F5.

| Action | Keyboard and mouse | Gamepad |
|---|---|---|
| Move | WASD or arrows | Left stick |
| Aim | Mouse | Right stick |
| Leap | Shift, J or right click | A |
| Ultimate | Space, K or left click | X |
| Reroll a level-up | R | Y |
| Pause | Esc or P | Start |
| Fullscreen | F11 | |

Keyboard and mouse controls can be changed under Settings, along with display, audio and gameplay options.
Powers fire by themselves, but where you aim. Only Orbit Shields, Ground Pound and Sidekicks look after themselves. A level 5 power evolves the next time you open a comic stash, if you carry its matching gear.

## Special drops

Look for pink rings. Your 12th KO and every elite drop a **pin**. Walk close to collect it.
Pins stack for the rest of the issue without taking a gear slot. Pause to review their effects.

- **Aftershock** adds 0.8 metres to your landing radius and 12 base damage per pin.
- **Second Wind** heals 2 HP per pin every 8 KOs.
- **Live Wire** charges your ultimate by 0.5% per pin when you leap.

Other KOs have a 0.8% chance to drop an instant boost, up to 2.4% on later pages, where each villain is worth more. **Collector's Edition** pulls in all loose comic scraps.
**Flash Cell** adds 20% ultimate charge, and drops at most once per page.

## Ultimate charge

Each KO adds 0.42%, up to 1.26% on later pages, but KOs together never add more than about 1.1% per second. Rescues and bosses add 20% each.
Fan Club and the Night Moth's trait raise all of these.

## Project layout

- `core/defs.gd`: every hero, power, villain, page, Editor's Note and shop item. Balance changes go here.
- `core/settings.gd`: every option, its default, and how it is applied. `ui/settings_panel.gd` is the screen.
- `run/`: the game itself. `run.gd` owns the page loop and updates everything in a fixed order.
  `ultimates.gd` holds one ultimate per hero.
- `shaders/`: the comic print. `panel.gdshaderinc` decides what is inked, and `post.gdshader` draws ink lines and CMYK.
- `ui/`: title, cards, heads-up display, results.
- `tools/`: scripts that generate the sprites, props, icons and audio.

## Run logs

Every run you play is logged to `runs/` in the save folder (`~/.local/share/godot/app_userdata/Splash Page` on Linux).
Each run is one file of JSON lines, about 40 KB: hits taken, damage dealt by each power, picks, bosses, ultimates and
how it ended. Nothing leaves your computer. `run/run_log.gd` writes them.

```sh
# Sums up the last 20 runs. See --help for picking runs by hero or commit
tools/runs.py

# Bots only write logs when told where, which keeps them apart from yours
godot --headless --audio-driver Dummy --path . --fixed-fps 20 res://run/run.tscn -- --bot --hero=moth --runs=/tmp/bots
tools/runs.py --folder /tmp/bots
```

## Checks

```sh
# Imports the assets, once per checkout and after they change. Borrows what other worktrees have already imported
tools/import.py

# Runs all five headless checks below in parallel
tests/run.sh

# Every script compiles (strict typing is an error in this project)
godot --headless --path . res://tests/compile.tscn

# Pin drops, stacking, combat effects and instant boosts
godot --headless --audio-driver Dummy res://tests/drops.tscn -- --bot

# Combat, page and ending rules, menu controls
XDG_DATA_HOME="$(mktemp -d)" godot --headless --audio-driver Dummy --path . res://tests/rules.tscn

# Moves a fake mouse and gamepad about and checks that the hero faces where they point
XDG_DATA_HOME="$(mktemp -d)" godot --headless --audio-driver Dummy --path . res://tests/aim.tscn

# Options: defaults, saving, key changes. Uses a throwaway save folder
tests/settings.sh

# Photographs every screen at 4K, off screen (needs gamescope). Add a width, a height or shot names to narrow it down.
tests/gallery.sh /tmp/gallery

# Records the hero select clips again after an ultimate changes (needs gamescope and ffmpeg)
tests/record_ults.sh ampere

# A bot plays a full run in about 15 seconds and prints how it went. It never touches your save.
godot --headless --audio-driver Dummy --path . --fixed-fps 20 res://run/run.tscn -- --bot --hero=halftone --printing=1
```

Heroes: `halftone`, `ampere`, `moth`, `granite`. Printing 1 to 5 sets the difficulty. Add `--no-aim` for a bot that
never uses the mouse and only faces where it walks. It should do clearly worse than the one that aims.
`--fixed-fps 20` moves the game on by 0.05 seconds a frame, however busy the computer is, and never waits for the clock.
To watch a bot play, leave out `--headless` and `--fixed-fps`, and add `--speed=3` after `--bot` to hurry it along.

Fonts: Bangers and Splash Body (Boogaloo with evened-out letter spacing, built by `tools/fonts/body.py`), both under the SIL Open Font License (see `assets/fonts`). The civilian's shout is remixed from ["HELP HELP ME."](https://freesound.org/people/Legnalegna55/sounds/539276/) by Legnalegna55, CC0. Everything else was generated for this project.
