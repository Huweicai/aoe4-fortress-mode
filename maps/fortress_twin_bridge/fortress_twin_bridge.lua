-- Fortress Twin Bridge: two teams on the uprights of a double H, joined by two long, narrow land bridges with deep
-- water all round, and a short link between the bridges halfway across. The first team starts on the left upright,
-- everyone else on the right one.
--
--   +------+~~~~~~~~~~~~~~~~+------+
--   |  A1  ========H=========  B1  |   = : the bridges
--   |      |~~~~~~~ |~~~~~~~|      |   | : the link, where attackers can switch bridges
--   |  A2  |~~~~~~~ H ~~~~~~|  B2  |   H : sacred sites
--   |      |~~~~~~~ |~~~~~~~|      |
--   |  A3  ========H=========  B3  |
--   +------+~~~~~~~~~~~~~~~~+------+

-- Tuning. One coarse square is METERS_PER_SQUARE wide, so each bridge is about 3 * 16 = 48 m wide, as on Fortress
-- Bridge: two squares came out flooded once the engine smoothed the shores.
local METERS_PER_SQUARE = 16
-- Width of each upright, as a share of the map; the bridge spans what is left.
local UPRIGHT_SHARE = 0.24
local BRIDGE_WIDTH = 3
-- Where the two bridges run, as shares of the map height.
local BRIDGE_ROWS = { 0.3, 0.7 }
local LINK_WIDTH = 3
-- One fishing spot every this many squares down each shore.
local FISH_SPACING = 3

terrainLayoutResult = {}
gridHeight, gridWidth, gridSize = SetCustomCoarseGrid(METERS_PER_SQUARE)
playerStarts = worldPlayerCount

local plains = tt_plains
-- Deep water and its shore as the official lake maps lay them out; fish sit a little way off the shore.
local water = tt_ocean
local shore = tt_ocean_shore
local fish = tt_lake_medium_fish_single_precise
local start = tt_player_start_classic_plains

terrainLayoutResult = SetUpGrid(gridSize, plains, terrainLayoutResult)

local function Set(row, col, terrain)
	if row >= 1 and row <= gridSize and col >= 1 and col <= gridSize then
		terrainLayoutResult[row][col].terrainType = terrain
	end
end

-- The team of the first player takes the left upright; every other team the right one.
teamsList, playersPerTeam = SetUpTeams()
local left_team = playerTeams[1]
local sides = { { players = { } }, { players = { } } }
for index = 1, #playerTeams do
	table.insert(sides[playerTeams[index] == left_team and 1 or 2].players, index)
end

-- Columns: left upright, water and bridge, right upright.
local upright = math.max(5, math.floor(gridSize * UPRIGHT_SHARE))
local water_first = upright + 1
local water_last = gridSize - upright
local middle = math.ceil(gridSize / 2)
local bridges = { }
for _, share in ipairs(BRIDGE_ROWS) do
	local first = math.floor(gridSize * share + 0.5) - math.floor((BRIDGE_WIDTH - 1) / 2)
	table.insert(bridges, { first = first, last = first + BRIDGE_WIDTH - 1, centre = first + math.floor((BRIDGE_WIDTH - 1) / 2) })
end
local link_first = middle - math.floor((LINK_WIDTH - 1) / 2)
local link_last = link_first + LINK_WIDTH - 1

local function OnBridge(row, margin)
	for _, bridge in ipairs(bridges) do
		if row >= bridge.first - margin and row <= bridge.last + margin then
			return true
		end
	end
	return false
end

for row = 1, gridSize do
	if not OnBridge(row, 0) then
		for col = water_first, water_last do
			local on_link = col >= link_first and col <= link_last and row > bridges[1].last and row < bridges[2].first
			if not on_link then
				Set(row, col, water)
			end
		end
	end
end

-- A shore down the inner edge of each upright and fish further out, both kept off the bridge.
for row = 1, gridSize do
	if not OnBridge(row, 1) then
		Set(row, water_first, shore)
		Set(row, water_last, shore)
		if row % FISH_SPACING == 1 then
			Set(row, water_first + 2, fish)
			Set(row, water_last - 2, fish)
		end
	end
end

-- Starts take a player index from 0, as on the setup screen.
local function PlaceStart(player, row, col)
	Set(row, col, start)
	terrainLayoutResult[row][col].playerIndex = player - 1
end

sides[1].col = math.ceil(upright / 2)
sides[2].col = gridSize - math.floor(upright / 2)
for _, side in ipairs(sides) do
	for index, player in ipairs(side.players) do
		local row = math.floor(gridSize * (index - 0.5) / #side.players + 0.5)
		PlaceStart(player, math.max(2, math.min(gridSize - 1, row)), side.col)
	end
end

-- Extra gold and stone at the back of each upright, against the map edge.
Set(2, 2, tt_gold_large)
Set(gridSize - 1, 2, tt_stone_large)
Set(2, gridSize - 1, tt_gold_large)
Set(gridSize - 1, gridSize - 1, tt_stone_large)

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
	return terrain ~= water and terrain ~= shore and terrain ~= fish
end
-- One halfway along each bridge and one where the link meets in the middle, all three out in the open.
PlaceSacredSite(bridges[1].centre, middle, OnLand)
PlaceSacredSite(bridges[2].centre, middle, OnLand)
PlaceSacredSite(middle, middle, OnLand)
