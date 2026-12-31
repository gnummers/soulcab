#!/usr/bin/env python3
"""Tests of tools/local-ci.py: every check of the old GitHub workflows is there once, a red check is never lost, and nothing goes out
without --yes or to the original author's listing. Standard library only, no network."""
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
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

    def test_choose(self):
        jobs = C.suite_jobs(self.plan(), "bash") + C.layout_jobs(self.plan(), "lua")
        self.assertEqual([j.name for j in C.choose(jobs, "suite-7,layout-extra")], ["suite-7", "layout-extra"])
        self.assertEqual(len(C.choose(jobs, "layout")), 10)
        with self.assertRaises(C.Stop):
            C.choose(jobs, "suit")

    def test_the_checks_never_see_a_token(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"CF_API_KEY": "x", "GH_TOKEN": "x", "GITHUB_REF": "x"}):
            env = C.test_env(C.Plan("pull_request", d, "main", "claude/x"), "lua5.1")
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
        self.assertFalse(os.path.exists(tree))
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

    def test_the_website_is_one_more_commit_on_its_branch(self):
        origin = self.d + "-origin.git"
        self.g("init", "-q", "--bare", origin)
        self.g("remote", "add", "origin", origin)
        os.makedirs(os.path.join(self.d, "_site"))
        page = os.path.join(self.d, "_site", "index.html")
        env = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t"}
        with mock.patch.dict(os.environ, env), mock.patch.object(C, "repo_name", lambda: "o/r"):
            for text in (b"one\r\n", b"two\r\n", b"two\r\n"):
                with open(page, "wb") as fh:
                    fh.write(text)
                self.assertEqual(quiet(C.publish_site)[0], 0)
        self.assertEqual(self.g("--git-dir", origin, "rev-list", "--count", "gh-pages"), "2")
        self.assertEqual(self.g("--git-dir", origin, "ls-tree", "--name-only", "gh-pages").split(), [".nojekyll", "index.html"])
        self.assertEqual(self.g("status", "--porcelain", "--untracked-files=no"), "", "the checkout's own index is untouched")


class Release(unittest.TestCase):
    REL = {"name": "x 1.2.3", "tagName": "v1.2.3", "body": "b", "url": "u", "isDraft": False, "isPrerelease": False}

    def release(self, yes, toc, env=None, parts="hosts,discord,info"):
        """What would have been started, and what was said."""
        ran, posted = [], []

        def run(*argv, env=None):
            ran.append([str(a) for a in argv[1:]])
            if "discord-release-message" in str(argv[1]):
                with open(argv[3], "w") as fh:
                    json.dump({"content": "out now"}, fh)
            return 0

        def git(*a, **k):
            return toc if a[0] == "show" and a[1].endswith(".toc") else "notes"
        with mock.patch.object(C, "run", run), mock.patch.object(C, "git", git), mock.patch.object(C, "secrets", lambda: dict(env or {})), \
                mock.patch.object(C, "gh", lambda *a, **k: json.dumps(self.REL)), mock.patch.object(C, "repo_name", lambda *a: "o/r"), \
                mock.patch.object(C, "addon_name", lambda tag: "New"), \
                mock.patch.object(C, "post_to_discord", lambda data, hook: posted.append(hook) or 0):
            code, said = quiet(C.release, "v1.2.3", parts, "curseforge,wago,wowi", yes)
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
            self.assertEqual([a[a.index("--hosts") + 1] for a in ran], ["wago,wowi"])

    def test_a_draft_or_an_odd_tag_is_refused(self):
        with self.assertRaises(C.Stop):
            C.read_release("streamer-kit-1", "")
        with mock.patch.dict(self.REL, isDraft=True), self.assertRaisesRegex(C.Stop, "draft"):
            self.release(True, "")

    def test_a_lost_answer_is_never_posted_twice(self):
        for error, tries in ((C.urllib.error.URLError("reset"), 1), (C.urllib.error.HTTPError("secret", 503, "", {}, None), 3)):
            with mock.patch.object(C.urllib.request, "urlopen", side_effect=error) as sent, mock.patch.object(C.time, "sleep"):
                code, said = quiet(C.post_to_discord, b"{}", "https://example.invalid/secret")
            self.assertEqual((code, sent.call_count), (1, tries))
            self.assertNotIn("secret", said)

    def test_origin_not_the_fork_parent(self):
        for url in ("https://github.com/me/wuber.git", "git" + chr(64) + "github.com:me/wuber.git", "https://github.com/me/wuber"):
            self.assertEqual(C.repo_name(url), "me/wuber")


if __name__ == "__main__":
    unittest.main(verbosity=1)
