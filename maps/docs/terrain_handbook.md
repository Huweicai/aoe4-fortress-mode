# 地形手册

做地图前先查这里。每条结论注明来源：**实测**（游戏里量过）、**官方**（官方地图脚本这么写）、**踩坑**（我们翻过车）。

## 工作流程

1. 写布局脚本，用 `maps/tests/preview.lua` 看 ASCII 图。
2. 有专用检查的地图跑检查（例如 `maps/tests/check_terrace.py`），覆盖所有地图尺寸和队伍人数。
3. 进游戏时开堡垒模式的 **地形采集**（开发者模式启动时会自动开启），开局后等约 15 秒。
4. 取回 `Documents\My Games\Age of Empires IV\fortress_survey.txt`，用 `maps/tools/survey.py` 出图和报告。

## 采集数据说明

| 行 | 内容 |
|---|---|
| `H` | 每 4 米一个点的地面高度（分米） |
| `W` | 0 天空、1 陆地、2 水 |
| `P` | 1 = 村民能站的地方。悬崖、山、树、建筑都是 0 |
| `B` | 每 16 米一个点，1 = 能放房子 |
| `FOOTPRINT` | 城镇中心、房子、兵营、靶场、马厩、哨塔、城堡各在空地上造一个，量出东西向、南北向多宽（含村民身位，先量一次空地作为基准） |
| `AT` / `END` | 侦察兵、村民、冲车从每个 AI 出生点走向最近玩家的实际路线 |

- 文件写在 `userdata:`，也就是 `Documents\My Games\Age of Empires IV\`，路径来自游戏 exe 里的字符串。写不进去时改写 `scarlog:`。
- SCAR 的 `print` 在非开发模式下不进 `warnings.log`。

## 已知结论

| 结论 | 来源 |
|---|---|
| 深水 `tt_ocean` 紧挨着 `tt_mountains_small`，会把水位抬高、淹没旁边的陆地。山至少离水 2 格 | 踩坑（H 型） |
| 16 米一格时，水上的陆桥 3 格宽会被淹掉，4 格可以走 | 踩坑（H 型） |
| 高山会让镜头上下跳 | 踩坑（隘口、H 型） |
| 树林或悬崖贴着水时，会在岸边留出一条能走的窄带 | 踩坑（隘口、山顶） |
| `SetCustomCoarseGrid(16)` 在 768 米地图上得到 47 格，每格约 16.3 米 | 实测（预览） |
| 悬崖 = `tt_plateau_standard` 直接挨着 `tt_plains`；坡道 = 中间放 `tt_hills_low_rolling` | 官方（蒙古高原，33 米一格） |
| 坡道 = 把悬崖边一格和它外面一圈都换成 `tt_hills_low_rolling_cliffsanity`；悬崖用 `tt_plateau_low_fine_grid` | 官方（Cliffsanity，约 8 米一格） |
| 平地被 4 面悬崖围住时会变成死坑，官方会把其中一面改成小山 | 官方（蒙古高原） |
| 第三方的"蒙古高原-双隘口"只改了渡口数量，悬崖写法和官方一样 | 对比代码 |

## 待地形试验场实测

- 各种台地（low、low_fine_grid、standard、med、high）的悬崖实际有多高，AI 能不能爬上去
- 1、2、3 格宽的坡道能不能走，冲车能不能过
- `hills_low`、`hills_med`、`hills_gentle` 和直接开缺口，哪种能做坡道
- 两种台地叠在一起（standard+high、low+high、low+med）能不能形成两层悬崖
- 2、3 格宽的悬崖走廊能不能走
- 悬崖直接挨着水会怎样；2、3 格宽的陆桥会不会被淹
- 三种山、1 到 3 格厚的树林能不能挡路；山谷会凹下去多少
