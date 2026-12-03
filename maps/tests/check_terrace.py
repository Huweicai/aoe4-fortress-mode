"""Checks Fortress Terrace on every map size and a spread of team setups, without the game.

Run: python3 maps/tests/check_terrace.py <library dir>
Reads the layout through preview.lua, gives every square a level (plains 0, ring 1, plateau 2, each ramp halfway)
and walks it as units would: a step may climb or drop half a level, so only a ramp joins two levels.
"""
import heapq
import math
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAYOUT = HERE.parent / "fortress_terrace" / "assets" / "scar" / "terrainlayout" / "fortress_terrace.lua"
if not LAYOUT.exists():
    LAYOUT = HERE.parent / "fortress_terrace" / "fortress_terrace.lua"
METERS = 16
SIZES = [512, 640, 768, 896, 1024]
TEAMS = ["1,2", "1,1,2,2", "1,2,2,2", "1,1,2,2,2,2", "1,1,1,2,2,2", "1,2,2,2,2,2,2,2", "1,1,2,2,2,2,2,2"]
LEVEL = {"tt_plains": 0, "tt_hills_low_rolling": 0.5, "tt_plateau_standard": 1, "tt_hills_med_rolling": 1.5,
         "tt_plateau_high": 2}
# Squares that take the level of the ground round them.
FILLERS = {"tt_player_start_classic_plains", "tt_gold_large", "tt_stone_large", "tt_holy_site"}
# A start needs this many squares of its own level all round, for the town center and its resources.
START_CLEARANCE = 2
# Attackers must walk at least this many map widths (0.9 since the walled-in area was made 30% smaller) from their start to the nearest defender.
MIN_WALK = 0.9


def load(library, size, teams):
    out = subprocess.run(["lua", str(HERE / "preview.lua"), str(LAYOUT), library, str(size), teams, "1", "raw"],
                         capture_output=True, text=True, check=True).stdout
    cells, starts = {}, {}
    for line in out.splitlines():
        r, c, terrain, player = line.split()
        cells[int(r), int(c)] = terrain
        if int(player):
            assert int(player) not in starts, f"player {player} placed twice"
            starts[int(player)] = (int(r), int(c))
    return cells, starts


def levels(cells):
    level = {sq: LEVEL[t] for sq, t in cells.items() if t in LEVEL}
    unknown = {t for t in cells.values() if t not in LEVEL and t not in FILLERS}
    assert not unknown, f"no level for {unknown}"
    for (r, c), t in cells.items():
        if t in FILLERS:
            around = [level[r + dr, c + dc] for dr in (-1, 0, 1) for dc in (-1, 0, 1) if (r + dr, c + dc) in level]
            level[r, c] = max(set(around), key=around.count)
    return level


def walk(level, source, blocked=frozenset()):
    """Shortest walking distance in squares from source to every square."""
    dist = {source: 0.0}
    queue = [(0.0, source)]
    while queue:
        d, (r, c) = heapq.heappop(queue)
        if d > dist[r, c]:
            continue
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                n = (r + dr, c + dc)
                if n == (r, c) or n not in level or n in blocked or abs(level[n] - level[r, c]) > 0.5:
                    continue
                # Diagonal steps only past two open sides, as a unit cannot squeeze between cliff corners.
                if dr and dc and any(abs(level[s] - level[r, c]) > 0.5 for s in ((r + dr, c), (r, c + dc))):
                    continue
                nd = d + (math.sqrt(2) if dr and dc else 1)
                if nd < dist.get(n, math.inf):
                    dist[n] = nd
                    heapq.heappush(queue, (nd, n))
    return dist


def check(library, size, teams):
    cells, starts = load(library, size, teams)
    level = levels(cells)
    team = teams.split(",")
    players = range(1, len(team) + 1)
    assert set(starts) == set(players), f"starts {sorted(starts)} for {len(team)} players"
    defenders = [p for p in players if team[p - 1] == team[0]]
    attackers = [p for p in players if team[p - 1] != team[0]]
    problems = []
    for p in players:
        r, c = starts[p]
        want = 2 if p in defenders else 0
        ground = {level.get((r + dr, c + dc), want) for dr in range(-START_CLEARANCE, START_CLEARANCE + 1)
                  for dc in range(-START_CLEARANCE, START_CLEARANCE + 1)}
        if level[r, c] != want:
            problems.append(f"player {p} starts on level {level[r, c]}, not {want}")
        elif ground != {want}:
            problems.append(f"player {p} starts within {START_CLEARANCE} squares of another level")
    ramps = {sq for sq, v in level.items() if v % 1}
    walks = []
    for p in attackers:
        dist = walk(level, starts[p])
        nearest = min(dist.get(starts[d], math.inf) for d in defenders)
        if nearest == math.inf:
            problems.append(f"player {p} cannot reach any defender")
            continue
        walks.append(nearest * METERS)
        if nearest * METERS < MIN_WALK * size:
            problems.append(f"player {p} walks only {nearest * METERS:.0f} m")
        if any(d in walk(level, starts[p], blocked=frozenset(ramps)) for d in (starts[x] for x in defenders)):
            problems.append(f"player {p} reaches a defender without a ramp")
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
