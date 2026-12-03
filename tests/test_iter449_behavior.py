"""Iteration 449 behaviors: ``radar diff OLD.json NEW.json`` compares two ``scan --json`` documents.

When BOTH arguments are regular files, ``diff`` reads them as two scan documents of one target
and reports verdict transitions only, in three always-present sections (``Verdict changed``,
``Only in old``, ``Only in new``) sorted by gap id; ``--json`` emits the same comparison as a
stable object. No confidence floor is applied, so a below-floor finding is compared like any
other and never dropped. Mixed kinds, unreadable / wrong-shape documents, a target mismatch
and ``--exit-code`` are refused with one ``Error:`` line, exit 2 and an empty stdout. The
two-register-directory mode is unchanged.

Black-box: drives ``cli.main`` in-process with ``capsys`` over SYNTHETIC JSON files written
under ``tmp_path`` -- no ``radar scan`` run, no network. Paths are passed relative to a
``chdir``'d ``tmp_path`` so "as typed" is observable.
"""

from __future__ import annotations

import json
import pathlib

import pytest

from agent_gap_radar.cli import main

TESTS = pathlib.Path(__file__).resolve().parent
REPO = TESTS.parent
GAPS = REPO / "gaps"
CONTRACT = REPO / "docs" / "CONSUMER_CONTRACT.md"


def _run(capsys: pytest.CaptureFixture[str], argv: list[str]) -> tuple[int, str, str]:
    capsys.readouterr()
    try:
        rc = main(argv)
    except SystemExit as exc:  # argparse exits
        rc = exc.code if isinstance(exc.code, int) else 2
    out, err = capsys.readouterr()
    return (rc if rc is not None else 0), out, err


def _doc(name: str, findings: list[dict], **extra: object) -> dict:
    doc: dict = {"target_name": name, "findings": findings}
    doc.update(extra)
    return doc


def _f(gap_id: str, verdict: str, **extra: object) -> dict:
    finding: dict = {"gap_id": gap_id, "verdict": verdict}
    finding.update(extra)
    return finding


def _write(path: pathlib.Path, doc: object) -> pathlib.Path:
    path.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    return path


# OLD: GAP-010 changes, GAP-002 only-in-old, GAP-005 unchanged, GAP-001 changes (sort check)
# NEW: GAP-030 and GAP-003 only-in-new (unsorted on purpose)
OLD_FINDINGS = [
    _f("GAP-010", "NOT_APPLICABLE", confidence=4, below_floor=False),
    _f("GAP-005", "PRESENT", confidence=5),
    _f("GAP-002", "PRESENT", confidence=0, below_floor=True),
    _f("GAP-001", "ABSENT", confidence=3),
]
NEW_FINDINGS = [
    _f("GAP-030", "MANUAL", confidence=0, below_floor=True),
    _f("GAP-001", "MANUAL", confidence=3),
    _f("GAP-010", "PRESENT", confidence=4),
    _f("GAP-005", "PRESENT", confidence=1, below_floor=True),
    _f("GAP-003", "ABSENT", confidence=4),
]

EXPECTED_MD = (
    "# Scan diff: demo-target\n"
    "\n"
    "Old: A.json -- 4 finding(s). New: B.json -- 5 finding(s).\n"
    "\n"
    "## Verdict changed (2)\n"
    "\n"
    "- GAP-001: ABSENT -> MANUAL\n"
    "- GAP-010: NOT_APPLICABLE -> PRESENT\n"
    "\n"
    "## Only in old (1)\n"
    "\n"
    "- GAP-002: PRESENT\n"
    "\n"
    "## Only in new (2)\n"
    "\n"
    "- GAP-003: ABSENT\n"
    "- GAP-030: MANUAL\n"
)


