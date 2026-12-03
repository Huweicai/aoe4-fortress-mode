"""Reads a Fortress Mode terrain survey and lays it over the map's layout.

Run: python3 maps/tools/survey.py <fortress_survey.txt> <map> <library dir> <teams, e.g. 1,2> [out dir]
Fetch the survey from Windows with:
  scp -o HostKeyAlias=192.168.31.208 "tion@192.168.31.87:Documents/My Games/Age of Empires IV/fortress_survey.txt" .
Writes <out dir>/<map>_survey.png: heights shaded, water blue, ground no unit can stand on red, the layout's squares
outlined and every walker's track. For Terrain Lab it also prints, per specimen, the height of each terrain and
whether each ramp joins the low ground to the high ground. Needs lua, numpy and Pillow.
"""
import math
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
RAMPS = {"tt_hills_low_rolling", "tt_hills_med_rolling", "tt_hills_gentle_rolling"}
LOW = {"tt_plains", "tt_player_start_classic_plains"}


def read_survey(path):
    survey = {"H": {}, "W": {}, "P": {}, "B": {}, "players": {}, "tracks": defaultdict(list), "ends": []}
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.removeprefix("[SURVEY] ")
        kind, _, rest = line.partition(" ")
        if kind == "SURVEY":
            survey.update({k: float(v) for k, v in re.findall(r"(\w+)=([\d.]+)", rest)})
        elif kind == "PLAYER":
            fields = dict(re.findall(r"(\w+)=(\S+)", rest))
            survey["players"][int(fields["index"])] = (float(fields["x"]), float(fields["z"]), fields["ai"] == "true")
        elif kind == "H":
            row, values = rest.split(" ", 1)
            survey["H"][int(row)] = [int(v) / 10 for v in values.split()]
        elif kind in ("W", "P", "B"):
            row, values = rest.split(" ", 1)
            survey[kind][int(row)] = values
        elif kind == "AT":
            fields = dict(re.findall(r"(\w+)=(\S+)", rest))
            survey["tracks"][fields["from"], fields["kind"]].append((float(fields["x"]), float(fields["z"])))
        elif kind in ("END", "FOOTPRINT"):
            survey["ends"].append(f"{kind} {rest}")
    rows = int(survey["rows"])
    survey["height"] = np.array([survey["H"][r] for r in range(rows)])
    survey["water"] = np.array([[c == "2" for c in survey["W"][r]] for r in range(rows)])
    survey["stand"] = np.array([[c == "1" for c in survey["P"][r]] for r in range(rows)])
    return survey


def read_layout(map_name, library, size, teams):
    script = ROOT / "maps" / map_name / "assets" / "scar" / "terrainlayout" / f"{map_name}.lua"
    if not script.exists():
        script = ROOT / "maps" / map_name / f"{map_name}.lua"
    out = subprocess.run(["lua", str(ROOT / "maps" / "tests" / "preview.lua"), str(script), library, str(size), teams,
                          "1", "raw"], capture_output=True, text=True, check=True).stdout
    cells, starts = {}, {}
    for line in out.splitlines():
        r, c, terrain, player = line.split()
        cells[int(r), int(c)] = terrain
        if int(player):
            starts[int(player)] = (int(r), int(c))
    return cells, starts


def orientation(survey, starts, grid):
    """How layout squares lie in the world: the flip and swap that put the layout's starts on the real ones."""
    width = survey["width"]
    best = None
    for swap in (False, True):
        for sx in (1, -1):
            for sz in (1, -1):
                def place(r, c, swap=swap, sx=sx, sz=sz):
                    u, v = (c - 0.5) / grid - 0.5, (r - 0.5) / grid - 0.5
                    if swap:
                        u, v = v, u
                    return sx * u * width, sz * v * width
                error = sum(math.dist(place(*starts[p]), survey["players"][p][:2]) for p in starts if p in survey["players"])
                if best is None or error < best[0]:
                    best = (error, place, (swap, sx, sz))
    return best


