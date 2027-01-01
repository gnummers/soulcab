local T = ...
local test, eq, ok = T.test, T.eq, T.ok
local E = dofile(T.dir .. "/eats/lib.lua")(T)

local function pageText(page)
	local out, seen = {}, {}
	local function walk(frame)
		if not frame or seen[frame] then return end
		seen[frame] = true
		for _, region in ipairs({ frame:GetRegions() }) do
			if region.GetText and region:IsShown() then
				local text = E.text(region)
				if text ~= "" then out[#out + 1] = text end
			end
		end
		for _, child in ipairs({ frame:GetChildren() }) do walk(child) end
	end
	walk(page)
	return table.concat(out, "\n")
end

test("Eats history: the existing Eats page shows the delivered record and earnings", function()
	local w, m, b = E.accepted()
	m.W.UI.Show("Eats")
	b.W.UI.Show("Eats")
	w:advance(2)
	local mp, bp = E.home(m), E.home(b)
	ok(mp and bp, "both players are still on the existing Eats page")
	E.trade(w, m, b)
	w:advance(1)
	local mage, buyer = pageText(mp), pageText(bp)
	ok(mage:find(m.W.L["Your deliveries"], 1, true), "Mage sees delivery history")
	ok(buyer:find(b.W.L["Your orders"], 1, true), "buyer sees order history")
	ok(mage:find(T.BEA, 1, true) and buyer:find(T.ANA, 1, true), "counterpart names are shown")
	ok(mage:find(m.W.L["Earned in 7 days"], 1, true), "Mage earnings are shown")
	ok(buyer:find(b.W.L["Spent in 7 days"], 1, true), "buyer spending is shown")
	ok(not mage:find("Wuber can't see tips", 1, true) and not buyer:find("Wuber can't see tips", 1, true), "the old brand is gone from new wording")
	local mh = m.W.Mod("UI.Eats.History").Panel(mp.historyHolder)
	local bh = b.W.Mod("UI.Eats.History").Panel(bp.historyHolder)
	ok(mh and bh, "history is attached to the existing page")
	ok(mh.week.wuberTip.text(mh.week):find("Soulcab can't see tips", 1, true), "Mage tip explains the limit")
	ok(bh.week.wuberTip.text(bh.week):find("Soulcab can't see tips", 1, true), "buyer tip explains the limit")
	eq(#w.errors, 0, "no Eats UI errors")
	T.clean(w)
end)
