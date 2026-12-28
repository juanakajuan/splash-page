#!/usr/bin/env python3
"""runs.py: sums up recent runs from the logs the game writes, to see what needs balancing.

    tools/runs.py                      the last 20 runs
    tools/runs.py --last 5 --hero moth
    tools/runs.py --build a356004      only runs played on that commit
    tools/runs.py --folder /tmp/bots   logs a bot wrote with --runs=/tmp/bots

The logs hold more than this prints. Read a .jsonl file directly to follow one run moment by moment."""
import argparse
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

VERSION = 1
DATA = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
FOLDER = DATA / "godot/app_userdata/Splash Page/runs"
NOT_POWERS = {"ult", "leap", "fuse", "revive"}


class Run:
    def __init__(self, path: Path):
        self.path = path
        self.events = []
        for line in path.read_text().splitlines():
            try:
                self.events.append(json.loads(line))
            except json.JSONDecodeError:
                print(f"Skipped a broken line in {path}", file=sys.stderr)
        self.start = self.events[0] if self.events and self.events[0]["event"] == "start" else None

    def all(self, kind: str) -> list[dict]:
        return [e for e in self.events if e["event"] == kind]

    @property
    def outcome(self) -> str:
        end = self.all("end")
        return end[0]["outcome"] if end else "unfinished"

    @property
    def killer(self) -> str:
        hits = self.all("hit")
        return hits[-1]["source"] if self.outcome == "died" and hits else ""


def table(title: str, head: list[str], rows: list[list]) -> None:
    print(f"\n{title}")
    if not rows:
        print("  none")
        return
    cells = [head] + [[f"{c:.1f}" if isinstance(c, float) else str(c) for c in row] for row in rows]
    wide = [max(len(row[i]) for row in cells) for i in range(len(head))]
    for row in cells:
        print("  " + "  ".join(c.ljust(w) if i == 0 else c.rjust(w) for i, (c, w) in enumerate(zip(row, wide))))


def percent(part: float, whole: float) -> str:
    return f"{100 * part / whole:.0f}%" if whole else "-"


def show_runs(runs: list[Run]) -> None:
    rows = []
    for r in runs:
        last = r.events[-1]
        state = next((e for e in reversed(r.events) if "kills" in e), {})
        rows.append([r.start["at"], r.start["build"], r.start["hero"], r.start["printing"], sum(r.start["shop"].values()),
                     r.outcome, last["page"], round(last["t"]), state.get("level", 1), state.get("kills", 0),
                     round(sum(h["damage"] for h in r.all("hit"))), len(r.all("ult")), r.killer])
    table("RUNS", ["when", "build", "hero", "printing", "shop ranks", "outcome", "page", "seconds", "level", "KOs", "damage taken", "ults", "killed by"], rows)


def show_pages(runs: list[Run]) -> None:
    rows = []
    for page in range(1, 9):
        there = [r for r in runs if any(e["page"] == page for e in r.all("page"))]
        if not there:
            continue
        n = len(there)
        on = lambda r, kind: [e for e in r.all(kind) if e["page"] == page]
        states = [[e for e in on(r, "sample") + on(r, "hit")] for r in there]
        max_hp = [on(r, "page")[0]["max_hp"] for r in there]
        lows = [100 * min((e["hp"] for e in s), default=m) / m for s, m in zip(states, max_hp)]
        foes = [e["foes"] for r in there for e in on(r, "sample")]
        rows.append([page, n, sum(r.outcome == "died" and r.events[-1]["page"] == page for r in there),
                     sum(on(r, "page")[0]["level"] for r in there) / n,
                     sum(h["damage"] for r in there for h in on(r, "hit")) / n, f"{sum(lows) / n:.0f}%",
                     sum(foes) / max(len(foes), 1), sum(len(on(r, "ult")) for r in there) / n])
    table("PAGES (averages per run that got there)", ["page", "runs", "deaths", "level at start", "damage taken", "lowest health", "villains", "ults"], rows)


def show_taken(runs: list[Run]) -> None:
    hits, damage = Counter(), Counter()
    for r in runs:
        for h in r.all("hit"):
            hits[h["source"]] += 1
            damage[h["source"]] += h["damage"]
    deaths = Counter(r.killer for r in runs)
    total = sum(damage.values())
    table("DAMAGE TAKEN", ["source", "damage", "share", "hits", "per hit", "deaths"],
          [[s, round(d), percent(d, total), hits[s], d / hits[s], deaths[s]] for s, d in damage.most_common()])


