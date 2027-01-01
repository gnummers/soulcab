#!/usr/bin/env python3
"""Tests of tools/local-ci.py: every check of the old GitHub workflows is there once, a red check is never lost, and nothing goes out
without --yes or to the original author's listing. Standard library only, no network."""
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import nullcontext, redirect_stdout
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("local_ci", os.path.join(HERE, "local-ci.py"))
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)


def quiet(f, *a, **k):
    out = io.StringIO()
    with redirect_stdout(out):
        return f(*a, **k), out.getvalue()


def argvs(jobs):
    return [s.argv for j in jobs for s in j.steps]


class Jobs(unittest.TestCase):
    def plan(self, event="push", head="main"):
        return C.Plan(event, HERE, "main" if event == "pull_request" else "", head)

    def test_every_shard_once(self):
        jobs = C.suite_jobs(self.plan(), "bash")
        self.assertEqual([a[2:] for a in argvs(jobs)], [[str(k), "72"] for k in range(1, 73)])
        self.assertEqual({len(s.env) for j in jobs for s in j.steps}, {0}, "main and releases run without the shorter tests")

    def test_an_ordinary_pull_request_is_lighter_and_a_release_is_not(self):
        for head, light in (("claude/x", True), ("release/3.0.0", False)):
            p = self.plan("pull_request", head)
            self.assertEqual("WUBER_PR_DIET" in C.suite_jobs(p, "bash")[0].steps[0].env, light)
            shots = [a for a in argvs(C.layout_jobs(p, "lua")) if "--config" in a]
            self.assertEqual(len(shots), 2 if light else 9)
            self.assertEqual(sum(len(j.steps) for j in C.language_jobs(p, "lua", 4)), 10 if light else 13)

    def test_every_window_sweep_and_language(self):
        jobs = C.layout_jobs(self.plan(), "lua")
        self.assertEqual(len(jobs), 10)
        sweeps = [a[a.index("--sizes") + 1] for a in argvs(jobs) if "--sizes" in a]
        self.assertEqual(sorted(sweeps), sorted(["0.6", "0.75", "0.85", "1", "1.15", "1.3", "1.6", "named", "drive"]))
        self.assertEqual(sorted(l for _, ls in C.LANGUAGES for l in ls.split(",")),
                         sorted("deDE frFR esES esMX ptBR ruRU koKR zhCN zhTW".split()))

    def test_every_script_a_job_names_is_there(self):
        root = os.path.dirname(HERE)
        p = self.plan("pull_request", "claude/x")
        with mock.patch.object(C, "base_copy", lambda plan, path: path):
            jobs = [C.quick_job(C.Plan("pull_request", root, C.V3_BASE, "claude/x", {"title": "", "body": "", "actor": ""}), "lua"),
                    C.changed_job(p, "lua", "bash", 2)]
        jobs += C.suite_jobs(p, "bash") + C.layout_jobs(p, "lua") + C.language_jobs(p, "lua", 2) + C.record_jobs("bash")
        for a in argvs(jobs):
            self.assertTrue(os.path.isfile(os.path.join(root, a[1])), a[1])

    def test_the_temporary_files_go_where_the_setting_says(self):
        # (not as Windows: the folder this test gets is called tmp..., which is refused there)
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ), mock.patch.object(tempfile, "tempdir", None), \
                mock.patch.object(C, "WINDOWS", False):
            there = os.path.join(d, "other")
            C.use_temp(there)
            self.assertEqual(tempfile.gettempdir(), there)
            env = C.test_env(self.plan(), "lua5.1")
            self.assertEqual({env[k] for k in ("TMPDIR", "TEMP", "TMP")}, {there})

    def test_a_temp_folder_that_tar_would_misread_is_refused(self):
        with mock.patch.object(C, "WINDOWS", True), mock.patch.object(C.os.path, "abspath", lambda p: p), \
                mock.patch.dict(os.environ), mock.patch.object(C.os, "makedirs"), mock.patch.object(tempfile, "tempdir", None):
            for name, ok in (("temp", False), ("7", False), ("Temp", True), ("scratch", True), ("wuber-ci", True)):
                path = "X:" + chr(92) + name
                if ok:
                    C.use_temp(path)
                else:
                    with self.assertRaises(C.Stop):
                        C.use_temp(path)
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(os.path.basename(C.own_temp({}, os.path.join(d, "tree"))["TEMP"]), "scratch")

    def test_choose(self):
        jobs = C.suite_jobs(self.plan(), "bash") + C.layout_jobs(self.plan(), "lua")
        self.assertEqual([j.name for j in C.choose(jobs, "suite-7,layout-extra")], ["suite-7", "layout-extra"])
        self.assertEqual(len(C.choose(jobs, "layout")), 10)
        with self.assertRaises(C.Stop):
            C.choose(jobs, "suit")

    def test_a_commit_whose_branch_is_not_known_gets_every_check(self):
        p = self.plan("pull_request", "")
        self.assertEqual(len(C.layout_jobs(p, "lua")), 10)
        self.assertNotIn("WUBER_PR_DIET", C.suite_jobs(p, "bash")[0].steps[0].env)

    def test_the_website_is_checked_when_it_changes(self):
        for changed, there in (("site/index.md", True), ("Wuber/Wuber.toc", True), ("Wuber/Core/A.lua\ntools/x.py", False)):
            with mock.patch.object(C, "git", lambda *a, **k: changed):
                self.assertEqual(bool(C.site_job(self.plan("pull_request", "claude/x"))), there, changed)
                self.assertTrue(C.site_job(self.plan("pull_request", "release/3.0.0")))
        self.assertTrue(C.site_job(self.plan()))

    def test_the_checks_are_not_handed_a_token(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"CF_API_KEY": "x", "GH_TOKEN": "x", "GITHUB_REF": "x"}):
            env = C.test_env(C.Plan("pull_request", d, "main", "claude/x"), "lua5.1")
            self.assertEqual(env["TZ"], "UTC0")
            for k in C.TOKENS + ("GITHUB_REF",):
                self.assertNotIn(k, env)
            with open(env["GITHUB_EVENT_PATH"]) as fh:
                self.assertEqual(json.load(fh)["pull_request"]["base"]["ref"], "main")


