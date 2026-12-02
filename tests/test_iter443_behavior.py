"""Iteration 443 (hotfix): the register's prd renders are built once per session.

Post-release of c9d98d7 hit the 600 s suite wall at high load. Two iter442 modules each
rendered `radar prd` for every register record, one of them with no memo at all. The
renders now come from ONE session fixture, `prd_docs` in tests/conftest.py, and this
module pins that fixture's contract by inspecting it -- never by rendering the register
a third time.

* The key set and order are compared with the register's own file names, the only
  oracle that cannot drift from what the fixture should cover.
* The restore check compares `registry.load_all` with the function captured HERE, at
  import, which is before any fixture can have patched it.
* The no-re-render check reads the tester module's source: a fixture that called the
  CLI again would still pass every behaviour test, only slower, so text is the witness.
"""

from __future__ import annotations

import ast
import json
import pathlib

from agent_gap_radar import registry
from agent_gap_radar.registry import load_all as ORIGINAL_LOAD_ALL

TESTS = pathlib.Path(__file__).resolve().parent
GAPS = TESTS.parent / "gaps"
TESTER_MODULE = TESTS / "test_iter442_tester_behavior.py"
BEHAVIOR_MODULE = TESTS / "test_iter442_behavior.py"


def _ids() -> list[str]:
    ids = sorted({p.name[:7] for p in GAPS.glob("GAP-*.json")})
    assert ids, "premise: the register holds records"
    return ids


def _fixture_source(path: pathlib.Path, name: str) -> tuple[list[str], str]:
    """`(parameter names, source text)` of the module-level function `name` in `path`."""
    text = path.read_text(encoding="utf-8")
    for node in ast.parse(text).body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return [a.arg for a in node.args.args], ast.get_source_segment(text, node) or ""
    raise AssertionError(f"{path.name} defines no {name!r}")


def test_b1_keys_cover_every_record_in_both_shapes_in_sorted_order(prd_docs):
    expected = [(gid, flag) for gid in _ids() for flag in (False, True)]
    assert list(prd_docs) == expected
    assert len(prd_docs) == 2 * len(list(GAPS.glob("GAP-*.json")))


def test_b1_every_value_is_json_ending_in_exactly_one_newline(prd_docs):
    for key, text in prd_docs.items():
        assert text.endswith("\n") and not text.endswith("\n\n"), key
        doc = json.loads(text)
        assert doc["sourceGap"]["check"], key


def test_b1_the_fixtures_shape_differs_from_the_plain_shape_somewhere(prd_docs):
    """A build that ignored the flag would hand the tester's fixture arm plain docs."""
    assert any(prd_docs[(gid, True)] != prd_docs[(gid, False)] for gid in _ids())


def test_b2_load_all_is_the_original_function_after_the_build(prd_docs):
    assert prd_docs
    assert registry.load_all is ORIGINAL_LOAD_ALL


def test_b2_the_memo_parses_a_directory_once_and_hands_out_copies():
    import conftest  # noqa: PLC0415  (tests/ is on sys.path; this is the live conftest)

    calls: list[str] = []

    def real(directory):
        calls.append(str(directory))
        return ["record"]

    memo = conftest._memo_load_all(real)
    first = memo(GAPS)
    first.append("mutated by a caller")
    assert memo(GAPS) == ["record"]
    assert calls == [str(GAPS)]


def test_b4_tester_fixtures_read_prd_docs_and_render_nothing(prd_docs):
    for name in ("checks", "fixture_checks"):
        params, source = _fixture_source(TESTER_MODULE, name)
        assert "prd_docs" in params, (name, params)
        assert "main(" not in source and "_prd(" not in source, name
    # the tester module's `checks` covers every record: rebuild it from its own source
    # recipe over the session docs, one entry per register file.
    checks = {gid: json.loads(prd_docs[(gid, False)])["sourceGap"]["check"] for gid in _ids()}
    assert len(checks) == len(list(GAPS.glob("GAP-*.json")))


def test_b3_behavior_docs_fixture_returns_the_session_renders():
    params, source = _fixture_source(BEHAVIOR_MODULE, "docs")
    assert "prd_docs" in params, params
    assert "_run(" not in source and "main(" not in source, source
