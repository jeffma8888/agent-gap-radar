"""Iteration 429 behaviors: test_iter427's ``world`` stops paying repo self-scans.

THE ISOLATION CONTRACT IS HONORED.  Every expectation comes from ``pm.md``'s
Expected Behaviors 1-7 and from RUNNING things: the iter-427 module is driven as a
black box (a nested pytest run under a ``sitecustomize`` census that every child
interpreter inherits) and its b6 / brake test functions are called in-process with
their readers swapped.  No product source, engineer/reviewer note or diff was read.

Ship hazards: no sha, no ``git show HEAD`` baseline, no file:line locator (H1) --
the iter-427 node names are a FIXED literal; no wall-clock bound anywhere (H2): every
claim is a COUNT of scans or of cache computations; no optional extra (H3).

Behavior 6 ("no src/gaps/docs/README change", "``radar scan . --json`` byte
identical") is a property of the iteration's diff, not of a tree, so it is proved by
hand in tester.md and deliberately kept out of the suite (a committed check would go
red the moment a later iteration legitimately edits ``src/``).
"""

from __future__ import annotations

import importlib
import json
import os
import pathlib
import re
import subprocess
import sys

import pytest

import _selfscan
from _selfscan import selfscan, selfscan_run_cache  # noqa: F401  (autouse: run-wide cache)

REPO = pathlib.Path(__file__).resolve().parents[1]
M427 = "test_iter427_behavior.py"
B6 = "test_b6_self_scan_carries_no_disclosure"
BRAKE = "test_iter429_world_runs_no_self_scan"

#: The 29 node names test_iter427 collected before this iteration (behavior 5).
HEAD_NODES = [
    "test_b1_s0_is_red_before_the_baseline_is_committed",
    "test_b1_gate_stays_red_after_committing_the_recipe_output",
    "test_b1_json_gap020_present_at_bench_and_no_document_locator",
    "test_b1_markdown_gap020_in_present_section_no_document_evidence",
    "test_b2_counts_and_verdict_list_equal_the_clean_target",
    "test_b3_markdown_line_directly_after_target",
    "test_b4_json_key_value_and_position",
    "test_b5_renamed_baseline_is_still_listed_and_skipped",
    "test_b5_minimal_shapes_are_recognised[min_json]",
    "test_b5_minimal_shapes_are_recognised[min_md]",
    *(f"test_b5_near_shapes_are_not_recognised_and_still_scanned[{n}]" for n in (
        "invalid_json", "json_no_baseline", "json_no_confidence_floor", "json_no_counts",
        "json_no_findings", "json_no_records_applied", "json_no_target",
        "json_no_target_name", "md_third_line")),
    "test_b6_clean_target_has_fixed_keys_and_no_line",
    "test_b6_disclosure_is_the_only_difference_from_the_clean_target",
    B6,
    "test_b7_excluded_document_counted_once_under_exclude_only",
    "test_b7_markdown_radar_line_follows_excluded_line",
    "test_b8_inside_baseline_carries_gap020_and_matches_outside_copy",
    "test_b8_gate_is_red_iff_a_new_above_floor_present_exists",
    "test_b8_baseline_carrying_radar_documents_is_accepted",
    "test_b9_plain_copy_lists_the_same_documents_and_counts",
    "test_b10_contract_states_recognition_rule_and_disclosure",
]

#: A census hook every interpreter on PYTHONPATH loads: it logs each `scan(gaps, target,
#: ...)` call (the target is the SECOND positional) with the pid and whether the process
#: is a `-c` child batch.  Written to a tmp dir, never to the repo.
HOOK = r'''
import json, os, sys
_log = os.environ.get("CENSUS429_LOG")
if _log:
    import agent_gap_radar.scan as _s
    _orig = _s.scan
    def _wrapped(*a, **k):
        tgt = a[1] if len(a) > 1 else k.get("target")
        with open(_log, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"pid": os.getpid(), "child": sys.argv[:1] == ["-c"],
                                 "target": os.path.realpath(str(tgt)),
                                 "test": os.environ.get("PYTEST_CURRENT_TEST", "")}) + "\n")
        return _orig(*a, **k)
    _s.scan = _wrapped
'''


