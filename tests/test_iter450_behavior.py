"""Iteration 450 behaviors: ``radar diff OLD.json NEW.json`` refuses unequal ``exclude`` globs.

THE ISOLATION CONTRACT IS HONORED.  Every expectation comes from ``pm.md``'s Expected
Behaviors 1-9, the existing tests, the contract doc and from running the CLI; no test was
written from the implementation source, the engineer's or reviewer's notes, or any diff.

When both arguments are scan documents whose ``exclude`` globs differ as a set (after sorting
and deduplicating; no ``exclude`` key == ``globs: []``), ``diff`` exits 2 with an empty stdout
and ONE ``Error: scan exclude mismatch: ...`` line, spelled as ``scan --baseline``'s refusal
spells globs.  Equal sets (``files`` counts never compared) stay byte-identical to the output
HEAD produced before this iteration, pinned here as FIXED LITERALS captured by running the
pre-change build (H1: no sha, no ``git show`` baseline).  No wall-clock bound (H2), no
extras (H3).

Black-box: drives ``cli.main`` in-process with ``capsys`` over tiny SYNTHETIC JSON documents
under a ``chdir``'d ``tmp_path``; no scanner runs except one single-record scan of a one-file
tree for the ``scan --baseline`` invariance (behavior 8).
"""

from __future__ import annotations

import json
import pathlib

import pytest

from agent_gap_radar.cli import main

REPO = pathlib.Path(__file__).resolve().parents[1]
GAPS = REPO / "gaps"
CONTRACT = REPO / "docs" / "CONSUMER_CONTRACT.md"

TAIL = "; write both scans with the same --exclude globs\n"
PREFIX = "Error: scan exclude mismatch: "

OLD_FINDINGS = [
    {"gap_id": "GAP-002", "verdict": "PRESENT"},
    {"gap_id": "GAP-001", "verdict": "ABSENT"},
]
NEW_FINDINGS = [
    {"gap_id": "GAP-003", "verdict": "MANUAL"},
    {"gap_id": "GAP-001", "verdict": "PRESENT"},
]

# Fixed literal: the pre-change build's markdown for OLD_FINDINGS -> NEW_FINDINGS.
def _expected_md(old: str, new: str) -> str:
    return (
        "# Scan diff: t\n"
        "\n"
        f"Old: {old} -- 2 finding(s). New: {new} -- 2 finding(s).\n"
        "\n"
        "## Verdict changed (1)\n"
        "\n"
        "- GAP-001: ABSENT -> PRESENT\n"
        "\n"
        "## Only in old (1)\n"
        "\n"
        "- GAP-002: PRESENT\n"
        "\n"
        "## Only in new (1)\n"
        "\n"
        "- GAP-003: MANUAL\n"
    )


# Fixed literal: the pre-change build's --json object for the same pair.
def _expected_json(old: str, new: str) -> str:
    obj = {
        "target_name": "t",
        "old": {"path": old, "findings": 2},
        "new": {"path": new, "findings": 2},
        "changed": [{"gap_id": "GAP-001", "old": "ABSENT", "new": "PRESENT"}],
        "only_in_old": [{"gap_id": "GAP-002", "verdict": "PRESENT"}],
        "only_in_new": [{"gap_id": "GAP-003", "verdict": "MANUAL"}],
    }
    return json.dumps(obj, indent=2) + "\n"


def _run(capsys: pytest.CaptureFixture[str], argv: list[str]) -> tuple[int, str, str]:
    capsys.readouterr()
    try:
        rc = main(argv)
    except SystemExit as exc:  # argparse exits
        rc = exc.code if isinstance(exc.code, int) else 2
    out, err = capsys.readouterr()
    return (rc if rc is not None else 0), out, err


def _doc(findings: list[dict], globs: list[str] | None = None, files: int = 0,
         name: str = "t") -> dict:
    doc: dict = {"target_name": name, "findings": findings}
    if globs is not None:
        doc["exclude"] = {"globs": globs, "files": files}
    return doc


def _write(path: pathlib.Path, doc: object) -> str:
    path.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    return path.name


def _assert_refusal(rc: int, out: str, err: str, line: str) -> None:
    assert rc == 2, (rc, out, err)
    assert out == "", out
    assert err == line, repr(err)
    assert err.count("\n") == 1 and err.endswith("\n")


