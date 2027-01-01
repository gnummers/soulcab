# Handover: carrying on with Soulcab

For the coding agent (Codex, or any other) that takes over when Claude stops, for example at a usage limit. It stands on its own: Claude's chats and shared files can't be read from outside, so what you need is here or on GitHub. "Moose" is the maintainer.

**State written 31 December 2026, 11 PM (New York)**, with `claude/soulcab` at `8293dd1b`. It gets old quickly. The branches and pull requests are the truth; section 3 says how to refresh it.

## 1. Rules that come first

`AGENTS.md` holds the full rules. These matter most here:

- **Nothing is merged, tagged, uploaded, published or sent to anyone without Moose's yes** for that step. A yes for one step is not a yes for the next.
- **No force pushes, and no pushes to `main`.** Never push to `WuberAddon/*`: it is the original author's, and archived.
- **No safety test may go** beyond the 29 founder and VIG tests Moose approved. The label `fewer-safety-tests` on pull request 83 stands for those 29 only.
- **Never make a test pass by weakening it.** Change an expectation only when Moose decided the new behaviour (section 2), and say so in the commit.
- **These repositories are public.** No tokens, server addresses, logins, e-mail addresses, home-folder paths, private messages or unsent drafts, in files, commits or pull requests.
- **One agent writes to a branch at a time.** Do the check in section 3 before your first commit.

## 2. What Moose has decided

Don't reopen these; ask if one gets in the way.

| Subject | Decision |
| --- | --- |
| Goal | Carry on Wuber, which its author stopped at 4.2.0, as a community fork |
| Name | Soulcab for now. No Wuber name, logo or art until the author gives permission. The author has been asked and hasn't answered |
| Licence and credit | GPLv3 stays. The original author and all contributors stay credited |
| Compatibility | Soulcab works fully with Wuber 4.2.0 players and shares one pool with the other forks: `docs/COMPATIBILITY.md`, `docs/OTHER-ADDONS.md` |
| Fairness | Every driver is treated alike. No founder, VIG or built-in driver list |
| Commands | `/soulcab` and `/ride`. No `/wuber`, and no `/sc` (other addons use it) |
| Sounds | Blizzard's own by number where possible. Only the three GLOW UP sounds are files, made for Soulcab |
| Adverts | Start with `[Soulcab]` and carry `[Wuber]` later in the line, so Wuber still finds them |
| Fares | Every fare is shown, free ones too. A driver under 1g is told that Wuber riders won't see it |
| Chat | Read every addon's ride adverts in the shared channels, and those players type by hand |
| Checks | They run on our own computers with `tools/local-ci.py`, not on GitHub Actions |
| Website and domain | soulcab.online, registered at Cloudflare, which also runs its DNS. soulcab.muthur.us.in forwards there for good, and wuber.muthur.us.in until the author has answered about the name. All three are A records for the same server. Always deploy the site to soulcab.online. The driver list service runs at helper.soulcab.online, on Cloudflare |
| Other authors | Messages to them wait until Soulcab is public on CurseForge. Then Moose reads the drafts again before anything is sent |
| Copied issues and pull requests | The copies stay exact. Work on them goes in new `codex/...` branches and draft pull requests into `claude/soulcab`, with the contributors as authors of their commits |

## 3. Before your first commit

```sh
git clone https://github.com/gnummers/wuber && cd wuber     # or, in a clone you have: git fetch --all --prune
git switch claude/soulcab && git pull --ff-only
git log -8 --format='%h %ci %an %s'
gh pr view 83 -R gnummers/wuber --comments
gh pr view 82 -R gnummers/wuber --comments
gh pr list -R gnummers/wuber --base claude/soulcab
```

1. If `claude/soulcab` got a commit in the last hour, Claude may still be at work. Ask Moose before you write to it.
2. Read `AGENTS.md`, `CODE-RULES.md` and `docs/COMPATIBILITY.md`, then the log in section 8.
3. Commit under your own name, set for this clone only (`git config user.name` and `user.email`, with an address that may be public). Don't commit as Moose: a computer's global git settings may do that by themselves.
4. Work in your own clone or worktree. Continue on `claude/soulcab` itself for what belongs in pull request 83, with ordinary commits. Use `codex/<topic>` for anything else.

