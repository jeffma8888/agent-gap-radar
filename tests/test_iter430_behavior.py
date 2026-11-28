"""Iteration 430 behaviors: the ``scan --json`` key enumeration names every key the tool emits.

THE ISOLATION CONTRACT IS HONORED.  Every expectation comes from ``pm.md``'s Expected
Behaviors 1-8, the committed ``docs/CONSUMER_CONTRACT.md`` and from RUNNING the CLI; no
test was written from the implementation source, the engineer's or reviewer's notes, or
any diff.

The emitted key sets here come from the PUBLIC interface -- ``radar scan ... --json`` run
in ONE child interpreter over a JSON job list -- not from the in-process ``scan_json`` the
iter-118 oracle uses, so the equality is checked by a second, independent route.  The
sentence is read by this module's own reader and cross-checked against the shared
``_key_enumeration`` helpers.

Ship hazards: no sha, no line number, no ``git show HEAD`` baseline (H1) -- every
"unchanged" claim is a fixed literal or an invariance; no wall-clock bound (H2); no
optional extra (H3).
"""

from __future__ import annotations

import ast
import json
import os
import pathlib
import re
import subprocess
import sys

import pytest

from _key_enumeration import (
    contract_text,
    documented_keys,
    emitted_keys,
    enumeration_sentence,
    key_set_defects,
)
from test_iter02_behavior import MARKER, _record, _write_register

REPO = pathlib.Path(__file__).resolve().parents[1]
TESTS = REPO / "tests"
CONTRACT = REPO / "docs" / "CONSUMER_CONTRACT.md"
ANCHOR = "A gate gets a stable object:"

CHILD = r"""
import contextlib, io, json, sys
from agent_gap_radar.cli import main
jobs = json.loads(sys.stdin.read())
res = []
for args in jobs:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            rc = main(args)
        except SystemExit as e:
            rc = e.code if isinstance(e.code, int) else (0 if e.code is None else 2)
    res.append([rc or 0, out.getvalue(), err.getvalue()])
sys.stdout.write(json.dumps(res))
"""

#: The sentence's backticked tokens IN ORDER, as the spec (behavior 1) fixes them:
#: the 23 pre-430 tokens plus `match`, `exclude`, `radar_documents` after the top-level
#: `layer` and before `records_applied`. `layer` is the only repeat (top level + per finding).
SENTENCE_TOKENS = [
    "target", "target_name", "confidence_floor", "layer",
    "match", "exclude", "radar_documents",
    "records_applied", "counts", "uncheckable", "findings", "baseline",
    "gap_id", "title", "layer", "gap_type", "verdict", "priority", "confidence",
    "below_floor", "reason", "question", "locations", "build_hypothesis", "status",
    "location_notes", "skipped_files",
]
NEW = ["match", "exclude", "radar_documents"]
TOP_LEVEL_MAXIMAL = SENTENCE_TOKENS[:12]
PER_FINDING = SENTENCE_TOKENS[12:]
FLAGLESS_TOP = [k for k in TOP_LEVEL_MAXIMAL if k not in NEW]

MATCH_TEXT = "GAP-80"
GLOB = "vendor/**"
DOC_NAME = "radar-baseline.json"

#: The 13 iter-118 nodes the PM measured red on a prose-only change (behavior 7): each
#: must still be DEFINED -- re-pinned by extension, never deleted.
REPINNED_NODES = [
    "test_b2_documented_equals_emitted_over_the_committed_document",
    "test_b3_a_documented_token_the_tool_never_emits_is_reported_as_extra",
    "test_b4_un_backticking_each_emitted_key_is_reported_as_missing",
    "test_b5_rewrapping_the_sentence_is_not_a_defect",
    "test_b6_the_converse_clause_lies_outside_the_scope",
    "test_b2_the_documented_list_also_equals_a_below_floor_payloads_keys",
    "test_b2_the_sentence_lists_each_key_exactly_once",
    "test_b5_the_two_part_reflow_is_caught_only_by_behavior_1s_tail_pin",
    "test_b2_a_backticked_run_holding_a_space_is_ONE_token_not_several",
    "test_b4_a_documented_PHRASE_does_not_satisfy_the_key_it_merely_contains",
    "test_b2_the_space_holding_fixture_really_discriminates_the_token_rule",
]


