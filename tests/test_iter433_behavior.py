"""Iteration 433 behaviors: ``radar scan`` skips radar's OWN prd hand-off in the target.

THE ISOLATION CONTRACT IS HONORED.  Every expectation comes from ``pm.md``'s
Expected Behaviors 1-10, the README/contract, the register's own record files
(data, read for their ``check.fixtures``) and from running the CLI; no test was
written from the implementation source, the engineer's or reviewer's notes, or
any diff.

Ship hazards: no sha, no ``git show HEAD`` baseline and no file:line locator of a
ship-rewritten file (H1); the "unchanged" claims are INVARIANCES against a clean
target computed in the same run, plus fixed literals.  No wall-clock bound (H2),
no extras (H3).

Fixtures are built ONCE at module scope; every CLI call runs in a few child
interpreters that take a JSON job list on stdin (``main()`` per job), the same
seam ``test_iter427_behavior`` uses.  No network.
"""

from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import pytest

from _selfscan import selfscan, selfscan_run_cache  # noqa: F401  (autouse: run-wide cache)

REPO = pathlib.Path(__file__).resolve().parents[1]
CONTRACT = REPO / "docs" / "CONSUMER_CONTRACT.md"
GAPS = REPO / "gaps"

CHILD = r"""
import contextlib, io, json, os, sys
from agent_gap_radar.cli import main
jobs = json.loads(sys.stdin.read())
res = []
for args in jobs:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            rc = main(args)
        except SystemExit as e:
            rc = e.code if isinstance(e.code, int) else (0 if e.code is None else 2)
    res.append([rc or 0, out.getvalue(), err.getvalue()])
sys.stdout.write(json.dumps(res))
"""

GIT_ENV = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid")

FLAGLESS_KEYS = [
    "target", "target_name", "confidence_floor", "layer", "records_applied",
    "counts", "uncheckable", "findings", "baseline",
]
WITH_DOCS_KEYS = FLAGLESS_KEYS[:4] + ["radar_documents"] + FLAGLESS_KEYS[4:]
PRD_KEYS = ["project", "branchName", "description", "sourceGap", "stories"]
MD_LINE = ("Radar documents: `prd.json` -- 1 target file(s) not scanned "
           "(radar's own output: scan documents and prd hand-offs)")

#: Every argv this module hands to a child batch -- the seam proving no repo self-scan.
BATCHED: list[list[str]] = []


def _batch(jobs: list[list[str]]) -> list[tuple[int, str, str]]:
    BATCHED.extend(jobs)
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO / "src") + os.pathsep + env.get("PYTHONPATH", "")
    env["PYTHONHASHSEED"] = "0"
    proc = subprocess.run(
        [sys.executable, "-c", CHILD], input=json.dumps(jobs), cwd=REPO, env=env,
        capture_output=True, text=True, timeout=900,
    )
    assert proc.returncode == 0, proc.stderr
    return [tuple(r) for r in json.loads(proc.stdout)]


def _pbatch(jobs: list[list[str]], parts: int = 4) -> list[tuple[int, str, str]]:
    """Same as ``_batch`` but split over a few child processes; order is preserved."""
    if not jobs:
        return []
    size = -(-len(jobs) // parts)
    chunks = [jobs[i:i + size] for i in range(0, len(jobs), size)]
    with ThreadPoolExecutor(max_workers=len(chunks)) as ex:
        outs = list(ex.map(_batch, chunks))
    return [r for chunk in outs for r in chunk]


def _git(root: pathlib.Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, env=GIT_ENV, check=True, capture_output=True)


def _write(root: pathlib.Path, files: dict[str, str]) -> None:
    for rel, body in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf-8")


def _git_target(root: pathlib.Path, files: dict[str, str]) -> pathlib.Path:
    root.mkdir(parents=True)
    _write(root, files)
    _git(root, "init", "-q")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "init")
    return root


def _staged_target(root: pathlib.Path, files: dict[str, str]) -> pathlib.Path:
    """Index-only ``_git_target``: radar enumerates ``git ls-files`` (the index), so no commit."""
    root.mkdir(parents=True)
    _write(root, files)
    _git(root, "init", "-q")
    _git(root, "add", "-A")
    return root


