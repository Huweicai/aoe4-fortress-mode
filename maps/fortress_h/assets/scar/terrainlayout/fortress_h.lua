-- Fortress H: the team in slot 1 holds the crossbar of an H, back to back; every other team starts on the two uprights
-- and attacks from both sides. Deep water fills the H above and below the crossbar, and each end of the crossbar
-- meets its upright through one short, narrow neck.
--
--   +------+~~~~~~~~~~~~~~~~+------+
--   |      |~~~~ water ~~~~~|      |
--   |  A1  |  shore, fishing |  A2  |
--   |      =  P1        P2  =      |   = : narrow neck, one per side
--   |  A3  |  shore, fishing |  A4  |
--   |      |~~~~ water ~~~~~|      |
--   +------+~~~~~~~~~~~~~~~~+------+

-- Tuning. One coarse square is METERS_PER_SQUARE wide.
local METERS_PER_SQUARE = 16
-- Width of each upright, as a share of the map; the crossbar takes what is left between the necks.
local UPRIGHT_SHARE = 0.22
-- Height of the crossbar, as a share of the map.
local CROSSBAR_SHARE = 0.42
-- Each neck is a land bridge across deep water. Water leaves no strip to sneak along, as forest and cliffs do at
-- the shore, cannot be chopped open and keeps the ground flat for the camera.
local NECK_LENGTH = 3
local NECK_WIDTH = 3
-- Small hills of mountain flank each end of a bridge, overlapping its mouth by this many squares a side.
-- They keep WATER_CLEARANCE squares of flat ground from any water: a ridge that ran into the lakes raised the
-- water and flooded the crossbar.
local PINCH_OVERLAP = 0
local PINCH_DEPTH = 2
local PINCH_LENGTH = 3
local WATER_CLEARANCE = 2
-- The bridges and this many squares round each end are cleared of the trees and deposits the game scatters, so
-- walls can close them. Falls back to plains if the game lacks the clearing terrain.
local CLEARING_RADIUS = 4
-- One fishing spot every this many squares along each shore of the crossbar.
local FISH_SPACING = 3
local FOREST_CHANCE = 0.03
local HILL_CHANCE = 0.05

terrainLayoutResult = {}
gridHeight, gridWidth, gridSize = SetCustomCoarseGrid(METERS_PER_SQUARE)
playerStarts = worldPlayerCount

local plains = tt_plains
-- Deep water and its shore as the official lake maps lay them out; fish sit a little way off the shore.
local water = tt_ocean
local ridge = tt_mountains_small
local clearing = tt_clearing_neutral or tt_plains
local shore = tt_ocean_shore
local fish = tt_lake_medium_fish_single_precise
local start = tt_player_start_classic_plains

terrainLayoutResult = SetUpGrid(gridSize, plains, terrainLayoutResult)

local function Set(row, col, terrain)
	if row >= 1 and row <= gridSize and col >= 1 and col <= gridSize then
		terrainLayoutResult[row][col].terrainType = terrain
	end
end

-- The defenders are the team of the first player, as on the setup screen, however many are on it.
-- SetUpTeams gives each player without a team a team of their own.
teamsList, playersPerTeam = SetUpTeams()
local defender_team = playerTeams[1]
local defenders = { }
local attackers = { }
for index = 1, #playerTeams do
	table.insert(playerTeams[index] == defender_team and defenders or attackers, index)
end

-- Columns: left upright, left neck, crossbar, right neck, right upright.
local upright = math.max(5, math.floor(gridSize * UPRIGHT_SHARE))
local left_neck_first = upright + 1
local left_neck_last = upright + NECK_LENGTH
local right_neck_last = gridSize - upright
local right_neck_first = right_neck_last - NECK_LENGTH + 1
local crossbar_first = left_neck_last + 1
local crossbar_last = right_neck_first - 1

-- Rows: water, crossbar, water.
local middle = math.ceil(gridSize / 2)
local crossbar_rows = math.max(6, math.floor(gridSize * CROSSBAR_SHARE))
local crossbar_top = middle - math.floor(crossbar_rows / 2)
local crossbar_bottom = crossbar_top + crossbar_rows - 1

-- Water between the uprights, except for the crossbar.
for row = 1, gridSize do
	if row < crossbar_top or row > crossbar_bottom then
		for col = left_neck_first, right_neck_last do
			Set(row, col, water)
		end
	end
end

-- A shore along the crossbar only, so the shallows never link the uprights to the crossbar past the necks.
for col = crossbar_first, crossbar_last do
	Set(crossbar_top - 1, col, shore)
	Set(crossbar_bottom + 1, col, shore)
	if (col - crossbar_first) % FISH_SPACING == 1 then
		Set(crossbar_top - 3, col, fish)
		Set(crossbar_bottom + 3, col, fish)
	end
end

-- Each neck is water across the crossbar but for a land bridge in the middle.
local gap_first = middle - math.floor((NECK_WIDTH - 1) / 2)
local gap_last = gap_first + NECK_WIDTH - 1
for _, neck in ipairs({ { left_neck_first, left_neck_last }, { right_neck_first, right_neck_last } }) do
	for col = neck[1], neck[2] do
		for row = crossbar_top, crossbar_bottom do
			if row < gap_first or row > gap_last then
				Set(row, col, water)
			end
		end
	end
end

-- The pinches, only where no water, shore or fish lies within WATER_CLEARANCE squares.
local function ClearOfWater(row, col)
	for r = row - WATER_CLEARANCE, row + WATER_CLEARANCE do
		for c = col - WATER_CLEARANCE, col + WATER_CLEARANCE do
			if r >= 1 and r <= gridSize and c >= 1 and c <= gridSize then
				local terrain = terrainLayoutResult[r][c].terrainType
				if terrain == water or terrain == shore or terrain == fish then
					return false
				end
			end
		end
	end
	return true
