"""Iteration 442 tester checks: the `sourceGap.check` keys are published in
docs/CONSUMER_CONTRACT.md, and every factual sentence of that subsection holds
against the emitter's own bytes.

Black-box: drives the public CLI (``agent_gap_radar.cli.main``) in-process and reads
the contract as text. Nothing is pinned to a gap id except GAP-003 (named by the
spec); the second both-doors record is picked at run time. The key oracle is DERIVED
from emitted documents, never hard-coded.
"""

from __future__ import annotations

import contextlib
import io
import json
import pathlib
import re

import pytest

from agent_gap_radar.cli import main

TESTS = pathlib.Path(__file__).resolve().parent
REPO = TESTS.parent
GAPS = REPO / "gaps"
CONTRACT = REPO / "docs" / "CONSUMER_CONTRACT.md"

HEADING_PREFIX = "### The sourceGap.check object"
SOURCEGAP_HEADING = "### The sourceGap object -- the eight inner keys, published"
INGEST_PREFIX = "## `radar ingest`"
IDENT = re.compile(r"`([A-Za-z][A-Za-z0-9_]*)`")
FIXTURE_KEYS = {"badFixtures", "goodFixtures"}


def _run(*argv: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = main(list(argv))
        except SystemExit as e:  # argparse exits
            code = e.code if isinstance(e.code, int) else 2
    return code or 0, out.getvalue(), err.getvalue()


def _parse(out: str, gid: str) -> dict:
    """A prd document must end in `}` plus exactly one newline before it is trusted."""
    assert out.endswith("}\n") and not out.endswith("\n\n"), gid
    return json.loads(out)


def _prd(gid: str, fixtures: bool = False) -> dict:
    argv = ["prd", str(GAPS), "--gap", gid] + (["--with-fixtures"] if fixtures else [])
    code, out, err = _run(*argv)
    assert code == 0, (gid, fixtures, code, err)
    return _parse(out, gid)


def _ids() -> list[str]:
    ids = sorted({p.name[:7] for p in GAPS.glob("GAP-*.json")})
    assert len(ids) >= 100, ids
    return ids


# ---------------------------------------------------------------- pure text helpers


def locate_section(text: str) -> str:
    """The body of the `sourceGap.check` subsection, heading line included.

    Raises (never returns "") when the heading is missing or duplicated.
    """
    lines = text.split("\n")
    hits = [i for i, ln in enumerate(lines) if ln.startswith(HEADING_PREFIX)]
    if len(hits) != 1:
        raise AssertionError(f"expected one {HEADING_PREFIX!r} heading, found {len(hits)}")
    start = hits[0]
    end = len(lines)
    for j in range(start + 1, len(lines)):
        if lines[j].startswith("## ") or lines[j].startswith("### "):
            end = j
            break
    return "\n".join(lines[start:end])


def first_paragraph(section: str) -> str:
    body = section.split("\n", 1)[1].lstrip("\n")
    para = body.split("\n\n", 1)[0]
    if not para.strip():
        raise AssertionError("the subsection has no enumeration paragraph")
    return para


def paragraphs(section: str) -> list[str]:
    body = section.split("\n", 1)[1]
    return [p for p in re.split(r"\n\s*\n", body) if p.strip()]


def published(text: str) -> set[str]:
    return set(IDENT.findall(first_paragraph(locate_section(text))))


def keys_of(check: dict) -> set[str]:
    """Union of key names in check, reproductionSample, closure, closure.rule."""
    keys = set(check)
    rs = check.get("reproductionSample")
    if isinstance(rs, dict):
        keys |= set(rs)  # never descend into badFixtures/goodFixtures
    closure = check.get("closure")
    if isinstance(closure, dict):
        keys |= set(closure)
        if isinstance(closure.get("rule"), dict):
            keys |= set(closure["rule"])
    return keys


def diff(derived: set[str], pub: set[str]) -> tuple[set[str], set[str]]:
    """(missing from the contract, extra in the contract)."""
    return derived - pub, pub - derived


# ---------------------------------------------------------------- fixtures


@pytest.fixture(scope="module")
def contract() -> str:
    return CONTRACT.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def checks(prd_docs) -> dict[str, dict]:
    """`{gap id: sourceGap.check}` for every register record (no fixtures).

    Read from the session `prd_docs` renders (tests/conftest.py), never re-rendered here.
    """
    return {gid: _parse(prd_docs[(gid, False)], gid)["sourceGap"]["check"] for gid in _ids()}


@pytest.fixture(scope="module")
def by_detectability(checks) -> dict[str, list[str]]:
    groups: dict[str, list[str]] = {}
    for gid, chk in checks.items():
        groups.setdefault(chk["detectability"], []).append(gid)
    return groups


@pytest.fixture(scope="module")
def fixture_checks(prd_docs, by_detectability) -> dict[str, dict]:
    """`--with-fixtures` checks for the first AND last record of every detectability."""
    picks = sorted({g for ids in by_detectability.values() for g in (ids[0], ids[-1])})
    return {gid: _parse(prd_docs[(gid, True)], gid)["sourceGap"]["check"] for gid in picks}


@pytest.fixture(scope="module")
def derived(checks, fixture_checks) -> set[str]:
    out: set[str] = set()
    for chk in list(checks.values()) + list(fixture_checks.values()):
        out |= keys_of(chk)
    return out


# ---------------------------------------------------------------- B1 placement


def test_b1_heading_is_unique_and_sits_between_sourcegap_and_ingest(contract):
    lines = contract.split("\n")
    heads = [i for i, ln in enumerate(lines) if ln.startswith(HEADING_PREFIX)]
    assert len(heads) == 1, heads
    sg = [i for i, ln in enumerate(lines) if ln == SOURCEGAP_HEADING]
    ing = [i for i, ln in enumerate(lines) if ln.startswith(INGEST_PREFIX)]
    assert len(sg) == 1 and len(ing) == 1, (sg, ing)
    assert sg[0] < heads[0] < ing[0]
    assert not re.search(r"`radar [a-z]+", lines[heads[0]]), lines[heads[0]]
    # the subsection is its own ### section: nothing between it and ingest but itself
    section = locate_section(contract)
    after = contract[contract.index(section) + len(section):]
    assert after.lstrip("\n").startswith(INGEST_PREFIX), after[:80]


# ---------------------------------------------------------------- B2/B3 two-way equality


def test_b2_derived_set_is_nonempty_and_holds_the_gate_keys(derived):
    assert derived and {"closure", "verdict"} <= derived, derived
    # the --with-fixtures arm is what contributes the fixture keys
    assert FIXTURE_KEYS <= derived, derived


def test_b3_enumeration_paragraph_equals_the_derived_set(contract, derived):
    missing, extra = diff(derived, published(contract))
    assert not missing, f"emitted but not published: {sorted(missing)}"
    assert not extra, f"published but never emitted: {sorted(extra)}"


def test_b3_fixture_maps_are_keyed_by_data_not_contract(fixture_checks, contract):
    """badFixtures/goodFixtures values are path-keyed maps; none of their keys is published."""
    pub = published(contract)
    seen = 0
    for chk in fixture_checks.values():
        rs = chk.get("reproductionSample")
        if not isinstance(rs, dict):
            continue
        for k in FIXTURE_KEYS:
            assert isinstance(rs[k], dict), (k, type(rs[k]))
            for path in rs[k]:
                seen += 1
                assert path not in pub, path
    assert seen > 0


# ---------------------------------------------------------------- B4 order


def test_b4_check_level_keys_first_appear_in_emitted_order(contract, checks, by_detectability):
    manual = by_detectability["manual"][0]
    order = list(checks[manual])  # emitted order, all six check-level keys
    assert "manualQuestion" in order and len(order) == 6, order
    # every other record's order is a subsequence of the manual record's order
    for gid, chk in checks.items():
        ks = list(chk)
        assert ks == [k for k in order if k in ks], (gid, ks)
    para = first_paragraph(locate_section(contract))
    firsts = []
    for m in IDENT.finditer(para):
        if m.group(1) in order and m.group(1) not in firsts:
            firsts.append(m.group(1))
    assert firsts == order, firsts


# ---------------------------------------------------------------- B5 the prose's claims


def test_b5_manual_question_present_iff_manual_and_omitted_not_null(checks):
    for gid, chk in checks.items():
        if chk["detectability"] == "manual":
            assert isinstance(chk.get("manualQuestion"), str) and chk["manualQuestion"].strip(), gid
        else:
            assert "manualQuestion" not in chk, gid  # omitted, not null


def test_b5_nullability_claims_hold_per_detectability(checks, by_detectability):
    assert set(by_detectability) >= {"automated", "manual"}, set(by_detectability)
    for gid, chk in checks.items():
        det = chk["detectability"]
        closure = chk["closure"]
        assert isinstance(closure, dict) and "declaration" in closure, gid
        if det == "automated":
            assert isinstance(chk["id"], str) and chk["id"], gid
            assert isinstance(chk["reproductionSample"], dict), gid
            assert closure["verdict"] is not None, gid
            assert isinstance(closure["rule"], dict), gid
            assert set(closure["rule"]) == {"recordGlob", "field"}, gid
        else:
            assert chk["reproductionSample"] is None, gid
            assert closure["verdict"] is None and closure["rule"] is None, gid
            if det == "none":
                assert chk["id"] is None, gid


def test_b5_every_emitted_detectability_value_is_backticked(contract, by_detectability):
    section = locate_section(contract)
    for value in by_detectability:
        assert f"`{value}`" in section, value
    assert "`null`" in section
    # B5a read past the enumeration paragraph: B3 forbids a value span (`manual`) there,
    # so the literal "every paragraph" reading is unsatisfiable alongside B3.
    paras = paragraphs(section)
    stating = [p for p in paras[1:] if "`manualQuestion`" in p]
    assert stating, "no paragraph past the enumeration states when manualQuestion appears"
    for para in stating:
        assert "`manual`" in para, para
    for para in paras:
        if "`badFixtures`" in para:
            assert "--with-fixtures" in para, para


def test_b5_with_fixtures_only_adds_the_two_fixture_maps(checks, fixture_checks):
    for gid, fchk in fixture_checks.items():
        plain = checks[gid]
        rs = fchk.get("reproductionSample")
        if isinstance(rs, dict):
            assert set(rs) - set(plain["reproductionSample"]) == FIXTURE_KEYS, gid
            stripped = dict(fchk, reproductionSample={k: v for k, v in rs.items() if k not in FIXTURE_KEYS})
            assert stripped == plain, gid
        else:
            assert fchk == plain, gid


# ---------------------------------------------------------------- B6 both prd doors


def _write_fixtures(root: pathlib.Path, files: dict) -> None:
    for rel, body in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body if isinstance(body, str) else json.dumps(body), encoding="utf-8")


