# Testing still to do

Every test that is still open for Soulcab and the Soulcab Helper, in one list. Written 31 December 2026 (New York), for Soulcab 1.0.1 and Helper 1.2.0. Soulcab 1.1.0 is prepared since 1 January 2027: section 1 counts for it too, so play-test that version, together with P1, P4 and the New Year pictures.

- **How to use it:** tick a box when the test passed, and write the date, the version and who did it behind it. If it failed, leave the box empty, open an issue and link it here.
- **Ids** (G1, H2, ...) never change, so that issues and pull requests can name them.
- **Who:** "Game" needs the maintainer, or another player, in the real game. "Computer" can be done by anyone, an agent too. An agent never ticks a "Game" box itself.
- New code that only ran in the simulated game gets a line here in the same pull request.

## Do these first

Both versions are already sent out or public, and these parts have never been tried for real: G1, G2 and G3 (free rides and low fares in Soulcab 1.0.1), then H1 and H2 (a real character in the Helper).

## 1. Soulcab 1.0.1 in the real game

Close the game completely and start it again after installing; `/reload` is not enough. Turn on Lua errors first (`/console scriptErrors 1`). Most of these need a second player or account as the rider.

- [ ] **G1. A free ride ends when the rider lands.** Set the price to 0 (or type `/soulcab price free`), open, take a rider, let them land and stay in the group. Then take a second rider, and press Last ride.
  *Pass:* the second rider isn't told that somebody is ahead, and Last ride finishes.
- [ ] **G2. A free ride stays free.** Agree a free ride, then raise the price to 1g before the rider arrives. Look at the driver's, the rider's and, if there is one, a crew member's window.
  *Pass:* nobody is asked for gold, and no window says that 1g is owed.
- [ ] **G3. A fare under 1g.** Set the price to 50s.
  *Pass:* the price window says "Riders with the original Wuber don't see fares under 1g", a Soulcab rider sees the driver at 50s, and a rider on Wuber 4.2.0 doesn't. Back at 1g, the Wuber rider sees the driver again.
- [ ] **G4. The advert.** Post it in the shared chat channel.
  *Pass:* it starts with `[Soulcab]`, ends with `(works with [Wuber])`, and a player on Wuber 4.2.0 gets a [Book] link on it.
- [ ] **G5. A whole ride with Wuber 4.2.0, both ways.** Once with Soulcab driving and Wuber riding, once the other way round: find, book, invite, summon, land, pay, done.
  *Pass:* each step shows in both windows, and both sides count the ride once.
- [ ] **G6. "Heard in chat".** Settings, Riding, "Show sellers heard in chat" on. Have somebody type `WTS summons 1g (Ratchet)`, and wait for adverts of addons on other networks, such as `[Wlyft]` or OpenSummons.
  *Pass:* they are listed under "Heard in chat" with place and price, and nowhere among the drivers. `[Hailstone]` and `[Wuber]` drivers stand among the drivers instead.
