"""The long branches (tools/long-branches.txt), for tools/affected/pick.sh, tools/pr-ready.py and tools/local-ci.py."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LONG_BRANCHES = os.path.join(os.path.dirname(HERE), "long-branches.txt")


def long_branches(path=LONG_BRANCHES):
    """The branches that collect pull requests before main (tools/long-branches.txt). Never main or a release branch, whatever
    the file says; no file: none."""
    try:
        with open(path, encoding="utf-8") as fh:
            names = [l.split("#", 1)[0].strip() for l in fh]
    except OSError:
        return []
    return [n for n in names if n and n not in ("main", "master") and not n.startswith("release/")]
