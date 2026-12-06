"""Iteration 453 (tester): black-box pins for the per-scan word-run index of the prefilter.

A pure-word literal (one that fully matches `\\w+`) is answered from a deduplicated,
`\\0`-joined index of the fold's `\\w+` runs instead of a substring search over the whole
fold. These tests drive the documented seams (`_contains`, `_search`, `_build_word_index`,
`_word_index`, `read_cache_scope`) and the CLI; none of them runs a full scan of this repo.
The scan targets are materialised from the register's own committed check fixtures.

No wall-clock assertion anywhere: counting seams are the brake.
"""

from __future__ import annotations

import contextlib
import io
import os
import pathlib
import re
import subprocess
import sys
from collections import Counter

import pytest

from agent_gap_radar import checks
from agent_gap_radar.cli import main
from agent_gap_radar.registry import load_all

REPO = pathlib.Path(__file__).resolve().parents[1]
GAPS = REPO / "gaps"
SRC_PKG = REPO / "src" / "agent_gap_radar"
PURE = re.compile(r"\w+")


def _is_pure(literal: str) -> bool:
    return PURE.fullmatch(literal) is not None


def _word_answer(folded: str, literal: str) -> bool:
    """The word-index answer through the public-to-tests `_contains` seam."""
    words = checks._build_word_index(folded)
    return checks._contains(folded, literal, None, words)


class _RecordingStr(str):
    """A fold that records every literal asked of it through `in`."""

    calls: list

    def __contains__(self, literal: object) -> bool:
        self.calls.append(literal)
        return str.__contains__(self, literal)


def _recording(text: str) -> _RecordingStr:
    s = _RecordingStr(text)
    s.calls = []
    return s


# --- behavior 1: equivalence on boundaries ---------------------------------------------

BOUNDARY_CASES = [
    ("alpha beta gamma", "alp"),       # start of a run
    ("alpha beta gamma", "pha"),       # end of a run
    ("alpha beta gamma", "lph"),       # middle of a run
    ("alpha beta gamma", "beta"),      # a whole run
    ("ab-cd", "bc"),                   # would span two runs: False
    ("ab-cd", "ab"),
    ("ab-cd", "cd"),
    ("ab\0cd", "bc"),                  # text containing NUL
    ("ab\0cd", "cd"),
    ("\0\0x\0", "x"),
    ("café au lait", "fé"),            # non-ASCII word chars
    ("straße", "ße"),
    ("straße", "sse"),
    ("", "a"),                         # empty text
    ("ab cd ef", "abcdef"),            # longer than every run
    ("ab cd ef", "abcd"),
    ("tok tok tok", "tok"),            # repeated run: dedupe must keep it
    ("tok tok tok", "kt"),
    ("x_y z", "x_y"),                  # underscore is \w
    ("x_y z", "_y"),
    ("n²٣ 中文字", "²٣"),
    ("n²٣ 中文字", "文字"),
    ("e\u0301t\u00e9", "t\u00e9"),     # after a combining mark (not \w): a run boundary
]


@pytest.mark.parametrize(("folded", "literal"), BOUNDARY_CASES)
def test_b1_word_index_equals_substring_on_boundaries(folded, literal) -> None:
    assert _is_pure(literal)
    assert _word_answer(folded, literal) is (literal in folded)
    words = checks._build_word_index(folded)
    assert checks._search(folded, literal, words) is (literal in folded)


def test_b1_named_answers_are_the_expected_booleans() -> None:
    assert _word_answer("ab-cd", "bc") is False
    assert not _is_pure("b-c")
    assert _word_answer("café", "fé") is True
    assert _word_answer("straße", "ße") is True
    assert _word_answer("", "a") is False
    assert _word_answer("tok tok tok", "tok") is True
    assert _word_answer("ab cd", "abcd") is False
    assert _word_answer("alpha", "alp") and _word_answer("alpha", "pha") and _word_answer("alpha", "lph")


