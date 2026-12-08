"""Iteration 460 behaviors: CHK-057 (GAP-058) spans stop at the first `for`.

`pm.md` (row 181): iter 459 bounded CHK-057's brace spans to `[^{}]{0,400}`. Inside a
negative lookahead that bound fails OPEN: a denylist comprehension over the environment
whose `for` sits more than 400 chars after the brace was credited as a scoped env
mapping, so the repo read ABSENT. Iter 460 replaces each
`[^{}]{0,400}\bfor\b[^{}]{0,400}` with the tempered `(?:(?!\bfor\b)[^{}])*\bfor\b[^{}]*`,
which restores 5fac240's verdicts and keeps a scan linear.

BLACK-BOX, AND THE ISOLATION CONTRACT IS HONORED. Every expectation comes from `pm.md`
and is measured by RUNNING the product (`radar scan --json`, `radar show`,
`radar validate`, the public `run_check` and the literal extractors `pm.md` names) or by
reading the register's published record data. Nothing was read from `src/`, from the
engineer's or reviewer's notes, or from any diff.

STRUCTURAL CHOICES:

* **No wall-clock assert (ship hazard H2).** B3's timings live in tester.md. The suite
  pins the cause structurally (no span before `for` can cross a `for`) plus a seeded
  fuzz that proves the live patterns match exactly where 5fac240's did.
* **This module must not move radar's own self-scan.** Every fixture line is assembled
  at run time from split tokens, so the module's text never spells an exec call, a
  model-SDK import, an env keyword or an environment pass-through.
* **Old registers are the live `gaps/` copy with ONE record swapped in** from
  `git show <sha>:gaps/<file>` (past shas, never HEAD). When a sha is unreachable
  (shallow clone) the tests needing it SKIP with a reason naming the sha.
* Tests that compare the WHOLE register (or `src/`) against 44273dd are true only until
  a later iteration edits them, so they skip once the roadmap ledger names an
  iteration after 460.
"""

from __future__ import annotations

import contextlib
import copy
import io
import json
import pathlib
import random
import re
import shutil
import subprocess

import pytest

from agent_gap_radar import checks
from agent_gap_radar.checks import Verdict, run_check
from agent_gap_radar.cli import main
from agent_gap_radar.registry import load_all

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
LIVE_GAPS = REPO_ROOT / "gaps"
GAP = "GAP-058"
ITER = 460
SHA_458 = "5fac240"  # the unbounded register whose verdicts iter 460 restores
SHA_459 = "44273dd"  # the {0,400}-bounded register iter 460 replaces

FOR = r"\bfor\b"
UNBOUNDED = "[^{}]" + "*"
BOUNDED = "[^{}]" + "{0,400}"
TEMPERED = r"(?:(?!\bfor\b)[^{}])*"
BOUND_PAIR = BOUNDED + FOR + BOUNDED
NEW_PAIR = TEMPERED + FOR + UNBOUNDED
OLD_PAIR = UNBOUNDED + FOR + UNBOUNDED
#: Iter 461 (row 182) widened TEMPERED so the span before `for` may step over one level of
#: balanced braces; the live record carries this pair. Retargeted here, not deleted.
BRACE_TEMPERED = r"(?:(?!\bfor\b)(?:[^{}]|\{[^{}]*\}))*"
BRACE_PAIR = BRACE_TEMPERED + FOR + UNBOUNDED
#: Iter 461's two rationale edits, applied on top of the iter-460 record.
MANUAL_CLAIM_OLD = "so such a repo reads MANUAL rather than ABSENT."
MANUAL_CLAIM_NEW = ("so such a repo reads PRESENT rather than ABSENT, or MANUAL when a scoping "
                    "signature such as env=env also appears in its code.")
BRACE_SENTENCE = (" The span before that for steps over one level of balanced braces, so an "
                  "f-string, a dict lookup or a set comprehension ahead of the for is still seen; "
                  "a brace nested two deep there, as in "
                  '{k: {"a": {"b": v}}["a"]["b"] for k, v in os.environ.items()}, is still read '
                  "as a scoped mapping, so that form reads ABSENT.")

