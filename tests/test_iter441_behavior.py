"""Iteration 441 behaviors: the git fixture targets of two slow modules are index-only.

test_iter394's ``_materialise(..., git=True)`` and test_iter433's ``sweep`` build their
git targets with ``init`` + ``add`` and no ``commit``. radar enumerates a git target
through its index, so a staged-only target scans the same as a committed one. ``sweep``
builds its targets in a thread pool and runs the register-side ``prd`` fallback only for
ids whose ``scan --prd`` failed. test_iter433's ``world`` still commits, which keeps a
committed-hand-off witness in the suite.

Black-box over the test modules: their helpers and fixture BODIES are driven through
seams (a recording ``_git``, a canned ``_pbatch``/``_batch``), so the ``sweep`` and
``world`` checks run no real scan. The real nodes still run in the suite. The
staged-equals-committed claim is checked against the real CLI.
"""

from __future__ import annotations

import contextlib
import importlib
import io
import json
import os
import pathlib
import subprocess
import sys
import threading
import types

import pytest

from agent_gap_radar.cli import main

TESTS = pathlib.Path(__file__).resolve().parent
REPO = TESTS.parent
GAPS = REPO / "gaps"
GIT_ENV = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid")

B7_NAMES = (
    "test_b7_every_fixtured_record_keeps_its_rc_after_committing_its_handoff",
    "test_b7_bad_fixtures_are_red_before_the_handoff",
    "test_b7_every_handoff_is_a_prd_and_listed_and_never_cited",
    "test_b7_sweep_scans_only_scratch_targets",
)

pytestmark = pytest.mark.skipif(
    subprocess.run(["git", "--version"], capture_output=True).returncode != 0,
    reason="git unavailable",
)


def _mod(name: str):
    return sys.modules.get(name) or importlib.import_module(name)


# Import both modules at COLLECTION time: an in-test import would run under conftest's
# socket tripwire, and their transitive imports (ssl) subclass ``socket.socket``.
_mod("test_iter394_behavior")
_mod("test_iter433_behavior")


def _body(fixture):
    getter = getattr(fixture, "_get_wrapped_function", None)
    return getter() if getter is not None else fixture.__wrapped__


def _factory(base: pathlib.Path):
    def mktemp(name: str) -> pathlib.Path:
        p = base / name
        p.mkdir(parents=True)
        return p
    return types.SimpleNamespace(mktemp=mktemp)


def _has_head(root: pathlib.Path) -> bool:
    return subprocess.run(["git", "rev-parse", "--verify", "-q", "HEAD"], cwd=root,
                          capture_output=True).returncode == 0


def _ls_files(root: pathlib.Path) -> list[str]:
    out = subprocess.run(["git", "ls-files"], cwd=root, capture_output=True, text=True,
                         check=True).stdout
    return out.splitlines()


def _records() -> list[dict]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(GAPS.glob("GAP-*.json"))]


def _bad_files(rec: dict) -> dict[str, str] | None:
    fx = ((rec.get("check") or {}).get("fixtures") or {}).get("bad")
    if not fx:
        return None
    if isinstance(fx, dict):
        return dict(fx)
    return {f["path"]: f["content"] for f in fx}


def _prd_text(gid: str) -> str:
    doc = {"project": "p", "branchName": "b", "description": "d",
           "sourceGap": {"id": gid}, "stories": []}
    return json.dumps(doc, indent=2) + "\n"


def _gap_of(job: list[str]) -> str:
    return job[job.index("--gap") + 1]


class _GitRecorder:
    """Stands in for a module's ``_git``: records (cwd, args, thread), optionally runs git."""

    def __init__(self, real=None):
        self.calls: list[tuple[pathlib.Path, tuple[str, ...], bool]] = []
        self.real = real
        self.lock = threading.Lock()

    def __call__(self, root, *args):
        with self.lock:
            self.calls.append((pathlib.Path(root), args,
                               threading.current_thread() is threading.main_thread()))
        if self.real is not None:
            self.real(root, *args)

    def verbs(self) -> list[str]:
        """Every git subcommand word seen, wherever it sits (``-c k=v commit`` included)."""
        return [w for _, a, _ in self.calls for w in a if w in ("init", "add", "commit")]


# ---- Behavior 2: test_iter394 `_materialise(git=True)` is index-only ----

def test_b2_materialise_runs_init_and_add_and_no_commit(tmp_path, monkeypatch):
    m394 = _mod("test_iter394_behavior")
    rec = _GitRecorder()
    monkeypatch.setattr(m394, "_git", rec)
    root = m394._materialise(tmp_path / "T", {"a.txt": "x\n", "d/b.py": "y = 1\n"}, git=True)
    assert root == tmp_path / "T"
    verbs = rec.verbs()
    assert "init" in verbs, verbs
    assert ("add", "-A") in [a for _, a, _ in rec.calls], rec.calls
    assert "commit" not in verbs, verbs


