"""Iteration 465, tester-side black-box checks: the mandatory-group clause prefilter.

Written from the spec's Expected Behaviors only. The content prefilter may now skip a
file that lacks every member of some mandatory group alternation, and that skip may
only ever drop a regex pass that would have found nothing: a wrong skip turns PRESENT
into ABSENT, the false claim of safety the register exists to prevent.

So most checks here are DIFFERENTIAL: the same rule (or the same CLI scan) is run with
the gate live and with the gate disabled -- the clause-term accessor substituted, as a
module global, to return ``None`` -- and the observable output must be identical. A
counting proxy over ``checks._cached_compile`` proves the gate actually removed passes,
so the equality is not vacuous.

Ship-hazard notes: no sha, no line locator of a rewritten file, no wall-clock bound.
Every target is a small tmp tree; this module runs NO full self-scan (behavior 1's
self-scan side is covered by ``test_iter465_behavior``). The PM's 16,829 -> ~11,200
self-scan pass figure is a measured-once number and is not pinned here.
"""

from __future__ import annotations

import contextlib
import io
import pathlib
import random
import re
import shutil
from collections import Counter

import pytest

from agent_gap_radar import checks

ROOT = pathlib.Path(__file__).resolve().parent.parent
LIVE_GAPS = ROOT / "gaps"
ACCESSOR = "_required_clause_terms"
PASS_METHODS = frozenset({"finditer", "search", "match", "fullmatch", "findall",
                          "sub", "subn", "split"})

LEN_PATTERN = r"len\s*\(\s*(?:self\.)?(?:messages|history)"


# --- seams ---------------------------------------------------------------------------


class _Proxy:
    """Delegates to a compiled pattern; logs (pattern, text) for every regex pass."""

    def __init__(self, real: re.Pattern[str], log: list[tuple[str, str]]) -> None:
        self._real = real
        self._log = log

    def __getattr__(self, name: str):
        attr = getattr(self._real, name)
        if name not in PASS_METHODS:
            return attr
        log, pattern = self._log, self._real.pattern

        def counted(*args, **kwargs):
            text = args[0] if args else kwargs.get("string", "")
            log.append((pattern, text if isinstance(text, str) else ""))
            return attr(*args, **kwargs)

        return counted


@pytest.fixture
def log(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, str]]:
    """Install a logging `_cached_compile`; the list receives one entry per pass."""
    entries: list[tuple[str, str]] = []
    real = checks._cached_compile

    def logging_compile(pattern, *args, **kwargs):
        return _Proxy(real(pattern, *args, **kwargs), entries)

    monkeypatch.setattr(checks, "_cached_compile", logging_compile)
    return entries


@contextlib.contextmanager
def gate_disabled():
    """The spec's 'disabled': the accessor, a module global, returns None."""
    mp = pytest.MonkeyPatch()
    mp.setattr(checks, ACCESSOR, lambda *a, **k: None)
    try:
        yield
    finally:
        mp.undo()


def _rule(pattern: str) -> dict:
    return {"kind": "content_matches", "globs": ["**/*.py"], "pattern": pattern}


def _one_file(tmp_path: pathlib.Path, text: str) -> pathlib.Path:
    root = tmp_path / "target"
    if root.exists():
        shutil.rmtree(root)
    root.mkdir()
    (root / "a.py").write_text(text, encoding="utf-8")
    return root


def _passes_on(entries, pattern: str, text: str) -> int:
    """Every pass logged while one rule ran over a one-file target.

    Not keyed on the pattern or text string: the engine may lift a leading `(?i)` into
    `flags` and run an ASCII file's pass over its case-folded copy. The target holds
    one file and only one rule runs, so EVERY logged pass is a pass of `pattern` over
    `text` -- and zero logged passes is the strongest 'skipped' claim.
    """
    del pattern, text
    return len(entries)


def _hit_tuple(hit) -> tuple:
    return (hit.matched, list(hit.locations), hit.truncated_files, hit.skipped_files,
            hit.unreadable_files, hit.unreadable_dirs)


def _check(tmp_path, entries, pattern: str, text: str, *, skip: bool) -> None:
    """One-file rule: assert skipped (0 passes, no match) or run-and-matched at a.py:1."""
    truth = re.search(pattern, text, re.MULTILINE) is not None
    assert truth is (not skip), "fixture error: ground truth disagrees with the spec row"
    root = _one_file(tmp_path, text)
    entries.clear()
    hit = checks.evaluate(_rule(pattern), root)
    passes = _passes_on(entries, pattern, text)
    if skip:
        assert not hit.matched, hit
        assert passes == 0, f"{pattern!r} ran {passes} pass(es) over {text!r}"
    else:
        assert hit.matched, hit
        assert passes >= 1
        assert hit.locations == ["a.py:1"], hit.locations
    # Differential: the disabled gate must agree, and it always pays the pass.
    entries.clear()
    with gate_disabled():
        off = checks.evaluate(_rule(pattern), root)
    assert _hit_tuple(off) == _hit_tuple(hit)
    assert _passes_on(entries, pattern, text) >= 1, "disabled gate skipped a file"


