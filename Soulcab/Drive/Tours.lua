-- Module: Drive.Tours
-- Purpose: An optional fixed Sleeping Bag tour, its rider list and the captain's manual route commands.
-- API: Mod.Command, Mod.Note, Mod.Whisper, Mod.OnTour
-- Internals: listing (session only), W.Char().bagTour (captain only)
-- Uses: Drive.Service, Drive.Queue, Net.DriverList
-- Later: (none)
-- Events: none (Drive.Queue routes private rider requests here)
-- Standalone: no
-- Test: tests/drive292/sleeping_bag_tour_test.lua
-- From: #1288
local _, W = ... if W.OFF then return end
local Mod = W.Module("Drive.Tours", { "Drive.Service", "Drive.Queue", "Net.DriverList" })
local DR = W.Drive
local listing = false

local function route()
	local a, b = "Westfall", "The Barrens"
	if W.Faction() == "H" then a, b = b, a end
	return { W.PlaceLabel(a), W.PlaceLabel(b), W.PlaceLabel("Stonetalon Mountains"),
		W.PlaceLabel("Loch Modan"), W.PlaceLabel("Arathi Highlands") }
end

local function tour()
	local chars = W.db and W.db.chars
	local c = chars and chars[W.myKey]
	local t = type(c) == "table" and c.bagTour
	if type(t) == "table" and type(t.queue) == "table" and type(t.group) == "table"
		and type(t.step) == "number" and t.step >= 1 and t.step <= 5 and t.step % 1 == 0
		and type(t.limit) == "number" and t.limit >= 1 and t.limit <= 39
		and type(t.fare) == "number" and t.fare >= 1 and t.fare <= 999 then return t end
end

local function find(list, key)
	for i, rider in ipairs(list) do
		if rider.key == key then return rider, i end
	end
end

function Mod.OnTour(key)
	local t = tour()
	return t ~= nil and find(t.group, key) ~= nil and DR.IsRunner() and DR.Mode() == "sell"
end

