# 堡垒模式 · Fortress Mode

---

## 中文

**和朋友一起守城打 AI。** 敌方 AI 轮流派出攻城波次，一波比一波猛；你的单位和城墙则耐打得多。适合想合作守城、看着 AI 一波波撞上城墙的玩家。

这是一个**游戏模式**：在自定义房间选择“堡垒模式”即可。标准模式的胜利条件、初始资源、时代、迷雾等选项全部保留，堡垒设置是额外加的一组选项。

### 功能

| 功能 | 默认 | 可选 |
|---|---|---|
| 玩家单位血量 | ×2 | ×1 ~ ×5（9 档） |
| 玩家防御建筑血量（城墙、城门、箭塔、前哨、城堡） | ×4 | ×1 ~ ×10（10 档） |
| 禁用巨型投石机 | 仅 AI | 关 / 仅 AI / 仅玩家 / 所有人 |
| 玩家人口上限 | 300 | 200 ~ 500，每档 25～50 |
| AI 人口上限 | 200 | 100 ~ 300，每档 25 |
| AI 造兵速度 | ×2 | ×1 ~ ×3（7 档） |
| 金矿、石矿储量 | ×2 | ×1 ~ ×5（7 档） |
| 开局村民 | 16 | 6 ~ 30（10 档） |
| 攻城波次规模 | 100 人 | 关 / 30 ~ 300 |
| 首波时间 | 10 分钟 | 1（测试）~ 20 分钟 |
| 波次间隔 | 1 分钟 | 30 秒 ~ 15 分钟，最细 10 秒一档 |
| 每波攻城器械上限 | 28（不限） | 不带 / 2 ~ 28（10 档） |
| 存活胜利 | 60 分钟 | 关 / 5（测试）、20 ~ 120 分钟 |
| 地形采集（做地图测试用） | 关 | 关 / 开 |

### 攻城波次怎么运作

- 敌方 AI 轮流出兵，从各自的**主城镇中心**旁出发，每波随机选一位真人玩家作为目标。
- 步兵是武士、长矛兵和弓箭手，随 AI 的时代升级。
- 攻城器械不占步兵名额：冲车和手推炮一波比一波多：首波 1 车 + 2 炮，后期最多 9 车 + 19 炮。
- 每第 5 波是**精英波**：骑士、武士、手炮兵、弩手，全是四本满级兵，不管 AI 在几本。
- 上一波活下来的兵会和新一波一起再冲一次。场上的步兵和攻城器械各自最多是一波的两倍（默认 200 个步兵、56 辆攻城器械），超出就少刷，不会无限堆兵。
- 攻破一家 AI 的主城镇中心，它就再也派不出增援。
- 每波出发时，小地图上会标出它的进攻目标。

### 其他

- AI 村民上限 100，多出的人口用来造兵。
- 玩家的僧侣血量 ×20、治疗速度 ×15。
- 一方的建筑全部被摧毁就判定淘汰，剩下的兵一起消失；城墙和农田不算建筑。
- 存活胜利：坚持到设定时间，真人一方获胜；征服、奇观、圣地等标准胜利方式照常有效。
- 可以和 AI 类的 Tuning Pack 一起用。
- 适合真人对 AI 的合作局，所有真人在同一队效果最好。

### 提示

- 想快速体验，首波选 1 分钟、存活胜利选 5 分钟。
- 觉得卡，就把波次规模调小、波次间隔调长。
- 觉得太难，先把 AI 造兵速度调低、波次间隔调长。

---

## English

**Co-op against the AI behind tough walls.** Enemy AIs take turns sending siege waves that grow every time, while your units and walls are far sturdier. Made for players who want to hold a fortress together and watch the AI crash into it, wave after wave.

This is a **game mode**: pick "Fortress Mode" in a custom lobby. Every standard option is kept — win conditions, starting resources, starting age, fog of war and the rest — and the fortress settings are an extra group of options.

### Features

| Feature | Default | Range |
|---|---|---|
| Human unit health | ×2 | ×1 – ×5 (9 steps) |
| Human defense health (walls, gates, towers, outposts, keeps) | ×4 | ×1 – ×10 (10 steps) |
| Disable trebuchets | AI only | Off / AI only / Humans only / Everyone |
| Human population cap | 300 | 200 – 500, steps of 25–50 |
| AI population cap | 200 | 100 – 300, steps of 25 |
| AI unit production speed | ×2 | ×1 – ×3 (7 steps) |
| Gold and stone deposits | ×2 | ×1 – ×5 (7 steps) |
| Starting villagers | 16 | 6 – 30 (10 steps) |
| Attack wave size | 100 units | Off / 30 – 300 |
| First wave | 10 min | 1 (test) – 20 min |
| Wave interval | 1 min | 30 s – 15 min, down to 10 s steps |
| Siege per wave | 28 (no cap) | None / 2 – 28 (10 steps) |
| Survival victory | 60 min | Off / 5 (test), 20 – 120 min |
| Terrain survey (for testing maps) | Off | Off / On |

### How the waves work

- Enemy AIs take turns. Each wave leaves from the AI's **main town center** and targets a random human player.
- Infantry are men-at-arms, spearmen and archers, upgraded with the AI's age.
- Siege comes on top of the infantry: more rams and bombards every wave: 1 ram and 2 bombards in the first, up to 9 rams and 19 bombards later on.
- Every 5th wave is an **elite wave**: knights, men-at-arms, handcannoneers and crossbowmen, all Age IV, whatever the AI's age.
- Survivors of earlier waves charge again together with the new one. Infantry and siege on the field are each capped at twice a wave (200 infantry and 56 siege by default); beyond that the next wave is smaller, so units never pile up without limit.
- Destroy an AI's main town center and it can send no more waves.
- As each wave sets out, its target is marked on the minimap.

### Also

- AI villagers are capped at 100, so the rest of their population goes into the army.
- Human monks have ×20 health and heal ×15 as fast.
- A player whose buildings are all destroyed is defeated, and any units left go with them; walls and fields do not count as buildings.
- Survival victory: hold out until the set time and the human side wins; conquest, wonder, sacred sites and the other standard victories still apply.
- Works together with AI tuning packs.
- Made for humans-versus-AI co-op; it plays best with all humans on one team.

### Tips

- For a quick look, set the first wave to 1 minute and survival victory to 5 minutes.
- If the game slows down, use smaller or less frequent waves.
- If it is too hard, lower the AI production speed and space the waves out first.
