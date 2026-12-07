"""Iteration 455 -- `radar prd [PATH] --from-scan DOC` rebuilds the hand-off from a
committed `scan --json` document, with no second scan.

ISOLATION: black-box.  No implementation source was read to write this module -- not
`src/`, not `git diff`, not the engineer's or reviewer's notes.  Every expectation comes
from the spec's Expected Behaviors (state/iter-455/pm.md), from conventions of files under
`tests/`, or from RUNNING the product.

THE ORACLE IS THE PRODUCT ITSELF.  Byte identity (behaviors 1, 2, 4, 9) is asserted as the
whole `(exit code, stdout, stderr)` tuple of `prd R --from-scan D` against `scan T --gaps R
--prd` on the same tree, so no prd byte is pinned for the new door.  Behavior 10's "plain
`prd` is unchanged" IS pinned, as sha256 literals captured once from a `git archive` copy
of the pre-change tree (H1: never a `git show HEAD` baseline).

COSTS, as counts.  One module-scoped world: a FOUR-record synthetic register (one record
below the floor, one with a terminal status, two open above-floor ones) on a ONE-file git
target in tmp, scanned in-process.  No live-register scan, no repo-root scan, no network.
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import pathlib
import shutil
import subprocess

import pytest

from agent_gap_radar.cli import main

# Hard import, never `importorskip`: the shipped minimal schema-valid record.
from test_iter217_behavior import RECORD

REPO = pathlib.Path(__file__).resolve().parents[1]

GIT_ENV = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid")


def _check(pattern: str) -> dict:
    return {
        "id": "CHK-001",
        "present_when": {"kind": "content_matches", "globs": ["**/*.py"],
                         "pattern": pattern},
        "mitigated_when": {"kind": "content_matches", "globs": ["**/*.py"],
                           "pattern": "mitigated_" + pattern},
        "fixtures": {"bad": {"a.py": pattern + "()\n"}, "good": {"b.txt": "nothing\n"}},
    }


#: The synthetic register.  Measured with `radar list`: GAP-004 p=9.3 c=5 (terminal),
#: GAP-003 p=9.3 c=0 (below floor 2: model-output evidence), GAP-002 p=7.7 c=5,
#: GAP-001 p=6.7 c=5.  So at the default floor `scan --prd` skips 003 and 004 (two Note
#: lines) and selects GAP-002.
RECORDS = (
    dict(RECORD, id="GAP-001", severity=3, check=_check("alpha")),
    dict(RECORD, id="GAP-002", severity=4, check=_check("beta")),
    dict(RECORD, id="GAP-003", frequency=5, check=_check("gamma"),
         evidence=[{**RECORD["evidence"][0], "source_class": "model-output"}]),
    dict(RECORD, id="GAP-004", frequency=5, check=_check("delta"), status="addressed"),
)

#: The one tracked source file: every check above reads PRESENT here.
SOURCE = "alpha()\nbeta()\ngamma()\ndelta()\n"
#: A second file, so `--exclude` visibly changes the locators.
EXCLUDED_REL = "vendor/v.py"
EXCLUDE_GLOB = "vendor/**"


def write_register(directory: pathlib.Path) -> pathlib.Path:
    directory.mkdir(parents=True, exist_ok=True)
    for record in RECORDS:
        (directory / f"{record['id']}.json").write_text(json.dumps(record),
                                                        encoding="utf-8")
    return directory


def _git_target(root: pathlib.Path) -> pathlib.Path:
    (root / "vendor").mkdir(parents=True)
    (root / "a.py").write_text(SOURCE, encoding="utf-8")
    (root / EXCLUDED_REL).write_text("beta()\n", encoding="utf-8")
    for args in (["init", "-q"], ["add", "-A"], ["commit", "-q", "-m", "init"]):
        subprocess.run(["git", *args], cwd=root, env=GIT_ENV, check=True,
                       capture_output=True)
    return root


def run(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = main(argv)
        except SystemExit as exc:  # argparse refusals
            code = exc.code if isinstance(exc.code, int) else 2
    return code or 0, out.getvalue(), err.getvalue()


def _one_newline(text: str) -> None:
    assert text.endswith("\n") and not text.endswith("\n\n"), repr(text[-40:])


def _refusal(result: tuple[int, str, str]) -> str:
    """Exit 2, empty stdout, and exactly one `Error: ` line, which is the LAST line."""
    code, out, err = result
    assert code == 2, result
    assert out == "", out
    lines = err.splitlines()
    assert lines and lines[-1].startswith("Error: "), err
    assert sum(line.startswith("Error: ") for line in lines) == 1, err
    assert err.endswith("\n") and not err.endswith("\n\n"), repr(err)
    return lines[-1]


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    if shutil.which("git") is None:
        pytest.skip("git unavailable")
    base = tmp_path_factory.mktemp("iter455")
    register = write_register(base / "gaps")
    target = _git_target(base / "T")
    docs = base / "docs"
    docs.mkdir()

    def scan(*extra: str) -> tuple[int, str, str]:
        return run(["scan", str(target), "--gaps", str(register), *extra])

    def doc(name: str, *extra: str) -> pathlib.Path:
        code, out, err = scan("--json", *extra)
        assert (code, err) == (0, ""), (code, err)
        path = docs / name
        path.write_text(out, encoding="utf-8")
        return path

    return {"base": base, "register": register, "target": target, "docs": docs,
            "scan": scan, "doc": doc, "D": doc("D.json")}


def _from_scan(world, doc: pathlib.Path, *extra: str) -> tuple[int, str, str]:
    return run(["prd", str(world["register"]), "--from-scan", str(doc), *extra])


def _edited(world, name: str, edit) -> pathlib.Path:
    document = json.loads(world["D"].read_text(encoding="utf-8"))
    edit(document)
    path = world["docs"] / name
    path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    return path


def _finding(document: dict, gap_id: str) -> dict:
    return next(f for f in document["findings"] if f["gap_id"] == gap_id)


# --------------------------------------------------------------------------- behavior 1

def test_b1_default_floor_is_byte_identical_to_scan_prd(world):
    expected = world["scan"]("--prd")
    got = _from_scan(world, world["D"])
    assert expected[0] == 0, expected
    assert got == expected
    _one_newline(got[1])
    assert json.loads(got[1])["sourceGap"]["id"] == "GAP-002"


@pytest.mark.parametrize("written_floor", ["0", "2", "5"])
@pytest.mark.parametrize("floor", ["0", "1", "2", "3", "5"])
def test_b1_identity_holds_for_every_floor_the_document_was_written_under(
        world, floor, written_floor):
    doc = world["doc"](f"D-g{written_floor}.json", "--floor", written_floor)
    expected = world["scan"]("--prd", "--floor", floor)
    got = _from_scan(world, doc, "--floor", floor)
    assert expected[0] == 0, expected
    assert got == expected, (floor, written_floor)
    _one_newline(got[1])


def test_b1_omitted_floor_means_two(world):
    omitted = _from_scan(world, world["D"])
    assert omitted[0] == 0, omitted
    assert omitted == _from_scan(world, world["D"], "--floor", "2")


# --------------------------------------------------------------------------- behavior 2

def test_b2_exclude_and_name_carry_through_byte_identically(world):
    flags = ("--exclude", EXCLUDE_GLOB, "--name", "proj-x")
    doc = world["doc"]("D-excl-name.json", *flags)
    expected = world["scan"]("--prd", *flags)
    got = _from_scan(world, doc)
    assert expected[0] == 0, expected
    assert got == expected
    prd = json.loads(got[1])
    assert prd["project"] == "proj-x", prd["project"]
    finding = prd["finding"]
    assert list(finding)[-1] == "exclude", list(finding)
    assert finding["exclude"] == [EXCLUDE_GLOB], finding
    assert not any(EXCLUDED_REL in loc for loc in finding["locations"]), finding


def test_b2_without_exclude_the_excluded_file_is_a_locator(world):
    """Control for the test above: the exclude really changed the document."""
    finding = json.loads(_from_scan(world, world["D"])[1])["finding"]
    assert any(EXCLUDED_REL in loc for loc in finding["locations"]), finding


@pytest.mark.parametrize("flags", [("--name", "only-name"), ("--exclude", EXCLUDE_GLOB)])
def test_b2_each_flag_alone_is_byte_identical(world, flags):
    doc = world["doc"](f"D-{flags[0][2:]}.json", *flags)
    assert _from_scan(world, doc) == world["scan"]("--prd", *flags)


# --------------------------------------------------------------------------- behavior 3

FORGERIES = {
    "zero_and_below": lambda d: _finding(d, "GAP-002").update(confidence=0,
                                                              below_floor=True),
    "huge_and_above": lambda d: _finding(d, "GAP-002").update(confidence=99,
                                                              below_floor=False),
    "keys_deleted": lambda d: [_finding(d, "GAP-002").pop(k) for k in
                               ("confidence", "below_floor")],
    "all_keys_deleted": lambda d: [f.pop(k) for f in d["findings"] for k in
                                   ("confidence", "below_floor")],
    "below_floor_promoted": lambda d: _finding(d, "GAP-003").update(confidence=5,
                                                                    below_floor=False),
    "priority_forged": lambda d: _finding(d, "GAP-001").update(priority=99.9),
    "floor_forged": lambda d: d.update(confidence_floor=0),
}


@pytest.mark.parametrize("name", sorted(FORGERIES))
def test_b3_forged_confidence_floor_and_priority_change_nothing(world, name):
    doc = _edited(world, f"forged-{name}.json", FORGERIES[name])
    got = _from_scan(world, doc)
    assert got == world["scan"]("--prd"), name
    prd = json.loads(got[1])
    assert prd["sourceGap"]["id"] == "GAP-002", name
    assert prd["sourceGap"]["confidence"] == 5, prd["sourceGap"]
    assert prd["finding"]["confidence"] == 5, prd["finding"]
    assert prd["finding"]["below_floor"] is False, prd["finding"]


def test_b3_a_promoted_below_floor_gap_is_still_skipped_and_still_noted(world):
    doc = _edited(world, "promoted.json", FORGERIES["below_floor_promoted"])
    code, out, err = _from_scan(world, doc)
    assert code == 0
    assert json.loads(out)["sourceGap"]["id"] != "GAP-003"
    assert any(line.startswith("Note: skipped GAP-003") and "confidence 0" in line
               for line in err.splitlines()), err


def test_b3_a_forged_below_floor_only_document_still_refuses(world):
    def edit(d):
        for f in d["findings"]:
            if f["gap_id"] in ("GAP-001", "GAP-002"):
                f["verdict"] = "ABSENT"
        _finding(d, "GAP-003").update(confidence=5, below_floor=False)
    line = _refusal(_from_scan(world, _edited(world, "promoted-only.json", edit)))
    assert "GAP-003" in line, line


# --------------------------------------------------------------------------- behavior 4

def test_b4_note_lines_and_selection_match_scan_prd(world):
    expected = world["scan"]("--prd")
    code, out, err = _from_scan(world, world["D"])
    assert err == expected[2]
    notes = err.splitlines()
    assert len(notes) == 2, err
    assert all(line.startswith("Note: skipped ") for line in notes), err
    skipped = {line.split()[2] for line in notes}
    assert skipped == {"GAP-003", "GAP-004"}, notes
    assert "terminal status" in err and "confidence floor" in err, err


def test_b4_floor_zero_lets_the_below_floor_gap_rank_by_priority_id(world):
    """At floor 0 GAP-003 clears; ranking is (-priority, id), and 004 is terminal."""
    expected = world["scan"]("--prd", "--floor", "0")
    got = _from_scan(world, world["D"], "--floor", "0")
    assert got == expected
    assert json.loads(got[1])["sourceGap"]["id"] == "GAP-003"


def test_b4_document_finding_order_is_not_the_ranking(world):
    """Reversing the document's findings list cannot move the selection."""
    doc = _edited(world, "reversed.json", lambda d: d["findings"].reverse())
    assert _from_scan(world, doc) == world["scan"]("--prd")


