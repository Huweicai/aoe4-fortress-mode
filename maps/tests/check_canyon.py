"""Checks Fortress Canyon on every map size and a spread of team setups, without the game.

Run: python3 maps/tests/check_canyon.py <library dir>
Reads the layout through preview.lua, gives every square a level (plains and canyon 0, highland 1, ramps halfway)
and walks it as units would: a step may climb or drop half a level, so only a ramp joins the two.
"""
import math
import sys
from pathlib import Path

import check_terrace as terrace

HERE = Path(__file__).resolve().parent
terrace.LAYOUT = HERE.parent / "fortress_canyon" / "assets" / "scar" / "terrainlayout" / "fortress_canyon.lua"
if not terrace.LAYOUT.exists():
    terrace.LAYOUT = HERE.parent / "fortress_canyon" / "fortress_canyon.lua"
terrace.LEVEL = {"tt_plains": 0, "tt_hills_low_rolling": 0.5, "tt_plateau_standard": 1}
METERS = terrace.METERS
SIZES = terrace.SIZES
TEAMS = terrace.TEAMS
CANYON_WIDTH = 3
START_CLEARANCE = 2
# A piece of highland smaller than this is a stub the game may not raise cleanly.
MIN_HIGHLAND_PIECE = 12


def pieces(squares):
    """Splits squares into groups joined side by side."""
    left, groups = set(squares), []
    while left:
        stack, group = [left.pop()], set()
        while stack:
            r, c = stack.pop()
            group.add((r, c))
            for n in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if n in left:
                    left.remove(n)
                    stack.append(n)
        groups.append(group)
    return groups


def check(library, size, teams):
    cells, starts = terrace.load(library, size, teams)
    level = terrace.levels(cells)
    n = max(r for r, _ in level)
    team = teams.split(",")
    players = range(1, len(team) + 1)
    assert set(starts) == set(players), f"starts {sorted(starts)} for {len(team)} players"
    defenders = [p for p in players if team[p - 1] == team[0]]
    attackers = [p for p in players if team[p - 1] != team[0]]
    highland = {sq for sq, v in level.items() if v == 1}
    ramps = {sq for sq, v in level.items() if v == 0.5}
    columns = sorted({c for _, c in highland})
    canyon = {(r, c) for (r, c), v in level.items() if v == 0 and columns[0] <= c <= columns[-1]}
    problems = []

    # The highland runs edge to edge, ends on the middle line, and is all in solid pieces.
    if columns[-1] != n // 2:
        problems.append(f"highland ends on column {columns[-1]}, not the middle line {n // 2}")
    for c in columns:
        floor = sum(1 for r in range(1, n + 1) if (r, c) in canyon)
        if floor < CANYON_WIDTH:
            problems.append(f"canyon only {floor} squares wide in column {c}")
    for (r, c), t in cells.items():
        if t in ("tt_gold_large", "tt_stone_large") and any(
                level.get((r + dr, c + dc)) != 1 for dr in (-1, 0, 1) for dc in (-1, 0, 1)):
            problems.append(f"{t} at {r},{c} is not inside a highland")
    holy = [sq for sq, t in cells.items() if t == "tt_holy_site"]
    sides = sorted("canyon" if sq in canyon else "west" if sq[1] < columns[0] else "east" for sq in holy)
    if sides != ["canyon", "east", "west"]:
        problems.append(f"sacred sites on {sides}, not one each on the west, the east and in the canyon")
    for sq in holy:
        if min(max(abs(sq[0] - s[0]), abs(sq[1] - s[1])) for s in starts.values()) < 5:
            problems.append(f"sacred site at {sq} within 5 squares of a start")
    small = [len(g) for g in pieces(highland) if len(g) < MIN_HIGHLAND_PIECE]
    if small:
        problems.append(f"highland stubs of {small} squares")

    for p in players:
        r, c = starts[p]
        west = p in defenders
        if (c < columns[0]) != west or level[r, c] != 0:
            problems.append(f"player {p} starts on the wrong side or off the plains")
        near = {level.get((r + dr, c + dc), 0) for dr in range(-START_CLEARANCE, START_CLEARANCE + 1)
                for dc in range(-START_CLEARANCE, START_CLEARANCE + 1)}
        if near != {0}:
            problems.append(f"player {p} starts within {START_CLEARANCE} squares of a cliff or ramp")
    for a in starts:
        for b in starts:
            if a < b and max(abs(starts[a][0] - starts[b][0]), abs(starts[a][1] - starts[b][1])) < 5:
                problems.append(f"players {a} and {b} start only {starts[a]} / {starts[b]} apart")

    walks = []
    for p in attackers:
        dist = terrace.walk(level, starts[p])
        nearest = min(dist.get(starts[d], math.inf) for d in defenders)
        if nearest == math.inf:
            problems.append(f"player {p} cannot reach any defender")
            continue
        walks.append(nearest * METERS)
        if any(starts[d] in terrace.walk(level, starts[p], blocked=frozenset(canyon)) for d in defenders):
            problems.append(f"player {p} reaches a defender without the canyon")
        if not any(sq in dist for sq in highland):
            problems.append(f"player {p} can never reach the highland")
        if any(sq in terrace.walk(level, starts[p], blocked=frozenset(ramps)) for sq in highland):
            problems.append(f"player {p} reaches the highland without our ramps")
    for d in defenders:
        if not any(sq in terrace.walk(level, starts[d]) for sq in highland):
            problems.append(f"defender {d} cannot climb the highland")
    return problems, walks


def main():
    library = sys.argv[1]
    failed = 0
    for size in SIZES:
        for teams in TEAMS:
            problems, walks = check(library, size, teams)
            span = f"{min(walks):.0f}-{max(walks):.0f} m" if walks else "-"
            print(f"{'FAIL' if problems else 'PASS'} {size} m, teams {teams}: attackers walk {span}")
            for problem in problems:
                print("     " + problem)
            failed += bool(problems)
    if failed:
        sys.exit(f"{failed} failed")
    print("ALL OK")


if __name__ == "__main__":
    main()
