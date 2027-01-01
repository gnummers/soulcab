#!/usr/bin/env python3
"""tools/local-ci.py: the project's CI, run on your own PC. It replaces the GitHub Actions workflows (docs/LOCAL-CI.md).

  python tools/local-ci.py doctor                     is everything it needs installed?
  python tools/local-ci.py check [options]            the checks of a pull request (or of main): quick, changed, suite, layout, languages
  python tools/local-ci.py nightly                    the whole of "check" on main and on every long branch, with a new test map
  python tools/local-ci.py record-map                 only the test map (tools/affected/README.md)
  python tools/local-ci.py site [--publish]           build and check the website from your checkout; --publish builds origin's main
                                                      instead and pushes that to the gh-pages branch
  python tools/local-ci.py release <tag> [--yes]      after a GitHub release: addon sites, Discord post, Discord info posts, website
  python tools/local-ci.py discord-fix <tag> [--yes]  edit a Discord release post that went out wrong, in place

"release", "discord-fix" send nothing without --yes: they show what they would do. They and --publish run main's own scripts, never
those of your checkout. A part that "release" already sent, or that got no answer, is not sent again (--again sends it anyway).

SOMEBODY ELSE'S CODE: "check" runs the scripts and tests of the commit it checks AS YOU. They could read every file you can read, your
tokens and your gh login too. A pull request from another repository, and a branch with commits of anybody but you or Claude, is
refused until you have read it and say --trust. (The names of the authors are what the commits say: a reminder, not a proof.)

check:
  --commit REV      the commit to check (default HEAD). Only committed work is checked, in a clean worktree of its own, so you can go
                    on working; uncommitted changes are named and left out.
  --base REF        what it will be merged into (default origin/main, or the long branch it grew from: tools/branch-base.sh)
  --event WHICH     pull_request: test the merge of the commit into the base, and only what the change needs (the default for a
                    commit that is not on the base yet); push: test the commit as it is, everything (the default for one that is)
  --only A,B        only these jobs or groups (see --list), for example --only quick or --only suite-7,layout
  --jobs N          how many processes at once (default: all processor threads but two; two while the game runs)
  --list            print the jobs that would run and stop
  --status          also put the result on the commit on GitHub, as the status "all-checks" (needs gh; tools/release.sh uses it).
                    It needs the commit's open pull request, or a commit that is on the base already
  --remote NAME     the remote to compare with and report to (default origin)
  --trust           check what somebody else wrote: you have read its changes
  --stop-file FILE  stop, and end all it started, as soon as this file is there (tools/release.sh)
  --no-fetch        do not ask origin for the newest base first
  --keep            leave the worktree in place afterwards

Logs: tests/out/local-ci/<commit>/<job>.txt. Tokens for site, release and discord-fix: environment variables, or KEY=VALUE lines in
~/.wuber-ci.env (never in the repository). They are not handed to the checks, but see SOMEBODY ELSE'S CODE. Standard library only. Exit 0: all passed. 1: something failed. 2: could not run.
"""
import argparse
import contextlib
import datetime
import http.client
import io
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WINDOWS = os.name == "nt"
PY = sys.executable or "python"
REMOTE = "origin"  # --remote
LOW_GB = 5  # below this much free space the checks say so
STATUS = "all-checks"  # the name tools/release.sh waits for
SHARDS = 72
RECORD_SHARDS = 48
V3_BASE = "claude/300-base"
WINDOWS_AND_SIZES = [("2662x2089", "1", "0.6"), ("2662x2089", "1.5", "0.75"), ("2662x2089", "2.2", "named"),
                     ("1920x1080", "1", "drive"), ("1920x1080", "1.5", "0.85"), ("1920x1080", "2.2", "1"),
                     ("3840x2160", "1", "1.15"), ("3840x2160", "1.5", "1.3"), ("3840x2160", "2.2", "1.6")]
PR_WINDOWS = {("1920x1080", "1"), ("2662x2089", "1.5")}  # an ordinary pull request checks these two; the size sweep runs in full
LANGUAGES = [("a", "deDE"), ("b", "ruRU"), ("c", "zhCN"), ("d", "frFR,esES,esMX"), ("e", "ptBR,koKR,zhTW")]
EVERY_SCREEN = {"deDE", "ruRU", "zhCN"}
TOKENS = ("CF_API_KEY", "WAGO_API_TOKEN", "WOWI_API_TOKEN", "DISCORD_RELEASES_WEBHOOK", "DISCORD_BOT_TOKEN", "WEBHOOK",
          "GH_TOKEN", "GITHUB_TOKEN", "OVERFLOW_DISPATCH_TOKEN")
SETTINGS = ("WUBER_CI_TEMP", "CURSE_PROJECT_ID", "WAGO_PROJECT_ID", "WOWI_ADDON_ID", "RELEASE_JSON")
# the original author's listing: a fork never uploads to it
NOT_OURS = {("curseforge", "1813140")}


class Stop(Exception):
    """Said to the user as one line; exit 2."""


def say(text=""):
    print(text, flush=True)


# ---------- programs ----------
def bash_path():
    """Git Bash on Windows, never WSL's bash (it cannot see the Windows Lua)."""
    if not WINDOWS:
        return shutil.which("bash")
    git = shutil.which("git")
    near = []
    if git:
        # git says where it lives (<Git>/mingw64/libexec/git-core), also behind the shim of a package manager
        said = subprocess.run([git, "--exec-path"], capture_output=True, text=True).stdout.strip()
        for start in (said, git):
            folder = os.path.dirname(start)
            while folder and folder != os.path.dirname(folder):
                near.append(os.path.join(folder, "bin", "bash.exe"))
                folder = os.path.dirname(folder)
    for base in (os.environ.get("ProgramFiles"), os.environ.get("LOCALAPPDATA") and os.path.join(os.environ["LOCALAPPDATA"], "Programs")):
        if base:
            near.append(os.path.join(base, "Git", "bin", "bash.exe"))
    # (<Git>/bin/bash.exe has <Git>/usr/bin/bash.exe beside it; a bin/bash.exe of something else has not)
    return next((p for p in near if os.path.isfile(p) and
                 os.path.isfile(os.path.join(os.path.dirname(os.path.dirname(p)), "usr", "bin", "bash.exe"))), None)


def lua_path():
    return shutil.which(os.environ.get("WUBER_LUA") or "lua5.1")


def slashes(path):
    return path.replace("\\", "/") if path else path


def git(*args, cwd=ROOT, check=True):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and r.returncode:
        raise Stop("git %s failed: %s" % (" ".join(args[:3]), (r.stderr or r.stdout).strip()))
    return r.stdout.strip() if r.returncode == 0 else None


def repo_name(url=None):
    """owner/name of the remote; never gh's own guess, which for a fork is the repository it was forked from."""
    url = url or git("remote", "get-url", REMOTE)
    m = re.match(r"https?://(?:[^@/]+@)?(?:www\.)?github\.com/([^/]+/[^/]+?)(?:\.git)?/?$", url)
    if m:
        return m.group(1)
    m = re.match(r"(?:ssh://)?(?:[^@/]+@)?([^/:@]+)(?::\d+/|[:/])([^/:]+/[^/:]+?)(?:\.git)?/?$", url)
    if m and ssh_host(m.group(1)) in ("github.com", "ssh.github.com"):
        return m.group(2)
    raise Stop("%s (%s) is not a GitHub repository" % (REMOTE, url))


