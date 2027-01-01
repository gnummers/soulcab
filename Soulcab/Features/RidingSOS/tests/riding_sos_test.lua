local T = ...
local test, eq, ok = T.test, T.eq, T.ok

local function rider(spot)
	local w = T.newWorld()
	local c = T.rider(w, T.TESTCHAR, { spot = spot or "Orgrimmar" })
	T.settle(w)
	return w, c, c.W, c.W.Mod("Features.RidingSOS.SOS")
end

local function driver(w, W, name, price, dest)
	local place = dest or "Ratchet"
	local clickers = { name .. " Clicker One", name .. " Clicker Two" }
	for _, clicker in ipairs(clickers) do w:addBot(clicker, { spot = place, class = "MAGE" }) end
	local c = T.driver(w, name, { spot = place })
	w:group({ name, clickers[1], clickers[2] })
	for _, clicker in ipairs(clickers) do c.W.Drive.AddPlainHelper(clicker) end
	T.settle(w)
	T.goOnline(c, { price = price, spot = place })
	w:advance(20)
	local heard = W.HeardDriver(W.Key(name))
	ok(heard, name .. " is heard after going online")
	return heard
end

local function button(c)
	for _, child in ipairs({ c.env.UIParent:GetChildren() }) do
		if child:GetObjectType() == "Button" then
			for _, region in ipairs({ child:GetRegions() }) do
				local path = region.GetTextureFilePath and region:GetTextureFilePath()
				if type(path) == "string" and path:find("RidingSOS", 1, true) then return child, path end
			end
		end
	end
end

