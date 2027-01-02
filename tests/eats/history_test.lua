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

test("Eats history: a separate History view shows the delivered record and earnings", function()
	local w, m, b = E.accepted()
	m.W.UI.Show("Eats")
	b.W.UI.Show("Eats")
	w:advance(2)
	local mp, bp = E.home(m), E.home(b)
	ok(mp and bp, "both players are still on the existing Eats page")
	ok(mp.historyButton and bp.historyButton, "the Eats page has a separate History view control")
	ok(not mp.historyButton:IsShown() and not bp.historyButton:IsShown(), "History is out of the way during a live order")
	ok(not (mp.historyHolder and mp.historyHolder:IsShown()) and not (bp.historyHolder and bp.historyHolder:IsShown()),
		"history does not take space from the live Eats page before it is opened")
	E.trade(w, m, b)
	w:advance(1)
	ok(mp.historyButton:IsShown(), "the Mage console keeps History available after delivery")
	ok(not bp.historyButton:IsShown(), "History stays out of the way while the buyer order sheet remains open")
	ok(bp.page.back:IsShown(), "the completed buyer order sheet can be left")
	b:clickOn(bp.page.back)
	w:advance(1)
	ok(bp.historyButton:IsShown(), "History returns after leaving the buyer order sheet")
	m:clickOn(mp.historyButton)
	b:clickOn(bp.historyButton)
	ok(mp.historyHolder and mp.historyHolder:IsShown() and bp.historyHolder and bp.historyHolder:IsShown(),
		"the separate History view opens for both players")
	local mage, buyer = pageText(mp), pageText(bp)
	ok(mage:find(m.W.L["Your deliveries"], 1, true), "Mage sees delivery history")
	ok(buyer:find(b.W.L["Your orders"], 1, true), "buyer sees order history")
	ok(mage:find(T.BEA, 1, true) and buyer:find(T.ANA, 1, true), "counterpart names are shown")
	ok(mage:find(m.W.L["Earned in 7 days"], 1, true), "Mage earnings are shown")
	ok(buyer:find(b.W.L["Spent in 7 days"], 1, true), "buyer spending is shown")
	ok(not mage:find("Wuber can't see tips", 1, true) and not buyer:find("Wuber can't see tips", 1, true), "the old brand is gone from new wording")
	local mh = m.W.Mod("UI.Eats.History").Panel(mp.historyHolder)
	local bh = b.W.Mod("UI.Eats.History").Panel(bp.historyHolder)
	ok(mh and bh, "the separate History view has a panel for each player")
	ok(E.text(mh.tip):find("Soulcab can't see tips", 1, true), "Mage fee note explains the limit")
	ok(E.text(bh.tip):find("Soulcab can't see tips", 1, true), "buyer fee note explains the limit")
	m:clickOn(mp.page.back)
	ok(not mp.historyHolder:IsShown() and mp.historyButton:IsShown(), "Back leaves History without changing the Eats page")
	m.W.modules["UI.Eats.History"] = nil -- as after an update and a /reload: the new file is not there before the next start of the game
	m.W.Mod("Eats.Core").RefreshCard()
	w:advance(1)
	ok(not mp.historyButton:IsShown(), "no button that opens an empty page")
	eq(#w.errors, 0, "no Eats UI errors")
	T.clean(w)
end)
