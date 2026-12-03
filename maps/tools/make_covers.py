"""Draws the Mod Hub cover and thumbnail of each map from its real layout.

Run: python3 maps/tools/make_covers.py <library dir> [map ...]
The library dir is scar/terrainlayout/library extracted from Data.sga (tools/sga.py). Needs lua, Pillow and numpy.
Writes maps/<map>/publish/cover.png (1920x1080), mod.png (the Mod Hub thumbnail) and icon.png (the lobby icon).
"""
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

import map_art

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import art_title  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
WIDTH, HEIGHT = 1920, 1080

# Each map is drawn for a match of two against four.
TEAMS = "1,1,2,2,2,2"
# The seed that gives each map a typical layout, and the title on its cover.
MAPS = {
    "fortress_h": (4, "FORTRESS H"),
    "fortress_bridge": (3, "FORTRESS BRIDGE"),
    "fortress_twin_bridge": (3, "FORTRESS TWIN BRIDGE"),
    "fortress_hill": (5, "FORTRESS HILL"),
    "fortress_pass": (2, "FORTRESS PASS"),
    "fortress_terrace": (1, "FORTRESS TERRACE"),
    "terrain_lab": (1, "TERRAIN LAB"),
}
# The art knows one kind of raised ground, drawn for ",", and one kind of hill, for "h".
ART_GLYPHS = str.maketrans({"g": ",", ";": ",", "^": ",", "m": ",", "A": ",", "n": "h", "M": "#", "X": "#",
                            "v": ".", "u": "."})
# The Mod Hub thumbnail: 16:9, no larger than other authors have published without trouble.
THUMBNAIL = (1600, 900)
# The lobby icon, as large as the official ones.
ICON = 1024


def layout(map_name, library, seed):
    # Maps that already have their editor project keep the script where the editor wants it.
    script = ROOT / "maps" / map_name / "assets" / "scar" / "terrainlayout" / f"{map_name}.lua"
    if not script.exists():
        script = ROOT / "maps" / map_name / f"{map_name}.lua"
    preview = ROOT / "maps" / "tests" / "preview.lua"
    output = subprocess.run(["lua", str(preview), str(script), library, "640", TEAMS, str(seed)],
                            check=True, capture_output=True, text=True).stdout
    return [line.translate(ART_GLYPHS) for line in output.splitlines()[1:] if line]


def cover(title, rows):
    """The map in the game's own icon style, full bleed, with the title small in the bottom right corner."""
    art = map_art.draw_map(rows, WIDTH)
    top = (WIDTH - HEIGHT) // 2
    canvas = art.crop((0, top, WIDTH, top + HEIGHT))
    margin = 56
    font = art_title._fit(title, 80, WIDTH * 0.38)
    size, width = font.size, font.getlength(title)
    # A soft shadow in the corner, just enough for the title to read over the map.
    shade = Image.new("L", (WIDTH, HEIGHT), 0)
    ImageDraw.Draw(shade).ellipse([WIDTH - width - margin * 3, HEIGHT - size * 2.2, WIDTH + margin * 2, HEIGHT + size * 1.2], fill=170)
    shade = shade.filter(ImageFilter.GaussianBlur(50))
    canvas.paste(Image.new("RGB", canvas.size, (6, 10, 20)), (0, 0), shade)
    art_title.draw_title(canvas, title, (WIDTH - margin - width / 2, HEIGHT - margin - size / 2), size, width + 1)
    return canvas


def main():
    library = sys.argv[1]
    chosen = sys.argv[2:] or list(MAPS)
    for map_name, (seed, title) in MAPS.items():
        if map_name not in chosen:
            continue
        rows = layout(map_name, library, seed)
        publish = ROOT / "maps" / map_name / "publish"
        publish.mkdir(exist_ok=True)
        image = cover(title, rows)
        image.save(publish / "cover.png", optimize=True)
        image.resize(THUMBNAIL, Image.LANCZOS).save(publish / "mod.png", optimize=True)
        map_art.draw_map(rows, ICON).save(publish / "icon.png", optimize=True)


if __name__ == "__main__":
    main()
