-- (Soulcab 1.0.0) No floor: any fare may be set and is heard, 0 is a free ride, and the driver is warned below what the original
-- Wuber shows (W.WUBER_SHOWS, 1g). A rider always pays the price they saw: whole rides between this tree's Wuber and main's (tests/oldnew/), WUBER HOUR both ways,
-- free and cheap rides, and rides agreed at 50s before the update (the released code of tests/fixtures/reload/, tests/lib/reload_ride.lua).
-- Loaded by tests/run.lua with its table T.
local T = ...
local test, ok, eq = T.test, T.ok, T.eq
local X = dofile(T.dir .. "/lib/twin.lua")(T)
local P = dofile(T.dir .. "/oldnew/lib.lua")(T)
local Ride = dofile(T.dir .. "/lib/reload_ride.lua")(T)
-- a driver's window with these saved fields
local function saved(w, char)
	local ch = { wizard = true }
	for k, v in pairs(char) do ch[k] = v end
	return T.driver(w, T.ANITA, { spot = "Ratchet", shards = 20, saved = { Soulcab = { chars = { [P.key(T.ANITA)] = ch } } } })
end

test("price floor: a driver sets any fare, free too; a new one starts at 1g; a rider's own offer starts at 1g", function()
	local w = T.newWorld()
	local d, r = T.driver(w), T.rider(w)
	T.settle(w)
	eq(d.W.Char().price, 10000, "a new driver starts at 1g")
	for _, copper in ipairs({ 1, 5000, 6700, 9999, 0, 10000 }) do
		local got, raised = d.W.Drive.SetPrice(copper)
		eq(got, copper, copper .. " stays") eq(raised, false, "as it was typed")
		eq(d.W.Char().price, copper, "saved") eq(d.W.Drive.char().price, copper, "and sane")
		eq(d.W.Drive.EffectivePrice(), copper, "asked")
		eq(d.W.Driver.kit.Price(), copper, "and shown on the Drive page")
	end
	eq(d.W.Drive.SetPrice(-5), 0, "less than nothing is free")
	d.W.Char().price = "junk"
	eq(d.W.Drive.char().price, 10000, "what is no fare is the usual one, never a free ride")
	d.W.Drive.opts().skipLowOffers = false
	d.W.Drive.SetPrice(30000)
	eq(d.W.Drive.SetLowestPrice(5000), 5000, "the lowest offer a driver takes is theirs to say too")
	eq(d.W.Drive.LowestPrice("Ratchet"), 5000, "and counts")
	-- the rider's own offer
	ok(r.W.Bounty.Pin("Gadgetzan", 5000), "pinned")
	eq(r.W.Bounty.Mine().copper, 10000, "an offer of 50s is pinned as 1g")
	for i, copper in ipairs(r.W.UI.BOUNTY_PICKS) do ok(copper >= 10000, "quick pick " .. i) end
	T.clean(w)
end)

test("price floor: a fare under 1g is said with a warning that the original Wuber shows it to nobody, 1g without one", function()
	local w = T.newWorld()
	local d = T.driver(w)
	T.settle(w)
	local warn = "Riders with the original Wuber don't see fares under 1g. Soulcab riders do."
	eq(d.W.CheapWords(), warn)
	local function said(line)
		local from = #d.chatLines
		d:slash(line)
		for i = from + 1, #d.chatLines do if d.chatLines[i]:find(warn, 1, true) then return true end end
		return false
	end
	for _, cmd in ipairs({ "/soulcab price ", "/soulcab drive price " }) do
		for _, x in ipairs({ { "99s", 9900, true }, { "0", 0, true }, { "free", 0, true }, { "1g", 10000, false } }) do
			eq(said(cmd .. x[1]), x[3], cmd .. x[1])
			eq(d.W.Char().price, x[2], cmd .. x[1] .. ": saved")
		end
	end
	T.clean(w)
end)

