"""Iteration 442: the keys of the `sourceGap.check` object are published, two-way.

`docs/CONSUMER_CONTRACT.md` listed the prd payload's five top-level keys and the eight
`sourceGap` keys, then stopped at `check` -- yet radar's own closure gate (`scan
--closes`) reads `sourceGap.check.closure.verdict`, so a shipped consumer read a key the
contract never named. This module DERIVES the expected key set from the emitter's own
bytes over every register record, with and without `--with-fixtures`, and compares it
in both directions with the first paragraph of the new subsection.

Structural notes, so this file cannot lie later:

* **No key list is the oracle.** The derived set comes from 240 emitted documents; the
  only literals are the premise names `closure` and `verdict`, which the closure gate
  itself reads.
* **The collector is pure over text**, so the mutation controls (a removed key, an
  added key, a removed heading) run against the same functions the live check uses.
* **Fixture maps are never descended into**: their keys are file paths, not contract.
* Everything runs in-process through `agent_gap_radar.cli.main`; no subprocess loop.
  `registry.load_all` is memoized for the 240-document build only, and a premise test
  rebuilds one record per detectability unmemoized and requires identical bytes.
  No absolute machine path appears here; the repo root is derived from `__file__`.
"""

from __future__ import annotations

import contextlib
import io
import json
import pathlib
import re

import pytest

from agent_gap_radar import registry
from agent_gap_radar.cli import main

REPO = pathlib.Path(__file__).resolve().parent.parent
CONTRACT = REPO / "docs" / "CONSUMER_CONTRACT.md"
GAPS = REPO / "gaps"

HEADING_PREFIX = "### The sourceGap.check object"
PREVIOUS_HEADING = "### The sourceGap object -- the eight inner keys, published"
NEXT_HEADING = "## `radar ingest`"
IDENT = re.compile(r"[A-Za-z][A-Za-z0-9_]*")
VERB_SPAN = re.compile(r"`radar [a-z]+")


# --------------------------------------------------------------------------- emitter side


def _run(argv: list[str]) -> tuple[int, str]:
    """Drive the public entry point in-process and capture stdout."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        rc = main(argv)
    return rc, out.getvalue()


def _gap_ids() -> list[str]:
    ids = sorted({p.name[:7] for p in GAPS.glob("GAP-*.json")})
    assert ids, "premise: the register holds records"
    return ids


def _memo_load_all(real):
    """A `load_all` that parses each register once per module, not 480 times.

    Every `prd` call re-reads all records twice; over 240 documents that alone took
    ~40 s under a loaded host. The memo only elides re-reading unchanged files, and
    `test_premise_the_memo_is_transparent` proves the bytes are unchanged by it.
    """
    memo: dict[str, list] = {}

    def load_all(directory):
        key = str(directory)
        if key not in memo:
            memo[key] = real(directory)
        return list(memo[key])

    return load_all


@pytest.fixture(scope="module")
def docs() -> dict[tuple[str, bool], str]:
    """`{(gap id, with_fixtures): emitted prd text}` for every record, both prd shapes."""
    out: dict[tuple[str, bool], str] = {}
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(registry, "load_all", _memo_load_all(registry.load_all))
        for gid in _gap_ids():
            for fixtures in (False, True):
                rc, text = _run(_prd_argv(gid, fixtures))
                assert rc == 0, (gid, fixtures, rc)
                out[(gid, fixtures)] = text
    return out


@pytest.fixture(scope="module")
def checks(docs) -> list[dict]:
    """Every emitted `sourceGap.check` object."""
    return [json.loads(text)["sourceGap"]["check"] for text in docs.values()]


def _prd_argv(gid: str, fixtures: bool) -> list[str]:
    return ["prd", str(GAPS), "--gap", gid] + (["--with-fixtures"] if fixtures else [])


def derived_keys(checks) -> set[str]:
    """Key names of `check`, its sample, its closure and the closure rule -- no deeper."""
    keys: set[str] = set()
    for check in checks:
        keys |= set(check)
        for inner in (check.get("reproductionSample"), check["closure"].get("rule"),
                      check["closure"]):
            if isinstance(inner, dict):
                keys |= set(inner)
    return keys


# --------------------------------------------------------------------------- contract side


def check_section(text: str) -> str:
    """The subsection from its heading to the next heading, or fail loudly."""
    lines = text.splitlines(keepends=True)
    hits = [i for i, ln in enumerate(lines) if ln.startswith(HEADING_PREFIX)]
    assert len(hits) == 1, f"expected exactly one {HEADING_PREFIX!r} heading, found {len(hits)}"
    start = hits[0]
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("#")),
               len(lines))
    return "".join(lines[start:end])


def paragraphs(section: str) -> list[str]:
    """The subsection's paragraphs, heading excluded."""
    body = section.split("\n", 1)[1]
    return [p for p in re.split(r"\n[ \t]*\n", body) if p.strip()]


def spans(chunk: str) -> list[str]:
    return re.findall(r"`([^`\n]+)`", chunk)


def ident_spans(chunk: str) -> set[str]:
    return {s for s in spans(chunk) if IDENT.fullmatch(s)}


def published_keys(text: str) -> set[str]:
    """The enumeration paragraph's identifier spans; empty would be a defect, not a pass."""
    paras = paragraphs(check_section(text))
    assert paras, "the subsection has no paragraphs"
    keys = ident_spans(paras[0])
    assert keys, "the enumeration paragraph names no key"
    return keys


