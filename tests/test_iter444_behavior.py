"""Iteration 444 behaviors: a git target whose tracked-file listing fails is refused, never walked.

A scan target holding a ``.git`` entry (directory or gitfile) whose ``git ls-files`` fails --
git not on PATH, a non-zero exit (corrupt index, dangling gitfile) or a timeout -- exits 2
with an ``Error: cannot list the tracked files of git target (<reason>)`` line and an empty
stdout. Before this change those routes silently walked the tree, read a GITIGNORED file
that mentions ``uv.lock`` and reported GAP-020 ABSENT (rc 0) -- a fail-open release gate.
Non-git targets and empty repositories keep the walk.

Black-box: drives the ``radar`` entry point (where PATH matters) or ``cli.main``
in-process, and asserts exit codes, stdout and stderr. Every git fixture is index-only
(``git add``, no commit). Every subprocess call carries a timeout so a hang fails.
"""

from __future__ import annotations

import json
import os
import pathlib
import re
import subprocess
import sys

import pytest

from agent_gap_radar import checks
from agent_gap_radar.cli import main

TESTS = pathlib.Path(__file__).resolve().parent
REPO = TESTS.parent
GAPS = REPO / "gaps"
BIN = pathlib.Path(sys.executable).parent
RADAR = BIN / "radar"
TIMEOUT = 120
PREFIX = "Error: cannot list the tracked files of git target ("
DOC_PREFIX = "cannot list the tracked files of git target"

BAD = "score = 1\n# benchmark\n"
IGN = 'LOCK = "uv.lock"\n'

pytestmark = pytest.mark.skipif(
    subprocess.run(["git", "--version"], capture_output=True, timeout=TIMEOUT).returncode != 0,
    reason="git unavailable",
)


def _git(root: pathlib.Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, timeout=TIMEOUT)


def _make_t(base: pathlib.Path, name: str = "T", *, git: bool = True, ign: bool = True,
            add: bool = True) -> pathlib.Path:
    t = base / name
    t.mkdir()
    (t / "a.py").write_text(BAD, encoding="utf-8")
    if ign:
        (t / ".gitignore").write_text("ign2.py\n", encoding="utf-8")
        (t / "ign2.py").write_text(IGN, encoding="utf-8")
    if git:
        _git(t, "init", "-q")
        if add:
            _git(t, "add", "a.py", *([".gitignore"] if ign else []))
    return t


def _radar(*args: str, path: str | None = None, cwd: pathlib.Path | None = None):
    env = dict(os.environ)
    if path is not None:
        env["PATH"] = path
    return subprocess.run([str(RADAR), *args], capture_output=True, text=True, env=env,
                          cwd=cwd, timeout=TIMEOUT)


def _no_git_path() -> str:
    assert not (BIN / "git").exists(), "the venv bin unexpectedly holds a git executable"
    return str(BIN)


def _last_line(text: str) -> str:
    lines = [ln for ln in text.splitlines() if ln.strip()]
    return lines[-1] if lines else ""


def _inproc(capsys, *argv: str) -> tuple[int, str, str]:
    capsys.readouterr()
    rc = main(list(argv))
    out, err = capsys.readouterr()
    return rc, out, err


def _gap020(doc_text: str) -> dict:
    doc = json.loads(doc_text)
    (finding,) = [f for f in doc["findings"] if f["gap_id"] == "GAP-020"]
    return finding


def _corrupt_index(t: pathlib.Path) -> None:
    (t / ".git" / "index").write_bytes(b"garbage")


def _assert_refused(rc: int, out: str, err: str, reason_start: str = "") -> str:
    assert rc == 2, (rc, out[:300], err)
    assert out == "", out[:300]
    last = _last_line(err)
    assert last.startswith(PREFIX + reason_start), last
    assert "Traceback" not in err
    return last


# --- 1. healthy git target unchanged -------------------------------------------------------

def test_b1_healthy_git_target_reports_present(tmp_path):
    t = _make_t(tmp_path)
    r = _radar("scan", str(t), "--gaps", str(GAPS), "--gap", "GAP-020", "--exit-code")
    assert r.returncode == 1, r.stderr
    assert "PRESENT" in r.stdout and "GAP-020" in r.stdout
    assert r.stderr == ""
    j = _radar("scan", str(t), "--gaps", str(GAPS), "--gap", "GAP-020", "--json")
    assert j.returncode == 0, j.stderr
    f = _gap020(j.stdout)
    assert f["verdict"] == "PRESENT"
    assert not any("ign2.py" in loc for loc in f["locations"])


