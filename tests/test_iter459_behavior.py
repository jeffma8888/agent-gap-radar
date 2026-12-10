"""Iteration 459 behaviors: CHK-057 (GAP-058) bounds its brace spans so a scan stays linear.

`pm.md` (row 180): iter 458's CHK-057 patterns kept two unbounded `[^{}]*` spans around
`for` (in the env lookahead and in the comprehension pass-through arm), so one large
brace-free file cost a scan about 60 s. The fix bounds every such span to `[^{}]{0,400}`
and must move no verdict on the iter-458 cases, the record fixtures or radar's self-scan.

BLACK-BOX, AND THE ISOLATION CONTRACT IS HONORED. Every expectation comes from `pm.md`
and is measured by RUNNING the product (`radar scan --json`, `radar validate`,
`radar show`, the public `run_check` the fixture harness uses, the public literal
extractors `pm.md` names) or by reading the register's published record data. Nothing
was read from `src/`, from the engineer's or reviewer's notes, or from any diff.

STRUCTURAL CHOICES:

* **No wall-clock assert (ship hazard H2).** Behavior 2's timings live in tester.md.
  The suite pins the CAUSE structurally instead: no pattern keeps an unbounded
  `[^{}]*` span, and no alternative has two unbounded negated-class spans around `for`.
* **This file must not move radar's own self-scan.** Every fixture line is assembled
  at run time from split tokens, so this module's text never spells an exec call, a
  model-SDK import, an env keyword or an environment pass-through.
* **The old register is a `git archive 5fac240 gaps` extraction** (a past commit, not
  HEAD, so the ship commit cannot move it); when the sha is unreachable (shallow clone)
  the tests needing it SKIP with a reason naming the sha, never pass vacuously.
* Every scan target is a tmp git repo with its files staged; no network.

RETARGETED IN ITER 460 (row 181). The `{0,400}` bound failed OPEN on a comprehension
over 400 chars, so iter 460 replaced each `[^{}]{0,400}\bfor\b[^{}]{0,400}` with the
tempered `(?:(?!\bfor\b)[^{}])*\bfor\b[^{}]*`, which restores 5fac240's verdicts and
stays linear. The tests below that pinned the bound byte-exact, or forbade every
`[^{}]*`, now pin the tempered span instead: same coverage, new target.

RETARGETED AGAIN IN ITER 461 (row 182). The span before `for` now steps over one level of
balanced braces (the `BRACE_TEMPERED` token below), so a whole-environment
comprehension with an f-string or a dict lookup ahead of its `for` reads PRESENT. The
live-record pins below target `BRACE_PAIR`; the structural rule masks both tempered tokens
(each guards every step with a negative lookahead for `for`) before it looks for a span into `for`.
"""

from __future__ import annotations

import contextlib
import io
import json
import pathlib
import re
import shutil
import subprocess
import tarfile

import pytest

from agent_gap_radar import checks
from agent_gap_radar.checks import Verdict, run_check
from agent_gap_radar.cli import main
from agent_gap_radar.registry import load_all

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
LIVE_GAPS = REPO_ROOT / "gaps"
GAP = "GAP-058"
OLD_SHA = "5fac240"

UNBOUNDED = "[^{}]" + "*"
BOUNDED = "[^{}]" + "{0,400}"
#: The iter-460 brace-side span: it cannot cross a `for`, so it stops at the first one.
TEMPERED = r"(?:(?!\bfor\b)[^{}])*"
#: 5fac240's span pair around `for`, and the pair iter 460 rewrote it to.
OLD_PAIR = UNBOUNDED + r"\bfor\b" + UNBOUNDED
NEW_PAIR = TEMPERED + r"\bfor\b" + UNBOUNDED
#: Iter 461's brace-aware span and the pair the live record now carries.
BRACE_TEMPERED = r"(?:(?!\bfor\b)(?:[^{}]|\{[^{}]*\}))*"
BRACE_PAIR = BRACE_TEMPERED + r"\bfor\b" + UNBOUNDED
_PLACEHOLDER = "\x00"
#: A negated-class span (plain or bounded) that runs straight into `\bfor\b`.
_SPAN_INTO_FOR = re.compile(r"\[\^[^\]]*\](?:[*+]|\{[^}]*\})\\bfor\\b")

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="git not available")

# ---- split tokens: this module's own text must not trip any register rule ----------
_SUB = "sub" + "process"
_ENVIRON = "os." + "environ"
_KW = "en" + "v="
_SDK = "anth" + "ropic"
_CREATE = "client.mess" + "ages.cre" + "ate"

