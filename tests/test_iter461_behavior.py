"""Iteration 461 behaviors: CHK-057 (GAP-058) steps over one level of balanced braces.

`pm.md` (row 182): iter 460's tempered token `(?:(?!\\bfor\\b)[^{}])*\\bfor\\b` stopped the
brace-side span at an inner `{`, so a whole-environment comprehension holding an f-string,
a dict lookup or a set comprehension before its `for` was credited as a scoped env mapping
and the repo read ABSENT (a fail-open). Iter 461 widens the token to
`(?:(?!\\bfor\\b)(?:[^{}]|\\{[^{}]*\\}))*\\bfor\\b` in all three GAP-058 spans, and corrects two
verdict claims in the rationale.

BLACK-BOX, AND THE ISOLATION CONTRACT IS HONORED. Every expectation comes from `pm.md`
and is measured by RUNNING the product (`radar scan --json`, `radar validate`,
`radar show`) or by reading published register data and the extractors `pm.md` names.
Nothing was read from `src/`, from the engineer's or reviewer's notes, or from any diff.

STRUCTURAL CHOICES:

* No wall-clock assert (ship hazard H2): the 400 KB timings live in tester.md.
* This module must not move radar's own self-scan once tracked, so every fixture line is
  assembled at run time from split tokens; the module never spells an exec call, a
  model-SDK import, an env keyword or an environment pass-through.
* Targets are plain directories (a scan does not need a git repo). Only the tests that
  need 384f6bb's record (via `git show`) skip when git or the sha is unavailable.
* The "no other record changed vs 384f6bb" test is true only until a later iteration
  edits the register, so it skips once the roadmap ledger names an iteration after 461.
* The 228-tree fixture sweep is a tester-side measurement (tester.md); the committed
  test covers GAP-058's own fixture pair plus a GAP-058-only self-scan.
"""

from __future__ import annotations

import contextlib
import copy
import io
import json
import pathlib
import re
import shutil
import subprocess

import pytest

from agent_gap_radar import checks
from agent_gap_radar.cli import main

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
LIVE_GAPS = REPO_ROOT / "gaps"
GAP = "GAP-058"
ITER = 461
SHA_460 = "384f6bb"  # the register iter 461 widens

FOR = r"\bfor\b"
OLD_TOKEN = r"(?:(?!\bfor\b)[^{}])*\bfor\b"
NEW_TOKEN = r"(?:(?!\bfor\b)(?:[^{}]|\{[^{}]*\}))*\bfor\b"
NEW_TEMPER = NEW_TOKEN[: -len(FOR)]

MANUAL_OLD = "so such a repo reads MANUAL rather than ABSENT."
MANUAL_NEW = ("so such a repo reads PRESENT rather than ABSENT, or MANUAL when a scoping "
              "signature such as env=env also appears in its code.")
SENT_460 = ("The comprehension arm and the env lookahead stop their brace-side span at the "
            "first for, so a scan of a large brace-free file stays linear without narrowing "
            "which comprehensions are seen.")
_ENV_ITEMS = "os." + "environ" + ".items()"
SENT_461 = (" The span before that for steps over one level of balanced braces, so an "
            "f-string, a dict lookup or a set comprehension ahead of the for is still seen; "
            "a brace nested two deep there, as in "
            '{k: {"a": {"b": v}}["a"]["b"] f' + 'or k, v in ' + _ENV_ITEMS + "}, is still read "
            "as a scoped mapping, so that form reads ABSENT.")

# ---- split tokens: this module's own text must not trip any register rule ----------
_SUB = "sub" + "process"
_ENVIRON = "os." + "environ"
_KW = "en" + "v="
_SDK = "anth" + "ropic"
_FOR = "f" + "or"

HEADER = f"import {_SDK}\nimport os, {_SUB}\n"


def _call(x: str) -> str:
    return HEADER + f'{_SUB}.run(["ls"], {_KW}{x})\n'


