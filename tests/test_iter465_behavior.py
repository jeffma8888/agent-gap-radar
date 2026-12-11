"""Iteration 465: the content prefilter's mandatory-group CLAUSE gate.

Why these tests exist: the gate may only ever DROP a regex pass that would have found
nothing. A wrongly skipped file turns PRESENT into ABSENT, which is the false claim of
safety the register exists to prevent. So every skip below is checked from both sides.
A counting proxy over `checks._cached_compile` proves the pass was not run, and a
sibling text proves the same rule still matches when it should.

Structural notes:

* Behavior 1 takes ONE side from `tests/_selfscan.selfscan` (cached across workers) and
  the gate-disabled side fresh. The fresh side renders both the markdown and the JSON
  document from ONE `scan()` computation, memoised for the second CLI call, so this
  module adds at most one full self-scan.
* Behavior 10 reuses iteration 99's committed live-pattern census and fixture corpus
  rather than a private copy that could drift from them.
* No timing is asserted. The PM's figure (16,829 -> about 11,200 self-scan regex passes)
  is recorded in `_required_clause_terms`' docstring as measured once, never pinned.
"""

from __future__ import annotations

import pathlib
import re
from collections import Counter

import pytest

from agent_gap_radar import checks
from agent_gap_radar import scan as scan_module

import _selfscan
from _selfscan import selfscan, selfscan_run_cache  # noqa: F401  (autouse cache fixture)
from test_iter99_behavior import _corpus, _live_content_patterns

#: The regex-pass methods the counting proxy tallies.
_PASS_METHODS = frozenset({"finditer", "search", "match", "fullmatch", "findall"})

LEN_PATTERN = r"len\s*\(\s*(?:self\.)?(?:messages|history)"


class _CountingPattern:
    """A compiled pattern that tallies each regex pass and delegates everything else."""

    def __init__(self, real: re.Pattern[str], tally: Counter) -> None:
        self._real = real
        self._tally = tally

    def __getattr__(self, name: str):
        attr = getattr(self._real, name)
        if name not in _PASS_METHODS:
            return attr
        tally = self._tally

        def counted(*args, **kwargs):
            tally["passes"] += 1
            return attr(*args, **kwargs)

        return counted


@pytest.fixture
def passes(monkeypatch: pytest.MonkeyPatch) -> Counter:
    """Install the counting `_cached_compile`; the Counter tallies every regex pass."""
    tally: Counter = Counter()
    real = checks._cached_compile

    def counting_compile(pattern: str, flags: int = 0):
        return _CountingPattern(real(pattern, flags), tally)

    monkeypatch.setattr(checks, "_cached_compile", counting_compile)
    return tally


def _evaluate(tmp_path: pathlib.Path, pattern: str, text: str) -> checks.RuleHit:
    """One `content_matches` rule over a tmp target holding exactly `a.py`."""
    root = tmp_path / "target"
    root.mkdir(exist_ok=True)
    (root / "a.py").write_text(text, encoding="utf-8")
    rule = {"kind": "content_matches", "globs": ["**/*.py"], "pattern": pattern}
    return checks.evaluate(rule, root)


def _assert_skipped(tmp_path: pathlib.Path, passes: Counter, pattern: str,
                    text: str) -> None:
    assert re.search(pattern, text, re.MULTILINE) is None, "fixture error: text matches"
    hit = _evaluate(tmp_path, pattern, text)
    assert not hit.matched
    assert passes["passes"] == 0, f"{pattern!r} ran over {text!r}"


def _assert_matches(tmp_path: pathlib.Path, passes: Counter, pattern: str,
                    text: str) -> None:
    assert re.search(pattern, text, re.MULTILINE), "fixture error: text does not match"
    hit = _evaluate(tmp_path, pattern, text)
    assert hit.matched and hit.locations == ["a.py:1"], hit
    assert passes["passes"] >= 1


# --- behavior 1: byte-identical self-scan with the gate disabled -------------------


def test_b1_self_scan_is_byte_identical_with_the_gate_disabled(
        monkeypatch: pytest.MonkeyPatch) -> None:
    cached_md, cached_json = selfscan(()), selfscan(("--json",))
    real_scan = scan_module.scan
    memo: list[object] = []

    def scan_once(*args, **kwargs):
        if not memo:
            memo.append(real_scan(*args, **kwargs))
        return memo[0]

    monkeypatch.setattr(checks, "_required_clause_terms", lambda *a, **k: None)
    monkeypatch.setattr(scan_module, "scan", scan_once)
    fresh_md = _selfscan.run_direct(())
    fresh_json = _selfscan.run_direct(("--json",))
    assert len(memo) == 1
    assert fresh_md == cached_md
    assert fresh_json == cached_json
    assert fresh_md[1].endswith("\n") and not fresh_md[1].endswith("\n\n")


# --- behaviors 2-6: skips and non-skips --------------------------------------------


def test_b2_a_file_lacking_every_member_of_a_later_group_is_skipped(
        tmp_path: pathlib.Path, passes: Counter) -> None:
    _assert_skipped(tmp_path, passes, LEN_PATTERN, "n = len(x)\n")


def test_b3_a_file_holding_a_member_is_scanned_and_located(
        tmp_path: pathlib.Path, passes: Counter) -> None:
    _assert_matches(tmp_path, passes, LEN_PATTERN, "n = len(self.history)\n")


