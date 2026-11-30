"""Iteration 439 behaviors: off git, a directory the scan cannot list is unread.

A non-git `radar scan` that meets a directory it cannot list (mode 000) must
count it as unread evidence, exactly as it already counts an unreadable FILE:
an `applies_when` non-match that could reach the refused directory reads
UNKNOWN with `skipped_files` >= 1, and the one-record `--exit-code` gate
refuses with rc 2 instead of publishing a clean rc 0.

Black-box: every case drives the public CLI entry point (`cli.main`) against a
tmp tree built from GAP-020's own `check.fixtures.bad`, read at test time.
Every mode-000 case is skipped as root (root lists anything) and restores the
mode in a `finally`. No sha, no line number, no wall-clock bound.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import pathlib
import shutil
import stat
import subprocess
from collections.abc import Iterator

import pytest

from agent_gap_radar.cli import main

REPO = pathlib.Path(__file__).resolve().parents[1]
GAPS = REPO / "gaps"
GAP = "GAP-020"

FILE_REASON = (
    "applies_when unreadable: 1 file in its domain could not be read, "
    "so its non-match cannot support NOT_APPLICABLE"
)
REFUSAL_PREFIX = f"Error: scan reached no automated verdict for {GAP}"

root_skip = pytest.mark.skipif(
    hasattr(os, "geteuid") and os.geteuid() == 0,
    reason="root can list a mode-000 directory",
)


def _bad_fixture() -> dict[str, str]:
    (path,) = sorted(GAPS.glob(f"{GAP}-*.json"))
    record = json.loads(path.read_text(encoding="utf-8"))
    bad = record["check"]["fixtures"]["bad"]
    assert bad, "GAP-020 must carry a bad fixture"
    return bad


def _write(base: pathlib.Path, files: dict[str, str]) -> None:
    for rel, body in files.items():
        p = base / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf-8")


def _run(*args: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            rc = main(list(args))
        except SystemExit as e:  # argparse or an explicit exit
            rc = e.code if isinstance(e.code, int) else (0 if e.code is None else 2)
    return rc or 0, out.getvalue(), err.getvalue()


def _scan(target: str, *extra: str, one: bool = True) -> tuple[int, str, str]:
    args = ["scan", target, "--gaps", str(GAPS)]
    if one:
        args += ["--gap", GAP]
    return _run(*args, *extra)


def _finding(out: str) -> tuple[dict, dict]:
    doc = json.loads(out)
    hits = [f for f in doc["findings"] if f["gap_id"] == GAP]
    assert len(hits) == 1, [f["gap_id"] for f in doc["findings"]]
    return doc, hits[0]


@contextlib.contextmanager
def _locked(path: pathlib.Path) -> Iterator[None]:
    """chmod 000 `path` for the block; always restore; skip if not enforced."""
    mode = stat.S_IMODE(path.stat().st_mode)
    path.chmod(0)
    try:
        if path.is_dir():
            try:
                os.listdir(path)
            except PermissionError:
                pass
            else:
                pytest.skip("this filesystem does not enforce a mode-000 directory")
        else:
            try:
                path.read_bytes()
            except PermissionError:
                pass
            else:
                pytest.skip("this filesystem does not enforce a mode-000 file")
        yield
    finally:
        path.chmod(mode)


@pytest.fixture
def tree(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> pathlib.Path:
    """`t/` (no .git) holding GAP-020's bad fixture under `t/sub/`; cwd = tmp."""
    monkeypatch.chdir(tmp_path)
    target = tmp_path / "t"
    _write(target / "sub", _bad_fixture())
    assert not (target / ".git").exists()
    return target


# -- 1. readable baseline -------------------------------------------------------


def test_b1_readable_baseline_is_present_rc1(tree):
    rc, out, err = _scan("t", "--exit-code")
    assert rc == 1, (rc, err)
    rc, out, err = _scan("t", "--json")
    assert rc == 0, err
    _, f = _finding(out)
    assert f["verdict"] == "PRESENT"


# -- 2/3/4. one mode-000 directory ----------------------------------------------


@root_skip
def test_b2_locked_dir_json_reads_unknown_not_not_applicable(tree):
    with _locked(tree / "sub"):
        rc, out, err = _scan("t", "--json")
    assert rc == 0, err
    doc, f = _finding(out)
    assert f["verdict"] == "UNKNOWN", f
    assert f["verdict"] != "NOT_APPLICABLE"
    assert f["skipped_files"] >= 1, f
    assert f["reason"].startswith("applies_when unreadable: "), f["reason"]
    assert doc["counts"]["UNKNOWN"] == 1
    assert doc["counts"]["NOT_APPLICABLE"] == 0


@root_skip
def test_b3_locked_dir_one_record_gate_refuses_rc2(tree):
    with _locked(tree / "sub"):
        rc, out, err = _scan("t", "--exit-code")
    assert rc == 2, (rc, out, err)
    assert rc != 0
    assert out == ""
    lines = err.splitlines()
    assert len(lines) == 1, err
    assert lines[0].startswith(REFUSAL_PREFIX), err
    assert err.endswith("\n")


@root_skip
def test_b4_markdown_lists_gap_under_no_verdict(tree):
    with _locked(tree / "sub"):
        rc, out, err = _scan("t")
    assert rc == 0, err
    head = "## No verdict (UNKNOWN)"
    assert head in out, out
    section = out.split(head, 1)[1].split("\n## ", 1)[0]
    assert f"**{GAP}**" in section, section
    gap_line = next(ln for ln in section.splitlines() if f"**{GAP}**" in ln)
    assert "applies_when unreadable:" in gap_line, gap_line
    assert "| NOT_APPLICABLE | 0 |" in out
    assert "| UNKNOWN | 1 |" in out
    # not shown as a PRESENT finding either
    assert f"### {GAP}" not in out.split(head, 1)[0]


