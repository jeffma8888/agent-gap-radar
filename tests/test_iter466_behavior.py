"""Iteration 466: `diff`'s help names its scan-document mode, and the clause gate folds runs.

Why these tests exist:

* `radar --help` described `diff` as comparing two register states only, and the
  `diff --exit-code` help listed exits 1/0/2-for-empty-baseline. A pair of `scan --json`
  documents is a documented `diff` mode (docs/CONSUMER_CONTRACT.md), and `--exit-code`
  over that pair is refused with exit 2. A CI author wiring the gate from `--help` had no
  way to learn either fact. Behaviors 1-5 pin the corrected help next to the behavior it
  describes, so the words and the exit code cannot drift apart unseen.
* The iter-465 clause gate turns a mandatory group alternation into an any-of clause.
  Its `(?i)` fold of the RUNS around that group (`list` in `(?i)list(?:foo|bar)`) had no
  test. With `_maximal_runs(pattern, False)` inside `_alternative_terms`, every iter-465
  node still passed, yet the three texts below stopped matching: PRESENT turned ABSENT.
  Behaviors 6-7 make that one-token edit go red.

NORM(x) = " ".join(x.split()), so phrases hold whatever width argparse wraps at.
"""

from __future__ import annotations

import pathlib
import re

import pytest

from agent_gap_radar import checks
from agent_gap_radar.cli import main

REPO = pathlib.Path(__file__).resolve().parents[1]
GAPS = REPO / "gaps"

#: The iter-382 sentence, which must stay verbatim; iter 466 only appends after it.
DIFF_SENTENCE = (
    "--exit-code exit 1 when the new state lost a record or reopened a gap, 0 when "
    "neither, 2 when the old side is an empty baseline, with an empty stdout; same "
    "document whenever it exits 0 or 1")

WIDTHS = (40, 200)

#: (pattern, one-line text) pairs that match only when the runs are case-folded with
#: Python's `(?i)` semantics: U+017F folds to `s`, U+0130 matches `i`.
FOLD_CELLS = [
    pytest.param(r"(?i)list(?:foo|bar)", "li\u017ftfoo\n", id="long-s-in-leading-run"),
    pytest.param(r"(?i)(?:foo|bar)_sid", "foo_\u017fid\n", id="long-s-in-trailing-run"),
    pytest.param(r"(?i)(?:foo|bar)_sid", "bar_s\u0130d\n", id="dotted-I-in-trailing-run"),
]


def norm(text: str) -> str:
    """Whitespace-normalised text: argparse's wrap width can no longer matter."""
    return " ".join(text.split())


def help_text(capsys: pytest.CaptureFixture[str], *argv: str) -> str:
    """Normalised `radar <argv> --help` stdout, asserting argparse's exit 0."""
    with pytest.raises(SystemExit) as exc:
        main([*argv, "--help"])
    assert exc.value.code == 0
    return norm(capsys.readouterr().out)


def diff_summary(text: str) -> str:
    """The `diff` entry of the top-level verb list, up to the next verb's entry."""
    start = text.index(" diff Report")
    return text[start:text.index(" taxonomy ", start)]


def exit_code_help(text: str) -> str:
    """The `--exit-code` option's help in normalised `radar diff --help` output."""
    return text[text.index("--exit-code exit 1"):]


# behaviors 1 and 4 -- top-level summary names both diff modes at any width
@pytest.mark.parametrize("columns", WIDTHS)
def test_top_level_diff_summary_names_scan_documents(
        capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch,
        columns: int) -> None:
    monkeypatch.setenv("COLUMNS", str(columns))
    summary = diff_summary(help_text(capsys))
    assert "register states" in summary
    assert "scan --json" in summary


# behaviors 2 and 4 -- the shipped iter-382 sentence survives verbatim
@pytest.mark.parametrize("columns", WIDTHS)
def test_diff_exit_code_help_keeps_shipped_sentence(
        capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch,
        columns: int) -> None:
    monkeypatch.setenv("COLUMNS", str(columns))
    assert DIFF_SENTENCE in help_text(capsys, "diff")


# behaviors 3 and 4 -- the same help states the scan-document refusal
@pytest.mark.parametrize("columns", WIDTHS)
def test_diff_exit_code_help_states_scan_document_refusal(
        capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch,
        columns: int) -> None:
    monkeypatch.setenv("COLUMNS", str(columns))
    option_help = exit_code_help(help_text(capsys, "diff"))
    assert "register pair only" in option_help
    assert "scan --exit-code --baseline" in option_help


@pytest.fixture
def scan_document(tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]) -> pathlib.Path:
    """A `scan --json` document of a one-file tmp target, written to disk."""
    root = tmp_path / "target"
    root.mkdir()
    (root / "a.py").write_text("print(1)\n", encoding="utf-8")
    assert main(["scan", str(root), "--gaps", str(GAPS), "--json"]) == 0
    document = tmp_path / "scan.json"
    document.write_text(capsys.readouterr().out, encoding="utf-8")
    return document


# behavior 5 -- the behavior the help now describes is unchanged
def test_scan_document_pair_refuses_exit_code(
        scan_document: pathlib.Path, capsys: pytest.CaptureFixture[str]) -> None:
    code = main(["diff", str(scan_document), str(scan_document), "--exit-code"])
    out, err = capsys.readouterr()
    assert code == 2
    assert out == ""
    lines = err.splitlines()
    assert len(lines) == 1
    assert lines[0].startswith("Error: --exit-code gates a register pair only")


def test_scan_document_pair_without_exit_code_exits_zero(
        scan_document: pathlib.Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["diff", str(scan_document), str(scan_document)]) == 0
    capsys.readouterr()


def _evaluate(tmp_path: pathlib.Path, pattern: str, text: str) -> checks.RuleHit:
    """One `content_matches` rule over a tmp target holding exactly `a.py`."""
    root = tmp_path / "target"
    root.mkdir()
    (root / "a.py").write_text(text, encoding="utf-8")
    rule = {"kind": "content_matches", "globs": ["**/*.py"], "pattern": pattern}
    return checks.evaluate(rule, root)


# behavior 6 -- the clause gate keeps files whose RUNS match only under (?i) folding
@pytest.mark.parametrize(("pattern", "text"), FOLD_CELLS)
def test_folded_run_still_matches(tmp_path: pathlib.Path, pattern: str, text: str) -> None:
    assert re.search(pattern, text)
    hit = _evaluate(tmp_path, pattern, text)
    assert hit.matched is True
    assert hit.locations == ["a.py:1"]


# behavior 7 -- the cells above go red when the runs stop being folded
@pytest.mark.parametrize(("pattern", "text"), FOLD_CELLS)
def test_unfolded_runs_lose_the_match(tmp_path: pathlib.Path,
                                      monkeypatch: pytest.MonkeyPatch,
                                      pattern: str, text: str) -> None:
    real = checks._maximal_runs
    monkeypatch.setattr(checks, "_maximal_runs", lambda alt, fold: real(alt, False))
    assert _evaluate(tmp_path, pattern, text).matched is False
