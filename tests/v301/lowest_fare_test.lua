-- (Soulcab 1.0.0) Every fare is offered, whatever it is, a free ride too; only a driver whose message says no fare is left out.
-- Net.Beacons noFare, W.IsHidden. Loaded by tests/run.lua with its helper table T.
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
	f[10] = r.W.Faction()
	f[8], f[9], f[11], f[13], f[14], f[16] = "1", "4", o.ver or "2.9.33", "0", "1", "1"
	f[29] = ({ ["EU-PvE"] = "A", ["EU-PvP"] = "B", ["EU-RP"] = "C", ["EU-RPPvP"] = "D" })[r.W.Ruleset() or ""] or ""
	f[33] = o.hour or ""
	if not w:player(name) then w:addBot(name, { spot = "Ratchet" }) end
	w:inject(name, "D~1~" .. table.concat(f, "~"), "CHANNEL")
	w:advance(0.5)
end
local function has(list, key)
	for _, d in ipairs(list or {}) do if (d.key or d.d and d.d.key) == key then return true end end
	return false
end
-- where the driver is offered
local function offered(W, key)
	return table.concat({ tostring(has(W.DriversSorted(), key)), tostring(has(W.DriverList.OpenFor("Ratchet"), key)),
		tostring(has(W.UI.Drivers(), key)), tostring(has(W.Booking.Plan("Ratchet").drivers, key)) }, " ")
end
local YES = "true true true true"

test("301 lowest fare: every fare is offered, and says what it is, free too", function()
	local w, r, W = rider()
	local low, fair = W.Key(LOW), W.Key(FAIR)
	hear(w, r, FAIR, 10000)
	for _, copper in ipairs({ 9999, 5000, 4999, 1, 0, 10000, 0 }) do
		hear(w, r, LOW, copper)
		eq(offered(W, low), YES, copper .. " copper")
		eq(W.drivers[low].price, copper, "at that fare")
		eq(W.IsHidden(low), false)
		eq(offered(W, fair), YES, "nobody else is touched")
	end
	for _ = 1, 21 do w:advance(30) hear(w, r, LOW, 0) hear(w, r, FAIR, 10000) end -- (a lowered fare settles first)
	eq(W.DriversSorted()[1].key, low, "a free driver is first by price")
	eq(W.UI.Drivers()[1].key, low, "on the screen too")
	eq(W.DriverList.PlaceGroups(W.DriversSorted())[1].minPrice, 0, "the place's lowest fare is free")
	T.clean(w)
end)

test("301 lowest fare: what is no fare is never a free ride: not listed, and one listed goes", function()
	for _, bad in ipairs({ "", "x", "-1", "1.5", "0x0", "free", " 0" }) do
		local w, r, W = rider()
		local low = W.Key(LOW)
		hear(w, r, LOW, bad)
		eq(W.drivers[low], nil, "not listed: '" .. bad .. "'")
		hear(w, r, LOW, 0)
		ok(W.drivers[low], "listed as soon as they say one")
		T.clean(w)
	end
end)

test("301 lowest fare: SOULCAB HOUR's fare is offered in the hour and not after it", function()
	local w, r, W = rider()
	local low, on = W.Key(LOW), true
	W.WuberHourHeard = function() return on end
	hear(w, r, LOW, W.WUBER_HOUR_PRICE, { hour = "1" })
	eq(W.drivers[low] and W.drivers[low].wuberHour, true, "setup")
	eq(offered(W, low), YES, "in the hour")
	on = false
	w:advance(12)
	eq(offered(W, low), YES, "the hour is over: 67s is a fare like any other")
	eq(W.drivers[low].wuberHour, nil, "without the hour's mark")
	hear(w, r, LOW, 20000)
	eq(offered(W, low), YES, "their usual fare again")
	T.clean(w)
end)
