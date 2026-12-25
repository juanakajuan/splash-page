#!/usr/bin/env python3
"""import.py: imports the assets for this checkout. Use it instead of `godot --import`.

Importing from nothing takes minutes of CPU and several GB of memory, nearly all of it compressing textures that
another worktree has already compressed. So this first borrows every result that was made from the very same picture
and options, then lets Godot check them and import what is left."""
import hashlib
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IMPORTED = Path(".godot/imported")


def md5(data: bytes) -> str:
    return hashlib.md5(data).hexdigest()


def other_checkouts() -> list[Path]:
    listing = subprocess.run(["git", "worktree", "list", "--porcelain"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    trees = [Path(line.removeprefix("worktree ")) for line in listing.splitlines() if line.startswith("worktree ")]
    return [tree for tree in trees if tree != ROOT and (tree / IMPORTED).is_dir()]


def results(tree: Path, asset: Path, source_md5: str) -> list[Path]:
    """The imported files a checkout holds for an asset, or none if they are missing or came from a different version of it."""
    record = IMPORTED / f"{asset.name}-{md5(f'res://{asset.as_posix()}'.encode())}.md5"
    try:
        if f'source_md5="{source_md5}"' not in (tree / record).read_text():
            return []
        options = (tree / f"{asset}.import").read_text()
    except OSError:
        return []
    found = re.search(r"^dest_files=\[(.*)\]$", options, re.M)
    files = [Path(name) for name in re.findall(r'"res://([^"]+)"', found[1])] if found else []
    if not files or not all(f.parent == IMPORTED and (tree / f).is_file() for f in files):
        return []
    return [*files, record]


def borrow() -> int:
    """Copies what other checkouts can offer. Returns how many assets that covered."""
    trees = other_checkouts()
    copies: dict[Path, list[Path]] = {}
    assets = 0
    for options in sorted((ROOT / "assets").rglob("*.import")):
        source = options.with_suffix("")
        if not source.is_file():
            continue
        asset, source_md5, wanted = source.relative_to(ROOT), md5(source.read_bytes()), options.read_bytes()
        if results(ROOT, asset, source_md5):
            continue
        for tree in trees:
            files = results(tree, asset, source_md5)
            if files and (tree / f"{asset}.import").read_bytes() == wanted:
                copies.setdefault(tree, []).extend(files)
                assets += 1
                break
    (ROOT / IMPORTED).mkdir(parents=True, exist_ok=True)
    for tree, files in copies.items():
        # Copy-on-write where the disk can do it, so the copies take no space either.
        subprocess.run(["cp", "--reflink=auto", "-t", str(ROOT / IMPORTED), "--", *(str(tree / f) for f in files)], check=True)
    return assets


if __name__ == "__main__":
    print(f"Borrowed {borrow()} imported assets from other checkouts", flush=True)
    sys.exit(subprocess.run(["godot", "--headless", "--audio-driver", "Dummy", "--path", str(ROOT), "--import", *sys.argv[1:]]).returncode)
