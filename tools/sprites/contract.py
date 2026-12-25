"""The sprite contract from DESIGN.md as data: name -> (cell px, rows)."""
import os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SPRITES = os.path.join(ROOT, "assets", "sprites")
PORTRAITS = os.path.join(ROOT, "assets", "portraits")
WORK = os.environ.get("SPLASH_WORK", os.path.join(os.path.expanduser("~/.cache"), "splash-sprites"))   # several GB of intermediates: on disk, not a RAM-backed /tmp
RES = 2                                                   # drawn at twice the game's 64 px per metre, so a 4K screen never enlarges a sprite
COLS, PPM, GROUND = 8, 64 * RES, 16 * RES
DIRS = 24                                                 # heroes turn with the mouse: one view every 15 degrees, 0 towards the camera, 90 screen right
def turns(*clips): return [f"{clip}_{d * 360 // DIRS}" for d in range(DIRS) for clip in clips]
RUNNER, FLYER = turns("walk", "idle", "dash"), turns("hover", "dash")
WALK = ["walk_front", "walk_back"]
BOSS = ["walk_front", "walk_back", "attack_front"]
ATLAS = {
    "halftone": (192, FLYER), "ampere": (192, RUNNER), "moth": (192, FLYER), "granite": (192, RUNNER), "speedline": (192, RUNNER),
    "goon": (192, WALK), "ninja": (160, WALK), "robot": (192, WALK), "jetgoon": (192, WALK),
    "slime": (160, WALK), "fuse": (160, WALK), "brute": (256, WALK), "blank": (192, WALK),
    "civilian": (192, ["cower_front", "cheer_front"]), "sidekick": (128, WALK),
    "primate": (384, BOSS), "tyrant": (384, BOSS), "editor": (448, BOSS),
}
ATLAS = {n: (cell * RES, rows) for n, (cell, rows) in ATLAS.items()}
HEROES = {"halftone", "ampere", "moth", "granite", "speedline"}

def strips_across(name):
    """A strip is one 8-frame loop, or a dash, which plays once. Heroes have their strips side by side and one atlas row per direction, everyone else one strip per row."""
    return len(ATLAS[name][1]) // DIRS if name in HEROES else 1

def atlas_size(name):
    cell, rows = ATLAS[name]; n = strips_across(name); return cell * COLS * n, cell * (len(rows) // n)

def corner(name, strip, frame):
    """Top left pixel of a cell."""
    cell = ATLAS[name][0]; n = strips_across(name); return (strip % n * COLS + frame) * cell, strip // n * cell

PORTRAIT_PX, COVER_PX = 2048, (3840, 2160)
STICKER = HEROES | {"sidekick"}          # allies read as heroes in the crowd
PORTRAIT_NAMES = ["halftone", "ampere", "moth", "granite", "speedline", "primate", "tyrant", "editor"]
