-- VIG marks in tests. (Soulcab) There is none any more: W.IsVig is false for everybody. What is left:
--   V.hear(w, r, name, o)      r hears a D of that name as an older Wuber sends it; o: flag ("1": claims the mark), held ("1": says a proof
--                              is held), ver, price, count, rs (false: no ruleset), chat, order
--   V.prove(w, r, name)        r hears a VG of that name (an older Wuber's proof): it must change nothing
--   V.online(w, "Bob Stone")   that name plays without a client: a whisper to it arrives and is never answered. (Without it the
--                              game says "No player named", and the row of a driver whose whispers bounce goes, rightly.)
--   V.mark(W, "Bob Stone")     the drawing code that is left over is asked to draw the mark for this name (W.IsVig says yes in this client only)
--   V.use, V.proof, V.unlock, V.give, V.take: for a client that runs an older Wuber, which has the mark still (real proofs, the test key):
--                              reads the test key; a proof; "/wuber vig <proof>"; has it from before; has it no more. In a Soulcab client
--                              V.give marks its own name for the drawing code, as V.mark does, and V.take ends it.
local dir = debug.getinfo(1, "S").source:sub(2):gsub("\\", "/"):match("^(.*)/lib/[^/]*$") or "tests"
local P = dofile(dir .. "/lib/vig_proofs.lua")
local V = { proof = P.proof }

local function older(W) return W.modules["Core.Proof"] ~= nil end

function V.use(...)
	for _, W in ipairs({ ... }) do if older(W) then P.use(W) end end
end

function V.unlock(W, serial)
	if not older(W) then return true end
	P.use(W)
	return W.UnlockVig((P.proof(W.UnitName("player"), serial, W.RulesetKnown())))
end

function V.give(W)
	if not older(W) then return V.mark(W, W.UnitName("player")) end
	P.use(W)
	W.db.vigProofs = W.db.vigProofs or {}
	W.db.vigProofs[W.myKey] = P.proof(W.UnitName("player"), nil, W.RulesetKnown())
	assert(W.IsVig(W.myKey), "the mark is there")
end

function V.take(W)
	if older(W) then W.db.vigProofs = {} elseif W.vigMarks then W.vigMarks[W.myKey] = nil end
end

function V.mark(W, name)
	if not W.vigMarks then
		W.vigMarks = {}
		W.IsVig = function(n) return W.vigMarks[W.Key(n) or ""] == true end
		W.VigGold = W.IsVig
	end
	W.vigMarks[W.Key(name)] = true
end

function V.online(w, name)
	local function plain(s) return tostring(s):lower():gsub("[%s%-]+", " ") end
	if not w.ghosts then
		w.ghosts = {}
		local real = w.sendAddon
		w.sendAddon = function(self, c, prefix, text, chat, target, ...)
			if chat == "WHISPER" and w.ghosts[plain(target)] then
				self.addonLog[#self.addonLog + 1] = { prefix = prefix, text = text, chatType = chat, target = target, from = c.player.name, result = 0 }
				return 0
			end
			return real(self, c, prefix, text, chat, target, ...)
		end
	end
	w.ghosts[plain(name)] = true
end

local CODES = { ["EU-PvE"] = "A", ["EU-PvP"] = "B", ["EU-RP"] = "C", ["EU-RPPvP"] = "D", ["EU-HC"] = "E",
	["US-PvE"] = "F", ["US-PvP"] = "G", ["US-RP"] = "H", ["US-RPPvP"] = "I", ["US-HC"] = "J" }
function V.hear(w, r, name, o)
	o = o or {}
	if not w:player(name) then V.online(w, name) end
	local f = {}
	for i = 1, 34 do f[i] = "" end
	f[1], f[2], f[3], f[4], f[5], f[6], f[7] = "Ratchet", "1413", "500", "500", tostring(o.price or 5000), "Svc", "open"
	f[8], f[9], f[11], f[13], f[14], f[16] = "1", "4", o.ver or "2.9.6", "0", "1", "1"
	f[22], f[25], f[26], f[34] = tostring(o.count or ""), o.flag or "", tostring(o.order or ""), o.held or ""
	f[29] = o.rs == nil and CODES[r.W.Ruleset() or ""] or o.rs or ""
	local chat = o.chat or "CHANNEL"
	w:inject(name, "D~1~" .. table.concat(f, "~"), chat, chat == "WHISPER" and r or nil)
	w:advance(0.5)
end

function V.prove(w, r, name)
	w:inject(name, r.W.Encode("VG", "2", "1", ("a"):rep(60), ("b"):rep(60), ("c"):rep(51)), "WHISPER", r)
	w:advance(1)
end

return V
