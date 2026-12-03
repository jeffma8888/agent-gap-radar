"""Iter 447 hotfix: iter 446's approved suite-speed patch re-lands under its own ledger row.

Black-box pins for the spec's Expected Behaviors that a suite can hold without naming
a commit sha (ship hazard H1): the roadmap carries exactly one `- iter 447` hotfix row
and no `- iter 446` row, the `_selfscan` default target is the `"."` key, the five
converted determinism tests still exist unskipped and still read one side from
`selfscan`, and both iter-446 modules and the iter-375 cache module are present.
Byte-identity to the saved patch and "no src/gaps/docs/tools change" were checked by
hand against the base commit (see the iteration's tester report), because pinning a
sha inside the suite would break the moment the ship commits.
"""

from __future__ import annotations

import ast
import pathlib
import re

import pytest

from _selfscan import cache_key, run_direct, selfscan

TESTS = pathlib.Path(__file__).resolve().parent
REPO = TESTS.parent
#: Module-level handle, read per call, so test_iter62's durability sweep can repoint it.
ROADMAP = REPO / "PRODUCT.md"

#: The five converted determinism sites, by module and test-function name.
CONVERTED = (
    ("test_iter07_behavior.py",
     "test_b7_the_other_verbs_are_unchanged_and_gained_no_strongest_source"),
    ("test_iter25_behavior.py",
     "test_b7_every_success_path_exits_0_and_ends_in_exactly_one_newline"),
    ("test_iter63_behavior.py", "test_b9_the_live_scan_stays_deterministic"),
    ("test_iter110_behavior.py",
     "test_b7_no_other_surface_gained_either_key_and_each_stays_byte_stable"),
    ("test_iter265_behavior.py",
     "test_iter265_b5_scan_json_is_byte_stable_and_ends_in_exactly_one_newline"),
)

LEDGER_ROW = re.compile(r"^- iter (\d+) ", re.MULTILINE)


def _ledger_rows(iteration: int) -> list[str]:
    text = ROADMAP.read_text(encoding="utf-8")
    return [line for line in text.splitlines() if line.startswith(f"- iter {iteration} ")]


# ---------------------------------------------------------------- B5: the roadmap row

def test_b5_exactly_one_iter447_ledger_row_names_the_hotfix():
    rows = _ledger_rows(447)
    assert len(rows) == 1, rows
    assert "hotfix suite-speed" in rows[0], rows[0]
    assert "_selfscan" in rows[0], rows[0]


def test_b5_the_unshipped_iteration_446_has_no_ledger_row():
    assert _ledger_rows(446) == [], "the patch's own iter-446 PRODUCT.md hunk was applied"


def test_b5_the_447_row_follows_the_445_row_in_the_done_ledger():
    text = ROADMAP.read_text(encoding="utf-8")
    numbers = [int(n) for n in LEDGER_ROW.findall(text)]
    assert 445 in numbers and 447 in numbers, numbers
    assert numbers.index(447) > numbers.index(445), numbers


# ---------------------------------------------------------------- B2: the "." key

def test_b2_default_target_key_equals_explicit_dot_key(tmp_path):
    (tmp_path / "a.txt").write_text("alpha\n", encoding="utf-8")
    for argv in ((), ("--json",), ("--prd", "GAP-001")):
        assert cache_key(argv, tmp_path) == cache_key(argv, tmp_path, target=".")
        assert cache_key(argv, tmp_path) != cache_key(argv, tmp_path, target=str(tmp_path))


def test_b2_target_is_keyword_only_on_every_entry_point(tmp_path):
    with pytest.raises(TypeError):
        cache_key((), tmp_path, ".")  # type: ignore[misc]
    with pytest.raises(TypeError):
        run_direct((), tmp_path, ".")  # type: ignore[misc]


def test_b2_two_argument_compute_still_works_for_the_dot_target(tmp_path):
    calls: list[tuple[tuple[str, ...], pathlib.Path]] = []

    def compute(argv, root):
        calls.append((tuple(argv), root))
        return 0, "doc\n", ""

    root, cache = tmp_path / "tree", tmp_path / "cache"
    root.mkdir()
    (root / "a.txt").write_text("alpha\n", encoding="utf-8")
    first = selfscan(("--json",), cache_dir=cache, root=root, compute=compute)
    second = selfscan(("--json",), cache_dir=cache, root=root, compute=compute)
    assert first == second == (0, "doc\n", "")
    assert calls == [(("--json",), root)], "a repeated key must be computed once"


def test_b2_iter375_cache_module_is_still_present():
    source = (TESTS / "test_iter375_behavior.py").read_text(encoding="utf-8")
    assert "_selfscan" in source


# ---------------------------------------------------------------- B3: converted sites

def _function(module: str, name: str) -> ast.FunctionDef:
    tree = ast.parse((TESTS / module).read_text(encoding="utf-8"))
    found = [node for node in ast.walk(tree)
             if isinstance(node, ast.FunctionDef) and node.name == name]
    assert len(found) == 1, f"{module}::{name} disappeared or is duplicated"
    return found[0]


@pytest.mark.parametrize(("module", "name"), CONVERTED)
def test_b3_converted_test_exists_and_is_not_skipped(module, name):
    func = _function(module, name)
    decorators = " ".join(ast.unparse(d) for d in func.decorator_list)
    assert "skip" not in decorators and "xfail" not in decorators, decorators
    body = ast.unparse(func)
    assert "pytest.skip" not in body and "pytest.xfail" not in body, name
    assert any(isinstance(node, ast.Assert) for node in ast.walk(func)), "assertions gone"


@pytest.mark.parametrize(("module", "name"), CONVERTED)
def test_b3_converted_test_reads_one_side_from_selfscan(module, name):
    body = ast.unparse(_function(module, name))
    assert re.search(r"(?<![\w.])selfscan\(", body), f"{name} never calls selfscan"


# ---------------------------------------------------------------- B4: new modules land

@pytest.mark.parametrize("module", ["test_iter446_behavior.py",
                                    "test_iter446_tester_behavior.py"])
def test_b4_iter446_modules_are_present_and_hold_tests(module):
    tree = ast.parse((TESTS / module).read_text(encoding="utf-8"))
    tests = [n.name for n in tree.body
             if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]
    assert len(tests) >= 5, (module, tests)