# --- behaviors 2-6: skips and non-skips ----------------------------------------------


def test_b2_len_without_any_group_member_is_skipped(tmp_path, log) -> None:
    _check(tmp_path, log, LEN_PATTERN, "n = len(x)\n", skip=True)


@pytest.mark.parametrize("text", ["n = len(self.history)\n", "n = len( messages)\n"])
def test_b3_a_member_present_runs_the_regex_and_locates(tmp_path, log, text) -> None:
    _check(tmp_path, log, LEN_PATTERN, text, skip=False)


@pytest.mark.parametrize("text,skip", [
    ("foo = gamma\n", True),
    ("bar = beta\n", False),
    ("foo = alpha\n", False),
    ("baz = beta\n", True),      # first group unmet, second met
])
def test_b4_every_mandatory_group_counts(tmp_path, log, text, skip) -> None:
    _check(tmp_path, log, r"(?:foo|bar)\s*=\s*(?:alpha|beta)", text, skip=skip)


@pytest.mark.parametrize("text,skip", [
    ("ccdd\n", False),
    ("aaz cc\n", True),
    ("bbx\n", False),
    ("ccee\n", False),
])
def test_b5_top_level_alternation_is_a_disjunction(tmp_path, log, text, skip) -> None:
    _check(tmp_path, log, r"(?:aa|bb)x|cc(?:dd|ee)", text, skip=skip)


def test_b5_text_holding_clause_members_but_no_match_is_still_correct(
        tmp_path, log) -> None:
    """Members present in the wrong order: the gate admits, the regex decides."""
    root = _one_file(tmp_path, "x aa dd cc\n")
    pattern = r"(?:aa|bb)x|cc(?:dd|ee)"
    hit = checks.evaluate(_rule(pattern), root)
    with gate_disabled():
        off = checks.evaluate(_rule(pattern), root)
    assert _hit_tuple(hit) == _hit_tuple(off)
    assert not hit.matched


@pytest.mark.parametrize("pattern", [
    r"len\((?:self\.)?x\)",
    r"len\((?:self\.)*x\)",
    r"len\((?:self\.){0,2}x\)",
    r"len\((?:self\.|other\.)??x\)",
    r"len\((?:self\.)*?x\)",
])
def test_b6_optional_groups_never_require_a_member(tmp_path, log, pattern) -> None:
    _check(tmp_path, log, pattern, "len(x)\n", skip=False)


# --- behavior 7: unprovable stays unskipped ------------------------------------------


@pytest.mark.parametrize("pattern", [
    r"(?x) len \( (?:messages|history)",             # verbose global flag
    r"len(?x: \s )(?:messages|history)",              # verbose scoped flag group
    r"\w+(?:messages|history)|\d+",                    # an alternative is unprovable
    r"len\s*\(",                                       # no clause at all
    r"len\s*\((?:messages|history)?",                  # only an optional group
])
def test_b7_unprovable_patterns_get_none_and_the_regex_runs(
        tmp_path, log, pattern) -> None:
    accessor = getattr(checks, ACCESSOR)
    assert accessor(pattern) is None
    assert accessor(pattern, ascii_text=True) is None
    text = "n = size(q)\n"
    root = _one_file(tmp_path, text)
    log.clear()
    on = checks.evaluate(_rule(pattern), root)
    passes_on = _passes_on(log, pattern, text)
    log.clear()
    with gate_disabled():
        off = checks.evaluate(_rule(pattern), root)
    assert _hit_tuple(on) == _hit_tuple(off)
    # Inert: exactly as many passes as with the gate disabled.
    assert passes_on == _passes_on(log, pattern, text)


def test_b7_a_provable_pattern_does_get_terms() -> None:
    """Two-sided control for b7: the accessor is not simply always None."""
    assert getattr(checks, ACCESSOR)(LEN_PATTERN) is not None


# --- behavior 8: fold safety ---------------------------------------------------------

FOLD_PATTERN = r"(?i)(?:STORE|cache)_x"


