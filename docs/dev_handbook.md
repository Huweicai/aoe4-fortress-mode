# AoE4 模组开发手册：坑与知识点

做地图、改堡垒模式之前先看这里。地形方面的实测数据另见 [`maps/docs/terrain_handbook.md`](../maps/docs/terrain_handbook.md)。

来源标记：**实测**（游戏里验证过）、**官方**（官方脚本或文档）、**踩坑**（我们翻过车）、**推断**（有依据但没单独验证）。

---

## 1. 环境与流程

### 机器与目录

| 项 | 值 |
|---|---|
| Windows 机器 | `ssh -o HostKeyAlias=192.168.31.208 tion@192.168.31.87`（经常关机，连不上就等开机） |
| 编辑器项目 | `Documents\<模组名>`，例如 `Documents\fortress_mode` |
| 游戏文档目录 | `Documents\My Games\Age of Empires IV\` |
| 本地编译出的模组 | `...\mods\extension\local\<模组名>\<模组名>.sga` |
| 订阅的模组 | `...\mods\extension\subscriptions\<数字ID>\*.sga` |
| 模组启用开关 | `...\mods_meta_data.lua`，每个模组一项 `enabled = true/false` |
| Steam 截图 | `D:/Steam/userdata/483270514/760/remote/1466860/screenshots/` |

### 远程执行的坑

- **PowerShell 不要写在 ssh 命令行里**：Windows 的 cmd 会把 `|`、`&`、引号拆坏，报 `'xxx' is not recognized`。做法：在本地写成 `.ps1`，scp 上去，再 `powershell -NoProfile -ExecutionPolicy Bypass -File x.ps1`。（踩坑）
- PowerShell 输出中文是 GBK，本地用 `iconv -f gbk -t utf-8` 转。（踩坑）
- 写给用户看的 `.txt`（例如桌面的 `地图名字.txt`）要 UTF-8 BOM + CRLF，否则记事本乱码。（踩坑）
- 上传后用 `Get-FileHash ... -Algorithm MD5` 和本地 `md5 -q` 对一下，确认传上去的是最新版。

### 新地图上线流程

1. 用户在编辑器里新建：新建模组 → Generated Map → 模板选 Basic，名字从桌面 `地图名字.txt` 复制。
2. `python3 maps/tools/install_project.py <地图名>`：拉回项目文件，写入大厅文字、图标，推送脚本。之后每次改动都重跑它。
3. 用户在编辑器里编译，测试没问题再发布。
4. 大厅名称、说明、标签写在 `install_project.py` 的 `TITLES` / `TEXTS` / `CHARACTERISTICS` 里；模组市场的说明在 `<地图>/publish/DESCRIPTION.md`。

### 本地版和订阅版冲突（踩坑，发生过不止一次）

- 发布过的模组，订阅版和本地版是同一个模组 ID，游戏会两份都加载。开局可能用的是**订阅的旧版**，导致新功能"不生效"。
- 判断方法：看 `mods_meta_data.lua` 里哪个是 `enabled = true`；或者看 `warnings.log` 里 `Loading WinCondition: data+N` 的 ARC 来源。
- 解决：本地测试时只启用本地版，停用订阅版；或者干脆发布更新，让订阅版也变成新版。
- 同一个订阅目录里可能堆着多个旧 `.sga`，`fortress_mode/publish/清理旧版模组.bat` 会把旧的挪到 `mods_old`。

### 编译时机（踩坑）

- 用户在编辑器里编译的是**当时** Windows 上的文件。我们传文件晚了 1 分钟，编出来的就是旧版。传完要明确告诉用户"已上传"，再让他编译。

---

## 2. 日志与调试

| 日志 | 位置 | 内容 |
|---|---|---|
| `warnings.log` | 游戏文档目录 | 地图生成参数（`MapGen -- Generating with ...`）、模组加载、文件别名错误；开发者模式下 `print` 输出也会进这里（实测：`[SURVEY]` 行完整记录在内），普通启动时不会 |
| `LogFiles\AoE4_<时间>\scarlog.*.txt` | 游戏文档目录 | SCAR 日志；开发者模式（`-dev`）启动才有我们的 `[FORT]` 调试输出 |
| `LogFiles\AoE4_<时间>\mapgen\map01\log.txt` | 同上 | 地图生成日志 |
| `fortress_survey.txt` | 游戏文档目录 | 地形采集结果（下一局会覆盖，丢了可以从 `warnings.log` 的 `[SURVEY]` 行恢复） |

- 文件路径别名：`userdata:` = 游戏文档目录（从 exe 字符串里找到，实测可写）；`scarlog:` **不存在**，会报 `missing alias`。（实测）
- 判断是不是开发者模式：`Misc_IsDevMode()` 或 `Misc_IsCommandLineOptionSet("dev")`。
- 用户的截图只有缩略图，看不清细节，**能写日志就别靠截图**。

---

## 3. SCAR 脚本（游戏模式）

### 必须遵守

| 规则 | 原因 |
|---|---|
| 每个入口都包在 `Guard`（pcall）里 | SCAR 出现未捕获的错误会**暂停整局游戏**（踩坑） |
| 局部函数先定义后使用 | 先用后定义会去找同名全局变量，得到 nil，报错暂停游戏（踩坑）。`tests/scope_test.py` 会检查 |
| 主代码块里的局部变量不能超过 200 个 | Lua 限制，超了整个脚本加载失败。新功能把常量和函数收进一张表（例如 `SURVEY`、`_survey`、`WAVE_IDLE`）。（踩坑，被测试拦下） |
| 随机数用 `World_GetRand` | `math.random` 各玩家电脑上结果不同，多人对局会不同步（官方） |
| 改游戏状态的代码在所有玩家电脑上都要执行；只改 UI 的（提示、小地图标记）可以只给本地玩家 | 同步（官方） |
| 不要对 AI 已经在用的小队调用 `AI_LockSquads` | 会让 AI 线程崩溃，pcall 也接不住（踩坑） |

### 引擎行为

- **实体 ID 会被复用**：建筑被摧毁后，新建的东西可能拿到同一个 ID。只记 ID 会把别的建筑当成"主城还在"。要同时核对类型（`Entity_IsOfType`）和位置没变。（踩坑）
- **`MUT_Set` 设置最大血量不生效**，改用乘数 `ApplyMultiplier(..., "health_maximum_modifier", 倍数)`。（踩坑）
- 官方淘汰流程：`Core_SetPlayerDefeated(id, Annihilation_LoserPresentation, WR_ANNIHILATION)`，会自动 `World_KillPlayer`、显示失败画面、检查胜负；提示语用 `Loc_FormatText(11159062, 玩家名)` 配 `_annihilation.cue`。（官方）
- 小地图标记：出兵点用 `UI_CreateMinimapBlipOnPosFrom(sender, pos, 时长, "objective_battle")`，进攻目标用 `UI_CreateMinimapBlip(pos, 时长, "threat_group")`。（官方）
- **脚本刷出来的兵算进该玩家人口，而且可以超过人口上限**；人口满了以后 AI 自己就造不出兵。（推断）
- 一个修改器被引擎拒绝不影响其他修改器，所以每个修改器单独 try。

### 寻路与下命令

- **进攻移动（`Cmd_AttackMove`）会停下来打看得见的目标，哪怕够不着**：悬崖上、河对岸的。结果兵站在悬崖下、目标建筑正下方发呆。普通移动（`Cmd_Move`）则会老老实实绕坡、找桥。（实测：小地图目标在崖上，兵在崖下；同一张图上用普通移动的测试兵掉头走向坡道）
- 不要用"离目标多远"判断兵是否卡住或在打：小河、悬崖、城墙都会让直线距离很近但其实要绕很远。现在的做法是看每个小队：在动或 10 秒内攻击过就不管；否则先普通移动，下次再进攻移动，每队 30 秒冷却。
- 每重复下一次命令，整组都会重新寻路，有开销，也会打断正在打的仗。只在换目标或被 AI 往回拉的时候才给整组重下命令。
- AI 会把我们刷出来的兵往回拉。测试用的兵归第一个真人玩家所有，再设成无敌，AI 就不会接管。

### 性能（用户非常讨厌卡顿）

- 一次处理一个 AI；刷兵分批，每秒 10 个；攻城器械每次最多下 8 个命令；建筑位置每轮只读一次。
- 任何按格子扫描的工作（例如地形采集）都分到多个 tick 去做。
- 场上兵数要有上限：步兵、攻城器械各自最多两倍波次规模。攻城器械以前不算进上限，结果越积越多。（踩坑）

### 大厅选项

- 选项由 `fortress_mode/tools/gen_mod.py` 生成，改完要重新生成：`python3 tools/gen_mod.py <burnproj 的副本> fortress_mode 7f3c2a14-9b6e-4d21-8c5a-3e1f60b7d942`。
- 数值写在选项 key 里，例如 `wave_every_70`、`unit_hp_175`；脚本按前缀解析，`_off` 表示 0。`tests/options_test.py` 检查每个选项都能解析。
- 改 key 的含义时要换前缀（分钟改成秒时 `wave_interval` 换成了 `wave_every`），否则旧房间存档会被读错。
- 游戏模式继承不了官方标准模式的大厅选项，要照 `Data.sga` 里 `standard_mode.bin` 重新声明一遍。
- locdb 的 CSV 表头要符合要求，否则编译报 `Required header [SourceText] not found`。（踩坑，RelentlessAI）

### 测试

```
cd fortress_mode
lua tests/buffs_test.lua  assets/scar/winconditions/fortress_mode.scar
lua tests/siege_test.lua  assets/scar/winconditions/fortress_mode.scar
lua tests/survey_test.lua assets/scar/winconditions/fortress_mode.scar
lua tests/orders_test.lua assets/scar/winconditions/fortress_mode.scar
python3 tests/scope_test.py
python3 tests/options_test.py
```
测试用桩函数模拟引擎接口，只能保证逻辑对，引擎的实际表现要进游戏看。

---

## 4. 地图生成

### 基础

- `SetCustomCoarseGrid(16)`：每格约 16 米，地图越大格子越多（512 米 → 31 格，768 → 47，1024 → 63）。
- `SetUpTeams()` 给没组队的玩家各自分一队（team 10002）；`playerTeams[i]` 是第 i 个位置的队伍。"守方 = 1 号位所在队伍" 用 `playerTeams[1]` 判断。不要用"人数最少的队"，那样会把 AI 当成守方。（踩坑）
- 出生点：`terrainLayoutResult[r][c].playerIndex = 位置 - 1`，从 0 开始。
- scarlog 里的 "Player 1" 是游戏内部编号，**不等于房间里的位置**。（实测）
- 地图脚本里只有 `worldGetRandom()`，同一个种子结果固定。

### 地形（详细数据见地形手册）

| 坑 | 来源 |
|---|---|
| 深水旁边贴着小山，会抬高水位、淹掉旁边的陆地；山离水至少 2 格 | 踩坑 |
| 水上陆桥：3 格宽在 H 型要塞上被淹，4 格可以走 | 踩坑 |
| 3 格宽的小水池根本不生成水 | 实测 |
| 高山会让镜头上下跳；`tt_mountains_small` / `tt_mountains` 一格宽时只是小土包，挡不住路 | 踩坑 + 实测 |
| 树林或悬崖贴着水，岸边会留出一条能走的窄带 | 踩坑 |
| 树林带之间只隔 1 格，会连成一整片 | 实测 |
| 悬崖 = 台地紧挨平原；坡道 = 中间放 `tt_hills_low_rolling` 这类小山 | 官方（蒙古高原、Cliffsanity） |
| 两种台地叠放能形成两层悬崖（三层地形） | 实测 |
| 坡道至少 2 格宽；一道坡爬升超过 15 米时至少 4 格深，否则太陡，寻路不走 | 实测 + 踩坑 |
| 悬崖两侧各吃掉约 4～6 米能走的宽度：2 格（32 米）的环道实际只有 20～24 米 | 实测 |
| `tt_plateau_high` 直接放在平原上，顶面全是碎石站不了人（不管多大）；只能叠在另一层台地上。单层高地用 `tt_plateau_standard` | 实测 + 踩坑（峡谷要塞） |
| `tt_valley` 是一大片盆地，不是窄沟 | 实测 |
| 平原的绝对高度每局不一样，只能比较相对高度 | 实测 |

### 参考官方地图

- 官方地图脚本在 `Data.sga` 里：`python3 tools/sga.py Data.sga <输出目录> 'terrainlayout/.*\.lua$'`。已解压到 `~/Library/Caches/aoe4-fortress/official/`。
- 悬崖类参考：`skirmish_maps/mongolian_heights.lua`、`cliffsanity.lua`、`golden_heights.lua`。
- 第三方模组也能解包（`subscriptions/<ID>/*.sga`），例如"蒙古高原-双隘口"，它只改了渡口数量。

### 测试地图的三层办法

1. **本地预览**：`lua maps/tests/preview.lua <脚本> <library> <地图大小> <队伍>`，加第 6 个参数 `raw` 输出机器可读的格子。
2. **本地检查**：盘山要塞有 `maps/tests/check_terrace.py`，所有地图尺寸 × 多种人数组合，按层级模拟走路，检查出生点、能否到达、是否必须走坡。新地图照着写一个。
3. **游戏内采集**：堡垒模式房间里打开"地形采集"（开发者模式启动时自动打开），开局挂机几分钟，拉回 `fortress_survey.txt`，运行 `python3 maps/tools/survey.py <文件> <地图> <library> <队伍>` 出图和报告。
   - 采集内容：每 4 米的高度、水、能不能站、能不能放房子；测试兵从 AI 家走到你家的实际路线；建筑占地尺寸。
   - 每 4 米一个点比悬崖线粗，"能不能爬上去"以图和行军路线为准。
   - 采集用的测试兵要等它们走完全程（盘山要塞约 4 分钟），别太早退出。

---

## 5. 封面与图标

| 用途 | 尺寸 | 文件 |
|---|---|---|
| 模组市场宣传图 | 1600×900（16:9） | `publish/mod.png` |
| 大厅地图图标 | 1024×1024 | `publish/icon.png`，安装时放进 `assets/ui/images/map_gen_layout/<地图>_icon.png`，编辑器会编译成游戏贴图 |
| 原图 | 1920×1080 | `publish/cover.png` |

- 生成：`cd maps/tools && python make_covers.py <library> [地图名...]`，风格仿官方 Liquipedia 图标（藏青底、金线）。
- 标题小字放右下角，不要放中间。
- 正方形地图裁成 16:9 会切掉上下边；重点在边缘的地图（盘山要塞、试验场）用 `fit` 模式完整显示。
- 预览字符：`.` 平原、`^` 一层台地、`A` 二层台地、`n` 坡道（贴着 `^` 的 `h` 也算坡道）、`h` 小山、`#` 山、`T` 树、`~` 水、`G` 金、`H` 圣地。
- 地图和游戏模式分开：地图的文字、封面里不要提堡垒模式。

---

## 6. 协作习惯

- 用户用中文交流，喜欢简短、表格、ASCII 图。
- 每次改动后自动提交并推送；提交信息里不加 Co-Authored-By。
- 开发前先在 HTML 里画几版方案让用户挑（例如 `maps/design/cliff_valley.html`）。
- 用户测试一轮成本高：尽量一次把要验证的东西都放进同一局，并且多写日志。
