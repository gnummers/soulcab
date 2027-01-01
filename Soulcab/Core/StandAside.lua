-- Module: Core.StandAside
-- Purpose: two addons that drive the same summons must never run at once. When the original Wuber runs too, Soulcab stays off (W.OFF,
--   set by Core.Registry before anything else loads): this file alone works then. It copies the player's Wuber data into SoulcabDB,
--   as long as Soulcab has never run by itself, and shows a card with one button that switches Wuber off. WuberDB is only read.
--   The same card stands for the other addons made from Wuber (W.BESIDE, Core.Registry): it names the one that runs and switches off
--   that one and no other. Their data is not copied.
-- API: W.OFF (set in Core/Registry.lua)
-- Internals: Mod.copy, Mod.take, Mod.show, Mod.switch, Mod.LEFT_OUT, Mod.frame
-- Uses: (none)
-- Later: Core.Locale (W.L)
-- Events: On ADDON_LOADED, PLAYER_LOGIN, PLAYER_LOGOUT (a frame of its own, only while W.OFF); fires (none)
-- Standalone: yes
-- Test: tests/core/stand_aside_test.lua
-- From: new in Soulcab 1.0.0
--
-- Why the copy is made here and not later: the game loads an addon's saved data only while that addon runs, so WuberDB can be read only in
-- a session where both run. Every such session copies it anew (the player may still be using Wuber) until Soulcab runs by itself once
-- (SoulcabDB.ranAlone, Core.Base): from then on SoulcabDB is the player's own and nothing here writes over it.

local ADDON, W = ...
local Mod = W.Module("Core.StandAside", {})

-- What is not taken over: marks and notices that belong to the original addon.
Mod.LEFT_OUT = { vig = true, vigNo = true, vigProofs = true, vigKept = true, vigAsked = true, vigSeen = true, newer = true }

-- A copy that shares no table with the original: strings, numbers, booleans and tables of these.
local function copy(v, seen)
	if type(v) ~= "table" then
		local kind = type(v)
		if kind == "string" or kind == "number" or kind == "boolean" then return v end
		return nil
	end
	seen = seen or {}
	if seen[v] then return seen[v] end
	local out = {}
	seen[v] = out
	for k, x in pairs(v) do
		local kk = copy(k, seen)
		if kk ~= nil then out[kk] = copy(x, seen) end
	end
	return out
end
Mod.copy = copy

-- WuberDB into SoulcabDB. true when it was copied.
function Mod.take()
	local from, mine = rawget(_G, "WuberDB"), rawget(_G, "SoulcabDB")
	if type(from) ~= "table" or next(from) == nil then return false end
	if type(mine) == "table" and mine.ranAlone == true then return false end
	local db = copy(from)
	for k in pairs(Mod.LEFT_OUT) do db[k] = nil end
	db.fromWuber = type(time) == "function" and time() or 0
	SoulcabDB = db
	return true
end

-- Switches the addons that run beside us off for the next /reload, and only those. true when the game took it. An addon that fills
-- the global table "Wuber" and is not in the list is not known by name: false, and the player finds it.
function Mod.switch()
	local off = type(C_AddOns) == "table" and C_AddOns.DisableAddOn or rawget(_G, "DisableAddOn")
	local loaded = type(C_AddOns) == "table" and C_AddOns.IsAddOnLoaded or rawget(_G, "IsAddOnLoaded")
	if type(off) ~= "function" or type(loaded) ~= "function" then return false end
	local all = #W.BESIDE > 0
	for _, name in ipairs(W.BESIDE) do
		local went, yes = pcall(loaded, name)
		all = went and yes and pcall(off, name) and all or false
	end
	return all
end

local function words()
	local L = W.L or setmetatable({}, { __index = function(_, k) return k end })
	local who = table.concat(W.BESIDE, ", ")
	if who == "" then who = "Wuber" end
	local function with(key) return (L[key]:gsub("%%s", who)) end
	local body = with("%s is running too, so Soulcab is waiting. Only one of them can drive at a time.")
	if who:find("^Wuber%f[^%a]") then body = body .. "\n" .. L["Your Wuber settings and rides are copied; Wuber keeps its own."] end
	return {
		title = "Soulcab", body = body,
		use = L["Use Soulcab"], keep = with("Keep %s for now"),
		done = with("%s is switched off. Type /reload to start Soulcab."),
		failed = with("Switch %s off in the game's AddOns list, then type /reload."),
		again = with("Soulcab is waiting while %s runs. Type /soulcab to switch."),
	}
end

local function button(f, text, x, click)
	local b = CreateFrame("Button", nil, f)
	b:SetSize(270, 26)
	b:SetPoint("BOTTOM", f, "BOTTOM", x, 14)
	local bg = b:CreateTexture(nil, "BACKGROUND")
	bg:SetAllPoints(b)
	bg:SetColorTexture(0.35, 0.2, 0.55, 1)
	local fs = b:CreateFontString(nil, "OVERLAY", "GameFontNormal")
	fs:SetPoint("CENTER", b, "CENTER", 0, 0)
	fs:SetText(text)
	b.text = fs
	b:SetScript("OnClick", function() pcall(click) end)
	return b
end

function Mod.show()
	local f, w = Mod.frame, words()
	if not f then
		f = CreateFrame("Frame", "WuberStandAsideFrame", UIParent)
		Mod.frame = f
		f:SetSize(568, 170)
		f:SetPoint("CENTER", UIParent, "CENTER", 0, 140)
		f:SetFrameStrata("DIALOG")
		f:EnableMouse(true)
		local bg = f:CreateTexture(nil, "BACKGROUND")
		bg:SetAllPoints(f)
		bg:SetColorTexture(0.07, 0.05, 0.11, 0.96)
		f.title = f:CreateFontString(nil, "OVERLAY", "GameFontNormalLarge")
		f.title:SetPoint("TOP", f, "TOP", 0, -14)
		f.body = f:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
		f.body:SetPoint("TOP", f, "TOP", 0, -42)
		f.body:SetWidth(536)
		f.use = button(f, w.use, -139, function()
			f.body:SetText(Mod.switch() and w.done or w.failed)
			f.use:Hide()
			f.keep:Hide()
		end)
		f.keep = button(f, w.keep, 139, function()
			f:Hide()
			if type(DEFAULT_CHAT_FRAME) == "table" then DEFAULT_CHAT_FRAME:AddMessage("Soulcab: " .. w.again) end
		end)
	end
	f.title:SetText(w.title)
	f.body:SetText(w.body)
	f.keep.text:SetText(w.keep)
	f.use:Show()
	f.keep:Show()
	f:Show()
	return f
end

if W.OFF then
	local f = CreateFrame("Frame")
	Mod.events = f
	f:RegisterEvent("ADDON_LOADED")
	f:RegisterEvent("PLAYER_LOGIN")
	f:RegisterEvent("PLAYER_LOGOUT")
	f:SetScript("OnEvent", function(_, event, name)
		if event == "ADDON_LOADED" then
			if name ~= ADDON then return end
			if W.Locale and W.Locale.Saved then pcall(W.Locale.Saved, rawget(_G, "SoulcabDB")) end
		elseif event == "PLAYER_LOGOUT" then
			pcall(Mod.take) -- (Wuber loaded first, so its own last words are in WuberDB by now)
		else
			pcall(Mod.take)
			pcall(Mod.show)
		end
	end)
	if type(SlashCmdList) == "table" then
		SLASH_SOULCAB1 = "/soulcab"
		SlashCmdList["SOULCAB"] = function() pcall(Mod.show) end
	end
end
