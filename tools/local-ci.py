#!/usr/bin/env python3
"""tools/local-ci.py: the project's CI, run on your own PC. It replaces the GitHub Actions workflows (docs/LOCAL-CI.md).

  python tools/local-ci.py doctor                     is everything it needs installed?
  python tools/local-ci.py check [options]            the checks of a pull request (or of main): quick, changed, suite, layout, languages
  python tools/local-ci.py nightly                    the whole of "check" on main and on every long branch, with a new test map
  python tools/local-ci.py record-map                 only the test map (tools/affected/README.md)
  python tools/local-ci.py site [--publish]           build and check the website; --publish pushes it to the gh-pages branch
  python tools/local-ci.py release <tag> [--yes]      after a GitHub release: addon sites, Discord post, Discord info posts, website
  python tools/local-ci.py discord-fix <tag> [--yes]  edit a Discord release post that went out wrong, in place

"release", "discord-fix" send nothing without --yes: they show what they would do.

check:
  --commit REV      the commit to check (default HEAD). Only committed work is checked, in a clean worktree of its own, so you can go
                    on working; uncommitted changes are named and left out.
  --base REF        what it will be merged into (default origin/main, or the long branch it grew from: tools/branch-base.sh)
  --event WHICH     pull_request: test the merge of the commit into the base, and only what the change needs (the default for a
                    commit that is not on the base yet); push: test the commit as it is, everything (the default for one that is)
  --only A,B        only these jobs or groups (see --list), for example --only quick or --only suite-7,layout
  --jobs N          how many processes at once (default: all processor threads but two; two while the game runs)
  --list            print the jobs that would run and stop
  --status          also put the result on the commit on GitHub, as the status "all-checks" (needs gh; tools/release.sh uses it)
  --no-fetch        do not ask origin for the newest base first
  --keep            leave the worktree in place afterwards

Logs: tests/out/local-ci/<commit>/<job>.txt. Tokens for site, release and discord-fix: environment variables, or KEY=VALUE lines in
~/.wuber-ci.env (never in the repository); the checks never see them. Standard library only. Exit 0: all passed. 1: something failed. 2: could not run.
"""
import argparse
import contextlib
import datetime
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
SETTINGS = ("CURSE_PROJECT_ID", "WAGO_PROJECT_ID", "WOWI_ADDON_ID", "RELEASE_JSON")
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
    near = [os.path.join(os.path.dirname(os.path.dirname(git)), "bin", "bash.exe")] if git else []
    for base in (os.environ.get("ProgramFiles"), os.environ.get("LOCALAPPDATA") and os.path.join(os.environ["LOCALAPPDATA"], "Programs")):
        if base:
            near.append(os.path.join(base, "Git", "bin", "bash.exe"))
    return next((p for p in near if os.path.isfile(p)), None)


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
    """owner/name of origin; never gh's own guess, which for a fork is the repository it was forked from."""
    url = url or git("remote", "get-url", "origin")
    m = re.search(r"github\.com[:/]+([^/]+/[^/]+?)(?:\.git)?/?$", url)
    if not m:
        raise Stop("origin (%s) is not a GitHub repository" % url)
    return m.group(1)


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
        self.diet = event == "pull_request" and not self.release  # an ordinary pull request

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
        Step("Local CI's own tests", py("tools/test_local_ci.py")),
        Step("CI scope's own tests", py("tools/test_ci_scope.py")),
        Step("Safety list check's own tests", py("tools/test_safety_list_check.py")),
        Step("Merge drivers' own tests", py("tests/tools/merge_drivers_test.py")),
    ]
    if V3_BASE in (plan.base, plan.head):
        steps += [Step("Version 3 owners' own tests", py("tests/tools/v3_owners_test.py")),
                  Step("Version 3 joiner's own tests", py("tests/tools/v3_join_test.py"))]
    return Job("quick", steps, minutes=30)


