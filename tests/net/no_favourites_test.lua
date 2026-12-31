-- tests/net/no_favourites_test.lua (Soulcab): every driver is treated alike. The names the original Wuber knew in advance (its founder's
-- characters and its starter list) and its VIG mark change nothing: not the order, not the glow, not who is asked, nor how often.
-- Run through tests/run.lua.
local T = ...
local test, ok, eq = T.test, T.ok, T.eq
local V = dofile(T.dir .. "/lib/vig.lua")

-- once built in: the founder's four characters, and two of the starter list
local ONCE = { "Anita Lift", "Farra Way", "Hayley Cab", "Wuber Rocks", "Kane Blackdeath", "Doc Porter" }

local function hears(w, r, name, price, o)
	o = o or {}
	o.price = price
	V.hear(w, r, name, o)
	return r.W.drivers[r.W.Key(name)]
end

test("no favourites: nothing in the addon knows a driver's name in advance", function()
	local w = T.newWorld()
	local r = T.rider(w, "Rita Rider")
	r.W.SetRuleset("EU-PvE")
	T.settle(w)
	local W = r.W
	for _, k in ipairs({ "CREATOR", "SEEDS", "SEED_FOUNDERS", "IsFounder", "AmFounder", "IsSeed", "ProofCheck", "UnlockVig", "DirectoryNames", "TickAnnounce" }) do
		eq(W[k], nil, "W." .. k)
	end
	eq(#W.KnownDrivers(), 0, "a new player knows nobody")
	for _, n in ipairs(ONCE) do ok(not W.IsCreator(n) and not W.IsVig(n) and not W.VigGold(n), n) end
	-- the files themselves (the credits in the TOC and the author's farewell in Core/Registry.lua are not code)
	for _, f in ipairs(T.H.tocFiles("Soulcab", T.dir .. "/../Soulcab")) do
		if f ~= "Core/Registry.lua" then
			local h = io.open(T.dir .. "/../Soulcab/" .. f, "rb")
			local text = h and h:read("*a") or ""
			if h then h:close() end
			for line in text:gmatch("[^\n]+") do
				local code = line:gsub("%-%-.*$", "")
				for _, n in ipairs(ONCE) do ok(not code:find(n, 1, true), f .. " names " .. n) end
			end
		end
	end
	T.clean(w)
end)

test("no favourites: put an old founder's or starter name, or a VIG claim and proof, on a driver: same order, same glow", function()
	local function scene(name, vig)
		local w = T.newWorld()
		local r = T.rider(w, "Rita Rider")
		r.W.SetRuleset("EU-PvE")
		T.settle(w)
		local W = r.W
		W.TieRank = function(key) return ({ ["bob stone"] = 1, ["cid marsh"] = 3 })[key] or 2 end -- (the even number hangs on the name: held still here)
		local function all(price)
			hears(w, r, "Bob Stone", 20000)
			hears(w, r, name, price, vig and { flag = "1", held = "1" } or nil)
			if vig then V.prove(w, r, name) end
			hears(w, r, "Cid Marsh", 20000)
		end
		local out = {}
		for _, price in ipairs({ 20000, 30000 }) do
			all(price)
			for _, list in ipairs({ W.DriversSorted(), W.DriverList.Sorted("best"), W.DriverList.Sorted("offer"), W.DriverList.Sorted("ready") }) do
				local s = {}
				for i, d in ipairs(list) do s[i] = (d.key == W.Key(name) and "X" or d.key) .. string.format("=%.3f", (W.Prominence(d))) end
				out[#out + 1] = table.concat(s, " ")
			end
			if price == 20000 then w:advance(200) end
		end
		local d = W.drivers[W.Key(name)]
		d.state = "busy"
		out[#out + 1] = "busy " .. (W.Prominence(d))
		T.clean(w)
		return table.concat(out, "\n")
	end
	local plain = scene("Ned Plain")
	ok(plain:find("X=", 1, true), "setup: the driver is listed")
	for _, n in ipairs(ONCE) do eq(scene(n), plain, n) end
	eq(scene("Ned Plain", true), plain, "with a VIG mark")
end)

test("no favourites: who is asked by whisper, and when, does not hang on such a name or a mark", function()
	local function scene(name, vig)
		local w = T.newWorld()
		local r = T.rider(w, "Rita Rider")
		r.W.SetRuleset("EU-PvE")
		T.settle(w)
		local W = r.W
		local t = r.env.time()
		for i, n in ipairs({ "Bob Stone", name, "Cid Marsh" }) do
			V.online(w, n)
			W.db.seenDrivers[W.Key(n)] = { name = n, addr = n, at = t - 60 * i, ruleset = "EU-PvE" }
		end
		if vig then W.db.vigKept = { ["EU-PvE"] = { [W.Key(name)] = { p = "1.abc", by = name, at = t } } } end
		local from = #w.addonLog
		math.randomseed(7)
		W.UI.Show()
		w:advance(60)
		local n = {}
		for i = from + 1, #w.addonLog do
			local m = w.addonLog[i]
			if m.from == "Rita Rider" and m.chatType == "WHISPER" then
				local key = W.Key(m.target)
				n[key == W.Key(name) and "X" or key] = (n[key == W.Key(name) and "X" or key] or 0) + 1
			end
		end
		T.clean(w)
		return ("bob %d, X %d, cid %d"):format(n["bob stone"] or 0, n.X or 0, n["cid marsh"] or 0)
	end
	local plain = scene("Ned Plain")
	ok(not plain:find("X 0", 1, true), "setup: they are asked: " .. plain)
	for _, n in ipairs(ONCE) do eq(scene(n), plain, n) end
	eq(scene("Ned Plain", true), plain, "with a saved proof")
end)

test("no favourites: an opening driver whispers nobody by name, and an older Wuber's question for a proof gets the usual answer alone", function()
	local w = T.newWorld()
	local d = T.driver(w, "Dora Drive")
	d.W.SetRuleset("EU-PvE")
	for _, n in ipairs(ONCE) do V.online(w, n) end
	T.settle(w)
	T.goOnline(d)
	w:advance(30)
	for _, m in ipairs(w.addonLog) do
		if m.from == "Dora Drive" then
			ok(m.chatType ~= "WHISPER", "whispered " .. tostring(m.target) .. ": " .. tostring(m.text))
			ok(not tostring(m.text):find("^VG~"), "a proof went out")
		end
	end
	T.clean(w)
end)
