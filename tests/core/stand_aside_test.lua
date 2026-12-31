-- tests/core/stand_aside_test.lua (Soulcab): with the original Wuber installed too, Soulcab waits, takes over the player's data and offers
-- one button; once it has run by itself its data is its own. Core/StandAside.lua and Core/Registry.lua alone, in a small world of their own.
-- Run through tests/run.lua.
local T = ...
local test, ok, eq = T.test, T.ok, T.eq
local ROOT = T.dir .. "/../Soulcab/"

local function widget()
	local w = { scripts = {}, shown = true, events = {} }
	local quiet = function() end
	return setmetatable(w, { __index = function(_, k)
		if k == "CreateTexture" or k == "CreateFontString" then return function() return widget() end end
		if k == "SetText" then return function(self, t) self.said = t end end
		if k == "SetScript" then return function(self, e, f) self.scripts[e] = f end end
		if k == "RegisterEvent" then return function(self, e) self.events[e] = true end end
		if k == "Show" then return function(self) self.shown = true end end
		if k == "Hide" then return function(self) self.shown = false end end
		if type(k) == "string" and k:find("^[A-Z]") then return quiet end
	end })
end

-- The first files as the game loads them, with the globals given; loaded: the addons that run (the original when there is a Wuber).
local function load(globals)
	local env = setmetatable({}, { __index = _G })
	env._G = env
	env.frames, env.off, env.chat = {}, {}, {}
	env.CreateFrame = function(_, name) local f = widget() f.name = name env.frames[#env.frames + 1] = f return f end
	env.UIParent, env.SlashCmdList = widget(), {}
	env.C_AddOns = { DisableAddOn = function(n) env.off[#env.off + 1] = n end, IsAddOnLoaded = function(n)
		for _, a in ipairs(globals.loaded or globals.Wuber and { "Wuber" } or {}) do if a == n then return true, true end end
		return false, false
	end }
	env.DEFAULT_CHAT_FRAME = { AddMessage = function(_, t) env.chat[#env.chat + 1] = t end }
	env.GetLocale = function() return "enUS" end
	env.time = function() return 1000 end
	env.Wuber, env.WuberDB, env.SoulcabDB = nil, nil, nil
	rawset(env, "Wuber", globals.Wuber or false)
	rawset(env, "WuberDB", globals.WuberDB)
	rawset(env, "SoulcabDB", globals.SoulcabDB)
	local ns = {}
	for _, f in ipairs({ "Core/Registry.lua", "Core/Locale.lua", "Core/StandAside.lua", "Net/Vig.lua", "Core/Stats.lua" }) do
		local chunk = assert(loadfile(ROOT .. f))
		setfenv(chunk, env)
		if ns.OFF or f:find("Registry") or f:find("Locale") or f:find("StandAside") then chunk("Soulcab", ns) end
	end
	env.W = ns
	return env
end
local function fire(env, event, ...)
	for _, f in ipairs(env.frames) do if f.events[event] and f.scripts.OnEvent then f.scripts.OnEvent(f, event, ...) end end
end

local function wuberDb()
	return { rides = { { driver = "Bob Stone", price = 20000 } }, favs = { ["bob stone"] = true }, vigProofs = { a = "1.x" }, newer = { ver = "9.9.9" } }
end

test("stand aside: Wuber runs too: nothing of Soulcab loads, the data is copied, and Wuber's own stays as it is", function()
	local db = wuberDb()
	local env = load({ Wuber = {}, WuberDB = db })
	eq(env.W.OFF, true, "it stands aside")
	eq(env.W.modules["Net.Vig"], nil, "no other file does anything")
	fire(env, "ADDON_LOADED", "Soulcab")
	fire(env, "PLAYER_LOGIN")
	local mine = env.SoulcabDB
	eq(mine.rides[1].driver, "Bob Stone", "the rides")
	eq(mine.favs["bob stone"], true, "the favourites")
	ok(mine.rides ~= db.rides and mine.favs ~= db.favs, "a copy, not the same tables")
	eq(mine.vigProofs, nil, "no VIG mark")
	eq(mine.newer, nil, "no word of a newer Wuber")
	eq(db.newer.ver, "9.9.9", "Wuber's data is untouched")
	eq(#env.off, 0, "Wuber is not switched off by itself")
	local f = env.W.Mod("Core.StandAside").frame
	ok(f and f.shown, "the card is there")
	f.use.scripts.OnClick()
	eq(table.concat(env.off, ","), "Wuber", "the button switches Wuber off")
	ok(f.body.said:find("/reload", 1, true), "and says what to type: " .. tostring(f.body.said))
end)

test("stand aside: what the player still does in Wuber is copied again at logout; the other button only closes the card", function()
	local db = wuberDb()
	local env = load({ Wuber = {}, WuberDB = db })
	fire(env, "PLAYER_LOGIN")
	local f = env.W.Mod("Core.StandAside").frame
	f.keep.scripts.OnClick()
	eq(f.shown, false, "closed")
	eq(#env.off, 0, "Wuber stays on")
	ok((env.chat[1] or ""):find("/soulcab", 1, true), "one line says how to come back")
	db.rides[2] = { driver = "Cid Marsh" }
	fire(env, "PLAYER_LOGOUT")
	eq(env.SoulcabDB.rides[2].driver, "Cid Marsh", "the last ride too")
	env.SlashCmdList["SOULCAB"]()
	eq(f.shown, true, "/soulcab opens the card again")
end)

test("stand aside: once Soulcab has run by itself nothing is copied over its own data; without Wuber it does not stand aside", function()
	local env = load({ Wuber = {}, WuberDB = wuberDb(), SoulcabDB = { ranAlone = true, rides = {} } })
	fire(env, "PLAYER_LOGIN")
	eq(#env.SoulcabDB.rides, 0, "its own data stands")
	local alone = load({})
	eq(alone.W.OFF, nil, "alone: it runs")
	eq(#alone.frames, 0, "and this file does nothing")
end)

test("stand aside: another addon made from Wuber runs: Soulcab waits, names it and switches off that one, never Wuber", function()
	local names = load({}).W.SAME_NETWORK
	ok(#names >= 13, "the list")
	local toc = assert(io.open(ROOT .. "Soulcab.toc")):read("*a"):match("## OptionalDeps: ([^\r\n]+)")
	for _, name in ipairs(names) do
		ok((", " .. toc .. ","):find(", " .. name .. ",", 1, true), name .. " loads first (OptionalDeps)")
		-- (some of them fill the global table "Wuber" too, some leave no mark at all)
		for _, global in ipairs({ false, {} }) do
			local env = load({ Wuber = global, loaded = { name } })
			eq(env.W.OFF, true, name .. ": it stands aside")
			fire(env, "PLAYER_LOGIN")
			eq(env.SoulcabDB, nil, "nothing is copied from it")
			local f = env.W.Mod("Core.StandAside").frame
			ok(f.body.said:find(name .. " is running too", 1, true), "the card names it: " .. f.body.said)
			eq(f.body.said:find("Your Wuber settings", 1, true) ~= nil, name == "Wuber", "only Wuber's settings are copied")
			eq(f.keep.text.said, "Keep " .. name .. " for now")
			f.use.scripts.OnClick()
			eq(table.concat(env.off, ","), name, "that one is switched off, and no other")
			eq(f.body.said, name .. " is switched off. Type /reload to start Soulcab.")
		end
	end
end)

test("stand aside: two of them run: both are named and switched off; one with another name: the player is told to find it", function()
	local env = load({ Wuber = {}, WuberDB = wuberDb(), loaded = { "Wuber", "Guber" } })
	fire(env, "PLAYER_LOGIN")
	local f = env.W.Mod("Core.StandAside").frame
	ok(f.body.said:find("Wuber, Guber is running too", 1, true), f.body.said)
	f.use.scripts.OnClick()
	eq(table.concat(env.off, ","), "Wuber,Guber")
	env = load({ Wuber = {}, loaded = {} })
	eq(env.W.OFF, true, "a fork that is not in the list")
	fire(env, "PLAYER_LOGIN")
	f = env.W.Mod("Core.StandAside").frame
	f.use.scripts.OnClick()
	eq(#env.off, 0, "nothing is switched off that does not run")
	ok(f.body.said:find("AddOns list", 1, true), f.body.said)
	eq(load({ loaded = { "Wlyft" } }).W.OFF, nil, "Wlyft has its own messages: both may run")
end)

test("stand aside: a copied Wuber save loads in Soulcab, and Soulcab notes that it ran by itself", function()
	local w = T.newWorld()
	local r = w:addClient("Rita Rider", { spot = "Orgrimmar", class = "MAGE", allowMissing = true,
		saved = { Soulcab = { favs = { ["bob stone"] = true }, fromWuber = 1000 } } })
	T.settle(w)
	eq(r.W.db.favs["bob stone"], true, "the favourite is there")
	eq(r.W.db.ranAlone, true, "noted")
	eq(r.env.SLASH_WUBER1, "/soulcab", "the command")
	eq(r.env.SLASH_WUBER3, nil, "/wuber stays the original's")
	T.clean(w)
end)

-- The card is drawn before the window kit exists, so nothing shrinks its words: they must fit as they are, in every language.
test("stand aside: the card's words fit in every language, on the card and on its two buttons", function()
	for _, l in ipairs({ "enUS", "deDE", "frFR", "esES", "esMX", "ptBR", "ruRU", "koKR", "zhCN", "zhTW" }) do
		local w = T.newWorld()
		local c = T.rider(w, nil, { locale = l })
		w:advance(1)
		local M = c.W.Mod("Core.StandAside")
		local L, f = c.W.L, nil
		for _, name in ipairs({ "Wuber", "WarlockExpress" }) do -- (the longest name)
			c.W.BESIDE = { name }
			f = M.show()
			for _, b in ipairs({ f.use, f.keep }) do
				ok(b.text:GetStringWidth() * 1.08 <= b:GetWidth() - 8, l .. ": " .. b.text:GetText() .. " " .. b.text:GetStringWidth())
			end
			for _, t in ipairs({ f.body:GetText(), L["%s is switched off. Type /reload to start Soulcab."], L["Switch %s off in the game's AddOns list, then type /reload."] }) do
				f.body:SetText((t:gsub("%%s", name)))
				ok(f.body:GetStringHeight() <= f:GetHeight() - 42 - 14 - 26 - 6, l .. ": " .. t .. " " .. f.body:GetStringHeight())
			end
		end
		f:Hide()
		T.clean(w)
	end
end)