# --------------------------------------------------------------------------- behavior 5

def _set_verdicts(mapping):
    def edit(d):
        for f in d["findings"]:
            if f["gap_id"] in mapping:
                f["verdict"] = mapping[f["gap_id"]]
    return edit


def test_b5_no_present_finding_refuses_with_one_error_line(world):
    doc = _edited(world, "all-absent.json", _set_verdicts(
        {g["id"]: "ABSENT" for g in RECORDS}))
    _refusal(_from_scan(world, doc))
    code, _, err = _from_scan(world, doc)
    assert len(err.splitlines()) == 1, err


def test_b5_only_skippable_present_findings_refuse_like_scan_prd(world):
    doc = _edited(world, "only-skippable.json", _set_verdicts(
        {"GAP-001": "ABSENT", "GAP-002": "ABSENT"}))
    got = _from_scan(world, doc)
    line = _refusal(got)
    assert "GAP-003" in line and "confidence floor 2" in line, line
    # Parity with behavior 4: the terminal finding stepped past is still NOTED.
    assert any(note.startswith("Note: skipped GAP-004") for note in got[2].splitlines()), got


def test_b5_a_floor_nothing_clears_refuses_exactly_as_scan_prd(world):
    expected = world["scan"]("--prd", "--floor", "6")
    got = _from_scan(world, world["D"], "--floor", "6")
    _refusal(expected)
    _refusal(got)
    assert got == expected