def test_b1_randomised_agreement_over_hostile_alphabet() -> None:
    import random

    rng = random.Random(453)
    alphabet = "ab_Z9 -.\0\u0301²٣中é\n"
    word_chars = [ch for ch in alphabet if _is_pure(ch)]
    for _ in range(3000):
        folded = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 24)))
        literal = "".join(rng.choice(word_chars) for _ in range(rng.randint(1, 4)))
        assert _word_answer(folded, literal) is (literal in folded), (folded, literal)


# --- behavior 2: non-word literals untouched -------------------------------------------

@pytest.mark.parametrize("literal", ["a.b", "x y", "b-c", "a\0b", "", " ", "q("])
def test_b2_non_word_literal_answered_on_full_fold(literal) -> None:
    assert not _is_pure(literal)
    for text in ("a.b x y b-c a\0b q(", "nothing here", "", "ab xy"):
        rec = _recording(text)
        words = checks._build_word_index(text)
        assert checks._contains(rec, literal, None, words) is (literal in text)
        assert checks._contains(rec, literal, None) is (literal in text)
        # the full fold was asked for the non-word literal
        assert literal in rec.calls


def test_b2_pure_word_literal_with_index_skips_full_fold() -> None:
    rec = _recording("alpha beta gamma")
    words = checks._build_word_index(str(rec))
    assert checks._contains(rec, "beta", None, words) is True
    assert checks._contains(rec, "delta", None, words) is False
    assert rec.calls == []


# --- fixture target from the register's committed check fixtures -----------------------

def _checked_gaps():
    return [g for g in load_all(GAPS) if g.check is not None and g.check.fixtures is not None]


def _make_target(root: pathlib.Path) -> pathlib.Path:
    """Every 6th checked gap's bad AND good fixture trees, each under its own subdir."""
    target = root / "target"
    target.mkdir()
    for gap in _checked_gaps()[::6]:
        for side, tree in (("bad", gap.check.fixtures.bad), ("good", gap.check.fixtures.good)):
            for rel, content in tree.items():
                p = target / gap.id / side / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content, encoding="utf-8")
    return target


@pytest.fixture(scope="module")
def fixture_target(tmp_path_factory) -> pathlib.Path:
    return _make_target(tmp_path_factory.mktemp("iter453"))


def _run(argv: list[str], *, index: bool = True, mp_extra=None) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with pytest.MonkeyPatch.context() as mp:
        if not index:
            mp.setattr(checks, "_word_index", lambda path, folded: None)
        if mp_extra is not None:
            mp_extra(mp)
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(argv)
    return code, out.getvalue(), err.getvalue()


def _argv(target: pathlib.Path, *extra: str) -> list[str]:
    return ["scan", str(target), "--gaps", str(GAPS), *extra]


def _instrument(log: list, built: list, paths: Counter):
    """Record every fold's `in` questions, every index build, every index request."""
    real_folded = checks._folded
    real_build = checks._build_word_index

    def recording(path, text):
        rec = _recording(real_folded(path, text))
        log.append(rec)
        return rec

    def spy_build(folded: str) -> str:
        built.append(str(folded))
        return real_build(folded)

    def install(mp):
        real_wi = checks._word_index  # the (possibly disabled) accessor in force

        def spy_wi(path, folded):
            paths[pathlib.Path(path).resolve()] += 1
            return real_wi(path, folded)

        mp.setattr(checks, "_folded", recording)
        mp.setattr(checks, "_build_word_index", spy_build)
        mp.setattr(checks, "_word_index", spy_wi)

    return install


@pytest.fixture(scope="module")
def runs(fixture_target) -> dict[str, object]:
    on = {"log": [], "built": [], "paths": Counter()}
    off = {"log": [], "built": [], "paths": Counter()}
    return {
        "md_on": _run(_argv(fixture_target), mp_extra=_instrument(on["log"], on["built"], on["paths"])),
        "md_off": _run(_argv(fixture_target), index=False,
                       mp_extra=_instrument(off["log"], off["built"], off["paths"])),
        "json_on": _run(_argv(fixture_target, "--json")),
        "json_off": _run(_argv(fixture_target, "--json"), index=False),
        "on": on,
        "off": off,
    }


# --- behavior 3: no full-text search for pure-word literals inside a scope -------------