def sample_index(survey, x, z):
    step = survey["step"]
    return int((z + survey["length"] / 2) // step), int((x + survey["width"] / 2) // step)


def samples_of(survey, place, cell_size, square):
    """Survey samples inside one layout square, inset a little from its edges."""
    x, z = place(*square)
    half = cell_size / 2 - survey["step"] / 2
    found = []
    for dz in np.arange(-half, half + 0.1, survey["step"]):
        for dx in np.arange(-half, half + 0.1, survey["step"]):
            r, c = sample_index(survey, x + dx, z + dz)
            if 0 <= r < survey["height"].shape[0] and 0 <= c < survey["height"].shape[1]:
                found.append((r, c))
    return found


def draw(survey, cells, place, grid, out):
    height, water, stand = survey["height"], survey["water"], survey["stand"]
    low, high = np.percentile(height, 1), np.percentile(height, 99)
    shade = np.clip((height - low) / max(high - low, 1e-6), 0, 1)
    image = np.stack([shade * 200 + 40] * 3, axis=-1)
    image[water] = [40, 90, 170]
    image[~stand & ~water] = image[~stand & ~water] * 0.4 + np.array([200, 30, 30]) * 0.6
    scale = 4
    picture = Image.fromarray(image.astype(np.uint8)).resize((image.shape[1] * scale, image.shape[0] * scale), Image.NEAREST)
    pen = ImageDraw.Draw(picture)

    def pixel(x, z):
        r, c = sample_index(survey, x, z)
        return c * scale + scale / 2, r * scale + scale / 2

    cell_size = survey["width"] / grid
    for (r, c), terrain in cells.items():
        if terrain in RAMPS:
            x, z = place(r, c)
            a, b = pixel(x - cell_size / 2, z - cell_size / 2), pixel(x + cell_size / 2, z + cell_size / 2)
            pen.rectangle([min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])], outline=(240, 210, 90))
    for (source, kind), track in survey["tracks"].items():
        colour = {"scout": (80, 200, 255), "villager": (120, 255, 120), "ram": (255, 160, 60)}.get(kind, (255, 255, 255))
        if len(track) > 1:
            pen.line([pixel(x, z) for x, z in track], fill=colour, width=2)
    for index, (x, z, ai) in survey["players"].items():
        px, pz = pixel(x, z)
        pen.ellipse([px - 6, pz - 6, px + 6, pz + 6], fill=(230, 70, 60) if ai else (60, 140, 255))
    picture.save(out)


def specimen_report(survey, cells, place, grid):
    """Terrain Lab: heights and standing room per terrain, and which ramps join low ground to high, per specimen."""
    lab = (ROOT / "maps" / "terrain_lab" / "terrain_lab.lua")
    if not lab.exists():
        lab = ROOT / "maps" / "terrain_lab" / "assets" / "scar" / "terrainlayout" / "terrain_lab.lua"
    text = lab.read_text()
    names = re.findall(r'^\s*\{ "([^"]+)", ', text, re.M)
    slot = int(re.search(r"local SLOT = (\d+)", text).group(1))
    columns = grid // slot
    cell_size = survey["width"] / grid
    height, stand = survey["height"], survey["stand"]
    for index, name in enumerate(names):
        top, left = (index // columns) * slot + 1, (index % columns) * slot + 1
        squares = {(r, c): cells[r, c] for r in range(top, top + slot) for c in range(left, left + slot) if (r, c) in cells}
        if not squares:
            break
        by_terrain = defaultdict(list)
        for square, terrain in squares.items():
            by_terrain[terrain] += samples_of(survey, place, cell_size, square)
        print(f"\n[{index + 1}] {name}")
        for terrain, samples in sorted(by_terrain.items()):
            h = [height[s] for s in samples]
            print(f"    {terrain:32s} height {np.median(h):6.1f} m (min {min(h):6.1f}, max {max(h):6.1f})"
                  f"  standable {np.mean([stand[s] for s in samples]):4.0%}")
        # Ramps: each connected group, tried alone, between the plains and every raised terrain it touches.
        ramp_squares = {sq for sq, t in squares.items() if t in RAMPS}
        groups = []
        while ramp_squares:
            stack, group = [ramp_squares.pop()], set()
            while stack:
                r, c = stack.pop()
                group.add((r, c))
                for n in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                    if n in ramp_squares:
                        ramp_squares.discard(n)
                        stack.append(n)
            groups.append(group)
        raised = {t for t in squares.values() if t not in LOW and t not in RAMPS}
        for label, through in [("no ramp", set())] + [(f"ramp {squares[next(iter(g))]} x{len(g)} at {sorted(g)[0]}", g) for g in groups]:
            joins = []
            for terrain in sorted(raised):
                allowed = set()
                for square, t in squares.items():
                    if t in LOW or t == terrain or square in through:
                        allowed.update(samples_of(survey, place, cell_size, square))
                start = [s for sq, t in squares.items() if t in LOW for s in samples_of(survey, place, cell_size, sq) if stand[s]]
                goal = {s for sq, t in squares.items() if t == terrain for s in samples_of(survey, place, cell_size, sq) if stand[s]}
                seen, stack = set(start), list(start)
                while stack:
                    r, c = stack.pop()
                    for n in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                        if n in allowed and n not in seen and stand[n]:
                            seen.add(n)
                            stack.append(n)
                joins.append(f"{terrain}: {'REACHED' if seen & goal else 'cut off'}")
            if joins:
                print(f"    {label}: " + ", ".join(joins))


def main():
    path, map_name, library, teams = sys.argv[1:5]
    out_dir = Path(sys.argv[5]) if len(sys.argv) > 5 else Path(".")
    survey = read_survey(path)
    cells, starts = read_layout(map_name, library, int(survey["width"]), teams)
    grid = max(r for r, _ in cells)
    error, place, how = orientation(survey, starts, grid)
    print(f"survey {survey['width']:.0f} x {survey['length']:.0f} m, layout {grid} squares; "
          f"starts off by {error / max(len(starts), 1):.0f} m on average (swap, x, z = {how})")
    for end in survey["ends"]:
        print(end)
    out = out_dir / f"{map_name}_survey.png"
    draw(survey, cells, place, grid, out)
    print(f"wrote {out}")
    if map_name == "terrain_lab":
        specimen_report(survey, cells, place, grid)


if __name__ == "__main__":
    main()
