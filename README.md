# AoE4 mods

| Folder | What |
|---|---|
| `fortress_mode/` | Fortress Mode game mode: co-op defence against AI siege waves |
| `maps/fortress_pass/` | Fortress Pass generated map: walled basins with narrow gaps |
| `maps/fortress_hill/` | Fortress Hill generated map: defenders together on a low plateau, two close ramps each |
| `maps/fortress_bridge/` | Fortress Bridge generated map: two teams on opposite shores, joined by one long, narrow land bridge |
| `maps/fortress_twin_bridge/` | Fortress Twin Bridge generated map: Fortress Bridge with two bridges and a link between them |
| `maps/fortress_h/` | Fortress H generated map: defenders back to back on the crossbar of an H, attackers on both uprights |
| `tools/art_title.py` | Gold display lettering for covers |
| `tools/sga.py` | Lists and extracts AoE4 SGA v10 archives, e.g. the official map scripts in `Data.sga` |

Preview a map layout without the game (library extracted from `Data.sga`, `scar/terrainlayout/library`):

    lua maps/tests/preview.lua maps/fortress_pass/fortress_pass.lua <library dir> 640 1,1,2,2,2,2