def _records() -> dict[str, dict]:
    out = {}
    for p in sorted(GAPS.glob("GAP-*.json")):
        rec = json.loads(p.read_text(encoding="utf-8"))
        out[rec["id"]] = rec
    return out


def _side(rec: dict, side: str) -> dict[str, str] | None:
    fx = ((rec.get("check") or {}).get("fixtures") or {}).get(side)
    if not fx:
        return None
    if isinstance(fx, dict):
        return dict(fx)
    return {f["path"]: f["content"] for f in fx}


def _scan(t: pathlib.Path, *extra: str) -> list[str]:
    return ["scan", str(t), "--gaps", str(REPO), *extra]


def _ok(r: tuple[int, str, str], rc: int = 0) -> str:
    assert r[0] == rc, r
    assert r[1].endswith("\n") and not r[1].endswith("\n\n"), repr(r[1][-20:])
    return r[1]


def _f(doc: dict, gap: str) -> dict:
    (f,) = [f for f in doc["findings"] if f["gap_id"] == gap]
    return f


def _no_prefix(doc: dict, prefixes: tuple[str, ...]) -> None:
    for f in doc["findings"]:
        for loc in f["locations"]:
            assert not loc.startswith(prefixes), (f["gap_id"], loc)


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    if subprocess.run(["git", "--version"], capture_output=True).returncode != 0:
        pytest.skip("git unavailable")
    recs = _records()
    bad, good = _side(recs["GAP-020"], "bad"), _side(recs["GAP-020"], "good")
    assert bad and good
    base = tmp_path_factory.mktemp("iter433")
    clean = _git_target(base / "BAD" / "T", bad)
    pre = _batch([
        _scan(clean, "--gap", "GAP-020", "--prd"),          # 0 P6
        ["prd", str(REPO), "--gap", "GAP-020"],              # 1 P5
        ["prd", str(REPO), "--gap", "GAP-020", "--with-fixtures"],  # 2 WF
        _scan(clean, "--gap", "GAP-020", "--exit-code"),    # 3
        _scan(clean, "--json"),                             # 4
        _scan(clean),                                       # 5
    ])
    p6, p5, wf = _ok(pre[0]), _ok(pre[1]), _ok(pre[2])
    o6 = json.loads(p6)
    near = {}
    a = dict(o6)
    del a["branchName"]
    near["a"] = json.dumps(a, indent=2) + "\n"
    b = json.loads(p6)
    b["sourceGap"]["id"] = "GAP-20"
    near["b"] = json.dumps(b, indent=2) + "\n"
    c = dict(o6)
    c["sourceGap"] = "GAP-020"
    near["c"] = json.dumps(c, indent=2) + "\n"
    near["d"] = '{"stories": [], "notes": "uv.lock"}\n'
    near["e"] = json.dumps([o6], indent=2) + "\n"
    near["f"] = p6.rstrip().rstrip("}")
    t = {
        "p6": _git_target(base / "P6T" / "T", {**bad, "prd.json": p6}),
        "p5": _git_target(base / "P5T" / "T", {**bad, "prd.json": p5}),
        "shape": _git_target(base / "SHAPE" / "T", {**bad, "scripts/ralph/prd.json": p6,
                                              "loop/handoff.txt": p6}),
        "good": _git_target(base / "GOOD" / "T", {**good, "prd.json": wf}),
        "good_clean": _git_target(base / "GOODC" / "T", good),
    }
    for k, body in near.items():
        t[f"near_{k}"] = _git_target(base / f"NEAR-{k}" / "T", {**bad, "prd.json": body})
    p6_file = base / "p6-outside.json"
    p6_file.write_text(p6, encoding="utf-8")
    jobs = {}
    for k in ("p6", "p5"):
        jobs[f"{k}_rc"] = _scan(t[k], "--gap", "GAP-020", "--exit-code")
        jobs[f"{k}_json"] = _scan(t[k], "--json")
        jobs[f"{k}_md"] = _scan(t[k])
    jobs["shape_rc"] = _scan(t["shape"], "--gap", "GAP-020", "--exit-code")
    jobs["shape_json"] = _scan(t["shape"], "--json")
    jobs["good_json"] = _scan(t["good"], "--json")
    jobs["good_clean_json"] = _scan(t["good_clean"], "--json")
    for k in near:
        jobs[f"near_{k}_rc"] = _scan(t[f"near_{k}"], "--gap", "GAP-020", "--exit-code")
        jobs[f"near_{k}_json"] = _scan(t[f"near_{k}"], "--json")
    jobs["baseline"] = _scan(clean, "--baseline", str(p6_file), "--exit-code")
    names = list(jobs)
    res = dict(zip(names, _pbatch([jobs[n] for n in names], parts=3)))
    return {"base": base, "pre": pre, "p6": p6, "p5": p5, "wf": wf, "res": res,
            "p6_file": p6_file, "near": near, "t": t, "clean": clean}