test("Riding SOS: off by default, controls persist and reject invalid fare", function()
	local w, c, W, sos = rider()
	eq(sos.SettingsGroup("map"), nil)
	eq(#W.FeatureSettingsGroups("riding"), 1, "Settings shows the switch to everybody")
	eq(button(c):IsShown(), false, "the button is off until the player asks for it")
	W.SetFeature("ridingsos", true)
	local group = W.FeatureSettingsGroups("riding")[1]
	eq(group.title, "SOS")
	eq(#group.rows[2].choices, 3)
	eq(sos.Fare(), 20000)
	eq(button(c):IsShown(), false)
	W.UI.OpenSettings("riding")
	local page = W.Mod("UI.Settings.Rows").Shown("riding")
	page:Do("sosEnabled", "on", true)
	eq(button(c):IsShown(), true)
	for _, icon in ipairs({ "2", "3", "1" }) do
		page:Do("sosIcon", "value", icon)
		eq(sos.Icon(), icon)
		local _, path = button(c)
		ok(path:find("Icon" .. icon, 1, true))
	end
	page:Do("sosFare", "value", "50s")
	eq(sos.Fare(), 5000)
	eq(sos.SettingsGroup("riding").rows[3].value, "50s")
	eq(page:Do("sosFare", "value", "49s"), false)
	page:Do("sosFare", "value", "1g25s")
	eq(sos.SettingsGroup("riding").rows[3].value, "1g 25s")
	eq(sos.Fare(), 12500)
	eq(page:Do("sosFare", "value", "-1"), false)
	eq(sos.Fare(), 12500)
	W.SetFeature("ridingsos", false)
	eq(button(c):IsShown(), false)
	T.clean(w)
end)

test("Riding SOS: cheapest eligible fare across destinations", function()
	local w, _, W, sos = rider()
	local a = driver(w, W, T.ANITA, 12500)
	local b = driver(w, W, "Bramble", 10000, "Crossroads")
	eq(sos.Offer().key, b.key)
	for _, case in ipairs({
		{ "team", 2 }, { "seats", 0 }, { "queue", 1 }, { "ahead", 1 }, { "state", "busy" },
		{ "danger", 1 }, { "destOk", false }, { "told", true }, { "dest", "Orgrimmar" }, { "price", 20001 },
	}) do
		local field, before = case[1], b[case[1]]
		b[field] = case[2]
		eq(sos.Offer().key, a.key, field)
		b[field] = before
	end
	local capWorld, _, capW, capSOS = rider()
	local capDriver = driver(capWorld, capW, "Cap Driver", 10000)
	capSOS.SetFare("1")
	eq(capSOS.Offer().key, capDriver.key, "cap is inclusive")
	capSOS.SetFare("0.99")
	eq(capSOS.Offer(), nil, "an offer above the cap is skipped")
	capDriver.price = 5000
	capSOS.SetFare("50s")
	eq(capSOS.Offer().key, capDriver.key, "the 50s cap allows an eligible 50s offer")
	T.clean(capWorld)
	T.clean(w)
end)

test("Riding SOS: equal fares use the shared missed-request order, then tie rank", function()
	local w, _, W, sos = rider()
	local a = driver(w, W, T.ANITA, 10000)
	local b = driver(w, W, "Bramble", 10000, "Crossroads")
	local missed = driver(w, W, "Cedar", 10000, "Crossroads")
	local expected = W.TieRank(a.key) < W.TieRank(b.key) and a or b
	local original = W.LetDown
	W.LetDown = function(key) return key == missed.key end
	eq(sos.Offer().key, expected.key, "the missed driver follows the unmissed pair; tie rank orders that pair")
	W.LetDown = original
	T.clean(w)
end)

test("Riding SOS: asks the shared offer list for driver order", function()
	local w, _, W, sos = rider()
	driver(w, W, T.ANITA, 10000)
	local original, requested = W.DriverList.Sorted, nil
	W.DriverList.Sorted = function(order, filter)
		requested = order
		return original(order, filter)
	end
	ok(sos.Offer())
		eq(requested, "price", "SOS takes the order selected by the shared fare list")
	W.DriverList.Sorted = original
	T.clean(w)
end)

test("Riding SOS: drag, restricted account, one combat request and no resend", function()
	local w, c, W, sos = rider()
	W.SetFeature("ridingsos", true)
	sos.SettingsGroup("riding").rows[1].commit(true)
	local b = button(c)
	local d = driver(w, W, T.ANITA, 12500)
	local sends = 0
	local send = W.SendTo
	W.SendTo = function(name, kind, ...)
		if kind == "R" then sends = sends + 1 return true end
		return send(name, kind, ...)
	end
	c:drag(b, 20, 10)
	b:GetScript("OnClick")(b) -- direct-click: exercise a release callback delivered after the drag
	eq(sends, 0)
	ok(W.db.ridingSOSPosition.x)
	W.net.cantSend = true
	c:clickOn(b)
	eq(sends, 0)
	W.net.cantSend = false
	w:enterCombat(c)
	c:clickOn(b)
	eq(sends, 0, "first combat click only shows the fare")
	c:clickOn(b)
	eq(sends, 0, "rapid double-click cannot confirm")
	w:advance(0.4)
	c:clickOn(b)
	eq(sends, 1)
	eq(W.ride.driverKey, d.key)
	eq(W.ride.fareToCome, 12500)
	c:clickOn(b)
	w:advance(10)
	eq(sends, 1)
	T.clean(w)
end)

local function feedback(c)
	local _, card = c.W.Mod("Features.RidingSOS.SOS").Views()
	if not card:IsShown() then return "" end
	local lines = {}
	for _, region in ipairs({ card:GetRegions() }) do
		local value = region.IsShown and region:IsShown() and region.GetText and region:GetText()
		if type(value) == "string" then lines[#lines + 1] = value end
	end
	return table.concat(lines, "\n")
end

local function enable(W, sos, c)
	W.SetFeature("ridingsos", true)
	sos.SettingsGroup("riding").rows[1].commit(true)
	return button(c)
end

test("Riding SOS: settings, validation and offer text use localized words", function()
	local w, c, W, sos = rider()
	local words = {
		["SOS"] = "SOS local",
		["Enable SOS"] = "Activer SOS local",
		["Click to see a summon offer, then click again to confirm."] = "Aide SOS locale",
		["Enter a fare from 50s to 9999g."] = "Tarifa SOS local",
		["%1$s → %2$s\nQuoted fare %3$s"] = "Offre locale : %1$s → %2$s, prix %3$s",
	}
	for key, value in pairs(words) do W.L[key] = value end
	local group = sos.SettingsGroup("riding")
	eq(group.title, words["SOS"])
	eq(group.rows[1].title, words["Enable SOS"])
	eq(group.rows[1].tip, words["Click to see a summon offer, then click again to confirm."])
	local valid, reason = sos.SetFare("49s")
	eq(valid, false)
	eq(reason, words["Enter a fare from 50s to 9999g."])
	local b = enable(W, sos, c)
	driver(w, W, "Bramble", 12500)
	c:clickOn(b)
	ok(feedback(c):find("Offre locale : Bramble → Ratchet, prix 1g 25s", 1, true))
	T.clean(w)
end)

test("Riding SOS: shows exact fare and reprompts on price, destination or driver change", function()
	local w, c, W, sos = rider()
	local b = enable(W, sos, c)
	eq(sos.Fare(), 20000, "the settings cap is higher than the quoted fare")
	local d = driver(w, W, T.ANITA, 12501)
	local requested
	W.SendTo = function(name, kind, id, destination, price)
		if kind == "R" then requested = { name, destination, price } end
		return true
	end
	c:clickOn(b)
	ok(feedback(c):find("Ratchet\nQuoted fare 1g 25s 1c", 1, true))
	ok(feedback(c):find("driver list may be incomplete", 1, true))
	ok(not feedback(c):find("\\n", 1, true), "no escaped line breaks appear")
	local _, _, countdown = sos.Views()
	eq(countdown:GetText(), "8")
	w:advance(1.1)
	eq(countdown:GetText(), "7")
	eq(requested, nil)
	w:advance(0.5)
	d.price = 12600
	c:clickOn(b)
	ok(feedback(c):find("Offer changed", 1, true))
	ok(feedback(c):find("Quoted fare 1g 26s", 1, true))
	eq(requested, nil, "higher fare needs a new click")
	w:advance(0.5)
	d.dest = "Crossroads"
	c:clickOn(b)
	ok(feedback(c):find("Crossroads", 1, true))
	eq(requested, nil, "destination change needs a new click")
	w:advance(0.5)
	local nextDriver = driver(w, W, "Bramble", 12000)
	c:clickOn(b)
	ok(feedback(c):find("Bramble → Ratchet", 1, true))
	eq(requested, nil, "cheaper newly heard driver needs a new click")
	w:advance(0.5)
	c:clickOn(b)
	eq(requested[1], nextDriver.name)
	eq(requested[2], "Ratchet")
	eq(requested[3], 12000)
	T.clean(w)
end)

test("Riding SOS: expired, stale and vanished offers cannot be confirmed", function()
	local w, c, W, sos = rider()
	local b = enable(W, sos, c)
	local d = driver(w, W, T.ANITA, 12500)
	local sends = 0
	W.SendTo = function(_, kind)
		if kind == "R" then sends = sends + 1 end
		return true
	end
	c:clickOn(b)
	w:advance(8.1)
	c:clickOn(b)
	ok(feedback(c):find("Confirm SOS ride", 1, true))
	eq(sends, 0)
	w:advance(0.5)
	d.heard = W.Now() - 5000
	c:clickOn(b)
	ok(feedback(c):find("No eligible summon heard", 1, true))
	eq(sends, 0)
	d = driver(w, W, T.ANITA, 12500)
	c:clickOn(b)
	w:advance(0.5)
	d.state = "paused"
	c:clickOn(b)
	ok(feedback(c):find("No eligible summon heard", 1, true))
	eq(sends, 0)
	T.clean(w)
end)


test("Riding SOS: Orgrimmar at 1g beats Kargath at 2g when eligible", function()
	local w, _, W, sos = rider("Ratchet")
	local org = driver(w, W, "Bramble", 10000, "Orgrimmar")
	local kargath = driver(w, W, T.ANITA, 20000, "Undercity")
	org.orderPrice = 30000
	eq(sos.Offer().key, org.key, "rank by the current fare despite the higher order price")
	eq(sos.Offer().price, 10000)
	org.queue = 1
	eq(sos.Offer().key, kargath.key, "a queued 1g driver is skipped")
	org.queue, org.seats = 0, 0
	eq(sos.Offer().key, kargath.key, "a full 1g driver is skipped")
	org.seats, org.team = 1, 2
	eq(sos.Offer().key, kargath.key, "a crew that still needs a clicker is skipped")
	T.clean(w)
end)

test("Riding SOS: an abandoned preview clears and the next click starts fresh", function()
	local w, c, W, sos = rider()
	local b = enable(W, sos, c)
	driver(w, W, T.ANITA, 20000, "Undercity")
	local sends, quoted = 0
	W.SendTo = function(_, kind, _, _, fare)
		if kind == "R" then sends, quoted = sends + 1, fare end
		return true
	end
	c:clickOn(b)
	eq(sends, 0)
	w:advance(8.2)
	eq(feedback(c), "")
	driver(w, W, "Bramble", 12500, "Crossroads")
	c:clickOn(b)
	ok(feedback(c):find("Confirm SOS ride", 1, true), "after expiry the click starts a fresh preview")
	ok(feedback(c):find("Quoted fare 1g 25s", 1, true))
	eq(sends, 0)
	c:clickOn(b)
	eq(sends, 0, "a rapid double-click still does not confirm")
	w:advance(0.5)
	c:clickOn(b)
	eq(sends, 1)
	eq(quoted, 12500)
	T.clean(w)
end)
