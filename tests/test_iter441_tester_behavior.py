"""Iteration 441 tester checks: an index-only (staged, never committed) git target is
indistinguishable from a committed one to ``radar scan``, and an untracked file is
truly not read -- proven with a POSITIVE arm (the same file in a non-git target IS read).

Black-box: drives the public CLI (``agent_gap_radar.cli.main``) and the test-module
helpers the spec names (test_iter394 ``_materialise``, test_iter433 ``sweep`` via the
re-landed module's driver). Records are picked at run time; no gap id is pinned.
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

import pytest

from agent_gap_radar.cli import main

TESTS = pathlib.Path(__file__).resolve().parent
REPO = TESTS.parent
GAPS = REPO / "gaps"
GIT_ENV = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid")

pytestmark = pytest.mark.skipif(
    subprocess.run(["git", "--version"], capture_output=True).returncode != 0,
    reason="git unavailable",
)


def _mod(name: str):
    return sys.modules.get(name) or importlib.import_module(name)


# Import at COLLECTION time (an in-test import runs under conftest's socket tripwire).
_mod("test_iter394_behavior")
_mod("test_iter433_behavior")
_mod("test_iter441_behavior")

NEUTRAL = {"NOTES.txt": "nothing to see here\n"}


def _run(*argv: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = main(list(argv))
        except SystemExit as e:  # argparse exits
            code = e.code if isinstance(e.code, int) else 2
    return code or 0, out.getvalue(), err.getvalue()


def _write(root: pathlib.Path, files: dict[str, str]) -> None:
    for rel, body in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf-8")


def _git(root: pathlib.Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, env=GIT_ENV, check=True, capture_output=True)


def _target(root: pathlib.Path, tracked: dict[str, str], *, mode: str,
            untracked: dict[str, str] | None = None) -> pathlib.Path:
    """mode: 'plain' (no git), 'staged' (init + add), 'committed' (init + add + commit)."""
    root.mkdir(parents=True)
    _write(root, tracked)
    if mode != "plain":
        _git(root, "init", "-q")
        _git(root, "add", "--", *sorted(tracked))
        if mode == "committed":
            _git(root, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "init")
    if untracked:
        _write(root, untracked)
    return root


def _scan(t: pathlib.Path, *extra: str) -> tuple[int, str, str]:
    rc, out, err = _run("scan", str(t), "--gaps", str(REPO), "--name", "T", *extra)
    return rc, out.replace(str(t), "<T>"), err.replace(str(t), "<T>")


def _bad_fixtures() -> list[tuple[str, dict[str, str]]]:
    out = []
    for p in sorted(GAPS.glob("GAP-*.json")):
        rec = json.loads(p.read_text(encoding="utf-8"))
        fx = ((rec.get("check") or {}).get("fixtures") or {}).get("bad")
        if not fx:
            continue
        files = dict(fx) if isinstance(fx, dict) else {f["path"]: f["content"] for f in fx}
        if any(k in NEUTRAL for k in files):
            continue
        out.append((rec["id"], files))
    assert len(out) >= 3, len(out)
    return out


def _verdict(doc_text: str, gid: str) -> str:
    doc = json.loads(doc_text)
    hits = [f for f in doc["findings"] if f.get("id", f.get("gap_id")) == gid]
    assert len(hits) == 1, (gid, [sorted(f) for f in doc["findings"]][:1])
    return hits[0]["verdict"]


# ---- Behavior 3 (strengthened): untracked content is NOT read, with a positive arm ----

def test_untracked_bad_fixture_is_read_without_git_but_ignored_by_both_git_arms(tmp_path):
    tried = []
    for gid, bad in _bad_fixtures():
        tried.append(gid)
        # POSITIVE arm: no git, the bad fixture on disk is walked -> the gap is PRESENT
        plain = _target(tmp_path / gid / "plain", {**NEUTRAL, **bad}, mode="plain")
        rc_p, out_p, _ = _scan(plain, "--gap", gid, "--json")
        if rc_p != 0 or _verdict(out_p, gid) != "PRESENT":
            continue
        # reference: a git target that holds ONLY the neutral file (bad files absent)
        ref = _target(tmp_path / gid / "ref", NEUTRAL, mode="committed")
        want = _scan(ref, "--gap", gid, "--json")
        assert want[0] == 0, want
        assert _verdict(want[1], gid) != "PRESENT", (gid, want[1])
        for mode in ("staged", "committed"):
            t = _target(tmp_path / gid / mode, NEUTRAL, mode=mode, untracked=bad)
            got = _scan(t, "--gap", gid, "--json")
            assert got == want, (gid, mode)
            assert _verdict(got[1], gid) != "PRESENT", (gid, mode)
        return
    pytest.fail(f"no record's bad fixture reads PRESENT in a plain target: {tried}")


# ---- Behavior 3: whole-register scan, staged == committed, byte for byte ----

def _disjoint_union(n: int) -> dict[str, str]:
    files: dict[str, str] = {}
    picked = 0
    for _, bad in _bad_fixtures():
        if any(k in files for k in bad):
            continue
        files.update(bad)
        picked += 1
        if picked == n:
            break
    assert picked == n, picked
    return files


@pytest.mark.parametrize("fmt", [(), ("--json",)], ids=["md", "json"])
def test_whole_register_scan_is_byte_identical_staged_vs_committed(tmp_path, fmt):
    files = {**NEUTRAL, **_disjoint_union(3)}
    arms = {mode: _scan(_target(tmp_path / mode, files, mode=mode), *fmt)
            for mode in ("staged", "committed")}
    assert arms["staged"] == arms["committed"]
    rc, out, err = arms["staged"]
    assert rc == 0, err
    assert out and out.endswith("\n") and not out.endswith("\n\n")
    if fmt:
        verdicts = [f["verdict"] for f in json.loads(out)["findings"]]
        assert "PRESENT" in verdicts, verdicts     # the merged bad fixtures are read


# ---- Behavior 1: test_iter394 `_materialise(git=True)` output scans like a committed tree ----

def test_materialised_index_only_target_scans_like_a_committed_one(tmp_path):
    m394 = _mod("test_iter394_behavior")
    gid, bad = _bad_fixtures()[0]
    mat = m394._materialise(tmp_path / "mat", dict(bad), git=True)
    head = subprocess.run(["git", "rev-parse", "--verify", "-q", "HEAD"], cwd=mat,
                          capture_output=True)
    assert head.returncode != 0, "materialise made a commit"
    staged = subprocess.run(["git", "ls-files"], cwd=mat, capture_output=True, text=True,
                            check=True).stdout.splitlines()
    assert sorted(staged) == sorted(bad)
    committed = _target(tmp_path / "com", dict(bad), mode="committed")
    for fmt in ((), ("--json",)):
        assert _scan(mat, "--gap", gid, *fmt) == _scan(committed, "--gap", gid, *fmt), fmt


# ---- Behavior 6 (edge): every id's `scan --prd` fails -> fallback for every id ----

def test_sweep_fallback_runs_for_every_id_when_all_prd_scans_fail(tmp_path, monkeypatch):
    m441 = _mod("test_iter441_behavior")
    m433 = _mod("test_iter433_behavior")
    ids = {g for g, r in m433._records().items() if m433._side(r, "bad")}
    out, keep, _, jobs, _, phase1 = m441._drive_sweep(tmp_path, monkeypatch, fail=ids)
    fallback = sorted(j for j in jobs if j[0] == "prd")
    assert fallback == sorted(["prd", str(REPO), "--gap", g] for g in keep)
    assert len(phase1) == 3 * len(keep), phase1
    for g in keep:
        assert out["handoff"][g] == m441._prd_text(g)
