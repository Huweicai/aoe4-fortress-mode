-- Fortress Canyon: the map is split down the middle. The team in slot 1 holds the west half: its plains, and two
-- highlands that run from there to the middle line, one in the north and one in the south, out to the map's edges.
-- An S-shaped canyon three squares wide runs between them, from the middle line west to our plains, where it opens a
-- little like a horn. The other teams start on the open east half. The highlands end there in sheer cliffs and are
-- climbed only from our side, so attackers must come through the canyon, under both cliffs, to reach us at all.
-- Three sacred sites: one on our plains, one on theirs, and one in the middle of the canyon.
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
local CANYON_WIDTH = 3
-- Over its last FLARE_LENGTH squares at the west end it opens evenly to FLARE_WIDTH where it meets our plains.
local FLARE_LENGTH = 3
local FLARE_WIDTH = 8
-- The S: one full wave along the narrow part, up to BEND squares off the middle each way, one square for every
-- BEND_SPAN squares of length, so a short canyon on a small map is not bent into one-square stubs of highland. Each
-- column moves at most one square off the last, so neighbouring columns always overlap and the floor stays walkable.
local BEND = 2
local BEND_SPAN = 5
-- Ramps are this many squares across and RAMP_DEPTH deep: the highland's edge square and our plains square in front of
-- it, as on Fortress Terrace's ramps onto its ring, which climb the same plateau.
local RAMP_WIDTH = 4
local RAMP_DEPTH = 2
-- Starts keep at least this many squares clear of the map's edge, sacred sites HOLY_EDGE: on the smallest map our
-- plains are too crowded for a site three in from the edge to keep clear of three town centres.
local EDGE = 3
local HOLY_EDGE = 2

-- The highland is the plateau of Fortress Terrace's ring. tt_plateau_high straight onto plains came out as one big
-- heap of rock that nobody could stand on, in Terrain Lab and in the first game of this map alike: it only works
-- stacked on another plateau.
local plains = tt_plains
local highland = tt_plateau_standard
local ramp = tt_hills_low_rolling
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
local ramp_squares = { }
for _, first in ipairs({ north_ramp_first, south_ramp_first }) do
	for row = first, first + RAMP_WIDTH - 1 do
		for col = home_last, home_last + RAMP_DEPTH - 1 do
			table.insert(ramp_squares, { row, col })
		end
	end
end

-- Starts take a player index from 0, as on the setup screen.
local starts = { }
local function PlaceStart(player, row, col)
	Set(row, col, start)
	terrainLayoutResult[row][col].playerIndex = player - 1
	table.insert(starts, { row, col })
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

-- A sacred site on each side's plains, on the square in cols c0..c1 furthest from every start and ramp, so it sits in
-- open ground away from the town centres; ties go to the first, scanning from the top, so the map stays the same.
local function FarthestSquare(c0, c1)
	local best, best_row, best_col = -1, nil, nil
	for row = HOLY_EDGE, gridSize + 1 - HOLY_EDGE do
		for col = c0, c1 do
			local nearest = math.huge
			for _, list in ipairs({ starts, ramp_squares }) do
				for _, square in ipairs(list) do
					nearest = math.min(nearest, math.max(math.abs(square[1] - row), math.abs(square[2] - col)))
				end
			end
			if nearest > best then
				best, best_row, best_col = nearest, row, col
			end
		end
	end
	return best_row, best_col
end
local west_row, west_col = FarthestSquare(HOLY_EDGE, home_last - 2)
Set(west_row, west_col, tt_holy_site)
-- On their side only the middle half of the plains, to keep it off the cliff and out of range from our highland.
local quarter = math.floor((gridSize - east_first) / 4)
local east_row, east_col = FarthestSquare(east_first + quarter, gridSize - quarter)
Set(east_row, east_col, tt_holy_site)
-- And one on the canyon floor halfway along, in the middle of its width.
local canyon_middle = math.floor((highland_first + highland_last) / 2 + 0.5)
Set(math.floor((canyon_top[canyon_middle] + canyon_bottom[canyon_middle]) / 2), canyon_middle, tt_holy_site)