# ---------------------------------------------------------------------------
# Independent sentence reader (not the shared helper) and the CLI batch.
# ---------------------------------------------------------------------------

def _sentence(text: str) -> str:
    assert text.count(ANCHOR) == 1, "premise: the anchor occurs exactly once"
    start = text.index(ANCHOR)
    end = re.compile(r"\.(?=\s|\Z)").search(text, start + len(ANCHOR))
    assert end is not None, "premise: the sentence is terminated"
    return text[start:end.end()]


def _tokens(chunk: str) -> list[str]:
    return re.findall(r"`([^`\n]+)`", chunk)


def _keys(doc: dict) -> set[str]:
    out = set(doc)
    for f in doc["findings"]:
        out |= set(f)
    return out


def _batch(jobs: list[list[str]]) -> list[tuple[int, str, str]]:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO / "src") + os.pathsep + env.get("PYTHONPATH", "")
    env["PYTHONHASHSEED"] = "0"
    proc = subprocess.run(
        [sys.executable, "-c", CHILD], input=json.dumps(jobs), cwd=REPO, env=env,
        capture_output=True, text=True, timeout=600,
    )
    assert proc.returncode == 0, proc.stderr
    return [tuple(r) for r in json.loads(proc.stdout)]


def _target(root: pathlib.Path) -> pathlib.Path:
    t = root
    (t / "app").mkdir(parents=True)
    (t / "app" / "loop.py").write_text(MARKER + "\n", encoding="utf-8")
    return t


@pytest.fixture(scope="module")
def docs(tmp_path_factory):
    """Every scan this module needs, run through the CLI in ONE child interpreter.

    Register: GAP-800 (above floor) and GAP-801 (model-output only -> below floor), both
    PRESENT on the marker.  Targets: CLEAN (just the marker file) and MAXIMAL (the same
    file + a `vendor/` file the glob narrows away + a committed radar scan document,
    which is the CLI's own `--json` bytes for the clean target).
    """
    base = tmp_path_factory.mktemp("iter430")
    reg = _write_register(base / "reg", [
        _record("GAP-800", 4, 3, 3, check_id="CHK-800"),
        _record("GAP-801", 4, 3, 3, ("model-output",), check_id="CHK-801"),
    ])
    clean = _target(base / "clean")
    maximal = _target(base / "maximal")
    (maximal / "vendor").mkdir()
    (maximal / "vendor" / "lib.py").write_text("x = 1\n", encoding="utf-8")

    first = _batch([["scan", str(clean), "--gaps", str(reg), "--json"]])
    assert first[0][0] == 0, first[0][2]
    (maximal / DOC_NAME).write_text(first[0][1], encoding="utf-8")

    runs = _batch([
        ["scan", str(maximal), "--gaps", str(reg), "--json",
         "--match", MATCH_TEXT, "--exclude", GLOB],
        ["scan", str(clean), "--gaps", str(reg), "--json"],
    ])
    for rc, _out, err in runs:
        assert rc == 0, err
    return {
        "flagless": json.loads(first[0][1]),
        "maximal": json.loads(runs[0][1]),
        "flagless_again": runs[1][1],
        "flagless_bytes": first[0][1],
    }


@pytest.fixture(scope="module")
def text():
    return CONTRACT.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# Behavior 1 -- the sentence names the three keys.
# ---------------------------------------------------------------------------

def test_b1_the_sentence_tokens_in_order_are_the_fixed_26_key_list(text):
    assert _tokens(_sentence(text)) == SENTENCE_TOKENS


