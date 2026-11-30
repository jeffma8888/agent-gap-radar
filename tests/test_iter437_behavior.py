"""Iteration 437 behaviors: ``radar scan <target> --closes PRD.json``, a closure gate.

THE ISOLATION CONTRACT IS HONORED.  Every expectation comes from ``pm.md``'s
Expected Behaviors 1-9, the README/contract, the register's own record files
(data, read for their ``check.fixtures``) and from running the CLI; no test was
written from the implementation source, the engineer's or reviewer's notes, or
any diff.

Ship hazards: no sha, no ``git show HEAD`` baseline, no file:line locator (H1);
every "byte-identical" claim compares two runs made in the same session.  No
wall-clock bound (H2), no extras (H3).

Isolation from other modules (the iter-436 revert): this module imports no other
test module and records nothing in a module-global list.  Fixtures are tmp_path
git targets built from GAP-020's own ``check.fixtures``; every CLI call runs in a
child interpreter that takes a JSON job list on stdin (``main()`` per job).  No
network.
"""

from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
GAPS_DIR = REPO / "gaps"
GID = "GAP-020"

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


def _batch(jobs: list[list[str]]) -> list[tuple[int, str, str]]:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO / "src") + os.pathsep + env.get("PYTHONPATH", "")
    env["PYTHONHASHSEED"] = "0"
    proc = subprocess.run(
        [sys.executable, "-c", CHILD], input=json.dumps(jobs), cwd=REPO, env=env,
        capture_output=True, text=True, timeout=900,
    )
    assert proc.returncode == 0, proc.stderr
    return [tuple(r) for r in json.loads(proc.stdout)]


def _record_fixtures() -> dict:
    (path,) = sorted(GAPS_DIR.glob(f"{GID}-*.json"))
    return json.loads(path.read_text(encoding="utf-8"))["check"]["fixtures"]


def _git(cwd: pathlib.Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, env=GIT_ENV, check=True,
                   capture_output=True, text=True)


