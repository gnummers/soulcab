-- Module: UI.Eats.History
-- Purpose: draws the saved Eats delivery book below the live Eats card, on its existing page.
-- API: Mod.Draw, Mod.Panel (tests)
-- Internals: WORDS, panels, money, dayText, rating, build, row, drawRow, draw
-- Uses: UI.Kit, Eats.Core, Eats.Book
-- Later: (none)
-- Events: (none; UI.Eats.Card redraws it on EATS)
-- Standalone: no
-- Test: tests/eats/history_test.lua
-- From: adapted from Wuber PR #1352 by v1ptyoz
--
local _, W = ... if W.OFF then return end
if not W.modules["Eats.Book"] then return end -- (an update that is only half there: no book to draw, so no History button until the restart)
local Eats = W.Mod("Eats.Core")
local Mod = W.Module("UI.Eats.History", { "UI.Kit", "Eats.Core", "Eats.Book" })
if not Eats.ENABLED then return end
local T = W.Theme

local IN, PAGE, PRICE_W, STAR = 14, 20, 84, 10
local SEGMENT_W = 300 -- the narrow Eats page: 360 wide, with 16 px page padding and 14 px history insets
local MORE_W = 300
local panels = {} -- holder -> { panel, rows, max, who, segment, more }

local function money(copper)
	copper = W.Num(copper) or 0
	return copper > 0 and W.Money(copper) or "0g"
end

local function dayText(at)
	at = W.Num(at)
	if not at or at <= 0 then return "" end
	local shown = W.Locale and W.Locale.ShortDate and W.Locale.ShortDate(at)
	if shown then return shown end
	if type(date) == "function" then
		local ok, value = pcall(date, "%d %b", at)
		if ok and type(value) == "string" then return value:gsub("^0", "") end
	end
	return ""
end

local function average()
	local tally = Eats.Tally()
	local n, stars = W.Num(tally.rated) or 0, W.Num(tally.stars) or 0
	if n <= 0 then return nil end
	return W.Locale.Decimal(("%.1f"):format(stars / n))
end

local function build(holder, width)
	local panel = T.Card(holder, width, 120, { colour = "card", radius = 22 })
	panel:SetPoint("TOPLEFT", holder, "TOPLEFT", 0, 0)
	panel.title = T.Para(panel, "heading", "white", width - IN * 2, "bold")
	panel.week = T.Para(panel, "body", "white", width - IN * 2, "medium")
	panel.tip = T.Para(panel, "caption", "muted", width - IN * 2)
	panel.today = T.Para(panel, "caption", "muted", width - IN * 2)
	panel.all = T.Para(panel, "caption", "muted", width - IN * 2)
	panel.rating = T.Para(panel, "caption", "muted", width - IN * 2)
	return { panel = panel, rows = {}, max = PAGE, who = Eats.IsMage() and "mage" or "buyer" }
end

local function row(parent, width)
	local r = CreateFrame("Frame", nil, parent)
	r.bg = T.Rounded(r, "surface", 12, "BACKGROUND")
	local room = width - IN * 2 - PRICE_W - 8
	r.name = T.Para(r, "body", "white", room, "bold")
	r.items = T.Para(r, "caption", "muted", room)
	r.date = T.Text(r, "caption", "muted", "LEFT", "regular")
	r.fee = T.Text(r, "body", "gold", "RIGHT", "bold")
	r.fee:SetWidth(PRICE_W)
	r.stars = {}
	for i = 1, 5 do
		r.stars[i] = T.Icon(r, "star", STAR, "glow", "ARTWORK")
	end
	r:EnableMouse(true)
	T.Tip(r, function(self) return self.tipName end, function(self) return self.tipText end)
	return r
end

local function drawRow(r, line, who, y, width)
	local otherRole = who == "mage" and "rider" or "mage"
	local name = W.ShowName(W.Str(line.who) or "?", otherRole)
	local items = Eats.RowsText(type(line.rows) == "table" and line.rows or {})
	local date = dayText(line.at)
	local x = IN + 8
	r:ClearAllPoints()
	r:SetPoint("TOPLEFT", r:GetParent(), "TOPLEFT", IN, -y)
	r:SetWidth(width - IN * 2)
	r.name:SetPoint("TOPLEFT", r, "TOPLEFT", x, -7)
	r.name:SetWidth(width - IN * 2 - PRICE_W - 24)
	local nh = tonumber(r.name:SetPara(name)) or 14
	r.items:SetPoint("TOPLEFT", r.name, "BOTTOMLEFT", 0, -2)
	r.items:SetWidth(width - IN * 2 - PRICE_W - 24)
	local detail = items
	if date ~= "" then detail = detail ~= "" and (detail .. " · " .. date) or date end
	local ih = tonumber(r.items:SetPara(detail)) or 14
	r.fee:SetPoint("TOPRIGHT", r, "TOPRIGHT", -x, -8)
	r.fee:SetText(money(line.fee))
	local stars = math.min(5, math.floor(W.Num(line.stars) or 0))
	for i, icon in ipairs(r.stars) do
		icon:ClearAllPoints()
		icon:SetPoint("TOPRIGHT", r.fee, "BOTTOMRIGHT", -(5 - i) * (STAR + 1), -5)
		icon:SetVertexColor(T.RGB(i <= stars and "glow" or "line"))
		icon:SetShown(stars > 0)
	end
	r.tipName = name
	r.tipText = detail .. (detail ~= "" and ". " or "") .. money(line.fee)
	r:SetHeight(math.max(48, 7 + nh + 2 + ih + 7))
	r:Show()
	return r:GetHeight() + 7
end