_DENY = f'{_FOR} k, v in {_ENVIRON}.items() if k != "GIT_DIR"}}'
NESTED_PASS = {
    "fstring_value": '{k: f"{v}" ' + _DENY,
    "fstring_key": '{f"{k}": v ' + _DENY,
    "dict_lookup": '{k: {"a": v}["a"] ' + _DENY,
    "set_comprehension": '{k: ",".join({x ' + _FOR + ' x in v}) ' + _DENY,
}
SCOPED = {
    "allowlist_nested": '{k: {"a": v}["a"] ' + _FOR + " k, v in ALLOWED.items()}",
    "literal_nested_dict": '{"PATH": "/usr/bin", "X": {"a": 1}}',
    "path_allowlist": '{"PATH": ' + _ENVIRON + '["PATH"]}',
}
DEPTH2 = '{k: {"a": {"b": v}}["a"]["b"] ' + _FOR + " k, v in " + _ENVIRON + ".items()}"
WHOLE = {"spread": "{**" + _ENVIRON + "}", "copy": _ENVIRON + ".copy()"}
BY_NAME = HEADER + f"en" + f"v = dict({_ENVIRON})\n" + f'{_SUB}.run(["ls"], {_KW}en' + "v)\n"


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
    if shutil.which("git") is None:
        pytest.skip("git not available")
    if _git("cat-file", "-e", f"{sha}^{{commit}}").returncode != 0:
        pytest.skip(f"register sha {sha} is unreachable (shallow clone?)")


def _record_path(gaps: pathlib.Path) -> pathlib.Path:
    (path,) = sorted(gaps.glob(f"{GAP}-*.json"))
    return path


def _live_record() -> dict:
    return json.loads(_record_path(LIVE_GAPS).read_text(encoding="utf-8"))


def _old_bytes() -> bytes:
    _need(SHA_460)
    proc = _git("show", f"{SHA_460}:gaps/{_record_path(LIVE_GAPS).name}")
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


@pytest.fixture(scope="module")
def reg_460(tmp_path_factory) -> pathlib.Path:
    blob = _old_bytes()
    dest = tmp_path_factory.mktemp("r460") / "gaps"
    shutil.copytree(LIVE_GAPS, dest)
    _record_path(dest).write_bytes(blob)
    return dest


def _target(root: pathlib.Path, files: dict[str, str]) -> pathlib.Path:
    root.mkdir(parents=True)
    for rel, body in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf-8")
    return root


def _verdict(target: pathlib.Path, gaps: pathlib.Path = LIVE_GAPS) -> str:
    code, out, err = _run("scan", "--json", "--gaps", str(gaps), "--gap", GAP, str(target))
    assert code == 0, err
    findings = json.loads(out)["findings"]
    assert len(findings) == 1 and findings[0]["gap_id"] == GAP, findings
    return findings[0]["verdict"]


@pytest.fixture(scope="module")
def targets(tmp_path_factory) -> dict[str, pathlib.Path]:
    base = tmp_path_factory.mktemp("t461")
    bodies = {**{k: _call(v) for k, v in NESTED_PASS.items()},
              **{k: _call(v) for k, v in SCOPED.items()},
              **{k: _call(v) for k, v in WHOLE.items()},
              "depth2": _call(DEPTH2), "by_name": BY_NAME}
    return {k: _target(base / k, {"a.py": body}) for k, body in bodies.items()}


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
    if isinstance(node, dict):
        return {k: (fn(v) if k == "pattern" and isinstance(v, str) else _map_patterns(v, fn))
                for k, v in node.items()}
    if isinstance(node, list):
        return [_map_patterns(v, fn) for v in node]
    return node


# ---------------------------------------------------------------------------
# premises: the fixture text is what pm.md's table names
# ---------------------------------------------------------------------------

def test_premise_fixture_forms_match_the_pm_table():
    assert _call(NESTED_PASS["fstring_value"]).endswith(
        '], ' + _KW + '{k: f"{v}" ' + _FOR + ' k, v in ' + _ENVIRON
        + '.items() if k != "GIT_DIR"})\n')
    assert "{x " + _FOR + " x in v}" in NESTED_PASS["set_comprehension"]
    assert DEPTH2.count("{") == 3 and _ENVIRON + ".items()" in DEPTH2
    assert BY_NAME.splitlines()[2] == "en" + "v = dict(" + _ENVIRON + ")"
    # the pass-through form sits ONLY in the env= argument (pm.md gotcha)
    for body in NESTED_PASS.values():
        assert _call(body).count(_ENVIRON) == 1


# ---------------------------------------------------------------------------
# B1-B4: verdicts through `radar scan --json --gap GAP-058 <plain dir>`
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("name", sorted(NESTED_PASS))
def test_b1_nested_brace_pass_through_reads_present(targets, name):
    assert _verdict(targets[name]) == "PRESENT"


@pytest.mark.parametrize("name", sorted(NESTED_PASS))
def test_b1_scan_exits_zero_with_one_newline(targets, name):
    code, out, err = _run("scan", "--json", "--gap", GAP, "--gaps", str(LIVE_GAPS),
                          str(targets[name]))
    assert code == 0 and err == ""
    assert out.endswith("}\n") and not out.endswith("\n\n")


@pytest.mark.parametrize("name", sorted(SCOPED))
def test_b2_scoped_controls_read_absent(targets, name):
    assert _verdict(targets[name]) == "ABSENT"