@pytest.mark.parametrize("text,skip", [
    ("\u017ftore_x \u00e9\n", False),   # long s folds to s under re.IGNORECASE
    ("Store_X\n", False),
    ("CACHE_x\n", False),
    ("tore_x\n", True),
])
def test_b8_fold_safety(tmp_path, log, text, skip) -> None:
    _check(tmp_path, log, FOLD_PATTERN, text, skip=skip)


def test_b8_kelvin_sign_and_dotted_i_are_not_skipped(tmp_path, log) -> None:
    """Other Unicode case-fold hazards: KELVIN SIGN folds to k, I-dot to i."""
    _check(tmp_path, log, r"(?i)(?:bac|ma)k_(?:lid|xx)", "ma\u212a_l\u0130d \n",
           skip=False)


# --- behavior 9: seam floor ----------------------------------------------------------


def test_b9_a_none_literal_seam_pays_every_pass(tmp_path, log, monkeypatch) -> None:
    monkeypatch.setattr(checks, "required_literal_sets", lambda *a, **k: None)
    text = "n = len(x)\n"
    root = _one_file(tmp_path, text)
    hit = checks.evaluate(_rule(LEN_PATTERN), root)
    assert not hit.matched
    assert _passes_on(log, LEN_PATTERN, text) == 1


# --- behaviors 1 and 10, differential: seeded grammar fuzz ---------------------------

_ATOMS = ("ab", "cd", "s", "ki", "x", r"\.", "_", r"\s*", r"\s+", "id", "st")
_QUANTS = ("", "", "", "?", "*", "+", "{2}", "{0,1}", "{1,2}", "{2,}", "??", "+?")
_SEPS = ("", " ", ".", "_", "\n", "\u017f", "\u212a", "\u0130", "z")


def _lit(rng: random.Random, tokens: list[str]) -> str:
    parts = [rng.choice(_ATOMS) for _ in range(rng.randint(1, 3))]
    for part in parts:
        if not part.startswith("\\"):
            tokens.append(part)
    return "".join(parts)


def _group(rng: random.Random, tokens: list[str], depth: int) -> str:
    alts = []
    for _ in range(rng.randint(1, 3)):
        if depth < 1 and rng.random() < 0.25:
            alts.append(_lit(rng, tokens) + _group(rng, tokens, depth + 1))
        else:
            alts.append(_lit(rng, tokens))
    opener = rng.choice(("(?:", "(?:", "(", "(?P<g%d>" % rng.randint(0, 9)))
    # A named group may appear once per pattern; keep it valid by only using (?: here.
    if opener.startswith("(?P"):
        opener = "(?:"
    quant = rng.choice(_QUANTS) if depth == 0 else ""
    return opener + "|".join(alts) + ")" + quant


def _pattern(rng: random.Random) -> tuple[str, list[str]]:
    tokens: list[str] = []
    branches = []
    for _ in range(rng.randint(1, 3)):
        pieces = []
        for _ in range(rng.randint(1, 4)):
            pieces.append(_group(rng, tokens, 0) if rng.random() < 0.55
                          else _lit(rng, tokens))
        branches.append("".join(pieces))
    prefix = rng.choice(("", "", "", "(?i)", r"\b"))
    return prefix + "|".join(branches), tokens


def _texts(rng: random.Random, tokens: list[str], n: int) -> list[str]:
    out = []
    for _ in range(n):
        words = [rng.choice(tokens) for _ in range(rng.randint(1, 6))]
        if rng.random() < 0.3:
            words = [w.upper() if rng.random() < 0.5 else w for w in words]
        text = "".join(w + rng.choice(_SEPS) for w in words)
        out.append(text + "\n")
    return out


def test_b1_b10_seeded_fuzz_gate_on_equals_gate_off(tmp_path, log) -> None:
    """Random grouped/alternated/quantified patterns: on == off for every target.

    Each pattern gets one tmp target of 10 files built from its own literal pieces,
    so roughly a third of the files match. Equality of the whole RuleHit with the gate
    disabled is the soundness proof; the pass counts prove the gate did skip work.
    """
    rng = random.Random(465)
    totals = Counter()
    for index in range(160):
        pattern, tokens = _pattern(rng)
        try:
            re.compile(pattern)
        except re.error:
            continue
        texts = _texts(rng, tokens, 10)
        root = tmp_path / f"t{index}"
        root.mkdir()
        for i, text in enumerate(texts):
            (root / f"f{i}.py").write_text(text, encoding="utf-8")
        truth = sum(1 for t in texts if re.search(pattern, t, re.MULTILINE))
        log.clear()
        on = checks.evaluate(_rule(pattern), root)
        passes_on = len(log)
        log.clear()
        with gate_disabled():
            off = checks.evaluate(_rule(pattern), root)
        passes_off = len(log)
        assert _hit_tuple(on) == _hit_tuple(off), (pattern, texts)
        assert on.matched is (truth > 0), (pattern, texts)
        assert passes_on <= passes_off, pattern
        totals["patterns"] += 1
        totals["matching_files"] += truth
        totals["passes_on"] += passes_on
        totals["passes_off"] += passes_off
    assert totals["patterns"] >= 100, totals
    assert totals["matching_files"] >= 100, f"non-vacuity: {totals}"
    assert totals["passes_on"] < totals["passes_off"], f"gate never skipped: {totals}"


