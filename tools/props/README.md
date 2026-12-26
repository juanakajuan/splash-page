Rebuild (from this folder):

    blender -b --factory-startup -P build.py [-- name ...]   # props
    python3 icons.py [name ...]; python3 words.py [name ...]
    python3 scraps.py                                        # torn comic drops
    python3 logo.py                                          # logo and app icon
    python3 cursors.py                                       # mouse cursors
    python3 check.py                                         # contract check, exit 1 on a miss

Sheets: `render.py`, `icon_sheet.py`, `word_sheet.py` (usage in each docstring). `placeholders.py` only fills in missing files.
COLOR_0 is linear, as glTF requires: use it as ALBEDO without another sRGB conversion.