def changed_job(plan, lua, bash, cores):
    base = "origin/" + plan.base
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
        return True, True, True, "everything runs (%s)" % ("a release branch" if plan.merge else "not a pull request")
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
    env.update(WUBER_LUA=slashes(lua), PYTHON=slashes(PY), PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    env.pop("WUBER_LAB_DIR", None)
    if plan.merge:
        # what tools/affected/pick.sh, agree.sh and branch-base.sh read about the pull request
        repo = {"full_name": "local/local"}
        event = os.path.join(plan.tree, "tests", "out", "local-ci-event.json")
        os.makedirs(os.path.dirname(event), exist_ok=True)
        with open(event, "w", encoding="utf-8") as fh:
            json.dump({"pull_request": {"base": {"ref": plan.base, "repo": repo}, "head": {"ref": plan.head, "repo": repo}}}, fh)
        env.update(GITHUB_EVENT_PATH=slashes(event), GITHUB_BASE_REF=plan.base, HEAD_REF=plan.head)
    return env


RUNNING = set()
LOCK = threading.Lock()
STOPPING = threading.Event()


def end_tree(proc):
    """The process and all it started; only ever one this script started itself."""
    if proc.poll() is not None:
        return
    if WINDOWS:
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
    else:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(proc.pid, signal.SIGKILL)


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


def run_all(jobs, cwd, env, logs, slots):
    """Runs the jobs, never more than `slots` processes at once; a job that uses several counts as several."""
    waiting, free, active, done = list(jobs), slots, [], []
    lock = threading.Condition()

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
                        threading.Thread(target=work, args=(job, cores), daemon=True).start()
                lock.wait(0.5)
    except KeyboardInterrupt:
        STOPPING.set()
        with LOCK:
            running = list(RUNNING)
        for proc in running:
            end_tree(proc)
        raise
    return all(j.code == 0 for j in jobs)


def clock(seconds):
    return "%d:%02d" % divmod(int(seconds), 60)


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
            shutil.rmtree(where, ignore_errors=True)
            git("worktree", "prune", check=False)


def results_dir():
    return os.path.join(git("rev-parse", "--path-format=absolute", "--git-common-dir"), "local-ci")


def remember(sha, base_sha, event, seconds):
    os.makedirs(results_dir(), exist_ok=True)
    with open(os.path.join(results_dir(), "%s.json" % sha), "w", encoding="utf-8") as fh:
        json.dump({"commit": sha, "base": base_sha, "event": event, "seconds": int(seconds),
                   "time": datetime.datetime.now().isoformat(timespec="seconds")}, fh)


def passed_whole(sha):
    """Did the whole of the checks (event push) pass on exactly this commit?"""
    try:
        with open(os.path.join(results_dir(), "%s.json" % sha), encoding="utf-8") as fh:
            return json.load(fh).get("event") == "push"
    except (OSError, ValueError):
        return False


def set_status(sha, state, text):
    gh("api", "-X", "POST", "repos/%s/statuses/%s" % (repo_name(), sha), "-f", "state=" + state, "-f", "context=" + STATUS,
       "-f", "description=" + text[:140])


def pull_request_facts(branch, sha):
    """Title, text, labels and author of the branch's open pull request, or None (no gh, none open)."""
    if not branch:
        return None
    repo = repo_name()
    said = gh("api", "-X", "GET", "repos/%s/pulls" % repo, "-f", "state=open", "-f", "head=%s:%s" % (repo.split("/")[0], branch), check=False)
    for pr in json.loads(said) if said else []:
        return {"title": pr["title"], "body": pr.get("body") or "", "labels": [l["name"] for l in pr["labels"]],
                "actor": pr["user"]["login"], "base": pr["base"]["ref"], "number": pr["number"]}
    return None


def need_tools():
    lua, bash = lua_path(), bash_path()
    if not lua or not bash:
        raise Stop("Lua 5.1 or bash is missing: run python tools/local-ci.py doctor")
    return lua, bash


def fetch(*refs):
    if git("fetch", "-q", "origin", *["+refs/heads/%s:refs/remotes/origin/%s" % (r, r) for r in refs], check=False) is None:
        say("note: origin did not answer; using the copy of %s that is here" % ", ".join(refs))


def released_versions():
    """Some tests play against released versions, which they read from the tags."""
    if not git("tag", "-l", "v2.*") or not git("tag", "-l", "v3.*"):
        say("fetching the released versions (tags)")
        git("fetch", "-q", "--no-tags", "origin", "refs/tags/v2.*:refs/tags/v2.*", "refs/tags/v3.*:refs/tags/v3.*")


def branch_of(rev):
    name = git("rev-parse", "--abbrev-ref", rev, check=False) or ""
    return "" if name == "HEAD" else re.sub(r"^origin/", "", name)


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
          record=False):
    lua, bash = need_tools()
    slots = max(1, slots or default_jobs())
    sha = git("rev-parse", "--verify", rev + "^{commit}")
    branch = branch or branch_of(rev)
    facts = pull_request_facts(branch, sha) if event != "push" else None
    if not base:
        base = "origin/" + facts["base"] if facts else subprocess.run([bash, "tools/branch-base.sh"], cwd=ROOT, capture_output=True,
                                                                         text=True).stdout.strip() or "origin/main"
    base = re.sub(r"^(refs/remotes/)?origin/", "", base)
    if fetching:
        fetch(base)
    released_versions()
    base_sha = git("rev-parse", "--verify", "origin/%s^{commit}" % base)
    if not event:
        event = "push" if git("merge-base", "--is-ancestor", sha, base_sha, check=False) is not None else "pull_request"
    if event == "push":
        facts = None
    if rev == "HEAD" and git("status", "--porcelain", "--untracked-files=normal"):
        say("note: you have uncommitted changes; they are NOT checked (commit them first)")
    say("checking %s%s, %s, %d at once" % (sha[:9], " (%s)" % branch if branch else "",
                                           "merged into %s %s" % (base, base_sha[:9]) if event == "pull_request" else "as it is", slots))
    if event == "pull_request" and not facts:
        say("note: no open pull request found for this branch, so its title and text are not checked")
    logs = os.path.join(ROOT, "tests", "out", "local-ci", sha[:9])
    os.makedirs(logs, exist_ok=True)
    began = time.time()
    good = False
    if status and not listing:
        set_status(sha, "pending", "running on the maintainer's PC (tools/local-ci.py)")
    try:
        with tested_tree(event, sha, base_sha, keep) as tree:
            plan = Plan(event, tree, base if event == "pull_request" else "", branch, facts)
            env = test_env(plan, lua)
            heavy, layout, languages, why = scope(plan, env, bash)
            say(why)
            first = [quick_job(plan, lua)]
            second = [changed_job(plan, lua, bash, min(8, slots))] if plan.merge else []
            third = []
            if heavy:
                # the long jobs first, so that none is left running alone at the end
                third = (language_jobs(plan, lua, slots) if languages else []) + (layout_jobs(plan, lua) if layout else []) + suite_jobs(plan, bash)
            if record:
                third += record_jobs(bash)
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
                    good = run_all(stage, tree, env, logs, slots) and good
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
                remember(sha, base_sha, event, time.time() - began)
    finally:
        text = "%s in %s" % ("passed" if good else "failed", clock(time.time() - began))
        if status and not listing:
            # part of the checks is never called all of them
            set_status(sha, "success" if good and not only else "failure", text + (" (only %s)" % only if only else ""))
    say("local-ci: %s%s, %s" % ("PASS" if good else "FAIL", " (only %s)" % only if only else "", clock(time.time() - began)))
    return 0 if good else 1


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