# -- precondition: the inputs are what the spec names --
def test_pre_inputs_have_the_documented_prd_keys(world):
    assert list(json.loads(world["p6"])) == PRD_KEYS + ["finding"]
    assert list(json.loads(world["p5"])) == PRD_KEYS
    assert json.loads(world["p6"])["sourceGap"]["id"] == "GAP-020"
    assert world["pre"][3][0] == 1, world["pre"][3]   # clean BAD is red


# -- 1: the fail-open is closed --
def _b1(world, k):
    r = world["res"]
    assert r[f"{k}_rc"][0] == 1, r[f"{k}_rc"]
    d = json.loads(_ok(r[f"{k}_json"]))
    assert _f(d, "GAP-020")["verdict"] == "PRESENT"
    _no_prefix(d, ("prd.json",))
    return d


def test_b1_committed_p6_keeps_the_gate_red_and_gap020_present(world):
    _b1(world, "p6")


def test_b1_verdicts_equal_the_clean_target(world):
    d = json.loads(_ok(world["res"]["p6_json"]))
    clean = json.loads(world["pre"][4][1])
    assert d["counts"] == clean["counts"]
    pairs = lambda x: [(f["gap_id"], f["verdict"], f["locations"]) for f in x["findings"]]
    assert pairs(d) == pairs(clean)


# -- 2: displayed, never silent --
def _b2(world, k):
    r = world["res"]
    d = json.loads(_ok(r[f"{k}_json"]))
    assert d["radar_documents"] == ["prd.json"]
    assert list(d) == WITH_DOCS_KEYS
    keys = list(d)
    assert keys[keys.index("radar_documents") + 1] == "records_applied"
    md = _ok(r[f"{k}_md"])
    lines = md.split("\n")
    assert lines.count(MD_LINE) == 1
    assert sum(1 for l in lines if l.startswith("Radar documents:")) == 1
    i = next(i for i, l in enumerate(lines) if l.startswith("Target: "))
    assert lines[i + 1] == MD_LINE
    # the disclosure is the ONLY difference from the clean target, on both surfaces
    # every target is a directory named `T`; only the typed path differs
    got = "\n".join(l for l in lines if l != MD_LINE).replace(str(world["t"][k]), "<T>")
    assert got == world["pre"][5][1].replace(str(world["clean"]), "<T>")
    d.pop("radar_documents")
    clean = json.loads(world["pre"][4][1])
    assert list(d) == list(clean) == FLAGLESS_KEYS
    assert d["target_name"] == clean["target_name"] == "T"
    assert {k2: v for k2, v in d.items() if k2 != "target"} == {
        k2: v for k2, v in clean.items() if k2 != "target"}


def test_b2_p6_listed_under_radar_documents_and_one_markdown_line(world):
    _b2(world, "p6")


def test_b2_clean_target_has_no_disclosure(world):
    assert "radar_documents" not in json.loads(world["pre"][4][1])
    assert "Radar documents:" not in world["pre"][5][1]


# -- 3: both prd producers --
def test_b3_p5_closes_the_fail_open_too(world):
    _b1(world, "p5")


def test_b3_p5_is_displayed_the_same_way(world):
    _b2(world, "p5")


