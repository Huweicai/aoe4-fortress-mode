-- Terrain Lab: not a map to play, a test bench. Each slot of a board 5 slots wide holds one specimen of terrain whose
-- real shape in the game we want to know: cliffs of every plateau type, ramps of every width and kind, three
-- levels stacked, valleys, water, mountains and forest. Players start in a row along the bottom.
-- Play it with Fortress Mode's Terrain Survey on, which logs the heights and where units can stand and walk.
-- Nothing here is random, so the same map size always gives the same board: the analysis rebuilds it offline.
--
--   +------+------+------+------+---
--   |  S1  |  S2  |  S3  |  S4  |  S5   slot = SLOT squares: a margin of plains, then the specimen
--   +------+------+------+------+
--   |  ..  |  ..  |  ..  |  ..  |
--   +------+------+------+------+
--      1    2    3    4    5    6      player starts

-- Tuning. One coarse square is METERS_PER_SQUARE wide, as on our other maps.
local METERS_PER_SQUARE = 16
-- A slot is SLOT squares a side; its specimen fills it but for a MARGIN of plains all round.
local SLOT = 9
local MARGIN = 1
-- Rows kept clear along the bottom for the player starts.
local START_ROWS = 8

terrainLayoutResult = {}
gridHeight, gridWidth, gridSize = SetCustomCoarseGrid(METERS_PER_SQUARE)
playerStarts = worldPlayerCount

local plains = tt_plains
terrainLayoutResult = SetUpGrid(gridSize, plains, terrainLayoutResult)

local function Set(row, col, terrain)
	if row >= 1 and row <= gridSize and col >= 1 and col <= gridSize then
		terrainLayoutResult[row][col].terrainType = terrain
	end
end

-- Fills rows r0..r1, cols c0..c1 of a specimen, counted from 1 at its top left corner.
local function Box(origin, r0, r1, c0, c1, terrain)
	for row = r0, r1 do
		for col = c0, c1 do
			Set(origin.row + row - 1, origin.col + col - 1, terrain)
		end
	end
end

local SIZE = SLOT - 2 * MARGIN

-- A square block of cliff with a ramp on three sides, 1, 2 and 3 squares wide, and none on the fourth.
-- Each ramp takes the edge square of the block and the plains square in front of it, as Cliffsanity's do.
local function Cliff(cliff, ramp)
	return function(o)
		Box(o, 2, SIZE - 1, 2, SIZE - 1, cliff)
		local middle = math.floor(SIZE / 2)
		Box(o, 1, 2, middle, middle, ramp)                       -- top: 1 wide
		Box(o, middle, middle + 1, SIZE - 1, SIZE, ramp)         -- right: 2 wide
		Box(o, SIZE - 1, SIZE, middle - 1, middle + 1, ramp)     -- bottom: 3 wide
	end
end

-- One block of cliff with a 3-wide ramp of a different kind on each side; the right one is a notch of plains.
local function RampKinds(cliff)
	return function(o)
		Box(o, 2, SIZE - 1, 2, SIZE - 1, cliff)
		local first = math.ceil(SIZE / 2) - 1
		Box(o, 1, 2, first, first + 2, tt_hills_low_rolling)             -- top
		Box(o, SIZE - 1, SIZE, first, first + 2, tt_hills_med_rolling)   -- bottom
		Box(o, first, first + 2, 1, 2, tt_hills_gentle_rolling)          -- left
		Box(o, first, first + 2, SIZE - 1, SIZE, plains)                 -- right
	end
end

-- Three levels: a ring of `low` cliff round a core of `high` cliff, a ramp up to each, on opposite sides.
local function Tiers(low, high)
	return function(o)
		Box(o, 1, SIZE, 1, SIZE, low)
		Box(o, 3, SIZE - 2, 3, SIZE - 2, high)
		local first = math.ceil(SIZE / 2) - 1
		Box(o, 0, 1, first, first + 2, tt_hills_low_rolling)               -- plains up to the ring, top
		Box(o, SIZE - 2, SIZE - 1, first, first + 2, tt_hills_med_rolling) -- ring up to the core, bottom
	end
end

