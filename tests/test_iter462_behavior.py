"""Iteration 462 behaviors: a single-valued option typed twice with two DISTINCT values is refused.

`pm.md` (row 183): argparse's ``store`` keeps the LAST value silently, so
``scan --floor 9 --floor 1`` gated at floor 1. Every optional single-valued option of
``list``, ``report``, ``prd`` and ``scan`` now refuses two distinct values with one
``Error:`` line (exit 2, empty stdout) before anything is read; the same value typed twice
stays accepted and byte-identical to typing it once.

BLACK-BOX, AND THE ISOLATION CONTRACT IS HONORED: every expectation comes from ``pm.md``
and is measured by driving ``cli.main`` in-process (``capsys``) and by enumerating the
public ``cli.build_parser()``. Nothing was read from ``src/``, the engineer's or reviewer's
notes, or any diff. The single-valued set is enumerated from the parser by SEMANTICS
(an optional ``--`` action taking one value per occurrence, not an append), never by the
action's class name, so the test does not depend on how the refusal is implemented.
"""

from __future__ import annotations

import argparse
import pathlib
import sys

import pytest

from agent_gap_radar.cli import build_parser, main

TESTS = pathlib.Path(__file__).resolve().parent
REPO = TESTS.parent
GAPS = REPO / "gaps"
CONTRACT = REPO / "docs" / "CONSUMER_CONTRACT.md"

sys.path.insert(0, str(TESTS))
from _surface_inventory import EXPECTED_ARGUMENTS  # noqa: E402

VERBS = ("list", "report", "prd", "scan")

EXPECTED_SET = {
    ("list", "--floor"), ("list", "--match"), ("list", "--near"),
    ("report", "--floor"), ("report", "--match"),
    ("prd", "--gap"), ("prd", "--floor"), ("prd", "--project"), ("prd", "--match"),
    ("prd", "--from-scan"), ("prd", "--near"),
    ("scan", "--gaps"), ("scan", "--gap"), ("scan", "--match"), ("scan", "--floor"),
    ("scan", "--baseline"), ("scan", "--name"), ("scan", "--closes"),
}

CONTRACT_SENTENCE = (
    "A single-valued option typed twice with two distinct values is refused with exit 2 "
    "before anything is read; the same value typed twice is accepted and is "
    "byte-identical to typing it once."
)

MISSING_TARGET = "/nonexistent-462"


def _run(capsys: pytest.CaptureFixture[str], argv: list[str]) -> tuple[int, str, str]:
    capsys.readouterr()
    try:
        rc = main(argv)
    except SystemExit as exc:  # argparse exits
        rc = exc.code if isinstance(exc.code, int) else 2
    out, err = capsys.readouterr()
    return (rc if rc is not None else 0), out, err


def _subparsers() -> dict[str, argparse.ArgumentParser]:
    parser = build_parser()
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            return dict(action.choices)
    raise AssertionError("build_parser() has no subcommands")


def _single_valued() -> list[tuple[str, str, argparse.Action]]:
    subs = _subparsers()
    found: list[tuple[str, str, argparse.Action]] = []
    for verb in VERBS:
        for action in subs[verb]._actions:
            longs = [o for o in action.option_strings if o.startswith("--")]
            if not longs:
                continue  # positional
            if action.nargs is not None:
                continue  # store_true / help (nargs=0) or multi-valued
            if isinstance(action, (argparse._AppendAction, argparse._AppendConstAction)):
                continue  # --layer / --after / --exclude
            found.append((verb, longs[0], action))
    return found


SET = _single_valued()


def _values(action: argparse.Action) -> tuple[str, str, str, str]:
    """Two raw values that convert cleanly, plus their expected str() renders."""
    if action.type is int:
        return "9", "1", "9", "1"
    return "alpha-462", "beta-462", "alpha-462", "beta-462"


def _prefix(verb: str, tmp_path: pathlib.Path) -> list[str]:
    return [verb, str(tmp_path)] if verb == "scan" else [verb]


def _err(opt: str, verb: str, *got: str) -> str:
    return f"Error: {opt} takes one value for radar {verb} (got: {', '.join(got)})\n"


