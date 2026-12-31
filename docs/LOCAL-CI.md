# The checks and the publishing, run on your own PC

There are no GitHub Actions in this repository. Everything they did is one script, `tools/local-ci.py`. It needs Python 3.8+, git (on Windows: Git for Windows, which brings Git Bash) and Lua 5.1; publishing also needs `gh`, signed in. `python tools/local-ci.py doctor` says what is missing. Where older texts say "the hosted checks" or `all-checks`, they mean this script's `check`.

    python tools/local-ci.py check                  before a merge: everything this branch needs
    python tools/local-ci.py check --only quick     a first look, under a minute
    python tools/local-ci.py check --list           what would run
    python tools/local-ci.py check --only suite-7   one job again, after a failure
    python tools/local-ci.py site                   build and check the website into _site/
    python tools/local-ci.py release v1.2.3         show what a release would send (--yes sends it)

From PowerShell the commands are the same. `--jobs N` sets how many processes run at once (default: all processor threads but two, or two while the game runs); they run below normal priority.

## What replaced what

| Old workflow | Now |
|---|---|
| `ci.yml`, `checks-heavy.yml` | `check`. The same steps, the same 72 test shards, the same windows, sizes and languages |
| `nightly-long-branch.yml`, the nightly run of `ci.yml` | `nightly` |
| the "record" run by hand | `record-map` |
| `pages.yml` | `site`, and `site --publish` |
| `addon-hosts.yml`, `discord-release.yml`, `discord-info.yml` | `release <tag>` |
| `discord-release-fix.yml` | `discord-fix <tag>` |
| the split over two pools of runners (`tools/ci-overflow/`) | gone: there is one PC |

## How `check` works

It checks **committed** work only, in a clean worktree in the temp folder, so you can go on editing. For a branch it tests the merge into the base (`origin/main`, or the long branch it grew from), and leaves out what the change can not touch: `tools/ci-scope.py` and `tools/text-scope.sh` decide, as before. For a commit that is already on the base, and with `--event push`, everything runs. The heavy jobs start only after `quick` passed.

The logs are in `tests/out/local-ci/<commit>/`, with all failing tests in `failed-tests.txt`. The whole suite is 8 to 12 hours of processor time, so it takes roughly that divided by `--jobs` (about 70 minutes with 10), and the layout and language jobs come on top.

The title and text of the pull request are checked when `gh` finds an open one for the branch.

`--status` puts the result on the commit on GitHub as the status `all-checks`. `tools/release.sh` runs `check` that way and waits for it. A run of only some jobs never sets it to green.

## Every night

Nothing runs by itself. On Windows, to run it every night at 1:41 (PowerShell, in the repository):

    schtasks /Create /SC DAILY /ST 01:41 /TN "local-ci nightly" /TR "cmd /c cd /d $PWD && python tools\local-ci.py nightly > tests\out\local-ci-nightly.txt 2>&1"

A commit that already passed everything is left alone.

## Publishing

`release` and `discord-fix` are dry runs until you add `--yes`. Publish the GitHub release first; `release` then uploads its zip to the addon sites, posts it to Discord, updates the Discord info posts and publishes the website. `--only hosts,discord,info,site` and `--hosts curseforge,wago,wowi` choose parts. Do not run a part twice with `--yes`: that uploads or posts again.

Tokens come from the environment or from `.wuber-ci.env` in your home folder, one `NAME=value` a line. Never put that file in the repository. A part without its token is skipped.

| Name | For |
|---|---|
| `CF_API_KEY`, `WAGO_API_TOKEN`, `WOWI_API_TOKEN` | the addon sites |
| `CURSE_PROJECT_ID`, `WAGO_PROJECT_ID`, `WOWI_ADDON_ID` | the project ids, when the TOC does not name them |
| `DISCORD_RELEASES_WEBHOOK`, `DISCORD_BOT_TOKEN` | the release post and the info posts |
| `RELEASE_JSON=on` | also attach `release.json` for WowUp |

CurseForge project 1813140 is the original author's; the script refuses to upload to it.

`site --publish` adds a commit to the branch `gh-pages`. Set it up once: Settings, Pages, Source "Deploy from a branch", branch `gh-pages`. The download counts on the site are as of the last build, because nothing rebuilds it every six hours any more.
