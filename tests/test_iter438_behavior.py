"""Iteration 438 lock: test_iter427's ``BATCHED`` seam survives module re-entry.

``BATCHED`` is a module global that is never cleared, while ``world`` is
module-scoped.  When a single process leaves test_iter427, runs another module,
and comes back, pytest tears ``world`` down and rebuilds it in a fresh
``iter427N`` base, but the old base's scan jobs stay listed.  Before iter 438 the
``is_relative_to(base)`` brake then failed -- only under xdist's worksteal split,
so only in a clean clone at preship.  This module replays the exact 3-node order
serially in a child pytest, so the re-entry happens on every run instead of by
luck of the split.
"""

from __future__ import annotations

import os
import pathlib
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]

#: The operator pin's repro, in its failing order: the middle node forces a
#: teardown of test_iter427's module fixtures between the two outer nodes.
REPRO = (
    "tests/test_iter427_behavior.py::test_b1_s0_is_red_before_the_baseline_is_committed",
    "tests/test_baseline_partition_unit.py::test_partition_reads_scanned_not_present",
    "tests/test_iter427_behavior.py::test_iter429_world_runs_no_self_scan",
)

#: Parent-run variables that would make the child believe it is an xdist worker
#: (``_selfscan`` keys its cache dir on PYTEST_XDIST_WORKER) or inherit options.
LEAKS = ("PYTEST_ADDOPTS", "PYTEST_CURRENT_TEST", "PYTEST_XDIST_WORKER",
         "PYTEST_XDIST_WORKER_COUNT", "PYTEST_XDIST_TESTRUNUID")


def _child_env() -> dict[str, str]:
    """The parent's environment minus the pytest/xdist variables that leak state."""
    return {k: v for k, v in os.environ.items() if k not in LEAKS}


def test_b4_module_reentry_repro_passes_serially(tmp_path):
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-n", "0", "-p", "no:cacheprovider",
         "--basetemp", str(tmp_path / "bt"), *REPRO],
        cwd=REPO, env=_child_env(), capture_output=True, text=True, timeout=900,
    )
    assert proc.returncode == 0, proc.stdout[-4000:] + proc.stderr[-2000:]
    assert "3 passed" in proc.stdout, proc.stdout[-4000:]


# ---------------------------------------------------------------------------
# Tester additions (iter 438).  THE ISOLATION CONTRACT IS HONORED: every check
# below comes from pm.md's Expected Behaviors, the roadmap, files under tests/
# and the CLI's own output; no implementation source, engineer/reviewer notes
# or diff was read.  No sha, no file:line, no `git show HEAD` baseline (H1); no
# wall-clock bound (H2); no extras (H3).  This module imports no other test
# module: the brake-arm checks load test_iter427 inside a CHILD interpreter, so
# its module-global BATCHED never touches this process.
# ---------------------------------------------------------------------------

import ast
import json

TESTS = REPO / "tests"

#: Child that loads test_iter427 in isolation, seeds BATCHED per case, and calls
#: the brake as a plain function with a fake ``world`` (it reads ``world["t"]``
#: only).  Reports which assertion fired by the failing frame's source text.
BRAKE_CHILD = r"""
import json, pathlib, sys, traceback
sys.path.insert(0, sys.argv[1])
import test_iter427_behavior as m
root = pathlib.Path(sys.argv[2]).resolve()
bt = root / "bt"
old, cur = bt / "iter4270", bt / "iter4271"
for d in (old, cur, root / "elsewhere"):
    d.mkdir(parents=True, exist_ok=True)
n = 3 + 13 + len(m.NEGATIVES) + len(m.POSITIVES) + 1
mine = [["scan", str(cur / f"c{i}")] for i in range(n)]
stale = [["scan", str(old / f"o{i}"), "--json"] for i in range(2 * n)]
cases = {
    "reentry": stale + mine,
    "reentry_interleaved": mine[:5] + stale + mine[5:],
    "short_padded_by_stale": stale + mine[:-1],
    "stray": mine + [["scan", str(root / "elsewhere" / "T")]],
    "repo": mine + stale + [["scan", str(m.REPO)]],
    "non_scan_jobs_ignored": mine + [["prd", str(root / "elsewhere" / "x")]],
}
res = {}
for name, jobs in cases.items():
    m.BATCHED[:] = jobs
    try:
        m.test_iter429_world_runs_no_self_scan({"t": cur / "T"})
        res[name] = {"ok": True, "fired": ""}
    except AssertionError as e:
        res[name] = {"ok": False, "fired": traceback.extract_tb(e.__traceback__)[-1].line}
res["_n"] = n
sys.stdout.write(json.dumps(res))
"""


