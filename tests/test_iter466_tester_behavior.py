"""Iteration 466, tester-side black-box checks.

Written from the spec's Expected Behaviors only (no implementation source read):

* ``radar --help`` names BOTH ``diff`` modes (register states and ``scan --json``
  documents) in the ``diff`` summary, at every terminal width.
* ``radar diff --help`` keeps the shipped ``--exit-code`` sentence verbatim and
  appends the scan-document refusal (``register pair only`` ...
  ``scan --exit-code --baseline``).
* The refusal itself is unchanged: two identical ``scan --json`` documents with
  ``--exit-code`` exit 2 with an empty stdout and one ``Error:`` line.
* Ride-along (operator pin 2026-12-11): the clause gate's ``(?i)`` fold of RUNS
  admits ``liſtfoo`` / ``foo_ſid`` / ``bar_sİd``, and the cells go red when the
  run extraction is forced to ``fold=False``.

Ship-hazard notes: no sha, no line-number locator, no wall-clock bound, no
optional extra. Help is read from a fresh subprocess so ``COLUMNS`` really
reaches argparse's wrapper. All targets are tmp dirs; nothing touches the network.
"""

from __future__ import annotations

import os
import pathlib
import re
import subprocess
import sys

import pytest

from agent_gap_radar import checks
from agent_gap_radar.cli import main

DIFF_SENTENCE = (
    "exit 1 when the new state lost a record or reopened a gap, 0 when neither, "
    "2 when the old side is an empty baseline, with an empty stdout; same document "
    "whenever it exits 0 or 1"
)
WIDTHS = (20, 40, 60, 80, 120, 200)

RIDE_ALONG = (
    ("(?i)list(?:foo|bar)", "li\u017ftfoo\n"),
    ("(?i)(?:foo|bar)_sid", "foo_\u017fid\n"),
    ("(?i)(?:foo|bar)_sid", "bar_s\u0130d\n"),
)


def norm(text: str) -> str:
    return " ".join(text.split())