def record_map(slots=None):
    lua, bash = need_tools()
    released_versions()
    sha = git("rev-parse", "HEAD")
    logs = os.path.join(ROOT, "tests", "out", "local-ci", sha[:9])
    os.makedirs(logs, exist_ok=True)
    with tested_tree("push", sha, sha) as tree:
        env = test_env(Plan("push", tree), lua)
        return 0 if run_all(record_jobs(bash), tree, env, logs, slots or default_jobs()) and join_map(tree, env, bash) else 1


def long_branches():
    sys.path.insert(0, os.path.join(ROOT, "tools", "ci-overflow"))
    from common import long_branches as names
    return names()


def nightly(slots=None, status=False):
    """main and every long branch as they are, whole; a commit that already passed is left alone."""
    code = 0
    for b in ["main"] + long_branches():
        if not git("ls-remote", "--heads", "origin", "refs/heads/" + b):
            say("%s: no such branch on origin, nothing to do" % b)
            continue
        fetch(b)
        tip = git("rev-parse", "origin/" + b)
        if passed_whole(tip):
            say("%s: %s already passed everything" % (b, tip[:9]))
            continue
        say("%s:" % b)
        code = check(tip, base=b, event="push", slots=slots, status=status, branch=b, record=b != "main") or code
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


def run(*argv, env=None):
    return subprocess.run([str(a) for a in argv], cwd=ROOT, env=env).returncode


