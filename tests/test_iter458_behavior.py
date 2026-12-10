"""Iteration 458 behaviors: CHK-057 (GAP-058) stops crediting whole-environment pass-throughs.

`pm.md` (row 179): CHK-057 credited ANY `env = {` as a scoped child environment, so a
denylist comprehension over the environment, a `{**environ, ...}` spread, and an
unrelated mapping in another file all read ABSENT ("mitigated") although the child
still inherits every credential. The narrowed register credits only an `env=` CALL
keyword that is not a whole-environment pass-through, and reads such a pass-through
anywhere in a Python file as the gap signature instead.

BLACK-BOX, AND THE ISOLATION CONTRACT IS HONORED. Every expectation comes from `pm.md`
and is measured by RUNNING the product (`radar scan --json`, `radar validate`, the
public `run_check` the existing fixture harness uses) or by reading the register's
published record data. Nothing was read from `src/`, from the engineer's or reviewer's
notes, or from any diff.

STRUCTURAL CHOICES:

* **This file must not move radar's own self-scan.** It is a tracked `.py` file once
  shipped, and the register's content rules read test files too. So every fixture line
  is assembled at run time from split tokens (`_SUB`, `_ENVIRON`, ...): the source text
  of this module never spells an exec call, a model-SDK import, or an env keyword.
* **The old register is a `git archive e079f41 gaps` extraction**, built once per
  module; when the sha is unreachable (shallow clone) the tests needing it SKIP with a
  reason naming the sha, never pass vacuously.
* Every target is a tmp git repo with its files staged (`git ls-files` lists the
  index); no network, no global git config, no wall-clock bound.
"""

from __future__ import annotations

import contextlib
import io
import json
import pathlib
import shutil
import subprocess
import tarfile

import pytest

from agent_gap_radar.checks import Verdict, run_check
from agent_gap_radar.cli import main
from agent_gap_radar.registry import load_all

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
LIVE_GAPS = REPO_ROOT / "gaps"
GAP = "GAP-058"
OLD_SHA = "e079f41"

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="git not available")

# ---- split tokens: this module's own text must not trip any register rule ----------
_SUB = "sub" + "process"
_ENVIRON = "os." + "environ"
_KW = "en" + "v="
_SDK = "open" + "ai"

HEADER = f"import {_SDK}\nimport {_SUB}\nimport os\n"
BARE = f'{_SUB}.run(["ls"])'

FIXTURES: dict[str, dict[str, str]] = {
    "b1_bare": {"agent.py": HEADER + BARE + "\n"},
    "b2_path_allowlist": {
        "agent.py": HEADER + f'{_SUB}.run(["ls"], {_KW}{{"PATH": {_ENVIRON}["PATH"]}})\n'},
    "b3_denylist_comprehension": {
        "agent.py": HEADER + (f'{_SUB}.run(["ls"], {_KW}{{k: v for k, v in '
                              f'{_ENVIRON}.items() if k not in {{"GIT_DIR"}}}})\n')},
    "b4_spread": {
        "agent.py": HEADER + f'{_SUB}.run(["ls"], {_KW}{{**{_ENVIRON}, "FOO": "1"}})\n'},
    "b5_unrelated_mapping": {
        "agent.py": HEADER + BARE + "\n",
        "settings.py": "en" + 'v = {"stage": "prod"}\n'},
}

#: Behavior 8, assembled from tokens so this file never spells a pass-through itself.
#: Retargeted in iter 461 (row 182): the sentence's verdict claim was corrected, since such
#: a repo reads PRESENT, and MANUAL only when a scoping signature also appears.
SENTENCE = (
    "It also credits any mapping passed to the exec call by name, such as env=env, "
    "whatever that mapping holds; a whole-environment pass-through anywhere in a Python "
    f"file (**{_ENVIRON}, {_ENVIRON}.copy(), dict({_ENVIRON}), or a comprehension over "
    f"{_ENVIRON}.items()) is read as the signature instead, so such a repo reads PRESENT "
    "rather than ABSENT, or MANUAL when a scoping signature such as env=env also appears "
    "in its code."
)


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
    doc = json.loads(out)
    (finding,) = doc["findings"]
    assert finding["gap_id"] == GAP
    return finding


