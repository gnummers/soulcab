-- Optional sound packs keep Game as the saved default and respect sound/mute settings.
local T = ...
local test, eq, ok = T.test, T.eq, T.ok
local Lib = assert(loadfile(T.dir .. "/buttons/lib.lua"))(T)

local PACKS = { "calm", "varied", "fantasy" }
local MOMENTS = { "advert_time", "arrived", "big_tip", "chat_request", "driver_accepted", "no_answer", "no_payment", "paid", "paused", "payment_ready", "portal_call", "ride_request", "rider_joined", "shards_low", "summon_failed", "summon_ready", "tip", "went_offline", "went_online", "wuber_hour" }
local function path(pack, moment)
	return "Interface\\AddOns\\Soulcab\\Media\\sound\\" .. pack .. "\\" .. moment .. ".ogg"
end
local function played(c, fn)
	local n = #c.sounds
	fn()
	local out = {}
	for i = n + 1, #c.sounds do out[#out + 1] = c.sounds[i] end
	return out
end
local function client()
	local w = T.newWorld()
	local c = w:addClient("Sound Pack Test", { spot = "Orgrimmar", class = "WARLOCK", level = 60 })
	w:advance(1)
	return w, c, c.W
end

test("sound packs: Game stays the default and every pack has all 20 Ogg moments", function()
	local w, c, W = client()
	eq(W.db.soundPack, "game", "Game is the saved default")
	for _, moment in ipairs(MOMENTS) do
		local sounds = played(c, function() W.Sound("alert", nil, moment) end)
		eq(sounds[1], W.SOUND.alert, moment .. " keeps the game's sound with Game")
	end
	for _, pack in ipairs(PACKS) do
		W.db.soundPack = pack
		for _, moment in ipairs(MOMENTS) do
			local sounds = played(c, function() W.Sound("alert", nil, moment) end)
			eq(sounds[1], path(pack, moment), pack .. " uses its " .. moment .. " sound")
			local f = io.open(T.dir .. "/../Soulcab/Media/sound/" .. pack .. "/" .. moment .. ".ogg", "rb")
			ok(f ~= nil, pack .. " has " .. moment)
			if f then eq(f:read(4), "OggS", pack .. " " .. moment .. " is Ogg"); f:close() end
		end
	end
	eq(#w.errors, 0, "no Lua errors")
end)

test("sound packs: missing files fall back and sound, Master and button settings still apply", function()
	local w, c, W = client()
	W.db.soundPack = "calm"
	local original = c.env.PlaySoundFile
	c.env.PlaySoundFile = function() return false end
	local sounds = played(c, function() W.Sound("alert", nil, "portal_call") end)
	eq(#sounds, 1, "one fallback sound") eq(sounds[1], W.SOUND.alert, "the game's sound")
	c.env.PlaySoundFile = original
	W.db.soundMaster = true
	played(c, function() W.Sound("alert", nil, "portal_call") end)
	eq(c.soundChannels[#c.sounds], "Master", "pack follows the Master setting")
	W.db.sound = false
	local n = #c.sounds
	W.Sound("alert", nil, "portal_call")
	eq(#c.sounds, n, "Sounds off silences a pack")
	W.db.sound = true
	W.db.clickSound = false
	n = #c.sounds
	W.Sound("click", nil, "paid")
	eq(#c.sounds, n, "Button sounds off silences a packed click too")
	eq(#w.errors, 0, "no Lua errors")
end)

test("sound packs: Settings saves the choice and keeps it after reload", function()
	local ctx = Lib.newWorld()
	local w, c, W = ctx.w, ctx.c, ctx.W
	W.UI.Toggle(true)
	w:advance(1)
	W.UI.OpenSettings("sound")
	w:advance(1)
	local ctl = W.UI.settings.controls.soundPack
	ok(ctl, "Sound pack control exists")
	eq(ctl.value, "game", "Game shown by default")
	local button
	for _, b in ipairs(ctl.buttons) do if b.value == "varied" then button = b end end
	ok(button, "Varied choice exists")
	if button then c:scrollIntoView(button); c:clickOn(button); w:advance(0.4) end
	eq(W.db.soundPack, "varied", "choice saved")
	c = w:reload(c)
	W = c.W
	W.UI.Toggle(true)
	w:advance(1)
	W.UI.OpenSettings("sound")
	w:advance(1)
	eq(W.UI.settings.controls.soundPack.value, "varied", "choice survives reload")
	eq(#w.errors, 0, "no Lua errors")
end)