def _second_automated(by_detectability) -> str:
    ids = [g for g in by_detectability["automated"] if g != "GAP-003"]
    assert ids
    return ids[-1]


@pytest.mark.parametrize("which", ["GAP-003", "runtime-pick"])
def test_b6_scan_prd_check_equals_prd_check(which, tmp_path, by_detectability, checks):
    gid = which if which == "GAP-003" else _second_automated(by_detectability)
    full = _prd(gid, fixtures=True)["sourceGap"]["check"]
    bad = full["reproductionSample"]["badFixtures"]
    assert bad, gid
    _write_fixtures(tmp_path, bad)
    code, out, err = _run("scan", str(tmp_path), "--gaps", str(GAPS), "--gap", gid, "--prd")
    assert code == 0, (gid, code, err)
    assert json.loads(out)["sourceGap"]["check"] == checks[gid], gid


# ---------------------------------------------------------------- B7 mutation controls


def test_b7_mutations_are_caught_by_the_comparison(contract, derived):
    section = locate_section(contract)
    para = first_paragraph(section)
    assert "`field`" in para
    dropped = contract.replace(para, para.replace("`field`", "field"))
    assert diff(derived, published(dropped)) == ({"field"}, set())
    added = contract.replace(para, para + " `checkId`")
    assert diff(derived, published(added)) == (set(), {"checkId"})
    headless = contract.replace(section.split("\n", 1)[0] + "\n", "")
    with pytest.raises(AssertionError):
        published(headless)
    # a new emitted key is caught too
    fake = {"id": "x", "detectability": "automated", "closure": {"verdict": "ABSENT", "rule": None,
                                                                 "declaration": "d", "since": 1}}
    assert "since" in diff(derived | keys_of(fake), published(contract))[0]
