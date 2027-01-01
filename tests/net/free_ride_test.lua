-- Soulcab 1.0.0: a fare of 0 is a whole ride. Nobody pays it, so it is over once the rider landed, as a gift is; what was agreed as free stays
-- free when the driver asks more later, in the crew's windows too; and of two free drivers the one with no line is asked first.
local T = ...
local test, eq, ok = T.test, T.eq, T.ok
local DAN = "Dan Miller"

local function crewRow(D, name) return D.customers[name:lower()] end
-- a driver at this fare, and a rider with no addon who whispered, was summoned and stands there
local function landed(fare)
	local w = T.newWorld()
	local d = T.driver(w, T.ANITA, { spot = "Ratchet", shards = 20, price = fare })
	w:addBot(DAN)
	T.settle(w)
	local D = d.W.Drive
	D.SetPrice(fare)
	ok(D.SetOpen(true), "open")
	w:advance(5)
	w:botWhisper(DAN, d, "summon to ratchet pls")
	for _ = 1, 300 do local c = crewRow(D, DAN) if c and c.state == "joined" then break end w:advance(0.1) end
	local c = crewRow(D, DAN)
	eq(c and c.state, "joined", "in the group")
	c.tries = 1
	D.SetState(c, "summoning") D.SetState(c, "arrived")
	c.arrivedAt = d.W.Now and d.W.Now() or c.at
	return w, d, D, c
end

test("free ride: a rider who landed at a fare of 0 is done: nobody is ahead, nothing is unfinished, and they can go", function()
	local w, d, D, c = landed(0)
	eq(c.price, 0, "free")
	eq(D.NoFare(c), true, "no fare")
	eq(D.AheadCount(), 0, "nobody ahead") eq(D.Busy(), false, "not busy") eq(D.UnfinishedCount(), 0, "nothing unfinished")
	eq(#D.FinishedInGroup(), 1, "may leave the group")
	w:advance(5)
	w:leave(DAN)
	w:advance(30)
	eq(#D.LeftUnpaidList(), 0, "and owes nothing") eq(D.db.blocklist[DAN:lower()], nil, "nor is blocked")
	T.clean(w)
end)

test("free ride: a rider who landed at a fare of 1g still has to pay", function()
	local w, _, D, c = landed(10000)
	eq(D.NoFare(c), false, "a fare")
	eq(D.AheadCount(), 1, "ahead") eq(D.Busy(), true, "busy") eq(D.UnfinishedCount(), 1, "unfinished") eq(#D.FinishedInGroup(), 0, "stays")
	T.clean(w)
end)

test("free ride: a raider, whose row has no fare either, is not taken for a finished ride", function()
	local w, _, D, c = landed(0)
	D.Mode = function() return "raid" end -- stub: the raid's own mode, for this one answer
	eq(D.NoFare(c), false)
	w:advance(1)
	T.clean(w)
end)

test("free ride: agreed as free in another window of the crew, it is free here although this window asks 1g by now", function()
	local w, _, D, c = landed(10000)
	D.LockPrice(c, nil) eq(c.price, 10000, "none said: as it was")
	D.LockPrice(c, "") eq(c.price, 10000, "nor is an empty one free")
	D.LockPrice(c, 0) eq(c.price, 0, "free") eq(D.Due(c), 0, "nothing due")
	T.clean(w)
end)

test("free ride: the yes to a free ride holds when the addon's request comes after the driver went up to 1g", function()
	local w = T.newWorld()
	local d = T.driver(w, T.ANITA, { spot = "Ratchet", shards = 20 })
	w:addBot(DAN)
	T.settle(w)
	local D = d.W.Drive
	D.SetPrice(0)
	ok(D.SetOpen(true), "open")
	w:advance(5)
	w:botWhisper(DAN, d, "summon to ratchet pls")
	w:advance(3)
	local c = crewRow(D, DAN)
	eq(c and c.price, 0, "listed as free")
	D.SetPrice(10000)
	D.PriceShown = function() return false end -- stub: the old fare was shown too long ago to count by itself
	w:inject(DAN, "R~1~freeaa~Ratchet~0", "WHISPER", d)
	w:advance(2)
	eq(c.wuberRide, "freeaa", "taken")
	eq(crewRow(D, DAN).price, 0, "and still free")
	T.clean(w)
end)

test("free ride: of two free drivers the one without a line is asked first, whoever the rider's own order would take", function()
	for i = 1, 6 do
		local w = T.newWorld({ seed = i })
		local r = T.rider(w, "Rider " .. ("ABCDEF"):sub(i, i) .. "shvale")
		T.settle(w)
		w:inject("Long Line", "D~1~Ratchet~1413~627~370~0~Long~open~1~1~H~1.0.0", "CHANNEL")
		w:inject("No Line", "D~1~Ratchet~1413~627~370~0~None~open~1~1~H~1.0.0", "CHANNEL")
		w:advance(1)
		r.W.drivers["long line"].ahead, r.W.drivers["long line"].queue = 2, 4
		eq(r.W.Booking.Plan("Ratchet").drivers[1].key, "no line", "rider " .. i)
		T.clean(w)
	end
end)