- [ ] **G7. Beside Wuber, first start.** With Wuber on and no Soulcab data yet, log in.
  *Pass:* a card says that Wuber is running too. "Use Soulcab" and `/reload` start Soulcab with Wuber's rides, favourites and settings, and Wuber's own data is unchanged. (An early build passed this; 1.0.1 hasn't been tried.)
- [ ] **G8. Beside another Wuber-based addon.** The same with Wyft, Hailstone, Warmo or another name from `W.SAME_NETWORK` (`Soulcab/Core/Registry.lua`).
  *Pass:* the card names that addon, and only that one is switched off.
- [ ] **G9. Two free drivers at one place.** One has riders waiting, the other has none. A third player books there.
  *Pass:* the driver without a line is asked first.
- [ ] **G10. The shared pool with the other forks.** One ride each way with Wyft, then Hailstone, then Warmo ([OTHER-ADDONS.md](OTHER-ADDONS.md)). So far this is known from reading their code only.
  *Pass:* each side sees the other and can book. Write down what didn't work, for the proposal to the other authors.
- [ ] **G11. "Send feedback" is hidden** in Help, also with the Helper installed.

- [ ] **G12. The New Year 2027 pictures,** in a build that has `Soulcab/Media/newyear/` and before 1 February 2027. Restart the game, open the window, look at the opening picture, the Eats tab and the map page inside a dungeon.
  Good: party hats and fireworks, nothing cut off or blank. From 1 February the everyday pictures are back.

Older parts that are also still unproven in the real game are marked "not yet proven in the real game" in [PLAYER-GUIDE.md](PLAYER-GUIDE.md) (its section 11 sums them up). What a `/reload` in the middle of an update does: "What only the real game can show" in [RELOAD-PROOF.md](RELOAD-PROOF.md).

## 2. Soulcab Helper 1.2.0

On Windows, with the public download from [soulcab.online/helper](https://soulcab.online/helper/). All automatic tests pass, and the server was tried with a made-up name only.

- [ ] **H1. List a real character.** Run the Helper, tick one character and press **Join the Soulcab list**.
  *Pass:* within about a minute the name is in the public list of its realm type and side, for example `https://helper.soulcab.online/v1/list/EU-PvE/H.json`.
- [ ] **H2. Seen in the game.** A second player with Soulcab and the Helper, same realm type and side, logs in or types `/reload` after H1, while the first player is open as a driver.
  *Pass:* the driver is in their list.
- [ ] **H3. Take it off again, each way:** untick it; **Take all my names off**; "Let others pass on my name" off in Soulcab, then log out; and the form at [soulcab.online/remove-my-name](https://soulcab.online/remove-my-name/).
  *Pass:* the name leaves the list within about a minute each time. After the form, the Helper says "Taken off on soulcab.online" and doesn't add it back by itself.
- [ ] **H4. Real game files.** Three times: only Soulcab installed, only Wuber, and both.
  *Pass:* the Helper finds the game folder and shows the right characters each time.
- [ ] **H5. An opt-out is kept.** Turn the listing off in one addon, leave it on in the other, log out.
  *Pass:* the character stays off the list, and the Helper says which addon has it off.
- [ ] **H6. First Soulcab logout is noticed.** With the Helper running and only Wuber used so far, log in with Soulcab, change something and log out.
  *Pass:* the Helper picks it up without being opened or restarted.
- [ ] **H7. Beside the original Wuber Helper.** Start the Soulcab Helper while Wuber Helper runs, then the other way round. Also look at **Start with Windows** in both.
  *Pass:* ours says that the other one is running and closes; the two never run together; each has its own Start with Windows.
- [ ] **H8. First start on a clean PC.** Download, compare the checksum, unzip, run.
  *Pass:* Windows warns as the page describes, and the steps on the page are enough.
- [ ] **H9. The update notice,** with the next Helper release: 1.2.0 is the first version that asks our server.
  *Pass:* 1.2.0 tells the player about the newer version and opens the Helper page.

## 3. After CurseForge approves Soulcab

- [ ] **C1. Install from CurseForge** with the CurseForge app, on a game folder without Soulcab. *(Game)*
  *Pass:* it installs 1.0.1 for WoW Forever, in the folder `Soulcab`, and starts.
- [ ] **C2. Update** from 1.0.0, or from a hand-installed copy, with the app. *(Game)*
  *Pass:* rides and settings are kept.
- [ ] **C3. The public page:** texts, ten screenshots and the website link. *(Computer)*
- [ ] **C4. The website after its release switch** (`soulcab-site/README.md` on `claude/soulcab-site`, "When Soulcab is released"). *(Computer)*
  *Pass:* the download page opens the CurseForge project, and the guides say `/soulcab`, not `/wuber`. The changelog keeps its history.

## 4. Automatic checks *(Computer)*

The full ones take hours and run only when the maintainer asks ([LOCAL-CI.md](LOCAL-CI.md)).

- [x] **A1. Full check of pull request [82](https://github.com/gnummers/soulcab/pull/82)** at `c8723f62`. All 90 jobs passed, 1 January 2027.
- [x] **A2. The whole suite on the 1.0.1 code** ([83](https://github.com/gnummers/soulcab/pull/83)). Passed as part of A4.
- [x] **A3. The screen check in all ten languages on 1.0.1.** Passed as part of A4.
- [x] **A4. `tools/local-ci.py check` on `claude/soulcab`.** All 87 jobs passed on `da0d8120` merged into `main`, 1 January 2027, in 5 hours 44 minutes.
- [ ] **A9. Full check of `release/1.1.0`** on its last commit. *Pass:* all jobs.
- [ ] **A5. The rest of `tools/local-ci.py`:** `nightly`, `record-map`, `--status`, and the real `release` and `site --publish` have never run. The last two publish something, so they need the maintainer's yes.
- [ ] **A6. Strangers' code when `gh` gives no answer.** After 82 is merged, a small change makes `check` ask for `--trust` then. Test it with `gh` signed out.
- [ ] **A7. Seven Python tool tests fail, on `main` too:** `test_contract_check`, `test_gallery`, `test_make_media_click`, `test_make_media_gold_marks`, `test_make_media_soulshard`, `test_pr_checks_modes`, `test_version_two_digit`. No check runs them. Fix them, or retire them with the maintainer's yes.
- [ ] **A8. After the repository is renamed to `soulcab`:** set `origin` to the new address in every clone, then see that `check` still takes our own pull requests for ours, and that the links in the addon, the website and the CurseForge page open.

## 5. Community pull requests and bugs

These go into `main`. P2 and P3 are drafts. What is missing is the game itself and the full check.

- [ ] **P1. [84](https://github.com/gnummers/soulcab/pull/84), Mount Hyjal:** on a client in another language, Russian if possible, a driver on Mount Hyjal shows with the right place, also to others; inside an instance it isn't called Mount Hyjal. *(Game)*
- [ ] **P2. [85](https://github.com/gnummers/soulcab/pull/85), crew logout:** the runner of a full crew raid logs out. Who gets the lead, and what do riders see? *(Game)*
- [ ] **P3. [86](https://github.com/gnummers/soulcab/pull/86), "No player named":** whisper a player who is offline. Only the line that Soulcab caused is hidden; your own and another addon's stay. *(Game)*
- [ ] **P4. [28](https://github.com/gnummers/soulcab/pull/28), lowest fare first:** merged as [88](https://github.com/gnummers/soulcab/pull/88), and its checks pass. In the game: two drivers at one place with different fares: the cheaper one is asked first. *(Game)*
- [ ] **P5. The bugs players reported to Wuber,** each to be shown with a failing test in Soulcab first: [64](https://github.com/gnummers/soulcab/issues/64) closed drivers still get requests, [67](https://github.com/gnummers/soulcab/issues/67) a crash loses the summon count and earnings, [60](https://github.com/gnummers/soulcab/issues/60) Lua errors in battlegrounds, [61](https://github.com/gnummers/soulcab/issues/61) no Soul Shards doesn't pause the service, [49](https://github.com/gnummers/soulcab/issues/49) repeated payment requests, [56](https://github.com/gnummers/soulcab/issues/56) whole-zone rides never arrive, [63](https://github.com/gnummers/soulcab/issues/63) booking without enough gold. *(Computer)*
- [ ] **P6. [93](https://github.com/gnummers/soulcab/pull/93), Eats history and earnings:** after installing, fully exit and restart both clients (the History module is new). Complete one Eats delivery with two players, rate it, then inspect each History view. *(Game)*
  *Pass:* each side shows the correct time, other player's name, item counts, fee and rating; today, seven-day and all-time totals are correct; no location or order ID is shown or stored.

- [ ] **P7. [30](https://github.com/gnummers/wuber/pull/30), Riding SOS:** after a full game restart, enable the feature and choose each icon and a fare limit. On a second account, check that one click shows the driver, destination and exact fare; if that offer changes before the second click, a fresh review is shown; a later confirm sends one request and does not automatically accept an invite or resend. Drag the button outside combat and check that disabling the feature hides it. *(Game)*
- [ ] **P8. Sound packs.** Fully exit and restart the game after installing. Confirm Game is selected by default; try Calm, Varied and Fantasy for a driver request, a summon and an arrival. Turn Sounds off and confirm the packs are silent; turn Sound Effects off and confirm the Master setting controls playback. *(Game)*
- [ ] **P1. [84](https://github.com/gnummers/wuber/pull/84), Mount Hyjal:** on a client in another language, Russian if possible, a driver on Mount Hyjal shows with the right place, also to others; inside an instance it isn't called Mount Hyjal. *(Game)*
- [ ] **P2. [85](https://github.com/gnummers/wuber/pull/85), crew logout:** the runner of a full crew raid logs out. Who gets the lead, and what do riders see? *(Game)*
- [ ] **P3. [86](https://github.com/gnummers/wuber/pull/86), "No player named":** whisper a player who is offline. Only the line that Soulcab caused is hidden; your own and another addon's stay. *(Game)*
- [ ] **P4. [28](https://github.com/gnummers/wuber/pull/28), lowest fare first:** being worked on. Every older test it changes needs a reason in the pull request. Then, in the game, two drivers at one place with different fares: the cheaper one is asked first. *(Computer, then Game)*
- [ ] **P5. The bugs players reported to Wuber,** each to be shown with a failing test in Soulcab first: [64](https://github.com/gnummers/wuber/issues/64) closed drivers still get requests, [67](https://github.com/gnummers/wuber/issues/67) a crash loses the summon count and earnings, [60](https://github.com/gnummers/wuber/issues/60) Lua errors in battlegrounds, [61](https://github.com/gnummers/wuber/issues/61) no Soul Shards doesn't pause the service, [49](https://github.com/gnummers/wuber/issues/49) repeated payment requests, [56](https://github.com/gnummers/wuber/issues/56) whole-zone rides never arrive, [63](https://github.com/gnummers/wuber/issues/63) booking without enough gold. *(Computer)*
- [ ] **P9. Crew stations on the world map:** after installing the update and `/reload`, as captain turn `/soulcab stations map on` on with selected summoners at different places. Confirm the map shows the reported places; clicking a station only opens a whisper draft and sends nothing until Enter, and no summon starts automatically. Turn it off and confirm the saved places clear. *(Game)*

## 6. Later

- [ ] **L1. Translations.** The nine translations are machine-made. A native speaker should read each one.
- [ ] **L2. The next game patch** (Interface 16002, patch 1.60.2): the addon loads without "out of date", and G1 to G5 again.