NEW_SENTENCE = ("The comprehension arm and the env lookahead stop their brace-side span at the "
                "first for, so a scan of a large brace-free file stays linear without narrowing "
                "which comprehensions are seen.")
OLD_SENTENCE_START = "The comprehension arm and the env lookahead each look at most 400 characters"

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="git not available")

# ---- split tokens: this module's own text must not trip any register rule ----------
_SUB = "sub" + "process"
_ENVIRON = "os." + "environ"
_KW = "en" + "v="
_SDK = "anth" + "ropic"

HEADER = (f"import os\nimport {_SUB}\nimport {_SDK}\n\n\n"
          "def step():\n    ")


def _tail() -> str:
    return f'f{"or"} k, v in {_ENVIRON}.items() if k not in {{"GIT_DIR"}}}})\n'


def _one_line(n: int) -> tuple[str, int]:
    """A denylist comprehension with exactly `n` chars between `{` and `for`."""
    lead = 'k: (v or "'
    close = '") '
    filler = lead + "x" * (n - len(lead) - len(close)) + close
    return HEADER + f'{_SUB}.run(["ls"], {_KW}{{' + filler + _tail(), len(filler)


def _multi_line(n: int) -> tuple[str, int]:
    """A multi-line comprehension, comment lines between `{` and `for`, >= `n` chars."""
    body, i = "", 0
    while len(body) < n:
        body += f"\n    # drop the caller's repo-local git variables, note {i:03d}"
        i += 1
    body += "\n    k: v\n    "
    return HEADER + f'{_SUB}.run(["ls"], {_KW}{{' + body + _tail(), len(body)


LONG_TARGETS = {
    "c394": _one_line(394),
    "c794": _one_line(794),
    "c1600": _one_line(1600),
    "multi685": _multi_line(685),
}
#: 44273dd's verdict on each long target (the fail-open the iteration fixes).
BOUND_VERDICT = {"c394": "PRESENT", "c794": "ABSENT", "c1600": "ABSENT", "multi685": "ABSENT"}

_BARE_HDR = (f"import os\nimport {_SUB}\n\nfrom {_SDK} import An" + "thropic\n\n"
             "client = An" + "thropic()\n\n\n"
             "def step(goal):\n"
             "    client.mess" + "ages.cre" + "ate(model=\"m\", max_tokens=1, messages=[])\n")
_BARE = f'    {_SUB}.run(["ls"])\n'
ITER458_CASES = {
    "bare": ({"app/agent.py": _BARE_HDR + _BARE}, "PRESENT"),
    "path_allowlist": ({"app/agent.py": _BARE_HDR
                        + f'    {_SUB}.run(["ls"], {_KW}{{"PATH": {_ENVIRON}["PATH"]}})\n'}, "ABSENT"),
    "denylist_comprehension": ({"app/agent.py": _BARE_HDR
                                + f'    {_SUB}.run(["ls"], {_KW}{{k: v ' + _tail()}, "PRESENT"),
    "spread": ({"app/agent.py": _BARE_HDR
                + f'    {_SUB}.run(["ls"], {_KW}{{**{_ENVIRON}, "A": "1"}})\n'}, "PRESENT"),
    "unrelated_settings": ({"app/agent.py": _BARE_HDR + _BARE,
                            "settings.py": "en" + 'v = {"stage": "prod"}\n'}, "PRESENT"),
}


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


def _git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(REPO_ROOT), *args], capture_output=True)


def _need(sha: str) -> None:
    if _git("cat-file", "-e", f"{sha}^{{commit}}").returncode != 0:
        pytest.skip(f"register sha {sha} is unreachable (shallow clone?)")


def _later_iteration_landed() -> bool:
    text = (REPO_ROOT / "PRODUCT.md").read_text(encoding="utf-8")
    return any(int(n) > ITER for n in re.findall(r"^- iter (\d+) ", text, re.M))


def _skip_if_superseded() -> None:
    if _later_iteration_landed():
        pytest.skip(f"a later iteration than {ITER} has landed; this pins the iter-{ITER} diff only")


def _record_path(gaps: pathlib.Path) -> pathlib.Path:
    (path,) = sorted(gaps.glob(f"{GAP}-*.json"))
    return path