# --------------------------------------------------------------------------- behavior 6

def _bad_docs(root: pathlib.Path) -> dict[str, str]:
    """Each bad-document shape, written under `root`, keyed to its RELATIVE spelling."""
    (root / "a-dir").mkdir()
    (root / "not-json.json").write_text("this is not json\n", encoding="utf-8")
    (root / "object.json").write_text('{"hello": "world"}\n', encoding="utf-8")
    (root / "list.json").write_text("[1, 2]\n", encoding="utf-8")
    return {"missing": "./nope.json", "directory": "a-dir",
            "non_json": "sub/../not-json.json", "object": "object.json",
            "list": "list.json"}


def test_b6_bad_documents_refuse_with_the_baseline_readers_sentence(
        world, tmp_path, monkeypatch):
    names = _bad_docs(tmp_path)
    (tmp_path / "sub").mkdir()
    monkeypatch.chdir(tmp_path)
    for shape, rel in names.items():
        got = _from_scan(world, rel)
        line = _refusal(got)
        assert len(got[2].splitlines()) == 1, (shape, got)
        oracle = run(["scan", str(world["target"]), "--gaps", str(world["register"]),
                      "--exit-code", "--baseline", rel])
        assert oracle[0] == 2 and oracle[1] == "", (shape, oracle)
        assert got[2] == oracle[2], (shape, got[2], oracle[2])
        assert rel in line, (shape, line)