function Mod.Note()
	if not listing or not DR.Selling() or not DR.IsRunner() or not DR.IsLeader()
		or DR.IsPaused() or DR.AutoPauseReason() then return end
	local t = tour()
	if not t or #t.queue >= 40 then return end
	local when = (#t.group > 0 or #t.queue >= t.limit) and "next" or "now"
	return W.DriverList.CleanNote("Bag tour " .. when .. ". PST bagtour " .. t.fare .. "g")
end

local function unavailable(key)
	return DR.NeverRider(key) or DR.db.blocklist[key] or DR.customers[key]
		or (DR.ServeHold and DR.ServeHold(key))
end

-- This accepts only a rider's explicit private request. It sends no reply and performs no invite.
function Mod.Whisper(text, sender)
	if not text or #text > 32 then return false end
	local fare = text:lower():match("^%s*bagtour ([1-9]%d?%d?)g%s*$")
	if not fare then return false end
	local t = tour()
	if not t then return false end
	if not Mod.Note() or tonumber(fare) ~= t.fare then return true end
	local name = W.SaidName(sender)
	local key = name and W.Key(name)
	if not key or unavailable(key) or find(t.queue, key) or find(t.group, key) then return true end
	t.queue[#t.queue + 1] = { key = key, name = name, fare = t.fare }
	W.Print(W.Lf("Sleeping Bag tour request from %s for %dg.", W.ShowName(name, "rider", "full"), t.fare))
	return true
end

local function browse()
	W.Print(W.L["Cozy Sleeping Bag tour"], table.concat(route(), " > "))
	for _, d in ipairs(W.DriversSorted()) do
		local when, fare = (W.Str(d.note) or ""):match("^Bag tour (%a+)%. PST bagtour ([1-9]%d?%d?)g$")
		if (when == "now" or when == "next") and not d.told then
			local group = when == "now" and W.L["Current group"] or W.L["Next group"]
			W.Print(W.ShowName(d.name, "driver", "full"), group,
				W.Lf("%sg for all five stops. Whisper %s to request a place.", fare, "bagtour " .. fare .. "g"))
		end
	end
end

local function roster(t)
	local stop = route()[t.step]
	if #t.group > 0 then
		W.Print(W.Lf("Stop %d of 5. %s", t.step, stop))
		if t.step == 3 then W.Print(W.L["Confirm both steps at Stonetalon and pick up Wet Job before leaving."]) end
		for _, r in ipairs(t.group) do
			W.Print(W.ShowName(r.name, "rider", "full"), r.fare .. "g",
				r.paid and W.L["Paid"] or W.L["Unpaid"], r.ready and W.L["Ready"] or W.L["Waiting"])
		end
		W.Print(t.step == 3 and "/soulcab tour wet <name>" or "/soulcab tour ready <name>",
			t.step == 5 and "/soulcab tour finish" or "/soulcab tour next")
	end
	W.Print(W.Lf("Waiting for a group (%d)", #t.queue))
	for i, r in ipairs(t.queue) do W.Print(i, W.ShowName(r.name, "rider", "full"), r.fare .. "g") end
	W.Print(Mod.Note() or W.L["Tour listing paused"], W.Lf("Group limit %d", t.limit))
	W.Print("/soulcab tour start   /soulcab tour close   /soulcab tour drop <name>")
	if #t.group > 0 then
		W.Print("/soulcab tour paid <name>   /soulcab tour unpaid <name>   /soulcab tour wait <name>")
	end
end

local function start(t)
	if #t.group > 0 then return end
	local i = 1
	while t.queue[i] and #t.group < t.limit do
		if unavailable(t.queue[i].key) then i = i + 1
		else t.group[#t.group + 1] = table.remove(t.queue, i) end
	end
end

local function changeRider(t, action, name)
	local key = W.Key(name)
	local r, i = find(t.group, key)
	if action == "drop" then
		if r then
			if DR.units[key] then DR.ignored[key] = true end
			table.remove(t.group, i)
			if #t.group == 0 then t.step = 1 end
		else
			local _, pos = find(t.queue, key)
			if pos then table.remove(t.queue, pos) end
		end
	elseif r then
		if action == "paid" then r.paid = true
		elseif action == "unpaid" then r.paid = nil
		elseif action == "wait" then r.ready = nil
		elseif action == (t.step == 3 and "wet" or "ready") then r.ready = true end
	end
end

local function advance(t, finish)
	if #t.group == 0 or finish ~= (t.step == 5) then return end
	for _, r in ipairs(t.group) do
		if not r.ready then return W.Print(W.L["Confirm each rider before moving on."]) end
	end
	if finish then
		for _, r in ipairs(t.group) do
			if DR.units[r.key] then DR.ignored[r.key] = true end
		end
		t.group, t.step = {}, 1
	else
		for _, r in ipairs(t.group) do r.ready = nil end
		t.step = t.step + 1
	end
end

function Mod.Command(line)
	local action, arg = (line or ""):match("^(%S*)%s*(.-)%s*$")
	action = (action or ""):lower()
	if action == "" then browse() end
	if not DR.IsRunner() or DR.Mode() ~= "sell" then return end
	local t = tour()
	if action == "open" then
		local fare, limit = arg:match("^([1-9]%d?%d?)g%s+(%d%d?)$")
		limit = tonumber(limit)
		if not fare or not limit or limit < 1 or limit > 39 or W.Faction() == "" then
			return W.Print("/soulcab tour open <1-999g> <1-39>")
		end
		t = t or { step = 1, queue = {}, group = {} }
		t.fare, t.limit = tonumber(fare), limit
		W.Char().bagTour, listing = t, true
	elseif action == "close" then
		listing = false
	elseif t and action == "start" and DR.IsLeader() then
		start(t)
	elseif t and (action == "next" or action == "finish") then
		advance(t, action == "finish")
	elseif t and arg ~= "" then
		changeRider(t, action, arg)
	end
	if t then roster(t) end
	if action == "" or not t then W.Print("/soulcab tour open <1-999g> <1-39>") end
	if action == "open" then
		W.Print(W.L["While selling summons, your next driver note will show the tour. Start the group before inviting riders."])
	end
end