class Running(unittest.TestCase):
    def job(self, name, code, cores=1, **kw):
        return C.Job(name, [C.Step(name, [sys.executable, "-c", code], **kw)], cores=cores, minutes=1)

    def run_all(self, jobs, slots=2):
        with tempfile.TemporaryDirectory() as d:
            return quiet(C.run_all, jobs, d, dict(os.environ), d, slots)

    def test_one_red_job_is_red(self):
        jobs = [self.job("a", "pass"), self.job("b", "print('the reason'); raise SystemExit(3)"), self.job("c", "pass", cores=9)]
        good, said = self.run_all(jobs)
        self.assertFalse(good)
        self.assertEqual([j.code for j in jobs], [0, 3, 0])
        self.assertIn("the reason", said)

    def test_all_green_and_a_warning(self):
        self.assertTrue(self.run_all([self.job("a", "pass"), self.job("w", "raise SystemExit(1)", optional=True)])[0])

    def test_a_program_that_is_not_there_is_red(self):
        job = C.Job("x", [C.Step("x", ["no-such-program-here"])])
        self.assertFalse(self.run_all([job])[0])

    def test_a_job_over_its_time_is_stopped_and_red(self):
        job = self.job("slow", "import time; time.sleep(60)")
        job.minutes = 1 / 60
        self.assertFalse(self.run_all([job])[0])
        self.assertEqual(job.code, 124)


    def test_the_stop_file_ends_what_is_running(self):
        with tempfile.TemporaryDirectory() as d:
            stop = os.path.join(d, "stop")
            open(stop, "w").close()
            began = time.time()
            try:
                with self.assertRaises(KeyboardInterrupt):
                    quiet(C.run_all, [self.job("slow", "import time; time.sleep(60)")], d, dict(os.environ), d, 1, stop)
                with open(os.path.join(d, "slow.txt")) as fh:
                    self.assertIn("== exit", fh.read(), "the job had not finished with its log yet")
            finally:
                C.STOPPING.clear()
            self.assertLess(time.time() - began, 30)

    @unittest.skipIf(os.name == "nt", "Windows ends the tree with taskkill")
    def test_ending_a_job_ends_what_it_started_too(self):
        # like `timeout`: a child in a process group of its own, whose parent is gone already
        code = ("import subprocess, sys; p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'], "
                "preexec_fn=lambda: __import__('os').setpgid(0, 0), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); print(p.pid)")
        parent = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, text=True, start_new_session=True)
        child = int(parent.communicate()[0])
        self.assertIn(child, C.session_of(parent.pid))
        C.end_tree(parent)
        self.assertFalse([p for p in C.session_of(parent.pid) if not self.zombie(p)])

    @staticmethod
    def zombie(pid):
        return "Z" in subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True).stdout


