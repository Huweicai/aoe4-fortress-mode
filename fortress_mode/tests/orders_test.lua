-- Wave orders: the group is ordered once per target and again when the AI pulls it back; squads that neither move
-- nor fight are sent on one by one, with a plain move and then an attack move in turn.
-- Run: lua tests/orders_test.lua assets/scar/winconditions/fortress_mode.scar
local path = arg[1]
setmetatable(_G, { __index = function(_, name) if name:match("^[A-Z]") then return function() end end end })
function import() end
function print() end

local orders, now, group_at = { }, 0, { x = 0, z = 0 }
local building = { x = 100, z = 0 }
-- Two squads: "a" and "b", each with a position and whether it attacked lately.
local squads = { a = { x = 0, z = 0, attacking = false }, b = { x = 0, z = 0, attacking = false } }
local single = { }
function World_GetGameTime() return now end
function World_DistancePointToPoint(a, b) return math.sqrt((a.x - b.x) ^ 2 + (a.z - b.z) ^ 2) end
function SGroup_CountSpawned() return 2 end
function SGroup_GetPosition() return group_at end
function SGroup_CreateIfNotFound() return single end
function SGroup_Clear(g) for k in pairs(g) do g[k] = nil end end
function SGroup_Add(g, squad) g[#g + 1] = squad end
function SGroup_ForEach(_, f) f(nil, 1, "a"); f(nil, 2, "b") end
function Squad_GetID(squad) return squad end
function Squad_GetPosition(squad) return { x = squads[squad].x, z = squads[squad].z } end
function Squad_IsAttacking(squad) return squads[squad].attacking end
function Entity_IsValid() return true end
function Entity_FromID() return building end
function Entity_GetID() return 7 end
function Entity_GetPosition(e) return e end
function Cmd_Move(g) table.insert(orders, "move " .. g[1]) end
function Cmd_AttackMove(g) table.insert(orders, "attack " .. g[1]) end

assert(load(io.open(path):read("a") .. "\n_T = { OrderIfNeeded = OrderIfNeeded, KickIdleSquads = KickIdleSquads }", "@" .. path))()

local failed = 0
local function check(name, ok) io.write((ok and "PASS " or "FAIL ") .. name .. "\n"); if not ok then failed = failed + 1 end end
local function attack(group) table.insert(orders, "group attack") end
local force = { attacker = { index = 2 }, target = { index = 1 }, building_id = 7, building_owner = { }, army = "army",
	last_orders = { }, nearest = { }, squads = { } }
local function group_pass(x, z) group_at = { x = x, z = z }; now = now + 10; orders = { }; _T.OrderIfNeeded(force, "army", attack); return table.concat(orders, ", ") end
local function squad_pass() now = now + 10; orders = { }; _T.KickIdleSquads(force); return table.concat(orders, ", ") end

check("first pass: the group attacks its target", group_pass(-400, 0) == "group attack")
check("walking the long way round, further off: no new order", group_pass(-300, 0) == "" and group_pass(-300, 120) == "")
check("pulled 150 m back by the AI: ordered forward again", group_pass(-600, 0) == "group attack")

check("first look at the squads: nothing yet", squad_pass() == "")
squads.a.x, squads.b.attacking = 40, true
check("one walking, one fighting: left alone", squad_pass() == "")
check("still within the cooldown: left alone", squad_pass() == "")
squads.b.attacking = false
check("both idle after the cooldown: each gets a plain move", squad_pass() == "move a, move b")
squads.a.x = 80
check("a walking, b still idle but within its cooldown: left alone", squad_pass() == "" and squad_pass() == "")
check("both idle again: now an attack move, to fight once there", squad_pass() == "attack a, attack b")

if failed > 0 then error(failed .. " failed") end
io.write("ALL OK\n")
