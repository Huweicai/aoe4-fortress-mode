"""Fills a Generated Map project made in the Content Editor with this repo's layout script, lobby texts and cover.

Run: python3 maps/tools/install_project.py <map>   e.g. fortress_bridge
The editor project must exist on the Windows machine as Documents\\<map> (New Mod > Generated Map > Basic).
The first run copies the editor's project files into maps/<map>/ and moves the layout script to where the editor
wants it; every run then writes the lobby texts and pushes the script, texts and cover back.
"""
import csv
import io
import re
import subprocess
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HOST = ["-o", "HostKeyAlias=192.168.31.208"]
REMOTE = "tion@192.168.31.87"

# The name shown in the lobby and the Mod Hub; written here rather than taken from the editor, where it is typed by hand.
TITLES = {
    "fortress_h": "H 型要塞 · Fortress H",
    "fortress_bridge": "长桥要塞 · Fortress Bridge",
    "fortress_hill": "山顶要塞 · Fortress Hill",
    "fortress_pass": "隘口要塞 · Fortress Pass",
    "fortress_twin_bridge": "双桥要塞 · Fortress Twin Bridge",
    "fortress_terrace": "盘山要塞 · Fortress Terrace",
    "fortress_canyon": "峡谷要塞 · Fortress Canyon",
    "terrain_lab": "地形试验场 · Terrain Lab",
}
# Tags under the map in the lobby, from map_gen\map_gen_ui_characteristic, as the official maps use them.
CHARACTERISTICS = {
    "fortress_h": ["choke_point", "limited_naval", "more_gold", "more_stone"],
    "fortress_bridge": ["choke_point", "lanes", "limited_naval"],
    "fortress_hill": ["choke_point", "limited_naval", "more_gold", "more_stone"],
    "fortress_pass": ["choke_point", "limited_naval", "more_gold", "more_stone"],
    "fortress_twin_bridge": ["choke_point", "lanes", "limited_naval"],
    "fortress_terrace": ["choke_point", "limited_naval", "more_gold", "more_stone"],
    "fortress_canyon": ["choke_point", "limited_naval", "more_gold", "more_stone"],
    "terrain_lab": ["limited_naval"],
}
PLAYSTYLE_TAGS = ["casual"]
# Maps whose layout script places its own sacred sites. The Basic template also places a set of its own, by map size,
# on top of them: Fortress Canyon's three became six. An empty score map for the holy_sites group stops that, as the
# template does for groups it leaves out, such as deep water fish.
SCRIPTED_HOLY_SITES = {"fortress_canyon"}
# Mod description, two lobby notes and the lobby description, each in Chinese then English, in the voice of the
# official maps.
TEXTS = {
    "fortress_h": (
        "一座 H 形的狭长高地，上下两片深湖把它与两侧隔开，只有两道窄隘口相通。 / A narrow highland shaped like an H, cut off by two deep lakes, with only two narrow passes to the lands on either side.",
        "1 号位所在的队伍出生在横梁上 / The team of the first player starts on the crossbar",
        "两道隘口穿过低矮的山脊，易守难攻 / Both passes cut through a low ridge and are easy to hold",
        "横梁上下是两片深湖，湖中鱼群丰富；两端各有一道穿过山脊的窄隘口。守住隘口，便守住了整片高地。 / Two deep lakes rich in fish lie above and below the crossbar, and a narrow pass through a low ridge opens at each end. Hold the passes and the highland is yours.",
    ),
    "fortress_bridge": (
        "两岸隔着深水相望，唯一的通道是一座狭长的陆桥。 / Two shores face each other across deep water, joined only by one long, narrow land bridge.",
        "1 号位所在的队伍在左岸 / The team of the first player starts on the left shore",
        "战舰停在桥侧，能覆盖大半座桥 / Warships beside the bridge can reach most of its length",
        "一座狭长的陆桥横跨深水，是两岸之间唯一的通路。桥两侧的水域与浅滩让海军同样举足轻重，桥中央的圣地更是必争之地。 / A long, narrow land bridge across deep water is the only way between the shores. The waters on either side make a navy just as decisive, and the sacred site at its middle is fiercely contested.",
    ),
    "fortress_twin_bridge": (
        "两岸隔着深水相望，只有两座平行的长桥相连。 / Two shores face each other across deep water, joined only by two parallel long bridges.",
        "1 号位所在的队伍在左岸 / The team of the first player starts on the left shore",
        "两座桥互不相通，过了河才能换路 / The bridges do not meet: armies change bridge only on land",
        "两座长桥横跨深水，彼此隔水相望，各有一座圣地坐落在桥的正中。两路同时告急时，兵力如何分配决定了胜负。 / Two long bridges cross the deep water side by side, each with a sacred site at its middle. When both come under attack at once, how the army is split decides the battle.",
    ),
    "fortress_hill": (
        "一座平缓的小山被护城河环绕，只有几座陆桥通往山顶。 / A gentle hill ringed by a moat, reached only by a few land bridges.",
        "人数较少的队伍出生在山顶 / The smaller team starts on the hill",
        "每段护城河上有两座相邻的陆桥 / Each side of the moat has a pair of close land bridges",
        "护城河环绕着中央的小山，山顶资源充足，四角是开阔的平原。陆桥是上山的唯一道路，攻守都围绕它们展开。 / A moat surrounds the hill in the middle, rich in resources, with open plains in the corners. The land bridges are the only way up, and every fight turns on them.",
    ),
    "fortress_terrace": (
        "三层台地层层叠起，只靠悬崖分隔，像一条盘山公路。 / Three levels of ground stacked one above the other, parted only by cliffs, like a mountain road.",
        "1 号位所在的队伍出生在最高的台地上 / The team of the first player starts on the highest level",
        "环道被高台截成两半，每半只有一道坡通往高台 / The plateau cuts the ring terrace in two, each half with one ramp up",
        "平原上的一道坡通往环绕高台的环道，环道走过两条边才到另一道坡，坡上便是高台。整条环道都在高台悬崖之下。 / A ramp from the plains climbs onto the ring terrace round the plateau, and only after two sides of it does a second ramp lead on up. All the way, the ring runs below the plateau's cliffs.",
    ),
    "fortress_canyon": (
        "两块高地夹着一条蜿蜒的窄峡谷，高地只能从一侧登上。 / Two highlands with a narrow, winding canyon between them, climbed only from one side.",
        "1 号位所在的队伍在西边，南北两块高地都归西边 / The team of the first player starts in the west, which holds both highlands",
        "高地东端是绝壁，东边只能穿过峡谷 / The highlands end in sheer cliffs in the east: from there the only way is the canyon",
        "地图以中线为界。西边的平原连着南北两块高地，高地之间是一条约 48 米宽的 S 形峡谷，出口处略微张开。东边的大平原上只有峡谷一条路通往西边，全程都在两侧悬崖之下。两边平原和峡谷正中各有一座圣地。 / The map is split down the middle. The western plains lead up onto two highlands, north and south, with an S-shaped canyon about 48 m wide between them that opens a little at its western end. From the broad eastern plains the canyon is the only way west, and all of it runs below the cliffs on either side. There is a sacred site on each side's plains and one halfway along the canyon.",
    ),
    "terrain_lab": (
        "测试用地图：一格一种地形，用来测量悬崖、坡道、水和山在游戏里的真实样子。 / A test map: one kind of terrain per slot, to measure what cliffs, ramps, water and mountains really look like in the game.",
        "配合堡垒模式的地形采集选项使用 / Use with Fortress Mode's Terrain Survey option",
        "玩家出生在地图底部一排 / Players start in a row along the bottom",
        "测试用地图，不适合正常对局。 / A map for testing, not for playing.",
    ),
    "fortress_pass": (
        "北方的盆地被护城河环绕，每座盆地只有一座陆桥通往南方平原。 / Moated basins in the north, each with a single land bridge to the plains in the south.",
        "人数较少的队伍出生在北方盆地 / The smaller team starts in the northern basins",
        "相邻盆地之间有小桥相通 / Small bridges link neighbouring basins",
        "每座盆地被护城河包围，只有一座陆桥通向南方的开阔平原，盆地之间有小桥相连。 / Each basin is ringed by a moat with one land bridge to the open plains in the south, and small bridges link the basins.",
    ),
}
PROJECT_FILES = ["{m}.aoe4mod", "assets/mod.rdo", "assets/_default.burnproj", "assets/attrib/{m}.xml",
                 "assets/attrib/instances/map_gen/map_gen_layout/{m}.xml", "assets/locdb/{m}_en.csv"]