class Tree(unittest.TestCase):
    """A repository of its own with a base and a branch."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = os.path.join(tmp.name, "repo")
        os.makedirs(self.d)
        patch = mock.patch.object(C, "ROOT", self.d)
        patch.start()
        self.addCleanup(patch.stop)
        # (git's own default for cwd was bound when the module was read)
        old = C.git
        patch = mock.patch.object(C, "git", lambda *a, cwd=self.d, check=True: old(*a, cwd=cwd, check=check))
        patch.start()
        self.addCleanup(patch.stop)
        self.g("init", "-q", "-b", "main")
        self.put("a.txt", "one\n")
        self.g("checkout", "-q", "-b", "work")
        self.put("b.txt", "two\n")
        self.work = self.g("rev-parse", "HEAD")
        self.g("checkout", "-q", "main")
        self.put("c.txt", "three\n")
        self.base = self.g("rev-parse", "HEAD")

    def g(self, *a):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t", *a], cwd=self.d, check=True, capture_output=True, text=True).stdout.strip()

    def put(self, name, text):
        with open(os.path.join(self.d, name), "w") as fh:
            fh.write(text)
        self.g("add", "-A")
        self.g("commit", "-q", "-m", name)

    def test_a_pull_request_tests_the_merge_and_leaves_nothing_behind(self):
        with C.tested_tree("pull_request", self.work, self.base) as tree:
            self.assertEqual({"a.txt", "b.txt", "c.txt"}, {f for f in os.listdir(tree) if f.endswith(".txt")})
            self.assertEqual(C.git("rev-parse", "HEAD^1", cwd=tree), self.base)
            self.assertEqual(C.git("rev-parse", "HEAD^2", cwd=tree), self.work)
            left = os.path.join(C.own_temp({}, tree)["TEMP"], "left")
            open(left, "w").close()
            os.chmod(left, 0o400)
        self.assertFalse(os.path.exists(os.path.dirname(tree)))
        self.assertEqual(len(self.g("worktree", "list").splitlines()), 1)

    def test_a_branch_that_does_not_merge_says_so(self):
        self.put("b.txt", "other\n")
        with self.assertRaisesRegex(C.Stop, "does not merge"):
            with C.tested_tree("pull_request", self.work, self.g("rev-parse", "HEAD")):
                pass

    def test_only_a_whole_pass_of_the_commit_counts_for_the_nightly_run(self):
        self.assertFalse(C.passed_whole(self.work))
        C.remember(self.work, self.base, "pull_request", 1)
        self.assertFalse(C.passed_whole(self.work))
        C.remember(self.work, self.base, "push", 1)
        self.assertTrue(C.passed_whole(self.work))

    def test_the_addon_folder_is_found_by_its_toc(self):
        os.makedirs(os.path.join(self.d, "NewName"))
        self.put("NewName/NewName.toc", "## X-Curse-Project-ID: 7\n")
        self.g("tag", "v1.2.3")
        self.assertEqual(C.addon_name("v1.2.3"), "NewName")

    def origin(self):
        origin = self.d + "-origin.git"
        self.g("init", "-q", "--bare", "-b", "main", origin)
        self.g("remote", "add", "origin", origin)
        self.g("push", "-q", "origin", "main", "work")
        env = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t"}
        for p in (mock.patch.dict(os.environ, env), mock.patch.object(C, "repo_name", lambda: "o/r")):
            p.start()
            self.addCleanup(p.stop)
        return origin

    def test_the_website_is_one_more_commit_on_its_branch(self):
        origin = self.origin()
        site = os.path.join(self.d, "_site")
        os.makedirs(site)
        for text in (b"one\r\n", b"two\r\n", b"two\r\n"):
            with open(os.path.join(site, "index.html"), "wb") as fh:
                fh.write(text)
            self.assertEqual(quiet(C.publish_site, site, self.base)[0], 0)
        self.assertEqual(self.g("--git-dir", origin, "rev-list", "--count", "gh-pages"), "2")
        self.assertEqual(self.g("--git-dir", origin, "ls-tree", "--name-only", "gh-pages").split(), [".nojekyll", "index.html"])
        self.assertEqual(self.g("status", "--porcelain", "--untracked-files=no"), "", "the checkout's own index is untouched")

    def test_the_websites_own_domain_is_kept(self):
        origin = self.origin()
        self.g("checkout", "-q", "-b", "gh-pages")
        self.put("CNAME", "example.invalid\n")
        self.g("push", "-q", "origin", "gh-pages")
        self.g("checkout", "-q", "main")
        site = os.path.join(self.d, "_site")
        os.makedirs(site)
        quiet(C.publish_site, site, self.base)
        self.assertEqual(self.g("--git-dir", origin, "show", "gh-pages:CNAME"), "example.invalid")

    def test_only_main_is_published_never_the_checkout(self):
        origin = self.origin()
        self.g("checkout", "-q", "work")
        with open(os.path.join(self.d, "a.txt"), "w") as fh:
            fh.write("not committed\n")

        def build(env, tree=None):
            os.makedirs(os.path.join(tree, "_site"))
            for f in os.listdir(tree):
                if f.endswith(".txt"):
                    shutil.copy(os.path.join(tree, f), os.path.join(tree, "_site", f))
            return 0
        with mock.patch.object(C, "build_site", build), mock.patch.object(C, "secrets", dict):
            self.assertEqual(quiet(C.site, True)[0], 0)
        self.assertEqual(self.g("--git-dir", origin, "ls-tree", "--name-only", "gh-pages").split(), [".nojekyll", "a.txt", "c.txt"])
        self.assertEqual(self.g("--git-dir", origin, "show", "gh-pages:a.txt"), "one")

    def test_the_branch_and_base_are_those_of_the_commit_not_of_the_checkout(self):
        self.origin()
        self.g("branch", "release/1.0.0", self.work)
        self.g("checkout", "-q", "-b", "long")
        self.put("l.txt", "l\n")
        self.g("push", "-q", "origin", "long")
        self.put("m.txt", "m\n")
        grown = self.g("rev-parse", "HEAD")
        self.g("checkout", "-q", "main")
        self.assertEqual(C.branch_of(self.work, self.work), "release/1.0.0")
        self.assertEqual(C.branch_of(self.g("rev-parse", "work^"), self.g("rev-parse", "work^")), "")
        with mock.patch.object(C, "long_branches", lambda: ["long"]):
            self.assertEqual(C.base_of("x", grown), "long")
            self.assertEqual(C.base_of("x", self.work), "main")

    def checked(self, facts, *args, **kw):
        """check() up to where the worktree would be made."""
        self.origin()
        self.g("config", "user.email", self.mail)
        with mock.patch.object(C, "need_tools", lambda: ("lua", "bash")), mock.patch.object(C, "pull_request_facts", lambda *a: facts), \
                mock.patch.object(C, "released_versions", lambda: None), mock.patch.object(C, "long_branches", list), \
                mock.patch.object(C, "set_status") as said, mock.patch.object(C, "gh", lambda *a, **k: None), \
                mock.patch.object(C, "tested_tree", side_effect=C.Stop("reached the tree")):
            with self.assertRaises(C.Stop) as stop:
                quiet(C.check, *args, **kw)
        return str(stop.exception), said.call_count

    mail = "t"

    def test_a_branch_with_somebody_elses_commits_needs_trust_too(self):
        self.mail = "me"
        self.assertIn("commits of t", self.checked(self.FACTS, self.work)[0])

    def test_without_gh_a_commit_from_nowhere_needs_trust(self):
        self.origin()
        self.g("config", "user.email", "t")
        self.g("checkout", "-q", "work")
        self.put("n.txt", "n\n")
        new = self.g("rev-parse", "HEAD")
        with mock.patch.object(C, "gh", lambda *a, **k: None):
            C.refuse_strangers(self.base, self.work, False)  # on a branch of origin
            C.refuse_strangers(new, new, False)              # adds nothing to the base
            C.refuse_strangers(self.base, new, True)
            with self.assertRaisesRegex(C.Stop, "gh gives no answer"):
                C.refuse_strangers(self.base, new, False)
        with mock.patch.object(C, "gh", lambda *a, **k: "me\n"):
            C.refuse_strangers(self.base, new, False)

    def test_your_own_and_claudes_commits_need_none(self):
        login = lambda *a, **k: "Me\n"
        for mail, own in (("7+me" + chr(64) + "users.noreply.github.com", True), ("noreply" + chr(64) + "anthropic.com", True),
                          ("7+you" + chr(64) + "users.noreply.github.com", False)):
            self.g("commit", "-q", "--allow-empty", "--author", "A <%s>" % mail, "-m", "x")
            with mock.patch.object(C, "gh", login):
                self.assertEqual(C.strangers("HEAD~1", "HEAD"), [] if own else ["A"])

    def runs(self, facts, statuses, red=(), **kw):
        """check() with every job a stand-in: its exit code, and the steps that ran."""
        ran = []

        def run_all(jobs, *a):
            ran.extend(st.name for j in jobs for st in j.steps)
            for j in jobs:
                j.code = int(j.name in red)
            return not [j for j in jobs if j.code]
        job = lambda name: C.Job(name, [C.Step(name, ["x"])])
        with mock.patch.object(C, "need_tools", lambda: ("lua", "bash")), mock.patch.object(C, "pull_request_facts", lambda *a: facts and dict(facts)), \
                mock.patch.object(C, "released_versions", lambda: None), mock.patch.object(C, "gh", lambda *a, **k: None), \
                mock.patch.object(C, "long_branches", list), \
                mock.patch.object(C, "scope", lambda *a: (True, False, False, "")), mock.patch.object(C, "quick_job", lambda *a: job("quick")), \
                mock.patch.object(C, "suite_jobs", lambda *a: [job("suite-1")]), \
                mock.patch.object(C, "site_job", lambda *a: None), mock.patch.object(C, "run_all", run_all), \
                mock.patch.object(C, "set_status", side_effect=statuses) as said:
            code = quiet(C.check, self.work, branch="work", **kw)[0]
        return code, ran, [c[0][1] for c in said.call_args_list]

    OF_THE_PULL_REQUEST = ["quick", "Pull request scope check", "No safety test may go (tests/safety-tests.txt)"]

    def test_a_pass_is_not_lost_when_github_does_not_take_it(self):
        self.origin()
        self.g("config", "user.email", "t")
        code, ran, _ = self.runs(self.FACTS, [None, C.Stop("down")], status=True)
        self.assertEqual((code, ran[-1]), (2, "suite-1"))
        self.assertEqual(self.runs(self.FACTS, [None, None], status=True), (0, self.OF_THE_PULL_REQUEST, ["pending", "success"]))

    def test_red_is_red_also_when_github_does_not_take_it(self):
        self.origin()
        self.g("config", "user.email", "t")
        for red in ("quick", "suite-1"):
            self.assertEqual(self.runs(self.FACTS, [None, C.Stop("down")], red=(red,), status=True)[0], 1)

    def test_a_pass_from_before_the_pull_request_does_not_cover_its_text(self):
        self.origin()
        self.g("config", "user.email", "t")
        code, ran, _ = self.runs(None, [])
        self.assertEqual(code, 0)
        self.assertNotIn("Pull request scope check", ran)
        code, ran, posted = self.runs(self.FACTS, [None, None], red=("changed",), status=True)
        self.assertEqual((code, ran, posted), (1, self.OF_THE_PULL_REQUEST, ["pending", "failure"]))

    def test_the_test_map_of_somebody_else_needs_trust_too(self):
        self.origin()
        self.g("config", "user.email", "me")
        self.g("checkout", "-q", "work")
        with mock.patch.object(C, "need_tools", lambda: ("lua", "bash")), mock.patch.object(C, "released_versions", lambda: None), \
                mock.patch.object(C, "long_branches", list), mock.patch.object(C, "gh", lambda *a, **k: None), \
                mock.patch.object(C, "tested_tree", side_effect=C.Stop("reached the tree")):
            for trust, said in ((False, "commits of t"), (True, "reached")):
                with self.assertRaisesRegex(C.Stop, said):
                    C.record_map(trust=trust)

    def test_a_long_branch_from_before_this_script(self):
        names = lambda tree: [s.name for s in C.quick_job(C.Plan("push", tree), "lua").steps]
        self.assertNotIn("Local CI's own tests", names(self.d))
        self.assertIn("Local CI's own tests", names(os.path.dirname(HERE)))

    FACTS = {"title": "", "body": "", "labels": [], "actor": "a", "base": "main", "head": "work", "number": 5, "repo": "o/r", "fork": False, "other": False}

    def test_somebody_elses_pull_request_needs_trust(self):
        theirs = dict(self.FACTS, repo="stranger/r", fork=True)
        said, posted = self.checked(theirs, self.work, status=True)
        self.assertIn("--trust", said)
        self.assertEqual(posted, 0)

    def test_with_trust_it_runs(self):
        self.assertIn("reached", self.checked(dict(self.FACTS, repo="stranger/r", fork=True), self.work, trust=True)[0])

    def test_no_status_without_the_pull_request(self):
        said, posted = self.checked(None, self.work, status=True)
        self.assertIn("needs the open pull request", said)
        self.assertEqual(posted, 0)

    def test_no_status_from_a_push_run_of_a_branch(self):
        self.assertIn("--event push", self.checked(self.FACTS, self.work, status=True, event="push")[0])


class Facts(unittest.TestCase):
    def pr(self, sha="abc", state="open", repo="me/wuber", base="main"):
        return {"title": "t", "body": None, "labels": [], "user": {"login": "u"}, "number": 5, "state": state, "base": {"ref": base},
                "head": {"ref": "release/3.0.0", "sha": sha, "repo": repo and {"full_name": repo}}}

    def facts(self, by_commit, by_branch=(), base=None):
        def gh(*a, **k):
            return json.dumps(list(by_commit if a[1].endswith("/pulls") and "/commits/" in a[1] else by_branch))
        with mock.patch.object(C, "gh", gh), mock.patch.object(C, "repo_name", lambda: "me/wuber"):
            return C.pull_request_facts("x", "abc", base)

    def test_found_by_its_commit_also_from_a_fork(self):
        self.assertEqual((self.facts([self.pr()])["head"], self.facts([self.pr()])["fork"]), ("release/3.0.0", False))
        self.assertTrue(self.facts([self.pr(repo="stranger/wuber")])["fork"])
        self.assertTrue(self.facts([self.pr(repo=None)])["fork"], "its repository was deleted")

    def test_somebody_elses_is_seen_whatever_its_base_and_newest_commit(self):
        for theirs in (self.pr(repo="stranger/wuber", base="long"), self.pr(repo="stranger/wuber", sha="def")):
            got = self.facts([theirs], base="main") if theirs["base"]["ref"] == "long" else self.facts([theirs])
            self.assertEqual((got["fork"], got["other"]), (True, True))
        got = self.facts([self.pr(repo="stranger/wuber", base="long"), self.pr()], base="main")
        self.assertEqual((got["fork"], got["other"], got["base"]), (True, False, "main"))

    def test_the_status_is_tried_again(self):
        with mock.patch.object(C, "gh", side_effect=[None, None, "{}"]) as gh, mock.patch.object(C, "repo_name", lambda: "o/r"), \
                mock.patch.object(C.time, "sleep"):
            C.set_status("abc", "success", "x")
        self.assertEqual(gh.call_count, 3)

    def test_a_renamed_repository_is_still_your_own(self):
        ours, theirs = self.pr(repo="me/newname"), self.pr(repo="stranger/wuber")
        for pr in (ours, theirs):
            pr["base"]["repo"] = {"full_name": "me/newname"}
        self.assertEqual([self.facts([pr])["fork"] for pr in (ours, theirs)], [False, True])

    def test_not_a_closed_one_or_one_that_only_contains_it(self):
        self.assertIsNone(self.facts([self.pr(state="closed"), self.pr(sha="def")]))
        self.assertEqual(self.facts([], [self.pr(sha="def")])["number"], 5, "the branch's, before the last push")


class Release(unittest.TestCase):
    REL = {"name": "x 1.2.3", "tagName": "v1.2.3", "body": "b", "url": "u", "isDraft": False, "isPrerelease": False}

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.kept = tmp.name

    def release(self, yes, toc, env=None, parts="hosts,discord,info", fail=None, again=False, answer=0):
        """What would have been started, and what was said."""
        ran, posted = [], []

        def run(*argv, env=None, cwd=None):
            self.assertEqual(cwd, "main-tree", "only the scripts of main")
            ran.append([str(a) for a in argv[1:]])
            if "discord-release-message" in str(argv[1]):
                with open(argv[3], "w") as fh:
                    json.dump({"content": "out now"}, fh)
            if "--release-json" in argv:
                open(argv[-1], "w").close()
            return answer if "--hosts" in argv else 0

        def gh(*a, **k):
            if fail and a[:2] == ("release", "upload"):
                raise C.Stop(fail)
            return json.dumps(self.REL)

        def git(*a, **k):
            return toc if a[0] == "show" and a[1].endswith(".toc") else "notes"
        with mock.patch.object(C, "run", run), mock.patch.object(C, "git", git), mock.patch.object(C, "secrets", lambda: dict(env or {})), \
                mock.patch.object(C, "gh", gh), mock.patch.object(C, "repo_name", lambda *a: "o/r"), \
                mock.patch.object(C, "addon_name", lambda tag: "New"), mock.patch.object(C, "results_dir", lambda: self.kept), \
                mock.patch.object(C, "main_tree", lambda: nullcontext(("main-tree", "abc"))), \
                mock.patch.object(C, "post_to_discord", lambda data, hook: posted.append(hook) or answer):
            code, said = quiet(C.release, "v1.2.3", parts, "curseforge,wago,wowi", yes, again)
        return code, ran, posted, said

    TOKENS = {"DISCORD_RELEASES_WEBHOOK": "hook", "DISCORD_BOT_TOKEN": "bot"}

    def test_without_yes_nothing_is_sent(self):
        code, ran, posted, _ = self.release(False, "## X-Curse-Project-ID: 7\n", self.TOKENS)
        self.assertEqual((code, posted), (0, []))
        for argv in ran:
            if "message" not in argv[0]:
                self.assertIn("--dry-run", argv)

    def test_with_yes_it_is_sent(self):
        code, ran, posted, _ = self.release(True, "## X-Curse-Project-ID: 7\n", self.TOKENS)
        self.assertEqual((code, posted), (0, ["hook"]))
        self.assertFalse(any("--dry-run" in a for a in ran))

    def test_never_to_the_original_authors_listing(self):
        for toc, env in (("## X-Curse-Project-ID: 1813140\n", {}), ("", {"CURSE_PROJECT_ID": "1813140"})):
            code, ran, _, said = self.release(True, toc, env, "hosts")
            self.assertEqual(code, 1)
            self.assertIn("REFUSED", said)
            self.assertEqual([a[a.index("--hosts") + 1] for a in ran], ["wago", "wowi"])

    def test_one_part_that_breaks_stops_no_other_and_nothing_goes_out_twice(self):
        env = dict(self.TOKENS, CF_API_KEY="k", RELEASE_JSON="on")
        toc = "## X-Curse-Project-ID: 7\n"

        def uploads(ran):
            return [a for a in ran if "--hosts" in a and "curseforge" in a]
        code, ran, posted, said = self.release(True, toc, env, fail="gh broke")
        self.assertEqual((code, len(uploads(ran)), posted), (1, 1, ["hook"]))
        self.assertIn("gh broke", said)
        code, ran, posted, said = self.release(True, toc, env)
        self.assertEqual((code, uploads(ran), posted), (0, [], []))
        self.assertIn("already sent", said)
        code, ran, posted, _ = self.release(True, toc, env, again=True)
        self.assertEqual((code, len(uploads(ran)), posted), (0, 1, ["hook"]))

    def test_what_got_no_answer_is_only_sent_again_on_request(self):
        toc = "## X-Curse-Project-ID: 7\n"
        env = dict(self.TOKENS, CF_API_KEY="k")
        code, ran, posted, _ = self.release(True, toc, env, answer=C.LOST)
        self.assertEqual((code, posted), (1, ["hook"]))
        code, ran, posted, said = self.release(True, toc, env)
        self.assertEqual((code, [a for a in ran if "curseforge" in a], posted), (0, [], []))
        self.assertIn("no answer came", said)
        self.assertEqual(self.release(True, toc, env, "discord", again=True)[2], ["hook"])
        code, ran, _, said = self.release(True, toc, env)
        self.assertEqual([a for a in ran if "curseforge" in a], [], "--again for one part forgets no other")
        self.assertIn("discord: already sent", said)

    def test_a_pre_release_is_not_called_sent_to_wowinterface(self):
        env = {"WOWI_API_TOKEN": "k", "WOWI_ADDON_ID": "7"}
        with mock.patch.dict(self.REL, isPrerelease=True):
            self.assertFalse([a for a in self.release(True, "", env, "hosts")[1] if "wowi" in a])
        self.assertTrue([a for a in self.release(True, "", env, "hosts")[1] if "wowi" in a])

    def test_a_site_without_its_token_is_not_called_sent(self):
        toc = "## X-Curse-Project-ID: 7\n"
        self.release(True, toc, {}, "hosts")
        ran = self.release(True, toc, {"CF_API_KEY": "k"}, "hosts")[1]
        self.assertTrue([a for a in ran if "curseforge" in a])

    def test_a_draft_or_an_odd_tag_is_refused(self):
        with self.assertRaises(C.Stop):
            C.read_release("streamer-kit-1", "")
        with mock.patch.dict(self.REL, isDraft=True), self.assertRaisesRegex(C.Stop, "draft"):
            self.release(True, "")

    def test_a_lost_answer_is_never_posted_twice(self):
        for error, tries in ((C.urllib.error.URLError("reset"), 1), (C.http.client.IncompleteRead(b""), 1),
                             (C.urllib.error.HTTPError("secret", 503, "", {}, None), 3)):
            with mock.patch.object(C.urllib.request, "urlopen", side_effect=error) as sent, mock.patch.object(C.time, "sleep"):
                code, said = quiet(C.post_to_discord, b"{}", "https://example.invalid/secret")
            self.assertEqual((code, sent.call_count), (C.LOST if tries == 1 else 1, tries))
            self.assertNotIn("secret", said)

    def test_origin_not_the_fork_parent(self):
        for url in ("https://github.com/me/wuber.git", "git" + chr(64) + "github.com:me/wuber.git", "https://github.com/me/wuber",
                    "ssh://git" + chr(64) + "github.com:22/me/wuber.git"):
            self.assertEqual(C.repo_name(url), "me/wuber")
        with mock.patch.object(C, "ssh_host", lambda name: {"github-work": "github.com"}.get(name, name)):
            self.assertEqual(C.repo_name("git" + chr(64) + "github-work:me/wuber.git"), "me/wuber")
            for url in ("https://notgithub.com/me/wuber", "git" + chr(64) + "gitlab.com:me/wuber.git"):
                with self.assertRaises(C.Stop):
                    C.repo_name(url)


class GitBash(unittest.TestCase):
    def test_found_beside_a_git_in_a_folder_of_its_own(self):
        with tempfile.TemporaryDirectory() as d:
            for f in ("bin", "usr/bin", "cmd", "mingw64/libexec/git-core"):
                os.makedirs(os.path.join(d, "Tools", "Git", f))
            for f in ("bin", "usr/bin"):
                open(os.path.join(d, "Tools", "Git", f, "bash.exe"), "w").close()
            home = os.path.join(d, "Tools", "Git")
            said = mock.Mock(stdout=os.path.join(home, "mingw64", "libexec", "git-core") + "\n")
            with mock.patch.object(C, "WINDOWS", True), mock.patch.dict(os.environ, {"WUBER_BASH": ""}), \
                    mock.patch.object(C.shutil, "which", lambda n: os.path.join(d, "shims", "git.exe")), \
                    mock.patch.object(C.subprocess, "run", lambda *a, **k: said):
                self.assertEqual(C.bash_path(), os.path.join(home, "bin", "bash.exe"))


if __name__ == "__main__":
    unittest.main(verbosity=1)