def ssh_host(name):
    """The real host behind a name of ~/.ssh/config ("Host github-work")."""
    if name in ("github.com", "ssh.github.com") or name.startswith("-") or not shutil.which("ssh"):
        return name
    said = subprocess.run(["ssh", "-G", name], capture_output=True, text=True).stdout
    m = re.search(r"^hostname (\S+)", said, re.M)
    return m.group(1).lower() if m else name


def gh(*args, check=True):
    exe = shutil.which("gh")
    if not exe:
        if check:
            raise Stop("this needs the GitHub command line tool, gh (https://cli.github.com), signed in with: gh auth login")
        return None
    r = subprocess.run([exe, *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode and check:
        raise Stop("gh %s failed: %s" % (" ".join(args[:2]), (r.stderr or r.stdout).strip()))
    return r.stdout if r.returncode == 0 else None


def use_temp(folder):
    """WUBER_CI_TEMP: the worktrees and every temporary file of the tests go there (another drive, when the first one is full)."""
    if folder:
        folder = os.path.abspath(os.path.expanduser(folder))
        if WINDOWS and re.search(r"\\[abfnrtv0-9]", folder):
            raise Stop("WUBER_CI_TEMP: no folder in %s may start with a, b, f, n, r, t, v in lower case or with a digit: Git Bash's tar "
                       "reads a backslash and that letter as a special character, and tests fail" % folder)
        os.makedirs(folder, exist_ok=True)
        for name in ("TMPDIR", "TEMP", "TMP"):
            os.environ[name] = folder
        tempfile.tempdir = None  # (asked again, now with these)


def free_gb():
    return shutil.disk_usage(tempfile.gettempdir()).free / 1e9


def doctor():
    def lua_ok():
        lua = lua_path()
        if not lua:
            return False, "missing: put lua5.1 on the PATH or set WUBER_LUA (AGENTS.md, \"Set up on Windows\")"
        said = subprocess.run([lua, "-e", "io.write(_VERSION, jit and ' LuaJIT' or '')"], capture_output=True, text=True).stdout
        return said == "Lua 5.1", "%s (%s)" % (lua, said)

    good = True
    rows = [("Python", (sys.version_info >= (3, 8), sys.version.split()[0])),
            ("git", (bool(shutil.which("git")), shutil.which("git") or "missing: https://git-scm.com")),
            ("bash", (bool(bash_path()), bash_path() or "missing: Git Bash comes with Git for Windows")),
            ("Lua 5.1", lua_ok())]
    for name, (ok, text) in rows:
        good = good and ok
        say("%-8s %s: %s" % ("ok" if ok else "MISSING", name, text))
    say("%-8s gh: %s" % ("ok" if shutil.which("gh") else "optional", shutil.which("gh") or "only for --status, --publish and release"))
    say("%-8s temporary files: %s, %.0f GB free (WUBER_CI_TEMP sets another folder)" % ("ok" if free_gb() > LOW_GB else "LOW", tempfile.gettempdir(), free_gb()))
    return 0 if good else 1


# ---------- jobs ----------
class Step:
    def __init__(self, name, argv, env=None, optional=False):
        self.name, self.argv, self.env, self.optional = name, [str(a) for a in argv], env or {}, optional


class Job:
    def __init__(self, name, steps, cores=1, minutes=60, group=None):
        self.name, self.steps, self.cores, self.minutes, self.group = name, steps, cores, minutes, group or name
        self.code, self.seconds, self.log = None, 0, None


class Plan:
    """What is checked: the event, the tested tree and the facts about the pull request."""

    def __init__(self, event, tree, base="", head="", facts=None):
        self.event, self.tree, self.base, self.head, self.facts = event, tree, base, head, facts or {}
        self.release = head.startswith("release/")
        # an ordinary pull request; a commit whose branch nobody knows could be a release, so it gets everything
        self.diet = event == "pull_request" and bool(head) and not self.release

    @property
    def merge(self):
        return self.event == "pull_request"


def quick_job(plan, lua):
    py = lambda *a: [PY, *a]
    steps = []
    if plan.merge and plan.base == V3_BASE:
        # the base's own copy judges, so a branch can not let itself through
        steps.append(Step("May this version 3 branch change these files?",
                          py(base_copy(plan, "tools/v3/owners.py"), "check", "--hosted"),
                          {"HEAD_REF": plan.head, "BASE_REF": plan.base}))
    steps += [
        Step("Scrub check (no personal data in the tree)", py("scrub-check.py", ".", "--patterns", "scrub-patterns.public.txt")),
        Step("Scrub checker's own tests", py("test_scrub_check.py")),
        Step("Public text of the release files", py("tools/release-text-check.py", "--release")),
        Step("Public text checker's own tests", py("tools/test_release_text_check.py")),
        Step("Discord post and release body builders' own tests", py("tools/test_discord_release_message.py")),
        Step("Discord info post updater's own tests", py("tools/test_discord_info_update.py")),
        Step("Discord release post editor's own tests", py("tools/test_discord_release_edit.py")),
        Step("Addon site uploader's own tests", py("tools/test_upload_hosts.py")),
    ]
    if plan.merge and plan.facts:
        steps.append(Step("Public text of the pull request", py("tools/release-text-check.py", "--pr-env"),
                          {"PR_TITLE": plan.facts["title"], "PR_BODY": plan.facts["body"]}))
    steps += [
        Step("Syntax, globals and bytecode check", [lua, "tools/check.lua"]),
        Step("Gate-line checker's own tests", py("tools/test_pr_gate_check.py")),
        # (a long branch from before this script has not got them)
        *([Step("Local CI's own tests", py("tools/test_local_ci.py"))] if os.path.isfile(os.path.join(plan.tree, "tools", "test_local_ci.py")) else []),
        Step("CI scope's own tests", py("tools/test_ci_scope.py")),
        Step("Safety list check's own tests", py("tools/test_safety_list_check.py")),
        Step("Merge drivers' own tests", py("tests/tools/merge_drivers_test.py")),
    ]
    if V3_BASE in (plan.base, plan.head):
        steps += [Step("Version 3 owners' own tests", py("tests/tools/v3_owners_test.py")),
                  Step("Version 3 joiner's own tests", py("tests/tools/v3_join_test.py"))]
    return Job("quick", steps, minutes=30)


# the steps of changed_job that read the pull request's text or labels
ABOUT_THE_PULL_REQUEST = ("Pull request scope check", "No safety test may go (tests/safety-tests.txt)")


def changed_job(plan, lua, bash, cores):
    base = "%s/%s" % (REMOTE, plan.base)
    labels = {"PR_LABELS": ",".join(plan.facts.get("labels", []))}
    steps = []
    if plan.facts:
        steps.append(Step("Pull request scope check", [PY, "tools/pr-gate-check.py", "--base", base],
                          dict(labels, PR_BODY=plan.facts["body"], PR_ACTOR=plan.facts["actor"], PR_HEAD=plan.head)))
    steps += [
        Step("No safety test may go (tests/safety-tests.txt)",
             [PY, base_copy(plan, "tools/safety-list-check.py"), "--base", "HEAD^1"], labels),
        Step("The /reload proof is whole", [PY, "tools/reload-proof.py", "--hosted"] + (["--release"] if plan.release else [])),
        Step("Quick check of the changed files", [bash, "tools/quick-check.sh", "--no-plain", "--all-gates", "--since", base],
             dict({"QC_JOBS": str(cores), "WUBER_QUICK_PART": "1/1", "WUBER_QUICK_PART_TIMEOUT": "2400"},
                  **({"WUBER_LOGIN_MEM_WARN": "1"} if plan.diet else {}))),
        Step("Test stubs of Wuber's own functions (warning only)", [lua, "tools/stub-report.lua", "--base", base], optional=True),
    ]
    return Job("changed", steps, cores=cores, minutes=180)


SITE_INPUTS = re.compile(r"^(site/|docs/release-notes-|release/CHANGELOG-|tools/(test_)?build[-_]site\.py$|tools/local-ci\.py$|[^/]+/[^/]+\.toc$)")


def site_job(plan):
    """The website builds and every link in it works; left out when an ordinary pull request changes nothing it is made of."""
    if plan.diet:
        changed = git("diff", "--name-only", "--no-renames", "HEAD^1", "HEAD", cwd=plan.tree, check=False)
        if changed is not None and not any(SITE_INPUTS.match(f) for f in changed.splitlines()):
            return None
    return Job("site", [Step("Site builder's own tests", [PY, "tools/test_build_site.py"]),
                        Step("Build and check the website", [PY, "tools/build-site.py", "--out", "_site", "--check"])], minutes=20)


def suite_jobs(plan, bash):
    env = {"WUBER_LOGIN_MEM_WARN": "1", "WUBER_FLOOR_SEEDS": "2", "WUBER_PR_DIET": "1"} if plan.diet else {}
    return [Job("suite-%d" % k, [Step("Tests, shard %d of %d" % (k, SHARDS), [bash, "tools/ci-shard.sh", k, SHARDS], env)],
                minutes=90, group="suite") for k in range(1, SHARDS + 1)]


def layout_jobs(plan, lua):
    jobs = []
    for window, size, sweep in WINDOWS_AND_SIZES:
        own = [] if plan.diet and (window, size) not in PR_WINDOWS else ["--config", "%s@%s" % (window, size)]
        jobs.append(Job("layout-%s-%s" % (window, size), [
            Step("Layout check, window %s at size %s%s, and the size sweep's part %s" % (window, size, "" if own else " (left out)", sweep),
                 [lua, "tools/layout-check.lua", "--no-daylight", "--no-routes", *own, "--sizes", sweep])], minutes=90, group="layout"))
    jobs.append(Job("layout-extra", [Step("Layout check, Daylight pass", [lua, "tools/layout-check.lua", "--daylight-only"]),
                                     Step("Layout check, route walks", [lua, "tools/layout-check.lua", "--routes-only"])],
                    minutes=60, group="layout"))
    return jobs


def language_jobs(plan, lua, cores):
    jobs = []
    n = min(4, cores)
    check = [lua, "tools/layout-check.lua"]
    for name, locales in LANGUAGES:
        only = ["--languages-only", "--locales", locales]
        steps = [Step("Languages %s" % locales, check + only + ["--jobs", n], {"WUBER_NOW_FITS_WARN": "1"} if plan.diet else {}),
                 Step("Languages %s at every window size" % locales,
                      check + ["--sizes", "0.6,0.75,0.85,1,1.15,1.3,1.6"] + only + ["--few-screens", "--jobs", n])]
        if locales in EVERY_SCREEN and not plan.diet:
            steps.append(Step("Languages %s, every screen at both ends" % locales,
                              check + ["--sizes", "0.6,1.6"] + only + ["--jobs", min(2, n)]))
        jobs.append(Job("languages-%s" % name, steps, cores=n, minutes=150, group="languages"))
    return jobs


def record_jobs(bash):
    return [Job("record-%d" % k, [Step("Which tests use what, share %d of %d" % (k, RECORD_SHARDS),
                                       [bash, "tools/affected/build-map.sh", "--shard", "%d/%d" % (k, RECORD_SHARDS)])],
                minutes=180, group="record") for k in range(1, RECORD_SHARDS + 1)]


def base_copy(plan, path):
    """The base's own copy of a check, so that a branch is not judged by one it changed; the branch's when the base has none."""
    text = git("show", "HEAD^1:" + path, cwd=plan.tree, check=False)
    if text is None:
        return path
    out = os.path.join(plan.tree, "tests", "out", "base-copy", os.path.basename(path))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text + "\n")
    return slashes(out)


def scope(plan, env, bash):
    """(heavy, layout, languages, why): which of the heavy groups this change needs. Every doubt answers yes."""
    if not plan.diet:
        return True, True, True, "everything runs (%s)" % (
            "not a pull request" if not plan.merge else "a release branch" if plan.release else "the branch is not known")
    r = subprocess.run([PY, "tools/ci-scope.py", "--event", plan.event, "--head-ref", plan.head], cwd=plan.tree, env=env,
                       capture_output=True, text=True, encoding="utf-8")
    heavy, layout = "heavy=no" not in r.stdout, "layout=no" not in r.stdout
    t = subprocess.run([bash, "tools/text-scope.sh", git("rev-parse", "HEAD^1", cwd=plan.tree)], cwd=plan.tree, env=env,
                       capture_output=True, text=True, encoding="utf-8")
    return heavy, layout, heavy and "languages=skip" not in t.stdout, (r.stdout.splitlines() or ["ci-scope gave no answer: everything runs"])[0]


# ---------- running ----------
def game_runs():
    if not WINDOWS:
        return False
    r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq Wow.exe", "/NH"], capture_output=True, text=True, errors="replace")
    return "wow.exe" in r.stdout.lower()


def default_jobs():
    n = max(1, (os.cpu_count() or 2) - 2)
    return min(2, n) if game_runs() else n


def test_env(plan, lua):
    env = {k: v for k, v in os.environ.items() if k not in TOKENS and not k.startswith(("GITHUB_", "GIT_"))}
    env.update(WUBER_LUA=slashes(lua), PYTHON=slashes(PY), PYTHONUTF8="1", PYTHONIOENCODING="utf-8",
               TZ="UTC0")  # (some tests count in hours of the day, and were only ever run on UTC)
    env.pop("WUBER_LAB_DIR", None)
    if plan.merge:
        # what tools/affected/pick.sh, agree.sh and branch-base.sh read about the pull request
        repo = {"full_name": "local/local"}
        theirs = {"full_name": plan.facts["repo"]} if plan.facts.get("fork") else repo
        event = os.path.join(plan.tree, "tests", "out", "local-ci-event.json")
        os.makedirs(os.path.dirname(event), exist_ok=True)
        with open(event, "w", encoding="utf-8") as fh:
            json.dump({"pull_request": {"base": {"ref": plan.base, "repo": repo}, "head": {"ref": plan.head, "repo": theirs}}}, fh)
        env.update(GITHUB_EVENT_PATH=slashes(event), GITHUB_BASE_REF=plan.base, HEAD_REF=plan.head)
    return env


RUNNING = set()
LOCK = threading.Lock()
STOPPING = threading.Event()


def session_of(leader):
    """Every process of the session `leader` started, also those in a process group of their own (what `timeout` makes)."""
    said = subprocess.run(["ps", "-A", "-o", "pid="], capture_output=True, text=True).stdout if shutil.which("ps") else \
        "\n".join(f for f in os.listdir("/proc") if f.isdigit())
    found = []
    for pid in map(int, said.split()):
        with contextlib.suppress(OSError):
            if os.getsid(pid) == leader:
                found.append(pid)
    return found


def end_tree(proc):
    """The process and all it started; only ever one this script started itself."""
    if WINDOWS:
        if proc.poll() is None:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
        return
    for _ in range(3):  # (one may start another while they are being ended)
        pids = session_of(proc.pid)
        for pid in pids:
            with contextlib.suppress(OSError):
                os.kill(pid, signal.SIGKILL)
        if not pids:
            return
        time.sleep(0.05)


def start(argv, cwd, env, out):
    kw = {"creationflags": subprocess.BELOW_NORMAL_PRIORITY_CLASS | subprocess.CREATE_NEW_PROCESS_GROUP} if WINDOWS else {"start_new_session": True}
    return subprocess.Popen(argv, cwd=cwd, env=env, stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, **kw)


def run_job(job, cwd, env, logs):
    began = time.time()
    job.log = os.path.join(logs, job.name + ".txt")
    deadline = began + job.minutes * 60
    job.code = 0
    with open(job.log, "wb") as out:
        def note(text):
            out.write((text + "\n").encode("utf-8"))
            out.flush()
        for step in job.steps:
            if STOPPING.is_set():
                job.code = 130
                break
            note("== %s\n$ %s" % (step.name, " ".join(step.argv)))
            try:
                with LOCK:
                    if STOPPING.is_set():  # (asked again under the lock: nothing starts after the running ones were counted)
                        job.code = 130
                        break
                    proc = start(step.argv, cwd, dict(env, **step.env), out)
                    RUNNING.add(proc)
            except OSError as e:
                note("could not start: %s" % e)
                job.code = 2
                break
            try:
                code = proc.wait(timeout=max(1, deadline - time.time()))
            except subprocess.TimeoutExpired:
                end_tree(proc)
                proc.wait()
                note("== stopped: over the limit of %d minutes" % job.minutes)
                code = 124
            finally:
                with LOCK:
                    RUNNING.discard(proc)
            note("== exit %d%s" % (code, " (warning only)" if step.optional and code else ""))
            if code and not step.optional:
                job.code = code
                job.failed_step = step.name
                break
    job.seconds = time.time() - began
    return job


def tail(path, lines=20):
    with open(path, encoding="utf-8", errors="replace") as fh:
        return [l.rstrip() for l in fh.read().splitlines() if l.strip()][-lines:]


def run_all(jobs, cwd, env, logs, slots, stop_file=None):
    """Runs the jobs, never more than `slots` processes at once; a job that uses several counts as several."""
    waiting, free, active, done = list(jobs), slots, [], []
    lock = threading.Condition()
    threads = []

    def work(job, cores):
        nonlocal free
        try:
            run_job(job, cwd, env, logs)
        except Exception as e:  # (a full disk, a log that can not be written: a red job, never a lost one)
            job.code = 2
            say("FAIL  %s: %s" % (job.name, e))
        with lock:
            free += cores
            active.remove(job)
            done.append(job)
            if job.code != 130:
                say("%s  %-22s %s  (%d of %d)" % ("ok  " if job.code == 0 else "FAIL", job.name, clock(job.seconds), len(done), len(jobs)))
                if job.code and job.log:
                    for line in tail(job.log):
                        say("      " + line)
            lock.notify_all()

    try:
        with lock:
            while waiting or active:
                for job in list(waiting):
                    cores = min(job.cores, slots)
                    if cores <= free:
                        free -= cores
                        waiting.remove(job)
                        active.append(job)
                        threads.append(threading.Thread(target=work, args=(job, cores), daemon=True))
                        threads[-1].start()
                lock.wait(0.5)
                if stop_file and os.path.exists(stop_file):
                    raise KeyboardInterrupt
    except KeyboardInterrupt:
        with LOCK:
            STOPPING.set()
            running = list(RUNNING)
        for proc in running:
            end_tree(proc)
        # until every log is closed: Windows deletes no folder with an open file in it
        until = time.time() + 20
        for t in threads:
            t.join(max(0, until - time.time()))
        raise
    return all(j.code == 0 for j in jobs)


def clock(seconds):
    return "%d:%02d" % divmod(int(seconds), 60)


def remove_folder(folder):
    """Also what git marks read-only, which Windows does not delete."""
    for top, _, files in os.walk(folder):
        for f in files:
            if not os.path.islink(os.path.join(top, f)):
                with contextlib.suppress(OSError):
                    os.chmod(os.path.join(top, f), 0o600)
    shutil.rmtree(folder, ignore_errors=True)


def own_temp(env, tree):
    """The tests get a temp folder beside the worktree, so what they leave there goes when the worktree goes."""
    folder = os.path.join(os.path.dirname(tree), "scratch")  # (a name that use_temp would take)
    os.makedirs(folder, exist_ok=True)
    return dict(env, TMPDIR=folder, TEMP=folder, TMP=folder)


@contextlib.contextmanager
def tested_tree(event, commit, base_sha, keep=False):
    """A clean worktree of its own: the commit, or for a pull request its merge into the base."""
    where = tempfile.mkdtemp(prefix="wuber-ci-")
    tree = os.path.join(where, "tree")
    try:
        git("worktree", "add", "-q", "--detach", tree, base_sha if event == "pull_request" else commit)
        if event == "pull_request":
            r = subprocess.run(["git", "-c", "user.name=local-ci", "-c", "user.email=local-ci", "-c", "commit.gpgsign=false",
                                "merge", "-q", "--no-ff", "--no-verify", "-m", "local-ci: the merge that is tested", commit],
                               cwd=tree, capture_output=True, text=True, encoding="utf-8", errors="replace")
            if r.returncode:
                raise Stop("this commit does not merge into its base: merge the base into your branch first\n%s" % (r.stdout + r.stderr).strip())
        yield tree
    finally:
        if keep:
            say("the worktree is still there: %s (git worktree remove --force removes it)" % tree)
        else:
            git("worktree", "remove", "--force", tree, check=False)
            remove_folder(where)
            git("worktree", "prune", check=False)


def results_dir():
    return os.path.join(git("rev-parse", "--path-format=absolute", "--git-common-dir"), "local-ci")


def remember(sha, base_sha, event, seconds, diet=False):
    os.makedirs(results_dir(), exist_ok=True)
    with open(os.path.join(results_dir(), "%s.json" % sha), "w", encoding="utf-8") as fh:
        json.dump({"commit": sha, "base": base_sha, "event": event, "diet": diet, "seconds": int(seconds),
                   "time": datetime.datetime.now().isoformat(timespec="seconds")}, fh)


def remembered(sha):
    """What remember() wrote about this commit, or {}."""
    try:
        with open(os.path.join(results_dir(), "%s.json" % sha), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def passed_whole(sha):
    """Did the whole of the checks (event push) pass on exactly this commit?"""
    return remembered(sha).get("event") == "push"


def set_status(sha, state, text, tries=5):
    for i in range(tries):
        if gh("api", "-X", "POST", "repos/%s/statuses/%s" % (repo_name(), sha), "-f", "state=" + state, "-f", "context=" + STATUS,
              "-f", "description=" + text[:140], check=False) is not None:
            return
        if i < tries - 1:
            time.sleep(5 * (i + 1))
    raise Stop("GitHub did not take the status %s of %s" % (STATUS, sha[:9]))


def strangers(base_sha, sha):
    """The authors, other than you and Claude, of what this commit adds to the base."""
    mine = (git("config", "user.email", check=False) or "").lower()
    login = (gh("api", "user", "-q", ".login", check=False) or "").strip().lower()
    found = {}
    for line in (git("log", "--format=%ae%x09%an", "%s..%s" % (base_sha, sha)) or "").splitlines():
        mail, _, name = line.partition("\t")
        mail = mail.lower()
        if not (mail == mine or mail.endswith("@anthropic.com") or
                (login and re.sub(r"^[0-9]+[+]", "", mail) == login + "@" + "users.noreply.github.com")):
            found[name] = True
    return list(found)


def refuse_strangers(base_sha, sha, trust):
    others = [] if trust else strangers(base_sha, sha)
    if others:
        raise Stop("%s holds commits of %s. This code would run as you and could read your files, tokens and gh login. Read the changes "
                   "first, then add --trust" % (sha[:9], ", ".join(others[:5]) + (" and others" if len(others) > 5 else "")))
    if not trust and git("rev-list", "-1", "%s..%s" % (base_sha, sha)) and gh("api", "user", "-q", ".login", check=False) is None and \
            not git("for-each-ref", "--contains", sha, "--format=%(refname)", "refs/remotes/" + REMOTE):
        # (a name in a commit can be anything, so it does not count alone)
        raise Stop("gh gives no answer, and %s is on no branch of %s that is known here, so nobody can say whether it came from another "
                   "repository. Sign in with gh auth login, or push it first, or add --trust when it is your own or you have read it" % (sha[:9], REMOTE))


def pull_request_facts(branch, sha, base=None):
    """The open pull request of this commit, else the branch's: title, text, labels, author, base, head, whether it comes from
    another repository, and "other": only somebody else's pull request, for another base or a newer commit, holds this commit. None: no gh, no GitHub remote, or none open."""
    try:
        repo = repo_name()
    except Stop:
        return None
    asked = [["repos/%s/commits/%s/pulls" % (repo, sha)]]
    if branch:
        asked.append(["-X", "GET", "repos/%s/pulls" % repo, "-f", "state=open", "-f", "head=%s:%s" % (repo.split("/")[0], branch)])
    theirs_too = None  # one from another repository that holds this commit, whatever its base and newest commit are
    best = None
    for i, args in enumerate(asked):
        said = gh("api", *args, check=False)
        for pr in json.loads(said) if said else []:
            if pr["state"] != "open":
                continue
            theirs = (pr["head"].get("repo") or {}).get("full_name") or "a deleted repository"
            fact = {"title": pr["title"], "body": pr.get("body") or "", "labels": [l["name"] for l in pr["labels"]],
                    "actor": pr["user"]["login"], "base": pr["base"]["ref"], "head": pr["head"]["ref"], "number": pr["number"],
                    "repo": theirs, "other": False,
                    # (GitHub's own name for both sides: origin may still have the name from before a rename)
                    "fork": theirs.lower() != ((pr["base"].get("repo") or {}).get("full_name") or repo).lower()}
            if fact["fork"]:
                theirs_too = theirs_too or fact
            # (the first list also names pull requests that only contain the commit)
            if best is None and not (i == 0 and pr["head"]["sha"] != sha) and not (base and pr["base"]["ref"] != base):
                best = fact
    if theirs_too and best is not theirs_too:
        return dict(best, fork=True, repo=theirs_too["repo"], number=theirs_too["number"]) if best else dict(theirs_too, other=True)
    return best


def need_tools():
    lua, bash = lua_path(), bash_path()
    if not lua or not bash:
        raise Stop("Lua 5.1 or bash is missing: run python tools/local-ci.py doctor")
    return lua, bash


def fetch(*refs):
    if git("fetch", "-q", REMOTE, *["+refs/heads/%s:refs/remotes/%s/%s" % (r, REMOTE, r) for r in refs], check=False) is None:
        say("note: %s did not answer; using the copy of %s that is here" % (REMOTE, ", ".join(refs)))


def released_versions():
    """Some tests play against released versions, which they read from the tags."""
    if not git("tag", "-l", "v2.*") or not git("tag", "-l", "v3.*"):
        say("fetching the released versions (tags)")
        git("fetch", "-q", "--no-tags", REMOTE, "refs/tags/v2.*:refs/tags/v2.*", "refs/tags/v3.*:refs/tags/v3.*")


def branch_of(rev, sha):
    """The branch of the commit; when several names fit, a release branch wins, because that one gets every check."""
    named = git("rev-parse", "--abbrev-ref", rev, check=False) or ""
    names = [n for n in [named] if n not in ("", "HEAD")]
    names += (git("for-each-ref", "--points-at", sha, "--format=%(refname:short)", "refs/heads", "refs/remotes/" + REMOTE) or "").splitlines()
    names = [re.sub("^%s/" % re.escape(REMOTE), "", n) for n in names]
    names = [n for n in names if n not in ("HEAD", REMOTE)]
    return next((n for n in names if n.startswith("release/")), names[0] if names else "")


def base_of(branch, sha):
    """What the commit will be merged into: main, or the long branch it grew from (the rule of tools/branch-base.sh, for any commit)."""
    longs = long_branches()
    if branch in ["main", "master"] + longs or branch.startswith("release/"):
        return "main"
    main = "refs/remotes/%s/main" % REMOTE
    for b in longs:
        grew = git("merge-base", "refs/remotes/%s/%s" % (REMOTE, b), sha, check=False)
        if grew and git("merge-base", "--is-ancestor", grew, main, check=False) is None:
            return b
    return "main"


def choose(jobs, only):
    if not only:
        return jobs
    want = [w.strip() for w in only.split(",") if w.strip()]
    known = {j.name for j in jobs} | {j.group for j in jobs}
    bad = [w for w in want if w not in known]
    if bad:
        raise Stop("no such job in this run: %s (see --list)" % ", ".join(bad))
    return [j for j in jobs if j.name in want or j.group in want]


def check(rev="HEAD", base=None, event=None, only=None, slots=None, listing=False, status=False, fetching=True, keep=False, branch=None,
          record=False, trust=False, stop_file=None):
    lua, bash = need_tools()
    slots = max(1, slots or default_jobs())
    sha = git("rev-parse", "--verify", rev + "^{commit}")
    branch = branch or branch_of(rev, sha)
    if base:
        base = re.sub(r"^(refs/remotes/)?%s/" % re.escape(REMOTE), "", base)
    facts = pull_request_facts(branch, sha, base)
    fork = facts if facts and facts["fork"] else None
    if facts and facts["other"]:
        facts = None
    if facts:
        # (never let the pull request's name for it hide that this is a release)
        branch = branch if branch.startswith("release/") else facts["head"]
    base = base or (facts["base"] if facts else base_of(branch, sha))
    if fetching:
        fetch(base)
    released_versions()
    base_sha = git("rev-parse", "--verify", "%s/%s^{commit}" % (REMOTE, base))
    on_base = git("merge-base", "--is-ancestor", sha, base_sha, check=False) is not None
    if fork and not trust and not on_base:
        raise Stop("pull request #%d comes from another repository (%s). Its code would run as you and could read your files, tokens "
                   "and gh login. Read its changes first, then add --trust" % (fork["number"], fork["repo"]))
    refuse_strangers(base_sha, sha, trust)
    event = event or ("push" if on_base else "pull_request")
    if status and not listing:
        # green must mean that every check of a pull request ran
        if event == "push" and not on_base:
            raise Stop("--status with --event push is only for a commit that is on %s already" % base)
        if event == "pull_request" and not facts:
            raise Stop("--status needs the open pull request of %s into %s, and gh found none: its text and scope could not be checked" % (sha[:9], base))
    if event == "push":
        facts = None
    if rev == "HEAD" and git("status", "--porcelain", "--untracked-files=normal"):
        say("note: you have uncommitted changes; they are NOT checked (commit them first)")
    say("checking %s%s, %s, %d at once" % (sha[:9], " (%s)" % branch if branch else "",
                                           "merged into %s %s" % (base, base_sha[:9]) if event == "pull_request" else "as it is", slots))
    if event == "pull_request" and not facts:
        say("note: no open pull request found for this branch, so its title, text and scope are not checked")
    if free_gb() < LOW_GB:
        say("note: only %.1f GB free in %s; WUBER_CI_TEMP=<folder> puts the temporary files on another drive" % (free_gb(), tempfile.gettempdir()))
    logs = os.path.join(ROOT, "tests", "out", "local-ci", sha[:9])
    os.makedirs(logs, exist_ok=True)
    began = time.time()
    good = False
    reported = True
    if status and not listing:
        set_status(sha, "pending", "running on the maintainer's PC (tools/local-ci.py)")
    try:
        with tested_tree(event, sha, base_sha, keep) as tree:
            plan = Plan(event, tree, base if event == "pull_request" else "", branch, facts)
            env = own_temp(test_env(plan, lua), tree)
            heavy, layout, languages, why = scope(plan, env, bash)
            say(why)
            first = [quick_job(plan, lua)]
            second = [changed_job(plan, lua, bash, min(8, slots))] if plan.merge else []
            second += [j for j in [site_job(plan)] if j]
            third = []
            if heavy:
                # the long jobs first, so that none is left running alone at the end
                third = (language_jobs(plan, lua, slots) if languages else []) + (layout_jobs(plan, lua) if layout else []) + suite_jobs(plan, bash)
            if record:
                third += record_jobs(bash)
            old = remembered(sha) if status and event == "pull_request" and not only and not listing else {}
            if (old.get("event"), old.get("base"), old.get("diet")) == (event, base_sha, plan.diet):
                say("all of it passed here on %s; only the quick checks and those of the pull request itself run again" % old["time"])
                # (its text and labels are no part of the commit: there may have been no pull request yet, or another text)
                own = [s for j in second if j.name == "changed" for s in j.steps if s.name in ABOUT_THE_PULL_REQUEST]
                second, third = [Job("changed", own, minutes=30)], []
            chosen = choose(first + second + third, only)
            if listing:
                for j in chosen:
                    say("%-22s %s" % (j.name, "; ".join(s.name for s in j.steps)))
                return 0
            good = True
            for stage in (first, second, third):
                stage = [j for j in stage if j in chosen]
                # nothing heavy starts after a red quick; the changed-file tests and the suite both report
                if stage and (good or stage[0] in third) and not (stage[0].name != "quick" and first[0].code):
                    good = run_all(stage, tree, env, logs, slots, stop_file) and good
            red = [j for j in chosen if j.code != 0]
            good = not red
            lists(tree, logs)
            if any(j.group == "suite" for j in chosen) and not only:
                agree = subprocess.run([bash, "tools/affected/agree.sh", "tests/out"], cwd=tree, capture_output=True, text=True,
                                       env=dict(env, HEAVY="success"))
                if agree.stdout.strip():
                    say(agree.stdout.strip())
                good = good and agree.returncode == 0
            if record and all(j.code == 0 for j in chosen if j.group == "record"):
                good = join_map(tree, env, bash) and good
            say()
            for j in red:
                say("not passed: %s%s" % (j.name, " (%s)" % j.log if j.log else " (did not run)"))
            if good and not only:
                remember(sha, base_sha, event, time.time() - began, plan.diet)
    finally:
        text = "%s in %s" % ("passed" if good else "failed", clock(time.time() - began))
        if status and not listing:
            # part of the checks is never called all of them
            try:
                set_status(sha, "success" if good and not only else "failure", text + (" (only %s)" % only if only else ""))
            except Stop as e:  # hours of checks are not lost over one call
                say("local-ci: %s" % e)
                reported = False
    say("local-ci: %s%s, %s" % ("PASS" if good else "FAIL", " (only %s)" % only if only else "", clock(time.time() - began)))
    if not reported:
        say("local-ci: the result is not on GitHub. %s" % ("Run the same command again: only the quick checks are repeated." if good and not only else "The checks FAILED, see above."))
    # 2 says "nothing is known about the code" (tools/release.sh), which is never true of a red run
    return 1 if not good else 0 if reported else 2


def lists(tree, logs):
    """The failing tests of all shards in one list, as the hosted run made it."""
    out = os.path.join(tree, "tests", "out")
    names = []
    for f in sorted(os.listdir(out)) if os.path.isdir(out) else []:
        if re.match(r"failed-\d+-of-\d+\.txt$", f):
            with open(os.path.join(out, f), encoding="utf-8", errors="replace") as fh:
                names += [l.rstrip() for l in fh if l.strip()]
    with open(os.path.join(logs, "failed-tests.txt"), "w", encoding="utf-8") as fh:
        fh.write("".join(n + "\n" for n in sorted(names)))
    if names:
        say("%d failing tests in all: %s" % (len(names), os.path.join(logs, "failed-tests.txt")))


def join_map(tree, env, bash):
    r = subprocess.run([bash, "tools/affected/build-map.sh", "--join", str(RECORD_SHARDS)], cwd=tree, env=env, capture_output=True, text=True)
    say((r.stdout + r.stderr).strip())
    if r.returncode:
        return False
    out = os.path.join(ROOT, "tests", "out", "local-ci", "affected-map.txt")
    shutil.copyfile(os.path.join(tree, "tests", "fixtures", "affected-map.txt"), out)
    say("the new test map: %s (it goes to tests/fixtures/affected-map.txt in a pull request)" % out)
    return True


def record_map(slots=None, trust=False):
    lua, bash = need_tools()
    released_versions()
    sha = git("rev-parse", "HEAD")
    refuse_strangers("%s/%s" % (REMOTE, base_of(branch_of("HEAD", sha), sha)), sha, trust)
    logs = os.path.join(ROOT, "tests", "out", "local-ci", sha[:9])
    os.makedirs(logs, exist_ok=True)
    with tested_tree("push", sha, sha) as tree:
        env = own_temp(test_env(Plan("push", tree), lua), tree)
        return 0 if run_all(record_jobs(bash), tree, env, logs, slots or default_jobs()) and join_map(tree, env, bash) else 1


def long_branches():
    sys.path.insert(0, os.path.join(ROOT, "tools", "ci-overflow"))
    from common import long_branches as names
    return names()


def nightly(slots=None, status=False):
    """main and every long branch as they are, whole; a commit that already passed is left alone."""
    code = 0
    for b in ["main"] + long_branches():
        if not git("ls-remote", "--heads", REMOTE, "refs/heads/" + b):
            say("%s: no such branch on %s, nothing to do" % (b, REMOTE))
            continue
        fetch(b)
        tip = git("rev-parse", "%s/%s" % (REMOTE, b))
        if passed_whole(tip):
            say("%s: %s already passed everything" % (b, tip[:9]))
            if status:
                set_status(tip, "success", "passed on %s" % remembered(tip).get("time"))
            continue
        say("%s:" % b)
        try:
            code = check(tip, base=b, event="push", slots=slots, status=status, branch=b, record=b != "main") or code
        except Stop as e:  # the other branches still get their run
            say("local-ci: %s: %s" % (b, e))
            code = 2
    return code


# ---------- the website, the addon sites and Discord ----------
def secrets():
    """The environment, with what ~/.wuber-ci.env adds (the environment wins)."""
    env = dict(os.environ)
    path = os.environ.get("WUBER_CI_ENV") or os.path.join(os.path.expanduser("~"), ".wuber-ci.env")
    if os.path.isfile(path):
        with open(path, encoding="utf-8-sig") as fh:
            for line in fh:
                key, eq, value = line.strip().partition("=")
                if eq and key.strip() in TOKENS + SETTINGS and not env.get(key.strip()):
                    env[key.strip()] = value.strip().strip('"')
    env["PYTHONUTF8"] = "1"
    return env


def run(*argv, env=None, cwd=None):
    return subprocess.run([str(a) for a in argv], cwd=cwd or ROOT, env=env).returncode


@contextlib.contextmanager
def main_tree():
    """What goes out comes from main as it is on GitHub, scripts and website: never from what happens to be checked out."""
    git("fetch", "-q", REMOTE, "+refs/heads/main:refs/remotes/%s/main" % REMOTE)  # (an old copy is never published: this stops)
    tip = git("rev-parse", "--verify", "refs/remotes/%s/main^{commit}" % REMOTE)
    with tested_tree("push", tip, tip) as tree:
        yield tree, tip


def build_site(env, tree=None):
    env = dict(env, GITHUB_REPOSITORY=repo_name())
    if not env.get("GITHUB_TOKEN"):
        token = gh("auth", "token", check=False)
        if token:
            env["GITHUB_TOKEN"] = token.strip()
    return run(PY, "tools/test_build_site.py", env=env, cwd=tree) or \
        run(PY, "tools/build-site.py", "--out", "_site", "--check", env=env, cwd=tree)


def publish_site(folder, source):
    """The built site as one new commit on the remote's gh-pages branch: no force push, and your checkout and its index stay as they are."""
    open(os.path.join(folder, ".nojekyll"), "w").close()
    branch = "refs/remotes/%s/gh-pages" % REMOTE
    if git("ls-remote", "--heads", REMOTE, "refs/heads/gh-pages"):
        git("fetch", "-q", REMOTE, "+refs/heads/gh-pages:" + branch)
        parent = git("rev-parse", "--verify", branch)
    else:
        parent = None
    cname = os.path.join(folder, "CNAME")
    kept = git("show", parent + ":CNAME", check=False) if parent else None
    if kept and not os.path.exists(cname):
        # GitHub writes the site's own domain into this file (Settings, Pages); without it the domain is disconnected
        with open(cname, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(kept + "\n")
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=os.path.join(tmp, "index"))

        def g(*args):
            r = subprocess.run(["git", "-c", "core.autocrlf=false", "--git-dir=" + git("rev-parse", "--absolute-git-dir"),
                                "--work-tree=" + folder, *args], cwd=folder, env=env, capture_output=True, text=True)
            if r.returncode:
                raise Stop("git %s failed: %s" % (args[0], r.stderr.strip()))
            return r.stdout.strip()
        g("add", "-A", "-f", ".")
        tree = g("write-tree")
    if parent and git("rev-parse", parent + "^{tree}") == tree:
        say("the website is already up to date")
        return 0
    commit = git("commit-tree", tree, *(["-p", parent] if parent else []), "-m", "Website from %s" % source[:9])
    git("push", "-q", REMOTE, "%s:refs/heads/gh-pages" % commit)
    say("pushed the website to the branch gh-pages of %s (Settings, Pages, Source: Deploy from a branch, gh-pages)" % repo_name())
    return 0


def site(publish):
    if not publish:
        return build_site(secrets())
    with main_tree() as (tree, tip):
        return build_site(secrets(), tree) or publish_site(os.path.join(tree, "_site"), tip)


def addon_name(tag):
    """The addon's folder at the tag: the one top folder <Name>/ with a <Name>.toc in it."""
    found = [m.group(1) for m in (re.match(r"([^/]+)/([^/]+)\.toc$", p) for p in git("ls-tree", "-r", "--name-only", tag).splitlines())
             if m and m.group(1) == m.group(2)]
    if len(found) != 1:
        raise Stop("which folder is the addon at %s? found: %s" % (tag, ", ".join(found) or "none"))
    return found[0]


def project_ids(toc, env):
    ids = {}
    for host, key, var in (("curseforge", "X-Curse-Project-ID", "CURSE_PROJECT_ID"), ("wago", "X-Wago-ID", "WAGO_PROJECT_ID"),
                           ("wowi", "X-WoWI-ID", "WOWI_ADDON_ID")):
        m = re.search(r"^## %s[:]\s*(\S+)" % re.escape(key), toc, re.M)
        ids[host] = m.group(1) if m else env.get(var, "")
    return ids


LOST = 3  # an exit code: sent, but no answer came, so it may or may not have arrived (tools/upload-hosts.py uses it too)


def post_to_discord(message, webhook, tries=3):
    url = webhook + ("&" if "?" in webhook else "?") + "wait=true"
    for i in range(tries):
        req = urllib.request.Request(url, data=message, method="POST", headers={
            "Content-Type": "application/json", "User-Agent": "DiscordBot (https://github.com, 1.0)"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                say("Discord message id: %s" % json.loads(r.read().decode("utf-8")).get("id", "(none)"))
                return 0
        except urllib.error.HTTPError as e:
            # only an answer that says "not posted, try again" is tried again: a lost answer could mean a second post
            if e.code not in (429, 502, 503) or i == tries - 1:
                say("Discord refused the post: HTTP %d" % e.code)
                return 1
        except (urllib.error.URLError, OSError, ValueError, http.client.HTTPException):
            say("Discord gave no answer that can be read; look in the channel whether the post is there")
            return LOST
        time.sleep(5 * (i + 1))
    return 1


def read_release(tag, folder):
    if not re.match(r"^v[0-9]+\.[0-9]+\.[0-9]+$", tag):
        raise Stop("the tag must look like v1.2.3 (got '%s')" % tag)
    rel = json.loads(gh("release", "view", tag, "--repo", repo_name(), "--json", "name,tagName,body,url,isDraft,isPrerelease"))
    if rel["isDraft"]:
        raise Stop("%s is still a draft: publish it on GitHub first" % tag)
    path = os.path.join(folder, "release.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(rel, fh)
    if git("rev-parse", "-q", "--verify", "refs/tags/%s" % tag, check=False) is None:
        git("fetch", "-q", "--no-tags", REMOTE, "refs/tags/%s:refs/tags/%s" % (tag, tag))
    return rel, path


class Sent:
    """What a release already sent, kept in this clone's git folder, so that running it again only sends the rest."""

    def __init__(self, tag, again):
        self.path = os.path.join(results_dir(), "release-%s.json" % tag)
        self.parts, self.again = [], again
        if os.path.isfile(self.path):
            with open(self.path, encoding="utf-8") as fh:
                self.parts = json.load(fh)

    def add(self, part, lost=False):
        self.parts = [p for p in self.parts if p not in (part, part + "?")] + [part + "?" if lost else part]
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump(self.parts, fh)

    def has(self, part):
        if self.again:
            return False
        if part in self.parts:
            say("%s: already sent from this clone, left out (--again sends it once more)" % part)
        if part + "?" in self.parts:
            say("%s: left out. It was sent before but no answer came: look there, and only when it is missing send it with --again "
                "and --only or --hosts" % part)
        return part in self.parts or part + "?" in self.parts


HOST_TOKEN = {"curseforge": "CF_API_KEY", "wago": "WAGO_API_TOKEN", "wowi": "WOWI_API_TOKEN"}


def send_hosts(tag, rel, folder, env, yes, hosts, sent, tree):
    name, ver = addon_name(tag), tag[1:]
    zip_name = "%s-%s.zip" % (name, ver)
    gh("release", "download", tag, "--repo", repo_name(), "--pattern", zip_name, "--dir", folder)
    zip_path = os.path.join(folder, zip_name)
    ids = project_ids(git("show", "%s:%s/%s.toc" % (tag, name, name)), env)
    notes = git("show", "%s:docs/release-notes-%s.md" % (tag, ver), check=False)
    changelog = os.path.join(folder, "changelog.md")
    with open(changelog, "w", encoding="utf-8") as fh:
        fh.write(notes if notes is not None else rel["body"])
    code = 0
    for h in hosts.split(","):
        if (h, ids.get(h)) in NOT_OURS:
            say("%s: REFUSED, project %s belongs to the original author. Set this addon's own project id." % (h, ids[h]))
            code = 1
            continue
        if h == "wowi" and rel["isPrerelease"]:
            say("wowi: skipped (a pre-release: WoWInterface has no beta channel)")
            continue
        if yes and sent.has(h):
            continue
        # one site at a time, so that each one's result is known
        failed = run(PY, "tools/upload-hosts.py", "--zip", zip_path, "--version", ver, "--changelog", changelog, "--hosts", h,
                     *(["--beta"] if rel["isPrerelease"] else []), *([] if yes else ["--dry-run"]), env=env, cwd=tree)
        if yes and failed in (0, LOST) and env.get(HOST_TOKEN[h]) and ids.get(h):
            sent.add(h, lost=failed == LOST)
        code = failed or code
    if env.get("RELEASE_JSON") == "on":
        # WowUp reads release.json to match the zip to the game (attaching it twice does no harm: it replaces the old one)
        out = os.path.join(folder, "wowup", "release.json")
        os.makedirs(os.path.dirname(out))
        code = run(PY, "tools/upload-hosts.py", "--zip", zip_path, "--version", ver, "--release-json", out, env=env, cwd=tree) or code
        if yes and os.path.isfile(out):
            gh("release", "upload", tag, out, "--repo", repo_name(), "--clobber")
    return code


def send_discord(rel_path, folder, env, yes, sent, tree):
    if yes and not env.get("DISCORD_RELEASES_WEBHOOK"):
        say("skipped: DISCORD_RELEASES_WEBHOOK is not set")
        return 0
    if yes and sent.has("discord"):
        return 0
    message = os.path.join(folder, "message.json")
    if run(PY, "tools/discord-release-message.py", rel_path, message, env=env, cwd=tree):
        return 1
    with open(message, "rb") as fh:
        data = fh.read()
    if not yes:
        say(json.loads(data.decode("utf-8")).get("content", ""))
        return 0
    failed = post_to_discord(data, env["DISCORD_RELEASES_WEBHOOK"])
    if failed in (0, LOST):
        sent.add("discord", lost=failed == LOST)
    return failed


def release(tag, only, hosts, yes, again=False):
    env = secrets()
    parts = [p.strip() for p in only.split(",") if p.strip()]
    bad = [p for p in parts if p not in ("hosts", "discord", "info", "site")]
    bad += [h for h in hosts.split(",") if h not in HOST_TOKEN]
    if bad:
        raise Stop("unknown: %s" % ", ".join(bad))
    red = []
    with tempfile.TemporaryDirectory(prefix="wuber-release-") as folder, main_tree() as (tree, tip):
        rel, path = read_release(tag, folder)
        sent = Sent(tag, again)
        say("%s of %s: %s" % (tag, repo_name(), "SENDING" if yes else "a dry run, nothing is sent (--yes sends it)"))

        def info():
            if not env.get("DISCORD_BOT_TOKEN"):
                say("skipped: DISCORD_BOT_TOKEN is not set")
                return 0
            return run(PY, "tools/discord-info-update.py", path, *([] if yes else ["--dry-run"]), env=env, cwd=tree)

        do = {"hosts": lambda: send_hosts(tag, rel, folder, env, yes, hosts, sent, tree),
              "discord": lambda: send_discord(path, folder, env, yes, sent, tree),
              "info": info,
              "site": lambda: build_site(env, tree) or (publish_site(os.path.join(tree, "_site"), tip) if yes else 0)}
        for part in parts:
            say("\n== %s" % part)
            try:
                failed = do[part]()
            except (Stop, OSError, ValueError) as e:  # one part that breaks never keeps the others from going out
                say("%s: %s" % (part, e))
                failed = 1
            if failed:
                red.append(part)
    say("\nlocal-ci: release %s: %s" % (tag, "FAIL: %s. When the reason above is gone, run it again: it leaves out what arrived and what got no answer" % ", ".join(red) if red
                                        else "done" if yes else "dry run done"))
    return 1 if red else 0


def discord_fix(tag, yes):
    env = secrets()
    env["WEBHOOK"] = env.get("DISCORD_RELEASES_WEBHOOK", "")
    with tempfile.TemporaryDirectory(prefix="wuber-release-") as folder, main_tree() as (tree, _):
        _, path = read_release(tag, folder)
        return run(PY, "tools/discord-release-edit.py", path, *([] if yes else ["--dry-run"]), env=env, cwd=tree)


def parser():
    ap = argparse.ArgumentParser(prog="local-ci.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True, metavar="command")
    sub.add_parser("doctor")
    c = sub.add_parser("check")
    c.add_argument("--commit", default="HEAD")
    c.add_argument("--base")
    c.add_argument("--event", choices=("pull_request", "push"))
    c.add_argument("--only")
    c.add_argument("--jobs", type=int)
    c.add_argument("--list", action="store_true")
    c.add_argument("--status", action="store_true")
    c.add_argument("--no-fetch", action="store_true")
    c.add_argument("--keep", action="store_true")
    c.add_argument("--remote", default="origin")
    c.add_argument("--trust", action="store_true")
    c.add_argument("--stop-file")
    n = sub.add_parser("nightly")
    n.add_argument("--jobs", type=int)
    n.add_argument("--status", action="store_true")
    r = sub.add_parser("record-map")
    r.add_argument("--jobs", type=int)
    r.add_argument("--trust", action="store_true")
    s = sub.add_parser("site")
    s.add_argument("--publish", action="store_true")
    p = sub.add_parser("release")
    p.add_argument("tag")
    p.add_argument("--only", default="hosts,discord,info,site")
    p.add_argument("--hosts", default="curseforge,wago,wowi")
    p.add_argument("--yes", action="store_true")
    p.add_argument("--again", action="store_true")
    f = sub.add_parser("discord-fix")
    f.add_argument("tag")
    f.add_argument("--yes", action="store_true")
    return ap


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8", errors="replace")
    a = parser().parse_args(argv)
    global REMOTE
    REMOTE = getattr(a, "remote", None) or "origin"
    try:
        use_temp(secrets().get("WUBER_CI_TEMP"))
        if a.what == "doctor":
            return doctor()
        if a.what == "check":
            return check(a.commit, a.base, a.event, a.only, a.jobs, a.list, a.status, not a.no_fetch, a.keep,
                         trust=a.trust, stop_file=a.stop_file)
        if a.what == "nightly":
            return nightly(a.jobs, a.status)
        if a.what == "record-map":
            return record_map(a.jobs, a.trust)
        if a.what == "site":
            return site(a.publish)
        if a.what == "release":
            return release(a.tag, a.only, a.hosts, a.yes, a.again)
        return discord_fix(a.tag, a.yes)
    except Stop as e:
        say("local-ci: %s" % e)
        return 2
    except KeyboardInterrupt:
        say("local-ci: stopped")
        return 130


if __name__ == "__main__":
    sys.exit(main())
