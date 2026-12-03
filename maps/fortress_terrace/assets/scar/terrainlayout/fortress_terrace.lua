-- Fortress Terrace: three levels of ground, parted by cliffs alone, like a mountain road.
-- The team in slot 1 holds the top level, a square plateau in the middle. A ring terrace one level lower runs
-- round it, and the plateau reaches out across the ring in two places, cutting it into two halves. The other teams
-- start on the plains below. From the plains a ramp climbs onto each half of the ring at one corner; the way on up
-- to the plateau is a second ramp at the far end of that half, so attackers walk two sides of the plateau, under
-- its cliff, before they can climb.
--
--   plains . . . . . . . . . . . . . . .
--   . . . r=========================+ .      r : ramp up from the plains, at opposite corners
--   . . . |   ring terrace          | .      R : ramp up to the plateau, at the far end of each half
--   . . . ###+-------------------+  | .      # : the plateau reaching across the ring
--   . . . |  R    plateau        |  | .
--   . . . |  |    P1       P2    R  | .
--   . . . |  +-------------------+###.
--   . . . +=========================r . .

-- Tuning. One coarse square is METERS_PER_SQUARE wide.
local METERS_PER_SQUARE = 16
-- The plateau is a square this share of the map wide; the ring and the plains take the rest.
-- 0.62 at first; 0.5 takes 30% off the walled-in area, ring and all.
local PLATEAU_SHARE = 0.5
-- Two squares, about 32 m: at four the middle of the ring was out of reach of a keep on the plateau.
local RING_WIDTH = 2
-- Ramps are this many squares across; each takes the cliff's edge square and the one in front of it.
local RAMP_WIDTH = 4
-- The ramp up to the plateau climbs about 30 m, against about 13 m for the one onto the ring, so it runs this many
-- squares deep: the ring square in front of the cliff and the rest cut into the plateau. Two squares deep, as at
-- first, made a slope steeper than units would path over: waves stood under the cliff instead.
local RAMP_HIGH_DEPTH = 4
-- How far the ramp up to the plateau stops short of the plateau's reach across the ring.
local RAMP_SETBACK = 1
-- The plateau's reach across the ring is this many squares wide.
local REACH_WIDTH = 2

-- One terrain per level. Which plateau types stack into two clear cliffs is what Terrain Lab measures.
local plains = tt_plains
local ring = tt_plateau_standard
local plateau = tt_plateau_high
local ramp_low = tt_hills_low_rolling
local ramp_high = tt_hills_med_rolling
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

-- The plateau in the middle, the same distance from every edge, and the ring round it.
local plateau_side = math.floor(gridSize * PLATEAU_SHARE + 0.5)
if (gridSize - plateau_side) % 2 == 1 then
	plateau_side = plateau_side - 1
end
local top_first = (gridSize - plateau_side) / 2 + 1
local top_last = top_first + plateau_side - 1
local ring_first = top_first - RING_WIDTH
local ring_last = top_last + RING_WIDTH
Box(ring_first, ring_last, ring_first, ring_last, ring)
Box(top_first, top_last, top_first, top_last, plateau)

-- The plateau reaches across the ring on the left just below the top left corner, and on the right just above
-- the bottom right corner, so each half of the ring is a long L.
Box(top_first + 1, top_first + REACH_WIDTH, ring_first, top_first - 1, plateau)
Box(top_last - REACH_WIDTH, top_last - 1, top_last + 1, ring_last, plateau)

-- Ramps up from the plains, into the top left and bottom right corners of the ring.
Box(ring_first - 1, ring_first, ring_first, ring_first + RAMP_WIDTH - 1, ramp_low)
Box(ring_last, ring_last + 1, ring_last - RAMP_WIDTH + 1, ring_last, ramp_low)

-- Ramps up to the plateau, at the far end of each half: on the right just above the reach there, on the left just
-- below the reach there.
local right_ramp_last = top_last - REACH_WIDTH - RAMP_SETBACK
Box(right_ramp_last - RAMP_WIDTH + 1, right_ramp_last, top_last - RAMP_HIGH_DEPTH + 2, top_last + 1, ramp_high)
local left_ramp_first = top_first + REACH_WIDTH + 1 + RAMP_SETBACK
Box(left_ramp_first, left_ramp_first + RAMP_WIDTH - 1, top_first - 1, top_first + RAMP_HIGH_DEPTH - 2, ramp_high)

-- Starts take a player index from 0, as on the setup screen.
local function PlaceStart(player, row, col)
	Set(row, col, start)
	terrainLayoutResult[row][col].playerIndex = player - 1
end

-- Defenders on the plateau, on the line from the left ramp to the right one, a few squares in from each.
local middle = math.ceil(gridSize / 2)
local inset = RAMP_HIGH_DEPTH + 3
local first_row, first_col = left_ramp_first + 1, top_first + inset
local last_row, last_col = right_ramp_last - 1, top_last - inset
for index, player in ipairs(defenders) do
	local t = #defenders == 1 and 0.5 or (index - 1) / (#defenders - 1)
	PlaceStart(player, math.floor(first_row + (last_row - first_row) * t + 0.5), math.floor(first_col + (last_col - first_col) * t + 0.5))
end

-- Attackers on the plains, alternately above and below the ring. Each row keeps clear of the ramp at its own end,
-- so nobody starts at the foot of a ramp; the lower row is the upper one turned round the middle.
local plains_middle = math.ceil(ring_first / 2)
local sides = { { }, { } }
for index, player in ipairs(attackers) do
	table.insert(sides[(index - 1) % 2 + 1], player)
end
local clear_first = ring_first + RAMP_WIDTH + 3
local clear_last = gridSize - 2
for side, players in ipairs(sides) do
	for index, player in ipairs(players) do
		local row = plains_middle
		local col = math.floor(clear_first + (clear_last - clear_first) * (index - 0.5) / #players + 0.5)
		if side == 2 then
			row, col = gridSize + 1 - row, gridSize + 1 - col
		end
		PlaceStart(player, row, col)
	end
end

-- Gold and stone on the plateau, one pair beside each ramp up to it, two squares in.
Set(left_ramp_first + RAMP_WIDTH + 1, top_first + 2, tt_gold_large)
Set(left_ramp_first + RAMP_WIDTH + 3, top_first + 2, tt_stone_large)
Set(right_ramp_last - RAMP_WIDTH - 1, top_last - 2, tt_gold_large)
Set(right_ramp_last - RAMP_WIDTH - 3, top_last - 2, tt_stone_large)
-- A sacred site in the middle of the plateau, held by whoever holds the plateau.
Set(middle, middle, tt_holy_site)