def build_site(env):
    env = dict(env, GITHUB_REPOSITORY=repo_name())
    if not env.get("GITHUB_TOKEN"):
        token = gh("auth", "token", check=False)
        if token:
            env["GITHUB_TOKEN"] = token.strip()
    return run(PY, "tools/test_build_site.py", env=env) or run(PY, "tools/build-site.py", "--out", "_site", "--check", env=env)


def publish_site():
    """_site as one new commit on origin's gh-pages branch: no force push, and your checkout and its index stay as they are."""
    folder = os.path.join(ROOT, "_site")
    open(os.path.join(folder, ".nojekyll"), "w").close()
    fetch("gh-pages")
    parent = git("rev-parse", "--verify", "-q", "refs/remotes/origin/gh-pages", check=False)
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=os.path.join(tmp, "index"))

        def g(*args):
            r = subprocess.run(["git", "-c", "core.autocrlf=false", *args], cwd=folder, env=env, capture_output=True, text=True)
            if r.returncode:
                raise Stop("git %s failed: %s" % (args[-1], r.stderr.strip()))
            return r.stdout.strip()
        tree_args = ["--git-dir=" + git("rev-parse", "--absolute-git-dir"), "--work-tree=" + folder]
        g(*tree_args, "add", "-A", "-f", ".")
        tree = g(*tree_args, "write-tree")
    if parent and git("rev-parse", parent + "^{tree}") == tree:
        say("the website is already up to date")
        return 0
    commit = git("commit-tree", tree, *(["-p", parent] if parent else []), "-m", "Website from %s" % git("rev-parse", "--short", "HEAD"))
    git("push", "-q", "origin", "%s:refs/heads/gh-pages" % commit)
    say("pushed the website to the branch gh-pages of %s (Settings, Pages, Source: Deploy from a branch, gh-pages)" % repo_name())
    return 0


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
        except (urllib.error.URLError, OSError):
            say("Discord did not answer; look in the channel before you try again")
            return 1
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
        git("fetch", "-q", "--no-tags", "origin", "refs/tags/%s:refs/tags/%s" % (tag, tag))
    return rel, path


def send_hosts(tag, rel, folder, env, yes, hosts):
    name, ver = addon_name(tag), tag[1:]
    zip_name = "%s-%s.zip" % (name, ver)
    gh("release", "download", tag, "--repo", repo_name(), "--pattern", zip_name, "--dir", folder)
    zip_path = os.path.join(folder, zip_name)
    ids = project_ids(git("show", "%s:%s/%s.toc" % (tag, name, name)), env)
    ours = []
    for h in hosts.split(","):
        if (h, ids.get(h)) in NOT_OURS:
            say("%s: REFUSED, project %s belongs to the original author. Set this addon's own project id." % (h, ids[h]))
        else:
            ours.append(h)
    code = 0 if len(ours) == len(hosts.split(",")) else 1
    if ours:
        notes = git("show", "%s:docs/release-notes-%s.md" % (tag, ver), check=False)
        changelog = os.path.join(folder, "changelog.md")
        with open(changelog, "w", encoding="utf-8") as fh:
            fh.write(notes if notes is not None else rel["body"])
        args = ["--zip", zip_path, "--version", ver, "--changelog", changelog, "--hosts", ",".join(ours)]
        code = run(PY, "tools/upload-hosts.py", *args, *(["--beta"] if rel["isPrerelease"] else []), *([] if yes else ["--dry-run"]),
                   env=env) or code
    if env.get("RELEASE_JSON") == "on":
        # WowUp reads release.json to match the zip to the game
        out = os.path.join(folder, "wowup", "release.json")
        os.makedirs(os.path.dirname(out))
        code = run(PY, "tools/upload-hosts.py", "--zip", zip_path, "--version", ver, "--release-json", out, env=env) or code
        if yes and os.path.isfile(out):
            gh("release", "upload", tag, out, "--repo", repo_name(), "--clobber")
    return code