def test_b6_the_sentences_are_the_literal_reader_wording(world, tmp_path, monkeypatch):
    names = _bad_docs(tmp_path)
    (tmp_path / "sub").mkdir()
    monkeypatch.chdir(tmp_path)
    assert _from_scan(world, names["missing"])[2] == \
        "Error: not a file: ./nope.json\n"
    assert _from_scan(world, names["directory"])[2] == \
        "Error: not a file: a-dir\n"
    assert _from_scan(world, names["non_json"])[2] == \
        "Error: not a scan document: sub/../not-json.json\n"
    assert _from_scan(world, names["object"])[2] == \
        "Error: not a scan document: object.json\n"


def test_b6_a_repeated_gap_id_refuses_as_diff_does(world, tmp_path, monkeypatch):
    def repeat(d):
        d["findings"].append(dict(_finding(d, "GAP-001")))
    doc = _edited(world, "repeated.json", repeat)
    shutil.copy(doc, tmp_path / "repeated.json")
    shutil.copy(world["D"], tmp_path / "good.json")
    monkeypatch.chdir(tmp_path)
    got = _from_scan(world, "repeated.json")
    assert _refusal(got) == "Error: not a scan document: repeated.json"
    oracle = run(["diff", "repeated.json", "good.json"])
    assert oracle[0] == 2 and oracle[2] == got[2], oracle


# --------------------------------------------------------------------------- behavior 7

def test_b7_an_unknown_gap_id_is_refused_naming_the_id(world):
    def unknown(d):
        _finding(d, "GAP-001")["gap_id"] = "GAP-999"
    got = _from_scan(world, _edited(world, "unknown.json", unknown))
    line = _refusal(got)
    assert len(got[2].splitlines()) == 1, got
    assert "GAP-999" in line, line


def test_b7_an_unknown_absent_finding_is_still_refused_never_half_applied(world):
    """The unknown id is not the selection; the document is still stale, so refuse."""
    def unknown(d):
        extra = dict(_finding(d, "GAP-001"), gap_id="GAP-998", verdict="ABSENT")
        d["findings"].append(extra)
    line = _refusal(_from_scan(world, _edited(world, "unknown-absent.json", unknown)))
    assert "GAP-998" in line, line


# --------------------------------------------------------------------------- behavior 8

EXCLUSIVE = {
    "--gap": ["--gap", "GAP-001"],
    "--layer": ["--layer", "orchestration"],
    "--match": ["--match", "thing"],
    "--after": ["--after", "finished.json"],
    "--with-fixtures": ["--with-fixtures"],
    "--project": ["--project", "somebody"],
}


@pytest.mark.parametrize("flag", sorted(EXCLUSIVE))
def test_b8_from_scan_refuses_every_exclusive_flag_naming_both(world, flag):
    got = _from_scan(world, world["D"], *EXCLUSIVE[flag])
    line = _refusal(got)
    assert len(got[2].splitlines()) == 1, got
    assert "--from-scan" in line and flag in line, line


@pytest.mark.parametrize("flag", sorted(EXCLUSIVE))
def test_b8_the_refusal_does_not_depend_on_flag_order(world, flag):
    got = run(["prd", str(world["register"]), *EXCLUSIVE[flag],
               "--from-scan", str(world["D"])])
    line = _refusal(got)
    assert "--from-scan" in line and flag in line, line


def test_b8_project_equal_to_the_default_is_still_an_explicit_project(world):
    """Typing the default value is still typing the flag."""
    line = _refusal(_from_scan(world, world["D"], "--project", "agent-gap-radar"))
    assert "--from-scan" in line and "--project" in line, line