@pytest.fixture
def pair(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> pathlib.Path:
    monkeypatch.chdir(tmp_path)
    _write(tmp_path / "A.json", _doc("demo-target", OLD_FINDINGS, confidence_floor=2))
    _write(tmp_path / "B.json", _doc("demo-target", NEW_FINDINGS, confidence_floor=2))
    return tmp_path


def _assert_refusal(rc: int, out: str, err: str) -> None:
    assert rc == 2, (rc, out, err)
    assert out == ""
    assert err.startswith("Error: ")
    assert err.endswith("\n") and err.count("\n") == 1, repr(err)


def _keys_anywhere(obj: object) -> set[str]:
    if isinstance(obj, dict):
        keys = set(obj)
        for value in obj.values():
            keys |= _keys_anywhere(value)
        return keys
    if isinstance(obj, list):
        keys: set[str] = set()
        for item in obj:
            keys |= _keys_anywhere(item)
        return keys
    return set()


# --- Behavior 1: two register directories are unchanged -----------------------------------


def test_b1_two_register_dirs_still_produce_the_register_diff(capsys) -> None:
    rc, out, err = _run(capsys, ["diff", str(GAPS), str(GAPS)])
    assert rc == 0 and err == ""
    assert out.startswith("# Register diff\n")
    assert "Scan diff" not in out
    assert "## Added (0)" in out and "## Removed (0)" in out and "## Changed (0)" in out
    assert out.endswith("\n") and not out.endswith("\n\n")
    rc2, out2, err2 = _run(capsys, ["diff", str(GAPS), str(GAPS), "--exit-code"])
    assert (rc2, out2, err2) == (0, out, "")
    rc3, out3, err3 = _run(capsys, ["diff", str(GAPS), str(GAPS), "--json"])
    assert rc3 == 0 and err3 == ""
    doc = json.loads(out3)
    assert "counts" in doc and "changed" in doc and "target_name" not in doc


def test_b1_two_missing_paths_keep_the_not_a_directory_refusal(tmp_path, capsys) -> None:
    missing_a = tmp_path / "nope-a"
    missing_b = tmp_path / "nope-b"
    rc, out, err = _run(capsys, ["diff", str(missing_a), str(missing_b)])
    _assert_refusal(rc, out, err)
    assert "not a directory" in err
    assert "not one of each" not in err


# --- Behavior 2: markdown report ----------------------------------------------------------


def test_b2_markdown_report_is_exactly_the_spec_layout(pair, capsys) -> None:
    rc, out, err = _run(capsys, ["diff", "A.json", "B.json"])
    assert rc == 0, err
    assert err == ""
    assert out == EXPECTED_MD
    assert out.endswith("\n") and not out.endswith("\n\n")


def test_b2_empty_sections_keep_heading_with_none(tmp_path, monkeypatch, capsys) -> None:
    monkeypatch.chdir(tmp_path)
    findings = [_f("GAP-002", "PRESENT"), _f("GAP-001", "ABSENT")]
    _write(tmp_path / "x.json", _doc("same", findings))
    _write(tmp_path / "y.json", _doc("same", list(reversed(findings))))
    rc, out, err = _run(capsys, ["diff", "x.json", "y.json"])
    assert rc == 0 and err == ""
    assert out == (
        "# Scan diff: same\n"
        "\n"
        "Old: x.json -- 2 finding(s). New: y.json -- 2 finding(s).\n"
        "\n"
        "## Verdict changed (0)\n"
        "\n"
        "None.\n"
        "\n"
        "## Only in old (0)\n"
        "\n"
        "None.\n"
        "\n"
        "## Only in new (0)\n"
        "\n"
        "None.\n"
    )


def test_b2_paths_are_echoed_as_typed_not_resolved(pair, capsys) -> None:
    (pair / "sub").mkdir()
    _write(pair / "sub" / "B.json", _doc("demo-target", NEW_FINDINGS))
    rc, out, err = _run(capsys, ["diff", "./A.json", "sub/../sub/B.json"])
    assert rc == 0 and err == ""
    assert "Old: ./A.json -- 4 finding(s). New: sub/../sub/B.json -- 5 finding(s).\n" in out
    assert str(pair) not in out


# --- Behavior 3: no floor, nothing dropped -------------------------------------------------


def test_b3_below_floor_findings_are_compared_not_dropped(pair, capsys) -> None:
    rc, out, _ = _run(capsys, ["diff", "A.json", "B.json"])
    assert rc == 0
    # GAP-002 (old, below floor, confidence 0) and GAP-030 (new, below floor) both shown.
    assert "- GAP-002: PRESENT\n" in out
    assert "- GAP-030: MANUAL\n" in out


def test_b3_non_verdict_keys_never_count_as_a_change(tmp_path, monkeypatch, capsys) -> None:
    monkeypatch.chdir(tmp_path)
    old = _doc(
        "t",
        [
            _f("GAP-001", "PRESENT", confidence=0, below_floor=True, priority=1.0,
               locations=["a.py:1"], title="old"),
            _f("GAP-002", "ABSENT", confidence=5, below_floor=False),
        ],
        confidence_floor=0,
        counts={"PRESENT": 1},
        target="/x",
    )
    new = _doc(
        "t",
        [
            _f("GAP-001", "PRESENT", confidence=5, below_floor=False, priority=9.0,
               locations=["b.py:9", "c.py:2"], title="new"),
            _f("GAP-002", "ABSENT", confidence=0, below_floor=True),
        ],
        confidence_floor=5,
        counts={"PRESENT": 7},
        target="/y",
        extra_key=True,
    )
    _write(tmp_path / "o.json", old)
    _write(tmp_path / "n.json", new)
    rc, out, err = _run(capsys, ["diff", "o.json", "n.json"])
    assert rc == 0 and err == ""
    assert "## Verdict changed (0)" in out
    assert "## Only in old (0)" in out
    assert "## Only in new (0)" in out
    rc, out, err = _run(capsys, ["diff", "o.json", "n.json", "--json"])
    assert rc == 0 and err == ""
    doc = json.loads(out)
    assert (doc["changed"], doc["only_in_old"], doc["only_in_new"]) == ([], [], [])


# --- Behavior 4: --json -------------------------------------------------------------------


def test_b4_json_object_has_spec_keys_order_and_entries(pair, capsys) -> None:
    rc, out, err = _run(capsys, ["diff", "A.json", "B.json", "--json"])
    assert rc == 0 and err == ""
    assert out.endswith("}\n") and not out.endswith("\n\n")
    doc = json.loads(out)
    assert list(doc) == ["target_name", "old", "new", "changed", "only_in_old", "only_in_new"]
    assert doc["target_name"] == "demo-target"
    assert doc["old"] == {"path": "A.json", "findings": 4}
    assert doc["new"] == {"path": "B.json", "findings": 5}
    assert list(doc["old"]) == ["path", "findings"]
    assert doc["changed"] == [
        {"gap_id": "GAP-001", "old": "ABSENT", "new": "MANUAL"},
        {"gap_id": "GAP-010", "old": "NOT_APPLICABLE", "new": "PRESENT"},
    ]
    assert all(list(e) == ["gap_id", "old", "new"] for e in doc["changed"])
    assert doc["only_in_old"] == [{"gap_id": "GAP-002", "verdict": "PRESENT"}]
    assert doc["only_in_new"] == [
        {"gap_id": "GAP-003", "verdict": "ABSENT"},
        {"gap_id": "GAP-030", "verdict": "MANUAL"},
    ]
    assert "score" not in _keys_anywhere(doc)


def test_b4_json_lists_match_the_markdown_entries(pair, capsys) -> None:
    _, md, _ = _run(capsys, ["diff", "A.json", "B.json"])
    _, js, _ = _run(capsys, ["diff", "A.json", "B.json", "--json"])
    doc = json.loads(js)
    md_changed = [ln for ln in md.splitlines() if "->" in ln]
    assert md_changed == [f"- {e['gap_id']}: {e['old']} -> {e['new']}" for e in doc["changed"]]
    sections = md.split("## ")
    assert len(sections) == 4
    only_old = [ln for ln in sections[2].splitlines() if ln.startswith("- ")]
    only_new = [ln for ln in sections[3].splitlines() if ln.startswith("- ")]
    assert only_old == [f"- {e['gap_id']}: {e['verdict']}" for e in doc["only_in_old"]]
    assert only_new == [f"- {e['gap_id']}: {e['verdict']}" for e in doc["only_in_new"]]


# --- Behavior 5: determinism and symmetry ---------------------------------------------------


def test_b5_same_invocation_twice_is_byte_identical(pair, capsys) -> None:
    for extra in ([], ["--json"]):
        first = _run(capsys, ["diff", "A.json", "B.json", *extra])
        second = _run(capsys, ["diff", "A.json", "B.json", *extra])
        assert first == second
        assert first[0] == 0


def test_b5_swapping_sides_swaps_old_new_and_only_lists(pair, capsys) -> None:
    _, fwd, _ = _run(capsys, ["diff", "A.json", "B.json", "--json"])
    rc, back, err = _run(capsys, ["diff", "B.json", "A.json", "--json"])
    assert rc == 0 and err == ""
    f, b = json.loads(fwd), json.loads(back)
    assert b["old"] == f["new"] and b["new"] == f["old"]
    assert b["changed"] == [
        {"gap_id": e["gap_id"], "old": e["new"], "new": e["old"]} for e in f["changed"]
    ]
    assert b["only_in_old"] == f["only_in_new"]
    assert b["only_in_new"] == f["only_in_old"]


# --- Behavior 6: mixed kinds refuse ---------------------------------------------------------


@pytest.mark.parametrize("order", ["file-first", "file-second"])
def test_b6_file_beside_directory_refuses(pair, capsys, order) -> None:
    argv = ["diff", "A.json", str(GAPS)] if order == "file-first" else ["diff", str(GAPS), "A.json"]
    rc, out, err = _run(capsys, argv)
    _assert_refusal(rc, out, err)
    assert "not one of each" in err


@pytest.mark.parametrize("order", ["file-first", "file-second"])
def test_b6_file_beside_missing_path_refuses(pair, capsys, order) -> None:
    argv = ["diff", "A.json", "missing.json"]
    if order == "file-second":
        argv = ["diff", "missing.json", "A.json"]
    rc, out, err = _run(capsys, argv)
    _assert_refusal(rc, out, err)
    assert "not one of each" in err


def test_b6_mixed_kinds_refuse_with_json_and_exit_code_too(pair, capsys) -> None:
    for extra in (["--json"], ["--exit-code"], ["--json", "--exit-code"]):
        rc, out, err = _run(capsys, ["diff", "A.json", str(GAPS), *extra])
        _assert_refusal(rc, out, err)


# --- Behavior 7: unreadable / wrong-shape documents refuse ---------------------------------

BAD_DOCUMENTS = {
    "not-json": "this is not json\n",
    "array": "[]\n",
    "string": '"hello"\n',
    "no-target-name": json.dumps({"findings": []}),
    "no-findings": json.dumps({"target_name": "demo-target"}),
    "finding-no-gap-id": json.dumps({"target_name": "demo-target", "findings": [{"verdict": "PRESENT"}]}),
    "finding-no-verdict": json.dumps({"target_name": "demo-target", "findings": [{"gap_id": "GAP-001"}]}),
    "repeated-object-key": '{"target_name": "demo-target", "findings": [], "findings": []}',
    "repeated-gap-id": json.dumps(
        {
            "target_name": "demo-target",
            "findings": [_f("GAP-001", "PRESENT"), _f("GAP-001", "ABSENT")],
        }
    ),
}


@pytest.mark.parametrize("kind", sorted(BAD_DOCUMENTS))
@pytest.mark.parametrize("side", ["old", "new"])
def test_b7_bad_document_on_either_side_is_named(pair, capsys, kind, side) -> None:
    (pair / "bad.json").write_text(BAD_DOCUMENTS[kind], encoding="utf-8")
    argv = ["diff", "bad.json", "B.json"] if side == "old" else ["diff", "A.json", "bad.json"]
    for extra in ([], ["--json"]):
        rc, out, err = _run(capsys, [*argv, *extra])
        _assert_refusal(rc, out, err)
        assert err == "Error: not a scan document: bad.json\n"


def test_b7_both_sides_bad_names_the_old_path(pair, capsys) -> None:
    (pair / "bad-old.json").write_text("nope\n", encoding="utf-8")
    (pair / "bad-new.json").write_text("[]\n", encoding="utf-8")
    rc, out, err = _run(capsys, ["diff", "bad-old.json", "bad-new.json"])
    _assert_refusal(rc, out, err)
    assert err == "Error: not a scan document: bad-old.json\n"


def test_b7_bad_new_beats_target_mismatch_and_nothing_is_written(pair, capsys) -> None:
    # The CLI loads both sides before writing a byte: a bad NEW side still leaves stdout empty.
    (pair / "bad.json").write_text("{", encoding="utf-8")
    rc, out, err = _run(capsys, ["diff", "A.json", "bad.json", "--json"])
    _assert_refusal(rc, out, err)
    assert "bad.json" in err


# --- Behavior 8: target mismatch refuses ----------------------------------------------------


def test_b8_target_mismatch_refuses_with_both_names(pair, capsys) -> None:
    _write(pair / "other.json", _doc("other-target", NEW_FINDINGS))
    for extra in ([], ["--json"]):
        rc, out, err = _run(capsys, ["diff", "A.json", "other.json", *extra])
        _assert_refusal(rc, out, err)
        assert err == "Error: scan target mismatch: demo-target (old) vs other-target (new)\n"
    rc, out, err = _run(capsys, ["diff", "other.json", "A.json"])
    _assert_refusal(rc, out, err)
    assert err == "Error: scan target mismatch: other-target (old) vs demo-target (new)\n"


# --- Behavior 9: --exit-code refused for scan documents ------------------------------------


@pytest.mark.parametrize("extra", [["--exit-code"], ["--exit-code", "--json"], ["--json", "--exit-code"]])
def test_b9_exit_code_is_refused_for_two_scan_documents(pair, capsys, extra) -> None:
    rc, out, err = _run(capsys, ["diff", "A.json", "B.json", *extra])
    _assert_refusal(rc, out, err)
    assert "--exit-code" in err and "register" in err


def test_b9_exit_code_refusal_fires_before_content_is_read(pair, capsys) -> None:
    (pair / "bad.json").write_text("not json at all\n", encoding="utf-8")
    rc, out, err = _run(capsys, ["diff", "bad.json", "bad.json", "--exit-code"])
    _assert_refusal(rc, out, err)
    assert "--exit-code" in err and "register" in err
    assert "not a scan document" not in err


# --- Behavior 10: published surfaces --------------------------------------------------------


def test_b10_help_describes_old_and_new_as_register_or_scan_file(capsys) -> None:
    rc, out, _ = _run(capsys, ["diff", "--help"])
    assert rc == 0
    flat = " ".join(out.split())
    for name in ("old", "new"):
        line = next(ln for ln in out.splitlines() if ln.strip().startswith(name + " "))
        assert "register" in line and "scan --json" in line, line
    assert "scan --json" in flat


def _diff_row() -> str:
    rows = [
        ln for ln in CONTRACT.read_text(encoding="utf-8").splitlines()
        if ln.startswith("| `radar diff")
    ]
    assert len(rows) == 1, rows
    return rows[0]


def test_b10_contract_diff_row_documents_the_two_file_mode() -> None:
    row = _diff_row()
    assert "scan --json" in row
    for section in ("Verdict changed", "Only in old", "Only in new"):
        assert section in row, section
    for key in ("target_name", "only_in_old", "only_in_new", "changed", "findings"):
        assert f"`{key}`" in row, key
    assert "floor" in row and "below-floor" in row
    assert "not one of each" in row
    assert "scan target mismatch" in row
    assert "scan --exit-code --baseline" in row