HEADER = (f"import os\nimport {_SUB}\n\nfrom {_SDK} import An" + "thropic\n\n"
          "client = An" + "thropic()\n\n\n"
          "def step(goal):\n"
          f"    {_CREATE}(model=\"m\", max_tokens=1, messages=[])\n")
BARE = f'    {_SUB}.run(["ls"])\n'

CASES: dict[str, dict[str, str]] = {
    "bare": {"app/agent.py": HEADER + BARE},
    "path_allowlist": {
        "app/agent.py": HEADER + f'    {_SUB}.run(["ls"], {_KW}{{"PATH": {_ENVIRON}["PATH"]}})\n'},
    "denylist_comprehension": {
        "app/agent.py": HEADER + (f'    {_SUB}.run(["ls"], {_KW}{{k: v for k, v in '
                                  f'{_ENVIRON}.items() if k not in {{"GIT_DIR"}}}})\n')},
    "spread": {
        "app/agent.py": HEADER + f'    {_SUB}.run(["ls"], {_KW}{{**{_ENVIRON}, "A": "1"}})\n'},
    "unrelated_settings": {
        "app/agent.py": HEADER + BARE,
        "settings.py": "en" + 'v = {"stage": "prod"}\n'},
}

EXPECTED = {
    "bare": "PRESENT",
    "path_allowlist": "ABSENT",
    "denylist_comprehension": "PRESENT",
    "spread": "PRESENT",
    "unrelated_settings": "PRESENT",
}

_PAD = "\n".join(f"        # keep only what a child needs; padding line {i:02d}" for i in range(8))
#: A denylist comprehension whose brace sits more than 400 characters before `for`.
LONG_COMPREHENSION = {
    "app/agent.py": HEADER + (f'    {_SUB}.run(["ls"], {_KW}{{\n{_PAD}\n'
                              f'        k: v for k, v in {_ENVIRON}.items() if k != "GIT_DIR"}})\n')}

#: The iter-458 sentence the new one must follow (anchored on its opening words).
PRIOR_SENTENCE = "It also credits any mapping passed to the exec call by name"
#: How that sentence ends since iter 461 corrected its verdict claim.
PRIOR_SENTENCE_END = "also appears in its code. "


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _run(*argv: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = main(list(argv))
        except SystemExit as exc:  # pragma: no cover - argparse refusal
            code = exc.code if isinstance(exc.code, int) else 2
    return int(code or 0), out.getvalue(), err.getvalue()


def _git_target(root: pathlib.Path, tree: dict[str, str]) -> pathlib.Path:
    root.mkdir(parents=True)
    for rel, body in tree.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(root)], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True, capture_output=True)
    listed = subprocess.run(["git", "-C", str(root), "ls-files"], check=True,
                            capture_output=True, text=True).stdout.split()
    assert sorted(listed) == sorted(tree), listed  # premise: every file is tracked
    return root


def _finding(target: pathlib.Path, gaps: pathlib.Path) -> dict:
    code, out, err = _run("scan", str(target), "--json", "--gaps", str(gaps), "--gap", GAP)
    assert code == 0, err
    (finding,) = json.loads(out)["findings"]
    assert finding["gap_id"] == GAP
    return finding


def _record_at(gaps: pathlib.Path) -> dict:
    (path,) = sorted(gaps.glob(f"{GAP}-*.json"))
    return json.loads(path.read_text(encoding="utf-8"))


def _rules(rule: dict):
    yield rule
    for child in rule.get("rules", []) or []:
        yield from _rules(child)


def _patterns(record: dict) -> list[str]:
    check = record["check"]
    out = []
    for key in ("applies_when", "present_when", "mitigated_when"):
        if check.get(key):
            out.extend(r["pattern"] for r in _rules(check[key]) if "pattern" in r)
    return out


def _named_patterns(record: dict) -> dict[str, str]:
    check = record["check"]
    absent = [r for r in _rules(check["present_when"]) if r.get("kind") == "content_absent"]
    through = [r for r in _rules(check["present_when"])
               if r.get("kind") == "content_matches" and "for" in r["pattern"]]
    assert len(absent) == 1 and len(through) == 1, (absent, through)
    return {"content_absent": absent[0]["pattern"], "pass_through": through[0]["pattern"],
            "mitigated_when": check["mitigated_when"]["pattern"]}