def _verdict(tmp_path: pathlib.Path, name: str, gaps: pathlib.Path) -> str:
    return _finding(_git_target(tmp_path / name, FIXTURES[name]), gaps)["verdict"]


def _record() -> dict:
    (path,) = sorted(LIVE_GAPS.glob(f"{GAP}-*.json"))
    return json.loads(path.read_text(encoding="utf-8"))


def _rules(rule: dict):
    yield rule
    for child in rule.get("rules", []) or []:
        yield from _rules(child)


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
# Behaviors 1-5: the pin fixtures on the live register
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("name, expected", [
    ("b1_bare", "PRESENT"),
    ("b2_path_allowlist", "ABSENT"),
    ("b3_denylist_comprehension", "PRESENT"),
    ("b4_spread", "PRESENT"),
    ("b5_unrelated_mapping", "PRESENT"),
])
def test_b1_to_b5_pin_fixture_verdicts(tmp_path, name, expected):
    assert _verdict(tmp_path, name, LIVE_GAPS) == expected


def test_b2_allowlist_absent_cites_the_exec_site(tmp_path):
    """The one ABSENT must be a positive mitigation, not a silent drop."""
    finding = _finding(_git_target(tmp_path / "t", FIXTURES["b2_path_allowlist"]), LIVE_GAPS)
    assert finding["verdict"] == "ABSENT"
    assert "agent.py:4" in finding["locations"], finding["locations"]


def test_b5_unrelated_mapping_file_is_not_credited(tmp_path):
    finding = _finding(_git_target(tmp_path / "t", FIXTURES["b5_unrelated_mapping"]), LIVE_GAPS)
    assert not any(loc.startswith("settings.py") for loc in finding["locations"]), finding


# ---------------------------------------------------------------------------
# Behavior 6: the record's own fixtures through the existing harness
# ---------------------------------------------------------------------------

def _materialise(root: pathlib.Path, tree: dict[str, str]) -> pathlib.Path:
    root.mkdir(parents=True, exist_ok=True)
    for rel, body in tree.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf-8")
    return root


def _gap(gaps: pathlib.Path, gid: str):
    (gap,) = [g for g in load_all(gaps) if g.id == gid]
    return gap


@pytest.mark.parametrize("side, expected", [("bad", Verdict.PRESENT), ("good", Verdict.ABSENT)])
def test_b6_own_fixtures(tmp_path, side, expected):
    gap = _gap(LIVE_GAPS, GAP)
    tree = getattr(gap.check.fixtures, side)
    outcome = run_check(gap.check.model_dump(exclude_none=True), _materialise(tmp_path / side, tree))
    assert outcome.verdict is expected, (side, outcome.verdict, outcome.reason)


# ---------------------------------------------------------------------------
# Behavior 7: self-scan -- only GAP-058 moves, to MANUAL, ladder untouched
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


def test_b7_self_scan_gap058_reads_manual(self_new):
    assert self_new[GAP]["verdict"] == "MANUAL"


def test_b7_self_scan_counts(self_new):
    counts: dict[str, int] = {}
    for f in self_new.values():
        counts[f["verdict"]] = counts.get(f["verdict"], 0) + 1
    assert counts == {"ABSENT": 34, "MANUAL": 40, "NOT_APPLICABLE": 36, "PRESENT": 9}


def test_b7_every_other_self_scan_finding_is_byte_identical(self_new, self_old):
    assert sorted(self_new) == sorted(self_old)
    assert len(self_new) == 119
    moved = {g for g in self_new if self_new[g] != self_old[g]}
    assert moved == {GAP}, sorted(moved)
    assert self_old[GAP]["verdict"] == "ABSENT"  # premise: the move is real


def test_b7_gap058_ladder_fields_unchanged(self_new, self_old):
    for key in ("confidence", "below_floor", "priority"):
        assert self_new[GAP][key] == self_old[GAP][key], key


def test_b7_iter432_b9_pin_names_the_move():
    text = (REPO_ROOT / "tests" / "test_iter432_behavior.py").read_text(encoding="utf-8")
    start = text.index("def test_b9_self_scan_verdict_counts_unchanged")
    body = text[start:start + 2000].split("\ndef ", 1)[0]
    assert '{"ABSENT": 34, "MANUAL": 40, "NOT_APPLICABLE": 36, "PRESENT": 9}' in body
    assert "458" in body and "MANUAL" in body


