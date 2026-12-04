"""Draws a map layout in the style of the game's own map icons: gold line art on a dark navy cloth.

The layout is the ASCII grid printed by maps/tests/preview.lua:
  . plains   h hills   T forest   # mountains   ~ s f water   , plateau   G gold   H sacred site
  ^ terrace, one level up   A terrace, two levels up   n ramp between them; a hill touching ^ is a ramp too
  Player starts, stone and fish are left out, as on the official icons.
"""
import math
import random

import numpy as np

from PIL import Image, ImageChops, ImageDraw, ImageFilter

NAVY = (14, 22, 40)
NAVY_LIGHT = (24, 36, 62)
GOLD = (222, 178, 92)
GOLD_DARK = (150, 112, 52)
WATER = (40, 92, 150)
WATER_DEEP = (20, 48, 90)
WATER_LIGHT = (70, 124, 184)

# Drawn this many times larger, then scaled down, for smooth lines.
SUPERSAMPLE = 3


def _cloth(size, rng):
    """Dark navy with a woven texture and a soft vignette."""
    base = Image.new("RGB", (size, size), NAVY)
    noise = Image.effect_noise((size, size), 18).convert("L")
    weave = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(weave)
    step = max(3, size // 220)
    for x in range(0, size, step):
        draw.line([(x, 0), (x, size)], fill=10)
    for y in range(0, size, step):
        draw.line([(0, y), (size, y)], fill=10)
    texture = ImageChops.add(noise.point(lambda v: v // 6), weave)
    lighter = Image.new("RGB", (size, size), NAVY_LIGHT)
    base = Image.composite(lighter, base, texture.point(lambda v: min(255, v * 4)))
    vignette = Image.new("L", (size, size), 0)
    ImageDraw.Draw(vignette).ellipse([-size * 0.2, -size * 0.2, size * 1.2, size * 1.2], fill=255)
    vignette = vignette.filter(ImageFilter.GaussianBlur(size // 8))
    dark = Image.new("RGB", (size, size), (6, 10, 20))
    base = Image.composite(base, dark, vignette)
    # The faint survey lines across every official icon.
    draw = ImageDraw.Draw(base, "RGBA")
    for _ in range(5):
        x0, x1 = rng.uniform(-0.2, 1.2) * size, rng.uniform(-0.2, 1.2) * size
        draw.line([(x0, 0), (x1, size)], fill=GOLD + (34,), width=max(1, size // 900))
    return base


def _mask(rows, chars, size, smooth):
    cells = len(rows)
    cell = size / cells
    mask = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask)
    for r, line in enumerate(rows):
        for c, char in enumerate(line):
            if char in chars:
                draw.rectangle([c * cell - 1, r * cell - 1, (c + 1) * cell + 1, (r + 1) * cell + 1], fill=255)
    if smooth:
        mask = mask.filter(ImageFilter.GaussianBlur(cell * smooth)).point(lambda v: 255 if v > 128 else 0)
    return mask


def _organic(mask, cell, rng, wobble=0.9):
    """Wobbles the edges of a blocky mask so shores look drawn by hand."""
    size = mask.size[0]
    # Low-frequency noise: random values on a coarse grid, smoothly scaled up.
    coarse = max(4, int(size / cell / 1.5))
    grid = np.array([[rng.random() for _ in range(coarse)] for _ in range(coarse)]) * 255
    noise = np.asarray(Image.fromarray(grid.astype(np.uint8)).resize((size, size), Image.BICUBIC), float)
    noise = (noise - noise.mean()) / (noise.std() + 1e-6)
    soft = np.asarray(mask.filter(ImageFilter.GaussianBlur(cell * 0.45)), float) / 255
    return Image.fromarray(((soft + noise * 0.1 * wobble) > 0.5).astype(np.uint8) * 255)


def _outline(mask, width):
    grown = mask.filter(ImageFilter.MaxFilter(width | 1))
    return ImageChops.subtract(grown, mask)


def _cells(rows, chars):
    for r, line in enumerate(rows):
        for c, char in enumerate(line):
            if char in chars:
                yield r, c


def _gold_layer(image, mask, colour=GOLD, alpha=255):
    layer = Image.new("RGB", image.size, colour)
    image.paste(layer, (0, 0), mask.point(lambda v: v * alpha // 255))


def _bridges(rows):
    """Land squares that cross water: narrow strips that closing the water over them would fill.

    Returns {(row, col): horizontal}, where horizontal means the bridge runs along the row, as when water lies
    above and below it.
    """
    cells = len(rows)
    water = np.array([[char in "~sf" for char in line] for line in rows])
    reach = 3
    padded = np.pad(water, reach, constant_values=False)
    grown = np.zeros_like(water)
    for dr in range(-reach, reach + 1):
        for dc in range(-reach, reach + 1):
            grown |= padded[reach + dr:reach + dr + cells, reach + dc:reach + dc + cells]
    padded = np.pad(grown, reach, constant_values=True)
    closed = np.ones_like(water)
    for dr in range(-reach, reach + 1):
        for dc in range(-reach, reach + 1):
            closed &= padded[reach + dr:reach + dr + cells, reach + dc:reach + dc + cells]

    def near(r, c, dr, dc):
        for k in range(1, reach + 1):
            rr, cc = r + dr * k, c + dc * k
            if 0 <= rr < cells and 0 <= cc < cells and water[rr][cc]:
                return 1
        return 0

    found = {}
    for r, c in zip(*np.nonzero(closed & ~water)):
        r, c = int(r), int(c)
        found[(r, c)] = near(r, c, -1, 0) + near(r, c, 1, 0) >= near(r, c, 0, -1) + near(r, c, 0, 1)
    return found


def _components(cells):
    left, groups = set(cells), []
    while left:
        stack, group = [left.pop()], []
        while stack:
            r, c = stack.pop()
            group.append((r, c))
            for n in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if n in left:
                    left.remove(n)
                    stack.append(n)
        groups.append(group)
    return groups


def _water(image, rows, cell, rng, bridges):
    mask = _mask(rows, "~sf", image.size[0], 0)
    if not mask.getbbox():
        return
    # Bridges are drawn over the water, as on the official river maps.
    draw = ImageDraw.Draw(mask)
    for r, c in bridges:
        draw.rectangle([c * cell - 1, r * cell - 1, (c + 1) * cell + 1, (r + 1) * cell + 1], fill=255)
    mask = _organic(mask, cell, rng, wobble=0.8)
    # Lighter in open water and darker under the banks, with the cloth showing through.
    shadow = ImageChops.invert(mask).filter(ImageFilter.MaxFilter(int(cell * 0.5) | 1))
    shadow = shadow.filter(ImageFilter.GaussianBlur(cell * 0.5))
    water = Image.composite(Image.new("RGB", image.size, WATER_DEEP), Image.new("RGB", image.size, WATER), shadow)
    weave = Image.effect_noise(image.size, 40).convert("L").point(lambda v: 255 if v > 150 else 0)
    water.paste(Image.new("RGB", image.size, WATER_LIGHT), (0, 0), weave.point(lambda v: v * 50 // 255))
    image.paste(water, (0, 0), mask)
    _gold_layer(image, _outline(mask, max(3, int(cell * 0.16))))
    draw = ImageDraw.Draw(image, "RGBA")
    width = max(2, int(cell * 0.05))
    for r, c in _cells(rows, "~sf"):
        if rng.random() < 0.05:
            x, y = (c + rng.random()) * cell, (r + rng.random()) * cell
            for k in range(2):
                yy, xx = y + k * cell * 0.3, x + k * cell * 0.45
                points = [(xx + t * cell * 0.2, yy + math.sin(t * 1.3) * cell * 0.08) for t in range(9)]
                draw.line(points, fill=GOLD + (150,), width=width)


def _draw_bridges(image, bridges, cell):
    """Wooden bridges as on the official icons: two gold rails with planks across them."""
    draw = ImageDraw.Draw(image)
    rail = max(3, int(cell * 0.09))
    plank = max(2, int(cell * 0.06))
    # Bridges along columns first, so those along rows lie on top where they meet.
    for horizontal in (False, True):
        for group in _components([square for square, along_row in bridges.items() if along_row == horizontal]):
            r0, r1 = min(r for r, _ in group), max(r for r, _ in group) + 1
            c0, c1 = min(c for _, c in group), max(c for _, c in group) + 1
            if horizontal:
                x0, x1 = c0 * cell - cell * 0.4, c1 * cell + cell * 0.4
                y0, y1 = r0 * cell + cell * 0.25, r1 * cell - cell * 0.25
            else:
                x0, x1 = c0 * cell + cell * 0.25, c1 * cell - cell * 0.25
                y0, y1 = r0 * cell - cell * 0.4, r1 * cell + cell * 0.4
            draw.rectangle([x0, y0, x1, y1], fill=NAVY)
            step = cell * 0.7
            if horizontal:
                for k in range(int((x1 - x0) / step) + 1):
                    x = x0 + cell * 0.15 + k * step
                    draw.line([(x, y0), (x, y1)], fill=GOLD_DARK, width=plank)
                for y in (y0, y1):
                    draw.line([(x0, y), (x1, y)], fill=GOLD, width=rail)
            else:
                for k in range(int((y1 - y0) / step) + 1):
                    y = y0 + cell * 0.15 + k * step
                    draw.line([(x0, y), (x1, y)], fill=GOLD_DARK, width=plank)
                for x in (x0, x1):
                    draw.line([(x, y0), (x, y1)], fill=GOLD, width=rail)


def _peak(draw, x, y, height, width, line):
    left, top, right = (x - width / 2, y), (x, y - height), (x + width / 2, y)
    draw.line([left, top, right], fill=GOLD, width=line, joint="curve")
    # Hatching on the shaded side.
    for k in range(1, 7):
        t = k / 7
        sx, sy = x + width / 2 * t, y - height * (1 - t)
        draw.line([(sx, sy), (sx - width * 0.18, sy + height * 0.22)], fill=GOLD_DARK, width=max(1, line // 2))


def _mountains(image, rows, cell, rng):
    """Overlapping hand-drawn peaks, back rows first so the front ones hide them."""
    draw = ImageDraw.Draw(image)
    line = max(3, int(cell * 0.09))
    peaks = []
    for r, c in _cells(rows, "#"):
        if rng.random() < 0.3:
            peaks.append(((r + rng.uniform(0.6, 1.0)) * cell, (c + rng.uniform(0.2, 0.8)) * cell))
    for y, x in sorted(peaks):
        height, width = cell * rng.uniform(1.6, 2.4), cell * rng.uniform(1.8, 2.4)
        draw.polygon([(x - width / 2, y), (x, y - height), (x + width / 2, y)], fill=NAVY)
        _peak(draw, x, y, height, width, line)


def _plateau(image, rows, cell):
    mask = _mask(rows, ",GSH0123456789", image.size[0], 0.2)
    rim = _mask(rows, "#h", image.size[0], 0.0)
    plateau_area = ImageChops.multiply(mask, ImageChops.invert(rim))
    if not _mask(rows, ",", image.size[0], 0).getbbox():
        return
    lighter = Image.new("RGB", image.size, NAVY_LIGHT)
    image.paste(lighter, (0, 0), plateau_area.point(lambda v: v * 120 // 255))


TERRACE_LEVELS = {"^": 1, "A": 2}
# Raised ground is land, so it keeps the cloth's own hue, only lighter the higher it is: on the official icons blue is
# water, and a big blue terrace read as a sea.
TERRACE_TINTS = [(31, 43, 70), (44, 58, 90)]
# Squares drawn on the ground round them, which take its level.
TERRACE_FILLERS = "GSH0123456789"


def _ramps(rows):
    """Ramps up the terraces: n anywhere, and hills next to the first level."""
    found = set()
    for r, c in _cells(rows, "nh"):
        neighbours = [rows[rr][cc] for rr, cc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1))
                      if 0 <= rr < len(rows) and 0 <= cc < len(rows[rr])]
        if rows[r][c] == "n" or "^" in neighbours:
            found.add((r, c))
    # The rest of a ramp's hills, down to the plains.
    stack = list(found)
    while stack:
        r, c = stack.pop()
        for rr, cc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if (rr, cc) not in found and 0 <= rr < len(rows) and 0 <= cc < len(rows[rr]) and rows[rr][cc] in "nh":
                found.add((rr, cc))
                stack.append((rr, cc))
    return found


def _terrace_levels(rows, ramps):
    levels = [[TERRACE_LEVELS.get(char, 0) for char in line] for line in rows]
    for r, c in _cells(rows, TERRACE_FILLERS):
        around = [levels[rr][cc] for rr in range(r - 1, r + 2) for cc in range(c - 1, c + 2)
                  if 0 <= rr < len(rows) and 0 <= cc < len(rows[rr]) and rows[rr][cc] not in TERRACE_FILLERS]
        levels[r][c] = max(set(around), key=around.count) if around else 0
    # A ramp counts as the lower of the two levels it joins: one below the highest ground it touches.
    for group in _components(ramps):
        around = [levels[rr][cc] for r, c in group for rr, cc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1))
                  if 0 <= rr < len(levels) and 0 <= cc < len(levels[rr]) and (rr, cc) not in ramps]
        for r, c in group:
            levels[r][c] = max(max(around, default=1) - 1, 0)
    return levels


def _terraces(image, rows, cell, ramps):
    """Stepped levels as on the official cliff maps: each one lighter, with a smooth gold rim and hachures down its cliff."""
    levels = _terrace_levels(rows, ramps)
    top = max(max(line) for line in levels)
    if top == 0:
        return
    size = image.size[0]
    draw = ImageDraw.Draw(image, "RGBA")
    line = max(2, int(cell * 0.06))
    # Where the cliff gives way to a ramp, no hachures.
    ramp_mask = Image.new("L", (size, size), 0)
    pen = ImageDraw.Draw(ramp_mask)
    for r, c in ramps:
        pen.rectangle([(c - 0.6) * cell, (r - 0.6) * cell, (c + 1.6) * cell, (r + 1.6) * cell], fill=255)
    for level in range(1, top + 1):
        mask = Image.new("L", (size, size), 0)
        pen = ImageDraw.Draw(mask)
        for r, row in enumerate(levels):
            for c, value in enumerate(row):
                if value >= level:
                    pen.rectangle([c * cell - 1, r * cell - 1, (c + 1) * cell + 1, (r + 1) * cell + 1], fill=255)
        # Round off the squares' corners, so the rim runs as a drawn line rather than a staircase.
        soft = mask.filter(ImageFilter.GaussianBlur(cell * 0.55))
        mask = soft.point(lambda v: 255 if v > 128 else 0)
        # The cliff face: a dark band down from the rim, hatched across like the official icons' mountains, but not
        # where a ramp climbs. Then the level itself, lighter the higher it is, and its gold rim.
        face = ImageChops.subtract(mask.filter(ImageFilter.MaxFilter(int(cell * 0.9) | 1)), mask)
        face = ImageChops.multiply(face, ImageChops.invert(ramp_mask))
        image.paste(Image.new("RGB", image.size, (6, 10, 20)), (0, 0), face)
        hatch = Image.new("L", (size, size), 0)
        pen = ImageDraw.Draw(hatch)
        step = cell * 0.2
        for k in range(int(2 * size / step) + 2):
            x = k * step - size
            pen.line([(x, 0), (x + size, size)], fill=255, width=max(1, line // 2 + 1))
        _gold_layer(image, ImageChops.multiply(face, hatch), colour=GOLD_DARK, alpha=230)
        tint = TERRACE_TINTS[min(level, len(TERRACE_TINTS)) - 1]
        image.paste(Image.new("RGB", image.size, tint), (0, 0), mask)
        _gold_layer(image, _outline(mask, max(3, int(cell * 0.12))))
        # A faint contour line just inside the rim, as on a survey map.
        inner = mask.filter(ImageFilter.MinFilter(int(cell * 0.7) | 1))
        _gold_layer(image, _outline(inner, max(2, int(cell * 0.05))), alpha=70)


def _routes(image, rows, cell, ramps):
    """The way up, dotted: from each ramp off the plains, along the first level to the nearest ramp to the second."""
    levels = _terrace_levels(rows, ramps)
    groups = _components(ramps)
    low = [g for g in groups if all(levels[r][c] == 0 for r, c in g)]
    high = {sq for g in groups if all(levels[r][c] == 1 for r, c in g) for sq in g}
    draw = ImageDraw.Draw(image, "RGBA")
    for group in low:
        previous = {sq: None for sq in group}
        queue = list(group)
        end = None
        while queue and end is None:
            square = queue.pop(0)
            r, c = square
            for n in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if n in previous or not (0 <= n[0] < len(levels) and 0 <= n[1] < len(levels[n[0]])):
                    continue
                if n in high:
                    previous[n], end = square, n
                    break
                if levels[n[0]][n[1]] == 1 and n not in ramps:
                    previous[n] = square
                    queue.append(n)
        path = []
        while end is not None:
            path.append(((end[1] + 0.5) * cell, (end[0] + 0.5) * cell))
            end = previous[end]
        # Dots along the way, with a chevron every few pointing on.
        for k in range(len(path) - 1, 0, -1):
            (x0, y0), (x1, y1) = path[k], path[k - 1]
            radius = cell * 0.14
            draw.ellipse([x0 - radius, y0 - radius, x0 + radius, y0 + radius], fill=GOLD + (210,))
            if k % 3 == 0:
                dx, dy = (x1 - x0) / cell, (y1 - y0) / cell
                tip = (x0 + dx * cell * 0.5, y0 + dy * cell * 0.5)
                back = cell * 0.42
                draw.line([(tip[0] - dx * back - dy * back, tip[1] - dy * back + dx * back), tip,
                           (tip[0] - dx * back + dy * back, tip[1] - dy * back - dx * back)],
                          fill=GOLD + (230,), width=max(2, int(cell * 0.12)), joint="curve")


def _draw_ramps(image, ramps, cell):
    """Ramps as flights of steps: gold rails up the slope and treads across it."""
    draw = ImageDraw.Draw(image)
    rail = max(3, int(cell * 0.09))
    tread = max(2, int(cell * 0.06))
    for group in _components(ramps):
        r0, r1 = min(r for r, _ in group), max(r for r, _ in group) + 1
        c0, c1 = min(c for _, c in group), max(c for _, c in group) + 1
        x0, y0, x1, y1 = c0 * cell, r0 * cell, c1 * cell, r1 * cell
        draw.rectangle([x0, y0, x1, y1], fill=NAVY_LIGHT)
        # The slope climbs across the ramp's short side, so the treads run along its long side.
        across_rows = (c1 - c0) >= (r1 - r0)
        steps = 4
        for k in range(1, steps):
            if across_rows:
                y = y0 + (y1 - y0) * k / steps
                draw.line([(x0, y), (x1, y)], fill=GOLD_DARK, width=tread)
            else:
                x = x0 + (x1 - x0) * k / steps
                draw.line([(x, y0), (x, y1)], fill=GOLD_DARK, width=tread)
        for a, b in (((x0, y0), (x0, y1)), ((x1, y0), (x1, y1))) if across_rows else (((x0, y0), (x1, y0)), ((x0, y1), (x1, y1))):
            draw.line([a, b], fill=GOLD, width=rail)


def _hills(image, rows, cell, rng):
    draw = ImageDraw.Draw(image)
    line = max(2, int(cell * 0.05))
    for r, c in _cells(rows, "h"):
        x, y = (c + 0.5) * cell, (r + 0.6) * cell
        w = cell * rng.uniform(0.7, 1.0)
        draw.arc([x - w / 2, y - cell * 0.35, x + w / 2, y + cell * 0.35], 200, 340, fill=GOLD, width=line)
        for k in range(3):
            hx = x + w * (0.05 + k * 0.1)
            draw.line([(hx, y - cell * 0.08), (hx + cell * 0.08, y + cell * 0.06)], fill=GOLD_DARK, width=max(1, line // 2))


def _broadleaf(draw, x, y, size, line):
    radius = size * 0.36
    draw.ellipse([x - radius, y - size * 0.95, x + radius, y - size * 0.25], outline=GOLD, width=line)
    draw.line([(x, y - size * 0.25), (x, y)], fill=GOLD, width=line)


def _conifer(draw, x, y, size, line):
    w = size * 0.28
    draw.line([(x - w, y - size * 0.22), (x, y - size), (x + w, y - size * 0.22), (x - w, y - size * 0.22)],
              fill=GOLD, width=line, joint="curve")
    draw.line([(x, y - size * 0.22), (x, y)], fill=GOLD, width=line)


def _near(square, squares, reach=2):
    r, c = square
    return any((r + dr, c + dc) in squares for dr in range(-reach, reach + 1) for dc in range(-reach, reach + 1))


def _trees(image, rows, cell, rng, bridges):
    """Small groves of mixed outline trees, as on the official icons, back trees first."""
    draw = ImageDraw.Draw(image)
    line = max(2, int(cell * 0.07))
    trees = []
    groves = list(_cells(rows, "T"))
    # The official icons scatter a few groves over open ground as well.
    groves += [square for square in _cells(rows, ".^A") if not _near(square, bridges) and rng.random() < 0.012]
    for r, c in groves:
        for _ in range(rng.choice((2, 2, 3))):
            trees.append(((r + rng.uniform(0.3, 1.2)) * cell, (c + rng.uniform(-0.4, 1.4)) * cell, rng.random() < 0.5))
    for y, x, broad in sorted(trees):
        size = cell * rng.uniform(1.2, 1.5)
        (_broadleaf if broad else _conifer)(draw, x, y, size, line)


def _grass(image, rows, cell, rng, bridges):
    draw = ImageDraw.Draw(image, "RGBA")
    line = max(2, int(cell * 0.05))
    for r, c in _cells(rows, ".,^A"):
        if (r, c) not in bridges and rng.random() < 0.035:
            x, y = (c + rng.random()) * cell, (r + rng.random()) * cell
            for dx, h in ((-0.16, 0.2), (0, 0.3), (0.16, 0.2)):
                draw.line([(x + dx * cell * 0.4, y), (x + dx * cell, y - h * cell)], fill=GOLD + (200,), width=line)


def _gold(draw, x, y, cell):
    """Three stacked gold bars, as on the official icons."""
    bar_w, bar_h = cell * 0.42, cell * 0.22
    for bx, by in ((-0.5, 0), (0.5, 0), (0, -1)):
        cx, cy = x + bx * bar_w * 1.02, y + by * bar_h * 1.05
        poly = [(cx - bar_w / 2, cy + bar_h / 2), (cx + bar_w / 2, cy + bar_h / 2),
                (cx + bar_w * 0.35, cy - bar_h / 2), (cx - bar_w * 0.35, cy - bar_h / 2)]
        draw.polygon(poly, fill=(236, 186, 60), outline=(120, 84, 20))


def _shrine(draw, x, y, cell):
    """A sacred site as the official icons draw it: a flat two-tier plinth with a torch, its rays and a small flag."""
    line = max(2, int(cell * 0.06))
    draw.rectangle([x - cell * 0.6, y + cell * 0.14, x + cell * 0.6, y + cell * 0.34], fill=NAVY, outline=GOLD, width=line)
    draw.rectangle([x - cell * 0.42, y - cell * 0.02, x + cell * 0.42, y + cell * 0.14], fill=NAVY, outline=GOLD, width=line)
    for px in (-0.45, 0.45):
        draw.line([(x + cell * px, y + cell * 0.14), (x + cell * px, y + cell * 0.34)], fill=GOLD, width=max(1, line // 2))
    top = y - cell * 0.85
    draw.line([(x, y - cell * 0.02), (x, top)], fill=GOLD, width=line)
    draw.polygon([(x, top + cell * 0.12), (x + cell * 0.3, top + cell * 0.22), (x, top + cell * 0.32)], fill=GOLD)
    flame = top - cell * 0.12
    draw.ellipse([x - cell * 0.07, flame - cell * 0.1, x + cell * 0.07, flame + cell * 0.08], fill=(255, 226, 150))
    for angle in range(-170, 10, 20):
        dx, dy = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        draw.line([(x + dx * cell * 0.17, flame + dy * cell * 0.17), (x + dx * cell * 0.3, flame + dy * cell * 0.3)],
                  fill=GOLD, width=max(1, line // 2))


def draw_map(rows, size, seed=7):
    """Returns a square RGB image of the layout, size pixels wide."""
    rng = random.Random(seed)
    # Large images need less supersampling for smooth lines, and the full amount would take minutes.
    big = size * max(1, min(SUPERSAMPLE, 3000 // size))
    cell = big / len(rows)
    bridges = _bridges(rows)
    image = _cloth(big, rng)
    ramps = _ramps(rows)
    # Ramps are drawn as steps, not as hills.
    rows = ["".join("r" if (r, c) in ramps else char for c, char in enumerate(line)) for r, line in enumerate(rows)]
    _plateau(image, rows, cell)
    _terraces(image, rows, cell, ramps)
    _draw_ramps(image, ramps, cell)
    _routes(image, rows, cell, ramps)
    _grass(image, rows, cell, rng, bridges)
    _water(image, rows, cell, rng, bridges)
    _draw_bridges(image, bridges, cell)
    _mountains(image, rows, cell, rng)
    _hills(image, rows, cell, rng)
    _trees(image, rows, cell, rng, bridges)
    draw = ImageDraw.Draw(image)
    for r, c in _cells(rows, "G"):
        _gold(draw, (c + 0.5) * cell, (r + 0.6) * cell, cell * 2.2)
    for r, c in _cells(rows, "H"):
        # The torch and its rays reach three squares up: one near the top edge is drawn a little lower, so it is not cut off.
        _shrine(draw, (c + 0.5) * cell, max((r + 0.5) * cell, cell * 3.2), cell * 2.4)
    return image.resize((size, size), Image.LANCZOS)