# 1 ---------------------------------------------------------------------------------------
def test_b1_scan_floor_refused(capsys, tmp_path) -> None:
    rc, out, err = _run(capsys, ["scan", str(tmp_path), "--floor", "9", "--floor", "1", "--json"])
    assert rc == 2
    assert out == ""
    assert err == _err("--floor", "scan", "9", "1")
    assert "usage" not in err.lower() and "Traceback" not in err


# 2 ---------------------------------------------------------------------------------------
def test_b2_prd_gap_refused(capsys) -> None:
    rc, out, err = _run(capsys, ["prd", "--gap", "GAP-001", "--gap", "GAP-002"])
    assert (rc, out, err) == (2, "", _err("--gap", "prd", "GAP-001", "GAP-002"))


# 3 ---------------------------------------------------------------------------------------
def test_b3_list_match_refused(capsys) -> None:
    rc, out, err = _run(capsys, ["list", "--match", "tenant", "--match", "zzzz"])
    assert (rc, out, err) == (2, "", _err("--match", "list", "tenant", "zzzz"))


# 4 ---------------------------------------------------------------------------------------
def test_b4_enumeration_is_exactly_the_18_pairs() -> None:
    # 17 at iteration 462; iteration 467 added `("prd", "--near")`.
    pairs = [(verb, opt) for verb, opt, _ in SET]
    assert len(pairs) == len(set(pairs)) == 18, pairs
    assert set(pairs) == EXPECTED_SET


@pytest.mark.parametrize(("verb", "opt", "action"), SET, ids=[f"{v}{o}" for v, o, _ in SET])
def test_b4_every_single_valued_option_refuses_distinct_repeat(
    capsys, tmp_path, verb, opt, action
) -> None:
    a, b, ra, rb = _values(action)
    rc, out, err = _run(capsys, [*_prefix(verb, tmp_path), opt, a, opt, b])
    assert (rc, out, err) == (2, "", _err(opt, verb, ra, rb))


# 5 ---------------------------------------------------------------------------------------
def test_b5_scan_gaps_missing_paths_refused_before_read(capsys) -> None:
    rc, out, err = _run(capsys, ["scan", MISSING_TARGET, "--gaps", "/nope1", "--gaps", "/nope2"])
    assert (rc, out, err) == (2, "", _err("--gaps", "scan", "/nope1", "/nope2"))


@pytest.mark.parametrize(
    ("verb", "opt"),
    [("prd", "--from-scan"), ("scan", "--baseline"), ("scan", "--closes")],
)
def test_b5_missing_file_options_refused_before_read(capsys, verb, opt) -> None:
    prefix = [verb, MISSING_TARGET] if verb == "scan" else [verb, "/nope-gaps-462"]
    rc, out, err = _run(capsys, [*prefix, opt, "/nope-a-462", opt, "/nope-b-462"])
    assert (rc, out, err) == (2, "", _err(opt, verb, "/nope-a-462", "/nope-b-462"))


# 6 ---------------------------------------------------------------------------------------
def test_b6_got_list_is_distinct_first_seen(capsys) -> None:
    rc, out, err = _run(capsys, ["list", "--floor", "9", "--floor", "1", "--floor", "9"])
    assert (rc, out, err) == (2, "", _err("--floor", "list", "9", "1"))


def test_b6_got_list_renders_converted_value(capsys) -> None:
    rc, out, err = _run(capsys, ["list", "--floor", "07", "--floor", "1"])
    assert (rc, out, err) == (2, "", _err("--floor", "list", "7", "1"))


def test_b6_three_distinct_values_all_listed(capsys) -> None:
    argv = ["list", "--match", "c", "--match", "a", "--match", "b", "--match", "a"]
    rc, out, err = _run(capsys, argv)
    assert (rc, out, err) == (2, "", _err("--match", "list", "c", "a", "b"))


