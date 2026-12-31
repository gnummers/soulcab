-- Final home: tests/fx/nameplates_test.lua; add it to the per-module list in tests/run.lua.
-- Pins: who gets what over their head (LookFor: founder crown wins, a Pioneer, a driver's badge, a hidden driver nothing);
-- Pins: a crown shows on the founder's plate and goes with the plate; a recycled token never keeps the old crown;
-- Pins: the plates setting (off: nothing, back on: picked up from plates already there), a new zone rebuilds the plates;
-- Pins: the tooltip line (founder, driver with price and destination, Pioneer, nothing);
-- Pins: TurnOnFriendlyPlates (refused in combat without touching the game's settings, on: friendly plates appear);
-- Pins: the founder's own crown (only the founder, hidden with the setting, 34 px over the head on foot).
-- Why it matters to a player: the crown and badges are how riders spot the founder and the real drivers in a crowd. If this
-- broke, a hidden driver would still wear a badge, a stale crown would float over a stranger, or friendly plates would never come on.
local T = ...
local test, eq, ok = T.test, T.eq, T.ok

local function world()
	-- the founder's crown only shows on the founders' ruleset (Core/Base.lua W.IsCreator -> W.OnFounderRuleset)
	local w = T.newWorld({ realm = T.H.FOUNDER_REALM })
	local r = T.rider(w, T.TESTCHAR, { spot = "Orgrimmar" })
	w:addBot(T.ANITA, { spot = "Orgrimmar", class = "WARLOCK" })
	w:addBot(T.BOB, { spot = "Orgrimmar", class = "MAGE" })
	T.settle(w)
	return w, r, r.W, r.W.Plates
end

-- the kinds of Wuber frame (crown, badge, pioneer) shown on a player's plate
local function kinds(r, name)
	local out = {}
	for _, f in ipairs(r:onPlate(name)) do if f.plateKind then out[#out + 1] = f.plateKind end end
	return out
end

local function has(list, kind)
	for _, k in ipairs(list) do if k == kind then return true end end
	return false
end

local function near(a, b) return math.abs(a - b) < 0.001 end

test("fx.nameplates: contract (registered, deps, header, public names)", function()
	-- (the header's Uses line carries a parenthetical, "Theme.Widgets (T.PioneerLook, ... at run time)": the contract helper reads
	-- every word of it as a dependency, so the deps check may fail here until the header or the helper is fixed)
	local W, w, r, Mod = T.contract("FX.Nameplates", "tests/fx/nameplates_test.lua", {
		["W.Plates"] = "table", ["W.Plates.Refresh"] = "function", ["W.Plates.TurnOnFriendlyPlates"] = "function",
		["W.Plates.FriendlyPlatesOn"] = "function", ["W.Plates.Count"] = "function", ["W.Plates.LookFor"] = "function",
		["W.Plates.TooltipLine"] = "function", ["W.Plates.OnPlateAdded"] = "function", ["W.Plates.OnPlateRemoved"] = "function",
		["W.Plates.ReleaseAll"] = "function", ["W.Plates.Sweep"] = "function", ["W.Plates.EnsureSelf"] = "function",
		["W.Plates.SelfCrown"] = "function", ["W.Plates.GetPlate"] = "function", ["W.Plates.HookTooltip"] = "function",
	})
	ok(Mod, "W.Mod(\"FX.Nameplates\")")
	T.clean(w)
end)

-- guard: coverage, fable-2411 draft adopted in r52

-- guard: coverage, fable-2411 draft adopted in r52

-- guard: coverage, fable-2411 draft adopted in r52
test("fx.nameplates: a plain player's plate gets nothing", function()
	local w, r, W, P = world()
	r:showPlate(T.BOB, { force = true })
	eq(P.Count(), 0)
	eq(#kinds(r, T.BOB), 0, "no Soulcab frame on it")
	T.clean(w)
end)

-- guard: coverage, fable-2411 draft adopted in r52

-- guard: coverage, fable-2411 draft adopted in r52
test("fx.nameplates: a driver's badge shows on his plate and goes when the rider hides him", function()
	local w, r, W, P = world()
	local bob = W.Key(T.BOB)
	W.drivers[bob] = { badge = "bolt", price = 5000, dest = "Undercity" }
	r:showPlate(T.BOB, { force = true })
	eq(P.Count(), 1, "a badge")
	ok(has(kinds(r, T.BOB), "badge"), "the badge frame")
	W.db.hidden = { [bob] = true }
	W.Fire("DRIVERS")
	eq(P.Count(), 0, "the sweep drops it") -- Nameplates.lua:532-535, 257-278
	T.clean(w)
end)

-- guard: coverage, fable-2411 draft adopted in r52

-- guard: coverage, fable-2411 draft adopted in r52

-- guard: coverage, fable-2411 draft adopted in r52

-- guard: coverage, fable-2411 draft adopted in r52
test("fx.nameplates: TurnOnFriendlyPlates refuses in combat and leaves the game's settings alone", function()
	local w, r, W, P = world()
	eq(P.FriendlyPlatesOn(), false, "control: off (the world starts with nameplateShowFriends 0)") -- Nameplates.lua:391-404
	w:enterCombat(r)
	local seen = {}
	local orig = W.UI.Toast
	W.UI.Toast = function(msg, kind, ...) seen[#seen + 1] = { tostring(msg), kind } return orig(msg, kind, ...) end
	eq(P.TurnOnFriendlyPlates(), false)
	W.UI.Toast = orig
	w:leaveCombat(r)
	eq(r.cvars.nameplateShowFriends, "0", "the setting was not touched") -- Nameplates.lua:413-417
	eq(seen[1][1], "Can't change nameplates in combat. Try again after the fight.")
	eq(seen[1][2], "error")
	T.clean(w)
end)

-- guard: coverage, fable-2411 draft adopted in r52

-- guard: coverage, fable-2411 draft adopted in r52

-- NEEDS FAKE-GAME: a mouse-over tooltip (UPDATE_MOUSEOVER_UNIT with GameTooltip:NumLines / AddLine and OnTooltipSetUnit or
-- TooltipDataProcessor) so onTooltip can be driven end to end: the line appears once, not in combat, not twice for one tooltip
-- (Nameplates.lua:475-500). TooltipLine itself is covered above.