def _record_at(gaps: pathlib.Path) -> dict:
    return json.loads(_record_path(gaps).read_text(encoding="utf-8"))


def _old_record_bytes(sha: str) -> bytes:
    _need(sha)
    name = _record_path(LIVE_GAPS).name
    proc = _git("show", f"{sha}:gaps/{name}")
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


def _swapped_register(dest: pathlib.Path, sha: str) -> pathlib.Path:
    blob = _old_record_bytes(sha)
    shutil.copytree(LIVE_GAPS, dest)
    _record_path(dest).write_bytes(blob)
    return dest


@pytest.fixture(scope="module")
def reg_458(tmp_path_factory) -> pathlib.Path:
    return _swapped_register(tmp_path_factory.mktemp("r458") / "gaps", SHA_458)


@pytest.fixture(scope="module")
def reg_459(tmp_path_factory) -> pathlib.Path:
    return _swapped_register(tmp_path_factory.mktemp("r459") / "gaps", SHA_459)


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


@pytest.fixture(scope="module")
def long_targets(tmp_path_factory) -> dict[str, pathlib.Path]:
    base = tmp_path_factory.mktemp("long")
    return {k: _git_target(base / k, {"agent.py": body}) for k, (body, _) in LONG_TARGETS.items()}


def _scan(target: pathlib.Path, gaps: pathlib.Path) -> tuple[int, dict, str]:
    code, out, err = _run("scan", str(target), "--json", "--gaps", str(gaps), "--gap", GAP)
    findings = json.loads(out)["findings"] if code == 0 else []
    assert len(findings) == 1 or code != 0, findings
    return code, (findings[0] if findings else {}), err


def _verdict(target: pathlib.Path, gaps: pathlib.Path) -> str:
    code, finding, err = _scan(target, gaps)
    assert code == 0, err
    assert finding["gap_id"] == GAP
    return finding["verdict"]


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


def _map_patterns(node, fn):
    """Return a deep copy of `node` with `fn` applied to every rule `pattern` string."""
    if isinstance(node, dict):
        return {k: (fn(v) if k == "pattern" and isinstance(v, str) else _map_patterns(v, fn))
                for k, v in node.items()}
    if isinstance(node, list):
        return [_map_patterns(v, fn) for v in node]
    return node


# ---------------------------------------------------------------------------
# B1: exact pattern change
# ---------------------------------------------------------------------------

def test_b1_premise_44273dd_record_holds_three_bound_pairs():
    old = json.loads(_old_record_bytes(SHA_459))
    assert sum(p.count(BOUND_PAIR) for p in _patterns(old)) == 3


def test_b1_live_record_is_44273dd_with_exactly_the_three_spans_and_one_sentence():
    old = json.loads(_old_record_bytes(SHA_459))
    new = _record_at(LIVE_GAPS)
    expected = _map_patterns(copy.deepcopy(old), lambda p: p.replace(BOUND_PAIR, BRACE_PAIR))
    rationale = old["check"]["rationale"]
    start = rationale.index(OLD_SENTENCE_START)
    end = rationale.index(" Treat locators as evidence", start)
    rationale = rationale[:start] + NEW_SENTENCE + BRACE_SENTENCE + rationale[end:]
    expected["check"]["rationale"] = rationale.replace(MANUAL_CLAIM_OLD, MANUAL_CLAIM_NEW)
    assert new == expected


def test_b1_three_tempered_pairs_sit_in_absent_pass_through_and_mitigated():
    check = _record_at(LIVE_GAPS)["check"]
    absent = [r["pattern"] for r in _rules(check["present_when"]) if r.get("kind") == "content_absent"]
    through = [r["pattern"] for r in _rules(check["present_when"])
               if r.get("kind") == "content_matches" and BRACE_PAIR in r["pattern"]]
    assert len(absent) == 1 and absent[0].count(BRACE_PAIR) == 1
    assert len(through) == 1 and through[0].count(BRACE_PAIR) == 1
    assert check["mitigated_when"]["pattern"].count(BRACE_PAIR) == 1
    assert sum(p.count(BRACE_PAIR) for p in _patterns(_record_at(LIVE_GAPS))) == 3


