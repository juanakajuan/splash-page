"""blender -b --factory-startup -P build.py -- [names...]   exports assets/props/*.glb"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from contract import PROPS, PROPS_DIR
from kit import Model, export
from props_buildings import BUILDINGS
from props_street import STREET

ALL = {**BUILDINGS, **STREET}
for name in (sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []) or list(PROPS):
    m = Model(name)
    ALL[name](m)
    export(m, PROPS_DIR / f"{name}.glb")
    print(f"BUILT {name} {m.tris()} tris")