def test_b3_depth2_blind_spot_reads_absent(targets):
    assert _verdict(targets["depth2"]) == "ABSENT"


@pytest.mark.parametrize("name", sorted(WHOLE))
def test_b4_whole_environment_reads_present(targets, name):
    assert _verdict(targets[name]) == "PRESENT"


def test_b4_named_mapping_reads_manual(targets):
    assert _verdict(targets["by_name"]) == "MANUAL"


def test_b4_rationale_verdict_words_match_scan(targets):
    rationale = _live_record()["check"]["rationale"]
    m = re.search(r"so such a repo reads (\w+) rather than ABSENT, or (\w+) when a scoping "
                  r"signature such as env=env", rationale)
    assert m, rationale
    assert {_verdict(targets[k]) for k in WHOLE} == {m.group(1)}
    assert _verdict(targets["by_name"]) == m.group(2)
    d = re.search(r"is still read as a scoped mapping, so that form reads (\w+)\.", rationale)
    assert d and _verdict(targets["depth2"]) == d.group(1)
    assert "MANUAL rather than ABSENT" not in rationale


# ---------------------------------------------------------------------------
# B5: the record is 384f6bb's plus exactly 3 token swaps and 2 rationale edits
# ---------------------------------------------------------------------------

def test_b5_old_record_premise_three_old_tokens():
    old = json.loads(_old_bytes())
    assert sum(p.count(OLD_TOKEN) for p in _patterns(old)) == 3
    assert old["check"]["rationale"].count(MANUAL_OLD) == 1
    assert old["check"]["rationale"].count(SENT_460) == 1


def test_b5_live_record_equals_rebuilt_expectation():
    old = json.loads(_old_bytes())
    expected = _map_patterns(copy.deepcopy(old), lambda p: p.replace(OLD_TOKEN, NEW_TOKEN))
    rat = old["check"]["rationale"].replace(MANUAL_OLD, MANUAL_NEW)
    rat = rat.replace(SENT_460, SENT_460 + SENT_461)
    expected["check"]["rationale"] = rat
    assert _live_record() == expected


def test_b5_live_record_carries_three_new_tokens_and_sentences_once():
    rec = _live_record()
    pats = _patterns(rec)
    assert sum(p.count(NEW_TOKEN) for p in pats) == 3
    assert not any(OLD_TOKEN in p for p in pats)
    rat = rec["check"]["rationale"]
    assert rat.count(SENT_460) == 1 and rat.count(SENT_461) == 1 and rat.count(MANUAL_NEW) == 1


def test_b5_record_bytes_are_canonical_json():
    raw = _record_path(LIVE_GAPS).read_text(encoding="utf-8")
    assert raw == json.dumps(json.loads(raw), indent=2, ensure_ascii=True) + "\n"


def _later_iteration_landed() -> bool:
    text = (REPO_ROOT / "PRODUCT.md").read_text(encoding="utf-8")
    return any(int(n) > ITER for n in re.findall(r"^- iter (\d+) ", text, re.M))


def test_b5_no_other_record_changed_vs_384f6bb():
    if _later_iteration_landed():
        pytest.skip(f"a later iteration than {ITER} has landed")
    _need(SHA_460)
    listed = _git("ls-tree", "--name-only", f"{SHA_460}:gaps").stdout.decode().split()
    assert sorted(listed) == sorted(p.name for p in LIVE_GAPS.iterdir() if p.is_file())
    moved = [n for n in listed
             if (LIVE_GAPS / n).read_bytes() != _git("show", f"{SHA_460}:gaps/{n}").stdout]
    assert moved == [_record_path(LIVE_GAPS).name], moved
    assert _git("diff", "--quiet", SHA_460, "--", "src").returncode == 0


# ---------------------------------------------------------------------------
# B6: fixtures and self-scan identical to 384f6bb's record
# ---------------------------------------------------------------------------

def test_b6_gap058_fixture_pair_verdicts_equal_384f6bb(tmp_path, reg_460):
    fixtures = _live_record()["check"]["fixtures"]
    seen = {}
    for kind in ("good", "bad"):
        tree = _target(tmp_path / kind, fixtures[kind])
        seen[kind] = (_verdict(tree), _verdict(tree, reg_460))
    assert seen["bad"][0] == seen["bad"][1] == "PRESENT"
    assert seen["good"][0] == seen["good"][1]
    assert seen["good"][0] != "PRESENT"