def _brake_cases(tmp_path) -> dict:
    proc = subprocess.run(
        [sys.executable, "-c", BRAKE_CHILD, str(TESTS), str(tmp_path)],
        cwd=REPO, env=_child_env(), capture_output=True, text=True, timeout=300,
    )
    assert proc.returncode == 0, proc.stderr[-4000:]
    return json.loads(proc.stdout)


def test_b2_b3_brake_arms_filter_by_base_and_keep_their_teeth(tmp_path):
    res = _brake_cases(tmp_path)
    # B2: stale scans from a sibling iter427* base (a re-entered module) no longer fail it.
    assert res["reentry"] == {"ok": True, "fired": ""}, res["reentry"]
    assert res["reentry_interleaved"] == {"ok": True, "fired": ""}, res
    # B2: the threshold is unchanged and counts ONLY the current base -- stale jobs
    # cannot pad a short current run up to the bar.
    assert res["_n"] >= 3 + 13 + 1
    short = res["short_padded_by_stale"]
    assert short["ok"] is False and "len(scans)" in short["fired"], short
    # B3: a scan outside every iter427* base is a stray, never silently ignored.
    stray = res["stray"]
    assert stray["ok"] is False and "stray" in stray["fired"], stray
    # B3: REPO is barred over ALL of BATCHED, unfiltered.
    repo = res["repo"]
    assert repo["ok"] is False and "REPO" in repo["fired"], repo
    # Only scan jobs are the brake's business.
    assert res["non_scan_jobs_ignored"] == {"ok": True, "fired": ""}, res


def test_b4_lock_module_holds_no_global_accumulator_and_imports_no_test_module():
    tree = ast.parse(pathlib.Path(__file__).read_text(encoding="utf-8"))
    mutable = (ast.List, ast.Dict, ast.Set, ast.ListComp, ast.DictComp, ast.SetComp)
    for node in tree.body:
        if isinstance(node, (ast.Assign, ast.AnnAssign)) and node.value is not None:
            assert not isinstance(node.value, mutable), ast.dump(node)[:200]
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = [a.name for a in node.names] + [getattr(node, "module", None) or ""]
            assert not any(n.startswith(("test_", "_selfscan")) for n in names), names


def test_b4_lock_child_env_strips_pytest_and_xdist_leaks(monkeypatch):
    monkeypatch.setenv("PYTEST_XDIST_WORKER", "gw9")
    monkeypatch.setenv("PYTEST_ADDOPTS", "-x")
    env = _child_env()
    assert not any(k in env for k in LEAKS), sorted(k for k in env if k in LEAKS)
    assert "PATH" in env


def test_b4_lock_repro_is_the_pinned_three_node_order():
    a, b, c = REPRO
    assert a.startswith("tests/test_iter427_behavior.py::") and c.startswith(
        "tests/test_iter427_behavior.py::")
    assert not b.startswith("tests/test_iter427_behavior.py")
    assert c.endswith("::test_iter429_world_runs_no_self_scan")
    for node in REPRO:
        path, name = node.split("::")
        text = (REPO / path).read_text(encoding="utf-8")
        assert f"def {name}(" in text, node


CLI_CHILD = r"""
import contextlib, io, json, sys
from agent_gap_radar.cli import main
res = []
for args in json.loads(sys.stdin.read()):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            rc = main(args)
        except SystemExit as e:
            rc = e.code if isinstance(e.code, int) else (0 if e.code is None else 2)
    res.append([rc or 0, out.getvalue(), err.getvalue()])
sys.stdout.write(json.dumps(res))
"""


def test_b5_relanded_closes_door_is_present_and_refuses_cleanly(tmp_path):
    target = tmp_path / "T"
    target.mkdir()
    (target / "README.md").write_text("# demo\n", encoding="utf-8")
    jobs = [["scan", "--help"],
            ["scan", str(target), "--closes", str(tmp_path / "missing.json")],
            ["scan", str(target), "--closes", str(target)]]
    env = _child_env()
    env["PYTHONPATH"] = str(REPO / "src") + os.pathsep + env.get("PYTHONPATH", "")
    proc = subprocess.run([sys.executable, "-c", CLI_CHILD], input=json.dumps(jobs),
                          cwd=REPO, env=env, capture_output=True, text=True, timeout=300)
    assert proc.returncode == 0, proc.stderr[-4000:]
    (hrc, hout, _), *refusals = json.loads(proc.stdout)
    assert hrc == 0 and "--closes" in hout
    for rc, out, err in refusals:
        assert rc == 2 and out == "", (rc, out, err)
        assert err.startswith("Error: ") and err.endswith("\n") and not err.endswith("\n\n"), err


# B6 (roadmap row 165 / `- iter 438`) is deliberately NOT pinned here: a ledger-reading
# pin must survive later archive splits (test_iter62's durability sweep); the committed
# roadmap_integrity brake already enforces it.
