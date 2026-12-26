#!/usr/bin/env python3
"""import.py: imports the assets for this checkout. Use it instead of `godot --import`.

Importing from nothing takes minutes of CPU and several GB of memory, nearly all of it compressing textures that
another worktree has already compressed. So this first borrows every result that was made from the very same picture
and options from other worktrees or the shared XDG cache, borrows matching script and UID caches, and skips Godot
when everything is already up to date. Pass --force to always run Godot."""
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IMPORTED = Path(".godot/imported")
META_FILES = ("global_script_class_cache.cfg", "uid_cache.bin")
STAMP = Path(".godot/.import-stamp.json")
IMPORTED_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".svg", ".glb", ".gltf", ".wav", ".ogg", ".mp3", ".ttf", ".otf"}
SKIP_DIRS = {".git", ".godot", "tools", "builds"}


def md5(data: bytes) -> str:
    return hashlib.md5(data).hexdigest()


def cache_root() -> Path:
    base = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    return base / "splash-page" / "import-cache"


def other_checkouts() -> list[Path]:
    try:
        listing = subprocess.run(["git", "worktree", "list", "--porcelain"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return []
    trees = [Path(line.removeprefix("worktree ")) for line in listing.splitlines() if line.startswith("worktree ")]
    return [tree for tree in trees if tree != ROOT and (tree / IMPORTED).is_dir()]


def results(tree: Path, asset: Path, source_md5: str, options_text: str | None = None) -> list[Path]:
    """The imported files a checkout holds for an asset, or none if they are missing or came from a different version of it."""
    record = IMPORTED / f"{asset.name}-{md5(f'res://{asset.as_posix()}'.encode())}.md5"
    try:
        if f'source_md5="{source_md5}"' not in (tree / record).read_text():
            return []
        options = options_text if options_text is not None else (tree / f"{asset}.import").read_text()
    except OSError:
        return []
    found = re.search(r"^dest_files=\[(.*)\]$", options, re.M)
    files = [Path(name) for name in re.findall(r'"res://([^"]+)"', found[1])] if found else []
    if not files or not all(f.parent == IMPORTED and (tree / f).is_file() for f in files):
        return []
    return [*files, record]


def cache_results(cache: Path, asset: Path, source_md5: str, wanted: bytes) -> list[Path]:
    """The imported files the shared XDG cache holds for an asset and exact .import options."""
    key = md5(f"res://{asset.as_posix()}".encode())
    saved_opt = cache / "options" / f"{asset.name}-{key}.import"
    try:
        if saved_opt.read_bytes() != wanted:
            return []
    except OSError:
        return []
    return results(cache, asset, source_md5, wanted.decode("utf-8", "replace"))


def metadata_fingerprint(tree: Path) -> str:
    """Hash of script class declarations, UIDs, and project settings that feed global_script_class_cache.cfg and uid_cache.bin."""
    h = hashlib.sha256()
    proj = tree / "project.godot"
    if proj.is_file():
        h.update(b"project.godot\0")
        h.update(proj.read_bytes())
    entries: list[Path] = []
    for root, dirs, files in os.walk(tree):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        r = Path(root)
        for name in sorted(files):
            if name.endswith((".gd", ".uid", ".tscn", ".tres", ".import")):
                entries.append(r / name)
    for path in entries:
        rel = path.relative_to(tree).as_posix()
        h.update(rel.encode())
        h.update(b"\0")
        if rel.endswith(".uid"):
            h.update(path.read_bytes())
        elif rel.endswith(".gd"):
            for line in path.read_bytes().splitlines()[:32]:
                if line.startswith((b"class_name ", b"extends ", b"@tool", b"@icon", b"@abstract")):
                    h.update(line)
                    h.update(b"\n")
        else:
            # First lines carry uid="uid://..." for scenes, resources, and imports.
            with path.open("rb") as fh:
                head = fh.read(256)
            m = re.search(rb'uid="uid://[^"]+"', head)
            if m:
                h.update(m.group(0))
        h.update(b"\0")
    return h.hexdigest()


def copy_files(src_root: Path, dst_dir: Path, files: list[Path]) -> None:
    if not files:
        return
    dst_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(["cp", "--reflink=auto", "-t", str(dst_dir), "--", *(str(src_root / f) for f in files)], check=True)


def load_stamp(tree: Path = ROOT) -> dict:
    try:
        return json.loads((tree / STAMP).read_text())
    except (OSError, json.JSONDecodeError):
        return {}


def save_stamp(meta_fp: str, asset_opts: dict[str, str]) -> None:
    (ROOT / ".godot").mkdir(parents=True, exist_ok=True)
    gdignore = ROOT / ".godot/.gdignore"
    if not gdignore.exists():
        gdignore.write_text("\n")
    (ROOT / STAMP).write_text(json.dumps({"meta_fp": meta_fp, "asset_opts": asset_opts}))


def populate_cache(meta_fp: str) -> None:
    """Stores this checkout's imported assets and metadata in the shared XDG cache using CoW copies."""
    cache = cache_root()
    imported_dir = cache / IMPORTED
    opt_dir = cache / "options"
    imported_dir.mkdir(parents=True, exist_ok=True)
    opt_dir.mkdir(parents=True, exist_ok=True)
    to_copy: list[Path] = []
    opts_to_write: list[tuple[Path, bytes]] = []
    for options in sorted((ROOT / "assets").rglob("*.import")):
        source = options.with_suffix("")
        if not source.is_file():
            continue
        asset = source.relative_to(ROOT)
        source_md5 = md5(source.read_bytes())
        files = results(ROOT, asset, source_md5)
        if not files:
            continue
        key = md5(f"res://{asset.as_posix()}".encode())
        dst_opt = opt_dir / f"{asset.name}-{key}.import"
        wanted = options.read_bytes()
        if not cache_results(cache, asset, source_md5, wanted):
            to_copy.extend(files)
            opts_to_write.append((dst_opt, wanted))
    copy_files(ROOT, imported_dir, to_copy)
    for dst_opt, wanted in opts_to_write:
        dst_opt.write_bytes(wanted)
    meta_dir = cache / "meta" / meta_fp
    if all((ROOT / ".godot" / m).is_file() for m in META_FILES):
        copy_files(ROOT / ".godot", meta_dir, [Path(m) for m in META_FILES])


def borrow() -> tuple[int, int, dict[str, str]]:
    """Copies what other checkouts or the shared cache can offer. Returns (borrowed, missing, asset_opts)."""
    trees = other_checkouts()
    tree_opts = {tree: load_stamp(tree).get("asset_opts", {}) for tree in trees}
    cache = cache_root()
    stamp_opts = load_stamp().get("asset_opts", {})
    copies: dict[Path, list[Path]] = {}
    borrowed = 0
    missing = 0
    asset_opts: dict[str, str] = {}

    for p in sorted((ROOT / "assets").rglob("*")):
        if p.is_file() and p.suffix.lower() in IMPORTED_EXTS and not Path(f"{p}.import").is_file():
            missing += 1

    for options in sorted((ROOT / "assets").rglob("*.import")):
        source = options.with_suffix("")
        if not source.is_file():
            continue
        asset = source.relative_to(ROOT)
        rel = asset.as_posix()
        source_md5 = md5(source.read_bytes())
        wanted = options.read_bytes()
        opt_md5 = md5(wanted)
        asset_opts[rel] = opt_md5
        if results(ROOT, asset, source_md5) and stamp_opts.get(rel) == opt_md5:
            continue
        found_in: tuple[Path, list[Path]] | None = None
        for tree in trees:
            files = results(tree, asset, source_md5)
            if files and (tree / f"{asset}.import").read_bytes() == wanted and tree_opts[tree].get(rel) == opt_md5:
                found_in = (tree, files)
                break
        if found_in is None:
            cfiles = cache_results(cache, asset, source_md5, wanted)
            if cfiles:
                found_in = (cache, cfiles)
        if found_in is not None:
            copies.setdefault(found_in[0], []).extend(found_in[1])
            borrowed += 1
        else:
            missing += 1

    for src_root, files in copies.items():
        copy_files(src_root, ROOT / IMPORTED, files)
    return borrowed, missing, asset_opts


def borrow_metadata(meta_fp: str) -> bool:
    """Ensures .godot/global_script_class_cache.cfg and uid_cache.bin match meta_fp, borrowing when possible."""
    stamp = load_stamp()
    if stamp.get("meta_fp") == meta_fp and all((ROOT / ".godot" / m).is_file() for m in META_FILES):
        return True
    cache_meta = cache_root() / "meta" / meta_fp
    if all((cache_meta / m).is_file() for m in META_FILES):
        copy_files(cache_meta, ROOT / ".godot", [Path(m) for m in META_FILES])
        return True
    for tree in other_checkouts():
        if all((tree / ".godot" / m).is_file() for m in META_FILES) and metadata_fingerprint(tree) == meta_fp:
            copy_files(tree / ".godot", ROOT / ".godot", [Path(m) for m in META_FILES])
            return True
    return False


if __name__ == "__main__":
    argv = sys.argv[1:]
    force = "--force" in argv
    godot_args = [a for a in argv if a != "--force"]
    borrowed, missing, asset_opts = borrow()
    print(f"Borrowed {borrowed} imported assets from other checkouts", flush=True)
    meta_fp = metadata_fingerprint(ROOT)
    if not force and not godot_args and missing == 0 and borrow_metadata(meta_fp):
        save_stamp(meta_fp, asset_opts)
        print("All assets and metadata are up to date; skipped godot --import", flush=True)
        sys.exit(0)
    rc = subprocess.run(["godot", "--headless", "--audio-driver", "Dummy", "--path", str(ROOT), "--import", *godot_args]).returncode
    if rc == 0:
        save_stamp(meta_fp, asset_opts)
        populate_cache(meta_fp)
    sys.exit(rc)