def help_text(*argv: str, columns: int) -> str:
    env = dict(os.environ)
    env["COLUMNS"] = str(columns)
    env.pop("LINES", None)
    proc = subprocess.run(
        [sys.executable, "-m", "agent_gap_radar.cli", *argv, "--help"],
        capture_output=True,
        text=True,
        env=env,
        timeout=120,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stderr == ""
    assert proc.stdout.endswith("\n") and not proc.stdout.endswith("\n\n")
    return norm(proc.stdout)


def diff_summary(top: str) -> str:
    """The text of the ``diff`` entry in the normalised top-level help."""
    end = top.index(" taxonomy ", top.rindex(" diff "))
    return top[top.rindex(" diff ", 0, end) + len(" diff "):end]


def exit_code_help(diff_help: str) -> str:
    """The text of the ``--exit-code`` option entry in normalised ``diff --help``."""
    # The FIRST ``--exit-code `` after ``options:`` is the option itself; the
    # appended refusal names ``scan --exit-code --baseline`` later on.
    start = diff_help.index("--exit-code ", diff_help.index("options:"))
    return diff_help[start + len("--exit-code "):]


# -- behaviours 1 and 4: top-level summary names both modes ------------------


@pytest.mark.parametrize("columns", WIDTHS)
def test_b1_diff_summary_names_register_states_and_scan_documents(columns: int) -> None:
    summary = diff_summary(help_text(columns=columns))
    assert "register states" in summary, summary
    assert "scan --json" in summary, summary


def test_b1_summary_is_scoped_to_the_diff_entry_only() -> None:
    top = help_text(columns=200)
    # The phrase belongs to diff's entry, not to scan's or anybody else's.
    assert top.count("scan --json documents") == 1, top
    scan_entry = top[top.rindex(" scan ", 0, top.rindex(" diff ")):top.rindex(" diff ")]
    assert "register states" not in scan_entry


# -- behaviours 2, 3 and 4: --exit-code keeps the sentence, appends the refusal --


@pytest.mark.parametrize("columns", WIDTHS)
def test_b2_exit_code_help_keeps_the_shipped_sentence_first(columns: int) -> None:
    entry = exit_code_help(help_text("diff", columns=columns))
    assert entry.startswith(DIFF_SENTENCE), entry


@pytest.mark.parametrize("columns", WIDTHS)
def test_b3_exit_code_help_states_the_scan_document_refusal(columns: int) -> None:
    entry = exit_code_help(help_text("diff", columns=columns))
    tail = entry[len(DIFF_SENTENCE):]
    # Appended AFTER the shipped sentence, never spliced into it.
    assert "register pair only" in tail, entry
    assert "scan --exit-code --baseline" in tail, entry
    assert tail.index("register pair only") < tail.index("scan --exit-code --baseline")


def test_b3_help_and_error_agree_on_the_gate_name(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The help's named alternative is the one the refusal error names."""
    a = _scan_doc(tmp_path, capsys)
    code = main(["diff", str(a), str(a), "--exit-code"])
    _, err = capsys.readouterr()
    assert code == 2
    entry = exit_code_help(help_text("diff", columns=200))
    assert "scan --exit-code --baseline" in err
    assert "scan --exit-code --baseline" in entry


# -- behaviour 5: the refusal itself is unchanged ----------------------------


def _scan_doc(tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]) -> pathlib.Path:
    target = tmp_path / "target"
    target.mkdir()
    (target / "a.py").write_text("print('hello')\n", encoding="utf-8")
    capsys.readouterr()
    code = main(["scan", str(target), "--json"])
    out, err = capsys.readouterr()
    assert code == 0, err
    doc = tmp_path / "a.json"
    doc.write_text(out, encoding="utf-8")
    return doc


def test_b5_scan_document_pair_with_exit_code_is_refused(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    a = _scan_doc(tmp_path, capsys)
    code = main(["diff", str(a), str(a), "--exit-code"])
    out, err = capsys.readouterr()
    assert code == 2
    assert out == ""
    lines = err.splitlines()
    assert len(lines) == 1, err
    assert lines[0].startswith("Error: --exit-code gates a register pair only"), err


def test_b5_same_pair_without_exit_code_exits_zero(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    a = _scan_doc(tmp_path, capsys)
    code = main(["diff", str(a), str(a)])
    out, err = capsys.readouterr()
    assert code == 0, err
    assert err == ""
    assert out.endswith("\n") and not out.endswith("\n\n")


# -- behaviours 6 and 7: ride-along, (?i) fold of runs -----------------------


def _clear_checks_caches() -> None:
    """Drop any memoised term/compile caches so live and mutant never share results."""
    for value in vars(checks).values():
        clear = getattr(value, "cache_clear", None)
        if callable(clear):
            clear()


def _evaluate(root: pathlib.Path, pattern: str, text: str) -> checks.RuleHit:
    root.mkdir()
    (root / "a.py").write_text(text, encoding="utf-8")
    rule = {"kind": "content_matches", "globs": ["**/*.py"], "pattern": pattern}
    return checks.evaluate(rule, root)


@pytest.mark.parametrize(("pattern", "text"), RIDE_ALONG, ids=["long-s-run", "long-s-sid", "dotted-I-sid"])
def test_b6_fold_of_runs_matches_through_the_engine(
    tmp_path: pathlib.Path, pattern: str, text: str
) -> None:
    assert re.search(pattern, text), "fixture: Python's re must match this text"
    _clear_checks_caches()
    hit = _evaluate(tmp_path / "t", pattern, text)
    assert hit.matched is True
    assert hit.locations == ["a.py:1"]


@pytest.mark.parametrize(
    ("pattern", "text"),
    (("(?i)list(?:foo|bar)", "lisxfoo\n"), ("(?i)(?:foo|bar)_sid", "baz_sid\n")),
    ids=["no-run", "no-alt"],
)
def test_b6_negative_controls_stay_unmatched(
    tmp_path: pathlib.Path, pattern: str, text: str
) -> None:
    assert not re.search(pattern, text)
    _clear_checks_caches()
    hit = _evaluate(tmp_path / "t", pattern, text)
    assert hit.matched is False
    assert hit.locations == []


def test_b7_unfolded_runs_mutant_turns_every_cell_red(
    tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    real = checks._maximal_runs
    _clear_checks_caches()
    live = [_evaluate(tmp_path / f"live{i}", p, t).matched for i, (p, t) in enumerate(RIDE_ALONG)]
    assert live == [True, True, True]

    monkeypatch.setattr(checks, "_maximal_runs", lambda alt, fold: real(alt, False))
    _clear_checks_caches()
    try:
        mutant = [
            _evaluate(tmp_path / f"mut{i}", p, t).matched for i, (p, t) in enumerate(RIDE_ALONG)
        ]
    finally:
        monkeypatch.undo()
        _clear_checks_caches()
    assert mutant == [False, False, False]
