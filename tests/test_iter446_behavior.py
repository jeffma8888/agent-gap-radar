"""Iter 446 hotfix: five fresh-twice self-scans take one side from the run-wide cache.

Why this module exists: the suite outgrew the 600 s post-release cap, and five
determinism tests each computed the same live self-scan twice. Each now keeps ONE fresh
side and reads the other through `tests/_selfscan.py`, which gained a keyword-only
`target` so an absolute-target scan (whose bytes differ from `scan .`) can be cached
under its own key. These pins are cheap on purpose: every `selfscan` call here injects
a fake `compute` and a `tmp_path` cache, so no real scan runs in this module.
"""

from __future__ import annotations

import ast
import hashlib
import json
import pathlib
import re

import pytest

from _selfscan import cache_key, fingerprint, selfscan

TESTS = pathlib.Path(__file__).resolve().parent

#: The five converted sites: (module file, test function name).
CONVERTED = (
    ("test_iter265_behavior.py",
     "test_iter265_b5_scan_json_is_byte_stable_and_ends_in_exactly_one_newline"),
    ("test_iter25_behavior.py",
     "test_b7_every_success_path_exits_0_and_ends_in_exactly_one_newline"),
    ("test_iter110_behavior.py",
     "test_b7_no_other_surface_gained_either_key_and_each_stays_byte_stable"),
    ("test_iter07_behavior.py",
     "test_b7_the_other_verbs_are_unchanged_and_gained_no_strongest_source"),
    ("test_iter63_behavior.py", "test_b9_the_live_scan_stays_deterministic"),
)

#: A call that computes a self-scan fresh; the lookbehind keeps `selfscan(` out.
FRESH_CALL = re.compile(r"(?<![\w.])(?:_run|_radar_bytes|main|scan)\(")

#: Where the cached branch of a converted test ends.
BRANCH_END = re.compile(r"^\s*(?:return\b|continue\b|else:)", re.MULTILINE)

ARGVS = ((), ("--json",), ("--gaps", "gaps", "--json"))


class Fake:
    """A `compute` that records every call and returns a fixed document."""

    def __init__(self) -> None:
        self.calls: list[tuple[tuple[str, ...], dict[str, str]]] = []

    def __call__(self, argv, root, **kwargs):
        self.calls.append((tuple(argv), dict(kwargs)))
        return 0, f"doc {list(argv)} {kwargs}\n", ""


def _two_arg_compute(argv, root):
    """The pre-iter-446 `compute` shape: exactly `(argv, root)`, no keywords."""
    return 0, "two-arg\n", ""


@pytest.fixture()
def tree(tmp_path: pathlib.Path) -> pathlib.Path:
    root = tmp_path / "tree"
    root.mkdir()
    (root / "a.txt").write_text("alpha\n", encoding="utf-8")
    return root


def _head_key(argv, root: pathlib.Path) -> str:
    """HEAD 7934d75's payload, re-implemented here rather than imported."""
    payload = json.dumps({"argv": list(argv), "tree": fingerprint(root)})
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


# (a) -- the "." key is byte-identical to the pre-change key

@pytest.mark.parametrize("argv", ARGVS, ids=[" ".join(a) or "flagless" for a in ARGVS])
def test_a_dot_target_key_equals_the_head_payload(argv, tree):
    assert cache_key(argv, tree) == _head_key(argv, tree)
    assert cache_key(argv, tree, target=".") == _head_key(argv, tree)


# (b) -- a non-"." target is keyed apart and reaches compute

def test_b_other_target_changes_the_key(tree):
    for argv in ARGVS:
        assert cache_key(argv, tree, target="/elsewhere") != cache_key(argv, tree)
        assert cache_key(argv, tree, target="a") != cache_key(argv, tree, target="b")


def test_b_other_target_reaches_compute(tree, tmp_path):
    fake = Fake()
    selfscan(("--json",), cache_dir=tmp_path / "c", root=tree, compute=fake, target="t")
    assert fake.calls == [(("--json",), {"target": "t"})]


def test_b_dot_target_keeps_a_two_argument_compute_working(tree, tmp_path):
    assert selfscan((), cache_dir=tmp_path / "c", root=tree,
                    compute=_two_arg_compute) == (0, "two-arg\n", "")
    assert selfscan((), cache_dir=tmp_path / "c", root=tree,
                    compute=_two_arg_compute) == (0, "two-arg\n", ""), "a hit changed bytes"


def test_b_dot_and_other_target_do_not_share_an_entry(tree, tmp_path):
    fake = Fake()
    dot = selfscan(("--json",), cache_dir=tmp_path / "c", root=tree, compute=fake)
    other = selfscan(("--json",), cache_dir=tmp_path / "c", root=tree, compute=fake,
                     target="t")
    assert dot != other and len(fake.calls) == 2


# (c) -- the same (argv, target) computes once

def test_c_same_argv_and_target_compute_once(tree, tmp_path):
    fake = Fake()
    first = selfscan(("--gaps", "x"), cache_dir=tmp_path / "c", root=tree, compute=fake,
                     target="t")
    second = selfscan(("--gaps", "x"), cache_dir=tmp_path / "c", root=tree, compute=fake,
                      target="t")
    assert first == second and len(fake.calls) == 1


# (d) -- each converted test reads one side through the cache and keeps one fresh side

def _function_source(module: str, name: str) -> str:
    text = (TESTS / module).read_text(encoding="utf-8")
    for node in ast.parse(text).body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return ast.get_source_segment(text, node) or ""
    raise AssertionError(f"{module}: no function {name}")


@pytest.mark.parametrize("module,name", CONVERTED, ids=[m for m, _ in CONVERTED])
def test_d_converted_test_keeps_exactly_one_fresh_side(module, name):
    source = _function_source(module, name)
    at = source.find("selfscan(")
    assert at >= 0, f"{module}::{name} reads no side through selfscan"
    assert "# fresh-vs-cached:" in source, f"{module}::{name} names no fresh-vs-cached site"
    assert len(FRESH_CALL.findall(source[:at])) == 1, source[:at]
    end = BRANCH_END.search(source, at)
    branch = source[at:end.start() if end else len(source)]
    assert not FRESH_CALL.findall(branch), f"{module}::{name}: cached branch runs fresh"


@pytest.mark.parametrize("module", sorted({m for m, _ in CONVERTED}))
def test_d_converted_module_installs_the_run_wide_cache(module):
    text = (TESTS / module).read_text(encoding="utf-8")
    assert "from _selfscan import selfscan, selfscan_run_cache" in text, module
