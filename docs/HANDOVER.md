# Handover: carrying on with Soulcab

For the coding agent (Codex, or any other) that takes over when Claude stops, for example at a usage limit. It stands on its own: Claude's chats and shared files can't be read from outside, so what you need is here or on GitHub. "Moose" is the maintainer.

**State written 31 December 2026**, with `claude/soulcab` at `61af3b1e`. It gets old quickly. The branches and pull requests are the truth; section 3 says how to refresh it.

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
| Other authors | Messages to them wait until Soulcab is public on CurseForge. Then Moose reads the drafts again before anything is sent |
| Copied issues and pull requests | They stay as they are for now. Many of the pull requests have conflicts |

## 3. Before your first commit

```sh
git clone https://github.com/gnummers/wuber && cd wuber     # or, in a clone you have: git fetch --all --prune
git switch claude/soulcab && git pull --ff-only
git log -8 --format='%h %ci %an %s'
gh pr view 83 -R gnummers/wuber --comments
gh pr view 82 -R gnummers/wuber --comments
gh pr view 6 -R gnummers/wuber-helper --comments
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
| `claude/soulcab` | [83](https://github.com/gnummers/wuber/pull/83) | The addon, 1.0.0 | Built and play-tested once by Moose with good results. The adverts, fares and chat reading came after that and have only run in the simulated game |
| `claude/local-ci` | [82](https://github.com/gnummers/wuber/pull/82) | The local checks | Reviewed twice and fixed. A full check was running on Moose's PC at `2b7836bd`; a last review waits for it |
| `claude/soulcab-release` | none | CurseForge page text and 10 screenshots | Two commits that `claude/soulcab` doesn't have |
| `claude/soulcab-site` | none | [soulcab.muthur.us.in](https://soulcab.muthur.us.in/) | Live. Changes on release day |
| `claude/local-ci` in `wuber-helper` | [6](https://github.com/gnummers/wuber-helper/pull/6) | The Helper's local checks | Reviewed, ready for Moose to merge |

The CurseForge project exists (id 1923603), is hidden, holds the 10 screenshots, and has no file yet. Project 1813140 is the original author's; never upload to it.

## 5. What to do next, in order

### Step 1. Finish the test run on `claude/soulcab`

The full run (3,086 test files) was about two thirds through, on commit `615a59ed`. These were still failing. All come from dropping the 1g floor, and none is known to be a bug in the addon:

| Test file | Why | Likely fix |
| --- | --- | --- |
| `oldaddon/provider_standin_test` | Wants the old lowest fare of 50s | Change the expectation to the new rule |
| `winners/net_update_test` | Its last test sets up drivers at 50s | Probably a stale setup. Find out before you change it |
| `v3_shell/log_words_test` | The log reason `no-fare` is new | Make `log_reasons_test` reach it, then `lua5.1 tests/v3_shell/log_words.lua take <file>` |
| `lessons/lang_a_languages_pass_test` | The German home screen has 82 words, the budget is 70, because drivers under 1g are listed now | An entry in `tests/layout/allow.lua` with the reason |

Then run the files the first run didn't reach, or simply the whole check (section 6), and `lua5.1 tools/layout-check.lua --languages-only`.

### Step 2. Bring the branches together

1. Merge `claude/local-ci` into `claude/soulcab` (`2ac344d2` and `a4cac061` are missing there). A trial merge had one conflict, in `docs/RELEASING.md`: keep the new text, but leave out that this addon still needs its own CurseForge id, because Soulcab has one. Look over `tools/upload-hosts.py` too; both sides changed it.
2. Merge `claude/soulcab-release` into `claude/soulcab` (the screenshots and the corrected install steps). A trial merge had one conflict, in `docs/release-notes-1.0.0.md`: keep the newer text of `claude/soulcab`, with the install steps of the other side.
3. Correct the release texts. `docs/curseforge-page.md` still says that adverts start with `[Wuber]`, and it doesn't mention the fares or the chat adverts. `release/CHANGELOG-1.0.0.md` lacks what `docs/release-notes-1.0.0.md` says under "One big pool of drivers". Rebuild the page with `python3 brand/soulcab/make_page_html.py`.
4. Update the text of pull request 83: its test and "not proven" parts are older than the adverts and fares work.

### Step 3. Get the pull requests merged

Ask Moose, with the check results: 82 first, then 83. Pull request 6 in `wuber-helper` stands alone. Uploads run the scripts of `main` as it is on GitHub, so Soulcab can't be released before 83 is merged.

### Step 4. Release 1.0.0

1. Build the package as `docs/RELEASING.md` says and give it to Moose for a short play-test of what is new: adverts, fares under 1g, "Heard in chat", and a ride each way with someone on Wuber 4.2.0. For the first start Wuber stays switched on, or Soulcab can't copy its data.
2. After Moose's yes, upload it to CurseForge project 1923603. The page text and "submit for review" are done on the CurseForge website, by Moose or with Moose's browser.
3. When the page is public: follow "When Soulcab is released" and "Deploying" in `soulcab-site/README.md` (branch `claude/soulcab-site`). Deploying needs Moose's yes and server access that isn't described here.
4. Tell Moose that the messages to the other authors can be looked at again. The drafts aren't in this repository; ask for them.

### Later, after 1.0.0

- Join Wyft's channels too. Warmo has a GPL-3.0 example; credit it. Leave field 36 of the driver message alone.
- Read chat adverts for Mage portals, and adverts in other languages.
- Bugs that hurt rides, by their upstream numbers (the copies in [our issues](https://github.com/gnummers/wuber/issues) link to them): 1325 closed drivers still get requests, 1328 a crash loses the summon count and earnings, 1317 errors in battlegrounds, 1318 no Soul Shards doesn't pause the service, 1290 repeated payment requests, 1310 whole-zone rides never arrive, 1320 booking without enough gold.
- Community pull requests worth a review, by upstream number: 1353, 1352, 1350, 1331, 1342, 1369. Keep their authors on the commits.
- Interface 16002 for game patch 1.60.2.
- The Helper on our own domain and Cloudflare account, with its own release.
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

- `AGENTS.md` says not to run the whole check unless the maintainer asks. Moose has asked for it on `claude/local-ci`, and step 1 needs one on `claude/soulcab`. After that, rerun only what failed.
- The whole suite takes 8 to 12 hours of processor time, divided by `--jobs`. Run it in something that outlives your session, with the output in a file.
- `check` tests committed work only. Once `2ac344d2` is merged in, it also stops at commits by anyone but Moose or Claude. **That includes yours.** Read what the branch changes, then add `--trust`.

## 7. What you can't do from a Linux machine

- Play-test: the real game runs on Moose's PC, and the simulated one doesn't prove everything (`tests/README.md`).
- The Helper's checks: `ci.ps1` in `wuber-helper` needs Windows.
- The CurseForge website and anything else behind Moose's sign-ins.

Prepare these as far as you can, and leave Moose a short list.

## 8. Handing back

Push after every fix, so that nothing exists only on your machine. When you stop, add an entry here, newest first, and commit it with your work. Whoever comes next, Claude too, reads this before writing to a branch.

An entry says: date and time with time zone, who, branch and last commit, what is done, what the checks said (with the commit they ran on), what is half done, and what waits for Moose.

### Log

- **31 December 2026, Claude.** `claude/soulcab` at `61af3b1e`. Everything is pushed. State as in sections 4 and 5.
