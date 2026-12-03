-- Terrain survey: the file it writes, against a small fake world.
-- Run: lua tests/survey_test.lua assets/scar/winconditions/fortress_mode.scar
local path = arg[1]
setmetatable(_G, { __index = function(_, name) if name:match("^[A-Z]") then return function() end end end })
function import() end
function print() end

local files, rules, removed = { }, { }, false
function Misc_WriteFile(file, text) if file:match("^userdata:") then files[file] = text return #text end return 0 end
function Misc_AppendToFile(file, text) files[file] = files[file] .. text return #text end
function Rule_AddInterval(fn) table.insert(rules, fn) end
function Rule_AddOneShot(fn) fn() end
function Rule_RemoveMe() removed = true end
function World_GetWidth() return 64 end
function World_GetLength() return 32 end
-- Ground rises 1 m every 4 m east; water west of x = -24; a cliff nobody can stand on at x = 10.
function World_GetHeightAt(x, z) return (x + 32) / 4 end
function World_GetTerrainCellType(x, z) return x < -24 and 2 or 1 end
-- A building put up at (bx, bz) blocks a 12 m square; a villager is pushed out to its edge.
local building = nil
function World_GetSpawnablePosition(pos)
	if math.abs(pos.x - 10) < 2 then return { x = pos.x + 6, z = pos.z } end
	if building and math.abs(pos.x - building.x) < 6 and math.abs(pos.z - building.z) < 6 then return { x = building.x + 6, z = pos.z } end
	return pos
end
function Entity_Create(ebp, player, pos) if ebp == "ebp:scar_stable" then error("no stable") end return pos end
function Entity_Spawn(pos) building = pos end
function Entity_Destroy() building = nil end
function World_Pos(x, y, z) return { x = x, y = y, z = z } end
function World_DistancePointToPoint(a, b) return math.sqrt((a.x - b.x) ^ 2 + (a.z - b.z) ^ 2) end
function World_GetGameTime() return 30 end
function Player_CanPlaceStructureOnPosition(_, _, _, pos) return pos.x > 0 end
function Player_GetTeam(id) return id == "human" and 0 or 1 end
function Player_GetStartingPosition(id) return id == "human" and { x = 20, z = 0 } or { x = -20, z = 0 } end
function AI_IsAIPlayer(id) return id ~= "human" end
function Cardinal_ConvertTypeToSquadBlueprint(types) return "sbp:" .. types[1] end
function Cardinal_ConvertTypeToEntityBlueprint(type_name) return "ebp:" .. type_name end
function SGroup_CountSpawned() return 1 end
function SGroup_GetPosition() return { x = -5, z = 0 } end
function Squad_GetFirstEntity() return "villager" end
PLAYERS = { { id = "human", index = 1 }, { id = "ai", index = 2 } }

assert(load(io.open(path):read("a"), "@" .. path))()

local failed = 0
local function check(name, ok) io.write((ok and "PASS " or "FAIL ") .. name .. "\n"); if not ok then failed = failed + 1 end end

FORT_StartSurvey()
local grid, walk = rules[1], rules[2]
check("grid and walkers scheduled", grid == FORT_SurveyTick and walk == FORT_SurveyWalkers)
for _ = 1, 10 do if not removed then grid() end end
check("grid rule stops when done", removed)
local text = files["userdata:fortress_survey.txt"]
check("written to userdata", text ~= nil)
check("header", text:match("SURVEY width=64 length=32 step=4 columns=16 rows=8 build_step=16") ~= nil)
check("both players with their starts", text:match("PLAYER index=1 ai=false team=0 x=20.0") and text:match("PLAYER index=2 ai=true"))
check("eight height rows", select(2, text:gsub("\nH %d+ ", "")) == 8)
check("heights in decimetres, west to east", text:match("\nH 0 5 15 25 35 ") ~= nil)
check("water on the two west columns", text:match("\nW 0 2211111111111111\n") ~= nil)
check("the cliff column cannot be stood on", text:match("\nP 0 1111111111011111\n") ~= nil)
check("houses only east of the middle", text:match("\nB 0 0011\n") ~= nil and text:match("\nB 1 0011\n") ~= nil)
check("grid finished", text:match("GRID DONE") ~= nil)
check("one walker of each kind from the AI", select(2, text:gsub("WALK from=2 kind=", "")) == 3)
local footprint = rules[3]
check("footprints scheduled after the grid", footprint == FORT_SurveyFootprint)
for _ = 1, 20 do removed = false; footprint(); if removed then break end end
text = files["userdata:fortress_survey.txt"]
check("open ground measured first, nothing in the way", text:match("FOOTPRINT type=none x=80.0 z=0.0 width_x=0.0 width_z=0.0") ~= nil)
check("a keep measures its 12 m square", text:match("FOOTPRINT type=scar_keep x=80.0 z=0.0 width_x=12.0 width_z=12.0") ~= nil)
check("a building that cannot be made is skipped", text:match("FOOTPRINT type=scar_stable not built") ~= nil)
check("footprints done, building removed", text:match("FOOTPRINTS DONE") ~= nil and building == nil)
removed = false
walk()
check("walker positions logged", text ~= files["userdata:fortress_survey.txt"] and files["userdata:fortress_survey.txt"]:match("AT from=2 kind=ram t=0 x=%-5.0 z=0.0 h=6.8 left=25") ~= nil)

if failed > 0 then error(failed .. " failed") end
print = io.write
io.write("ALL OK\n")
