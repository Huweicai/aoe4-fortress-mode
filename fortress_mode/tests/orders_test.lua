-- Wave orders: a group stuck under a cliff, or pulled back by the AI, is sent marching; one walking the long way
-- round is left alone; a marching group attacks once it is at its target, on the same level.
-- Run: lua tests/orders_test.lua assets/scar/winconditions/fortress_mode.scar
local path = arg[1]
setmetatable(_G, { __index = function(_, name) if name:match("^[A-Z]") then return function() end end end })
function import() end
function print() end

local orders, now, group_at = { }, 0, { x = 0, z = 0 }
-- The target stands on a plateau 30 m up from x = 50 on; south of z = -500 the ground is a gentle hill instead.
local building = { x = 100, z = 0 }
function World_GetHeightAt(x, z) if z < -500 then return x >= 50 and 26 or 18 end return x >= 50 and 48 or 18 end
function World_GetGameTime() return now end
function World_DistancePointToPoint(a, b) return math.sqrt((a.x - b.x) ^ 2 + (a.z - b.z) ^ 2) end
function SGroup_CountSpawned() return 10 end
function SGroup_GetPosition() return group_at end
function Entity_IsValid() return true end
function Entity_FromID() return building end
function Entity_GetID() return 7 end
function Entity_GetPosition(e) return e end
function Cmd_Move(group, pos) table.insert(orders, "move") end

assert(load(io.open(path):read("a") .. "\n_T = { OrderIfNeeded = OrderIfNeeded }", "@" .. path))()

local failed = 0
local function check(name, ok) io.write((ok and "PASS " or "FAIL ") .. name .. "\n"); if not ok then failed = failed + 1 end end
local function attack(group, target) table.insert(orders, "attack") end
local force = { attacker = { index = 2 }, target = { index = 1 }, building_id = 7, building_owner = { }, army = "army",
	last_orders = { }, last_positions = { }, nearest = { }, marching = { } }
local function pass(x, z) group_at = { x = x, z = z }; now = now + 5; orders = { }; _T.OrderIfNeeded(force, "army", attack); return orders[1] end

check("first pass: attack the target", pass(-400, 0) == "attack")
check("walking: no new order", pass(-300, 0) == nil)
check("walking the long way round, further from the target: no new order", pass(-300, 120) == nil)
check("standing under the cliff 60 m below the target: stuck, marching", pass(40, 0) == nil and pass(40, 0) == "move")
check("marching on: no new order", pass(40, 60) == nil)
check("up on the plateau within reach: attack", pass(60, 10) == "attack")
check("fighting at the target, standing still: left alone", pass(60, 10) == nil and pass(60, 10) == nil)
force.last_orders, force.nearest = { }, { }
pass(-100, 0)
check("pulled far back by the AI: marching again", pass(-400, 0) == "move")

-- A building 8 m up a gentle hill, 100 m off: the group is at it, fighting, and must not be sent marching.
building = { x = 100, z = -600 }
force.last_orders, force.nearest, force.last_positions, force.marching = { }, { }, { }, { }
pass(0, -600)
check("8 m up a hill 100 m off: fighting there, left alone", pass(0, -600) == nil and pass(0, -600) == nil)

if failed > 0 then error(failed .. " failed") end
io.write("ALL OK\n")
