"""The sprite contract from DESIGN.md as data: name -> (cell px, rows)."""
import os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SPRITES = os.path.join(ROOT, "assets", "sprites")
PORTRAITS = os.path.join(ROOT, "assets", "portraits")
WORK = os.environ.get("SPLASH_WORK", os.path.join(os.path.expanduser("~/.cache"), "splash-sprites"))   # several GB of intermediates: on disk, not a RAM-backed /tmp
RES = 2                                                   # drawn at twice the game's 64 px per metre, so a 4K screen never enlarges a sprite
COLS, PPM, GROUND = 8, 64 * RES, 16 * RES
HERO = ["walk_front", "walk_back", "idle_front", "idle_back"]
WALK = ["walk_front", "walk_back"]
BOSS = ["walk_front", "walk_back", "attack_front"]
ATLAS = {
    "halftone": (192, HERO), "ampere": (192, HERO), "moth": (192, HERO), "granite": (192, HERO),
    "goon": (192, WALK), "ninja": (160, WALK), "robot": (192, WALK), "jetgoon": (192, WALK),
    "slime": (160, WALK), "fuse": (160, WALK), "brute": (256, WALK), "blank": (192, WALK),
    "civilian": (192, ["cower_front", "cheer_front"]), "sidekick": (128, WALK),
    "primate": (384, BOSS), "tyrant": (384, BOSS), "editor": (448, BOSS),
}
ATLAS = {n: (cell * RES, rows) for n, (cell, rows) in ATLAS.items()}
PORTRAIT_PX, COVER_PX = 2048, (3840, 2160)
HEROES = {"halftone", "ampere", "moth", "granite"}
STICKER = HEROES | {"sidekick"}          # allies read as heroes in the crowd
PORTRAIT_NAMES = ["halftone", "ampere", "moth", "granite", "primate", "tyrant", "editor"]
