local T = ...
local test, eq, ok = T.test, T.eq, T.ok
local E = dofile(T.dir .. "/eats/lib.lua")(T)

test("Eats book: delivery keeps only approved fields and records once", function()
	local w, m, b, id = E.accepted()
	E.trade(w, m, b)
	local mage, buyer = m.W.Eats.BookLog("mage")[1], b.W.Eats.BookLog("buyer")[1]
	ok(mage and buyer, "both sides record the completed delivery")
	eq(mage.who, T.BEA, "Mage keeps the buyer's name")
	eq(buyer.who, T.ANA, "buyer keeps the Mage's name")
	eq(mage.fee, 5000, "fee")
	eq(mage.at, buyer.at, "same delivery time")
	eq(mage.id, nil, "no order id")
	eq(mage.map, nil, "no location")
	eq(mage.side, nil, "the side is implicit in its saved collection")
	local allowed = { at = true, who = true, rows = true, fee = true, stars = true }
	for key in pairs(mage) do ok(allowed[key], "only approved record fields are saved: " .. tostring(key)) end
	eq(#mage.rows, 2, "the delivered item kinds")
	for _, row in ipairs(mage.rows) do
		eq(type(row.item), "string", "item key")
		ok(type(row.stacks) == "number" and row.stacks > 0, "item stack count")
		for key in pairs(row) do ok(key == "item" or key == "stacks", "only item and count are saved") end
	end
	m.W.Fire("EATS", "delivered", id)
	b.W.Fire("EATS", "delivered", id)
	eq(#m.W.Eats.BookLog("mage"), 1, "duplicate completion does not add a second record")
	eq(#b.W.Eats.BookLog("buyer"), 1, "duplicate completion does not add a second record")
	ok(b.W.Eats.Rate(id, 5), "buyer can rate the delivery")
	w:advance(3)
	eq(m.W.Eats.BookLog("mage")[1].stars, 5, "the Mage's saved rating")
	eq(b.W.Eats.BookLog("buyer")[1].stars, 5, "the buyer's saved rating")
	T.clean(w)
end)

test("Eats book: 100 newest rows are visible while totals and recent days continue", function()
	local w, m = E.accepted()
	local W, Eats = m.W, m.W.Eats
	W.db.eatsBook = { log = "broken", days = { [1] = { mage = { n = 4, fee = 400 } }, junk = 5 }, all = { mage = "broken" } }
	eq(Eats.BookSum("mage").n, 0, "broken totals are ignored")
	local write = W.Mod("Eats.Book").write
	for i = 1, Eats.BOOK_MAX + 5 do
		write({ id = "session-" .. i, role = "mage", buyerName = T.BEA,
			rows = { { item = "w", stacks = 2 } }, fee = 100 })
	end
	local log, sum = Eats.BookLog("mage"), Eats.BookSum("mage")
	eq(#log, Eats.BOOK_MAX, "the visible history cap")
	eq(log[1].who, T.BEA, "the newest counterpart")
	eq(sum.n, Eats.BOOK_MAX + 5, "all-time count is retained")
	eq(sum.fee, (Eats.BOOK_MAX + 5) * 100, "all-time fee is retained")
	eq(sum.week.n, Eats.BOOK_MAX + 5, "recent count is retained")
	eq(sum.week.fee, (Eats.BOOK_MAX + 5) * 100, "recent fees are retained")
	ok(W.db.eatsBook.days[1] == nil and W.db.eatsBook.days.junk == nil, "old and malformed day buckets are removed")
	T.clean(w)
end)
