# The checks and the publishing, run on your own PC

There are no GitHub Actions in this repository. Everything they did is one script, `tools/local-ci.py`. It needs Python 3.8+, git (on Windows: Git for Windows, which brings Git Bash) and Lua 5.1; publishing also needs `gh`, signed in. `python tools/local-ci.py doctor` says what is missing. Where older texts say "the hosted checks" or `all-checks`, they mean this script's `check`.

    python tools/local-ci.py check                  before a merge: everything this branch needs
    python tools/local-ci.py check --only quick     a first look, two or three minutes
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

## Somebody else's code

`check` runs the scripts and tests of the commit it checks **as you**. GitHub's runners were thrown away after each run; your PC is not. That code could read every file you can read, `.wuber-ci.env` and your `gh` login too. So `check` refuses a pull request from another repository until you have read its changes and add `--trust`. It does the same for a branch with commits of anybody but you or Claude. That goes by the author names in the commits, which anybody can write: it reminds you, it does not protect you. When `gh` gives no answer, a commit that is on no branch of your own repository needs `--trust` too. Read what the branch changes, above all in `tools/` and `tests/`. The tokens are not handed to the checks, but that alone does not keep them safe.

## How `check` works

It checks **committed** work only, in a clean worktree in the temp folder, so you can go on editing. For a branch it tests the merge into the base (`origin/main`, or the long branch it grew from), and leaves out what the change can not touch: `tools/ci-scope.py` and `tools/text-scope.sh` decide, as before. For a commit that is already on the base, and with `--event push`, everything runs. The heavy jobs start only after `quick` passed.

The worktree and the tests' temporary files go to a folder of their own in the system's temp folder, which is deleted at the end. When that drive is nearly full, set `WUBER_CI_TEMP` to a folder on another one, in the environment or as a line in `~/.wuber-ci.env`. No folder in that path may start with a, b, f, n, r, t, v in lower case or with a digit, because `tar` in Git Bash misreads those; the script says so. `doctor` says which folder is used and how much room it has. The logs stay in your clone, so a clone on the other drive moves those too.

The logs are in `tests/out/local-ci/<commit>/`, with all failing tests in `failed-tests.txt`. The whole check took 3 hours and 50 minutes on a Windows PC with 10 jobs at once. The tests run on UTC, whatever the time zone of your PC.

The website is built and its links are checked when the change touches what it is made of.

The title, text and scope of the pull request are checked when `gh` finds an open one for the commit or its branch. A release branch, and a commit whose branch is not known, get every check.

`--status` puts the result on the commit on GitHub as the status `all-checks`. `tools/release.sh` runs `check` that way and waits for it. It is refused when the pull request can not be found, and a run of only some jobs never sets it to green.

## Every night

Nothing runs by itself. On Windows, to run it every night at 1:41 (PowerShell, in the repository):

    schtasks /Create /SC DAILY /ST 01:41 /TN "local-ci nightly" /TR "cmd /c cd /d $PWD && python tools\local-ci.py nightly > tests\out\local-ci-nightly.txt 2>&1"

A commit that already passed everything is left alone.

## Publishing

`release` and `discord-fix` are dry runs until you add `--yes`. Publish the GitHub release first; `release` then uploads its zip to the addon sites, posts it to Discord, updates the Discord info posts and publishes the website. `--only hosts,discord,info,site` and `--hosts curseforge,wago,wowi` choose parts. They run the scripts of `main` as it is on GitHub, whatever you have checked out. When one part fails the others still go out; run the same command again and only what is missing is sent (this clone remembers it). A part that was sent but got no answer is left out too: look there first, and send it with `--again` and `--only` or `--hosts` when it is not there.

Tokens come from the environment or from `.wuber-ci.env` in your home folder, one `NAME=value` a line. Never put that file in the repository. A part without its token is skipped.

| Name | For |
|---|---|
| `CF_API_KEY`, `WAGO_API_TOKEN`, `WOWI_API_TOKEN` | the addon sites |
| `CURSE_PROJECT_ID`, `WAGO_PROJECT_ID`, `WOWI_ADDON_ID` | the project ids, when the TOC does not name them |
| `DISCORD_RELEASES_WEBHOOK`, `DISCORD_BOT_TOKEN` | the release post and the info posts |
| `RELEASE_JSON=on` | also attach `release.json` for WowUp |

CurseForge project 1813140 is the original author's; the script refuses to upload to it.

`site --publish` builds `main` as it is on GitHub, never your checkout, and adds a commit to the branch `gh-pages`. A `CNAME` file there (your own domain) is kept. Set it up once: Settings, Pages, Source "Deploy from a branch", branch `gh-pages`. The download counts on the site are as of the last build, because nothing rebuilds it every six hours any more.