def test_b3_scan_never_asks_full_fold_for_a_pure_word_literal(runs) -> None:
    on_log = runs["on"]["log"]
    assert on_log, "no fold was ever produced: vacuous"
    asked = [lit for rec in on_log for lit in rec.calls]
    assert [lit for lit in asked if isinstance(lit, str) and _is_pure(lit)] == []


def test_b3_anti_vacuity_index_off_does_ask_pure_word_literals(runs) -> None:
    off_asked = [lit for rec in runs["off"]["log"] for lit in rec.calls]
    assert any(isinstance(lit, str) and _is_pure(lit) for lit in off_asked)
    assert runs["off"]["built"] == []
    assert runs["md_on"][:2] == runs["md_off"][:2]


# --- behavior 4: built once per file per scan ------------------------------------------

def _count_builds(monkeypatch) -> list[str]:
    built: list[str] = []
    real = checks._build_word_index

    def spy(folded: str) -> str:
        built.append(str(folded))
        return real(folded)

    monkeypatch.setattr(checks, "_build_word_index", spy)
    return built


def test_b4_direct_index_built_once_per_path_per_scope(tmp_path, monkeypatch) -> None:
    built = _count_builds(monkeypatch)
    a, b = tmp_path / "a.py", tmp_path / "b.py"
    with checks.read_cache_scope():
        first = checks._word_index(a, "alpha beta")
        for _ in range(5):
            assert checks._word_index(a, "alpha beta") == first
        checks._word_index(b, "gamma")
        checks._word_index(b, "gamma")
    assert first is not None
    assert len(built) == 2
    with checks.read_cache_scope():
        again = checks._word_index(a, "alpha beta")
    assert again == first
    assert len(built) == 3, "a new scope must build the index afresh"


def test_b4_scan_builds_at_most_once_per_path(runs) -> None:
    built, paths = runs["on"]["built"], runs["on"]["paths"]
    assert built, "the word index was never built: vacuous"
    assert len(built) <= len(paths)
    assert sum(paths.values()) > len(paths), "no path was asked twice: census is vacuous"


def test_b4_second_scan_builds_afresh(tmp_path, monkeypatch) -> None:
    gap = _checked_gaps()[0]
    root = tmp_path / "one"
    for rel, content in gap.check.fixtures.bad.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    built = _count_builds(monkeypatch)
    argv = _argv(root, "--gap", gap.id)
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        main(argv)
    first = len(built)
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        main(argv)
    assert first > 0, "the one-gap scan never built an index: vacuous"
    assert len(built) == 2 * first


# --- behavior 5: scope lifetime --------------------------------------------------------

STACKS = ("_WORD_INDEX_STACK", "_FOLD_CACHE_STACK", "_LITERAL_HIT_STACK", "_READ_CACHE_STACK")


def _depths() -> dict[str, int]:
    return {name: len(getattr(checks, name)) for name in STACKS}


def test_b5_frame_pushed_beside_fold_and_hit_stacks() -> None:
    entry = _depths()
    with checks.read_cache_scope():
        inside = _depths()
        with checks.read_cache_scope():
            nested = _depths()
    assert inside == {k: v + 1 for k, v in entry.items()}
    assert nested == {k: v + 2 for k, v in entry.items()}
    assert _depths() == entry


def test_b5_stacks_restored_when_body_raises() -> None:
    entry = _depths()
    with pytest.raises(RuntimeError, match="boom"):
        with checks.read_cache_scope():
            with checks.read_cache_scope():
                checks._word_index(pathlib.Path("x.py"), "a b")
                raise RuntimeError("boom")
    assert _depths() == entry


def test_b5_stacks_restored_after_erroring_scan(tmp_path) -> None:
    entry = _depths()
    code, out, err = _run(["scan", str(tmp_path / "does-not-exist"), "--gaps", str(GAPS)])
    assert code == 2 and out == "" and err.startswith("Error: ")
    assert _depths() == entry


def test_b5_outside_scope_nothing_memoised(monkeypatch) -> None:
    assert checks._WORD_INDEX_STACK == []
    built = _count_builds(monkeypatch)
    p = pathlib.Path("outside.py")
    got = checks._word_index(p, "alpha beta")
    assert got is None
    assert checks._WORD_INDEX_STACK == []
    assert built == []
    # and the answer outside a scope is the plain substring answer
    for lit in ("alp", "beta", "a b", "zz"):
        assert checks._contains("alpha beta", lit, None) is (lit in "alpha beta")