def test_b1_healthy_git_json_equals_the_tracked_only_tree(tmp_path, capsys):
    """The whole-register --json of a healthy git T equals that of a plain dir holding only
    T's tracked files: the listing ran, so the gitignored file decided nothing."""
    (tmp_path / "g").mkdir()
    (tmp_path / "p").mkdir()
    g = _make_t(tmp_path / "g")
    p = _make_t(tmp_path / "p", git=False, ign=False)
    (p / ".gitignore").write_text("ign2.py\n", encoding="utf-8")
    rc_g, out_g, err_g = _inproc(capsys, "scan", str(g), "--gaps", str(GAPS), "--json")
    rc_p, out_p, err_p = _inproc(capsys, "scan", str(p), "--gaps", str(GAPS), "--json")
    assert (rc_g, err_g) == (0, "") and (rc_p, err_p) == (0, ""), (err_g, err_p)
    doc_g, doc_p = json.loads(out_g), json.loads(out_p)
    doc_g.pop("target", None)
    doc_p.pop("target", None)
    assert doc_g == doc_p
    assert out_g.endswith("}\n") and not out_g.endswith("\n\n")


# --- 2. no git binary ----------------------------------------------------------------------

def test_b2_no_git_on_path_is_refused(tmp_path):
    t = _make_t(tmp_path)
    r = _radar("scan", str(t), "--gaps", str(GAPS), "--gap", "GAP-020", "--exit-code",
               path=_no_git_path())
    _assert_refused(r.returncode, r.stdout, r.stderr, "git not found)")


# --- 3. git exits non-zero -----------------------------------------------------------------

def test_b3_corrupt_index_is_refused_with_git_stderr(tmp_path):
    t = _make_t(tmp_path)
    _corrupt_index(t)
    r = _radar("scan", str(t), "--gaps", str(GAPS), "--gap", "GAP-020", "--exit-code")
    last = _assert_refused(r.returncode, r.stdout, r.stderr, "git exited 128: ")
    assert "index" in last
    # the reason carries git's own first stderr line, verbatim
    git = subprocess.run(["git", "ls-files"], cwd=t, capture_output=True, text=True,
                         timeout=TIMEOUT)
    assert git.returncode == 128
    first = git.stderr.splitlines()[0].strip()
    assert first and first in last, (first, last)


# --- 4. dangling worktree gitfile ----------------------------------------------------------

def test_b4_dangling_gitfile_is_refused(tmp_path):
    t = _make_t(tmp_path)
    subprocess.run(["rm", "-rf", str(t / ".git")], check=True, timeout=TIMEOUT)
    (t / ".git").write_text(f"gitdir: {tmp_path / 'nowhere' / 'gone'}\n", encoding="utf-8")
    assert (t / ".git").is_file()
    r = _radar("scan", str(t), "--gaps", str(GAPS), "--gap", "GAP-020", "--exit-code")
    _assert_refused(r.returncode, r.stdout, r.stderr, "git exited 128: ")


# --- 5. timeout ----------------------------------------------------------------------------

def test_b5_timeout_is_refused(tmp_path, capsys, monkeypatch):
    t = _make_t(tmp_path)
    calls: list[object] = []

    def _hang(cmd, *a, **k):
        calls.append(cmd)
        raise subprocess.TimeoutExpired(cmd, k.get("timeout") or 1)

    monkeypatch.setattr(checks.subprocess, "run", _hang)
    rc, out, err = _inproc(capsys, "scan", str(t), "--gaps", str(GAPS), "--gap", "GAP-020",
                           "--exit-code")
    _assert_refused(rc, out, err, "timed out)")
    assert len(calls) >= 1


# --- 6. every scan mode refuses ------------------------------------------------------------

@pytest.fixture
def broken(tmp_path) -> pathlib.Path:
    t = _make_t(tmp_path)
    _corrupt_index(t)
    return t


@pytest.mark.parametrize("extra", [(), ("--json",), ("--prd",)], ids=["plain", "json", "prd"])
def test_b6_every_mode_refuses(broken, capsys, extra):
    rc, out, err = _inproc(capsys, "scan", str(broken), "--gaps", str(GAPS), *extra)
    _assert_refused(rc, out, err)


def test_b6_plain_scan_without_gaps_flag_refuses(broken):
    r = _radar("scan", str(broken), cwd=REPO)
    _assert_refused(r.returncode, r.stdout, r.stderr, "git exited 128: ")


def test_b6_closes_refuses(broken, tmp_path, capsys):
    prd = tmp_path / "PRD.json"
    rc, out, err = _inproc(capsys, "prd", str(REPO), "--gap", "GAP-020")
    assert rc == 0, err
    prd.write_text(out, encoding="utf-8")
    assert json.loads(out)["sourceGap"]["id"] == "GAP-020"
    rc, out, err = _inproc(capsys, "scan", str(broken), "--gaps", str(GAPS), "--closes", str(prd))
    _assert_refused(rc, out, err)


def test_b6_argv_refusal_keeps_precedence(broken, tmp_path, capsys):
    base = tmp_path / "X.json"
    base.write_text("{}\n", encoding="utf-8")
    rc, out, err = _inproc(capsys, "scan", str(broken), "--gaps", str(GAPS),
                           "--baseline", str(base))
    assert rc == 2 and out == ""
    assert "--baseline requires --exit-code" in err
    assert DOC_PREFIX not in err