@pytest.fixture
def ws(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> pathlib.Path:
    monkeypatch.chdir(tmp_path)
    _write(tmp_path / "none.json", _doc(OLD_FINDINGS))
    _write(tmp_path / "src.json", _doc(NEW_FINDINGS, ["src/**"], files=3))
    return tmp_path


LINE_NONE_SRC = PREFIX + "(none) (old) vs `src/**` (new)" + TAIL
LINE_SRC_NONE = PREFIX + "`src/**` (old) vs (none) (new)" + TAIL


def test_fixture_premise_equal_globs_pair_is_accepted(ws, capsys) -> None:
    # Control: the fixture documents themselves are readable scan documents.
    _write(ws / "src2.json", _doc(OLD_FINDINGS, ["src/**"], files=1))
    rc, out, err = _run(capsys, ["diff", "src2.json", "src.json"])
    assert (rc, err) == (0, "")
    assert out == _expected_md("src2.json", "src.json")


# --- Behavior 1: mismatch is refused -------------------------------------------------------


def test_b1_absent_old_vs_globbed_new_is_refused(ws, capsys) -> None:
    rc, out, err = _run(capsys, ["diff", "none.json", "src.json"])
    _assert_refusal(rc, out, err, LINE_NONE_SRC)
    assert err == (
        "Error: scan exclude mismatch: (none) (old) vs `src/**` (new); "
        "write both scans with the same --exclude globs\n"
    )


# --- Behavior 2: either direction ----------------------------------------------------------


def test_b2_swapped_sides_are_refused_with_sides_swapped(ws, capsys) -> None:
    rc, out, err = _run(capsys, ["diff", "src.json", "none.json"])
    _assert_refusal(rc, out, err, LINE_SRC_NONE)


# --- Behavior 3: --json refuses identically ------------------------------------------------


@pytest.mark.parametrize(
    "argv,line",
    [
        (["diff", "none.json", "src.json", "--json"], LINE_NONE_SRC),
        (["diff", "--json", "none.json", "src.json"], LINE_NONE_SRC),
        (["diff", "src.json", "none.json", "--json"], LINE_SRC_NONE),
    ],
    ids=["json-last", "json-first", "json-swapped"],
)
def test_b3_json_refuses_with_the_identical_line(ws, capsys, argv, line) -> None:
    rc, out, err = _run(capsys, argv)
    _assert_refusal(rc, out, err, line)


# --- Behavior 4: two non-empty unequal sets ------------------------------------------------


def test_b4_non_empty_unequal_sets_are_refused(ws, capsys) -> None:
    _write(ws / "a.json", _doc(OLD_FINDINGS, ["a/**"], files=2))
    _write(ws / "ab.json", _doc(NEW_FINDINGS, ["a/**", "b/**"], files=5))
    line = PREFIX + "`a/**` (old) vs `a/**`, `b/**` (new)" + TAIL
    for extra in ([], ["--json"]):
        rc, out, err = _run(capsys, ["diff", "a.json", "ab.json", *extra])
        _assert_refusal(rc, out, err, line)


def test_b4_glob_phrase_is_sorted_and_deduplicated(ws, capsys) -> None:
    # Unsorted, duplicated globs are spelled sorted and once each.
    _write(ws / "a.json", _doc(OLD_FINDINGS, ["a/**"]))
    _write(ws / "cba.json", _doc(NEW_FINDINGS, ["c/**", "b/**", "a/**", "c/**"]))
    rc, out, err = _run(capsys, ["diff", "cba.json", "a.json"])
    _assert_refusal(rc, out, err, PREFIX + "`a/**`, `b/**`, `c/**` (old) vs `a/**` (new)" + TAIL)


def test_b4_disjoint_single_globs_are_refused(ws, capsys) -> None:
    _write(ws / "x.json", _doc(OLD_FINDINGS, ["x/**"]))
    _write(ws / "y.json", _doc(NEW_FINDINGS, ["y/**"]))
    rc, out, err = _run(capsys, ["diff", "x.json", "y.json"])
    _assert_refusal(rc, out, err, PREFIX + "`x/**` (old) vs `y/**` (new)" + TAIL)


# --- Behavior 5: equal as a set is accepted, files never compared --------------------------


@pytest.fixture
def equal_sets(ws) -> pathlib.Path:
    _write(ws / "o5.json", _doc(OLD_FINDINGS, ["b/**", "a/**", "a/**"], files=3))
    _write(ws / "n5.json", _doc(NEW_FINDINGS, ["a/**", "b/**"], files=9))
    return ws


def test_b5_equal_sets_markdown_is_byte_identical_to_pre_change(equal_sets, capsys) -> None:
    rc, out, err = _run(capsys, ["diff", "o5.json", "n5.json"])
    assert (rc, err) == (0, "")
    assert out == _expected_md("o5.json", "n5.json")
    assert out.endswith("\n") and not out.endswith("\n\n")


def test_b5_equal_sets_json_is_byte_identical_to_pre_change(equal_sets, capsys) -> None:
    rc, out, err = _run(capsys, ["diff", "o5.json", "n5.json", "--json"])
    assert (rc, err) == (0, "")
    assert out == _expected_json("o5.json", "n5.json")
    assert "exclude" not in json.loads(out)


def test_b5_equal_sets_accepted_in_both_directions(equal_sets, capsys) -> None:
    rc, out, err = _run(capsys, ["diff", "n5.json", "o5.json"])
    assert (rc, err) == (0, "")
    assert out.startswith("# Scan diff: t\n")


# --- Behavior 6: absent and empty globs are the same domain --------------------------------


@pytest.mark.parametrize("swap", [False, True])
def test_b6_absent_and_empty_globs_are_accepted(ws, capsys, swap) -> None:
    _write(ws / "o6.json", _doc(OLD_FINDINGS))
    _write(ws / "n6.json", _doc(NEW_FINDINGS, [], files=0))
    if not swap:
        rc, out, err = _run(capsys, ["diff", "o6.json", "n6.json"])
        assert (rc, err) == (0, "")
        assert out == _expected_md("o6.json", "n6.json")
        rc, out, err = _run(capsys, ["diff", "o6.json", "n6.json", "--json"])
        assert (rc, err) == (0, "")
        assert out == _expected_json("o6.json", "n6.json")
    else:
        # Empty OLD globs vs absent NEW key is accepted too.
        _write(ws / "e.json", _doc(OLD_FINDINGS, [], files=4))
        _write(ws / "a.json", _doc(NEW_FINDINGS))
        rc, out, err = _run(capsys, ["diff", "e.json", "a.json"])
        assert (rc, err) == (0, "")
        assert out == _expected_md("e.json", "a.json")


def test_b6_empty_globs_vs_real_glob_is_still_refused(ws, capsys) -> None:
    _write(ws / "e.json", _doc(OLD_FINDINGS, [], files=0))
    rc, out, err = _run(capsys, ["diff", "e.json", "src.json"])
    _assert_refusal(rc, out, err, LINE_NONE_SRC)


# --- Behavior 7: refusal order -------------------------------------------------------------


@pytest.mark.parametrize("side", ["old", "new"])
def test_b7_unreadable_document_beats_exclude_mismatch(ws, capsys, side) -> None:
    (ws / "bad.json").write_text("nope\n", encoding="utf-8")
    argv = ["diff", "bad.json", "src.json"] if side == "old" else ["diff", "src.json", "bad.json"]
    for extra in ([], ["--json"]):
        rc, out, err = _run(capsys, [*argv, *extra])
        _assert_refusal(rc, out, err, "Error: not a scan document: bad.json\n")


def test_b7_both_bad_names_old_first(ws, capsys) -> None:
    (ws / "bad-old.json").write_text("{", encoding="utf-8")
    (ws / "bad-new.json").write_text("[]\n", encoding="utf-8")
    rc, out, err = _run(capsys, ["diff", "bad-old.json", "bad-new.json"])
    _assert_refusal(rc, out, err, "Error: not a scan document: bad-old.json\n")


@pytest.mark.parametrize("side", ["old", "new"])
def test_b7_repeated_gap_id_beats_exclude_mismatch(ws, capsys, side) -> None:
    dup = [{"gap_id": "GAP-009", "verdict": "PRESENT"}, {"gap_id": "GAP-009", "verdict": "ABSENT"}]
    _write(ws / "dup.json", _doc(dup))  # no globs; src.json has globs
    argv = ["diff", "dup.json", "src.json"] if side == "old" else ["diff", "src.json", "dup.json"]
    rc, out, err = _run(capsys, argv)
    _assert_refusal(rc, out, err, "Error: not a scan document: dup.json\n")


def test_b7_target_mismatch_beats_exclude_mismatch(ws, capsys) -> None:
    _write(ws / "u.json", _doc(NEW_FINDINGS, ["x/**"], files=1, name="u"))
    for extra in ([], ["--json"]):
        rc, out, err = _run(capsys, ["diff", "none.json", "u.json", *extra])
        _assert_refusal(rc, out, err, "Error: scan target mismatch: t (old) vs u (new)\n")
    rc, out, err = _run(capsys, ["diff", "u.json", "none.json"])
    _assert_refusal(rc, out, err, "Error: scan target mismatch: u (old) vs t (new)\n")


EXIT_CODE_LINE = (
    "Error: --exit-code gates a register pair only; for two scan documents the regression "
    "gate is radar scan --exit-code --baseline\n"
)


@pytest.mark.parametrize("extra", [["--exit-code"], ["--exit-code", "--json"]])
def test_b7_exit_code_beats_exclude_mismatch(ws, capsys, extra) -> None:
    rc, out, err = _run(capsys, ["diff", "none.json", "src.json", *extra])
    _assert_refusal(rc, out, err, EXIT_CODE_LINE)


def test_b7_exit_code_refused_before_either_file_is_read(ws, capsys) -> None:
    (ws / "bad.json").write_text("not json\n", encoding="utf-8")
    rc, out, err = _run(capsys, ["diff", "bad.json", "src.json", "--exit-code"])
    _assert_refusal(rc, out, err, EXIT_CODE_LINE)


# --- Behavior 8: no other door changes -----------------------------------------------------


def test_b8_register_pair_diff_is_unchanged(capsys) -> None:
    rc, out, err = _run(capsys, ["diff", str(GAPS), str(GAPS)])
    assert (rc, err) == (0, "")
    assert out.startswith("# Register diff\n")
    assert "## Added (0)" in out and "## Removed (0)" in out and "## Changed (0)" in out
    assert "exclude" not in out
    rc2, out2, err2 = _run(capsys, ["diff", str(GAPS), str(GAPS), "--exit-code"])
    assert (rc2, out2, err2) == (0, out, "")


@pytest.fixture
def tree(ws) -> pathlib.Path:
    (ws / "tree" / "app").mkdir(parents=True)
    (ws / "tree" / "app" / "m.py").write_text("x = 1\n", encoding="utf-8")
    return ws


def _scan(extra: list[str]) -> list[str]:
    return ["scan", "tree", "--gaps", str(GAPS), "--gap", "GAP-009", *extra]


def test_b8_scan_baseline_exclude_refusal_wording_unchanged(tree, capsys) -> None:
    rc, out, err = _run(capsys, _scan(["--json"]))
    assert (rc, err) == (0, "")
    doc = json.loads(out)
    assert "exclude" not in doc
    doc["exclude"] = {"globs": ["src/**"], "files": 0}
    _write(tree / "base_ex.json", doc)
    rc, out, err = _run(capsys, _scan(["--exit-code", "--baseline", "base_ex.json"]))
    _assert_refusal(
        rc, out, err,
        "Error: baseline exclude mismatch: `src/**` (baseline) vs (none) (scan); "
        "write the baseline with the same --exclude globs\n",
    )


def test_b8_scan_baseline_equal_domain_still_gates(tree, capsys) -> None:
    rc, out, _ = _run(capsys, _scan(["--json"]))
    assert rc == 0
    (tree / "base.json").write_text(out, encoding="utf-8")
    rc, out, err = _run(capsys, _scan(["--exit-code", "--baseline", "base.json"]))
    assert (rc, err) == (0, "")
    assert (
        "Baseline: base.json -- carried PRESENT: 0; new above-floor PRESENT: 0 (none); "
        "scanned by the baseline: 0 (none); unscanned by the baseline: 0 (none); "
        "no longer PRESENT: 0 (none)\n"
    ) in out
    assert out.endswith("\n") and not out.endswith("\n\n")


# --- Behavior 9: the contract documents the refusal ----------------------------------------


def _diff_row() -> str:
    rows = [
        ln for ln in CONTRACT.read_text(encoding="utf-8").splitlines()
        if ln.startswith("| `radar diff")
    ]
    assert len(rows) == 1, rows
    return rows[0]


def test_b9_contract_diff_row_names_the_refusal_and_its_reason() -> None:
    row = _diff_row()
    assert row.count("scan exclude mismatch") == 1, row
    i = row.index("scan exclude mismatch")
    window = row[max(0, i - 300): i + 300]
    assert "exclude" in window and "as a set" in window
    assert "stopped reading the code a gap lives in" in window
    assert "verdict as changed" in window
    # It sits in the scan-document refusal list beside the target-mismatch refusal.
    assert "scan target mismatch" in row
    assert row.index("scan target mismatch") < i