def _nested(tmp: pathlib.Path, *pytest_args: str) -> tuple[subprocess.CompletedProcess, list[dict]]:
    hook = tmp / "hook"
    hook.mkdir()
    (hook / "sitecustomize.py").write_text(HOOK, encoding="utf-8")
    log = tmp / "census.jsonl"
    env = dict(os.environ)
    env.pop("PYTEST_XDIST_WORKER", None)
    env.pop("PYTEST_CURRENT_TEST", None)
    env["CENSUS429_LOG"] = str(log)
    env["PYTHONPATH"] = os.pathsep.join([str(hook), str(REPO / "src")])
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", f"tests/{M427}", "-p", "no:xdist",
         "-p", "no:cacheprovider", "-o", "addopts=", "-rA",
         "--basetemp", str(tmp / "bt"), *pytest_args],
        cwd=REPO, env=env, capture_output=True, text=True, timeout=900)
    rows = [json.loads(l) for l in log.read_text(encoding="utf-8").splitlines()] \
        if log.exists() else []
    return proc, rows


@pytest.fixture(scope="module")
def census(tmp_path_factory):
    """ONE nested run of every iter-427 test except b6 (b6 is proved in-process below)."""
    if subprocess.run(["git", "--version"], capture_output=True).returncode != 0:
        pytest.skip("git unavailable")
    tmp = tmp_path_factory.mktemp("census429")
    proc, rows = _nested(tmp, "-k", f"not {B6}")
    return {"proc": proc, "rows": rows, "bt": (tmp / "bt").resolve()}


def _passed(out: str) -> set[str]:
    return {ln.split()[1].split("::", 1)[1] for ln in out.splitlines()
            if ln.startswith("PASSED ")}


@pytest.fixture()
def m427(monkeypatch):
    monkeypatch.chdir(REPO)
    mod = sys.modules.get("test_iter427_behavior") or importlib.import_module(
        "test_iter427_behavior")
    return mod


# -- 1: no repo-root scan anywhere in `world` (census over every child interpreter) --
def test_b1_nested_run_is_green(census):
    p = census["proc"]
    assert p.returncode == 0, p.stdout[-3000:] + p.stderr[-2000:]


def test_b1_census_is_live_and_sees_the_world_batches(census):
    child = [r for r in census["rows"] if r["child"]]
    # world: 3 pre-scans + 13 named jobs + 11 shapes + 1 carrying gate = 28 child scans
    assert len(child) >= 28, len(child)
    assert len({r["pid"] for r in child}) >= 2, "expected several child batches"


def test_b1_zero_repo_root_scans_in_any_process(census):
    repo = os.path.realpath(REPO)
    hits = [r for r in census["rows"] if r["target"] == repo]
    assert hits == [], hits


def test_b1_every_child_scan_targets_the_module_tmp_base(census):
    bt = census["bt"]
    bad = [r["target"] for r in census["rows"]
           if not pathlib.Path(r["target"]).is_relative_to(bt)]
    assert bad == [], bad


# -- 5: nothing else moves: names kept, >= 29 nodes, all green --
def test_b5_every_head_node_except_b6_passed_plus_the_brake(census):
    passed = _passed(census["proc"].stdout)
    missing = [n for n in HEAD_NODES if n != B6 and n not in passed]
    assert missing == [], missing
    assert BRAKE in passed, sorted(passed)
    assert re.search(r"\b1 deselected\b", census["proc"].stdout), census["proc"].stdout[-500:]


def test_b5_module_collects_at_least_the_29_head_nodes():
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", f"tests/{M427}", "--collect-only", "-q",
         "-p", "no:xdist", "-p", "no:cacheprovider", "-o", "addopts="],
        cwd=REPO, capture_output=True, text=True, timeout=300)
    assert proc.returncode == 0, proc.stdout[-2000:]
    nodes = [l.split("::", 1)[1] for l in proc.stdout.splitlines() if "::" in l]
    assert len(HEAD_NODES) == 29
    assert len(nodes) >= 29, len(nodes)
    assert set(HEAD_NODES) <= set(nodes), sorted(set(HEAD_NODES) - set(nodes))


# -- 2 + 3: b6 reads the flagless keys from the cross-worker cache --
def test_b2_b6_reads_exactly_the_two_flagless_selfscan_keys(m427, monkeypatch):
    seen: list[tuple[str, ...]] = []

    def rec(argv, *a, **k):
        seen.append(tuple(argv))
        return selfscan(argv, *a, **k)

    monkeypatch.setattr(m427, "selfscan", rec)
    getattr(m427, B6)()
    assert sorted(seen) == sorted([("--json",), ()]), seen


def test_b2_module_imports_the_run_cache_fixture(m427):
    assert getattr(m427, "selfscan_run_cache", None) is _selfscan.selfscan_run_cache