def test_b6_self_scan_gap058_stdout_equal_384f6bb(reg_460):
    new = _run("scan", str(REPO_ROOT), "--json", "--gaps", str(LIVE_GAPS), "--gap", GAP)
    old = _run("scan", str(REPO_ROOT), "--json", "--gaps", str(reg_460), "--gap", GAP)
    assert new[0] == 0 and new[2] == ""
    a, b = json.loads(new[1]), json.loads(old[1])
    # location_notes render the pattern text, which legitimately differs by the token
    for doc in (a, b):
        for f in doc["findings"]:
            f["location_notes"] = [n.replace(OLD_TOKEN, NEW_TOKEN)
                                   for n in f.get("location_notes", [])]
    assert a == b


# ---------------------------------------------------------------------------
# B7: structural brake -- no span before `for` can cross a top-level `for`
# ---------------------------------------------------------------------------

_INTO_FOR = re.compile(r"(?:[*+?}])[+?]?\\bfor\\b")


def untempered_spans(pattern: str) -> list[str]:
    masked = pattern.replace(NEW_TOKEN, "\x00")
    return [m.group(0) for m in _INTO_FOR.finditer(masked)]


def test_b7_live_patterns_have_no_untempered_span_into_for():
    pats = _patterns(_live_record())
    assert any(FOR in p for p in pats)
    for p in pats:
        assert untempered_spans(p) == [], p


@pytest.mark.parametrize("bad", [
    r"\{(?:[^{}]|\{[^{}]*\})*\bfor\b",
    r"\{[^{}]*\bfor\b",
    r"\{[^{}]{0,400}\bfor\b",
    r"\{.+?\bfor\b",
])
def test_b7_detector_has_teeth(bad):
    assert untempered_spans(bad) != []


def test_b7_brace_side_span_stops_at_first_top_level_for():
    rx = re.compile(r"\{" + NEW_TOKEN)
    text = "{a {b} " + _FOR + " c " + _FOR + " d}"
    m = rx.search(text)
    assert m and m.group(0) == "{a {b} " + _FOR
    # a `for` inside a balanced inner group is stepped over; the span ends at the first
    # TOP-LEVEL `for` and never crosses it
    inner = "{x: {y " + _FOR + " y in z} " + _FOR
    m = rx.search(inner + " q " + _FOR + " r}")
    assert m and m.group(0) == inner
    m = rx.search("{a " + _FOR + " b {c} " + _FOR + " d}")
    assert m and m.group(0) == "{a " + _FOR


# ---------------------------------------------------------------------------
# B8: executed red control
# ---------------------------------------------------------------------------

def test_b8_red_control_old_record_reads_absent_live_reads_present(tmp_path, targets):
    gaps = tmp_path / "gaps"
    shutil.copytree(LIVE_GAPS, gaps)
    rec = _record_path(gaps)
    original = rec.read_bytes()
    rec.write_bytes(_old_bytes())
    swapped = {k: _verdict(targets[k], gaps) for k in NESTED_PASS}
    assert swapped == dict.fromkeys(NESTED_PASS, "ABSENT")  # B1 would fail
    rec.write_bytes(original)
    restored = {k: _verdict(targets[k], gaps) for k in NESTED_PASS}
    assert restored == dict.fromkeys(NESTED_PASS, "PRESENT")


def test_b8_old_record_agrees_on_controls(targets, reg_460):
    for k in [*SCOPED, "depth2", "by_name", *WHOLE]:
        assert _verdict(targets[k], reg_460) == _verdict(targets[k]), k


# ---------------------------------------------------------------------------
# B9: validate, prefilter pins
# ---------------------------------------------------------------------------

def test_b9_validate_ok():
    code, out, err = _run("validate", str(LIVE_GAPS))
    assert code == 0 and "valid" in out, err


def _pairs() -> list[tuple[str, str]]:
    old = _patterns(json.loads(_old_bytes()))
    new = _patterns(_live_record())
    assert len(old) == len(new) == 5
    return list(zip(old, new))


def test_b9_prefilter_literals_equal_384f6bb():
    for o, n in _pairs():
        assert checks.required_literal_sets(o) == checks.required_literal_sets(n), n
        assert checks.required_literals(o) == checks.required_literals(n), n


def test_b9_folded_fast_path_equal_modulo_token():
    changed = 0
    for o, n in _pairs():
        fo, fn = checks._folded_fast_path(o), checks._folded_fast_path(n)
        if fo is None:
            assert fn is None, n
            continue
        assert isinstance(fn, str) and fo.replace(OLD_TOKEN, NEW_TOKEN) == fn, n
        changed += fo != fn
    assert changed == 2


def test_new_tests_carry_no_machine_paths():
    text = pathlib.Path(__file__).read_text(encoding="utf-8")
    assert "/Us" + "ers/" not in text and "/ho" + "me/" not in text