def test_b1_no_other_record_changed_vs_44273dd():
    _skip_if_superseded()
    _need(SHA_459)
    listed = _git("ls-tree", "--name-only", f"{SHA_459}:gaps").stdout.decode().split()
    live = sorted(p.name for p in LIVE_GAPS.iterdir() if p.is_file())
    assert sorted(listed) == live
    moved = [n for n in listed
             if (LIVE_GAPS / n).read_bytes() != _git("show", f"{SHA_459}:gaps/{n}").stdout]
    assert moved == [_record_path(LIVE_GAPS).name], moved


def test_b1_no_src_change_vs_44273dd():
    _skip_if_superseded()
    _need(SHA_459)
    proc = _git("diff", "--quiet", SHA_459, "--", "src")
    assert proc.returncode == 0, "src/ differs from the 44273dd tree"


# ---------------------------------------------------------------------------
# B2: long comprehensions read PRESENT (and the old registers agree / disagree)
# ---------------------------------------------------------------------------

def test_b2_premise_target_lengths():
    assert LONG_TARGETS["c394"][1] == 394
    assert LONG_TARGETS["c794"][1] == 794
    assert LONG_TARGETS["c1600"][1] >= 1600
    assert LONG_TARGETS["multi685"][1] >= 685
    multi = LONG_TARGETS["multi685"][0]
    assert multi.count("\n    #") >= 10  # really multi-line, with comment lines


@pytest.mark.parametrize("name", sorted(LONG_TARGETS))
def test_b2_long_comprehension_reads_present_on_live(long_targets, name):
    code, finding, err = _scan(long_targets[name], LIVE_GAPS)
    assert code == 0, err
    assert finding["gap_id"] == GAP and finding["verdict"] == "PRESENT", finding


@pytest.mark.parametrize("name", sorted(LONG_TARGETS))
def test_b2_5fac240_register_agrees_present(long_targets, reg_458, name):
    assert _verdict(long_targets[name], reg_458) == "PRESENT"


@pytest.mark.parametrize("name", sorted(LONG_TARGETS))
def test_b2_44273dd_register_fails_open_beyond_400(long_targets, reg_459, name):
    assert _verdict(long_targets[name], reg_459) == BOUND_VERDICT[name]


# ---------------------------------------------------------------------------
# B3: linear on the adversaries (correctness only; timings live in tester.md)
# ---------------------------------------------------------------------------

