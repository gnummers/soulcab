-- tests/v3_plates/mouse_test.lua: nothing Wuber draws over heads takes the mouse. The crown over your own head hangs in the middle of
-- the game world, right where a player points and clicks: hover, both buttons and the wheel reach what lies under it.
-- (The fake game does not turn the mouse on when a frame gets an OnEnter, as the real one very likely does: so no such script at all.)
local T = ...
local test, eq, ok = T.test, T.eq, T.ok
local S = T.H.state
local SCRIPTS = { "OnEnter", "OnLeave", "OnMouseDown", "OnMouseUp", "OnMouseWheel", "OnClick" }

-- every frame of a mark: itself and all under it
local function takers(frame, out)
	out = out or {}
	if S[frame].mouse then out[#out + 1] = "takes the mouse" end
	if S[frame].wheel then out[#out + 1] = "takes the wheel" end
	for _, name in ipairs(SCRIPTS) do if frame:HasScript(name) and frame:GetScript(name) then out[#out + 1] = name end end
	for _, child in ipairs({ frame:GetChildren() }) do takers(child, out) end
	return out
end

test("over heads: names, stars, shades and emblems on others take no mouse either", function()
	local w = T.newWorld({ realm = T.H.FOUNDER_REALM })
	local c = T.rider(w, T.TESTCHAR)
	T.settle(w)
	local W, P = c.W, c.W.Plates
	for _, n in ipairs({ "Mia", "Glow", "Shady", "Pio" }) do w:addBot(n) end
	local function row(name, more)
		local key = W.Key(name)
		local d = { name = name, short = name, key = key, dest = "Undercity", price = 12500, state = "open", team = 3, at = W.Now(), seen = W.Now(), heard = W.Now(), ver = W.GLOW.VER }
		for k, v in pairs(more) do d[k] = v end
		if d.glow then d.glowTier = W.GlowTier(d.glow) end
		W.drivers[key] = d
	end
	row("Mia", { rank = 99999 })
	row("Glow", { glow = "X" })
	W.PIONEERS = { riders = { x = { "Pio" } }, drivers = {} }
	W.PioneerKind = function(name) return W.Key(name) == W.Key("Pio") and "rider" or nil end
	W.BallerMark("Shady", "2", W.WallNow() + 5000)
	P.GLOW.dirty = true
	local unit = {}
	for _, n in ipairs({ "Mia", "Glow", "Shady", "Pio" }) do unit[n] = c:showPlate(n, { force = true }) end
	w:advance(2.5)
	local marks = { name = P.TopRankHolder(unit.Mia), stars = P.GlowHolder(unit.Glow), shades = P.BallerHolder(unit.Shady) }
	for _, f in ipairs(c:onPlate("Pio")) do if f.orb and f.halo then marks.emblem = f end end
	for _, what in ipairs({ "name", "stars", "shades", "emblem" }) do
		ok(marks[what], "control: " .. what .. " are up")
		local bad = {}
		for _, t in ipairs(takers(marks[what])) do if t:find("takes") then bad[#bad + 1] = t end end
		eq(table.concat(bad, ", "), "", what .. ": the mouse goes through")
	end
	T.clean(w)
end)
