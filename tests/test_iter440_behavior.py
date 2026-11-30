"""Iteration 440 behaviors: ``scan --exclude ... --prd`` records ``finding.exclude``
and ``scan --closes`` re-applies it, so the closure gate cannot fail open off a
file the originating scan excluded.

THE ISOLATION CONTRACT IS HONORED for the assertions: every expectation comes
from ``pm.md``'s Expected Behaviors 1-10, the README/contract and the CLI's own
output; no test encodes implementation source or a diff.

Ship hazards: no sha, no ``git show HEAD`` baseline, no file:line locator (H1);
every "byte-identical" claim compares two runs made in the same session.  No
wall-clock bound (H2), no extras (H3).  This module imports no other test module
and keeps no module-global recorder.  Every CLI call runs in one child
interpreter per phase that takes a JSON job list on stdin.  No network.
"""

from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
GAPS = str(REPO / "gaps")
GID = "GAP-020"

CHILD = r"""
import contextlib, io, json, sys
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


def _batch(jobs):
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO / "src") + os.pathsep + env.get("PYTHONPATH", "")
    env["PYTHONHASHSEED"] = "0"
    proc = subprocess.run([sys.executable, "-c", CHILD], input=json.dumps(jobs),
                          cwd=REPO, env=env, capture_output=True, text=True, timeout=900)
    assert proc.returncode == 0, proc.stderr[-3000:]
    return [tuple(r) for r in json.loads(proc.stdout)]


def _git(root, *args):
    subprocess.run(["git", "-c", "commit.gpgsign=false", *args], cwd=root, env=GIT_ENV,
                   check=True, capture_output=True, timeout=120)


def _commit_all(root, msg):
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", msg)


def _write(root, rel, text):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


MALFORMED = {"string": "vendor/**", "int": [1], "empty": [""], "blank": ["  "]}


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    base = tmp_path_factory.mktemp("iter440")
    t = base / "T"
    t.mkdir()
    _git(t, "init", "-q")
    _write(t, "run.py", 'benchmark = 1\nresult = {"passed": True}\n')
    _write(t, "vendor/lib/NOTES.py", "# pins via uv.lock\n")
    _commit_all(t, "bad")
    T = str(t)
    # T2 holds only the bad file, so a flagless scan --prd has a PRESENT finding.
    t2 = base / "T2"
    t2.mkdir()
    _git(t2, "init", "-q")
    _write(t2, "run.py", 'benchmark = 1\nresult = {"passed": True}\n')
    _commit_all(t2, "bad")
    g = ["--gaps", GAPS]
    sc = ["scan", T, *g, "--gap", GID]

    # Phase 1: prd writers and the typed-scan oracles on the bad target.
    p1 = {
        "prd_ex": [*sc, "--exclude", "vendor/**", "--prd"],
        "prd_bab": [*sc, "--exclude", "b/**", "--exclude", "a/**", "--exclude", "a/**", "--prd"],
        "json_bab": [*sc, "--exclude", "b/**", "--exclude", "a/**", "--exclude", "a/**", "--json"],
        "prd_bab_v": [*sc, "--exclude", "b/**", "--exclude", "a/**", "--exclude", "a/**",
                      "--exclude", "vendor/**", "--prd"],
        "prd_plain": ["scan", str(t2), *g, "--gap", GID, "--prd"],
        "prd_plain2": ["scan", str(t2), *g, "--gap", GID, "--prd"],
        "rprd": ["prd", GAPS, "--gap", GID],
        "rprd2": ["prd", GAPS, "--gap", GID],
        "typed_ex": [*sc, "--exclude", "vendor/**"],
        "typed_ex_json": [*sc, "--exclude", "vendor/**", "--json"],
        "typed_plain": [*sc],
        "typed_plain_json": [*sc, "--json"],
        "typed_dv": [*sc, "--exclude", "docs/**", "--exclude", "vendor/**"],
        "typed_d": [*sc, "--exclude", "docs/**"],
    }
    names = list(p1)
    r1 = dict(zip(names, _batch([p1[n] for n in names])))

    # Write the prd files the reader phase consumes.
    hand = base / "hand"
    hand.mkdir()
    P = hand / "P.json"
    P.write_text(r1["prd_ex"][1], encoding="utf-8")
    prd_ex = json.loads(r1["prd_ex"][1])
    stripped = json.loads(r1["prd_ex"][1])
    stripped["finding"].pop("exclude", None)
    PS = hand / "P_stripped.json"
    # Finished copies (every story passes) for `prd --after`.
    done = json.loads(r1["prd_ex"][1])
    for st in done["stories"]:
        st["passes"] = True
    PD = hand / "P_done.json"
    PD.write_text(json.dumps(done, indent=2) + "\n", encoding="utf-8")
    done_s = json.loads(json.dumps(done))
    done_s["finding"].pop("exclude", None)
    PDS = hand / "P_done_stripped.json"
    PDS.write_text(json.dumps(done_s, indent=2) + "\n", encoding="utf-8")
    PS.write_text(json.dumps(stripped, indent=2) + "\n", encoding="utf-8")
    PP = hand / "P_plain.json"
    PP.write_text(r1["prd_plain"][1], encoding="utf-8")
    PR = hand / "P_radar_prd.json"
    PR.write_text(r1["rprd"][1], encoding="utf-8")
    nofind = json.loads(r1["prd_plain"][1])
    nofind.pop("finding", None)
    PN = hand / "P_nofinding.json"
    PN.write_text(json.dumps(nofind, indent=2) + "\n", encoding="utf-8")
    bad = {}
    for k, v in MALFORMED.items():
        d = json.loads(r1["prd_ex"][1])
        d["finding"]["exclude"] = v
        bp = hand / f"P_bad_{k}.json"
        bp.write_text(json.dumps(d, indent=2) + "\n", encoding="utf-8")
        bad[k] = str(bp)
    allx = json.loads(r1["prd_ex"][1])
    allx["finding"]["exclude"] = ["**"]
    PA = hand / "P_all.json"
    PA.write_text(json.dumps(allx, indent=2) + "\n", encoding="utf-8")

    cl = ["scan", T, *g, "--closes"]
    p2 = {
        "close": [*cl, str(P)],
        "close2": [*cl, str(P)],
        "close_json": [*cl, str(P), "--json"],
        "close_d": [*cl, str(P), "--exclude", "docs/**"],
        "close_v": [*cl, str(P), "--exclude", "vendor/**"],
        "close_plain": [*cl, str(PP)],
        "close_plain_json": [*cl, str(PP), "--json"],
        "close_plain_d": [*cl, str(PP), "--exclude", "docs/**"],
        "close_rprd": [*cl, str(PR)],
        "close_rprd_v": [*cl, str(PR), "--exclude", "vendor/**"],
        "close_nofind": [*cl, str(PN)],
        "close_nofind_v": [*cl, str(PN), "--exclude", "vendor/**"],
        "close_all": [*cl, str(PA)],
        "after": ["prd", GAPS, "--after", str(PD)],
        "after_stripped": ["prd", GAPS, "--after", str(PDS)],
        "after_open": ["prd", GAPS, "--after", str(P)],
        "after_open_stripped": ["prd", GAPS, "--after", str(PS)],
    }
    for k, v in bad.items():
        p2[f"bad_{k}"] = [*cl, v]
        p2[f"bad_{k}_nogaps"] = ["scan", T, "--gaps", str(base / "nonexistent-dir"),
                                 "--closes", v]
    n2 = list(p2)
    r2 = dict(zip(n2, _batch([p2[n] for n in n2])))

    # Phase 3: a real, non-excluded mitigation lands; P (committed) is also a hand-off.
    _write(t, "env.py", 'LOCK = "uv.lock"\n')
    _commit_all(t, "good")
    p3 = {"close_good": [*cl, str(P)], "close_good_json": [*cl, str(P), "--json"]}
    n3 = list(p3)
    r3 = dict(zip(n3, _batch([p3[n] for n in n3])))
    _write(t, "prd.json", r1["prd_ex"][1])
    _commit_all(t, "handoff")
    r4 = dict(zip(["scan_prdjson"], _batch([["scan", T, *g]])))
    return {"T": T, "base": base, "P": str(P), "prd_ex": prd_ex, "bad": bad,
            "r1": r1, "r2": r2, "r3": r3, "r4": r4}


def _one_newline(s):
    assert s.endswith("\n") and not s.endswith("\n\n"), repr(s[-40:])


# --- behavior 1: the writer records the globs --------------------------------

def test_b1_prd_records_exclude_as_last_finding_key(world):
    rc, out, err = world["r1"]["prd_ex"]
    assert rc == 0, err
    _one_newline(out)
    finding = json.loads(out)["finding"]
    assert list(finding)[-1] == "exclude"
    assert finding["exclude"] == ["vendor/**"]
    assert list(finding)[:4] == ["verdict", "confidence", "below_floor", "locations"]


def test_b1_other_finding_keys_match_the_plain_prd_layout(world):
    plain = json.loads(world["r1"]["prd_plain"][1])["finding"]
    ex = world["prd_ex"]["finding"]
    assert [k for k in ex if k != "exclude"] == list(plain)


def test_b1_globs_sorted_deduplicated_and_equal_json_exclude_globs(world):
    rc, out, err = world["r1"]["prd_bab"]
    # Without vendor/** excluded GAP-020 reads ABSENT here; --prd may refuse.
    # The sorted/deduped value is then checked on the vendor arm instead.
    rcv, outv, errv = world["r1"]["prd_bab_v"]
    assert rcv == 0, errv
    assert json.loads(outv)["finding"]["exclude"] == ["a/**", "b/**", "vendor/**"]
    jrc, jout, jerr = world["r1"]["json_bab"]
    globs = json.loads(jout)["exclude"]["globs"]
    assert globs == ["a/**", "b/**"]
    if rc == 0:
        assert json.loads(out)["finding"]["exclude"] == globs


# --- behavior 2: no --exclude, no key; deterministic ---------------------------

def test_b2_plain_prd_has_no_exclude_key_and_is_stable(world):
    r = world["r1"]
    assert r["prd_plain"][0] == 0, r["prd_plain"][2]
    assert "exclude" not in json.loads(r["prd_plain"][1])["finding"]
    assert r["prd_plain"] == r["prd_plain2"]
    _one_newline(r["prd_plain"][1])


def test_b2_radar_prd_carries_no_finding_exclude_and_is_stable(world):
    r = world["r1"]
    assert r["rprd"][0] == 0, r["rprd"][2]
    assert r["rprd"] == r["rprd2"]
    doc = json.loads(r["rprd"][1])
    assert "exclude" not in (doc.get("finding") or {})
    _one_newline(r["rprd"][1])


# --- behavior 3: the gate re-applies the recorded globs ------------------------

def test_b3_closes_on_exclude_prd_exits_1_with_typed_scan_bytes(world):
    rc, out, err = world["r2"]["close"]
    trc, tout, _ = world["r1"]["typed_ex"]
    assert rc == 1, (rc, out[-800:], err)
    assert err == ""
    assert out == tout
    assert "Excluded:" in out and "vendor/**" in out
    _one_newline(out)
    assert world["r2"]["close"] == world["r2"]["close2"]


def test_b3_closes_json_equals_typed_scan_json(world):
    rc, out, err = world["r2"]["close_json"]
    assert rc == 1 and err == ""
    assert out == world["r1"]["typed_ex_json"][1]
    _one_newline(out)


# --- behavior 4: a real non-excluded mitigation closes ------------------------

def test_b4_real_mitigation_closes_with_absent(world):
    rc, out, err = world["r3"]["close_good"]
    assert rc == 0, (out[-800:], err)
    assert "ABSENT" in out
    jrc, jout, _ = world["r3"]["close_good_json"]
    assert jrc == 0
    assert "ABSENT" in jout


# --- behavior 5: union with typed globs ---------------------------------------

def test_b5_union_with_typed_exclude(world):
    r1, r2 = world["r1"], world["r2"]
    assert r2["close_d"][1] == r1["typed_dv"][1]
    assert r2["close_d"][0] == 1  # still open: the vendored copy stays excluded
    assert r2["close_d"][2] == ""


def test_b5_retyping_recorded_glob_is_idempotent(world):
    r2 = world["r2"]
    assert r2["close_v"][:2] == r2["close"][:2]


# --- behavior 6: prds without finding.exclude apply only typed globs ------------

def test_b6_plain_scan_prd_applies_no_globs(world):
    r1, r2 = world["r1"], world["r2"]
    assert r2["close_plain"][1] == r1["typed_plain"][1]
    assert r2["close_plain"][0] == 0  # the vendored copy reads as the mitigation
    assert r2["close_plain_json"][1] == r1["typed_plain_json"][1]
    assert r2["close_plain_d"][1] == r1["typed_d"][1]


def test_b6_radar_prd_and_no_finding_prd_apply_only_typed_globs(world):
    r1, r2 = world["r1"], world["r2"]
    for key in ("close_rprd", "close_nofind"):
        assert r2[key][:2] == (0, r1["typed_plain"][1]), key
    for key in ("close_rprd_v", "close_nofind_v"):
        assert r2[key][:2] == (1, r1["typed_ex"][1]), key


# --- behavior 7: malformed finding.exclude is refused first -------------------

@pytest.mark.parametrize("shape", sorted(MALFORMED))
@pytest.mark.parametrize("arm", ["", "_nogaps"])
def test_b7_malformed_exclude_refused(world, shape, arm):
    rc, out, err = world["r2"][f"bad_{shape}{arm}"]
    path = world["bad"][shape]
    assert rc == 2, (rc, out[-300:], err)
    assert out == ""
    lines = err.splitlines()
    assert len(lines) == 1 and err.endswith("\n"), err
    assert lines[0].startswith(f"Error: --closes {path}: "), lines[0]
    assert "finding.exclude" in lines[0]
    assert "usage:" not in err and "unrecognized arguments" not in err


# --- behavior 8: globs matching every file use the existing refusal ------------

def test_b8_all_matching_recorded_globs_refuse(world):
    rc, out, err = world["r2"]["close_all"]
    assert rc == 2 and out == ""
    assert len(err.splitlines()) == 1
    assert err.startswith("Error: --exclude matched every file in the target (all ")
    assert err.rstrip("\n").endswith("file(s)); nothing is left to scan")


# --- behavior 9: P stays a recognised hand-off -------------------------------

def test_b9_prd_after_ignores_the_exclude_key(world):
    a, s = world["r2"]["after"], world["r2"]["after_stripped"]
    assert a[0] == 0, a[2]
    assert a[:2] == s[:2]
    assert a[2] == s[2].replace("P_done_stripped.json", "P_done.json")
    assert a[1] and json.loads(a[1])["sourceGap"]["id"] != GID
    _one_newline(a[1])
    # An unfinished P is refused exactly as the stripped copy is (path aside).
    o, os_ = world["r2"]["after_open"], world["r2"]["after_open_stripped"]
    assert o[0] == os_[0] == 2 and o[1] == os_[1] == ""
    assert o[2] == os_[2].replace("P_stripped.json", "P.json")


def test_b9_committed_prd_listed_under_radar_documents(world):
    rc, out, err = world["r4"]["scan_prdjson"]
    assert "Radar documents:" in out, out[-1500:]
    tail = out.split("Radar documents:", 1)[1]
    assert "prd.json" in tail.split("\n\n", 1)[0] or "prd.json" in tail.splitlines()[0]


# --- behavior 10: docs name the field -----------------------------------------

def test_b10_contract_names_finding_exclude(world):
    text = (REPO / "docs" / "CONSUMER_CONTRACT.md").read_text(encoding="utf-8")
    assert "finding.exclude" in text
    row = [ln for ln in text.splitlines() if "finding.exclude" in ln and "--closes" in ln]
    assert row, "contract never ties finding.exclude to --closes"
    assert any("--exclude" in ln.replace("finding.exclude", "") for ln in row)


def test_b10_readme_note_mentions_recorded_globs(world):
    readme = (REPO / "README.md").read_text(encoding="utf-8")
    hits = [ln for ln in readme.splitlines() if "--closes" in ln and "--prd" in ln]
    assert hits
    assert any("exclude" in ln for ln in hits), hits