def test_b2_materialise_real_target_is_staged_but_uncommitted(tmp_path):
    m394 = _mod("test_iter394_behavior")
    root = m394._materialise(tmp_path / "T", {"a.txt": "x\n", "d/b.py": "y = 1\n"}, git=True)
    assert sorted(_ls_files(root)) == ["a.txt", "d/b.py"]
    assert not _has_head(root)


def test_b2_materialise_without_git_spawns_no_git(tmp_path, monkeypatch):
    m394 = _mod("test_iter394_behavior")
    rec = _GitRecorder()
    monkeypatch.setattr(m394, "_git", rec)
    root = m394._materialise(tmp_path / "T", {"a.txt": "x\n"}, git=False)
    assert rec.calls == []
    assert (root / "a.txt").read_text(encoding="utf-8") == "x\n"
    assert not (root / ".git").exists()


# ---- The premise: a staged-only target scans byte-identically to a committed one ----

def _run(*argv: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = main(list(argv))
        except SystemExit as e:  # pragma: no cover - argparse exits
            code = e.code if isinstance(e.code, int) else 2
    return code or 0, out.getvalue(), err.getvalue()


def _target(root: pathlib.Path, files: dict[str, str], *, commit: bool) -> pathlib.Path:
    root.mkdir(parents=True)
    for rel, body in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf-8")
    # an UNTRACKED extra file: both arms must ignore it the same way
    (root / "untracked_note.txt").write_text("not tracked\n", encoding="utf-8")
    for args in (["init", "-q"], ["add", "--", *sorted(files)]):
        subprocess.run(["git", *args], cwd=root, env=GIT_ENV, check=True, capture_output=True)
    if commit:
        subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=root, env=GIT_ENV,
                       check=True, capture_output=True)
    return root


