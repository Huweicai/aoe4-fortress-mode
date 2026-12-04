-- Fortress Canyon: the map is split down the middle. The team in slot 1 holds the west half: its plains, and two
-- highlands that run from there to the middle line, one in the north and one in the south, out to the map's edges.
-- An S-shaped canyon four squares wide runs between them, from the middle line west to our plains, where it opens a
-- little like a horn. The other teams start on the open east half. The highlands end there in sheer cliffs and are
-- climbed only from our side, so attackers must come through the canyon, under both cliffs, to reach us at all.
--
--   our plains   north highland        |  their plains
--   . . . . r^^^^^^^^^^^^^^^^^^^^^^^^^^|. . . . . . .   r : ramp up from our plains, one onto each highland
--   . . . . ^^^^^^^^^^^^^^^^^^^^^^^^^^^|. . . . . . .   | : sheer cliff on the middle line
--   . D . . \__ canyon ___/^^^\___ . . . . . A . . . .
--   . . . . /‾‾        ‾‾‾\___/‾‾ ^^^^^|. . . . . . .   the canyon floor is plains, as low as both sides
--   . . . . r^^^^^^^^^^^^^^^^^^^^^^^^^^|. . . . . . .
--   . . . . . south highland           |. . . . . . .

-- Tuning. One coarse square is METERS_PER_SQUARE wide.
local METERS_PER_SQUARE = 16
-- Our plains take this share of the map's width, and never fewer than HOME_MIN squares, so a start in the middle of
-- them keeps clear of the ramps; the highlands take the rest of the west half, up to the middle line.
local HOME_SHARE = 0.17
local HOME_MIN = 7
-- The canyon is this many squares wide for most of its length.
local CANYON_WIDTH = 4
-- Over its last FLARE_LENGTH squares at the west end it opens evenly to FLARE_WIDTH where it meets our plains.
local FLARE_LENGTH = 3
local FLARE_WIDTH = 8
-- The S: one full wave along the narrow part, up to BEND squares off the middle each way, one square for every
-- BEND_SPAN squares of length, so a short canyon on a small map is not bent into one-square stubs of highland. Each
-- column moves at most one square off the last, so neighbouring columns always overlap and the floor stays walkable.
local BEND = 2
local BEND_SPAN = 5
-- Ramps are this many squares across. They climb about 22 m, so they run RAMP_DEPTH squares deep: one square of our
-- plains in front of the cliff and the rest cut into the highland. Anything over 15 m wants four.
local RAMP_WIDTH = 4
local RAMP_DEPTH = 4
-- Starts keep at least this many squares clear of the map's edge.
local EDGE = 3

local plains = tt_plains
local highland = tt_plateau_high
local ramp = tt_hills_med_rolling
local start = tt_player_start_classic_plains

terrainLayoutResult = {}
gridHeight, gridWidth, gridSize = SetCustomCoarseGrid(METERS_PER_SQUARE)
playerStarts = worldPlayerCount
terrainLayoutResult = SetUpGrid(gridSize, plains, terrainLayoutResult)

local function Set(row, col, terrain)
	if row >= 1 and row <= gridSize and col >= 1 and col <= gridSize then
		terrainLayoutResult[row][col].terrainType = terrain
	end
end

local function Box(r0, r1, c0, c1, terrain)
	for row = r0, r1 do
		for col = c0, c1 do
			Set(row, col, terrain)
		end
	end
end

-- The defenders are the team of the first player, as on the setup screen, however many are on it.
teamsList, playersPerTeam = SetUpTeams()
local defender_team = playerTeams[1]
local defenders = { }
local attackers = { }
for index = 1, #playerTeams do
	table.insert(playerTeams[index] == defender_team and defenders or attackers, index)
end

-- Columns: our plains 1..home_last, the highlands up to the middle line, their plains beyond.
local home_last = math.max(HOME_MIN, math.floor(gridSize * HOME_SHARE + 0.5))
local highland_first = home_last + 1
local highland_last = math.floor(gridSize / 2)
Box(1, gridSize, highland_first, highland_last, highland)

-- The canyon, column by column from our plains east to the middle line.
local middle = (gridSize + 1) / 2
local narrow_first = highland_first + FLARE_LENGTH
local narrow_length = math.max(1, highland_last - narrow_first)
local canyon_top, canyon_bottom = { }, { }
local bend = math.min(BEND, math.floor(narrow_length / BEND_SPAN))
local centre = middle
for col = highland_first, highland_last do
	local t = math.max(0, col - narrow_first) / narrow_length
	local want = middle - bend * math.sin(t * 2 * math.pi)
	centre = centre + math.max(-1, math.min(1, want - centre))
	local into = col - highland_first
	local width = CANYON_WIDTH
	if into < FLARE_LENGTH then
		width = CANYON_WIDTH + (FLARE_WIDTH - CANYON_WIDTH) * (1 - into / FLARE_LENGTH)
	end
	width = math.floor(width + 0.5)
	local top = math.floor(centre - width / 2 + 0.5)
	canyon_top[col], canyon_bottom[col] = top, top + width - 1
	Box(top, top + width - 1, col, col, plains)
end

-- Ramps up from our plains onto each highland at its west end, halfway between the canyon's mouth and the map's edge.
local north_ramp_first = math.floor((canyon_top[highland_first] - RAMP_WIDTH) / 2 + 0.5)
local south_ramp_first = gridSize + 1 - north_ramp_first - (RAMP_WIDTH - 1)
for _, first in ipairs({ north_ramp_first, south_ramp_first }) do
	Box(first, first + RAMP_WIDTH - 1, home_last, home_last + RAMP_DEPTH - 1, ramp)
end

-- Starts take a player index from 0, as on the setup screen.
local function PlaceStart(player, row, col)
	Set(row, col, start)
	terrainLayoutResult[row][col].playerIndex = player - 1
end

-- Spreads players evenly down a column, from one edge margin to the other.
local function Spread(players, col)
	for index, player in ipairs(players) do
		local row = math.floor(EDGE + 1 + (gridSize - 2 * EDGE - 1) * (index - 0.5) / #players + 0.5)
		PlaceStart(player, row, col)
	end
end

-- Defenders down the middle of our plains, the first of them facing the canyon's mouth when there are one or three.
Spread(defenders, math.max(EDGE, math.floor(home_last / 2 + 0.5)))

-- Attackers across the east half: one column for up to four, else two, the second offset by half a step.
local east_first = highland_last + 1
if #attackers <= 4 then
	Spread(attackers, math.floor((east_first + gridSize) / 2 + 0.5))
else
	local near, far = { }, { }
	for index, player in ipairs(attackers) do
		table.insert(index % 2 == 1 and far or near, player)
	end
	local near_col = east_first + math.floor((gridSize - east_first) / 3 + 0.5)
	local far_col = gridSize - EDGE
	Spread(far, far_col)
	for index, player in ipairs(near) do
		local row = math.floor(EDGE + 1 + (gridSize - 2 * EDGE - 1) * index / (#near + 1) + 0.5)
		PlaceStart(player, row, near_col)
	end
end

-- Gold and stone on each highland, just past its ramp, the stone further from the map's edge than the gold. One above
-- the other, as the highland is only eight squares across on the smallest map.
local north_row = north_ramp_first + 1
local south_row = south_ramp_first + RAMP_WIDTH - 2
local deposit_col = home_last + RAMP_DEPTH + 2
Set(north_row, deposit_col, tt_gold_large)
Set(north_row + 3, deposit_col, tt_stone_large)
Set(south_row, deposit_col, tt_gold_large)
Set(south_row - 3, deposit_col, tt_stone_large)
