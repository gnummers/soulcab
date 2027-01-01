-- New Year 2027: the crest, badge, header and Eats sign are drawn from Media/newyear from 31 Dec 2026 to 31 Jan 2027, and from Media
-- again afterwards, with nothing to switch (Theme.Tokens: T.IsNewYear, T.Art, T.SetIcon).
local T = ...
local test, eq, ok = T.test, T.eq, T.ok

local MEDIA = "Interface\\AddOns\\Soulcab\\Media\\"

local function setDate(c, y, m, d, h)
	local t = os.time({ year = y, month = m, day = d, hour = h or 12 })
	c.env.GetServerTime = function() return t end
end

test("new year art: 31 Dec 2026 to 31 Jan 2027 only, by the server's clock", function()
	local w = T.newWorld()
	local c = T.rider(w, T.TESTCHAR)
	local th = c.W.Theme
	for _, r in ipairs({ { 2026, 12, 30, 23, false }, { 2026, 12, 31, 0, true }, { 2027, 1, 1, 0, true }, { 2027, 1, 31, 23, true },
		{ 2027, 2, 1, 0, false }, { 2026, 1, 1, 12, false }, { 2027, 12, 31, 12, false }, { 2028, 1, 1, 12, false } }) do
		setDate(c, r[1], r[2], r[3], r[4])
		eq(th.IsNewYear(), r[5], r[1] .. "-" .. r[2] .. "-" .. r[3])
	end
	c.env.GetServerTime = nil
	eq(th.IsNewYear(), false, "no server clock: the PC's date (Nov 2026 in the fake game)")
	c.env.date = function() error("no") end
	eq(th.IsNewYear(), false, "no date at all: the everyday pictures")
	T.clean(w)
end)

test("new year art: the four pictures change and change back, everything else stays", function()
	local w = T.newWorld()
	local c = T.rider(w, T.TESTCHAR)
	local th = c.W.Theme
	local tex = c.env.UIParent:CreateTexture()
	local function drawn(name) th.SetIcon(tex, name) return T.S[tex].texture end
	for name in pairs(th.NEW_YEAR_ART) do
		ok(T.readFile(T.dir .. "/../Soulcab/Media/newyear/" .. name .. ".tga"), name .. " is in the addon")
		setDate(c, 2027, 1, 1)
		eq(drawn(name), MEDIA .. "newyear\\" .. name, name .. " at New Year")
		setDate(c, 2027, 2, 1)
		eq(drawn(name), MEDIA .. name, name .. " afterwards")
	end
	setDate(c, 2027, 1, 1)
	eq(drawn("portal"), MEDIA .. "portal", "another picture")
	eq(drawn("wordmark"), MEDIA .. "wordmark", "the wordmark")
	T.clean(w)
end)

test("new year art: the New Year crest has the everyday one's size and form, with clear corners", function()
	local a, b = T.readFile(T.dir .. "/../Soulcab/Media/crest.tga"), T.readFile(T.dir .. "/../Soulcab/Media/newyear/crest.tga")
	eq(#b, #a, "the same number of bytes")
	eq(b:sub(1, 18), a:sub(1, 18), "the same header")
	eq(b:byte(22), 0, "a corner is clear")
	eq(b:byte(#b), 0, "the opposite corner is clear")
end)