def send_discord(rel_path, folder, env, yes):
    message = os.path.join(folder, "message.json")
    if run(PY, "tools/discord-release-message.py", rel_path, message, env=env):
        return 1
    with open(message, "rb") as fh:
        data = fh.read()
    if not yes:
        say(json.loads(data.decode("utf-8")).get("content", ""))
        return 0
    return post_to_discord(data, env["DISCORD_RELEASES_WEBHOOK"])


def release(tag, only, hosts, yes):
    env = secrets()
    parts = [p.strip() for p in only.split(",") if p.strip()]
    bad = [p for p in parts if p not in ("hosts", "discord", "info", "site")]
    bad += [h for h in hosts.split(",") if h not in ("curseforge", "wago", "wowi")]
    if bad:
        raise Stop("unknown: %s" % ", ".join(bad))
    code = 0
    with tempfile.TemporaryDirectory(prefix="wuber-release-") as folder:
        rel, path = read_release(tag, folder)
        say("%s of %s: %s" % (tag, repo_name(), "SENDING" if yes else "a dry run, nothing is sent (--yes sends it)"))
        for part in parts:
            say("\n== %s" % part)
            if part == "hosts":
                code = send_hosts(tag, rel, folder, env, yes, hosts) or code
            elif part == "discord":
                if yes and not env.get("DISCORD_RELEASES_WEBHOOK"):
                    say("skipped: DISCORD_RELEASES_WEBHOOK is not set")
                else:
                    code = send_discord(path, folder, env, yes) or code
            elif part == "info":
                if not env.get("DISCORD_BOT_TOKEN"):
                    say("skipped: DISCORD_BOT_TOKEN is not set")
                else:
                    code = run(PY, "tools/discord-info-update.py", path, *([] if yes else ["--dry-run"]), env=env) or code
            else:
                built = build_site(env)
                code = built or code
                if not built and yes:
                    code = publish_site() or code
    say("\nlocal-ci: release %s: %s" % (tag, "FAIL (see above)" if code else "done" if yes else "dry run done"))
    return 1 if code else 0


def discord_fix(tag, yes):
    env = secrets()
    env["WEBHOOK"] = env.get("DISCORD_RELEASES_WEBHOOK", "")
    with tempfile.TemporaryDirectory(prefix="wuber-release-") as folder:
        _, path = read_release(tag, folder)
        return run(PY, "tools/discord-release-edit.py", path, *([] if yes else ["--dry-run"]), env=env)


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
    n = sub.add_parser("nightly")
    n.add_argument("--jobs", type=int)
    n.add_argument("--status", action="store_true")
    r = sub.add_parser("record-map")
    r.add_argument("--jobs", type=int)
    s = sub.add_parser("site")
    s.add_argument("--publish", action="store_true")
    p = sub.add_parser("release")
    p.add_argument("tag")
    p.add_argument("--only", default="hosts,discord,info,site")
    p.add_argument("--hosts", default="curseforge,wago,wowi")
    p.add_argument("--yes", action="store_true")
    f = sub.add_parser("discord-fix")
    f.add_argument("tag")
    f.add_argument("--yes", action="store_true")
    return ap


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8", errors="replace")
    a = parser().parse_args(argv)
    try:
        if a.what == "doctor":
            return doctor()
        if a.what == "check":
            return check(a.commit, a.base, a.event, a.only, a.jobs, a.list, a.status, not a.no_fetch, a.keep)
        if a.what == "nightly":
            return nightly(a.jobs, a.status)
        if a.what == "record-map":
            return record_map(a.jobs)
        if a.what == "site":
            code = build_site(secrets())
            return code or (publish_site() if a.publish else 0)
        if a.what == "release":
            return release(a.tag, a.only, a.hosts, a.yes)
        return discord_fix(a.tag, a.yes)
    except Stop as e:
        say("local-ci: %s" % e)
        return 2
    except KeyboardInterrupt:
        say("local-ci: stopped")
        return 130


if __name__ == "__main__":
    sys.exit(main())