# 7 ---------------------------------------------------------------------------------------
def test_b7_equals_spelling_counts(capsys) -> None:
    spaced = _run(capsys, ["list", "--floor", "9", "--floor", "1"])
    equals = _run(capsys, ["list", "--floor=9", "--floor", "1"])
    assert equals == spaced == (2, "", _err("--floor", "list", "9", "1"))


# 8 ---------------------------------------------------------------------------------------
def test_b8_list_floor_identical_repeat(capsys) -> None:
    once = _run(capsys, ["list", "--floor", "3"])
    assert once[0] == 0 and once[1].endswith("\n"), once
    assert _run(capsys, ["list", "--floor", "3", "--floor", "3"]) == once
    assert _run(capsys, ["list", "--floor", "03", "--floor", "3"]) == once


def test_b8_prd_gap_identical_repeat(capsys) -> None:
    once = _run(capsys, ["prd", "--gap", "GAP-002"])
    assert once[0] == 0 and once[1], once
    assert _run(capsys, ["prd", "--gap", "GAP-002", "--gap", "GAP-002"]) == once


def test_b8_scan_floor_identical_repeat(capsys, tmp_path) -> None:
    (tmp_path / "a.py").write_text("x = 1\n", encoding="utf-8")
    once = _run(capsys, ["scan", str(tmp_path), "--floor", "3", "--json"])
    assert once[1].strip().startswith("{"), once
    twice = _run(capsys, ["scan", str(tmp_path), "--floor", "3", "--floor", "3", "--json"])
    assert twice == once


# 9 ---------------------------------------------------------------------------------------
def test_b9_single_use_differs_from_refusal(capsys) -> None:
    # The existing suite pins single-use bytes; here: a single value per option is NOT refused.
    for floor in ("9", "1"):
        rc, out, err = _run(capsys, ["list", "--floor", floor])
        assert rc == 0 and "takes one value" not in err, (floor, err)
        assert out.endswith("\n") and not out.endswith("\n\n")


# 10 --------------------------------------------------------------------------------------
def test_b10_append_options_still_accept_distinct_repeats(capsys, tmp_path) -> None:
    rc, _, err = _run(capsys, ["prd", "--after", "F1", "--after", "F2"])
    assert "takes one value" not in err, err
    rc, out, err = _run(capsys, ["scan", str(tmp_path), "--exclude", "A", "--exclude", "B", "--json"])
    assert rc == 0 and "takes one value" not in err and out.strip().startswith("{"), err
    rc, out, err = _run(
        capsys, ["list", "--layer", "orchestration", "--layer", "observability"]
    )
    assert rc == 0 and err == "" and out, err


@pytest.mark.parametrize("verb", ["report", "prd", "scan"])
def test_b10_layer_refusal_text_unchanged(capsys, tmp_path, verb) -> None:
    argv = [*_prefix(verb, tmp_path), "--layer", "orchestration", "--layer", "observability"]
    rc, out, err = _run(capsys, argv)
    expected = (
        f"Error: --layer takes one value for radar {verb}; only radar list accepts it "
        "repeated (got: orchestration, observability)\n"
    )
    assert (rc, out, err) == (2, "", expected)


def test_b10_json_twice_still_accepted(capsys) -> None:
    once = _run(capsys, ["list", "--json"])
    assert once[0] == 0
    assert _run(capsys, ["list", "--json", "--json"]) == once


# 11 --------------------------------------------------------------------------------------
def test_b11_set_rows_match_unedited_inventory() -> None:
    for verb, opt, action in SET:
        row = (action.dest, sorted(action.option_strings), action.required,
               action.default, action.nargs)
        assert row in [tuple(r) for r in EXPECTED_ARGUMENTS[verb]], (verb, opt, row)


def test_b11_help_still_renders(capsys) -> None:
    for verb in VERBS:
        rc, out, err = _run(capsys, [verb, "--help"])
        assert rc == 0 and err == "" and out.startswith("usage:"), (verb, err)


# 12 --------------------------------------------------------------------------------------
def test_b12_contract_states_the_rule() -> None:
    lines = CONTRACT.read_text(encoding="utf-8").splitlines()
    assert any(CONTRACT_SENTENCE in line for line in lines)