# --- behavior 6: byte-identical output with the index on and off -----------------------

@pytest.mark.parametrize("kind", ["md", "json"])
def test_b6_scan_bytes_identical_index_on_and_off(runs, kind) -> None:
    code_on, out_on, err_on = runs[f"{kind}_on"]
    code_off, out_off, err_off = runs[f"{kind}_off"]
    assert out_on.encode("utf-8") == out_off.encode("utf-8")
    assert (code_on, err_on) == (code_off, err_off)
    assert out_on.endswith("\n") and not out_on.endswith("\n\n")
    assert "PRESENT" in out_on, "fixture target reached no PRESENT verdict: vacuous"


@pytest.mark.parametrize("flag", [(), ("--json",)], ids=["markdown", "json"])
def test_b6_scan_bytes_identical_on_one_gap_good_and_bad(tmp_path, flag) -> None:
    gap = _checked_gaps()[0]
    for side, tree in (("bad", gap.check.fixtures.bad), ("good", gap.check.fixtures.good)):
        root = tmp_path / side
        for rel, content in tree.items():
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
        root.mkdir(exist_ok=True)
        argv = _argv(root, "--gap", gap.id, *flag)
        on, off = _run(argv), _run(argv, index=False)
        assert on == off
        assert on[1].endswith("\n") and not on[1].endswith("\n\n")


# --- behavior 7: real-register replay, no scan -----------------------------------------

def _patterns(node) -> list[str]:
    found: list[str] = []
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "pattern" and isinstance(value, str):
                found.append(value)
            else:
                found.extend(_patterns(value))
    elif isinstance(node, list):
        for item in node:
            found.extend(_patterns(item))
    return found


def _register_literals() -> set[str]:
    literals: set[str] = set()
    for gap in load_all(GAPS):
        if gap.check is None:
            continue
        for pattern in _patterns(gap.check.model_dump(exclude_none=True)):
            for prover in (checks.required_literal_sets, checks._required_literal_sets_ascii):
                for conj in prover(pattern) or ():
                    literals.update(conj)
    return literals


def test_b7_register_replay_over_src_folds() -> None:
    literals = sorted(_register_literals())
    pure = [lit for lit in literals if _is_pure(lit)]
    assert len(pure) >= 20, "register yielded too few pure-word literals: vacuous"
    files = sorted(SRC_PKG.rglob("*.py"))
    assert files
    hits = 0
    for path in files:
        text = path.read_text(encoding="utf-8")
        for folded in (checks._folded(path, text), text):
            words = checks._build_word_index(folded)
            for lit in literals:
                expected = lit in folded
                assert checks._contains(folded, lit, None, words) is expected, (path.name, lit)
                hits += expected
    assert hits > 0, "no literal ever matched: vacuous replay"


# --- behavior 8: deterministic index ---------------------------------------------------

def test_b8_index_first_appearance_order_and_stable() -> None:
    fold = "zeta alpha zeta beta alpha gamma-zeta"
    a, b = checks._build_word_index(fold), checks._build_word_index(fold)
    assert a == b
    assert [run for run in a.split("\0") if run] == ["zeta", "alpha", "beta", "gamma"]
    assert checks._build_word_index("").replace("\0", "") == ""


def test_b8_index_independent_of_hash_seed() -> None:
    probe = (
        "from agent_gap_radar import checks\n"
        "import sys\n"
        "words = ' '.join('w%d' % (i * 7919 % 401) for i in range(400))\n"
        "sys.stdout.write(repr(checks._build_word_index(words)))\n"
    )
    outs = set()
    for seed in ("0", "1", "453", "random"):
        env = dict(os.environ, PYTHONHASHSEED=seed)
        proc = subprocess.run([sys.executable, "-c", probe], capture_output=True, text=True,
                              env=env, cwd=REPO, timeout=120)
        assert proc.returncode == 0, proc.stderr
        outs.add(proc.stdout)
    assert len(outs) == 1
