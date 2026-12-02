"""Iteration 445 behaviors: ``radar list`` accepts a repeated ``--layer`` and ranks the UNION once.

``radar list --layer A --layer B`` lists exactly the unfiltered listing's records whose layer
is A or B, in the unfiltered order (the union is ranked ONCE, never concatenated per layer),
and ``--json`` publishes ``"layer"`` as an array in taxonomy order. ``report``, ``prd`` and
``scan`` refuse two distinct ``--layer`` values with one ``Error:`` line (exit 2, empty
stdout) before any register or target is read; a repeated SAME value is byte-identical to a
single one on every verb.

Black-box: drives ``cli.main`` in-process with ``capsys``. Every oracle is DERIVED from the
whole-register document at test time; no gap id, count or order is hardcoded.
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

ORCH = "orchestration"
OBS = "observability"
EVAL = "eval-verification"


def _run(capsys: pytest.CaptureFixture[str], argv: list[str]) -> tuple[int, str, str]:
    capsys.readouterr()
    try:
        rc = main(argv)
    except SystemExit as exc:  # argparse exits
        rc = exc.code if isinstance(exc.code, int) else 2
    out, err = capsys.readouterr()
    return (rc if rc is not None else 0), out, err


def _layers_in_taxonomy_order(capsys: pytest.CaptureFixture[str]) -> list[str]:
    rc, out, err = _run(capsys, ["taxonomy", "--json"])
    assert rc == 0, err
    return list(json.loads(out)["layers"])


def _whole(capsys: pytest.CaptureFixture[str], *extra: str) -> dict:
    rc, out, err = _run(capsys, ["list", str(GAPS), "--json", *extra])
    assert rc == 0 and err == "", err
    return json.loads(out)


def _layer_of(capsys: pytest.CaptureFixture[str]) -> dict[str, str]:
    return {r["gap_id"]: r["layer"] for r in _whole(capsys)["records"]}


def _filtered(doc: dict, layers: set[str]) -> list[dict]:
    return [r for r in doc["records"] if r["layer"] in layers]


def _counts(records: list[dict]) -> dict[str, int]:
    below = sum(1 for r in records if r["below_floor"])
    return {"total": len(records), "ranked": len(records) - below, "below_floor": below}


# 1 ---------------------------------------------------------------------------------------
def test_b1_union_json_equals_filtered_whole(capsys: pytest.CaptureFixture[str]) -> None:
    rc, out, err = _run(capsys, ["list", str(GAPS), "--layer", ORCH, "--layer", OBS, "--json"])
    assert rc == 0
    assert err == ""
    doc = json.loads(out)
    expect = _filtered(_whole(capsys), {ORCH, OBS})
    assert {r["layer"] for r in expect} == {ORCH, OBS}, "fixture premise: both layers populated"
    assert doc["records"] == expect
    assert doc["counts"] == _counts(expect)
    obs_only = _filtered(_whole(capsys), {OBS})
    assert doc["records"] != obs_only, "last-wins regression: only the last layer kept"


# 2 ---------------------------------------------------------------------------------------
def test_b2_layer_key_is_taxonomy_ordered_array_and_argv_order_free(
    capsys: pytest.CaptureFixture[str],
) -> None:
    order = _layers_in_taxonomy_order(capsys)
    assert order.index(ORCH) < order.index(OBS)
    rc1, out1, _ = _run(capsys, ["list", str(GAPS), "--layer", ORCH, "--layer", OBS, "--json"])
    rc2, out2, err2 = _run(capsys, ["list", str(GAPS), "--layer", OBS, "--layer", ORCH, "--json"])
    assert rc1 == rc2 == 0 and err2 == ""
    assert out1 == out2
    doc = json.loads(out1)
    assert doc["layer"] == [ORCH, OBS]
    assert list(doc) == list(_whole(capsys))  # every top-level key, same position
    # three layers given out of order still come back in taxonomy order
    rc3, out3, _ = _run(
        capsys, ["list", str(GAPS), "--layer", OBS, "--layer", EVAL, "--layer", ORCH, "--json"]
    )
    assert rc3 == 0
    assert json.loads(out3)["layer"] == [x for x in order if x in {ORCH, OBS, EVAL}]


# 3 ---------------------------------------------------------------------------------------
@pytest.mark.parametrize("json_flag", [[], ["--json"]])
def test_b3_single_distinct_value_unchanged(
    capsys: pytest.CaptureFixture[str], json_flag: list[str]
) -> None:
    rc1, once, e1 = _run(capsys, ["list", str(GAPS), "--layer", OBS, *json_flag])
    rc2, twice, e2 = _run(capsys, ["list", str(GAPS), "--layer", OBS, "--layer", OBS, *json_flag])
    assert rc1 == rc2 == 0 and e1 == e2 == ""
    assert once == twice
    assert once.endswith("\n") and not once.endswith("\n\n")
    if json_flag:
        doc = json.loads(once)
        assert doc["layer"] == OBS
        assert doc["records"] == _filtered(_whole(capsys), {OBS})
        assert _whole(capsys)["layer"] is None


# 4 ---------------------------------------------------------------------------------------
def test_b4_text_union_is_filtered_unfiltered_lines(capsys: pytest.CaptureFixture[str]) -> None:
    layer_of = _layer_of(capsys)
    rc, whole, err = _run(capsys, ["list", str(GAPS)])
    assert rc == 0 and err == ""
    rc, out, err = _run(capsys, ["list", str(GAPS), "--layer", ORCH, "--layer", OBS])
    assert rc == 0 and err == ""
    assert out.endswith("\n") and not out.endswith("\n\n")
    expect = [
        ln for ln in whole.splitlines() if layer_of.get(ln.split(" ", 1)[0]) in {ORCH, OBS}
    ]
    assert expect, "fixture premise"
    assert out.splitlines() == expect


# 5 ---------------------------------------------------------------------------------------
def test_b5_consumer_three_layer_top_five(capsys: pytest.CaptureFixture[str]) -> None:
    layers = {ORCH, EVAL, OBS}
    rc, out, err = _run(
        capsys,
        ["list", str(GAPS), "--layer", ORCH, "--layer", EVAL, "--layer", OBS, "--json"],
    )
    assert rc == 0 and err == ""
    got = [r["gap_id"] for r in json.loads(out)["records"] if not r["below_floor"]][:5]
    want = [r["gap_id"] for r in _filtered(_whole(capsys), layers) if not r["below_floor"]][:5]
    assert len(want) == 5
    assert got == want
    # the naive consumer workaround (concatenate per-layer calls) is NOT the same answer
    concat: list[str] = []
    for layer in (ORCH, EVAL, OBS):
        concat += [r["gap_id"] for r in _whole(capsys, "--layer", layer)["records"]
                   if not r["below_floor"]]
    assert concat[:5] != want, "premise: union ranking differs from per-layer concatenation"


# 6 ---------------------------------------------------------------------------------------
def test_b6_never_drop_under_union_high_floor(capsys: pytest.CaptureFixture[str]) -> None:
    rc, out, err = _run(
        capsys, ["list", str(GAPS), "--layer", ORCH, "--layer", OBS, "--floor", "6", "--json"]
    )
    assert rc == 0 and err == ""
    doc = json.loads(out)
    union_ids = [r["gap_id"] for r in _filtered(_whole(capsys, "--floor", "6"), {ORCH, OBS})]
    assert [r["gap_id"] for r in doc["records"]] == union_ids
    assert union_ids
    assert all(r["below_floor"] is True for r in doc["records"])
    assert doc["counts"]["total"] == doc["counts"]["below_floor"] == len(union_ids)
    assert doc["counts"]["ranked"] == 0


# 7 ---------------------------------------------------------------------------------------
def test_b7_match_composes_as_and(capsys: pytest.CaptureFixture[str]) -> None:
    rc, out, err = _run(
        capsys,
        ["list", str(GAPS), "--layer", ORCH, "--layer", OBS, "--match", "context", "--json"],
    )
    assert rc == 0 and err == ""
    doc = json.loads(out)
    expect = _filtered(_whole(capsys, "--match", "context"), {ORCH, OBS})
    assert expect, "fixture premise: some union record matches 'context'"
    assert doc["records"] == expect
    keys = list(doc)
    assert keys[keys.index("layer") + 1] == "match"
    assert doc["match"] == "context"


# 8 ---------------------------------------------------------------------------------------
@pytest.mark.parametrize(
    "layers,bad",
    [([ORCH, "nope"], "nope"), (["nope", ORCH], "nope"), ([ORCH, "zz1", "zz2"], "zz1")],
)
def test_b8_unknown_value_anywhere_refused(
    capsys: pytest.CaptureFixture[str], layers: list[str], bad: str
) -> None:
    vocab = ", ".join(_layers_in_taxonomy_order(capsys))
    argv = ["list", str(GAPS)]
    for layer in layers:
        argv += ["--layer", layer]
    rc, out, err = _run(capsys, argv)
    assert rc == 2
    assert out == ""
    assert err == f"Error: unknown layer '{bad}'; the layer vocabulary is closed: {vocab}\n"


# 9 ---------------------------------------------------------------------------------------
def _refusal(verb: str, values: list[str]) -> str:
    return (
        f"Error: --layer takes one value for radar {verb}; only radar list accepts it repeated "
        f"(got: {', '.join(values)})\n"
    )


@pytest.mark.parametrize("verb", ["report", "prd", "scan"])
@pytest.mark.parametrize("order", [[ORCH, OBS], [OBS, ORCH]])
def test_b9_other_verbs_refuse_two_distinct(
    capsys: pytest.CaptureFixture[str], tmp_path: pathlib.Path, verb: str, order: list[str]
) -> None:
    target = tmp_path / "T"
    target.mkdir()
    (target / "a.py").write_text("x = 1\n", encoding="utf-8")
    flags = ["--layer", order[0], "--layer", order[1]]
    if verb == "scan":
        argvs = [["scan", str(target), "--gaps", str(GAPS), *flags],
                 ["scan", str(tmp_path / "missing"), "--gaps", str(tmp_path / "nogaps"), *flags]]
    else:
        argvs = [[verb, str(GAPS), *flags], [verb, str(tmp_path / "nonexistent"), *flags]]
    for argv in argvs:
        rc, out, err = _run(capsys, argv)
        assert rc == 2, argv
        assert out == ""
        assert err == _refusal(verb, order), argv


def test_b9_duplicates_collapse_in_refusal_argv_order(capsys: pytest.CaptureFixture[str]) -> None:
    rc, out, err = _run(
        capsys, ["report", str(GAPS), "--layer", OBS, "--layer", ORCH, "--layer", OBS]
    )
    assert rc == 2 and out == ""
    assert err == _refusal("report", [OBS, ORCH])


# 10 --------------------------------------------------------------------------------------
@pytest.mark.parametrize("verb", ["report", "prd", "scan"])
def test_b10_repeated_same_value_byte_identical(
    capsys: pytest.CaptureFixture[str], tmp_path: pathlib.Path, verb: str
) -> None:
    if verb == "scan":
        target = tmp_path / "T"
        target.mkdir()
        (target / "a.py").write_text("x = 1\n", encoding="utf-8")
        base = ["scan", str(target), "--gaps", str(GAPS)]
    else:
        base = [verb, str(GAPS)]
    once = _run(capsys, [*base, "--layer", OBS])
    twice = _run(capsys, [*base, "--layer", OBS, "--layer", OBS])
    assert once[1], "premise: the single-value run emits a document"
    assert once == twice


# 11 --------------------------------------------------------------------------------------
def test_b11_help_and_contract_document_repetition(capsys: pytest.CaptureFixture[str]) -> None:
    rc, out, _ = _run(capsys, ["list", "--help"])
    assert rc == 0
    assert "repeated" in " ".join(out.split())
    text = CONTRACT.read_text(encoding="utf-8")
    rows = {
        verb: next(ln for ln in text.splitlines() if ln.startswith(f"| `radar {verb} "))
        for verb in ("list", "report", "prd", "scan")
    }
    assert "repeated" in rows["list"]
    assert "array" in rows["list"] and "taxonomy order" in rows["list"]
    for verb in ("report", "prd", "scan"):
        assert (
            f"--layer takes one value for radar {verb}; only radar list accepts it repeated"
            in rows[verb]
        ), verb
