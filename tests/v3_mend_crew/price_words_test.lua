-- Soulcab 1.0.0: a saved fare is the driver's own, however low: no login raises it, and the words the driver typed stay as they are.
-- (Wuber 3.0.0 raised a fare under its lowest one, and put {price} for the old amount in the advert and the price whisper.)
local T = ...
local test, eq = T.test, T.eq

test("mend crew: a low saved fare stays, and so do the driver's own words about it", function()
	for price, said in pairs({ [5000] = "50s", [7550] = "75s 50c", [0] = "free", [10000] = "1g" }) do
		local w = T.newWorld()
		local own = "Summons to {dest} only " .. said .. ", whisper me inv"
		local a = w:addClient(T.ANITA, { spot = "Undercity", class = "WARLOCK", saved = { Soulcab = {
			chars = { [T.ANITA:lower()] = { captain = "", wizard = true, price = price } },
			drive = { v = 1, templates = { advert = own, price = "Hi {name}, it is " .. said .. " to {dest}" } } } } })
		T.settle(w)
		eq(a.W.Char().price, price, "the fare")
		eq(a.W.db.drive.templates.advert, own, "the advert")
		eq(a.W.db.drive.templates.price, "Hi {name}, it is " .. said .. " to {dest}", "the price whisper")
		T.clean(w)
	end
end)

test("mend crew: damaged words do no harm", function()
	local w = T.newWorld()
	local a = w:addClient(T.ANITA, { spot = "Undercity", class = "WARLOCK", saved = { Soulcab = {
		chars = { [T.ANITA:lower()] = { captain = "", wizard = true, price = 5000 } },
		drive = { v = 1, templates = { advert = 7, price = false } } } } })
	T.settle(w)
	eq(a.W.Char().price, 5000)
	T.clean(w)
end)
