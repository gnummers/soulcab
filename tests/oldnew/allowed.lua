-- Messages changed on purpose, for the scripts of this folder (tests/lib/twin.lua, X.allow). Empty when this tree sends what
-- main sends. A line makes ONE script accept ONE change; everything else in that script must still be the same bytes:
--
--   { script = "the script's name, as X.same has it", side = "old", road = "addon messages",
--     words = "a Lua pattern", to = "what it becomes", why = "the change, in one sentence" },
--
-- side "old": main's message, rewritten to what this tree sends. side "new" without `to`: a message only this tree sends, taken
-- out before the comparison; side "old" without `to`: one that only main sends. road: a part of "<player>, <road>" (addon messages,
-- whispers, chat lines, clicked macros, invites, summons, trades). To see a record's words: WUBER_TWIN_SHOW=1.
-- behind = "a Lua pattern": the message is only moved, behind the first one with these words that this side sends after it in the same moment.
-- ended = { { "a Lua pattern", "what it becomes" }, ... }: what follows from the change in how the game ended (X.record).
-- A line that finds nothing to change is a failure. So once main has the change and the baseline names that commit, the line goes.
-- Old and new Wuber must still ride together (m_mixed_test.lua): there is no list for that.
-- Soulcab's own: the driver's advert names the addon to get by its own name. (The [Wuber] mark in front of it is the same: it is what
-- every copy, old or new, knows an advert by.)
local allowed = {}
for _, script in ipairs({
	"a ride by the buttons only: Open, Pause, Resume, Accept invite, Accept summon, BALLER MODE, no stars, Close",
	"a paid ride and a cancelled one in German",
	"a paid ride and a cancelled one in Russian",
	"the driver's window open on Drive, with room to unfold: Open and the ride by the docked button, then a ride from another tab",
}) do
	for _, road in ipairs({ "chat lines", "clicked macros" }) do
		allowed[#allowed + 1] = { script = script, side = "old", road = road, words = "get the Wuber addon", to = "get the Soulcab addon",
			why = "the advert names Soulcab" }
	end
end
return allowed