def _top_level_alternatives(pattern: str) -> list[str]:
    """Split on `|` at depth 0, outside character classes (escape-aware)."""
    parts, depth, cls, cur, i = [], 0, False, "", 0
    while i < len(pattern):
        ch = pattern[i]
        if ch == "\\":
            cur += pattern[i:i + 2]
            i += 2
            continue
        if cls:
            if ch == "]":
                cls = False
        elif ch == "[":
            cls = True
            if pattern[i + 1:i + 2] == "]" or pattern[i + 1:i + 3] == "^]":
                cur += pattern[i:i + 2]
                i += 2
                continue
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif ch == "|" and depth == 0:
            parts.append(cur)
            cur = ""
            i += 1
            continue
        cur += ch
        i += 1
    parts.append(cur)
    return parts


def _strip_tempered(pattern: str) -> str:
    """Mask both tempered tokens; each step of either is guarded by `(?!\\bfor\\b)`."""
    return pattern.replace(BRACE_TEMPERED, _PLACEHOLDER).replace(TEMPERED, _PLACEHOLDER)


def _two_unbounded_spans_around_for(pattern: str) -> list[str]:
    """Every alternative that keeps an unbounded negated-class span before AND after `for`."""
    span = r"\[\^[^\]]*\][*+]"
    shape = re.compile(span + r".*\\bfor\\b.*" + span, re.S)
    bad = []
    for alt in _top_level_alternatives(_strip_tempered(pattern)):
        for sub in _top_level_alternatives(alt) + [alt]:
            if shape.search(sub):
                bad.append(sub)
    return bad


def violations(record: dict) -> list[str]:
    """Behavior 1's structural rule, as a function so the red control can reuse it."""
    found = []
    for p in _patterns(record):
        if _SPAN_INTO_FOR.search(_strip_tempered(p)):
            found.append(f"span that can cross for in /{p}/")
        found.extend(f"two unbounded spans around for: /{s}/" for s in _two_unbounded_spans_around_for(p))
    return found


def _bytes_changed_ids(old_gaps: pathlib.Path, new_gaps: pathlib.Path) -> set[str]:
    """Record ids whose JSON bytes differ between two registers (retargeted in iter 463).

    The guard means "engine and record both unchanged -> outcome unchanged"; a later edit to
    another record's own pattern legitimately moves its rendered "(no match) searched" locator.
    """
    old = {p.name[:7]: p.read_bytes() for p in old_gaps.glob("GAP-*.json")}
    new = {p.name[:7]: p.read_bytes() for p in new_gaps.glob("GAP-*.json")}
    return {gid for gid in old.keys() | new.keys() if old.get(gid) != new.get(gid)}


@pytest.fixture(scope="module")
def old_gaps(tmp_path_factory) -> pathlib.Path:
    probe = subprocess.run(["git", "-C", str(REPO_ROOT), "cat-file", "-e", f"{OLD_SHA}^{{commit}}"],
                           capture_output=True)
    if probe.returncode != 0:
        pytest.skip(f"register sha {OLD_SHA} is unreachable (shallow clone?)")
    blob = subprocess.run(["git", "-C", str(REPO_ROOT), "archive", "--format=tar", OLD_SHA, "gaps"],
                          capture_output=True, check=True).stdout
    dest = tmp_path_factory.mktemp("old_register")
    with tarfile.open(fileobj=io.BytesIO(blob)) as tar:
        tar.extractall(dest, filter="data")
    gaps = dest / "gaps"
    assert len(list(gaps.glob("GAP-*.json"))) >= 100, "old register extraction is empty"
    return gaps


# ---------------------------------------------------------------------------
# Behavior 1: no unbounded span (structural, no clock)
# ---------------------------------------------------------------------------

def test_b1_no_pattern_keeps_a_brace_span_that_crosses_for():
    """Retargeted in iter 460: every span ending at `for` is tempered, and no bound remains."""
    pats = _patterns(_record_at(LIVE_GAPS))
    assert len(pats) == 5, pats  # applies, exec, absent, pass-through, mitigated
    assert [p for p in pats if _SPAN_INTO_FOR.search(p)] == []
    assert [p for p in pats if BOUNDED in p] == []
    assert sum(p.count(BRACE_PAIR) for p in pats) == 3


def test_b1_live_record_has_no_violations():
    assert violations(_record_at(LIVE_GAPS)) == []