def scp(source, target):
    subprocess.run(["scp", "-q", *HOST, source, target], check=True)


def fetch_project(name, project):
    for pattern in PROJECT_FILES:
        rel = pattern.format(m=name)
        local = project / rel
        if not local.exists():
            local.parent.mkdir(parents=True, exist_ok=True)
            scp(f"{REMOTE}:Documents/{name}/{rel}", str(local))
    script = project / "assets" / "scar" / "terrainlayout" / f"{name}.lua"
    if not script.exists():
        script.parent.mkdir(parents=True, exist_ok=True)
        (project / f"{name}.lua").rename(script)


def mod_guid(project, name):
    text = (project / "assets" / "attrib" / f"{name}.xml").read_text(encoding="utf-8-sig")
    return text.split('guid="', 1)[1].split('"', 1)[0]


def write_texts(project, name, guid):
    title = TITLES[name]
    description, note1, note2, long_text = TEXTS[name]
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\r\n")
    writer.writerow(["ID", "Pipeline", "PipelineStage", "Notes", "TranslationNotes", "Tags", "Text"])
    for row in (("1", "Mod name.", title), ("2", "Mod description.", description), ("3", "Map name.", title),
                ("4", "Lobby note.", note1), ("5", "Lobby note.", note2), ("6", "Lobby description.", long_text)):
        writer.writerow([row[0], "", "", row[1], "", "", row[2]])
    with open(project / "assets" / "locdb" / f"{name}_en.csv", "w", encoding="utf-8-sig", newline="") as target:
        target.write(out.getvalue())

    layout = project / "assets" / "attrib" / "instances" / "map_gen" / "map_gen_layout" / f"{name}.xml"
    with open(layout, encoding="utf-8", newline="") as source:
        text = source.read()
    # The template's own notes and description, wherever the editor put other attributes on the tag.
    for tag, old, key in (("note", "11166241", 4), ("note", "11166242", 5), ("display_description_long", "11183792", 6)):
        text = re.sub(rf'<locstring name="{tag}" value="{old}"', f'<locstring name="{tag}" value="{key}" mod="{guid}"', text)
    newline = "\r\n" if "\r\n" in text else "\n"

    def fill(list_name, item_name, tags):
        items = "".join(
            f'\t\t\t\t<instance_reference name="{item_name}" value="map_gen\\map_gen_ui_characteristic\\{tag}" '
            f'List.ItemID="{zlib.crc32(f"{name}/{list_name}/{tag}".encode()) - 2**31}" />{newline}' for tag in tags)
        return re.sub(rf'(<list name="{list_name}">){re.escape(newline)}.*?(\t\t\t</list>)',
                      lambda m: m.group(1) + newline + items + m.group(2), text, count=1, flags=re.S)

    text = fill("characteristics", "characteristic", CHARACTERISTICS[name])
    text = fill("playstyle_tags", "playstyle_tags", PLAYSTYLE_TAGS)
    if name in SCRIPTED_HOLY_SITES:
        text, count = re.subn(r'(<group name="holy_sites">\s*<template_reference name="score_map" value="map_gen\\score_map\\option\\reference">\s*'
                              r'<instance_reference name="score_map" value=")[^"]*(")', r"\1\2", text)
        assert count == 1, "no holy_sites group in the layout"
    # The lobby icon: our own instead of the template's wrench. The editor burns ui\images into game textures.
    text = text.replace('value="map_gen_layout\\default_mod_icon"', f'value="map_gen_layout\\{name}_icon"')
    with open(layout, "w", encoding="utf-8", newline="") as target:
        target.write(text)


