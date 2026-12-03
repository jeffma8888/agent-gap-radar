"""Iter 446 tester: edges of the `_selfscan` target keyword that the engineer's pins leave open.

`test_iter446_behavior.py` already pins the HEAD-compatible `"."` key, target separation
with a fake `compute`, compute-once and the converted sources. This module adds:

* B1 end to end, through the REAL `run_direct`, on a tiny tmp tree narrowed to one
  record (well under a second, no full scan): a non-`"."` target reaches the scan, is
  cached under its own key, and a hit returns the fresh bytes. If the target were left
  out of the key, the absolute-target call would be served the `"."` document.
* B1 `run_direct` forwards `target` verbatim as `main(["scan", target, *argv])` with
  cwd = `root` (observed through a stand-in `main`).
* B1 the keyword is keyword-only, the explicit `"."` is the default, and the target
  reaches `compute` on every path: no cache configured, the corrupt-entry recompute,
  and the dead-claimer fallback.
* B7 no test id disappears from the five converted modules (counted against HEAD
  7934d75's ids, measured by hand at iter 446).
"""

from __future__ import annotations

import contextlib
import json
import os
import pathlib
import subprocess
import sys

import pytest

import _selfscan
from _selfscan import REPO_ROOT, cache_key, run_direct, selfscan

ONE_RECORD = ("--gaps", str(REPO_ROOT / "gaps"), "--gap", "GAP-001", "--json")


class Fake:
    """A `compute` that records every call's argv and keywords."""

    def __init__(self) -> None:
        self.calls: list[tuple[tuple[str, ...], dict[str, str]]] = []

    def __call__(self, argv, root, **kwargs):
        self.calls.append((tuple(argv), dict(kwargs)))
        return 0, f"doc {kwargs.get('target', '.')}\n", ""


@pytest.fixture()
def tree(tmp_path: pathlib.Path) -> pathlib.Path:
    root = tmp_path / "tree"
    root.mkdir()
    (root / "a.txt").write_text("alpha\n", encoding="utf-8")
    return root


# ---------------------------------------------------------------- B1: real end to end

def test_b1_real_absolute_target_is_cached_apart_from_dot(tree, tmp_path):
    cache = tmp_path / "cache"
    before = _selfscan.compute_count
    dot = selfscan(ONE_RECORD, cache_dir=cache, root=tree)
    absolute = selfscan(ONE_RECORD, cache_dir=cache, root=tree, target=str(tree))
    assert _selfscan.compute_count - before == 2, "a distinct target must be computed"
    assert dot[0] == 0 and absolute[0] == 0, (dot, absolute)
    assert json.loads(dot[1])["target"] == "."
    assert json.loads(absolute[1])["target"] == str(tree), "target never reached the scan"
    assert dot[1] != absolute[1]
    # Both are hits now: no further computation and identical bytes.
    assert selfscan(ONE_RECORD, cache_dir=cache, root=tree, target=str(tree)) == absolute
    assert selfscan(ONE_RECORD, cache_dir=cache, root=tree) == dot
    assert _selfscan.compute_count - before == 2, "a repeated key was recomputed"


def test_b1_real_cached_side_is_byte_equal_to_a_fresh_run(tree, tmp_path):
    cache = tmp_path / "cache"
    cached = selfscan(ONE_RECORD, cache_dir=cache, root=tree, target=str(tree))
    hit = selfscan(ONE_RECORD, cache_dir=cache, root=tree, target=str(tree))
    fresh = run_direct(ONE_RECORD, tree, target=str(tree))
    assert cached == hit == fresh
    assert fresh[1].endswith("\n") and not fresh[1].endswith("\n\n")
    assert len(list(cache.glob("*.json"))) == 1, "one key must publish exactly one entry"


# ------------------------------------------------- B1: run_direct forwards the target

@pytest.mark.parametrize("target", [".", "/some/abs/spelling", "rel"])
def test_b1_run_direct_calls_main_with_scan_target_argv_in_root(target, tree, monkeypatch):
    import agent_gap_radar.cli as cli

    seen: list[tuple[list[str], str]] = []

    def stand_in(argv):
        seen.append((list(argv), os.getcwd()))
        print("out-doc")
        print("err-doc", file=sys.stderr)
        return 1

    monkeypatch.setattr(cli, "main", stand_in)
    kwargs = {} if target == "." else {"target": target}
    code, out, err = run_direct(("--json", "--floor", "3"), tree, **kwargs)
    assert seen == [(["scan", target, "--json", "--floor", "3"], str(tree.resolve()))]
    assert (code, out, err) == (1, "out-doc\n", "err-doc\n")


def test_b1_run_direct_maps_system_exit_and_restores_cwd(tree, monkeypatch):
    import agent_gap_radar.cli as cli

    def exits(argv):
        raise SystemExit(2)

    monkeypatch.setattr(cli, "main", exits)
    cwd = os.getcwd()
    assert run_direct((), tree, target="x")[0] == 2
    assert os.getcwd() == cwd


# --------------------------------------------------------- B1: the keyword's contract

def test_b1_target_is_keyword_only_on_every_entry_point(tree):
    with pytest.raises(TypeError):
        cache_key((), tree, "elsewhere")  # type: ignore[misc]
    with pytest.raises(TypeError):
        run_direct((), tree, "elsewhere")  # type: ignore[misc]
    with pytest.raises(TypeError):
        selfscan((), None)  # type: ignore[misc]