end
-- The first column of each pinch, on the upright side and on the crossbar side of both necks.
local pinch_cols = {
	upright - WATER_CLEARANCE - PINCH_DEPTH + 1,
	crossbar_first + WATER_CLEARANCE,
	crossbar_last - WATER_CLEARANCE - PINCH_DEPTH + 1,
	right_neck_last + WATER_CLEARANCE + 1,
}
for _, first_col in ipairs(pinch_cols) do
	for col = first_col, first_col + PINCH_DEPTH - 1 do
		for row = gap_first - PINCH_LENGTH + PINCH_OVERLAP, gap_last + PINCH_LENGTH - PINCH_OVERLAP do
			local in_mouth = row >= gap_first + PINCH_OVERLAP and row <= gap_last - PINCH_OVERLAP
			if not in_mouth and row >= 1 and row <= gridSize and col >= 1 and col <= gridSize and ClearOfWater(row, col) then
				Set(row, col, ridge)
			end
		end
	end
end

-- Clear ground on each bridge and round both of its ends.
for _, neck in ipairs({ { left_neck_first, left_neck_last }, { right_neck_first, right_neck_last } }) do
	for row = gap_first - CLEARING_RADIUS, gap_last + CLEARING_RADIUS do
		for col = neck[1] - CLEARING_RADIUS, neck[2] + CLEARING_RADIUS do
			if row >= 1 and row <= gridSize and col >= 1 and col <= gridSize and terrainLayoutResult[row][col].terrainType == plains then
				Set(row, col, clearing)
			end
		end
	end
end

-- Cover on the uprights, kept clear of the necks.
for row = 1, gridSize do
	for _, range in ipairs({ { 1, upright }, { right_neck_last + 1, gridSize } }) do
		for col = range[1], range[2] do
			local near_neck = math.abs(row - middle) <= 3 and (col >= upright - 2 and col <= right_neck_last + 3)
			if not near_neck then
				local roll = worldGetRandom()
				if roll < FOREST_CHANCE then
					Set(row, col, tt_impasse_trees_plains)
				elseif roll < FOREST_CHANCE + HILL_CHANCE then
					Set(row, col, tt_hills_low_rolling)
				end
			end
		end
	end
end

-- Starts take a player index from 0, as on the setup screen.
local function PlaceStart(player, row, col)
	Set(row, col, start)
	terrainLayoutResult[row][col].playerIndex = player - 1
end

-- Defenders spread along the crossbar, the first one nearest the left neck.
local crossbar_width = crossbar_last - crossbar_first + 1
for index, player in ipairs(defenders) do
	local col = crossbar_first + math.floor(crossbar_width * (index - 0.5) / #defenders)
	PlaceStart(player, middle, col)
end

-- Attackers alternate between the uprights, spread from top to bottom on each.
local sides = { { col = math.ceil(upright / 2), players = { } }, { col = gridSize - math.floor(upright / 2), players = { } } }
for index, player in ipairs(attackers) do
	table.insert(sides[(index - 1) % 2 + 1].players, player)
end
for _, side in ipairs(sides) do
	for index, player in ipairs(side.players) do
		local row = math.floor(gridSize * (index - 0.5) / #side.players + 0.5)
		PlaceStart(player, math.max(2, math.min(gridSize - 1, row)), side.col)
	end
end

-- Extra gold and stone near both ends of the crossbar, one pair per defender, a square off the shore.
Set(crossbar_top + 2, crossbar_first + 1, tt_gold_large)
Set(crossbar_bottom - 2, crossbar_first + 1, tt_stone_large)
Set(crossbar_top + 2, crossbar_last - 1, tt_gold_large)
Set(crossbar_bottom - 2, crossbar_last - 1, tt_stone_large)

-- Three sacred sites, as the official maps have: one in the middle and a pair on either side.
-- Each keeps SACRED_CLEARANCE squares from every start, trying a few squares round the wanted spot.
local SACRED_CLEARANCE = 4
local function NearStart(row, col)
	for r = row - SACRED_CLEARANCE + 1, row + SACRED_CLEARANCE - 1 do
		for c = col - SACRED_CLEARANCE + 1, col + SACRED_CLEARANCE - 1 do
			if r >= 1 and r <= gridSize and c >= 1 and c <= gridSize and terrainLayoutResult[r][c].playerIndex ~= nil then
				return true
			end
		end
	end
	return false
end
local function PlaceSacredSite(row, col, land)
	for _, offset in ipairs({ { 0, 0 }, { -4, 0 }, { 4, 0 }, { 0, -3 }, { 0, 3 }, { -6, 0 }, { 6, 0 } }) do
		local r, c = row + offset[1], col + offset[2]
		if r >= 2 and r < gridSize and c >= 2 and c < gridSize and land(r, c) and not NearStart(r, c) then
			Set(r, c, tt_holy_site)
			return
		end
	end
	-- Nowhere clear, as with four defenders round the middle: the spot itself is still a few squares from them.
	Set(row, col, tt_holy_site)
end
local function OnLand(row, col)
	local terrain = terrainLayoutResult[row][col].terrainType
	return terrain ~= water and terrain ~= shore and terrain ~= fish and terrain ~= ridge
end
PlaceSacredSite(middle, middle, OnLand)
-- On the uprights, by the bridges, where the attackers start.
PlaceSacredSite(middle, math.max(2, upright - 2), OnLand)
PlaceSacredSite(middle, math.min(gridSize - 1, gridSize - upright + 3), OnLand)