def compare(derived: set[str], published: set[str]) -> tuple[set[str], set[str]]:
    """`(missing from the contract, named but never emitted)`."""
    return derived - published, published - derived


def _contract() -> str:
    return CONTRACT.read_text(encoding="utf-8")


# --------------------------------------------------------------------------- B1


def test_b1_one_heading_placed_between_the_source_gap_and_ingest_sections():
    text = _contract()
    lines = text.splitlines()
    hits = [i for i, ln in enumerate(lines) if ln.startswith(HEADING_PREFIX)]
    assert len(hits) == 1, hits
    prev = lines.index(PREVIOUS_HEADING)
    nxt = next(i for i, ln in enumerate(lines) if ln.startswith(NEXT_HEADING))
    assert prev < hits[0] < nxt
    assert not VERB_SPAN.search(lines[hits[0]]), lines[hits[0]]


# --------------------------------------------------------------------------- B2 / B3


def test_premise_the_memo_is_transparent(docs, checks):
    """One record per detectability, both shapes, rebuilt UNMEMOIZED: same bytes."""
    by_kind: dict[str, str] = {}
    for (gid, _), check in zip(docs, checks):
        by_kind.setdefault(check["detectability"], gid)
    picks = set(by_kind.values()) | {_gap_ids()[-1]}
    for gid in sorted(picks):
        for fixtures in (False, True):
            assert _run(_prd_argv(gid, fixtures)) == (0, docs[(gid, fixtures)]), (gid, fixtures)


def test_b2_the_derived_set_is_non_empty_and_carries_the_gate_keys(docs, checks):
    keys = derived_keys(checks)
    assert len(docs) == 2 * len(_gap_ids())
    assert {"closure", "verdict"} <= keys, keys


def test_b3_the_enumeration_paragraph_equals_the_derived_set_both_ways(checks):
    missing, extra = compare(derived_keys(checks), published_keys(_contract()))
    assert not missing, f"emitted but not published: {sorted(missing)}"
    assert not extra, f"published but never emitted: {sorted(extra)}"


# --------------------------------------------------------------------------- B4


def test_b4_check_level_keys_appear_in_emitted_order(checks):
    manual = [c for c in checks if c["detectability"] == "manual"]
    assert manual, "premise: a manual record exists"
    order = list(manual[0])
    assert "manualQuestion" in order and "closure" in order
    para = paragraphs(check_section(_contract()))[0]
    positions = [para.index(f"`{key}`") for key in order]
    assert positions == sorted(positions), list(zip(order, positions))


# --------------------------------------------------------------------------- B5


def test_b5_manual_question_iff_manual_detectability(docs, checks):
    for key, check in zip(docs, checks):
        assert ("manualQuestion" in check) == (check["detectability"] == "manual"), key


def test_b5_conditional_and_nullable_keys_are_stated(checks):
    section = check_section(_contract())
    paras = paragraphs(section)
    stating = [p for p in paras[1:] if "`manualQuestion`" in p]
    assert stating, "no paragraph past the enumeration states when manualQuestion appears"
    assert all("`manual`" in p for p in stating), stating
    values = {c["detectability"] for c in checks}
    assert values, "premise: detectability values are emitted"
    for value in sorted(values):
        assert f"`{value}`" in section, value
    assert "`null`" in section
    for name in ("`reproductionSample`", "`closure.verdict`", "`closure.rule`"):
        assert name in section, name
    fixture_paras = [p for p in paras if "`badFixtures`" in p]
    assert fixture_paras and all("--with-fixtures" in p for p in fixture_paras)


# --------------------------------------------------------------------------- B6


def test_b6_scan_prd_carries_the_same_check_object(tmp_path):
    rc, out = _run(["prd", str(GAPS), "--gap", "GAP-003", "--with-fixtures"])
    assert rc == 0
    bad = json.loads(out)["sourceGap"]["check"]["reproductionSample"]["badFixtures"]
    assert bad, "premise: GAP-003 carries a bad fixture"
    for rel, body in bad.items():
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    rc, scan_out = _run(["scan", str(tmp_path), "--gaps", str(GAPS), "--gap", "GAP-003", "--prd"])
    assert rc == 0
    rc, prd_out = _run(["prd", str(GAPS), "--gap", "GAP-003"])
    assert rc == 0
    assert json.loads(scan_out)["sourceGap"]["check"] == json.loads(prd_out)["sourceGap"]["check"]


# --------------------------------------------------------------------------- B7
# The controls wound the LIVE subsection, cut out on its own, not a hand-written copy.


def test_b7_a_removed_key_is_reported_missing(checks):
    derived = derived_keys(checks)
    section = check_section(_contract())
    wounded = section.replace("`field`", "field")
    assert wounded != section
    missing, extra = compare(derived, published_keys(wounded))
    assert missing == {"field"} and not extra


def test_b7_an_added_key_is_reported_extra(checks):
    derived = derived_keys(checks)
    section = check_section(_contract())
    first = paragraphs(section)[0]
    grown = section.replace(first, first + " `checkId`.", 1)
    missing, extra = compare(derived, published_keys(grown))
    assert extra == {"checkId"} and not missing


def test_b7_a_removed_heading_fails_loudly():
    section = check_section(_contract())
    headless = section.split("\n", 1)[1]
    with pytest.raises(AssertionError, match="expected exactly one"):
        published_keys(headless)