def test_b1_lookahead_and_pass_through_spans_read_tempered():
    """Retargeted in iter 460 from the `{0,400}` bound to the tempered span."""
    named = _named_patterns(_record_at(LIVE_GAPS))
    lookahead = BRACE_PAIR + r"\bos\.environ\b"
    assert f"(?!{lookahead})" in named["content_absent"]
    assert f"(?!{lookahead})" in named["mitigated_when"]
    assert "\\{" + BRACE_PAIR + r"\bin\s+os\.environ\.(?:items|keys)\(" in named["pass_through"]


def test_b1_every_former_span_pair_is_now_tempered(old_gaps):
    """Exactly 5fac240's span pairs moved, each to the tempered pair; nothing else changed."""
    old = _patterns(_record_at(old_gaps))
    new = _patterns(_record_at(LIVE_GAPS))
    assert sum(p.count(UNBOUNDED) for p in old) == 6  # premise: 2+2 lookahead, 2 pass-through
    assert sum(p.count(OLD_PAIR) for p in old) == 3
    assert [p.replace(OLD_PAIR, BRACE_PAIR) for p in old] == new


def test_b1_two_span_detector_has_teeth():
    assert _two_unbounded_spans_around_for(r"\{[^{}]*\bfor\b[^{}]*\bin\s+x") != []
    assert _two_unbounded_spans_around_for(r"a|(?![^{}]*\bfor\b[^{}]*\bos\.environ\b)") != []
    assert _two_unbounded_spans_around_for(r"\{[^{}]{0,400}\bfor\b[^{}]{0,400}\bin") == []
    assert _two_unbounded_spans_around_for("\\{" + NEW_PAIR + r"\bin\s+x") == []
    assert _SPAN_INTO_FOR.search(r"\{[^{}]{0,400}\bfor\b") and _SPAN_INTO_FOR.search(OLD_PAIR)
    assert _SPAN_INTO_FOR.search(NEW_PAIR) is None
    assert _two_unbounded_spans_around_for("\\{" + BRACE_PAIR + r"\bin\s+x") == []
    assert _SPAN_INTO_FOR.search(_strip_tempered(BRACE_PAIR)) is None
    assert violations({"check": {"mitigated_when": {"pattern": "\\{" + BRACE_PAIR + "x"}}}) == []


def test_b1_all_patterns_compile():
    compiled = [re.compile(p) for p in _patterns(_record_at(LIVE_GAPS))]
    assert len(compiled) == 5 and all(isinstance(c, re.Pattern) for c in compiled)


# ---------------------------------------------------------------------------
# Behavior 3: verdicts unchanged on the iter-458 cases (live and old register)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("name", sorted(CASES))
def test_b3_case_verdicts_on_live_register(tmp_path, name):
    assert _finding(_git_target(tmp_path / name, CASES[name]), LIVE_GAPS)["verdict"] == EXPECTED[name]


@pytest.mark.parametrize("name", sorted(CASES))
def test_b3_case_findings_identical_to_old_register(tmp_path, old_gaps, name):
    """Identical, except a `(no match) searched ... for /<pattern>/` note renders the new text."""
    target = _git_target(tmp_path / name, CASES[name])
    new, old = _finding(target, LIVE_GAPS), _finding(target, old_gaps)
    notes_new, notes_old = new.pop("location_notes", []), old.pop("location_notes", [])
    assert new == old
    assert notes_new == [n.replace(OLD_PAIR, BRACE_PAIR) for n in notes_old]
    assert all(n.startswith("(no match) searched") for n in notes_new if n not in notes_old)


def test_b3_iter458_module_is_present_and_pins_the_same_cases():
    text = (REPO_ROOT / "tests" / "test_iter458_behavior.py").read_text(encoding="utf-8")
    assert "def test_b1_to_b5_pin_fixture_verdicts" in text


# ---------------------------------------------------------------------------
# Behavior 4: the record's own fixtures
# ---------------------------------------------------------------------------

def _gap(gaps: pathlib.Path, gid: str):
    (gap,) = [g for g in load_all(gaps) if g.id == gid]
    return gap


@pytest.mark.parametrize("side, expected", [("bad", "PRESENT"), ("good", "ABSENT")])
def test_b4_record_fixtures_through_scan_json(tmp_path, side, expected):
    tree = getattr(_gap(LIVE_GAPS, GAP).check.fixtures, side)
    assert _finding(_git_target(tmp_path / side, tree), LIVE_GAPS)["verdict"] == expected