local function draw(state, width)
	local panel = state.panel
	panel:SetWidth(width)
	local mage, buyer = Eats.BookHas("mage"), Eats.BookHas("buyer")
	local both = mage and buyer
	if not both then state.who = mage and "mage" or buyer and "buyer" or Eats.IsMage() and "mage" or "buyer" end
	local function choose(value)
		state.who, state.max = value, PAGE
		Eats.RefreshCard()
	end
	if both and not state.segment then
		state.segment = T.Segmented(panel, {
			{ value = "mage", label = W.L["Delivered"] }, { value = "buyer", label = W.L["Ordered"] },
		}, state.who, choose, SEGMENT_W, 32, { byLabel = true })
	elseif both then
		state.segment:Show()
	elseif not both and state.segment then
		state.segment:Hide()
	end
	panel.who = state.who
	local sum, log = Eats.BookSum(state.who), Eats.BookLog(state.who)
	local y = IN
	panel.title:ClearAllPoints()
	panel.title:SetPoint("TOPLEFT", panel, "TOPLEFT", IN, -y)
	y = y + (tonumber(panel.title:SetPara(state.who == "mage" and W.L["Your deliveries"] or W.L["Your orders"])) or 16) + 8
	if both then
		state.segment:SetValue(state.who)
		state.segment:ClearAllPoints()
		state.segment:SetPoint("TOPLEFT", panel, "TOPLEFT", IN, -y)
		state.segment:Show()
		y = y + state.segment:GetHeight() + 8
	end
	panel.week:ClearAllPoints()
	panel.week:SetPoint("TOPLEFT", panel, "TOPLEFT", IN, -y)
	if state.who == "mage" then
		y = y + (tonumber(panel.week:SetPara(W.L["Earned in 7 days"] .. ": " .. money(sum.week.fee) .. " · " .. W.Plural(sum.week.n, "%d delivery", "%d deliveries"))) or 16) + 3
		panel.tip:ClearAllPoints()
		panel.tip:SetPoint("TOPLEFT", panel, "TOPLEFT", IN, -y)
		y = y + (tonumber(panel.tip:SetPara(W.L["The fee of every order you delivered. Soulcab can't see tips."])) or 14) + 3
	else
		y = y + (tonumber(panel.week:SetPara(W.L["Spent in 7 days"] .. ": " .. money(sum.week.fee) .. " · " .. W.Plural(sum.week.n, "%d order", "%d orders"))) or 16) + 3
		panel.tip:ClearAllPoints()
		panel.tip:SetPoint("TOPLEFT", panel, "TOPLEFT", IN, -y)
		y = y + (tonumber(panel.tip:SetPara(W.L["The fee of every order you got. Soulcab can't see tips."])) or 14) + 3
	end
	panel.today:ClearAllPoints()
	panel.today:SetPoint("TOPLEFT", panel, "TOPLEFT", IN, -y)
	y = y + (tonumber(panel.today:SetPara(W.L["Today"] .. ": " .. money(sum.today.fee))) or 14) + 2
	panel.all:ClearAllPoints()
	panel.all:SetPoint("TOPLEFT", panel, "TOPLEFT", IN, -y)
	y = y + (tonumber(panel.all:SetPara(W.L["All time"] .. ": " .. money(sum.fee))) or 14) + 2
	panel.rating:ClearAllPoints()
	panel.rating:SetPoint("TOPLEFT", panel, "TOPLEFT", IN, -y)
	panel.rating:SetShown(state.who == "mage")
	if state.who == "mage" then
		local avg = average()
		if avg then y = y + (tonumber(panel.rating:SetPara(W.L["Rating"] .. ": " .. avg)) or 14) + 8
		else y = y + (tonumber(panel.rating:SetPara(W.L["Rating"] .. ": " .. W.L["Not rated."])) or 14) + 8 end
	end
	local n = math.min(#log, state.max)
	for i = 1, n do
		if not state.rows[i] then state.rows[i] = row(panel, width) end
		y = y + drawRow(state.rows[i], log[i], state.who, y, width)
	end
	for i = n + 1, #state.rows do state.rows[i]:Hide() end
	if #log == 0 then
		panel.empty = panel.empty or T.Para(panel, "sub", "muted", width - IN * 2)
		panel.empty:ClearAllPoints()
		panel.empty:SetPoint("TOPLEFT", panel, "TOPLEFT", IN, -y)
		if state.who == "mage" then
			y = y + (tonumber(panel.empty:SetPara(W.L["No deliveries yet. Your first one shows up here."])) or 14) + 6
		else
			y = y + (tonumber(panel.empty:SetPara(W.L["No orders yet. Your first one shows up here."])) or 14) + 6
		end
		panel.empty:Show()
	elseif panel.empty then
		panel.empty:Hide()
	end
	if #log > n then
		panel.more = panel.more or T.Pill(panel, W.L["Show more"], "dark", MORE_W, 34)
		panel.more:ClearAllPoints()
		panel.more:SetPoint("TOPLEFT", panel, "TOPLEFT", IN, -y)
		panel.more:SetScript("OnClick", function()
			state.max = state.max + PAGE
			Eats.RefreshCard()
		end)
		panel.more:Show()
		y = y + panel.more:GetHeight() + 4
	elseif panel.more then
		panel.more:Hide()
	end
	panel:SetHeight(y + IN - 4)
	return panel:GetHeight()
end

function Mod.Draw(holder, width)
	if not holder or type(width) ~= "number" then return 0 end
	local state = panels[holder]
	if not state then
		state = build(holder, width)
		panels[holder] = state
	end
	return draw(state, width)
end

function Mod.Panel(holder)
	local state = panels[holder]
	return state and state.panel or nil
end
