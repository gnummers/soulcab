-- Module: Net.Vig
-- Purpose: (Soulcab) reads past the VIG marks of older Wubers: a claim ("1" in a D's field 25 or a Q's field 3), a proof (kind VG) and a
--   question for one change nothing, and nothing of the kind is sent. What is left of the original file is one check that is the same for
--   every driver (2.9.9): one whose own D does not fit the version it names, or names none, is left out of my lists.
-- API: W.VigHides, NETK.{FIT_GAP,FIT_SAME,FIT_KEEP}
-- Internals: fit (every D that takes a row: Net.Beacons heardBeacon), tick, unfit, heard (a VG: dropped), reset (tests)
-- Uses: Net.Base, Net.Beacons
-- Later: (none)
-- Events: listens (none); fires (none); sets Net.Beacons.anyMarked
-- Standalone: no
-- Test: tests/net/no_favourites_test.lua, tests/v299/version_fit_test.lua
-- From: new (2.9.6)

local _, W = ... if W.OFF then return end
local Mod = W.Module("Net.Vig", { "Net.Base", "Net.Beacons" })
local BeaconsMod = W.Mod("Net.Beacons")
local NETK, now = W.Mod("Net.Base").NETK, W.Mod("Net.Base").now

NETK.FIT_GAP = 20         -- (2.9.9) seconds between the first D that does not fit its version and one that counts as the second
NETK.FIT_SAME = 60        -- ... and, for one without an order number, as long as the same text may be the first one repeated
NETK.FIT_KEEP = 700       -- ... and how long the last of them counts (a row lives 660 s at most: it is gone before)

-- The proof of an older Wuber's VIG mark: read past.
function Mod.heard() end

---------------------------------------------------------------------------
-- (2.9.9) A D that does not fit the version it names
---------------------------------------------------------------------------
-- Two pairs are judged, because neither can come from any release:
--   field 34 "1" (I hold the proof) beside a version from before 2.9.6. The D of those releases ends at field 33 or earlier,
--   and what filled field 34 was in the same file as W.VERSION, so an update caught half way cannot mix the two.
--   (Field 33 is not judged: for some days copies existed that sent it and still said 2.9.0.)
--   field 11 (the version) empty beside a field 26 or 27 (its number, its place on the channels; both new in 2.6.5). Every
--   release names itself in every D, a fixed text. Only W.Encode could take it out, by cutting every text to nothing: then the
--   state (field 7) is empty too. A version that is strange, cut or unknown is not "none": listed.
-- Both halves are read from one and the same message, never from the row, which may hold older words.
-- Left out is a driver whose newest D does not fit when an earlier one did not either: another message by its order number
-- (one without a number: by its text, and the same text again after NETK.FIT_SAME s), NETK.FIT_GAP s or more before, and none
-- that fits in between. Any D that fits, or that leaves a doubt, ends it at once, and so does an error here. Only the driver's
-- own D counts, under a name that can be nobody else's; not the community's channel, which crosses worlds, and not a D that
-- takes no row (the other faction, another server type, a fare below the lowest: somebody else of that name). My own ride
-- stays as it is. Nothing is saved, sent or said.

-- the releases it is certain for, by their exact text: each numbers its D (field 26), none has a field 34
local NO_PROOF = {}
for ver in ("2.6.5 2.7.0 2.7.1 2.7.2 2.7.3 2.7.4 2.7.5 2.7.6 2.8.0 2.8.1 2.8.2 2.9.0 2.9.1 2.9.2 2.9.3 2.9.4 2.9.5"):gmatch("%S+") do NO_PROOF[ver] = true end
local unfit = {} -- key -> { n (order number), text (instead of one), first, at (when the first and the last one came), out }: only who sent such a D

local function number(v) return v ~= nil and v:find("^%d+$") ~= nil and (W.Int(v) or 0) > 0 end

local function misfits(f)
	if #f > 34 then return false end -- (more than any release sends: newer than this copy)
	local ver = f[11]
	if ver == "" then return (f[7] or "") ~= "" and (number(f[26]) or number(f[27])) end
	return f[34] == "1" and NO_PROOF[ver] == true and number(f[26])
end

function Mod.fit(key, addr, f, viaComm)
	local o = unfit[key]
	unfit[key] = nil -- (whatever happens below: listed)
	if not misfits(f) then return end
	if viaComm or not addr:find("^[A-Za-z]+ [A-Za-z]+$") then unfit[key] = o return end -- (perhaps somebody else of that name: no word either way)
	local n, t = number(f[26]) and W.Int(f[26]) or 0, now()
	local text = n == 0 and table.concat(f, "~") or nil
	if not o then
		o = { n = n, text = text, first = t }
	else
		local another = n > o.n
		if text then another = text ~= o.text or t - o.first >= NETK.FIT_SAME end
		if another and t - o.first >= NETK.FIT_GAP then o.out, BeaconsMod.anyMarked = true, true end
	end
	o.at = t
	unfit[key] = o
end

local function leftOut(key)
	local o = unfit[key]
	return o ~= nil and o.out == true and now() - o.at <= NETK.FIT_KEEP
end

-- Whether this driver is left out of what offers drivers to a rider. Asked by W.IsHidden, which every list asks.
function W.VigHides(key)
	key = W.Key(key)
	if not leftOut(key) then return false end
	local r = W.ride
	return not (type(r) == "table" and W.Key(r.driverKey) == key) -- (my ride goes on as it is until it is cleared)
end

-- Once a second (Net.Inbox): the row of somebody left out lies where W.IsHidden says, among the drivers (my ride with them goes on, or
-- the last such D is long ago: asked like any other) or aside with the hidden ones.
function Mod.tick()
	for key, o in pairs(unfit) do
		if o.out then
			local from, to = W.hiddenDrivers, W.drivers
			local hide = W.IsHidden(key)
			if hide then from, to = to, from end
			local d = from[key]
			if d then
				from[key] = nil
				if hide then to[key] = to[key] or d elseif not to[key] then BeaconsMod.list(key, d) end
				W.DriversChanged()
			end
		end
	end
end

function Mod.unfit() return unfit end
function Mod.reset()
	unfit = {}
	BeaconsMod.anyMarked = nil
end