# ---------------------------------------------------------------------------
# Behavior 5: self-scan byte-identical to the 5fac240 register
# ---------------------------------------------------------------------------

def _self_scan(gaps: pathlib.Path) -> dict:
    code, out, err = _run("scan", str(REPO_ROOT), "--json", "--gaps", str(gaps))
    assert code == 0, err
    return {f["gap_id"]: f for f in json.loads(out)["findings"]}


@pytest.fixture(scope="module")
def self_new() -> dict:
    return _self_scan(LIVE_GAPS)


@pytest.fixture(scope="module")
def self_old(old_gaps) -> dict:
    return _self_scan(old_gaps)


def test_b5_gap058_self_scan_finding_byte_identical(self_new, self_old):
    assert self_new[GAP]["verdict"] == "MANUAL"
    assert json.dumps(self_new[GAP], sort_keys=True) == json.dumps(self_old[GAP], sort_keys=True)


def test_b5_every_self_scan_finding_byte_identical(self_new, self_old):
    assert sorted(self_new) == sorted(self_old)
    assert len(self_new) >= 119
    moved = sorted(g for g in self_new
                   if json.dumps(self_new[g], sort_keys=True) != json.dumps(self_old[g], sort_keys=True))
    assert moved == []


# ---------------------------------------------------------------------------
# Behavior 6: both registers, every record's fixtures, no verdict change
# ---------------------------------------------------------------------------

def _materialise(root: pathlib.Path, tree: dict[str, str]) -> pathlib.Path:
    root.mkdir(parents=True, exist_ok=True)
    for rel, body in tree.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf-8")
    return root


def _fixture_outcomes(gaps: pathlib.Path, root: pathlib.Path) -> dict:
    result = {}
    for gap in load_all(gaps):
        if gap.check is None or gap.check.fixtures is None:
            continue
        for side in ("bad", "good"):
            target = _materialise(root / gap.id / side, getattr(gap.check.fixtures, side))
            o = run_check(gap.check.model_dump(exclude_none=True), target)
            result[(gap.id, side)] = (o.verdict, o.reason, list(o.locations))
    return result


def test_b6_no_fixture_verdict_moves_across_registers(tmp_path, old_gaps):
    new = _fixture_outcomes(LIVE_GAPS, tmp_path / "new")
    old = _fixture_outcomes(old_gaps, tmp_path / "old")
    assert sorted(new) == sorted(old)
    assert len(new) >= 200
    assert {k: v[0] for k, v in new.items()} == {k: v[0] for k, v in old.items()}
    assert new[(GAP, "bad")][0] is Verdict.PRESENT and new[(GAP, "good")][0] is Verdict.ABSENT


def test_b6_only_diff_is_a_pattern_rendering_locator(tmp_path, old_gaps):
    new = _fixture_outcomes(LIVE_GAPS, tmp_path / "new")
    old = _fixture_outcomes(old_gaps, tmp_path / "old")
    dropped = _bytes_changed_ids(old_gaps, LIVE_GAPS) - {GAP}
    assert (GAP, "bad") in new and (GAP, "good") in new  # the guard's own subject is never dropped
    new = {key: val for key, val in new.items() if key[0] not in dropped}
    for key in sorted(new):
        if new[key] == old[key]:
            continue
        assert key[0] == GAP, key
        assert new[key][1] == old[key][1], key  # reason unchanged
        n_locs, o_locs = new[key][2], old[key][2]
        assert len(n_locs) == len(o_locs), key
        for n, o in zip(n_locs, o_locs):
            if n != o:
                assert n.startswith("(no match) searched") and o.startswith("(no match) searched"), (n, o)
                assert n == o.replace(OLD_PAIR, BRACE_PAIR), (n, o)


# ---------------------------------------------------------------------------
# Behavior 7: the rationale stays honest
# ---------------------------------------------------------------------------

def _new_sentence(rationale: str) -> str:
    start = rationale.index(PRIOR_SENTENCE)
    after = rationale[start:]
    # the iter-458 sentence ends at PRIOR_SENTENCE_END; the next sentence is iter 460's,
    # and it carries no ". " of its own (iter 461's sentence follows it)
    tail = after.split(PRIOR_SENTENCE_END, 1)[1]
    return tail.split(" Treat locators as evidence", 1)[0].split(". ", 1)[0].rstrip(".") + "."


