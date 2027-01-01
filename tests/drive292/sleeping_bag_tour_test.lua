local T = ...
local test, eq, ok = T.test, T.eq, T.ok

local function seller()
	local w = T.newWorld()
	local a = w:addClient("Blue Sky", { spot = "Orgrimmar", class = "WARLOCK", shards = 10, faction = "Alliance" })
	local r = T.rider(w, "Red Moon", { spot = "Ratchet", faction = "Alliance" })
	T.settle(w)
	ok(a.W.Drive.SetOpen(true))
	return w, a, r
end

test("sleeping bag tour: opt-in note and rider request stay manual", function()
	local w, a, r = seller()
	local W = a.W
	W.Char().driverNote = "Hello there"
	a:slash("/soulcab tour open 5g 2")
	eq(W.DriverList.NoteWire(), "Bag tour now. PST bagtour 5g")
	w:advance(90)
	r:slash("/soulcab tour")
	ok(r:said("Westfall.*The Barrens.*Stonetalon Mountains.*Loch Modan.*Arathi Highlands"))
	ok(r:said("Blue Sky.*bagtour 5g"))
	w:botWhisper("Red Moon", a, "bagtour 5g")
	local t = W.Char().bagTour
	eq(#t.queue, 1)
	eq(#w:whispersTo("Red Moon"), 0, "a tour request gets no automatic reply")
	eq(W.Drive.Find("Red Moon"), nil, "a tour request must not create a regular ride")
	eq(W.Drive.units[W.Key("Red Moon")], nil, "the request must not invite anyone")
	a:slash("/soulcab tour close")
	eq(W.DriverList.NoteWire(), "Hello there", "closing restores the driver's saved note")
	eq(#t.queue, 1, "closing the listing keeps the saved requests")
	T.clean(w)
end)

test("sleeping bag tour: only explicit captain commands advance and confirm a group", function()
	local w, a, r = seller()
	a:slash("/soulcab tour open 5g 1")
	w:botWhisper("Red Moon", a, "bagtour 5g")
	local t = a.W.Char().bagTour
	a:slash("/soulcab tour start")
	eq(#t.group, 1)
	eq(t.group[1].paid, nil, "the tour never records payment on its own")
	eq(t.group[1].ready, nil, "the tour never advances riders on its own")
	a:slash("/soulcab tour next")
	eq(t.step, 1, "a stop needs each rider's explicit ready command")
	a:slash("/soulcab tour ready Red Moon")
	a:slash("/soulcab tour next")
	eq(t.step, 2)
	T.clean(w)
end)