# -- 4: shape, not name --
def test_b4_two_renamed_copies_both_listed_ascending_and_skipped(world):
    r = world["res"]
    assert r["shape_rc"][0] == 1, r["shape_rc"]
    d = json.loads(_ok(r["shape_json"]))
    assert d["radar_documents"] == ["loop/handoff.txt", "scripts/ralph/prd.json"]
    assert _f(d, "GAP-020")["verdict"] == "PRESENT"
    _no_prefix(d, ("loop/handoff.txt", "scripts/ralph/prd.json"))


# -- 5: the exhibit direction is skipped too --
def test_b5_with_fixtures_handoff_in_good_target_is_listed_and_not_cited(world):
    assert "reproductionSample" in world["wf"]
    d = json.loads(_ok(world["res"]["good_json"]))
    assert d["radar_documents"] == ["prd.json"]
    _no_prefix(d, ("prd.json",))
    clean = json.loads(_ok(world["res"]["good_clean_json"]))
    assert _f(d, "GAP-020")["verdict"] == _f(clean, "GAP-020")["verdict"]
    assert _f(d, "GAP-020")["locations"] == _f(clean, "GAP-020")["locations"]
    assert d["counts"] == clean["counts"]


# -- 6: near shapes are still read as code --
@pytest.mark.parametrize("k", list("abcdef"))
def test_b6_near_shape_is_not_recognised_and_still_read(world, k):
    r = world["res"]
    d = json.loads(_ok(r[f"near_{k}_json"]))
    assert "radar_documents" not in d
    assert list(d) == FLAGLESS_KEYS
    f = _f(d, "GAP-020")
    assert f["verdict"] == "ABSENT", f
    assert any(l.startswith("prd.json:") for l in f["locations"]), f["locations"]
    assert r[f"near_{k}_rc"][0] == 0, r[f"near_{k}_rc"]


def test_b6_near_shapes_are_what_the_spec_names(world):
    n = world["near"]
    assert "branchName" not in json.loads(n["a"])
    assert json.loads(n["b"])["sourceGap"]["id"] == "GAP-20"
    assert json.loads(n["c"])["sourceGap"] == "GAP-020"
    assert isinstance(json.loads(n["e"]), list)
    with pytest.raises(json.JSONDecodeError):
        json.loads(n["f"])


# -- 7: register-wide round trip --
@pytest.fixture(scope="module")
def sweep(tmp_path_factory):
    if subprocess.run(["git", "--version"], capture_output=True).returncode != 0:
        pytest.skip("git unavailable")
    base = tmp_path_factory.mktemp("iter433sweep")
    bads = {gid: bad for gid, rec in _records().items() if (bad := _side(rec, "bad"))}
    ids = sorted(bads)
    with ThreadPoolExecutor(max_workers=8) as ex:
        built = list(ex.map(lambda g: _staged_target(base / g, bads[g]), ids))
    targets = dict(zip(ids, built))
    phase1 = []
    for gid in ids:
        phase1 += [_scan(targets[gid], "--gap", gid, "--exit-code"),
                   _scan(targets[gid], "--gap", gid, "--prd")]
    r1 = _pbatch(phase1)
    # The register-side ``prd`` hand-off runs only where the target-side one failed.
    failed = [gid for i, gid in enumerate(ids) if r1[2 * i + 1][0] != 0]
    fallback = dict(zip(failed, _pbatch([["prd", str(REPO), "--gap", g] for g in failed])))
    rc0, handoff = {}, {}
    for i, gid in enumerate(ids):
        e, sp = r1[2 * i:2 * i + 2]
        pp = fallback.get(gid)
        rc0[gid] = e[0]
        handoff[gid] = sp[1] if sp[0] == 0 else pp[1]
        assert handoff[gid].strip(), (gid, sp, pp)
        (targets[gid] / "prd.json").write_text(handoff[gid], encoding="utf-8")
    with ThreadPoolExecutor(max_workers=8) as ex:
        list(ex.map(lambda g: _git(targets[g], "add", "prd.json"), ids))
    phase2 = []
    for gid in ids:
        phase2 += [_scan(targets[gid], "--gap", gid, "--exit-code"),
                   _scan(targets[gid], "--gap", gid, "--json")]
    r2 = _pbatch(phase2)
    after = {gid: r2[2 * i] for i, gid in enumerate(ids)}
    docs = {gid: r2[2 * i + 1] for i, gid in enumerate(ids)}
    return {"base": base, "ids": ids, "rc0": rc0, "after": after, "docs": docs,
            "handoff": handoff}


