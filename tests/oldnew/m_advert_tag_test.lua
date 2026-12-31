-- (Soulcab) The driver's advert starts with [Soulcab]. The Wuber that people still play (4.2.0, tests/lib/baseline.lua) must go on
-- reading it as a driver's advert, and Soulcab must read Wuber's. Loaded by tests/run.lua with its table T.
local T = ...
local X = dofile(T.dir .. "/lib/twin.lua")(T)
local P = dofile(T.dir .. "/oldnew/lib.lua")(T)
local test, ok, eq = T.test, T.ok, T.eq

-- the lines this side's driver can post: Wuber's own words, the driver's own, the hour's
local function lines(W)
	return { W.AdvertText("Booty Bay", 10000), W.AdvertText("Unknown", 10000), (W.AdvertOwnText("Quick rides to Booty Bay")), W.AdvertText("Booty Bay", 6700, true) }
end

-- (P.SECOND drives: P.DRIVER has the name of a founder, whose lines Wuber takes only on one kind of server)
local function reads(driverSide, riderSide)
	X.withOld(function()
		local w = X.world({ [P.SECOND] = driverSide, [P.RIDER] = riderSide }, { version = "own" })
		local d, r = P.driver(w, P.SECOND), P.rider(w)
		T.settle(w)
		P.open(w, d)
		P.knows(w, r, P.SECOND)
		local W = r.W
		for i, line in ipairs(lines(d.W)) do
			local heard = W.net.advertsHeard
			eq(W.HeardChatLine(line, P.SECOND, "Trade", "Trade"), P.key(P.SECOND), "taken as a driver's advert: " .. line)
			eq(W.net.advertsHeard, heard + 1, "and counted")
			local _, shown = W.BookChatFilter(nil, "CHAT_MSG_SAY", line, P.SECOND)
			ok(type(shown) == "string" and shown:find("addon:wuber:book:", 1, true), "it gets the [Book] link: " .. line)
			-- a sender nobody knows is asked for his offer
			local name = "Stranger " .. ({ "Ash", "Oak", "Elm", "Fir" })[i]
			W.HeardChatLine(line, name, "Trade", "Trade")
			ok(W.fallback.unconfirmed[W.Key(name)], "a new driver is asked: " .. line)
			-- and never taken for a rider or a seller without the addon
			eq(W.Drive.PublicWant(line), nil, "no buyer: " .. line)
			eq(W.Drive.SellerLine(line), nil, "no seller without the addon: " .. line)
			eq((W.Drive.Careful(line, "public", "Booty Bay")), "ignore", "no request: " .. line)
		end
		T.clean(w)
	end)
end

test("advert tag: an unmodified Wuber 4.2.0 reads every advert of a Soulcab driver", function() reads("new", "old") end)
test("advert tag: Soulcab reads every advert of a Wuber 4.2.0 driver", function() reads("old", "new") end)
test("advert tag: Soulcab reads every advert of a Soulcab driver", function() reads("new", "new") end)

test("advert tag: [Soulcab] alone is enough for Soulcab, and a food line of either name is no driver's advert", function()
	local w = T.newWorld()
	local W = T.rider(w).W
	T.settle(w)
	eq(W.HeardChatLine("[Soulcab] Quick rides", "Bob Stone", "Trade", "Trade"), "bob stone", "the new tag alone")
	eq(W.net.advertsHeard, 1)
	for _, tag in ipairs({ "[Wuber Eats]", "[Soulcab Eats]" }) do
		eq(W.HeardChatLine(tag .. " Conjured food & water", "Mia Mage", "Trade", "Trade"), nil, tag)
	end
	eq(W.net.advertsHeard, 1, "no advert")
	T.clean(w)
end)