def test_b10_live_patterns_on_equals_off_over_the_corpus(tmp_path, log) -> None:
    """Every live content pattern WITH clause terms, over a copy of src/ and tools/.

    The gate-on RuleHit must equal the gate-off one; at least one clause-bearing
    pattern must match some corpus file, and the gate must skip at least one pass.
    """
    root = tmp_path / "corpus"
    count = 0
    for sub in ("src", "tools"):
        for path in sorted((ROOT / sub).rglob("*.py")):
            dest = root / path.relative_to(ROOT)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, dest)
            count += 1
    assert count >= 10
    patterns: set[str] = set()

    def collect(node) -> None:
        if isinstance(node, dict):
            if node.get("kind") == "content_matches" and isinstance(
                    node.get("pattern"), str):
                patterns.add(node["pattern"])
            for value in node.values():
                collect(value)
        elif isinstance(node, list):
            for value in node:
                collect(value)

    import json
    for path in sorted(LIVE_GAPS.glob("*.json")):
        collect(json.loads(path.read_text(encoding="utf-8")).get("check"))
    assert len(patterns) >= 50
    accessor = getattr(checks, ACCESSOR)
    clause_patterns = [p for p in sorted(patterns)
                       if accessor(p) is not None or accessor(p, ascii_text=True)
                       is not None]
    assert len(clause_patterns) >= 5, "non-vacuity: almost no live pattern has clauses"
    matched = skipped = 0
    for pattern in clause_patterns:
        rule = {"kind": "content_matches", "globs": ["**/*.py"], "pattern": pattern}
        log.clear()
        on = checks.evaluate(rule, root)
        passes_on = len(log)
        log.clear()
        with gate_disabled():
            off = checks.evaluate(rule, root)
        passes_off = len(log)
        assert _hit_tuple(on) == _hit_tuple(off), pattern
        matched += on.matched
        skipped += passes_off - passes_on
    assert matched >= 1, "non-vacuity: no clause-bearing live pattern matched"
    assert skipped >= 1, "non-vacuity: the gate skipped nothing over the corpus"


# --- behavior 1, end to end through the CLI on a small target ------------------------


def _cli(argv: list[str]) -> tuple[int, str, str]:
    from agent_gap_radar.cli import main

    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = main(argv)
        except SystemExit as exc:
            code = exc.code if isinstance(exc.code, int) else 1
    return int(code or 0), out.getvalue(), err.getvalue()


SMALL_TARGET = {
    "agent.py": "class Agent:\n    def run(self):\n        n = len(self.messages)\n"
                "        return self.llm.invoke(self.history)\n",
    "tools.py": "import json\n\ndef call_tool(name, args):\n"
                "    return json.dumps({'tool': name, 'args': args})\n",
    "store.py": "CACHE = {}\n\ndef store_x(key, value):\n    CACHE[key] = value\n",
    "unicode.py": "# \u017ftore_x \u00e9 \u212a\n",
    "tests/test_agent.py": "def test_len():\n    assert len([1]) == 1\n",
    "README.md": "An agent with retries, a planner and memory.\n",
}


@pytest.mark.parametrize("extra", [[], ["--json"]])
def test_b1_cli_scan_is_byte_identical_with_the_gate_disabled(
        tmp_path, log, extra) -> None:
    target = tmp_path / "svc"
    for rel, text in SMALL_TARGET.items():
        path = target / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    argv = ["scan", str(target), "--gaps", str(ROOT), "--name", "svc", *extra]
    log.clear()
    on = _cli(argv)
    passes_on = len(log)
    log.clear()
    with gate_disabled():
        off = _cli(argv)
    passes_off = len(log)
    assert on == off
    code, out, err = on
    assert code == 0, err
    assert out.endswith("\n") and not out.endswith("\n\n")
    assert passes_on < passes_off, (passes_on, passes_off)
