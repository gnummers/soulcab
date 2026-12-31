# Riding together with Wuber
Soulcab is a fork of Wuber 4.2.0. Many players still run Wuber, which gets no more updates, so Soulcab has to understand it and be understood by it. This page says what must stay as it is.

## What stays the same on the wire
| What | Value | Where |
| --- | --- | --- |
| Addon message prefixes | `WUBER`, `WUBERT` | `Core/Base.lua` |
| Protocol number | `1` | `Core/Base.lua` |
| Hidden channel names | `WuberNet` and the other `Wuber…` names | `Net/Channels.lua` |
| Wuber's tag in a driver's advert | `[Wuber]`, anywhere in the line | `Net/Outreach.lua` |
| The version said to others | `4.2.0` (`W.VERSION`) | `Core/Base.lua` |
| The community looked for | `Wuber` | `Net/Community.lua` |

- Never raise `W.VERSION`: other clients read it as "what this player's addon can do". Soulcab's own version is `W.SOULCAB_VERSION`; it is shown to the player and stamped by the release tools, and is not sent.
- A message may get a new field only at its end, and only where Wuber 4.2.0 ignores it.
- A driver's advert starts with `[Soulcab]` and ends with `(works with [Wuber])`. Wuber 4.2.0 looks for `[Wuber]` anywhere in a public line; without it, its riders would not find the driver by the advert and would get no [Book] link. Soulcab reads `[Soulcab]`, `[Wuber]` and `[Hailstone]` alike (`W.HasAdvertTag`). A Mage's food line starts with `[Soulcab Eats]`; Wuber does nothing with its own `[Wuber Eats]`, so nothing is lost.
- Names inside the code (`Wuber`, `WuberAPI`, frames named `Wuber…`) stay, because other addons may use them.

## Fares under 1g
Soulcab shows every fare and lets a driver ask any, or nothing. The original Wuber does not: it hides fares under 1g (`W.WUBER_SHOWS`) and takes a driver's message with a fare under 50s (`W.WUBER_READS`) for a broken one.
- A Soulcab driver under 1g is told so in the price window and by `/soulcab price`. At 1g the driver is back in Wuber's lists.
- A list of drivers passed on to others never holds a row under 50s: Wuber would stop trusting the sender. Such drivers are found by their own messages only.
- A free ride is asked for with "for 0g", because Wuber knows the line by its number.

## What Soulcab reads past
Older clients still send founder and VIG claims. Soulcab ignores them: no order, colour, crown or question depends on them (`Net/Vig.lua`). It sends none of its own.

## Both on one computer
- They are never active together. When Wuber runs too, or another addon that speaks its messages (`W.SAME_NETWORK` in `Core/Registry.lua`: Wyft, Hailstone, FairSummon and others), Soulcab waits, says which one it is, and offers to switch off that one (`Core/StandAside.lua`).
- The first time beside Wuber, Soulcab copies Wuber's saved settings, favourites and rides into its own `SoulcabDB`. Wuber's `WuberDB` is only read.
- The commands are `/soulcab` and `/ride`. `/wuber` stays the original's.

## The other addons
[OTHER-ADDONS.md](OTHER-ADDONS.md) lists the other ride addons, which of them share this network, and a proposal to keep them together.

## The proof
- `tests/oldnew/` plays whole rides between this tree and the unmodified Wuber 4.2.0, in both directions. The commit is pinned in `tests/fixtures/baseline-main.txt`.
- `tests/core/stand_aside_test.lua` covers the copy and the waiting.
- `tests/net/no_favourites_test.lua` covers equal treatment.