# --- 7. sticky refusal, one subprocess per call --------------------------------------------

def test_b7_refusal_is_sticky_and_spawns_one_subprocess(broken, monkeypatch):
    real = subprocess.run
    calls: list[object] = []

    def _count(cmd, *a, **k):
        calls.append(cmd)
        return real(cmd, *a, **k)

    monkeypatch.setattr(checks.subprocess, "run", _count)
    with pytest.raises(Exception) as first:
        checks.tracked_files(broken)
    assert not isinstance(first.value, ValueError), type(first.value)
    assert len(calls) == 1, calls
    msg = str(first.value)
    assert "128" in msg and "index" in msg, msg
    with pytest.raises(type(first.value)):
        checks.tracked_files(broken)
    with pytest.raises(type(first.value)):
        checks.tracked_files(broken)
    assert len(calls) == 1, calls
    cache = getattr(checks, "_TRACKED_CACHE", None)
    if isinstance(cache, dict):
        assert None not in [v for k, v in cache.items()
                            if pathlib.Path(str(k)).resolve() == broken.resolve()
                            or str(k) == str(broken)]


def test_b7_healthy_target_still_lists(tmp_path):
    t = _make_t(tmp_path)
    listed = checks.tracked_files(t)
    assert listed is not None
    names = {pathlib.PurePath(str(p)).name for p in listed}
    assert "a.py" in names and "ign2.py" not in names


# --- 8. non-git targets keep the walk ------------------------------------------------------

@pytest.mark.parametrize("nogit", [False, True], ids=["git-on-path", "git-absent"])
def test_b8_non_git_target_walks(tmp_path, nogit):
    path = _no_git_path() if nogit else None
    t = _make_t(tmp_path, git=False)
    assert not (t / ".git").exists()
    r = _radar("scan", str(t), "--gaps", str(GAPS), "--gap", "GAP-020", "--exit-code", path=path)
    assert r.returncode == 0, r.stderr
    j = _radar("scan", str(t), "--gaps", str(GAPS), "--gap", "GAP-020", "--json", path=path)
    f = _gap020(j.stdout)
    assert f["verdict"] == "ABSENT"
    assert "ign2.py:1" in f["locations"]
    only = _make_t(tmp_path, "U", git=False, ign=False)
    r = _radar("scan", str(only), "--gaps", str(GAPS), "--gap", "GAP-020", "--exit-code",
               path=path)
    assert r.returncode == 1, r.stderr


# --- 9. empty repo keeps the walk ----------------------------------------------------------

def test_b9_empty_repo_walks(tmp_path):
    t = _make_t(tmp_path, ign=False, add=False)
    out = subprocess.run(["git", "ls-files"], cwd=t, capture_output=True, text=True,
                         timeout=TIMEOUT)
    assert out.returncode == 0 and out.stdout == ""
    r = _radar("scan", str(t), "--gaps", str(GAPS), "--gap", "GAP-020", "--exit-code")
    assert r.returncode == 1, r.stderr
    assert "PRESENT" in r.stdout and r.stderr == ""


# --- 10. docs ------------------------------------------------------------------------------

def test_b10_readme_paragraph_names_the_refusal():
    text = (REPO / "README.md").read_text(encoding="utf-8")
    paras = [p for p in text.split("\n\n") if "**What a scan reads.**" in p]
    assert len(paras) == 1
    para = paras[0]
    assert DOC_PREFIX in para
    assert "exit 2" in para
    # appended, not rewording the pinned opening sentence
    assert para.lstrip().startswith(
        "**What a scan reads.** In a git repository a scan reads exactly the files "
        "`git ls-files` lists, so untracked and gitignored files are never read")


def test_b10_contract_scan_section_names_prefix_and_reasons():
    text = (REPO / "docs" / "CONSUMER_CONTRACT.md").read_text(encoding="utf-8")
    m = re.search(r"^## `radar scan`.*?(?=^## |\Z)", text, flags=re.M | re.S)
    assert m, "no `radar scan` section"
    sec = m.group(0)
    assert DOC_PREFIX in sec
    for reason in ("git not found", "git exited", "timed out"):
        assert reason in sec, reason


# --- 11. regression fixture ----------------------------------------------------------------

@pytest.mark.parametrize("route", ["no-git-path", "corrupt-index"])
def test_b11_fail_open_routes_no_longer_read_absent(tmp_path, route):
    t = _make_t(tmp_path)
    path = None
    if route == "no-git-path":
        path = _no_git_path()
    else:
        _corrupt_index(t)
    r = _radar("scan", str(t), "--gaps", str(GAPS), "--gap", "GAP-020", "--exit-code", path=path)
    assert r.returncode != 0, r.stdout[:400]
    assert "ign2.py:1" not in r.stdout
    assert "ABSENT" not in r.stdout or r.stdout == ""
    j = _radar("scan", str(t), "--gaps", str(GAPS), "--gap", "GAP-020", "--json", path=path)
    assert j.returncode == 2 and j.stdout == ""
