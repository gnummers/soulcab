-- Soulcab 1.0.0: every ride advert in the shared chat channels is read: the ones of the other ride addons too.
--   on our network ([Soulcab], [Wuber], [Hailstone]): the sender is asked over the network and stands among the drivers;
--   not on it ([Wlyft], OpenSummons, a line somebody types): a row of "Heard in chat", with a whisper, never a driver to book.
local T = ...
local test, eq, ok = T.test, T.eq, T.ok

local TAIL = ". Pay after you land. /w me or get the Wlyft addon. Warlocks: it sells for you too."
local function say(w, from, text) w:chatFrom(from, text, "CHANNEL", "Trade") end

test("other addons: the place and the fare of their adverts are read", function()
	local w = T.newWorld()
	local r = T.rider(w)
	T.settle(w)
	local read = r.W.Drive.SellerLine
	for text, want in pairs({
		["[Wlyft] Selling summons to Orgrimmar, 1g" .. TAIL] = "Orgrimmar 10000",
		["[Wlyft] Selling summons to Blackrock Mountain, 1g 50s" .. TAIL] = "Blackrock Mountain 15000",
		["[Wlyft] Selling summons to Orgrimmar, 50s"] = "Orgrimmar 5000",
		["[Wlyft] Selling summons to Orgrimmar, free" .. TAIL] = "Orgrimmar 0",
		["[Wlyft] It's gone 4:20pm, it's WLYFT HOUR! Summons to Undercity 67s"] = "Undercity 6700",
		["[Some Rides] WTS summons to Undercity 2g"] = "Undercity 20000",
		["WTS Summon to Undercity - 1g (OpenSummons)"] = "Undercity 10000",
		["[WTS] summons to Undercity 2g"] = "Undercity 20000",
		["WTS summons 1g (Ratchet)"] = "Ratchet 10000",
		["WTS lock summons 50s (Undercity)"] = "Undercity 5000",
		["WTS summon to Ratchet 1g (Undercity too)"] = "nil nil",
		["WTS summons to Undercity 2g"] = "Undercity 20000",
	}) do
		local place, price = read(text)
		eq(tostring(place) .. " " .. tostring(price), want, text)
	end
	T.clean(w)
end)

test("other addons: a line that is no seller's stays out, whatever stands in brackets", function()
	local w = T.newWorld()
	local r = T.rider(w)
	T.settle(w)
	for _, text in ipairs({
		"[WTB] cheap summons to Undercity 1g", "[LFM] WTS summons to Undercity 2g", "[Wlyft] WTB summon to Undercity for 1g",
		"[Wlyft] Selling summons to Nowhere At All, 1g" .. TAIL, "[Wlyft Eats] Conjured food 50s", "[Wlyft]", "[] Selling summons to Orgrimmar, 1g",
		"[Wlyft] Selling summons to |cffff0000Orgrimmar|r, 1g", "[Wlyft] Selling summons to Orgrimmar, www", "WTS portal to Undercity 1g (OpenSummons)",
		"[Wuber] Selling summons to Orgrimmar, 1g", "[Soulcab] Selling summons to Orgrimmar, 1g", "[Hailstone] Selling summons to Orgrimmar, 1g",
	}) do
		eq(r.W.Drive.SellerLine(text), nil, text)
	end
	T.clean(w)
end)

test("other addons: a driver who is not on the network stands in Heard in chat, is no driver, and nothing is sent to them", function()
	local w = T.newWorld()
	local r = T.rider(w)
	T.settle(w)
	r.W.UI.Toggle(true)
	w:advance(3)
	local n = #w.addonLog
	say(w, "Will Lyft", "[Wlyft] Selling summons to Undercity, 1g" .. TAIL)
	w:advance(60)
	local list = r.W.Heard.List()
	eq(#list, 1)
	eq(list[1].name .. " " .. list[1].place .. " " .. list[1].price, "Will Lyft Undercity 10000")
	eq(r.W.drivers[r.W.Key("Will Lyft")], nil, "no driver")
	for i = n + 1, #w.addonLog do ok(w.addonLog[i].target ~= "Will Lyft", "something was sent to them") end
	eq(r.W.BookChatFilter(nil, "CHAT_MSG_CHANNEL", "[Wlyft] Selling summons to Undercity, 1g", "Will Lyft"), false, "no Book link")
	T.clean(w)
end)

test("other addons: a [Hailstone] advert counts as one of the network, not as a line heard in chat", function()
	local w = T.newWorld()
	local d, r = T.driver(w, T.ANITA, { spot = "Orgrimmar" }), T.rider(w)
	T.settle(w)
	ok(r.W.HasAdvertTag("[Hailstone] Selling summons to Orgrimmar, 1g."))
	ok(not r.W.HasAdvertTag("[Hailstone Food] Conjured bread, 50s."), "food is no ride")
	ok(not r.W.HasAdvertTag("[Wlyft] Selling summons to Orgrimmar, 1g."), "Wlyft is not on the network")
	T.goOnline(d)
	w:advance(30)
	local line = "[Hailstone] Selling summons to Orgrimmar, 1g."
	eq(r.W.HeardChatLine(line, T.ANITA, "Trade - City", "Trade"), r.W.Key(T.ANITA), "taken as an advert")
	eq(#r.W.Heard.List(), 0)
	local _, linked = r.W.BookChatFilter(nil, "CHAT_MSG_CHANNEL", line, T.ANITA, nil, "Trade - City")
	ok(linked and linked:find("addon:wuber:book:", 1, true), "an open driver's advert gets the Book link")
	T.clean(w)
end)

test("other addons: a Hailstone rider's request by whisper is read without the name in front", function()
	local w = T.newWorld()
	local d = T.driver(w, T.ANITA, { spot = "Orgrimmar" })
	T.settle(w)
	T.goOnline(d)
	w:advance(5)
	eq(d.W.Untag("[Hailstone] WTB summon to Orgrimmar for 1g"), "WTB summon to Orgrimmar for 1g")
	eq(d.W.Untag("[Wuber] hello"), "[Wuber] hello", "any other line stays as it is")
	eq(d.W.Untag(nil), nil)
	w:botWhisper("Hal Stone", d, "[Hailstone] WTB summon to Orgrimmar for 1g")
	w:advance(3)
	local c = d.W.Drive.customers[d.W.Key("Hal Stone")]
	ok(c, "they are a rider now")
	eq(c and c.msg, "WTB summon to Orgrimmar for 1g")
	T.clean(w)
end)

test("other addons: sellers heard in chat are listed with a driver open too", function()
	local w = T.newWorld()
	local d, r = T.driver(w, T.ANITA, { spot = "Orgrimmar" }), T.rider(w)
	T.settle(w)
	T.goOnline(d)
	r.W.UI.Toggle(true)
	w:advance(3)
	say(w, "Will Lyft", "[Wlyft] Selling summons to Undercity, 1g" .. TAIL)
	w:advance(3)
	local text = table.concat(r:visibleTexts(), "\n")
	ok(text:find("Will Lyft", 1, true), "the seller's row")
	ok(text:find("Heard in chat", 1, true), "under its own heading")
	ok(text:find("Not Soulcab drivers", 1, true), "which says that they are no Soulcab drivers")
	T.clean(w)
end)
