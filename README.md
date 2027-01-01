# Soulcab

**Soulcab: summons on demand, plus food and water delivery.** A Warlock summon service for WoW: Forever: see who is driving, where they are and what they charge, and book a ride in one click.

Soulcab is a World of Warcraft addon that lets you call a summon the way you would call a ride. Warlocks can drive too: the Drive tab runs a queue, invites riders, opens the trade for the fare and keeps a small ledger. Mages can deliver conjured food and water.

Summons are paid for in game gold between players. Soulcab never takes or moves gold by itself, and it never sends a public chat line without a click of yours.

## Based on Wuber
Soulcab is a fork of [Wuber](https://github.com/WuberAddon/wuber) by **Anita Lift**, whose last release was 4.2.0 and who left the code free for others to carry on. Soulcab is not made or endorsed by Wuber's author. Thank you to Anita Lift and to everyone who contributed to Wuber; see [NOTICE](NOTICE).

What is different:
- **Every driver is treated alike.** No founder perks, no VIG status and no built-in list of favoured drivers. [tests/net/no_favourites_test.lua](tests/net/no_favourites_test.lua) holds the code to it.
- **You keep riding with Wuber users.** Soulcab speaks Wuber 4.2.0's messages, so both see and book each other. See [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md).
- **Your Wuber settings come along.** The first time Soulcab starts beside Wuber it copies your settings, favourites and rides once. Only one of the two runs at a time.

## For players
Read the [player guide](docs/PLAYER-GUIDE.md).

In game, type `/soulcab` (or `/ride`) to open Soulcab. Useful subcommands: `/soulcab advanced` (Simple/Advanced mode), `/soulcab drive`, `/soulcab price`, `/soulcab ping`, `/soulcab map`, `/soulcab minimap`, `/soulcab status`, `/soulcab tips`, `/soulcab why`, `/soulcab bug` and `/soulcab test`.

Found a bug or have an idea? Open an [issue](https://github.com/gnummers/soulcab/issues).

## Install
1. Get the latest version from [Soulcab on CurseForge](https://www.curseforge.com/wow/addons/soulcab) (or download the release zip from this repository's Releases when it has one).
2. Unzip so that the folder `Soulcab` sits inside your game's `Interface\AddOns` folder.
3. Start the game, tick Soulcab on the AddOns list and type `/soulcab`.

To run from a clone of this repository, copy (or link) the `Soulcab` folder from the repository into `Interface\AddOns`.

## Run the checks
Soulcab has a fake copy of the game's API, so the whole addon is tested without starting the game.

You need Lua 5.1 (not LuaJIT; the tests rely on 5.1's table order), Python 3, and Git Bash on Windows. See [docs/RUNNING-TESTS.md](docs/RUNNING-TESTS.md) for setup, what a pass looks like and where failures are written.

    lua5.1 tools/check.lua                       # syntax, globals and bytecode
    lua5.1 tests/run.lua "<text>"                # only tests whose name contains the text
    lua5.1 tests/run.lua                         # every test (serial)
    WUBER_LUA=lua5.1 bash tools/suite-par.sh .   # the whole suite in parallel shards
    lua5.1 tools/layout-check.lua                # screens: nothing clipped or covered
    python scrub-check.py . --patterns scrub-patterns.public.txt   # no personal data in the tree
    python test_scrub_check.py                   # tests for the scrub checker itself

## Layout
- `Soulcab/`: the addon (Core, Net, Drive, UI, FX, Theme, Media).
- `tests/`: the fake game (tests/harness.lua) and the tests.
- `tools/`: checks and the scripts that draw the textures.
- `lab/`: an in-game test addon for what only the real game can show (the addon itself never mentions it).
- `brand/`: logo art (not shipped in the addon).
- `streamer-kit/`: OBS scenes, overlays and guides for players who stream with the original Wuber (not part of the addon; see its README).
- `ARCHITECTURE.md`: what each file does and what it may use.
- `AGENTS.md`, `ROLES.md`, `CODE-RULES.md`: how a person or an AI assistant should work in this repository.

## Contributing
Work is tracked in the Issues tab. Open a branch, make the change with a test, open a pull request. Any new words that players see need the maintainer's approval first. See CONTRIBUTING.md.

## Credits
- Wuber, the addon this is built on: Anita Lift and Wuber's contributors.
- Localisation code adapted from Polestar (GPL-3.0). Fonts: Inter and Poppins (SIL Open Font License 1.1).
- The full list, with licences, is in [NOTICE](NOTICE) and [docs/THIRD-PARTY.md](docs/THIRD-PARTY.md).

## Licence
GNU General Public License, version 3 only (GPL-3.0-only; see LICENSE), the same as Wuber. Wuber releases tagged before its change of licence stay under the MIT License. Inter fonts are under the SIL Open Font License (see NOTICE and docs/THIRD-PARTY.md).
World of Warcraft is a trademark of Blizzard Entertainment; Soulcab is not affiliated with Blizzard.