# -- 5. nested refused directory ------------------------------------------------


@root_skip
def test_b5_nested_locked_dir_below_readable_parent(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    target = tmp_path / "t"
    _write(target / "a" / "b", _bad_fixture())
    rc, _, err = _scan("t", "--exit-code")
    assert rc == 1, err  # readable control: the nested fixture is seen
    with _locked(target / "a" / "b"):
        assert os.listdir(target / "a") == ["b"]  # parent stays listable
        rc_j, out, err_j = _scan("t", "--json")
        rc_g, out_g, err_g = _scan("t", "--exit-code")
    assert rc_j == 0, err_j
    _, f = _finding(out)
    assert f["verdict"] == "UNKNOWN", f
    assert f["skipped_files"] >= 1, f
    assert f["reason"].startswith("applies_when unreadable: ")
    assert rc_g == 2, (rc_g, out_g, err_g)
    assert out_g == ""
    assert err_g.startswith(REFUSAL_PREFIX)


# -- 6. positive evidence outranks a refused sibling ----------------------------


@root_skip
def test_b6_refused_sibling_does_not_mask_present(tree):
    locked = tree / "locked"
    locked.mkdir()
    (locked / "notes.txt").write_text("anything\n", encoding="utf-8")
    with _locked(locked):
        rc, out, err = _scan("t", "--exit-code")
        rc_j, out_j, err_j = _scan("t", "--json")
    assert rc == 1, (rc, out, err)
    assert rc_j == 0, err_j
    _, f = _finding(out_j)
    assert f["verdict"] == "PRESENT", f


# -- 7. an excluded refused directory is not unread ------------------------------


@root_skip
def test_b7_excluded_refused_dir_is_not_counted(tree, tmp_path):
    (tmp_path / "empty").mkdir()
    rc_e, out_e, err_e = _scan("empty", "--json")
    assert rc_e == 0, err_e
    _, empty = _finding(out_e)
    assert empty["verdict"] == "NOT_APPLICABLE"
    with _locked(tree / "sub"):
        rc, out, err = _scan("t", "--exclude", "sub/**", "--json")
        # control in the same locked state: without the exclusion it is UNKNOWN
        rc_c, out_c, _ = _scan("t", "--json")
    assert rc == 0, err
    _, f = _finding(out)
    assert f["verdict"] == "NOT_APPLICABLE", f
    assert f["skipped_files"] == 0, f
    assert (f["verdict"], f["skipped_files"]) == (empty["verdict"], empty["skipped_files"])
    assert rc_c == 0
    assert _finding(out_c)[1]["verdict"] == "UNKNOWN"


# -- 8. the full register discloses it ------------------------------------------


@root_skip
def test_b8_full_register_reports_gap020_unknown(tree):
    with _locked(tree / "sub"):
        rc, out, err = _scan("t", "--json", one=False)
    assert rc == 0, err
    doc, f = _finding(out)
    assert doc["records_applied"] > 1
    assert f["verdict"] == "UNKNOWN", f
    assert f["verdict"] != "NOT_APPLICABLE"


# -- 9. git targets unchanged ---------------------------------------------------


def _git(root: pathlib.Path, *args: str) -> None:
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
        "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid",
        "GIT_CONFIG_NOSYSTEM": "1", "HOME": str(root.parent),
    }
    subprocess.run(["git", *args], cwd=root, env=env, check=True,
                   capture_output=True, text=True)


@root_skip
@pytest.mark.skipif(shutil.which("git") is None, reason="git not installed")
def test_b9_git_target_locked_dir_unchanged(tree):
    _git(tree, "init", "-q")
    _git(tree, "add", "-A")
    _git(tree, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "fixture")
    with _locked(tree / "sub"):
        rc, out, err = _scan("t", "--json")
    assert rc == 0, err
    _, f = _finding(out)
    assert f["verdict"] == "UNKNOWN", f
    assert f["skipped_files"] == 1, f


# -- 10. the file-only case keeps today's bytes ---------------------------------


@root_skip
def test_b10_locked_file_keeps_exact_reason(tree):
    with _locked(tree / "sub" / "harness" / "report.py"):
        rc, out, err = _scan("t", "--json")
        rc_g, out_g, err_g = _scan("t", "--exit-code")
    assert rc == 0, err
    _, f = _finding(out)
    assert f["verdict"] == "UNKNOWN"
    assert f["reason"] == FILE_REASON
    assert f["skipped_files"] == 1
    assert rc_g == 2 and out_g == "" and err_g.startswith(REFUSAL_PREFIX)


# -- 11. determinism, one newline, no absolute path -----------------------------


@root_skip
def test_b11_deterministic_single_newline_no_abs_path(tree, tmp_path):
    with _locked(tree / "sub"):
        first = _scan("t", "--json")
        second = _scan("t", "--json")
        md = _scan("t")
    assert first == second
    rc, out, err = first
    assert rc == 0 and err == ""
    assert out.endswith("\n") and not out.endswith("\n\n")
    assert md[1].endswith("\n") and not md[1].endswith("\n\n")
    _, f = _finding(out)
    assert f["verdict"] == "UNKNOWN", f  # the state under test is the refused one
    # a refused directory may be named only target-relative, never rooted
    roots = {str(tmp_path), str(tmp_path.resolve()), str(tree), str(tree.resolve())}
    for text in (out, md[1], f["reason"]):
        for r in roots:
            assert r not in text, r
    for note in f.get("location_notes", []):
        for r in roots:
            assert r not in json.dumps(note)