def test_b1_the_sentence_has_26_distinct_tokens_and_only_layer_repeats(text):
    toks = _tokens(_sentence(text))
    assert len(set(toks)) == 26
    repeats = sorted({t for t in toks if toks.count(t) > 1})
    assert repeats == ["layer"]
    assert toks.count("layer") == 2


def test_b1_the_three_new_tokens_sit_after_layer_and_before_records_applied(text):
    toks = _tokens(_sentence(text))
    i = toks.index("layer")
    j = toks.index("records_applied")
    assert toks[i + 1:j] == NEW


def test_b1_the_sentence_ends_with_skipped_files_and_has_one_terminator(text):
    s = _sentence(text)
    assert s.endswith("`skipped_files`.")
    assert len(re.findall(r"\.(?=\s|\Z)", s)) == 1


def test_b1_the_independent_reader_agrees_with_the_shared_helper(text):
    assert enumeration_sentence(text) == _sentence(text)
    assert documented_keys(contract_text()) == set(SENTENCE_TOKENS)


# ---------------------------------------------------------------------------
# Behavior 2 -- conditions stated in prose, with no new token.
# ---------------------------------------------------------------------------

def _between(sentence: str, a: str, b: str) -> str:
    flat = " ".join(sentence.split())
    return flat[flat.index(f"`{a}`") + len(a) + 2:flat.index(f"`{b}`")]


def test_b2_each_new_key_carries_its_condition_in_unbackticked_prose(text):
    s = _sentence(text)
    after_match = _between(s, "match", "exclude")
    after_exclude = _between(s, "exclude", "radar_documents")
    after_docs = _between(s, "radar_documents", "records_applied")
    assert "only" in after_match and "--match" in after_match
    assert "only" in after_exclude and "--exclude" in after_exclude
    assert "only" in after_docs and "scan output" in after_docs
    for chunk in (after_match, after_exclude, after_docs):
        assert "`" not in chunk, f"condition prose must not be backticked: {chunk!r}"


def test_b2_no_flag_spelling_is_a_sentence_token(text):
    assert [t for t in _tokens(_sentence(text)) if t.startswith("-") or " " in t] == []


def test_b2_the_obligation_and_converse_stay_outside_the_sentence(text):
    s = _sentence(text)
    outside = text.replace(s, "\0")
    obligation = "Every key the tool emits must appear in this list"
    assert text.count(obligation) == 1
    assert obligation in outside and obligation not in s
    para_start = text.rindex("\n\n", 0, text.index(ANCHOR))
    para = text[para_start:text.index("\n\n", text.index(ANCHOR))]
    assert re.search(r"no key\b[^.]*\bdoes not emit", para) is not None
    assert re.search(r"no key\b[^.]*\bdoes not emit", s) is None


# ---------------------------------------------------------------------------
# Behavior 3 -- a maximal payload exists and carries the three keys (via the CLI).
# ---------------------------------------------------------------------------

def test_b3_the_maximal_cli_payload_carries_all_three_conditional_keys(docs):
    d = docs["maximal"]
    assert d["match"] == MATCH_TEXT
    assert d["exclude"]["globs"] == [GLOB]
    assert d["exclude"]["files"] == 1
    assert d["radar_documents"] == [DOC_NAME]
    assert len(d["findings"]) >= 1


def test_b3_the_flagless_cli_payload_carries_none_of_them(docs):
    assert [k for k in NEW if k in docs["flagless"]] == []
    assert list(docs["flagless"]) == FLAGLESS_TOP


def test_b3_the_emitted_top_level_order_is_the_documented_order(docs, text):
    assert list(docs["maximal"]) == TOP_LEVEL_MAXIMAL
    assert _tokens(_sentence(text))[:12] == list(docs["maximal"])


