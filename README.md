# AoE4 mods

| Folder | What |
|---|---|
| `fortress_mode/` | Fortress Mode game mode: co-op defence against AI siege waves |
| `maps/fortress_pass/` | Fortress Pass generated map: walled basins with narrow gaps |
| `maps/fortress_hill/` | Fortress Hill generated map: defenders together on a low plateau, two close ramps each |
| `maps/fortress_bridge/` | Fortress Bridge generated map: two teams on opposite shores, joined by one long, narrow land bridge |
| `maps/fortress_twin_bridge/` | Fortress Twin Bridge generated map: Fortress Bridge with two parallel bridges that do not meet |
| `maps/fortress_h/` | Fortress H generated map: defenders back to back on the crossbar of an H, attackers on both uprights |
| `maps/fortress_terrace/` | Fortress Terrace generated map: three levels parted by cliffs, a ring terrace round the defenders' plateau |
| `maps/terrain_lab/` | Terrain Lab: a test bench of terrain specimens, measured with Fortress Mode's terrain survey; not published |
| `docs/dev_handbook.md` | 开发手册：流程、日志、SCAR、地图生成、封面的坑与知识点 |
| `maps/docs/terrain_handbook.md` | 地形手册：游戏里实测的地形数据 |
| `tools/art_title.py` | Gold display lettering for covers |
| `tools/sga.py` | Lists and extracts AoE4 SGA v10 archives, e.g. the official map scripts in `Data.sga` |

Preview a map layout without the game (library extracted from `Data.sga`, `scar/terrainlayout/library`):

    lua maps/tests/preview.lua maps/fortress_pass/fortress_pass.lua <library dir> 640 1,1,2,2,2,2