-- Corridors between cliffs, 2 and 3 squares wide, open at both ends.
local function Corridors(o)
	-- The last wall stands in the right margin, to leave room for both.
	for _, col in ipairs({ 1, 4, 8 }) do
		Box(o, 1, SIZE, col, col, tt_plateau_standard)
	end
end

-- Cliff straight onto water on the left, onto plains on the right.
local function CliffByWater(o)
	Box(o, 1, SIZE, 1, 3, tt_ocean)
	Box(o, 2, SIZE - 1, 4, 6, tt_plateau_standard)
end

-- Land bridges 2 and 3 squares wide across water, as our three-square bridges once flooded.
local function Bridges(o)
	Box(o, 0, SIZE + 1, 1, SIZE, tt_ocean)
	Box(o, 1, 2, 1, SIZE, plains)
	Box(o, 4, 6, 1, SIZE, plains)
end

-- Bands of each mountain type, one square deep.
local function Mountains(o)
	Box(o, 1, 1, 1, SIZE, tt_mountains_small)
	Box(o, 4, 4, 1, SIZE, tt_mountains)
	Box(o, 7, 7, 1, SIZE, tt_impasse_mountains)
end

-- Bands of forest 1, 2 and 3 squares deep.
local function Forests(o)
	Box(o, 1, 1, 1, SIZE, tt_impasse_trees_plains)
	Box(o, 3, 4, 1, SIZE, tt_impasse_trees_plains)
	Box(o, 6, 8, 1, SIZE, tt_impasse_trees_plains)  -- the third reaches into the margin
end

-- Sunken corridors: a valley and a shallow valley, each 3 squares wide.
local function Valleys(o)
	Box(o, 1, SIZE, 1, 3, tt_valley)
	Box(o, 1, SIZE, 5, 7, tt_valley_shallow)
end

-- In board order; the analysis reads the same list by name.
local SPECIMENS = {
	{ "cliff plateau_low", Cliff(tt_plateau_low, tt_hills_low_rolling) },
	{ "cliff plateau_low_fine_grid", Cliff(tt_plateau_low_fine_grid, tt_hills_low_rolling) },
	{ "cliff plateau_standard", Cliff(tt_plateau_standard, tt_hills_low_rolling) },
	{ "cliff plateau_med", Cliff(tt_plateau_med, tt_hills_low_rolling) },
	{ "cliff plateau_high", Cliff(tt_plateau_high, tt_hills_low_rolling) },
	{ "ramp kinds plateau_standard", RampKinds(tt_plateau_standard) },
	{ "ramp kinds plateau_high", RampKinds(tt_plateau_high) },
	{ "tiers standard+high", Tiers(tt_plateau_standard, tt_plateau_high) },
	{ "tiers low+high", Tiers(tt_plateau_low, tt_plateau_high) },
	{ "tiers low+med", Tiers(tt_plateau_low, tt_plateau_med) },
	{ "corridors 2 and 3", Corridors },
	{ "cliff by water", CliffByWater },
	{ "bridges 2 and 3", Bridges },
	{ "mountains small, normal, impasse", Mountains },
	{ "forest 1, 2 and 3 deep", Forests },
	{ "valleys valley, shallow", Valleys },
}

-- As many columns as fit: 5 on a 768 m map, which is 47 squares.
local BOARD_COLUMNS = math.floor(gridSize / SLOT)
local board_rows = math.floor((gridSize - START_ROWS) / SLOT)
for index, specimen in ipairs(SPECIMENS) do
	local slot_row = math.floor((index - 1) / BOARD_COLUMNS)
	if slot_row >= board_rows then
		break
	end
	local slot_col = (index - 1) % BOARD_COLUMNS
	specimen[2]({ row = slot_row * SLOT + MARGIN + 1, col = slot_col * SLOT + MARGIN + 1 })
end

-- Starts in a row along the bottom, a player index from 0 as on the setup screen.
for index = 1, worldPlayerCount do
	local row = gridSize - math.floor(START_ROWS / 2)
	local col = math.floor(gridSize * (index - 0.5) / worldPlayerCount + 0.5)
	Set(row, col, tt_player_start_classic_plains)
	terrainLayoutResult[row][col].playerIndex = index - 1
end