def _write_tree(root: pathlib.Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")


def _make_target(base: pathlib.Path, case: str, files: dict[str, str]) -> pathlib.Path:
    t = base / case / "T"
    t.mkdir(parents=True)
    _git(t, "init", "-q")
    _write_tree(t, files)
    _git(t, "add", "-A")
    _git(t, "commit", "-q", "-m", "init")
    return t


def _scan(target, *extra: str) -> list[str]:
    return ["scan", str(target), "--gaps", "gaps", *extra]


def _last_err_line(err: str) -> str:
    lines = [ln for ln in err.splitlines() if ln.strip()]
    return lines[-1] if lines else ""


def _assert_refused(res, *needles: str) -> None:
    rc, out, err = res
    assert rc == 2, res
    assert out == "", res
    last = _last_err_line(err)
    assert last.startswith("Error: "), res
    for n in needles:
        assert n in last, (n, res)
    assert "Traceback" not in err, res
    # a closure refusal, not argparse rejecting an unknown flag
    assert "usage:" not in err and "unrecognized arguments" not in err, res
    assert err.endswith("\n") and not err.endswith("\n\n"), res


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    fx = _record_fixtures()
    base = tmp_path_factory.mktemp("iter437")
    bad = _make_target(base, "bad", fx["bad"])

    # "Fixed": the SAME repo, tracked files replaced by the good fixture, committed.
    fixed = _make_target(base, "fixed", fx["bad"])
    for rel in fx["bad"]:
        if rel not in fx["good"]:
            _git(fixed, "rm", "-q", rel)
    _write_tree(fixed, fx["good"])
    _git(fixed, "add", "-A")
    _git(fixed, "commit", "-q", "-m", "fix")

    # "Deleted": every exhibiting file git-rm'd; a neutral file keeps the repo non-empty.
    deleted = _make_target(base, "deleted", fx["bad"])
    for rel in fx["bad"]:
        _git(deleted, "rm", "-q", rel)
    (deleted / "NOTES.txt").write_text("nothing here\n", encoding="utf-8")
    _git(deleted, "add", "-A")
    _git(deleted, "commit", "-q", "-m", "delete")

    p1 = _batch([
        _scan(bad, "--gap", GID, "--prd"),
        _scan(bad, "--json"),
        ["prd", "gaps", "--gap", "GAP-033"],
        ["prd", "gaps", "--gap", GID],
        _scan(deleted, "--gap", GID, "--json"),
    ])
    for r in p1:
        assert r[0] == 0, r
    prd_text, bad_json, prd033_text, prd_radar_text, deleted_json = (r[1] for r in p1)

    pdir = base / "prds"
    pdir.mkdir()
    P = pdir / "P.json"
    P.write_text(prd_text, encoding="utf-8")
    prd = json.loads(prd_text)

    def _put(name: str, obj) -> pathlib.Path:
        p = pdir / name
        p.write_text(obj if isinstance(obj, str) else json.dumps(obj, indent=2) + "\n",
                     encoding="utf-8")
        return p

    unknown = json.loads(prd_text)
    unknown["sourceGap"]["id"] = "GAP-999"
    null_closure = json.loads(prd_text)
    null_closure["sourceGap"]["check"]["closure"]["verdict"] = None
    no_closure = json.loads(prd_text)
    del no_closure["sourceGap"]["check"]["closure"]
    no_source = json.loads(prd_text)
    del no_source["sourceGap"]

    # A second source gap X (not GAP-020), chosen at run time: PRESENT on `bad`.
    other_ids = [f["gap_id"] for f in json.loads(bad_json)["findings"]
                 if f["verdict"] == "PRESENT" and f["gap_id"] != GID]

    paths = {
        "P": P,
        "unknown": _put("unknown.json", unknown),
        "null_closure": _put("null_closure.json", null_closure),
        "no_closure": _put("no_closure.json", no_closure),
        "prd033": _put("prd033.json", prd033_text),
        "prd_radar": _put("prd_radar.json", prd_radar_text),
        "invalid": _put("invalid.json", "{not json\n"),
        "array": _put("array.json", "[1, 2]\n"),
        "no_source": _put("no_source.json", no_source),
        "scanjson": _put("scanjson.json", bad_json),
    }
    adir = pdir / "a_dir.json"
    adir.mkdir()
    paths["dir"] = adir
    paths["missing"] = pdir / "missing.json"

    jobs: dict[str, list[str]] = {
        # behavior 1, 4
        "bad_closes": _scan(bad, "--closes", str(P)),
        "bad_gap": _scan(bad, "--gap", GID),
        "bad_closes_json": _scan(bad, "--closes", str(P), "--json"),
        "bad_gap_json": _scan(bad, "--gap", GID, "--json"),
        # behavior 2, 4
        "fixed_closes": _scan(fixed, "--closes", str(P)),
        "fixed_gap": _scan(fixed, "--gap", GID),
        "fixed_closes_json": _scan(fixed, "--closes", str(P), "--json"),
        "fixed_gap_json": _scan(fixed, "--gap", GID, "--json"),
        # behavior 3
        "deleted_closes": _scan(deleted, "--closes", str(P)),
        "deleted_closes_json": _scan(deleted, "--closes", str(P), "--json"),
        # behavior 5
        "unknown_closes": _scan(bad, "--closes", str(paths["unknown"])),
        "unknown_gap": _scan(bad, "--gap", "GAP-999"),
        # behavior 6
        "null_closure": _scan(bad, "--closes", str(paths["null_closure"])),
        "no_closure": _scan(bad, "--closes", str(paths["no_closure"])),
        "prd033": _scan(bad, "--closes", str(paths["prd033"])),
        # behavior 9
        "help": ["scan", "--help"],
        "bad_floor5": _scan(bad, "--closes", str(P), "--floor", "5"),
        "bad_floor1": _scan(bad, "--closes", str(P), "--floor", "1"),
        "fixed_floor5": _scan(fixed, "--closes", str(P), "--floor", "5"),
        "fixed_radar_prd": _scan(fixed, "--closes", str(paths["prd_radar"])),
        "bad_radar_prd": _scan(bad, "--closes", str(paths["prd_radar"])),
        "fixed_named": _scan(fixed, "--closes", str(P), "--name", "someone-else"),
        "fixed_named_gap": _scan(fixed, "--gap", GID, "--name", "someone-else"),
    }
    # behavior 7: spelled with a redundant "./" segment, so "as typed" is observable
    for key in ("missing", "dir", "invalid", "array", "no_source", "scanjson"):
        typed = str(paths[key].parent) + "/./" + paths[key].name
        jobs[f"notprd_{key}"] = _scan(bad, "--closes", typed)
    # behavior 8: refusals before any read -- nothing at either path exists
    ghost_t, ghost_p = str(base / "ghost" / "T"), str(base / "ghost" / "p.json")
    conflicts = {
        "--prd": ["--prd"],
        "--exit-code": ["--exit-code"],
        "--gap": ["--gap", GID],
        "--baseline": ["--baseline", str(base / "ghost" / "b.json")],
    }
    for flag, extra in conflicts.items():
        jobs[f"conflict{flag}"] = ["scan", ghost_t, "--gaps", "gaps",
                                   "--closes", ghost_p, *extra]
        jobs[f"conflict_first{flag}"] = ["scan", ghost_t, "--gaps", "gaps",
                                         *extra, "--closes", ghost_p]
    # behavior 5, second X
    if other_ids:
        jobs["other_prd"] = _scan(bad, "--gap", other_ids[0], "--prd")

    keys = list(jobs)
    res = dict(zip(keys, _batch([jobs[k] for k in keys])))

    other = None
    if other_ids and res["other_prd"][0] == 0:
        op = json.loads(res["other_prd"][1])
        if (op.get("sourceGap", {}).get("check") or {}).get("closure", {}).get("verdict") == "ABSENT":
            opath = _put("other.json", res["other_prd"][1])
            (r,) = _batch([_scan(bad, "--closes", str(opath), "--json")])
            other = (other_ids[0], r)

    return {
        "res": res, "jobs": jobs, "prd": prd, "paths": paths, "other": other,
        "deleted_json": json.loads(deleted_json),
        "prd033": json.loads(prd033_text), "prd_radar": json.loads(prd_radar_text),
    }


# --------------------------------------------------------------------------- fixture sanity


def test_fixture_prd_is_the_spec_shape(world):
    prd = world["prd"]
    assert prd["sourceGap"]["id"] == GID
    assert prd["sourceGap"]["check"]["closure"]["verdict"] == "ABSENT"


def test_fixture_deleted_target_reads_not_applicable(world):
    (f,) = world["deleted_json"]["findings"]
    assert f["gap_id"] == GID
    assert f["verdict"] == "NOT_APPLICABLE"


# --------------------------------------------------------------------------- behavior 1


def test_b1_still_present_exits_1_with_the_gap_document(world):
    r = world["res"]
    rc, out, err = r["bad_closes"]
    assert rc == 1, r["bad_closes"]
    assert err == ""
    assert out == r["bad_gap"][1]
    assert out.endswith("\n") and not out.endswith("\n\n")
    assert GID in out


# --------------------------------------------------------------------------- behavior 2


def test_b2_fixed_exits_0_with_the_gap_document(world):
    r = world["res"]
    rc, out, err = r["fixed_closes"]
    assert rc == 0, r["fixed_closes"]
    assert err == ""
    assert out == r["fixed_gap"][1]
    assert out.endswith("\n") and not out.endswith("\n\n")
    fj = json.loads(r["fixed_gap_json"][1])
    assert [f["verdict"] for f in fj["findings"]] == ["ABSENT"]


# --------------------------------------------------------------------------- behavior 3


@pytest.mark.parametrize("key", ["deleted_closes", "deleted_closes_json"])
def test_b3_deleted_code_is_not_closure(world, key):
    _assert_refused(world["res"][key], GID, "NOT_APPLICABLE")


# --------------------------------------------------------------------------- behavior 4


@pytest.mark.parametrize("case,rc", [("bad", 1), ("fixed", 0)])
def test_b4_json_same_rc_and_bytes_as_gap_json(world, case, rc):
    r = world["res"]
    got = r[f"{case}_closes_json"]
    assert got[0] == rc == r[f"{case}_closes"][0], got
    assert got[2] == ""
    assert got[1] == r[f"{case}_gap_json"][1]
    assert got[1].endswith("\n") and not got[1].endswith("\n\n")


# --------------------------------------------------------------------------- behavior 5


def test_b5_narrowing_is_the_prd_source_gap(world):
    payload = json.loads(world["res"]["bad_closes_json"][1])
    assert [f["gap_id"] for f in payload["findings"]] == [GID]


def test_b5_narrowing_follows_a_different_source_gap(world):
    if world["other"] is None:
        pytest.skip("no second PRESENT gap with an ABSENT closure verdict on the fixture")
    gid, (rc, out, err) = world["other"]
    assert rc == 1, (rc, out, err)
    assert [f["gap_id"] for f in json.loads(out)["findings"]] == [gid]


def test_b5_unknown_source_gap_uses_gap_wording(world):
    r = world["res"]
    assert "no such gap" in r["unknown_gap"][2]
    _assert_refused(r["unknown_closes"], "no such gap", "GAP-999")


# --------------------------------------------------------------------------- behavior 6


@pytest.mark.parametrize("key,gid", [("null_closure", GID), ("no_closure", GID),
                                     ("prd033", "GAP-033")])
def test_b6_uncheckable_closure_is_refused(world, key, gid):
    if key == "prd033":
        assert world["prd033"]["sourceGap"]["check"]["closure"]["verdict"] is None
    res = world["res"][key]
    _assert_refused(res, gid)
    assert "closure" in _last_err_line(res[2]).lower(), res


# --------------------------------------------------------------------------- behavior 7


@pytest.mark.parametrize("key", ["missing", "dir", "invalid", "array", "no_source",
                                 "scanjson"])
def test_b7_not_a_prd_is_refused_naming_the_typed_path(world, key):
    job = world["jobs"][f"notprd_{key}"]
    typed = job[job.index("--closes") + 1]
    assert "/./" in typed
    _assert_refused(world["res"][f"notprd_{key}"], "--closes", typed)


# --------------------------------------------------------------------------- behavior 8


@pytest.mark.parametrize("order", ["conflict", "conflict_first"])
@pytest.mark.parametrize("flag", ["--prd", "--exit-code", "--gap", "--baseline"])
def test_b8_conflicts_refused_before_any_read(world, flag, order):
    _assert_refused(world["res"][f"{order}{flag}"], flag)


# --------------------------------------------------------------------------- behavior 9


def test_b9_help_lists_closes(world):
    rc, out, err = world["res"]["help"]
    assert rc == 0
    assert "--closes" in out


@pytest.mark.parametrize("key,rc", [("bad_floor5", 1), ("bad_floor1", 1),
                                    ("fixed_floor5", 0)])
def test_b9_floor_does_not_change_the_verdict(world, key, rc):
    got = world["res"][key]
    assert got[0] == rc, got
    assert got[2] == ""


def test_b9_project_is_never_compared(world):
    r = world["res"]
    assert world["prd_radar"]["project"] == "agent-gap-radar"
    assert r["fixed_radar_prd"][0] == 0, r["fixed_radar_prd"]
    assert r["fixed_radar_prd"][1] == r["fixed_gap"][1]
    assert r["bad_radar_prd"][0] == 1, r["bad_radar_prd"]
    assert r["fixed_named"][0] == 0, r["fixed_named"]
    assert r["fixed_named"][1] == r["fixed_named_gap"][1]
    assert "someone-else" in r["fixed_named"][1]


def test_b9_gap_scan_without_closes_keeps_its_rc_and_bytes(world):
    # The flagless `--gap` scan stays a report, not a gate: rc 0 on both shapes,
    # and the two targets read differently (PRESENT vs ABSENT).
    r = world["res"]
    assert r["bad_gap"][0] == 0 and r["fixed_gap"][0] == 0
    assert r["bad_gap"][1] != r["fixed_gap"][1]
    assert json.loads(r["bad_gap_json"][1])["findings"][0]["verdict"] == "PRESENT"
