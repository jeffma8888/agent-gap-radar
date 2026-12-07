"""Iteration 454 behaviors: the ``Radar documents:`` line names BOTH kinds of radar output.

THE ISOLATION CONTRACT IS HONORED.  Every expectation comes from ``pm.md``'s
Expected Behaviors 1-10, the README/contract prose and from running the CLI; no
test was written from the implementation source, the engineer's or reviewer's
notes, or any diff.

Ship hazards: no sha, no ``git show HEAD`` / ``git archive HEAD`` baseline and no
file:line locator (H1).  "Byte-identical to HEAD" (behaviors 5-6) is pinned as an
INVARIANCE computed in the same run: every target is a dir named ``T`` scanned
from its own parent dir, so a target holding radar documents and the clean
target differ ONLY by the radar-document files.  The markdown of a target with
radar documents must equal the clean target's markdown with exactly one line
(the ``Radar documents:`` line) inserted; its JSON must equal the clean JSON
with exactly the ``radar_documents`` key inserted after ``layer``.  (Checked by
hand against a HEAD copy as well -- see tester.md.)  No wall-clock bound (H2),
no extras (H3).  No network, no self-scan of the repo.
"""

from __future__ import annotations

import json
import os
import pathlib
import re
import subprocess
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
CONTRACT = REPO / "docs" / "CONSUMER_CONTRACT.md"
README = REPO / "README.md"
SRC = REPO / "src" / "agent_gap_radar"

SUFFIX = "(radar's own output: scan documents and prd hand-offs)"
OLD = "radar's own scan output"
LINE_T1 = ("Radar documents: `prd.json` -- 1 target file(s) not scanned " + SUFFIX)
LINE_T2 = ("Radar documents: `radar-scan.md` -- 1 target file(s) not scanned " + SUFFIX)
LINE_T3 = ("Radar documents: `prd.json`, `radar-scan.md` -- 2 target file(s) not scanned "
           + SUFFIX)
APP = 'import os\n\nprint(os.environ.get("HOME"))\n'

# Each job is [cwd, argv]; the child chdirs per job so a target is always typed as ``T``.
CHILD = r"""
import contextlib, io, json, os, sys
from agent_gap_radar.cli import main
jobs = json.loads(sys.stdin.read())
res = []
for cwd, args in jobs:
    os.chdir(cwd)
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

#: every argv handed to a child -- the seam proving no repo self-scan
BATCHED: list[list[str]] = []


def _batch(jobs: list[list]) -> list[tuple[int, str, str]]:
    BATCHED.extend(a for _, a in jobs)
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO / "src") + os.pathsep + env.get("PYTHONPATH", "")
    env["PYTHONHASHSEED"] = "0"
    proc = subprocess.run([sys.executable, "-c", CHILD], input=json.dumps(jobs), cwd=REPO,
                          env=env, capture_output=True, text=True, timeout=900)
    assert proc.returncode == 0, proc.stderr
    return [tuple(r) for r in json.loads(proc.stdout)]


def _git_target(root: pathlib.Path, files: dict[str, str]) -> pathlib.Path:
    root.mkdir(parents=True)
    for rel, body in files.items():
        (root / rel).write_text(body, encoding="utf-8")
    for args in (["init", "-q"], ["add", "-A"], ["commit", "-q", "-m", "init"]):
        subprocess.run(["git", *args], cwd=root, env=GIT_ENV, check=True, capture_output=True)
    return root


def _scan(*extra: str) -> list[str]:
    return ["scan", "T", "--gaps", str(REPO), *extra]


def _ok(r: tuple[int, str, str]) -> str:
    assert r[0] == 0, r
    assert r[2] == "", r[2]
    assert r[1].endswith("\n") and not r[1].endswith("\n\n"), repr(r[1][-30:])
    return r[1]


EXCL = "zz/**"
KINDS = ("t1", "t2", "t3")
LINES = {"t1": LINE_T1, "t2": LINE_T2, "t3": LINE_T3}
MODES = {"plain": (), "json": ("--json",), "excl": ("--exclude", EXCL)}


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    if subprocess.run(["git", "--version"], capture_output=True).returncode != 0:
        pytest.skip("git unavailable")
    base = tmp_path_factory.mktemp("iter454")
    clean = _git_target(base / "clean" / "T", {"app.py": APP})
    (prd_r, scan_r) = _batch([
        [str(base / "clean"), ["prd", str(REPO), "--gap", "GAP-009"]],
        [str(base / "clean"), _scan()],
    ])
    prd, scanmd = _ok(prd_r), _ok(scan_r)
    files = {
        "t1": {"app.py": APP, "prd.json": prd},
        "t2": {"app.py": APP, "radar-scan.md": scanmd},
        "t3": {"app.py": APP, "prd.json": prd, "radar-scan.md": scanmd},
    }
    dirs = {"clean": clean.parent}
    for k, fs in files.items():
        dirs[k] = _git_target(base / k / "T", fs).parent
    jobs, keys = [], []
    for k in ("clean", *KINDS):
        for m, extra in MODES.items():
            jobs.append([str(dirs[k]), _scan(*extra)])
            keys.append((k, m))
    res = dict(zip(keys, _batch(jobs)))
    return {"res": res, "prd": prd, "scanmd": scanmd}


def test_prd_fixture_is_a_gap009_handoff(world):
    doc = json.loads(world["prd"])
    for key in ("project", "branchName", "description", "sourceGap", "stories"):
        assert key in doc
    assert doc["sourceGap"]["id"] == "GAP-009"
    assert world["scanmd"].startswith("# Gap scan: T\n")


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("mode", ["plain", "excl"])
def test_b1_b3_exact_radar_documents_line(world, kind, mode):
    md = _ok(world["res"][(kind, mode)])
    hits = [ln for ln in md.split("\n") if ln.startswith("Radar documents: ")]
    assert hits == [LINES[kind]]


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("mode", ["plain", "excl"])
def test_b4_old_phrase_gone_and_position_unchanged(world, kind, mode):
    md = _ok(world["res"][(kind, mode)])
    assert OLD not in md
    lines = md.split("\n")
    i = lines.index(LINES[kind])
    if mode == "plain":
        assert lines[i - 1] == "Target: `T`"
    else:
        assert lines[i - 1].startswith(f"Excluded: `{EXCL}` -- ")
        assert lines[i - 2] == "Target: `T`"


@pytest.mark.parametrize("mode", ["plain", "excl"])
def test_b5_clean_target_has_no_radar_documents_line(world, mode):
    md = _ok(world["res"][("clean", mode)])
    assert not any(ln.startswith("Radar documents:") for ln in md.split("\n"))
    assert "Radar documents" not in md
    assert md.startswith("# Gap scan: T\n\nTarget: `T`\n")


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("mode", ["plain", "excl"])
def test_b5_the_line_is_the_only_markdown_difference(world, kind, mode):
    """Removing the one ``Radar documents:`` line yields the clean target's bytes exactly."""
    md = _ok(world["res"][(kind, mode)])
    clean = _ok(world["res"][("clean", mode)])
    stripped = md.replace(LINES[kind] + "\n", "", 1)
    assert stripped != md
    assert stripped == clean