def test_b3_second_b6_call_is_a_pure_cache_hit(m427):
    before = _selfscan.compute_count
    getattr(m427, B6)()
    first = _selfscan.compute_count - before
    assert first <= 2, first
    mid = _selfscan.compute_count
    getattr(m427, B6)()
    getattr(m427, B6)()
    assert _selfscan.compute_count == mid, "b6 recomputed a self-scan it had cached"


# -- 4: b6 still asserts what it asserted (two-sided) --
def _real_docs():
    return selfscan(("--json",)), selfscan(())


def _feed(monkeypatch, mod, js, md):
    monkeypatch.setattr(mod, "selfscan", lambda argv, *a, **k: js if tuple(argv) else md)


def test_b4_control_real_documents_pass(m427, monkeypatch):
    js, md = _real_docs()
    _feed(monkeypatch, m427, js, md)
    assert getattr(m427, B6)() is None
    assert "radar_documents" not in json.loads(js[1])


def _doctored_json(js, mutate):
    d = json.loads(js[1])
    d = mutate(d)
    return (js[0], json.dumps(d, indent=2) + "\n", js[2])


def _with_radar_documents(d):
    out = {}
    for k, v in d.items():
        out[k] = v
        if k == "layer":
            out["radar_documents"] = ["radar-scan.md"]
    return out


def _reordered(d):
    keys = list(d)
    keys[0], keys[1] = keys[1], keys[0]
    return {k: d[k] for k in keys}


@pytest.mark.parametrize("case", [
    "json_radar_documents", "json_key_order", "json_rc_2", "json_double_newline",
    "json_no_newline", "md_radar_line", "md_double_newline",
])
def test_b4_b6_goes_red_on_a_doctored_document(m427, monkeypatch, case):
    js, md = _real_docs()
    if case == "json_radar_documents":
        js = _doctored_json(js, _with_radar_documents)
    elif case == "json_key_order":
        js = _doctored_json(js, _reordered)
    elif case == "json_rc_2":
        js = (2, js[1], "Error: boom\n")
    elif case == "json_double_newline":
        js = (js[0], js[1] + "\n", js[2])
    elif case == "json_no_newline":
        js = (js[0], js[1].rstrip("\n"), js[2])
    elif case == "md_radar_line":
        lines = md[1].split("\n")
        i = next(i for i, l in enumerate(lines) if l.startswith("Target: "))
        lines.insert(i + 1, "Radar documents: `radar-scan.md` -- 1 target file(s) not "
                            "scanned (radar's own output: scan documents and prd hand-offs)")
        md = (md[0], "\n".join(lines), md[2])
    elif case == "md_double_newline":
        md = (md[0], md[1] + "\n", md[2])
    _feed(monkeypatch, m427, js, md)
    with pytest.raises(AssertionError):
        getattr(m427, B6)()


# -- 7: the committed brake is a count, two-sided, with a liveness floor --
def _fake_world(tmp_path):
    base = tmp_path / "iter427"
    t = base / "T"
    t.mkdir(parents=True)
    jobs = [["scan", str(base / f"S-{i}"), "--json"] for i in range(40)]
    return {"t": t}, jobs


def test_b7_brake_passes_on_scratch_only_jobs(m427, monkeypatch, tmp_path):
    world, jobs = _fake_world(tmp_path)
    monkeypatch.setattr(m427, "BATCHED", jobs)
    assert getattr(m427, BRAKE)(world) is None
    assert len(m427.BATCHED) == 40


@pytest.mark.parametrize("forbidden", ["abs", "dot"])
def test_b7_brake_goes_red_on_a_repo_self_scan_job(m427, monkeypatch, tmp_path, forbidden):
    world, jobs = _fake_world(tmp_path)
    target = str(REPO) if forbidden == "abs" else "."
    monkeypatch.setattr(m427, "BATCHED", jobs + [["scan", target, "--json"]])
    with pytest.raises(AssertionError):
        getattr(m427, BRAKE)(world)


def test_b7_brake_has_a_liveness_floor(m427, monkeypatch, tmp_path):
    world, jobs = _fake_world(tmp_path)
    monkeypatch.setattr(m427, "BATCHED", jobs[:3])
    with pytest.raises(AssertionError):
        getattr(m427, BRAKE)(world)


def test_b7_module_carries_no_wall_clock_and_world_names_no_repo_target():
    src = (REPO / "tests" / M427).read_text(encoding="utf-8")
    for needle in ("perf_counter", "monotonic", "time.time", "import time", "elapsed"):
        assert needle not in src, needle
    world = src[src.index("def world("):]
    world = world[:world.index("\ndef ", 1)]
    assert "REPO" not in world
    assert '"."' not in world and "'.'" not in world