def test_b7_rationale_names_the_first_for_stop():
    """Retargeted in iter 460: the sentence names the tempered stop, not a 400-char window."""
    rationale = _record_at(LIVE_GAPS)["check"]["rationale"]
    sentence = _new_sentence(rationale)
    assert sentence == ("The comprehension arm and the env lookahead stop their brace-side span at "
                        "the first for, so a scan of a large brace-free file stays linear without "
                        "narrowing which comprehensions are seen."), sentence
    assert "400 characters" not in rationale and "ABSENT rather than PRESENT" not in rationale


def test_b7_sentence_sits_between_prior_sentence_and_treat_locators():
    rationale = _record_at(LIVE_GAPS)["check"]["rationale"]
    sentence = _new_sentence(rationale)
    i_prior = rationale.index(PRIOR_SENTENCE)
    i_new = rationale.index(sentence)
    i_treat = rationale.index("Treat locators as evidence")
    assert i_prior < i_new < i_treat


def test_b7_rationale_claim_matches_observed_over_bound_verdict(tmp_path):
    """Honesty: a comprehension over 400 chars now reads PRESENT, and no sentence says otherwise.

    Iter 459's bound made this case read ABSENT (fail-open); iter 460's tempered span
    restores 5fac240's PRESENT, so the rationale must not claim any other verdict for it.
    """
    observed = _finding(_git_target(tmp_path / "long", LONG_COMPREHENSION), LIVE_GAPS)["verdict"]
    assert observed == "PRESENT", observed
    sentence = _new_sentence(_record_at(LIVE_GAPS)["check"]["rationale"])
    assert "ABSENT" not in sentence and "PRESENT" not in sentence, sentence


def test_b7_show_renders_the_sentence_with_one_trailing_newline():
    sentence = _new_sentence(_record_at(LIVE_GAPS)["check"]["rationale"])
    code, out, err = _run("show", GAP, str(LIVE_GAPS))
    assert code == 0, err
    assert sentence in out
    assert out.endswith("\n") and not out.endswith("\n\n")


def test_b7_validate_exits_zero():
    code, out, err = _run("validate", str(LIVE_GAPS))
    assert code == 0, err
    assert "record(s) valid" in out


# ---------------------------------------------------------------------------
# Behavior 8: red control -- the 5fac240 record fails behavior 1's rule
# ---------------------------------------------------------------------------

def test_b8_old_record_fails_the_structural_rule(old_gaps):
    found = violations(_record_at(old_gaps))
    assert any(v.startswith("span that can cross for") for v in found), found
    assert any(v.startswith("two unbounded spans around for") for v in found), found


def test_b8_swapped_register_fails_and_restored_register_passes(tmp_path, old_gaps):
    swapped = tmp_path / "gaps"
    shutil.copytree(LIVE_GAPS, swapped)
    (live,) = sorted(swapped.glob(f"{GAP}-*.json"))
    (old,) = sorted(old_gaps.glob(f"{GAP}-*.json"))
    original = live.read_bytes()
    live.write_bytes(old.read_bytes())
    assert violations(_record_at(swapped)) != []
    live.write_bytes(original)
    assert violations(_record_at(swapped)) == []


# ---------------------------------------------------------------------------
# Behavior 9: the engine's view of each pattern is unchanged
# ---------------------------------------------------------------------------

def _pairs(old_gaps):
    old = _patterns(_record_at(old_gaps))
    new = _patterns(_record_at(LIVE_GAPS))
    assert len(old) == len(new) == 5
    return list(zip(old, new))


def test_b9_required_literal_sets_equal(old_gaps):
    for o, n in _pairs(old_gaps):
        assert checks.required_literal_sets(o) == checks.required_literal_sets(n), n


def test_b9_required_literals_equal(old_gaps):
    for o, n in _pairs(old_gaps):
        assert checks.required_literals(o) == checks.required_literals(n), n


def test_b9_folded_fast_path_equal_modulo_the_span_rewrite(old_gaps):
    for o, n in _pairs(old_gaps):
        fo, fn = checks._folded_fast_path(o), checks._folded_fast_path(n)
        if fo is None:
            assert fn is None, n
        else:
            assert isinstance(fn, str), n
            assert fo.replace(OLD_PAIR, BRACE_PAIR) == fn, n


def test_b9_iter364_register_pins_still_named():
    text = (REPO_ROOT / "tests" / "test_iter364_behavior.py").read_text(encoding="utf-8")
    assert "REGISTER_DISTINCT = 362" in text and "OLD_ACCEPTED = 160" in text