test("price floor: an older driver's 50s, a fork's 1c and free, and an older rider's 50s offer are heard as they are", function()
	local w = T.newWorld()
	local d, r = T.driver(w), T.rider(w)
	T.settle(w)
	w:inject("Old Lock", "D~1~Ratchet~1413~627~370~5000~Old~open~3~4~H~2.9.5", "CHANNEL")
	w:inject("Cheap Lock", "D~1~Ratchet~1413~627~370~1~Cheap~open~3~4~H~2.9.5", "CHANNEL")
	w:inject("Free Lock", "D~1~Ratchet~1413~627~370~0~Free~open~3~4~H~2.9.5", "CHANNEL")
	w:advance(1)
	eq(r.W.drivers["old lock"].price, 5000, "listed at the real price")
	eq(r.W.drivers["cheap lock"].price, 1, "one copper")
	eq(r.W.drivers["free lock"].price, 0, "free")
	eq(r.W.Booking.Plan("Ratchet").drivers[1].price, 0, "a booking asks the free one first")
	eq(#r.W.Booking.Plan("Ratchet", 0).drivers, 1, "a limit of nothing still finds them")
	w:addBot("Old Rider")
	w:inject("Old Rider", "W~1~Gadgetzan~5000~H~30", "CHANNEL")
	w:advance(1)
	local low
	for _, e in ipairs(d.W.Bounty.Demand()) do if e.place == "Gadgetzan" then low = e.low end end
	eq(low, 5000, "an older rider's offer of 50s is shown as 50s")
	-- somebody who offers less than the driver asks: told that the price is another one, never taken unasked. Nor is a request with no fare a free one
	T.goOnline(d)
	for i, x in ipairs({ { "ABCDEF", "5000" }, { "ABCDEG", "0" }, { "ABCDEH", "" } }) do
		w:inject("Old Rider", "R~1~" .. x[1] .. "~Ratchet~" .. x[2], "WHISPER", d)
		w:advance(40)
		local no = T.msgs(w, "N", T.ANITA)
		eq(#no, i, "one answer: " .. x[2])
		eq(T.fields(no[i])[4], "price", "no, the price")
	end
	eq(#w.invites, 0, "not invited")
	T.clean(w)
end)

test("price floor: another addon's fare goes out as it is, and one that says none asks 1g", function()
	local w = T.newWorld()
	local d = T.driver(w)
	T.settle(w)
	local fare = 5000
	d.W.provider = { name = "Other", beacon = function() return { dest = "Ratchet", mapID = 1413, x = 0.6, y = 0.3, price = fare, service = "Other",
		state = "open", team = 3, seats = 4 } end }
	for _, copper in ipairs({ 5000, 25000, 0 }) do
		fare = copper
		eq(d.W.DriverBeacon().price, copper, copper .. " as it is")
	end
	fare = nil
	eq(d.W.DriverBeacon().price, 10000, "none said")
	d.W.provider = nil
	T.clean(w)
end)

test("price floor: in a crew the captain's fare counts, and the member's own one comes back as it was", function()
	local w = T.newWorld()
	local c = saved(w, { price = 0, captain = T.BOB, crew = { { name = T.BOB, role = "lock", app = true } }, crewOwn = { price = 5000 } })
	T.settle(w)
	eq(c.W.Drive.char().price, 0, "what the crew's riders were told")
	eq(c.W.Drive.EffectivePrice(), 0, "and what they are billed")
	c.W.Char().captain = ""
	c.W.Drive.RestoreOwnConfig()
	eq(c.W.Drive.char().price, 5000, "their own")
	T.clean(w)
end)

test("price floor: a cheap driver is in no table that is sent, for the original Wuber stops trusting who sends one; 50s is", function()
	local w = T.newWorld()
	local r = T.rider(w)
	T.settle(w)
	local RL = r.W.Mod("Net.RingList")
	local function row(price) return { name = "Low Lock", key = "low lock", state = "open", price = price, age = 1, mark = 1 } end
	for _, price in ipairs({ 0, 1, 4999 }) do
		eq((RL.encodeRow(row(price))), nil, price .. ": no row") eq((RL.packRow(row(price), 1)), nil, price .. ": no packed row")
		eq((RL.packCode(row(price), { code = "a1", price = 20000 }, 0)), nil, price .. ": no code")
	end
	ok(RL.encodeRow(row(5000)), "50s") ok(RL.packRow(row(5000), 1), "50s, packed") ok(RL.packCode(row(5000), { code = "a1", price = 20000 }, 0), "50s, code")
	T.clean(w)
end)

---------------------------------------------------------------------------
-- Money: whole rides
---------------------------------------------------------------------------

local function paidRide(w, d, r, fare)
	P.open(w, d)
	local row = P.knows(w, r, d.player.name)
	eq(row.price, fare, "the list says the fare")
	local had, purse = r.player.money, d.player.money
	P.request(w, r, d.player.name)
	eq(r.W.ride.price, fare, "the rider asks at that fare")
	P.finish(w, d, r, fare, 5)
	eq(r.W.ride.price, fare, "never another one")
	eq(P.state(r), "done", "the ride is over")
	eq(had - r.player.money, fare, "the rider paid what they saw")
	eq(d.player.money - purse, fare, "the driver has it")
	eq(d.W.Drive.Stats().copper, fare, "and counts it")
	eq(#X.sent(w, d.player.name, "WUBER", "N"), 0, "no refusal")
	w:advance(10)
	T.clean(w)
end

local function between(driverSide, riderSide, price, fare)
	X.withOld(function()
		local w = X.world({ [P.DRIVER] = driverSide, [P.RIDER] = riderSide }, { version = { old = "own", new = "3.0.0-rc1" } })
		local d, r = P.driver(w, P.DRIVER, { price = price }), P.rider(w)
		T.settle(w)
		paidRide(w, d, r, fare)
	end)
end
test("price floor: a Soulcab rider books a driver on the original Wuber at 1g and pays 1g", function() between("old", "new", 10000, 10000) end)
test("price floor: a rider on the original Wuber books a Soulcab driver at 1g and pays 1g", function() between("new", "old", 10000, 10000) end)
-- (a free ride has no trade, and the driver's list and the rider's page both say so)
for _, fare in ipairs({ 5000, 1, 0 }) do
	test("price floor: a Soulcab rider books a Soulcab driver at " .. fare .. " copper and pays that", function()
		local w = T.newWorld()
		local d, r = P.driver(w, P.DRIVER, { price = fare }), P.rider(w)
		T.settle(w)
		paidRide(w, d, r, fare)
	end)
end
test("price floor: a rider on the original Wuber is not shown a driver under 1g, and sees them again at 1g", function()
	X.withOld(function()
		local w = X.world({ [P.DRIVER] = "new", [P.RIDER] = "old" }, { version = { old = "own", new = "3.0.0-rc1" } })
		local d, r = P.driver(w, P.DRIVER, { price = 0 }), P.rider(w)
		T.settle(w)
		P.open(w, d)
		w:advance(60)
		for _, row in ipairs(r.W.DriversSorted()) do ok(row.key ~= d.W.myKey, "not shown") end
		d.W.Drive.SetPrice(10000)
		eq(P.knows(w, r, P.DRIVER).price, 10000, "shown")
		T.clean(w)
	end)
end)

local SRV = 1797783540 -- (16:19 on a realm's day, tests/wuberhour/)
local function hour(driverSide, riderSide)
	X.withOld(function()
		local w = X.world({ [P.DRIVER] = driverSide, [P.RIDER] = riderSide }, { version = { old = "own", new = "3.0.0-rc1" } })
		local d, r = P.driver(w, P.DRIVER, { price = 20000 }), P.rider(w)
		for _, c in ipairs({ d, r }) do
			c.env.GetGameTime = function() return 16, 30 end
			c.env.GetServerTime = function() return SRV + 660 end
		end
		d.W.Char().wuberHourAuto = true
		T.settle(w)
		eq(d.W.Drive.WuberHourActive(), true, "SOULCAB HOUR is on")
		P.open(w, d)
		eq(P.knows(w, r, P.DRIVER).price, 6700, "the list says 67s")
		P.request(w, r, P.DRIVER)
		local had = r.player.money
		P.finish(w, d, r, 6700)
		eq(had - r.player.money, 6700, "the rider paid 67s")
		eq(r.W.ride.price, 6700, "the fare they saw")
		eq(d.W.Drive.Stats().copper, 6700, "the driver counts 67s")
		w:advance(5)
		T.clean(w)
	end)
end
test("price floor: SOULCAB HOUR stays 67s, version 3 drives and 2.9 rides", function() hour("new", "old") end)
test("price floor: SOULCAB HOUR stays 67s, 2.9 drives and version 3 rides", function() hour("old", "new") end)

-- what the driver's record of a rider says was agreed: a WUBER HOUR fare, and a lower offer from chat taken before the update
test("price floor: a fare the driver agreed to under 1g stays as agreed on their own record", function()
	local w = T.newWorld()
	local d = T.driver(w)
	T.settle(w)
	local DR = d.W.Drive
	DR.SetPrice(20000)
	eq(DR.AgreedPrice({ agreedPrice = 6700 }), 6700, "67s of the hour")
	eq(DR.AgreedPrice({ agreed = 6000, agreedFor = "Ratchet" }), 6000, "60s from chat")
	eq(DR.AgreedPrice({ agreed = 10, agreedFor = "Ratchet" }), 10, "10c from chat")
	eq(DR.AgreedPrice({}), nil, "nothing agreed")
	T.clean(w)
end)

-- agreed at 50s, then one of them or both update in the middle of the ride: it ends at 50s
-- ("asking": the driver's Wuber had the rider's chat line and has them on its list, and the request itself comes after the /reload.
-- "looking" is not here.)
for _, o in ipairs({ { who = "driver", at = "asking" }, { who = "driver", at = "queued" }, { who = "driver", at = "group" }, { who = "driver", at = "landed" }, { who = "driver", at = "trade" },
	{ who = "rider", at = "group" }, { who = "rider", at = "landed" }, { who = "both", at = "group" }, { who = "both", at = "landed" } }) do
	o.from, o.fare = "2.9.5", 5000
	test("price floor: agreed at 50s, " .. Ride.name(o), function()
		local s = Ride.play(o)
		if o.who ~= "rider" then eq(s:driver().W.Char().price, 5000, "and that stays the driver's fare") end
	end)
end