def push(project, name):
    pairs = [(f"assets/scar/terrainlayout/{name}.lua", f"assets/scar/terrainlayout/"),
             (f"assets/locdb/{name}_en.csv", "assets/locdb/"),
             (f"assets/attrib/instances/map_gen/map_gen_layout/{name}.xml", "assets/attrib/instances/map_gen/map_gen_layout/"),
             ("assets/mod.png", "assets/"),
             (f"assets/ui/images/map_gen_layout/{name}_icon.png", "assets/ui/images/map_gen_layout/")]
    subprocess.run(["ssh", *HOST, REMOTE, f"mkdir Documents\\{name}\\assets\\ui\\images\\map_gen_layout"],
                   capture_output=True)
    for local, remote_dir in pairs:
        scp(str(project / local), f"{REMOTE}:Documents/{name}/{remote_dir}")


def main():
    name = sys.argv[1]
    project = ROOT / "maps" / name
    fetch_project(name, project)
    write_texts(project, name, mod_guid(project, name))
    (project / "assets" / "mod.png").write_bytes((project / "publish" / "mod.png").read_bytes())
    icon = project / "assets" / "ui" / "images" / "map_gen_layout" / f"{name}_icon.png"
    icon.parent.mkdir(parents=True, exist_ok=True)
    icon.write_bytes((project / "publish" / "icon.png").read_bytes())
    push(project, name)
    print(f"{name}: installed")


if __name__ == "__main__":
    main()