def test_b3_the_flagless_document_is_stable_across_main_calls(docs):
    # A narrowed, filtered scan run earlier in the same process leaks nothing into a
    # later flagless one: byte-identical to the first flagless run.
    assert docs["flagless_again"] == docs["flagless_bytes"]
    assert docs["flagless_bytes"].endswith("}\n") and not docs["flagless_bytes"].endswith("\n\n")


# ---------------------------------------------------------------------------
# Behavior 4 -- equality is over the union; below-floor findings stay displayed.
# ---------------------------------------------------------------------------

def test_b4_documented_equals_the_union_of_both_cli_payloads(docs, text):
    union = _keys(docs["flagless"]) | _keys(docs["maximal"])
    assert len(union) == 26
    assert set(_tokens(_sentence(text))) == union
    assert key_set_defects(documented_keys(text), union) == ([], [])


def test_b4_the_cli_union_equals_the_shared_helpers_union(docs):
    assert (emitted_keys(docs["flagless"]) | emitted_keys(docs["maximal"])
            == _keys(docs["flagless"]) | _keys(docs["maximal"]))


def test_b4_below_floor_findings_are_displayed_and_keyed_as_documented(docs, text):
    findings = docs["maximal"]["findings"]
    by_id = {f["gap_id"]: f for f in findings}
    assert sorted(by_id) == ["GAP-800", "GAP-801"], "both findings DISPLAYED"
    assert by_id["GAP-801"]["below_floor"] is True
    assert by_id["GAP-800"]["below_floor"] is False
    for f in findings:
        assert list(f) == PER_FINDING
    documented = documented_keys(text)
    floor_union = emitted_keys(docs["flagless"]) | set(docs["maximal"])
    assert key_set_defects(documented, floor_union) == ([], [])


# ---------------------------------------------------------------------------
# Behavior 5 -- the old blindness is pinned.
# ---------------------------------------------------------------------------

def test_b5_a_flagless_only_oracle_sees_exactly_the_three_keys_as_extra(docs, text):
    assert key_set_defects(documented_keys(text), _keys(docs["flagless"])) == (
        [], ["exclude", "match", "radar_documents"])


# ---------------------------------------------------------------------------
# Behavior 6 -- two-sided over the real document (in-memory mutation only).
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("key", NEW)
def test_b6_un_backticking_a_new_key_reports_it_missing(docs, text, key):
    s = _sentence(text)
    assert s.count(f"`{key}`") == 1
    mutated = text.replace(s, s.replace(f"`{key}`", key))
    assert mutated != text
    union = _keys(docs["flagless"]) | _keys(docs["maximal"])
    assert key_set_defects(documented_keys(mutated), union) == ([key], [])
    assert CONTRACT.read_text(encoding="utf-8") == text, "no file on disk edited"


def test_b6_backticking_the_condition_prose_would_read_as_extra(docs, text):
    s = _sentence(text)
    mutated = text.replace(s, s.replace("--match", "`--match`", 1))
    assert mutated != text
    union = _keys(docs["flagless"]) | _keys(docs["maximal"])
    assert key_set_defects(documented_keys(mutated), union) == ([], ["--match"])


# ---------------------------------------------------------------------------
# Behavior 7 -- every other iter-118 claim is kept (extended, not deleted).
# ---------------------------------------------------------------------------

def _iter118_tree():
    return ast.parse((TESTS / "test_iter118_behavior.py").read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", REPINNED_NODES)
def test_b7_each_repinned_iter118_node_is_still_defined(name):
    defs = {n.name for n in ast.walk(_iter118_tree()) if isinstance(n, ast.FunctionDef)}
    assert name in defs


def test_b7_iter118_expected_key_count_is_rebaselined_to_26():
    vals = [n.value.value for n in _iter118_tree().body
            if isinstance(n, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == "EXPECTED_KEY_COUNT" for t in n.targets)
            and isinstance(n.value, ast.Constant)]
    assert vals == [26]