### Tools on Linux

Python 3.8+, git, and **Lua 5.1 exactly**, not LuaJIT (Debian: package `lua5.1`). Publishing also needs `gh`, signed in. Where a guide says `python`, use `python3`. `python3 tools/local-ci.py doctor` lists what is missing.

If your sandbox has no network, run fetch, push and `gh` outside it through its normal approval step (in Codex: `sandbox_permissions: "require_escalated"`, one narrow command at a time). Never edit the sandbox's own settings for it. The tests need no network. Put clones and long logs on a real disk: `/tmp` may be in memory and empty after a restart.

## 4. Where things stand

| Branch | Pull request | What it is | State |
| --- | --- | --- | --- |
| `claude/soulcab` | [83](https://github.com/gnummers/wuber/pull/83) | The addon, 1.0.1 | An early build was play-tested by Moose with good results. The adverts, fares, chat reading and the fixes of 1.0.1 have only run in the simulated game. 1.0.0 and 1.0.1 are uploaded to CurseForge and wait for a moderator |
| `claude/local-ci` | [82](https://github.com/gnummers/wuber/pull/82) | The local checks | No open review findings. A full check runs on Moose's Linux server at `c8723f62`. One small change (`--trust` when GitHub gives no answer) follows after the merge |
| `claude/soulcab-release` | none | CurseForge page text and 10 screenshots | Merged into `claude/soulcab`, where the texts now follow the fares and adverts |
| `main` | [82](https://github.com/gnummers/soulcab/pull/82), [83](https://github.com/gnummers/soulcab/pull/83) and [89](https://github.com/gnummers/soulcab/pull/89), merged | The addon, 1.0.1, and the local checks | 82 and 83 each passed the full check before the merge. An early build was play-tested by Moose with good results. The adverts, fares, chat reading and the fixes of 1.0.1 have only run in the simulated game. 1.0.0 and 1.0.1 are uploaded to CurseForge and wait for a moderator |
| `claude/soulcab-links` | [95](https://github.com/gnummers/soulcab/pull/95) | The links to this repository's new name | For the version after 1.0.1. GitHub forwards the old links |
| `release/1.1.0` | see GitHub | The next version: 84, 88, 90 and 95 | Prepared at Moose's request before the play-test. Merging, tagging and uploading it each wait for Moose's yes |
| `claude/soulcab-release` | none | CurseForge page text and 10 screenshots | In `main`, where the texts now follow the fares and adverts |
| `claude/soulcab-site` | none | [soulcab.online](https://soulcab.online/) | Live on soulcab.online, and soulcab.muthur.us.in forwards to it. Details: "Addresses" and "Deploying" in `soulcab-site/README.md` on that branch |
| `codex/...` | [84](https://github.com/gnummers/wuber/pull/84), [85](https://github.com/gnummers/wuber/pull/85), [86](https://github.com/gnummers/wuber/pull/86) | Community pull requests 24, 4 and 10, carried over by Codex | Drafts into `claude/soulcab`, waiting for Moose. 28 is being worked on |
| `main` in `soulcab-helper` | none open of ours | The Helper and the list service | Helper 1.2.0 is public, on [its page](https://soulcab.online/helper/), and uses the service at helper.soulcab.online. Nobody has tried it with a real character yet |

The CurseForge project exists (id 1923603), holds the 10 screenshots and the files 1.0.0 and 1.0.1, and goes public once a moderator approves it. Project 1813140 is the original author's; never upload to it.

## 5. What to do next, in order

### Step 1. Done: the full test run on `claude/soulcab`

Done. All 3,086 test files ran on commit `615a59ed`: 3,066 passed and 20 failed, 19 because they still expected the 1g floor and one because of a comment. All 20 are fixed and pass on `43c72e0b`. The screens were checked too: 3,944 pictures in English and 6,459 in the other nine languages. That led to three small fixes after the full run: a shorter German title, a long web address that didn't fit in a Chinese line (`Soulcab/Theme/Flow.lua`), and that comment. The tests of those files pass; the whole suite was not run again.

### Step 2. Bring the branches together

Done: `claude/local-ci` is merged into `claude/soulcab` up to `c8723f62`. Merge later commits of it the same way.

The release branch is merged, the release texts are corrected, and the text of pull request 83 is up to date.

### Step 3. Get the pull requests merged

Ask Moose, with the check results: 82 first, then 83. After both, this repository is renamed to `soulcab`, and its links change. Uploads run the scripts of `main` as it is on GitHub, so Soulcab can't be released before 83 is merged.

### Step 4. Release 1.0.1

1. Done: 1.0.1 is built, and at Moose's request it was uploaded before the play-test. The play-test is still open: [TESTING-TODO.md](TESTING-TODO.md), section 1. A problem found there goes into a 1.0.2.
2. Waiting: a CurseForge moderator has to approve the project. The files then go public by themselves.
3. When the page is public: follow "When Soulcab is released" and "Deploying" in `soulcab-site/README.md` (branch `claude/soulcab-site`). Deploying needs Moose's yes and server access that isn't described here.
4. Tell Moose that the messages to the other authors can be looked at again. The drafts aren't in this repository; ask for them.

### Later, after 1.0.0

- Join Wyft's channels too. Warmo has a GPL-3.0 example; credit it. Leave field 36 of the driver message alone.
- Read chat adverts for Mage portals, and adverts in other languages.
- Bugs that hurt rides, by our issue numbers: 64, 67, 60, 61, 49, 56 and 63. `docs/TESTING-TODO.md`, P5, says what each is.
- Community pull requests, by our numbers, after 24, 4, 10 and 28: 26, 30, 27, 25, then 22 and 23 to assess only.
- Interface 16002 for game patch 1.60.2.
- Needs Moose first: Mage portals, a shared block list, Rogue lockpicking, central statistics.

## 6. Commands

```sh
lua5.1 tools/check.lua                                  # after every change
lua5.1 tests/run.lua --files=net/price_floor_test       # one test file, without .lua
lua5.1 tests/run.lua "map pins"                         # tests with this text in their name
lua5.1 tools/tests-for.lua --run Soulcab/Net/Beacons.lua  # the tests that cover a file
lua5.1 tools/layout-check.lua --screen home             # one screen, a few minutes
python3 scrub-check.py . --patterns scrub-patterns.public.txt   # must say 0 hits
PR_LABELS=fewer-safety-tests bash tools/pr-checks.sh .  # the gate before a push to pull request 83
python3 tools/local-ci.py check                         # everything; hours, see docs/LOCAL-CI.md
```

- `AGENTS.md` says not to run the whole check unless the maintainer asks. Moose has asked for it on `claude/local-ci`, and `claude/soulcab` has had its own (step 1). Rerun only what your change touches.
- The whole suite takes 8 to 12 hours of processor time, divided by `--jobs`. Run it in something that outlives your session, with the output in a file.
- `check` tests committed work only. It also stops at commits by anyone but Moose or Claude. **That includes yours.** Read what the branch changes, then add `--trust`.

## 7. What you can't do from a Linux machine

- Play-test: the real game runs on Moose's PC, and the simulated one doesn't prove everything (`tests/README.md`).
- The Helper's checks: `ci.ps1` in `soulcab-helper` needs Windows.
- The CurseForge website and anything else behind Moose's sign-ins.

Prepare these as far as you can, and leave Moose a short list.

## 8. Handing back

Push after every fix, so that nothing exists only on your machine. When you stop, add an entry here, newest first, and commit it with your work. Whoever comes next, Claude too, reads this before writing to a branch.

An entry says: date and time with time zone, who, branch and last commit, what is done, what the checks said (with the commit they ran on), what is half done, and what waits for Moose.

### Log

- **1 January 2027, 3:15 PM (New York), Claude.** `release/1.1.0`: version and release texts. It holds what `main` had after pull request 95. Moose wants to finish the play-test later. Waiting for Moose: the play-test, and the yes to merge, tag and upload.
- **1 January 2027, 12:30 PM (New York), Claude.** Pull requests 82, 83, 84, 88, 89 and 90 are merged and the repository has its new name. Pull request 95 changes the links in the addon, its languages, the docs, the release texts and the tests. The lowest fare goes first now, and a favourite has no advantage; the older tests follow that rule. Waiting for Moose: the play-test of 1.0.1, the first real character in the Helper, and when the next version comes out.
- **1 January 2027, 11 AM (New York), builder.** `codex/pr-27-eats-tab`: PR #93 now has a separate History view for Eats records and earnings. Live-order screens keep the history panel out of the courier layout. Records remain limited to time, counterpart, item counts, fee and rating; the book test confirms no location or order ID. The two fee-limit notes read “Soulcab can't see tips.” The separate History control is localized. Focused Eats, history, record, locale and fit tests pass (61/0); the Eats screen layout passes at all nine configured sizes. `check.lua` and public scrub pass. After the click-ratchet fix, the focused history test passed (1/0); `check.lua` passed (220 files, 0 failures, 46 warnings) and public scrub found 0 hits. Light gate at `0e3846122` after that fix: `pr-checks: mode=light check=ok suite=quick-FAIL transcript=- layout=- languages=- scrub=0/- => FAIL in 15m55s`. Its quick shard timed out on an unrelated surface test (`features: a new folder is all a new feature needs; each mistake in one is named`) and independently reproduced the existing `tests/v3_slots_eats/leaves_test.lua:119` control-count failure; neither file is changed by this branch. Full suite and real-game use/restart remain unproven; new words are listed for Moose in draft PR #93.
- **1 January 2027, New York, Codex.** On `codex/pr-27-eats-tab`, draft PR [93](https://github.com/gnummers/wuber/pull/93) is plan-only: the Eats tab/card already exist, while saved order history and earnings do not. On `codex/pr-25-sound-packs`, draft PR [94](https://github.com/gnummers/wuber/pull/94) is plan-only: Game sounds remain the default; no audio generator or contributor code was run. Both need Moose's approval for the behavior and player-facing words before implementation. PR [92](https://github.com/gnummers/wuber/pull/92) for optional Riding SOS remains open; its focused tests, check.lua, layout and light gate passed. Issues 64, 61, 49 and 63 already have current coverage and pass; issue 56's whole-zone arrival scenario passed on current code. Issue 60 could not be reproduced in the fake game; secret-text, channel-leave and restricted-call tests pass, but real battleground taint is unproven. Issue 67 cannot be recovered after a client crash before SavedVariables are written; the existing crash test confirms an older saved count resumes. PRs 22 and 23 pass the hard-rule review, recommended yes, pending behavior and wording approval. The PR27 plan gate passed: `pr-checks: mode=light check=ok suite=quick transcript=- layout=- languages=- scrub=0/- => PASS in 2m27s`. PR25 plan gate passed: `pr-checks: mode=light check=ok suite=quick transcript=- layout=- languages=- scrub=0/- => PASS in 2m47s`. No full suite or real-game check was run.
- **1 January 2027, 10:42 AM (New York), builder.** `codex/pr-25-sound-packs`: PR #94 adapts the three packs from copied PR #25 by kosmall, adds the Game default, keeps the current mute and sound controls authoritative, and adds focused sound, locale and fit tests. Source generators and licence notes were read; no generator was run. `lua5.1 tools/check.lua`, the 30 focused tests and the light PR gate passed; public scrub found 0 hits. Full suite, native-speaker review and real-game playback remain unproven. A full game restart is required for the new sound files.
- **1 January 2027, 1:12 PM (New York), builder.** `codex/pr-22-crew-stations` at implementation commit `a69b1f367` carries kalvenschraut’s copied map-station work onto Soulcab main. Captains can opt in with `/soulcab stations map on`; off clears the saved places. The map pins use D36, which is free on main; the test sends the beacon to a 2.9.5 reader and confirms it still parses the ordinary row without errors. Clicking a station only opens a whisper draft; focused tests assert no automatic whisper or summon. Five direct feature tests and 154 affected tests passed; world-map layout passed (9 runs, 77 shots, 0 problems), `check.lua` passed (218 modules, 0 failures, 46 warnings), scrub found 0 hits. Gate on `a69b1f367`: `pr-checks: mode=light check=ok suite=quick transcript=- layout=- languages=- scrub=0/- => PASS in 12m44s`. Full suite and real-game station pins remain unproven; P6 in `docs/TESTING-TODO.md` gives the steps. Player words are listed for approval in draft PR #96.
- **1 January 2027, 2:57 PM (New York), UnityEventPro.** `codex/pr-23-sleeping-bag-tours`, PR #23 by kalvenschraut: adapted the manual tour note and commands to the current Queue, DriverList and Soulcab command modules; it uses existing driver-note field D 23 and makes no automatic chats, invites, summons or payments. Main merge is complete. The light gate passed 621 selected tests and public scrub found 0 hits. After recording this entry, `pr-checks: mode=light check=ok suite=quick transcript=- layout=- languages=- scrub=0/- => PASS in 2m55s`. Draft PR #23 is next. The full suite and real-game tour flow remain unproven; P8 lists the game checks.
- **1 January 2027 (New York), UnityEventPro.** `codex/pr-23-sleeping-bag-tours`, feature commit `7ef7027fb`, is based on `main` for copied PR #23 by kalvenschraut. Adapted to existing Queue, DriverList and Commands modules; no new network field and no automatic chat, invites, summons or payments. Proof tests failed before implementation and pass now (67 affected tests passed); `check.lua` reports 218 files/modules and 0 failures; scrub reports 0 hits. Light gate: `pr-checks: mode=light check=ok suite=quick transcript=- layout=- languages=- scrub=0/- => PASS in 5m25s`. Draft PR #97 is pending. P8 in `docs/TESTING-TODO.md` records the real-game check; existing modules need only `/reload`.
- **31 December 2026, 11 PM (New York), Claude.** Docs only: `docs/TESTING-TODO.md` is new and holds every open test. `AGENTS.md` speaks of Soulcab now and has a part for Codex, and sections 2, 4 and 5 here are brought up to date. No full check was run for it. Waiting for Moose: the play-test, the first real character in the Helper, and the yes to merge.
- **31 December 2026, 10:20 PM (New York), Claude.** The website is live at soulcab.online, and Moose asked that every deploy goes there. Only this file changed on `claude/soulcab`. No tests were run for it.
- **31 December 2026, 9:30 PM (New York), Claude.** `claude/soulcab` is 1.0.1 now: the review's fixes, with `docs/release-notes-1.0.1.md`. The release thread builds it for Moose's play-test. Uploading it needs Moose's yes. The CurseForge page text names the new website, soulcab.online; paste it only once that site answers.
- **31 December 2026, 9:25 PM (New York), Claude.** `claude/soulcab`: a code review found five bugs in the addon, mostly with free rides; all are fixed with tests (`tests/net/free_ride_test.lua`). "Send feedback" is hidden until a Helper sets `WuberHelperData.soulcabFeedback = true`. `claude/local-ci` is merged up to `c8723f62`. The 1.0.0 file on CurseForge was built before this, so these fixes need a 1.0.1. 452 test files that cover the changes pass; the whole suite was not run again.
- **31 December 2026, evening (New York), Claude.** `claude/soulcab`: the full test run and the screen check are done, `claude/soulcab-release` is merged and the release texts are corrected. Next: the CurseForge thread rebuilds the package. Half done: `claude/local-ci` has two commits that aren't merged here yet. Waiting for Moose: the play-test, and the yes to merge.
- **31 December 2026, Claude.** `claude/soulcab` at `61af3b1e`. Everything is pushed. State as in sections 4 and 5.