def test_b8_floor_is_allowed(world):
    assert _from_scan(world, world["D"], "--floor", "3")[0] == 0


# --------------------------------------------------------------------------- behavior 9

def test_b9_a_document_whose_target_does_not_exist_still_builds(world):
    doc = _edited(world, "gone-target.json",
                  lambda d: d.update(target="no/such/target/dir"))
    assert not (pathlib.Path.cwd() / "no/such/target/dir").exists()
    assert _from_scan(world, doc) == world["scan"]("--prd")


def test_b9_deleting_the_scanned_tree_changes_nothing(world, tmp_path):
    """Scan a throwaway COPY, delete it, then rebuild from the document alone."""
    copy = _git_target(tmp_path / "copy")
    expected = run(["scan", str(copy), "--gaps", str(world["register"]), "--prd"])
    code, out, err = run(["scan", str(copy), "--gaps", str(world["register"]), "--json"])
    assert (code, err) == (0, "")
    doc = tmp_path / "doc.json"
    doc.write_text(out, encoding="utf-8")
    shutil.rmtree(copy)
    assert not copy.exists()
    assert _from_scan(world, doc) == expected


# -------------------------------------------------------------------------- behavior 10

#: sha256 of `exit-code NUL stdout NUL stderr` for plain `prd` on `write_register`'s
#: register, captured from a `git archive` copy of the PRE-CHANGE tree (see tester.md).
PLAIN_PINS = {
    "fixtures": "859fc7ac5b2be9b51b3689b1a985211609feea2b0e25b0f3c0b24940828fc707",
    "floor0": "c360982b675d593ad55229e6c9cb0a060fe40cb5296699db6e70805dcb8a4788",
    "floor_nothing_clears": "1645ffd0c49ce539ecfe7b73b0ff0b89c298adc824c2b2b9a18bc81ad8cf9107",
    "gap": "0c2330b3202c9c6bbef88fa5c675979243a4a5ead608d8f76c0a085109d09112",
    "gap_below_floor": "c360982b675d593ad55229e6c9cb0a060fe40cb5296699db6e70805dcb8a4788",
    "layer": "b1e56049a8c85be83f10ff0744b1b81cb32c89a12784f8ff3dcd8d1f5b28bf04",
    "match": "b1e56049a8c85be83f10ff0744b1b81cb32c89a12784f8ff3dcd8d1f5b28bf04",
    "plain": "b1e56049a8c85be83f10ff0744b1b81cb32c89a12784f8ff3dcd8d1f5b28bf04",
    "project": "b17ac96394808e3e3229014475ac18e5297596172f28cd7eb69cdbe3fde89909",
    "unknown_gap": "2404fcd529c1c6e17bc8ce4e5a64d0d475c493ac8417c763129885da75a5af50",
}


def _digest(result: tuple[int, str, str]) -> str:
    code, out, err = result
    return hashlib.sha256(f"{code}\0{out}\0{err}".encode()).hexdigest()


PLAIN_ARGVS = {
    "plain": [],
    "gap": ["--gap", "GAP-001"],
    "gap_below_floor": ["--gap", "GAP-003"],
    "floor0": ["--floor", "0"],
    "project": ["--project", "proj"],
    "layer": ["--layer", "orchestration"],
    "match": ["--match", "thing"],
    "fixtures": ["--with-fixtures"],
    "unknown_gap": ["--gap", "GAP-777"],
    "floor_nothing_clears": ["--floor", "6"],
}


@pytest.mark.parametrize("name", sorted(PLAIN_ARGVS))
def test_b10_plain_prd_is_byte_identical_to_the_pre_change_tree(tmp_path, name):
    register = write_register(tmp_path / "gaps")
    monkey_cwd = os.getcwd()
    try:
        os.chdir(tmp_path)
        got = run(["prd", "gaps", *PLAIN_ARGVS[name]])
    finally:
        os.chdir(monkey_cwd)
    assert register.is_dir()
    assert _digest(got) == PLAIN_PINS[name], (name, got)


def test_b10_help_lists_from_scan():
    code, out, err = run(["prd", "--help"])
    assert code == 0, err
    assert "--from-scan DOC" in out, out


def test_b10_contract_prd_row_documents_from_scan():
    contract = (REPO / "docs" / "CONSUMER_CONTRACT.md").read_text(encoding="utf-8")
    rows = [line for line in contract.splitlines() if line.startswith("| `radar prd ")]
    assert rows, "no prd row in the contract"
    assert any("[--from-scan DOC]" in row for row in rows), rows