def test_b7_every_fixtured_record_keeps_its_rc_after_committing_its_handoff(sweep):
    assert len(sweep["ids"]) >= 100, len(sweep["ids"])   # liveness: measured 114
    moved = {g: (sweep["rc0"][g], sweep["after"][g][0]) for g in sweep["ids"]
             if sweep["after"][g][0] != sweep["rc0"][g]}
    assert moved == {}, moved


def test_b7_bad_fixtures_are_red_before_the_handoff(sweep):
    red = [g for g in sweep["ids"] if sweep["rc0"][g] == 1]
    assert len(red) >= 100, len(red)


def test_b7_every_handoff_is_a_prd_and_listed_and_never_cited(sweep):
    for g in sweep["ids"]:
        h = json.loads(sweep["handoff"][g])
        assert list(h)[:5] == PRD_KEYS, g
        assert h["sourceGap"]["id"] == g
        d = json.loads(_ok(sweep["docs"][g]))
        assert d["radar_documents"] == ["prd.json"], g
        _no_prefix(d, ("prd.json",))


def test_b7_sweep_scans_only_scratch_targets(sweep):
    base = sweep["base"].resolve()
    scans = [j for j in BATCHED if j[:1] == ["scan"] and
             pathlib.Path(j[1]).resolve().is_relative_to(base)]
    assert len(scans) >= 4 * len(sweep["ids"]), len(scans)
    assert REPO not in {pathlib.Path(j[1]).resolve() for j in BATCHED if j[:1] == ["scan"]}


# -- 8: self-scan unmoved --
def test_b8_self_scan_carries_no_radar_documents():
    js, md = selfscan(("--json",)), selfscan(())
    assert js[0] in (0, 1), js[2]
    d = json.loads(js[1])
    assert "radar_documents" not in d
    assert list(d) == FLAGLESS_KEYS
    assert "Radar documents:" not in md[1]
    for doc in (js[1], md[1]):
        assert doc.endswith("\n") and not doc.endswith("\n\n"), repr(doc[-20:])


def test_b8_self_scan_json_and_markdown_agree_on_counts():
    d = json.loads(selfscan(("--json",))[1])
    md = selfscan(())[1]
    assert d["records_applied"] >= 100
    assert f"Register records applied: {d['records_applied']}" in md


# -- 9: --baseline door unchanged --
def test_b9_a_prd_is_still_not_a_baseline(world):
    rc, out, err = world["res"]["baseline"]
    assert rc == 2, (rc, out, err)
    assert out == ""
    last = [l for l in err.split("\n") if l.strip()][-1]
    assert last == f"Error: not a scan document: {world['p6_file']}"


# -- 10: contract states the rule --
def _scan_row() -> str:
    rows = [l for l in CONTRACT.read_text(encoding="utf-8").split("\n")
            if l.startswith("| `radar scan ")]
    assert len(rows) == 1, len(rows)
    return rows[0]


def test_b10_contract_names_the_prd_shape():
    row = _scan_row()
    for k in PRD_KEYS:
        assert f"`{k}`" in row, k
    assert "sourceGap.id" in row
    assert "gap id" in row.lower()


def test_b10_contract_keeps_the_iter427_needles():
    row = _scan_row()
    for needle in ("# Gap scan: ", "Target: ", "applies_when", "present_when",
                   "mitigated_when", "radar_documents", "Radar documents:",
                   "radar's own output: scan documents and prd hand-offs", "by SHAPE"):
        assert needle in row, needle
    for k in ("target", "target_name", "confidence_floor", "records_applied",
              "counts", "findings", "baseline"):
        assert f"`{k}`" in row, k
    low = row.lower()
    assert "absent when no" in low
    assert "no rule" in low
