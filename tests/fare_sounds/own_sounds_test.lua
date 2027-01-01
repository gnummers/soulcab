-- The sound of each event: a sound of the game's, by its number, and three files of the addon's own (GLOW UP's). Each test makes the event
-- happen the way it does in the game (two players, a ride, an order, a click) and looks at what the game was asked to play. Also: the
-- switches, the channel, and what plays when the game will not play a number.
local T = ...
local test, eq, ok, H = T.test, T.eq, T.ok, T.H
local E = dofile(T.dir .. "/eats/lib.lua")(T)

local FILES = { "glow_up_bronze", "glow_up_silver", "glow_up_gold" }
-- the numbers from before 3.0.0
local NUMBER = { request = 8960, yes = 8960, ready = 8959, coin = 120, tip = 888, click = 856, wrong = 847, meal = 8960, served = 8960,
	baller = 888, hour = 8959, lead = 278769, trade = 39516, milestone = 888 }

-- how often c heard this event's number since n
local function heard(c, which, n)
	local count = 0
	for i = (n or 0) + 1, #c.sounds do if c.sounds[i] == NUMBER[which] then count = count + 1 end end
	return count
end
local function done(w)
	eq(#w.errors, 0, "Lua errors (" .. table.concat(w.errors, "; ") .. ")")
	T.clean(w)
end
local function rider(name, spot)
	local w = T.newWorld()
	local c = T.rider(w, name or T.TESTCHAR, { spot = spot })
	w:advance(31)
	return w, c, c.W
end

test("own sounds: three files in the package, each an Ogg Vorbis file; every other sound is a number of the game's", function()
	for _, name in ipairs(FILES) do
		local f = io.open(H.root .. "/Soulcab/Media/sound/" .. name .. ".ogg", "rb")
		ok(f ~= nil, name .. ".ogg is there")
		if f then
			local all = f:read("*a")
			f:close()
			eq(all:sub(1, 4), "OggS", name .. " begins like an Ogg file")
			ok(all:sub(1, 200):find("vorbis", 1, true), name .. " is Vorbis")
			ok(#all > 3000 and #all < 60000, name .. " is " .. #all .. " bytes")
		end
	end
	local w, _, W = rider()
	for which, id in pairs(W.SOUND) do eq(type(id), "number", which .. " is a sound of the game's") end
	for which, id in pairs(NUMBER) do eq(W.SOUND[which], id, which) end
	for _, name in ipairs({ "ride_request", "driver_yes", "summon_ready", "paid", "tap", "error", "food_on_way", "food_arrived", "baller_mode", "wuber_hour",
		"chat_lead", "payment_ready", "milestone" }) do
		ok(io.open(H.root .. "/Wuber/Media/sound/" .. name .. ".ogg", "rb") == nil, name .. ".ogg is not shipped")
	end
	done(w)
end)

test("own sounds: a ride: the driver hears the request, the rider the yes and the summon, once each", function()
	local w = T.newWorld()
	local d = T.driver(w, T.ANITA, { spot = "Orgrimmar" })
	local r = T.rider(w, T.TESTCHAR, { spot = "Ratchet", money = 500000 })
	T.settle(w)
	w:advance(20)
	T.goOnline(d)
	w:advance(2)
	local nd, nr = #d.sounds, #r.sounds
	ok(r.W.RequestRide("anita lift"), "asked")
	w:advance(3)
	eq(heard(d, "request", nd), 1, "the driver hears that a rider asks")
	eq(heard(r, "yes", nr), 1, "the rider hears the yes")
	eq(heard(r, "ready", nr), 0, "and no summon yet")
	d.W.SendStage(r.W.ride.id, "summoning")
	w:advance(0.5)
	d.W.SendStage(r.W.ride.id, "portal")
	r:fire("CONFIRM_SUMMON")
	w:advance(0.5)
	eq(r.W.ride.state, "portal", "control: the summon is up")
	r.W.Fire("RIDE", r.W.ride)
	w:advance(3)
	eq(heard(r, "ready", nr), 1, "the summon is up: heard once")
	eq(heard(r, "wrong", nr), 0, "nothing went wrong")
	done(w)
end)

test("own sounds: the driver's fare, with and without a tip; the gold in the trade; a line in chat", function()
	local w = T.newWorld()
	local d = T.driver(w, T.ANITA, { spot = "Orgrimmar" })
	T.settle(w)
	w:advance(10)
	local n = #d.sounds
	d.W.Fire("DRIVE_PAID", "Dan Miller", 20000, 0, nil, true, "t", 20000)
	eq(heard(d, "coin", n), 1, "a fare")
	w:advance(6)
	d.W.Fire("DRIVE_PAID", "Eve Stone", 20000, 5000, nil, true, "t", 25000)
	eq(heard(d, "coin", n), 1, "no second coin")
	eq(heard(d, "tip", n), 1, "a fare with a tip")
	-- (their events: tests/fare_sounds/trade_sound_test.lua and tests/buttons/b7_sound_switches_test.lua)
	n = #d.sounds
	d.W.Sound("trade")
	d.W.Sound("lead")
	eq(heard(d, "trade", n), 1, "the gold in the trade window")
	eq(heard(d, "lead", n), 1, "somebody in chat")
	done(w)
end)

test("own sounds: a tap, and what did not work: the driver's own alert sounds once and goes by Driver sounds", function()
	local w, c, W = rider()
	local n = #c.sounds
	local b = W.Theme.Pill(c.env.UIParent, "Test", "dark", 100)
	b:SetPoint("CENTER")
	b:Show()
	b:GetScript("OnMouseDown")(b, "LeftButton")
	eq(heard(c, "click", n), 1, "a tap on a button")
	W.UI.Toast("It did not work", "warn")
	eq(heard(c, "wrong", n), 1, "something did not work")
	w:advance(5)
	W.UI.Toast("The ride did not work out", "error")
	eq(heard(c, "wrong", n), 2, "nor did the ride")
	w:advance(5)
	n = #c.sounds
	W.Fire("DRIVE_ALERT", "Crew is full", "warn")
	eq(#c.sounds, n + 1, "one sound")
	eq(c.sounds[n + 1], W.SOUND.alert, "the alert's own")
	w:advance(5)
	W.db.driverSounds = "off"
	W.Fire("DRIVE_ALERT", "Crew is full again", "warn")
	eq(#c.sounds, n + 1, "Driver sounds off: silent")
	done(w)
end)

test("own sounds: food: the buyer hears that it is on its way and that it is here, the Mage only the order", function()
	local w = T.newWorld()
	local m = E.mage(w, T.ANA)
	local b = T.rider(w, T.BEA, { class = "WARRIOR" })
	T.settle(w)
	m:setBag(5350, 40)
	m:setBag(5349, 20)
	m.W.Eats.SignUp()
	m.W.Eats.SetDelivering(true)
	w:advance(20)
	local nb, nm = #b.sounds, #m.sounds
	local id = b.W.Eats.PlaceOrder(b.W.Key(T.ANA), { { item = "w", stacks = 2 } })
	ok(id, "ordered")
	w:advance(1)
	eq(heard(b, "meal", nb), 0, "not before the yes")
	m.W.Eats.AcceptOrder(id)
	w:advance(1)
	eq(heard(b, "meal", nb), 1, "on its way")
	b.W.Eats.MarkDelivered(id, "test")
	b.W.Eats.MarkDelivered(id, "test")
	w:advance(1)
	eq(heard(b, "served", nb), 2, "it is here, once (the same number as on its way)")
	eq(heard(m, "meal", nm), 1, "the Mage hears only the new order (the ready check too)")
	done(w)
end)

test("own sounds: BALLER MODE at the click that switches it on, not at the one that ends it", function()
	local w = T.newWorld()
	T.driver(w, T.BOB, { dest = "Undercity", price = 10000 })
	local c = T.rider(w, T.TESTCHAR)
	T.settle(w)
	local W = c.W
	local wall = c.env.time()
	W.ride = { id = "balAbc", driver = T.BOB, addr = T.BOB, driverKey = W.Key(T.BOB), service = T.BOB, dest = "Undercity", price = 10000, state = "arrived",
		at = wall, acceptedAt = wall - 60, arrivedAt = wall - 5 }
	W.Fire("RIDE", W.ride)
	local n = #c.sounds
	eq(select(2, W.UI.ToggleBaller()), true, "on")
	eq(heard(c, "baller", n), 1, "heard")
	eq(select(2, W.UI.ToggleBaller()), false, "off again")
	eq(heard(c, "baller", n), 1, "not heard")
	done(w)
end)

test("own sounds: SOULCAB HOUR begins: one bell, also for a driver whose own note comes with it, and none in a fight", function()
	local w, c, W = rider()
	local n = #c.sounds
	W.Fire("WUBER_HOUR_CHANGED", nil, "pre")
	eq(heard(c, "hour", n), 0, "not five minutes before")
	W.Fire("DRIVE_ALERT", "It's SOULCAB HOUR", "advert", "hour")
	W.Fire("WUBER_HOUR_CHANGED", "pre", "active")
	eq(heard(c, "hour", n), 1, "one bell")
	eq(#c.sounds, n + 1, "and no second sound over it")
	w:advance(3600)
	W.Fire("WUBER_HOUR_CHANGED", "active", nil)
	eq(heard(c, "hour", n), 1, "none when it ends")
	w:enterCombat(c)
	W.Fire("WUBER_HOUR_CHANGED", "pre", "active")
	eq(heard(c, "hour", n), 1, "none in a fight")
	w:leaveCombat(c)
	done(w)
end)

test("own sounds: SOULCAB HOUR's bell goes by Driver sounds while the player drives; a rider hears it whatever that says", function()
	for _, o in ipairs({ { "all", true, 1 }, { "off", true, 0 }, { "fares", true, 0 }, { "off", false, 1 }, { "fares", false, 1 } }) do
		local w = T.newWorld()
		local d = T.driver(w, T.ANITA, { spot = "Orgrimmar" })
		T.settle(w)
		w:advance(20)
		if o[2] then T.goOnline(d) end
		w:advance(20)
		eq(d.W.Drive.IsOpen(), o[2], "setup: driving")
		d.W.db.driverSounds = o[1]
		local n = #d.sounds
		d.W.Fire("WUBER_HOUR_CHANGED", nil, "pre")
		d.W.Fire("WUBER_HOUR_CHANGED", "pre", "active")
		w:advance(3)
		eq(heard(d, "hour", n), o[3], (o[2] and "driving" or "not driving") .. ", Driver sounds on " .. o[1])
		done(w)
	end
end)

test("own sounds: a milestone is heard when its line shows in the window, once, and not before", function()
	local w = T.newWorld()
	local c = T.rider(w, T.TESTCHAR, { saved = { Soulcab = { coach = true, newsSeen = "99.0.0" } } })
	w:advance(15)
	local W, n = c.W, #c.sounds
	W.Fire("MILESTONE", "first", { "first" })
	w:advance(30)
	eq(heard(c, "milestone", n), 0, "the window is shut: silent")
	W.UI.Toggle(true)
	w:advance(3)
	eq(heard(c, "milestone", n), 1, "its line shows: heard")
	W.UI.Toggle(false)
	w:advance(1)
	W.UI.Toggle(true)
	w:advance(3)
	eq(heard(c, "milestone", n), 1, "the same line again: silent")
	done(w)
end)

test("own sounds: the switches and the channel; a number the game will not play falls back where there is another", function()
	local w, c, W = rider()
	for which, id in pairs(NUMBER) do
		W.db.sound, W.db.soundMaster, c.noSound = true, false, nil
		local n = #c.sounds
		W.Sound(which)
		eq(#c.sounds, n + 1, which .. " plays once")
		eq(c.sounds[n + 1], id, which .. " plays its number")
		ok(c.soundChannels[n + 1] ~= "Master", which .. " goes by the effects' volume")
		W.db.soundMaster = true
		W.Sound(which)
		eq(c.soundChannels[n + 2], "Master", which .. " goes by the main volume when that is on")
		W.db.sound = false
		W.Sound(which)
		eq(#c.sounds, n + 2, which .. " is silent with Sounds off")
		W.db.sound, W.db.soundMaster, c.noSound = true, false, { [id] = true }
		W.Sound(which)
		eq(c.sounds[#c.sounds], ({ lead = 3175, trade = 891 })[which] or c.sounds[#c.sounds], which .. ": the other number instead")
	end
	done(w)
end)