def _picked() -> list[tuple[str, dict[str, str]]]:
    out = [(r["id"], b) for r in _records() if (b := _bad_files(r))]
    assert len(out) >= 3, len(out)
    return [out[0], out[len(out) // 2], out[-1]]


@pytest.mark.parametrize("fmt", [(), ("--json",)], ids=["md", "json"])
def test_premise_staged_target_scans_like_committed_target(tmp_path, fmt):
    for gid, files in _picked():
        arms = {}
        for case, commit in (("staged", False), ("committed", True)):
            t = _target(tmp_path / gid / case / "T", files, commit=commit)
            rc, out, err = _run("scan", str(t), "--gaps", str(REPO), "--gap", gid,
                                "--exit-code", *fmt)
            arms[case] = (rc, out.replace(str(t), "<T>"), err.replace(str(t), "<T>"))
        assert arms["staged"] == arms["committed"], gid
        rc, out, _ = arms["staged"]
        assert rc == 1, (gid, arms["staged"])        # a bad fixture is red in both arms
        assert out.endswith("\n") and not out.endswith("\n\n")


def test_premise_untracked_file_is_not_enumerated_in_either_arm(tmp_path):
    gid, files = _picked()[0]
    for case, commit in (("staged", False), ("committed", True)):
        t = _target(tmp_path / case / "T", files, commit=commit)
        rc, out, _ = _run("scan", str(t), "--gaps", str(REPO), "--json")
        assert rc == 0, out
        assert "untracked_note.txt" not in out, case


# ---- Behaviors 3 + 4: test_iter433 `sweep` -- index-only, threaded, conditional fallback ----

def _drive_sweep(tmp_path, monkeypatch, *, fail: set[str]):
    m433 = _mod("test_iter433_behavior")
    live = m433._records()
    keep = [g for g, r in live.items() if m433._side(r, "bad")][:4]
    assert len(keep) == 4, keep
    monkeypatch.setattr(m433, "_records", lambda: {g: live[g] for g in keep})
    rec = _GitRecorder(real=m433._git)
    monkeypatch.setattr(m433, "_git", rec)
    jobs: list[list[str]] = []
    pre: list[list[str]] = []          # jobs issued BEFORE that id's hand-off exists (phase 1)
    base = tmp_path / "iter433sweep"
    at_json: dict[str, tuple[list[str], bool]] = {}

    def fake_pbatch(batch, parts=4):
        res = []
        for job in batch:
            jobs.append(list(job))
            gid = _gap_of(job)
            if not (base / gid / "prd.json").exists():
                pre.append(list(job))
            if job[0] == "prd":
                res.append((0, _prd_text(gid), ""))
            elif "--prd" in job:
                res.append((2, "", "Error: canned\n") if gid in fail
                           else (0, _prd_text(gid), ""))
            elif "--json" in job:
                t = pathlib.Path(job[1])
                at_json[gid] = (_ls_files(t), _has_head(t))
                doc = {"radar_documents": ["prd.json"], "findings": []}
                res.append((0, json.dumps(doc) + "\n", ""))
            else:
                res.append((1, "red\n", ""))
        return res

    monkeypatch.setattr(m433, "_pbatch", fake_pbatch)
    monkeypatch.setattr(m433, "_batch", fake_pbatch)
    out = _body(m433.sweep)(_factory(tmp_path))
    assert out["base"] == base
    return out, keep, rec, jobs, at_json, pre


def test_b3_sweep_spawns_no_git_commit_and_stages_the_handoff(tmp_path, monkeypatch):
    out, keep, rec, _, at_json, _ = _drive_sweep(tmp_path, monkeypatch, fail=set())
    assert out["ids"] == sorted(keep)
    verbs = rec.verbs()
    assert "commit" not in verbs, verbs
    assert verbs.count("init") == len(keep), verbs
    for gid in keep:
        listed, has_head = at_json[gid]
        assert "prd.json" in listed, (gid, listed)   # the hand-off is in the index
        assert not has_head, gid                     # ...and nothing was committed
        target = out["base"] / gid
        assert (target / "prd.json").read_text(encoding="utf-8") == _prd_text(gid)


def test_b4_sweep_builds_its_targets_off_the_main_thread(tmp_path, monkeypatch):
    _, keep, rec, _, _, _ = _drive_sweep(tmp_path, monkeypatch, fail=set())
    inits = [main_thread for _, a, main_thread in rec.calls if a[:1] == ("init",)]
    assert len(inits) == len(keep)
    assert not any(inits), "targets were built on the main thread, not in a pool"


def test_b4_all_prd_ok_means_two_phase1_jobs_per_id_and_no_fallback(tmp_path, monkeypatch):
    out, keep, _, jobs, _, phase1 = _drive_sweep(tmp_path, monkeypatch, fail=set())
    assert len(phase1) == 2 * len(keep), phase1
    assert [j for j in jobs if j[0] == "prd"] == []
    assert sorted(_gap_of(j) for j in phase1 if "--prd" in j) == sorted(keep)
    assert sorted(_gap_of(j) for j in phase1 if "--exit-code" in j) == sorted(keep)
    assert out["rc0"] == {g: 1 for g in keep}


def test_b4_fallback_runs_only_for_the_failed_ids(tmp_path, monkeypatch):
    m433 = _mod("test_iter433_behavior")
    live = [g for g, r in m433._records().items() if m433._side(r, "bad")][:4]
    failed = {live[1], live[3]}
    out, keep, _, jobs, _, phase1 = _drive_sweep(tmp_path, monkeypatch, fail=failed)
    fallback = [j for j in jobs if j[0] == "prd"]
    assert sorted(fallback) == sorted(["prd", str(REPO), "--gap", g] for g in failed)
    for g in keep:
        assert out["handoff"][g] == _prd_text(g)
    assert len(phase1) == 2 * len(keep) + len(failed), phase1
    assert len(jobs) == 4 * len(keep) + len(failed)     # + 2 phase-2 scans per id


# ---- Behavior 3: `world` still COMMITS, so a committed hand-off witness stays ----

def test_b3_world_still_commits_its_targets_including_a_prd_handoff(tmp_path, monkeypatch):
    m433 = _mod("test_iter433_behavior")
    rec = _GitRecorder()
    monkeypatch.setattr(m433, "_git", rec)

    def fake(batch, parts=4):
        return [(0, _prd_text("GAP-020"), "") for _ in batch]

    monkeypatch.setattr(m433, "_batch", fake)
    monkeypatch.setattr(m433, "_pbatch", fake)
    _body(m433.world)(_factory(tmp_path))
    committed = [cwd for cwd, a, _ in rec.calls if "commit" in a]
    inits = [cwd for cwd, a, _ in rec.calls if a[:1] == ("init",)]
    assert committed and sorted(committed) == sorted(inits), (committed, inits)
    with_prd = [c for c in committed if (c / "prd.json").is_file()]
    assert with_prd, "no committed target carries a prd.json hand-off"


# ---- Behavior 5: the four b7 tests keep their names ----

def test_b5_the_four_b7_tests_keep_their_names():
    m433 = _mod("test_iter433_behavior")
    for name in B7_NAMES:
        fn = getattr(m433, name, None)
        assert callable(fn), name
        assert "sweep" in fn.__code__.co_varnames[:fn.__code__.co_argcount], name