def _adversaries(size: int) -> dict[str, str]:
    line = f"    {'fo' + 'r'} item in items: total += item  # tally\n"
    crowd = "{" + ("fo" + "r ") * 100 + "\n"
    return {"A": "x = {\n" + line * (size // len(line)),
            "B": "f(a, " + _KW + "{\n" + line * (size // len(line)),
            "C": crowd * (size // len(crowd))}


def test_b3_adversaries_give_the_5fac240_match_result():
    """Same match/no-match and start as 5fac240 on small A/B/C inputs (no clock)."""
    old = _patterns(json.loads(_old_record_bytes(SHA_458)))
    new = _patterns(_record_at(LIVE_GAPS))
    assert len(old) == len(new) == 5
    for name, text in _adversaries(8_000).items():
        for o, n in zip(old, new):
            mo, mn = re.search(o, text), re.search(n, text)
            assert (mo is None) == (mn is None), (name, n)
            if mo:
                assert mo.start() == mn.start(), (name, n)


# ---------------------------------------------------------------------------
# B4: structural pin
# ---------------------------------------------------------------------------

_PLACEHOLDER = "\x00"
#: A quantified atom (class, group, escape or dot) that runs straight into `\bfor\b`.
_QUANTIFIED_INTO_FOR = re.compile(r"(?:[*+?]|\{\d*,?\d*\})[+?]?\\bfor\\b")


def _strip_tempered(pattern: str) -> str:
    """Mask both tempered tokens; each carries `(?!\\bfor\\b)` so it cannot cross a `for`."""
    return pattern.replace(BRACE_TEMPERED, _PLACEHOLDER).replace(TEMPERED, _PLACEHOLDER)


def spans_crossing_for(pattern: str) -> list[str]:
    """Every span ending at `\\bfor\\b` that is not a tempered token."""
    stripped = _strip_tempered(pattern)
    return [m.group(0) for m in _QUANTIFIED_INTO_FOR.finditer(stripped)]


def _alternatives(pattern: str) -> list[str]:
    """Every alternative at every nesting depth (escape- and class-aware), plus the whole."""
    out = [pattern]
    stack = [["", ""]]  # per open group: [text of earlier alternatives, current alternative]
    cls, i = False, 0
    while i < len(pattern):
        ch = pattern[i]
        if ch == "\\":
            stack[-1][1] += pattern[i:i + 2]
            i += 2
            continue
        if cls:
            cls = ch != "]"
        elif ch == "[":
            cls = True
        elif ch == "(":
            stack.append(["", ""])
            i += 1
            continue
        elif ch == ")":
            done, alt = stack.pop()
            out.append(alt)
            stack[-1][1] += "(" + done + alt + ")"
            i += 1
            continue
        elif ch == "|":
            out.append(stack[-1][1])
            stack[-1][0] += stack[-1][1] + "|"
            stack[-1][1] = ""
            i += 1
            continue
        stack[-1][1] += ch
        i += 1
    out.append(stack[0][1])
    return out


_TWO_PLAIN = re.compile(r"\[\^\{\}\][*+]\\bfor\\b.*?\[\^\{\}\][*+]|"
                        r"\[\^\{\}\][*+].*\\bfor\\b.*\[\^\{\}\][*+]", re.S)


def two_plain_spans_around_for(pattern: str) -> list[str]:
    """Every alternative holding a plain unbounded `[^{}]*` span before AND after `for`."""
    bad = []
    for alt in _alternatives(pattern):
        stripped = _strip_tempered(alt)
        if _TWO_PLAIN.search(stripped):
            bad.append(alt)
    return bad


def test_b4_every_span_into_for_is_tempered():
    pats = _patterns(_record_at(LIVE_GAPS))
    assert [(p, spans_crossing_for(p)) for p in pats if spans_crossing_for(p)] == []
    fors = sum(_strip_tempered(p).count(FOR) for p in pats)
    assert fors == 3  # each `for` sits behind exactly one tempered span
    assert all(BOUNDED not in p for p in pats)


def test_b4_no_alternative_keeps_two_plain_spans_around_for():
    assert [p for p in _patterns(_record_at(LIVE_GAPS)) if two_plain_spans_around_for(p)] == []


def test_b4_detectors_have_teeth():
    assert two_plain_spans_around_for(r"\{[^{}]*\bfor\b[^{}]*\bin") != []
    assert two_plain_spans_around_for(r"a|(?![^{}]*\bfor\b[^{}]*\bos\.environ\b)") != []
    assert two_plain_spans_around_for("\\{" + NEW_PAIR + r"\bin\s+x") == []
    assert two_plain_spans_around_for("\\{" + BRACE_PAIR + r"\bin\s+x") == []
    assert spans_crossing_for(OLD_PAIR) != [] and spans_crossing_for(BOUND_PAIR) != []
    assert spans_crossing_for(r"\{.*\bfor\b") != []
    # an untempered balanced-group span still crosses a top-level `for`
    assert spans_crossing_for(r"\{(?:[^{}]|\{[^{}]*\})*\bfor\b") != []
    assert spans_crossing_for("\\{" + NEW_PAIR + r"\bin") == []
    assert spans_crossing_for("\\{" + BRACE_PAIR + r"\bin") == []
    old = _patterns(json.loads(_old_record_bytes(SHA_458)))
    assert any(two_plain_spans_around_for(p) for p in old)
    assert any(spans_crossing_for(p) for p in old)
    bound = _patterns(json.loads(_old_record_bytes(SHA_459)))
    assert any(spans_crossing_for(p) for p in bound)


def test_b4_iter459_detector_survives_and_passes_new_pattern():
    mod = pytest.importorskip("test_iter459_behavior")
    detector = mod._two_unbounded_spans_around_for
    assert detector(r"\{[^{}]*\bfor\b[^{}]*\bin") != []
    assert detector("\\{" + NEW_PAIR + r"\bin\s+x") == []
    assert detector("\\{" + BRACE_PAIR + r"\bin\s+x") == []


def test_b4_iter459_tests_are_retargeted_not_deleted():
    text = (REPO_ROOT / "tests" / "test_iter459_behavior.py").read_text(encoding="utf-8")
    defs = set(re.findall(r"^def (test_\w+)", text, re.M))
    assert len(defs) >= 25, sorted(defs)
    for prefix in ("test_b1_", "test_b3_", "test_b5_", "test_b6_", "test_b7_", "test_b8_", "test_b9_"):
        assert any(d.startswith(prefix) for d in defs), prefix
    assert r"(?:(?!\bfor\b)[^{}])*" in text  # the retargeted span is pinned there
    assert 'assert observed == "PRESENT"' in text


# ---------------------------------------------------------------------------
# B5: no other verdict moves vs 5fac240
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("name", sorted(ITER458_CASES))
def test_b5_iter458_cases_keep_their_verdicts(tmp_path, reg_458, name):
    tree, expected = ITER458_CASES[name]
    target = _git_target(tmp_path / name, tree)
    assert _verdict(target, LIVE_GAPS) == expected
    assert _verdict(target, reg_458) == expected


@pytest.mark.parametrize("side, expected", [("bad", "PRESENT"), ("good", "ABSENT")])
def test_b5_record_fixtures(tmp_path, side, expected):
    (gap,) = [g for g in load_all(LIVE_GAPS) if g.id == GAP]
    tree = getattr(gap.check.fixtures, side)
    assert _verdict(_git_target(tmp_path / side, tree), LIVE_GAPS) == expected


def test_b5_gap058_check_over_every_record_fixture_equals_5fac240(tmp_path):
    """CHK-057 (new vs 5fac240) applied to every record's good and bad fixture tree."""
    new_check = [g for g in load_all(LIVE_GAPS) if g.id == GAP][0].check.model_dump(exclude_none=True)
    old_dir = tmp_path / "old"
    old_dir.mkdir()
    (old_dir / _record_path(LIVE_GAPS).name).write_bytes(_old_record_bytes(SHA_458))
    old_check = [g for g in load_all(old_dir) if g.id == GAP][0].check.model_dump(exclude_none=True)
    assert new_check != old_check  # premise: the two checks really differ
    seen = 0
    for gap in load_all(LIVE_GAPS):
        if gap.check is None or gap.check.fixtures is None:
            continue
        for side in ("bad", "good"):
            root = tmp_path / "t" / gap.id / side
            for rel, body in getattr(gap.check.fixtures, side).items():
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(body, encoding="utf-8")
            root.mkdir(parents=True, exist_ok=True)
            assert run_check(new_check, root).verdict == run_check(old_check, root).verdict, (gap.id, side)
            seen += 1
    assert seen >= 200


_TOKENS = ["{", "}", "fo" + "r", "for" + "k", "FO" + "R", " ", "\n", _ENVIRON, ".items(", ".keys(",
           "en" + "v", "=", "(", ",", "k", "v", "in", " in ", "**", "x", "#", "env" + "iron"]


def test_b5_seeded_fuzz_live_patterns_match_where_5fac240_did():
    old = _patterns(json.loads(_old_record_bytes(SHA_458)))
    new = _patterns(_record_at(LIVE_GAPS))
    pairs = [(re.compile(o), re.compile(n)) for o, n in zip(old, new) if o != n]
    assert len(pairs) == 3
    rng = random.Random(460)
    diffs = []
    for _ in range(4000):
        s = "".join(rng.choice(_TOKENS) for _ in range(rng.randint(1, 40)))
        s = rng.choice(["f(a, " + _KW, "f(a," + " en" + "v = ", ""]) + s
        for o, n in pairs:
            mo, mn = o.search(s), n.search(s)
            if (mo is None) != (mn is None) or (mo and mo.start() != mn.start()):
                diffs.append(s)
    assert diffs == []


# ---------------------------------------------------------------------------
# B6: self-scan unchanged vs the 44273dd register
# ---------------------------------------------------------------------------

def _self_scan(gaps: pathlib.Path) -> tuple[int, str, str]:
    return _run("scan", str(REPO_ROOT), "--json", "--gaps", str(gaps))


def test_b6_self_scan_identical_to_44273dd_register(reg_459):
    new, old = _self_scan(LIVE_GAPS), _self_scan(reg_459)
    assert new[0] == old[0] == 0, (new[2], old[2])
    assert new[2] == old[2]
    fn = {f["gap_id"]: f for f in json.loads(new[1])["findings"]}
    fo = {f["gap_id"]: f for f in json.loads(old[1])["findings"]}
    assert sorted(fn) == sorted(fo) and len(fn) >= 119
    assert fn[GAP]["verdict"] == "MANUAL"
    if new[1] != old[1]:  # only GAP-058's pattern-rendering notes may differ
        for gid in fn:
            a, b = dict(fn[gid]), dict(fo[gid])
            if gid == GAP:
                notes_a, notes_b = a.pop("location_notes", []), b.pop("location_notes", [])
                assert notes_a == [x.replace(BOUND_PAIR, BRACE_PAIR) for x in notes_b]
            assert a == b, gid
    assert new[1].endswith("\n") and not new[1].endswith("\n\n")


# ---------------------------------------------------------------------------
# B7: rationale
# ---------------------------------------------------------------------------

def test_b7_rationale_carries_the_new_sentence_verbatim():
    rationale = _record_at(LIVE_GAPS)["check"]["rationale"]
    assert rationale.count(NEW_SENTENCE) == 1
    assert OLD_SENTENCE_START not in rationale
    assert "400 characters" not in rationale and "ABSENT rather than PRESENT" not in rationale


def test_b7_show_ends_in_one_newline_and_validate_ok():
    code, out, err = _run("show", GAP, str(LIVE_GAPS))
    assert code == 0, err
    assert NEW_SENTENCE in out
    assert out.endswith("\n") and not out.endswith("\n\n")
    code, out, err = _run("validate", str(LIVE_GAPS))
    assert code == 0 and "record(s) valid" in out, err


# ---------------------------------------------------------------------------
# B8: executed red control
# ---------------------------------------------------------------------------

def test_b8_swapped_44273dd_record_reads_absent_and_restored_reads_present(tmp_path, long_targets):
    gaps = tmp_path / "gaps"
    shutil.copytree(LIVE_GAPS, gaps)
    rec = _record_path(gaps)
    original = rec.read_bytes()
    rec.write_bytes(_old_record_bytes(SHA_459))
    swapped = {k: _verdict(long_targets[k], gaps) for k in ("c794", "c1600")}
    assert swapped == {"c794": "ABSENT", "c1600": "ABSENT"}  # B2's checks would fail
    rec.write_bytes(original)
    restored = {k: _verdict(long_targets[k], gaps) for k in ("c794", "c1600")}
    assert restored == {"c794": "PRESENT", "c1600": "PRESENT"}


def _pairs_459() -> list[tuple[str, str]]:
    old = _patterns(json.loads(_old_record_bytes(SHA_459)))
    new = _patterns(_record_at(LIVE_GAPS))
    assert len(old) == len(new) == 5
    return list(zip(old, new))


def test_b8_prefilter_literals_equal_44273dd():
    for o, n in _pairs_459():
        assert checks.required_literal_sets(o) == checks.required_literal_sets(n), n
        assert checks.required_literals(o) == checks.required_literals(n), n


def test_b8_folded_fast_path_equal_modulo_span_rewrite():
    for o, n in _pairs_459():
        fo, fn = checks._folded_fast_path(o), checks._folded_fast_path(n)
        if fo is None:
            assert fn is None, n
        else:
            assert isinstance(fn, str) and fo.replace(BOUND_PAIR, BRACE_PAIR) == fn, n


def test_new_tests_carry_no_machine_paths():
    text = pathlib.Path(__file__).read_text(encoding="utf-8")
    assert "/Us" + "ers/" not in text and "/ho" + "me/" not in text