# ---------------------------------------------------------------------------
# Acceptance: every other record's own fixtures are byte-identical across registers
# ---------------------------------------------------------------------------

def _fixture_outcomes(gaps: pathlib.Path, root: pathlib.Path) -> dict:
    result = {}
    for gap in load_all(gaps):
        if gap.check is None or gap.check.fixtures is None:
            continue
        for side in ("bad", "good"):
            tree = getattr(gap.check.fixtures, side)
            target = _materialise(root / gap.id / side, tree)
            o = run_check(gap.check.model_dump(exclude_none=True), target)
            result[(gap.id, side)] = (o.verdict, o.reason, list(o.locations))
    return result


def test_acceptance_other_records_fixture_outcomes_identical(tmp_path, old_gaps):
    new = _fixture_outcomes(LIVE_GAPS, tmp_path / "new")
    old = _fixture_outcomes(old_gaps, tmp_path / "old")
    assert sorted(new) == sorted(old)
    assert len(new) >= 200
    dropped = _bytes_changed_ids(old_gaps, LIVE_GAPS) - {GAP}
    assert (GAP, "bad") in new and (GAP, "good") in new  # the guard's own subject is never dropped
    new = {key: val for key, val in new.items() if key[0] not in dropped}
    changed = sorted({key[0] for key in new if new[key] != old[key]})
    assert set(changed) <= {GAP}, changed
    for side in ("bad", "good"):
        assert new[(GAP, side)][0] == old[(GAP, side)][0], side  # verdicts unchanged


# ---------------------------------------------------------------------------
# Behavior 8: the rationale names the false credit
# ---------------------------------------------------------------------------

def test_b8_rationale_contains_the_sentence():
    rationale = _record()["check"]["rationale"]
    assert SENTENCE in rationale


def test_b8_sentence_sits_between_the_existing_sentences():
    rationale = _record()["check"]["rationale"]
    i_wrong = rationale.index("What it can get wrong")
    i_new = rationale.index(SENTENCE)
    i_treat = rationale.index("Treat locators as evidence")
    assert i_wrong < i_new < i_treat


def test_b8_show_renders_the_sentence():
    code, out, err = _run("show", GAP, str(LIVE_GAPS))
    assert code == 0, err
    assert SENTENCE in out
    assert out.endswith("\n") and not out.endswith("\n\n")


# ---------------------------------------------------------------------------
# Behavior 9: twin pattern strings, valid register
# ---------------------------------------------------------------------------

def test_b9_absent_and_mitigation_patterns_are_byte_identical():
    check = _record()["check"]
    absent = [r for r in _rules(check["present_when"]) if r.get("kind") == "content_absent"]
    assert len(absent) == 1, absent
    mitigated = check["mitigated_when"]
    assert mitigated["kind"] == "content_matches"
    assert absent[0]["pattern"] == mitigated["pattern"]
    # the credit is tied to a call keyword now: `[(,]` before `env`
    assert mitigated["pattern"].startswith("(?i)[(,]")


def test_b9_present_when_has_a_pass_through_arm():
    check = _record()["check"]
    arms = [r for r in _rules(check["present_when"]) if r.get("kind") == "any_of"]
    assert arms, "present_when has no any_of pass-through arm"
    kinds = {c.get("kind") for arm in arms for c in arm["rules"]}
    assert {"content_absent", "content_matches"} <= kinds


def test_b9_validate_reports_120_records():
    code, out, err = _run("validate", str(LIVE_GAPS))
    assert code == 0, err
    assert "120 gap record(s) valid" in out


# ---------------------------------------------------------------------------
# Behavior 10: red control against the e079f41 register
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("name", ["b3_denylist_comprehension", "b4_spread", "b5_unrelated_mapping"])
def test_b10_old_register_read_the_pin_fixtures_absent(tmp_path, old_gaps, name):
    assert _verdict(tmp_path, name, old_gaps) == "ABSENT"


@pytest.mark.parametrize("name, expected", [("b1_bare", "PRESENT"), ("b2_path_allowlist", "ABSENT")])
def test_b10_old_register_controls_agree(tmp_path, old_gaps, name, expected):
    """Arms 1-2 were already right on the old register: the change is targeted."""
    assert _verdict(tmp_path, name, old_gaps) == expected