def test_b1_explicit_dot_is_the_default_key_and_entry(tree, tmp_path):
    fake = Fake()
    cache = tmp_path / "c"
    assert cache_key(("--json",), tree, target=".") == cache_key(("--json",), tree)
    first = selfscan(("--json",), cache_dir=cache, root=tree, compute=fake, target=".")
    second = selfscan(("--json",), cache_dir=cache, root=tree, compute=fake)
    assert first == second
    assert fake.calls == [(("--json",), {})], "'.' must not be passed to compute"


def test_b1_target_and_argv_never_collide_in_the_key(tree):
    # A target is not just one more argv element: ("x",) at "." differs from () at "x".
    assert cache_key(("x",), tree) != cache_key((), tree, target="x")
    assert cache_key(("x",), tree, target="x") != cache_key(("x", "x"), tree)


def test_b1_target_reaches_compute_with_no_cache_configured(tree, monkeypatch):
    monkeypatch.setattr(_selfscan, "_cache_dir", None)
    fake = Fake()
    assert selfscan(("--json",), root=tree, compute=fake, target="t") == (0, "doc t\n", "")
    assert selfscan(("--json",), root=tree, compute=fake, target="t") == (0, "doc t\n", "")
    assert fake.calls == [(("--json",), {"target": "t"})] * 2, "uncached means compute each time"


def test_b1_target_reaches_compute_when_a_corrupt_entry_is_recomputed(tree, tmp_path):
    cache = tmp_path / "c"
    cache.mkdir()
    key = cache_key(("--json",), tree, target="t")
    (cache / f"{key}.json").write_text("{not json", encoding="utf-8")
    (cache / f"{key}.claim").write_text(str(os.getpid()), encoding="ascii")
    fake = Fake()
    got = selfscan(("--json",), cache_dir=cache, root=tree, compute=fake, target="t",
                   wait_seconds=5.0)
    assert got == (0, "doc t\n", "")
    assert fake.calls == [(("--json",), {"target": "t"})]
    assert json.loads((cache / f"{key}.json").read_text(encoding="utf-8")) == list(got)


def test_b1_target_reaches_compute_when_the_claimer_is_dead(tree, tmp_path):
    cache = tmp_path / "c"
    cache.mkdir()
    dead = subprocess.Popen([sys.executable, "-c", "pass"])
    dead.wait()
    key = cache_key((), tree, target="t")
    (cache / f"{key}.claim").write_text(str(dead.pid), encoding="ascii")
    fake = Fake()
    got = selfscan((), cache_dir=cache, root=tree, compute=fake, target="t",
                   wait_seconds=30.0)
    assert got == (0, "doc t\n", "")
    assert fake.calls == [((), {"target": "t"})]


def test_b1_a_dot_entry_is_never_served_to_another_target(tree, tmp_path):
    cache = tmp_path / "c"
    cache.mkdir()
    # Pre-publish a "." entry; an absolute-target call must not read it.
    (cache / f"{cache_key((), tree)}.json").write_text(json.dumps([0, "dot\n", ""]),
                                                       encoding="utf-8")
    fake = Fake()
    assert selfscan((), cache_dir=cache, root=tree, compute=fake) == (0, "dot\n", "")
    assert selfscan((), cache_dir=cache, root=tree, compute=fake,
                    target=str(tree)) == (0, f"doc {tree}\n", "")
    assert len(fake.calls) == 1


# -------------------------------------------------------- B7: no converted id vanished

#: Per-module id counts at HEAD 7934d75, measured by hand with `--collect-only -q`.
HEAD_ID_COUNTS = {
    "test_iter265_behavior.py": 14,
    "test_iter25_behavior.py": 51,
    "test_iter110_behavior.py": 64,
    "test_iter07_behavior.py": 35,
    "test_iter63_behavior.py": 27,
}

CONVERTED_IDS = (
    "test_iter265_behavior.py::"
    "test_iter265_b5_scan_json_is_byte_stable_and_ends_in_exactly_one_newline",
    "test_iter25_behavior.py::"
    "test_b7_every_success_path_exits_0_and_ends_in_exactly_one_newline[scan <repo>]",
    "test_iter110_behavior.py::"
    "test_b7_no_other_surface_gained_either_key_and_each_stays_byte_stable[scan-json]",
    "test_iter07_behavior.py::"
    "test_b7_the_other_verbs_are_unchanged_and_gained_no_strongest_source",
    "test_iter63_behavior.py::test_b9_the_live_scan_stays_deterministic",
)


def test_b7_converted_modules_keep_every_test_id():
    modules = [f"tests/{m}" for m in HEAD_ID_COUNTS]
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", "-o", "addopts=",
         "-p", "no:cacheprovider", *modules],
        cwd=str(REPO_ROOT), capture_output=True, text=True, timeout=300)
    assert proc.returncode == 0, proc.stdout[-2000:] + proc.stderr[-2000:]
    ids = {line.strip() for line in proc.stdout.splitlines() if "::" in line}
    for node in CONVERTED_IDS:
        assert f"tests/{node}" in ids, node
    for module, count in HEAD_ID_COUNTS.items():
        have = sum(1 for i in ids if i.startswith(f"tests/{module}::"))
        assert have >= count, (module, have, count)