def show_dealt(runs: list[Run]) -> None:
    keys = ("damage", "boss", "kills", "held", "expected")
    by_level = defaultdict(lambda: dict.fromkeys(keys, 0.0))
    seen = defaultdict(set)
    for r in runs:
        for page in r.all("page_end"):
            tallies = {(s, int(lv)): t for s, levels in page["dealt"].items() for lv, t in levels.items()}
            powers = {k: t for k, t in tallies.items() if k[0] not in NOT_POWERS}
            damage, held = (sum(t[k] for t in powers.values()) for k in ("damage", "held"))
            for key, t in tallies.items():
                for k in ("damage", "boss", "kills", "held"):
                    by_level[key][k] += t[k]
                if key in powers and held:
                    by_level[key]["expected"] += damage * t["held"] / held
                seen[key].add(r.path)
    total = sum(t["damage"] for t in by_level.values())
    boss = sum(t["boss"] for t in by_level.values())

    def row(name: str, count: int, t: dict) -> list:
        return [name, count, round(t["held"]) or "-", round(t["damage"]), percent(t["damage"], total), percent(t["boss"], boss), round(t["kills"]),
                round(t["damage"] / t["held"]) if t["held"] else "-", f"{t['damage'] / t['expected']:.2f}" if t["expected"] else "-"]

    head = ["source", "runs", "seconds held", "damage", "share", "boss share", "KOs", "per second", "vs even"]
    whole = []
    for source in {s for s, _ in by_level}:
        parts = [(k, t) for k, t in by_level.items() if k[0] == source]
        whole.append(row(source, len(set().union(*(seen[k] for k, _ in parts))), {k: sum(t[k] for _, t in parts) for k in keys}))
    table("DAMAGE DEALT (overkill left out. 'vs even' is a power's damage over an equal split with the others held on the same pages: 1.00 is average)",
          head, sorted(whole, key=lambda w: -w[3]))
    table("DAMAGE DEALT BY LEVEL (6 is evolved)", head,
          [row(f"{s}@{lv}", len(seen[s, lv]), t) for (s, lv), t in sorted(by_level.items()) if s not in NOT_POWERS])


def show_picks(runs: list[Run]) -> None:
    for title, kinds in (("LEVEL-UP PICKS", ("draft", "reroll")), ("EDITOR'S NOTES", ("note",))):
        offered, picked = Counter(), Counter()
        for r in runs:
            for kind in kinds:
                for e in r.all(kind):
                    offered.update(o.split("@")[0] for o in e["offers"])
                    if e["picked"]:
                        picked[e["picked"].split("@")[0]] += 1
        table(title, ["id", "offered", "picked", "rate"],
              [[i, n, picked[i], percent(picked[i], n)] for i, n in sorted(offered.items(), key=lambda p: -picked[p[0]] / p[1])])


def show_healing(runs: list[Run]) -> None:
    healed = Counter()
    for r in runs:
        for page in r.all("page_end"):
            healed.update(page["healed"])
    table("HEALING (overheal left out)", ["source", "health", "per run"], [[s, round(h), h / len(runs)] for s, h in healed.most_common()])


def main() -> int:
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("--last", type=int, default=20)
    ask.add_argument("--hero")
    ask.add_argument("--build", help="the start of a commit hash")
    ask.add_argument("--folder", type=Path, default=FOLDER)
    args = ask.parse_args()
    runs = []
    for path in args.folder.glob("*.jsonl"):
        run = Run(path)
        if run.start is None or run.start["version"] != VERSION:
            print(f"Skipped {path}: not a version {VERSION} log", file=sys.stderr)
        elif args.hero in (None, run.start["hero"]) and run.start["build"].startswith(args.build or ""):
            runs.append(run)
    runs = sorted(runs, key=lambda r: r.start["at"])[-args.last:] if args.last > 0 else []
    if not runs:
        print(f"No matching runs in {args.folder}")
        return 1
    print(f"{len(runs)} runs from {args.folder}")
    for show in (show_runs, show_pages, show_taken, show_dealt, show_picks, show_healing):
        show(runs)
    return 0


if __name__ == "__main__":
    sys.exit(main())