@pytest.mark.parametrize("kind", KINDS)
def test_b6_json_is_clean_json_plus_radar_documents_key(world, kind):
    raw = _ok(world["res"][(kind, "json")])
    clean_raw = _ok(world["res"][("clean", "json")])
    doc, clean = json.loads(raw), json.loads(clean_raw)
    assert OLD not in raw and SUFFIX not in raw and "prd hand-offs" not in raw
    want = {"t1": ["prd.json"], "t2": ["radar-scan.md"], "t3": ["prd.json", "radar-scan.md"]}
    assert doc["radar_documents"] == want[kind]
    keys = list(clean)
    li = keys.index("layer")
    assert list(doc) == keys[:li + 1] + ["radar_documents"] + keys[li + 1:]
    rebuilt = {k: v for k, v in doc.items() if k != "radar_documents"}
    assert rebuilt == clean
    # byte form: the same serialiser layout as the clean document
    assert json.dumps(rebuilt, indent=2) + "\n" == clean_raw


def _contract_scan_row() -> str:
    rows = [ln for ln in CONTRACT.read_text(encoding="utf-8").split("\n")
            if ln.startswith("| `radar scan ")]
    assert len(rows) == 1, rows
    return rows[0]


def test_b7_contract_table_row_spells_suffix():
    row = _contract_scan_row()
    assert "Radar documents:" in row
    assert SUFFIX in row
    assert "(radar's own scan output)" not in row


def test_b7_contract_json_gloss_names_both_kinds():
    text = CONTRACT.read_text(encoding="utf-8")
    paras = [p for p in re.split(r"\n\s*\n", text)
             if p.startswith("**`scan --json` SHIPPED.**")]
    assert len(paras) == 1, len(paras)
    flat = " ".join(paras[0].split())
    m = re.search(r"`radar_documents` \(([^)]*)\)", flat)
    assert m, "no parenthesised radar_documents gloss"
    gloss = m.group(1)
    assert "prd hand-off" in gloss
    assert "scan" in gloss
    assert OLD not in flat


def _readme_reads_paragraph() -> str:
    paras = [p for p in re.split(r"\n\s*\n", README.read_text(encoding="utf-8"))
             if "**What a scan reads.**" in p]
    assert len(paras) == 1, len(paras)
    return paras[0]


def test_b8_readme_what_a_scan_reads_names_both_kinds():
    p = _readme_reads_paragraph()
    for needle in ("scan document", "prd hand-off", "Radar documents:", "read by no rule"):
        assert needle in p, needle
    assert OLD not in p


def test_b8_readme_no_unqualified_every_tracked_file_claim():
    p = " ".join(_readme_reads_paragraph().split())
    # any "every tracked file" claim must be qualified in the same paragraph by the skip
    if re.search(r"every\s+(git-)?tracked\s+file", p, re.I):
        assert "Radar documents:" in p and "prd hand-off" in p
        assert re.search(r"\b(except|but|other than|apart from|unless|not)\b", p, re.I)


def test_b9_drift_brake_old_phrase_absent():
    paths = sorted(SRC.glob("*.py")) + [README, CONTRACT]
    assert len(paths) > 2
    hits = {str(p.relative_to(REPO)): p.read_text(encoding="utf-8").count(OLD)
            for p in paths}
    assert {k: v for k, v in hits.items() if v} == {}


@pytest.mark.parametrize("kind", ("clean", *KINDS))
@pytest.mark.parametrize("mode", list(MODES))
def test_b10_one_newline_and_empty_stderr(world, kind, mode):
    rc, out, err = world["res"][(kind, mode)]
    assert rc == 0
    assert err == ""
    assert out.endswith("\n") and not out.endswith("\n\n")


def test_no_repo_self_scan(world):
    assert BATCHED
    for args in BATCHED:
        if args[0] == "scan":
            assert args[1] == "T", args
