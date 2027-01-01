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
-- Soulcab's own: the driver's advert starts with [Soulcab] and names the addon to get by its own name. It ends with "(works with [Wuber])"
-- because the original Wuber knows an advert by [Wuber] anywhere in the line (m_advert_tag_test.lua rides that with an unmodified 4.2.0).
local allowed = {}
for _, script in ipairs({
	"a ride by the buttons only: Open, Pause, Resume, Accept invite, Accept summon, BALLER MODE, no stars, Close",
	"a paid ride and a cancelled one in German",
	"a paid ride and a cancelled one in Russian",
	"the driver's window open on Drive, with room to unfold: Open and the ride by the docked button, then a ride from another tab",
}) do
	for _, road in ipairs({ "chat lines", "clicked macros" }) do
		allowed[#allowed + 1] = { script = script, side = "old", road = road, words = "%[Wuber%] (.-)get the Wuber addon(.*it sells for you too%.)",
			to = "[Soulcab] %1get the Soulcab addon%2 (works with [Wuber])", why = "the advert names Soulcab, and Wuber's tag is behind it" }
	end
end
return allowed