@pytest.mark.parametrize("text,skip", [("foo = gamma\n", True), ("bar = beta\n", False)])
def test_b4_every_mandatory_group_counts_not_only_the_first(
        tmp_path: pathlib.Path, passes: Counter, text: str, skip: bool) -> None:
    pattern = r"(?:foo|bar)\s*=\s*(?:alpha|beta)"
    (_assert_skipped if skip else _assert_matches)(tmp_path, passes, pattern, text)


@pytest.mark.parametrize("text,skip", [("ccdd\n", False), ("aaz cc\n", True),
                                       ("bbx\n", False)])
def test_b5_top_level_alternation_is_a_disjunction_of_terms(
        tmp_path: pathlib.Path, passes: Counter, text: str, skip: bool) -> None:
    pattern = r"(?:aa|bb)x|cc(?:dd|ee)"
    (_assert_skipped if skip else _assert_matches)(tmp_path, passes, pattern, text)


@pytest.mark.parametrize("pattern", [r"len\((?:self\.)?x\)", r"len\((?:self\.)*x\)",
                                     r"len\((?:self\.){0,1}x\)"])
def test_b6_optional_groups_never_form_a_clause(
        tmp_path: pathlib.Path, passes: Counter, pattern: str) -> None:
    assert checks._required_clause_terms(pattern) is None
    _assert_matches(tmp_path, passes, pattern, "len(x)\n")


# --- behavior 7: unprovable stays unskipped ----------------------------------------


@pytest.mark.parametrize("pattern", [
    r"(?x) len \( (?:messages|history)",
    r"len(?x:\s)(?:messages|history)",
    r"\w+(?:messages|history)|\d+",
    r"len\s*\(",
    r"(?:messages|history)?\s*len",
])
@pytest.mark.parametrize("ascii_text", [False, True])
def test_b7_an_unprovable_or_clause_free_pattern_gets_none(
        pattern: str, ascii_text: bool) -> None:
    assert checks._required_clause_terms(pattern, ascii_text=ascii_text) is None


def test_b7_a_none_accessor_leaves_the_regex_running(
        tmp_path: pathlib.Path, passes: Counter, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(checks, "_required_clause_terms", lambda *a, **k: None)
    hit = _evaluate(tmp_path, LEN_PATTERN, "n = len(x)\n")
    assert not hit.matched and passes["passes"] == 1


# --- behavior 8: fold safety -------------------------------------------------------

FOLD_PATTERN = r"(?i)(?:STORE|cache)_x"


def test_b8_a_non_ascii_long_s_text_is_not_skipped(
        tmp_path: pathlib.Path, passes: Counter) -> None:
    text = "\u017ftore_x \u00e9\n"
    assert not text.isascii()
    _assert_matches(tmp_path, passes, FOLD_PATTERN, text)
    folded = checks._required_clause_terms(FOLD_PATTERN)
    assert folded is not None
    assert not any(set(lit) & set("is") for _runs, clauses in folded
                   for clause in clauses for lit in clause)


@pytest.mark.parametrize("text,skip", [("Store_X\n", False), ("tore_x\n", True)])
def test_b8_the_ascii_variant_holds_whole_runs(
        tmp_path: pathlib.Path, passes: Counter, text: str, skip: bool) -> None:
    (_assert_skipped if skip else _assert_matches)(tmp_path, passes, FOLD_PATTERN, text)


# --- behavior 9: the seam floor ----------------------------------------------------


def test_b9_a_none_literal_seam_runs_every_regex_pass(
        tmp_path: pathlib.Path, passes: Counter, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(checks, "required_literal_sets", lambda pattern: None)
    hit = _evaluate(tmp_path, LEN_PATTERN, "n = len(x)\n")
    assert not hit.matched and passes["passes"] == 1


# --- behavior 10: soundness over the frozen corpus ----------------------------------


def _admits(terms, folded: str) -> bool:
    return any(all(lit in folded for lit in runs)
               and all(any(lit in folded for lit in clause) for clause in clauses)
               for runs, clauses in terms)


def test_b10_clause_terms_admit_every_matching_corpus_text() -> None:
    corpus = [(path, text, text.lower(), text.isascii()) for path, text in _corpus()]
    assert len(corpus) >= 10, "non-vacuity: the corpus is too small"
    violations: list[tuple[str, str, str]] = []
    checked = 0
    for pattern in _live_content_patterns():
        folded_terms = checks._required_clause_terms(pattern)
        ascii_terms = checks._required_clause_terms(pattern, ascii_text=True)
        if folded_terms is None and ascii_terms is None:
            continue
        compiled = re.compile(pattern, re.MULTILINE)
        for path, text, folded, is_ascii in corpus:
            if compiled.search(text) is None:
                continue
            checked += 1
            if folded_terms is not None and not _admits(folded_terms, folded):
                violations.append((pattern, path.name, "folded"))
            if is_ascii and ascii_terms is not None and not _admits(ascii_terms, folded):
                violations.append((pattern, path.name, "ascii"))
    assert violations == []
    assert checked >= 20, (
        f"non-vacuity: only {checked} matching (pattern, text) pair(s) with clauses; "
        "163 were measured at iter 465")


def test_b10_the_oracle_sees_an_unsound_term() -> None:
    """Two-sided: the same `_admits` reports an impossible clause as a rejection."""
    assert not _admits(((frozenset({"len"}), (frozenset({"qzx-absent"}),)),), "len(x)")
