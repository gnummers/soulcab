-- (3.0.2) The line in the game's own tooltip over a driver's character. Soulcab 1.0.0: it names every fare, one under 1g too (Wuber left those out).
-- FX.Nameplates TooltipLine. Loaded by tests/run.lua with its helper table T.
local T = ...
local test, eq, ok = T.test, T.eq, T.ok

local LOW, FAIR = "Low Lock", "Fair Lock"

local function rider()
	local w = T.newWorld()
	local r = T.rider(w, T.TESTCHAR)
	T.settle(w)
	r.W.UI.Toggle(true)
	w:advance(3)
	return w, r, r.W
end
-- a D of that driver on the channel
local function hear(w, r, name, price, o)
	o = o or {}
	local f = {}
	for i = 1, 34 do f[i] = "" end
	f[1], f[2], f[3], f[4], f[5], f[6], f[7] = "Ratchet", "1413", "500", "500", tostring(price), "Svc", o.state or "open"
	f[8], f[9], f[11], f[13], f[14], f[16] = "1", "4", o.ver or "2.9.33", "0", "1", "1"
	f[29] = ({ ["EU-PvE"] = "A", ["EU-PvP"] = "B", ["EU-RP"] = "C", ["EU-RPPvP"] = "D" })[r.W.Ruleset() or ""] or ""
	f[33] = o.hour or ""
	if not w:player(name) then w:addBot(name, { spot = "Ratchet" }) end
	w:inject(name, "D~1~" .. table.concat(f, "~"), "CHANNEL")
	w:advance(0.5)
end

test("302 hover fare: the line over a driver's character shows every fare, one under 1g too", function()
	local w, r, W = rider()
	local line = W.Plates.TooltipLine
	hear(w, r, FAIR, 10000)
	hear(w, r, LOW, 10000)
	local low, fair = W.Key(LOW), W.Key(FAIR)
	ok(tostring(line(fair)):find(W.Money(10000), 1, true), "1g is named: " .. tostring(line(fair)))
	for _, price in ipairs({ 9900, 100, 5000 }) do
		W.drivers[low].price = price
		eq(W.IsHidden(low), false, "not hidden at " .. price)
		local said = tostring(line(low))
		ok(said:find(W.Money(price), 1, true), "its fare: " .. said)
		ok(said:find(W.L["Soulcab driver"], 1, true) and said:find("Ratchet", 1, true), "a Soulcab driver, and where to: " .. said)
	end
	hear(w, r, "Free Lock", 0)
	ok(tostring(line(W.Key("Free Lock"))):find("free", 1, true), "a free one: " .. tostring(line(W.Key("Free Lock"))))
	T.clean(w)
end)
