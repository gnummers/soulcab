-- Module: Eats.Book
-- Purpose: records completed Eats deliveries for the buyer and Mage, with their fees and ratings; no location or order id is saved.
-- API: Eats.BookSum, Eats.BookLog, Eats.BookHas, Eats.BOOK_MAX
-- Internals: KEEP_DAYS, open, written, side, stamp, dayOf, book, num, add, write, rate, delivered
-- Uses: Eats.Core, Eats.Switch, Eats.Order, Eats.Handover
-- Later: UI.Eats.Card (the Eats page draws the book)
-- Events: listens Listen EATS; fires EATS (none)
-- Standalone: no
-- Test: tests/eats/book_test.lua
-- From: adapted from Wuber PR #1352 by v1ptyoz
--
local _, W = ... if W.OFF then return end
local Eats = W.Mod("Eats.Core")
local Mod = W.Module("Eats.Book", { "Eats.Core", "Eats.Switch", "Eats.Order", "Eats.Handover" })
if not Eats.ENABLED then return end

Eats.BOOK_MAX = 100 -- visible delivery rows kept across both sides
local KEEP_DAYS = 31
local open, written = {}, {} -- order ids only in memory, while the session can receive a late rating or duplicate event

local function num(v)
	v = tonumber(W.Plain(v))
	return (v and v > 0 and v < 2 ^ 53) and math.floor(v) or 0
end

local function stamp()
	if type(time) == "function" then
		local ok, v = pcall(time)
		if ok and type(v) == "number" then return v end
	end
	return 0
end

local function dayOf(at)
	local ok, day, _, wday = pcall(W.DayInfo, at)
	if ok and type(day) == "number" then return day, wday end
	return math.floor(at / 86400), nil
end

local function side(v) return v == "mage" and "mage" or "buyer" end

-- The saved record lists are split by the player's role, so no role or order id is stored in a delivery row.
local function book(create)
	local db = W.db
	if type(db) ~= "table" then return nil end
	local b = db.eatsBook
	if type(b) ~= "table" then
		if not create then return nil end
		b = {}
		db.eatsBook = b
	end
	if type(b.log) ~= "table" then b.log = {} end
	for _, who in ipairs({ "mage", "buyer" }) do
		if type(b.log[who]) ~= "table" then b.log[who] = {} end
	end
	if type(b.days) ~= "table" then b.days = {} end
	if type(b.all) ~= "table" then b.all = {} end
	return b
end

local function add(t, who, fee)
	if type(t[who]) ~= "table" then t[who] = {} end
	local s = t[who]
	s.n, s.fee = num(s.n) + 1, num(s.fee) + fee
end

local function dropOldest(b)
	local mage, buyer = b.log.mage, b.log.buyer
	local total = #mage + #buyer
	if total <= Eats.BOOK_MAX then return end
	local m, r = mage[1], buyer[1]
	if m and (not r or num(m.at) <= num(r.at)) then table.remove(mage, 1) else table.remove(buyer, 1) end
end

local function write(o)
	local b = book(true)
	if not b then return end
	local at, fee, who = stamp(), num(o.fee), side(o.role)
	local rows = {}
	for i, r in ipairs(o.rows or {}) do rows[i] = { item = r.item, stacks = num(r.stacks) } end
	local other = who == "mage" and o.buyerName or o.mageName
	local line = { at = at, who = W.Str(other) or "?", rows = rows, fee = fee }
	local log = b.log[who]
	log[#log + 1] = line
	dropOldest(b)
	local day = dayOf(at)
	for k in pairs(b.days) do
		if type(k) ~= "number" or k <= day - KEEP_DAYS then b.days[k] = nil end
	end
	if type(b.days[day]) ~= "table" then b.days[day] = {} end
	add(b.days[day], who, fee)
	add(b.all, who, fee)
	open[o.id], written[o.id] = line, true
	W.Fire("EATS", "book")
end

local function rate()
	local news = false
	for id, line in pairs(open) do
		local stars = num(Eats.Rated(id))
		if stars >= 1 and stars <= 5 then
			line.stars, open[id], news = stars, nil, true
		end
	end
	if news then W.Fire("EATS", "book") end
end

function Eats.BookHas(who)
	local b = book(false)
	local s = b and b.all[side(who)]
	return type(s) == "table" and num(s.n) > 0
end

function Eats.BookSum(who)
	who = side(who)
	local b = book(false) or { days = {}, all = {} }
	local function of(t)
		local s = type(t) == "table" and t[who] or nil
		if type(s) ~= "table" then return 0, 0 end
		return num(s.n), num(s.fee)
	end
	local n, fee = of(b.all)
	local out = { n = n, fee = fee, week = { n = 0, fee = 0 }, days = {} }
	local day, wday = dayOf(stamp())
	for back = 6, 0, -1 do
		local dn, df = of(b.days[day - back])
		local d = { n = dn, fee = df, wday = wday and ((wday - 1 - back) % 7 + 1) or nil }
		out.days[#out.days + 1] = d
		out.week.n, out.week.fee = out.week.n + dn, out.week.fee + df
	end
	out.today = { n = out.days[7].n, fee = out.days[7].fee }
	return out
end

function Eats.BookLog(who)
	who = side(who)
	local out, b = {}, book(false)
	local lines = b and b.log[who] or nil
	for i = type(lines) == "table" and #lines or 0, 1, -1 do out[#out + 1] = lines[i] end
	return out
end

W.Listen("EATS", function(what, id)
	if what == "book" then return end
	if what == "delivered" then
		Eats.Safe("book", function()
			local o = Eats.Order(id)
			if o and o.state == "delivered" and not written[o.id] then write(o) end
		end)
	elseif next(open) ~= nil then
		Eats.Safe("book-stars", rate)
	end
end)

Mod.write = write
