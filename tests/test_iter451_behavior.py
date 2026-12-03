"""Iteration 451 -- black-box (static) checks for the suite-speed hotfix.

The iteration is tests-only: read-only live self-scans of this repo move onto the shared
`tests/_selfscan.py` cache, so fewer fresh repo-root scans run per suite run. Nothing here
runs a scan. Every check reads TEST SOURCE with `ast`, so this module costs milliseconds and
cannot itself add to the wall it guards.

What is pinned, and what is not (ship hazards honoured):

* No commit sha, no line number, no HEAD baseline (H1). The spec's before/after facts
  (diff domain, collected count, census totals, wall) are measured by hand and recorded in
  the tester report. The per-function assertion FLOORS below are fixed literals measured on
  the pre-change tree, so they can only red on a deletion, never on HEAD moving.
* No timing (H2): "fewer fresh scans" is pinned structurally -- each converted site asks the
  cache, on a key another module also asks for, and keeps no fresh-scan call of its own.
* Sites that must stay FRESH (pairs, counters, monkeypatches, entry-point subprocess runs)
  are pinned to still compute their own side, so a future over-eager conversion reds here.
"""

from __future__ import annotations

import ast
import functools
import pathlib

import pytest

TESTS = pathlib.Path(__file__).resolve().parent

#: (module stem, function or fixture name) of every plain reader this iteration moved onto
#: the run-wide cache, and the minimum assert + pytest.raises count measured for it on the
#: pre-change tree (behavior 3). `None` = a fixture with no assertions of its own.
CONVERTED = {
    ("test_iter108_behavior",
     "test_x_the_scan_census_holds_on_a_target_where_checks_actually_fire"): 5,
    ("test_iter220_behavior", "live_document"): None,
    ("test_iter30_behavior",
     "test_b6_scanning_this_repo_publishes_only_tracked_locators"): 4,
    ("test_iter326_behavior", "test_b4_scan_exit_code_and_stderr_unchanged"): 3,
    ("test_iter341_behavior", "test_b2_scan_json_layer_null_when_absent"): 3,
    ("test_iter65_behavior", "test_behavior_9_no_other_verb_prints_the_new_line"): 8,
    ("test_iter70_behavior",
     "test_b2_the_legend_carries_the_constant_over_the_committed_register_too"): 3,
    ("test_iter92_behavior",
     "test_b2_the_published_value_is_the_records_own_over_the_live_register"): 3,
}

#: The hot keys a conversion is allowed to land on (spec, method step 3).
HOT_KEYS = {("--json",), (), ("--gaps", "gaps", "--json"), ("--gaps", "gaps")}


# --------------------------------------------------------------------------- AST plumbing

@functools.lru_cache(maxsize=None)
def _module(stem: str) -> tuple[str, ast.Module]:
    src = (TESTS / f"{stem}.py").read_text(encoding="utf-8")
    return src, ast.parse(src)


def _function(stem: str, name: str) -> ast.FunctionDef:
    _, tree = _module(stem)
    hits = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name]
    assert len(hits) == 1, f"{stem}.{name}: expected exactly one top-level def, got {len(hits)}"
    return hits[0]


def _segment(stem: str, node: ast.AST) -> str:
    if stem == "<memory>":
        return ast.dump(node)
    src, _ = _module(stem)
    return ast.get_source_segment(src, node) or ""


def _calls(node: ast.AST, name: str) -> list[ast.Call]:
    """Calls whose callee is the bare name or an attribute spelled `name`."""
    out = []
    for n in ast.walk(node):
        if isinstance(n, ast.Call):
            f = n.func
            if (isinstance(f, ast.Name) and f.id == name) or (
                    isinstance(f, ast.Attribute) and f.attr == name):
                out.append(n)
    return out


def _assert_count(fn: ast.FunctionDef) -> int:
    return (sum(isinstance(n, ast.Assert) for n in ast.walk(fn))
            + len(_calls(fn, "raises")))


def _constants(tree: ast.Module) -> dict[str, object]:
    """Module-level `NAME = <literal>` bindings (annotated or not)."""
    out: dict[str, object] = {}
    for n in tree.body:
        targets: list[ast.expr] = []
        if isinstance(n, ast.Assign):
            targets, value = n.targets, n.value
        elif isinstance(n, ast.AnnAssign) and n.value is not None:
            targets, value = [n.target], n.value
        for t in targets:
            if isinstance(t, ast.Name):
                try:
                    out[t.id] = ast.literal_eval(value)
                except ValueError:
                    pass
    return out


def _loop_values(fn: ast.AST, var: str, consts: dict[str, object]) -> list | None:
    """Literal values a `for <var> in <literal or module constant>` loop binds, else None."""
    for n in ast.walk(fn):
        if isinstance(n, ast.For) and isinstance(n.target, ast.Name) and n.target.id == var:
            if isinstance(n.iter, ast.Name) and n.iter.id in consts:
                return list(consts[n.iter.id])  # type: ignore[arg-type]
            try:
                return list(ast.literal_eval(n.iter))
            except ValueError:
                return None
    return None


def _keys(stem: str, fn: ast.AST, call: ast.Call) -> set[tuple[str, ...]] | None:
    """The argv key(s) a `selfscan(...)` call requests, or None when not statically known.

    Handles the spellings this suite uses: a literal tuple/list (optionally with one
    `*loopvar` splat over a literal loop), `CONST[2:]` and `loopvar[2:]` over scan argvs
    whose target is `"."` (the only target a keyword-free call may stand for).
    """
    if not call.args:
        return None
    arg = call.args[0]
    _, tree = _module(stem)
    consts = _constants(tree)
    if isinstance(arg, (ast.Tuple, ast.List)):
        head: list[str] = []
        splat: str | None = None
        for el in arg.elts:
            if isinstance(el, ast.Constant) and isinstance(el.value, str):
                if splat is not None:
                    return None
                head.append(el.value)
            elif isinstance(el, ast.Starred) and isinstance(el.value, ast.Name) and splat is None:
                splat = el.value.id
            else:
                return None
        if splat is None:
            return {tuple(head)}
        values = _loop_values(fn, splat, consts)
        if values is None:
            return None
        return {tuple(head) + tuple(v) for v in values}
    if (isinstance(arg, ast.Subscript) and isinstance(arg.value, ast.Name)
            and isinstance(arg.slice, ast.Slice) and arg.slice.upper is None
            and isinstance(arg.slice.lower, ast.Constant) and arg.slice.lower.value == 2):
        name = arg.value.id
        if name in consts:
            candidates = [consts[name]]
        else:
            candidates = _loop_values(fn, name, consts) or []
        keys = {tuple(c[2:]) for c in candidates
                if isinstance(c, (tuple, list)) and len(c) >= 2
                and c[0] == "scan" and c[1] == "."}
        return keys or None
    return None


def _run_wide_calls(fn: ast.AST) -> list[ast.Call]:
    """`selfscan(...)` calls with no `target`/`cache_dir` keyword: the run-wide `.` cache."""
    return [c for c in _calls(fn, "selfscan")
            if not {k.arg for k in c.keywords} & {"target", "cache_dir"}]


@functools.lru_cache(maxsize=1)
def _key_census() -> dict[tuple[str, ...], frozenset[str]]:
    """Every run-wide key requested anywhere under tests/, mapped to the modules asking."""
    census: dict[tuple[str, ...], set[str]] = {}
    for path in sorted(TESTS.glob("test_*.py")):
        stem = path.stem
        if stem == pathlib.Path(__file__).stem:
            continue
        _, tree = _module(stem)
        for fn in ast.walk(tree):
            if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for call in _run_wide_calls(fn):
                for key in _keys(stem, fn, call) or ():
                    census.setdefault(key, set()).add(stem)
    return {k: frozenset(v) for k, v in census.items()}


#: Callees that compute a scan document in the calling process: the cache's own uncached
#: path, the CLI entry point, product API calls, and the `_scan(target, gaps, ...)` helper
#: shape. A call of any other name counts only when its argv literally starts with "scan".
FRESH_PRODUCERS = frozenset({"run_direct", "main", "scan", "_scan", "scan_json", "render_scan"})


def _starts_with_scan(arg: ast.expr) -> bool:
    """`["scan", ...]`, `("scan", ...)` or `["scan"] + ...` as a first positional argument."""
    while isinstance(arg, ast.BinOp) and isinstance(arg.op, ast.Add):
        arg = arg.left
    if isinstance(arg, (ast.List, ast.Tuple)) and arg.elts:
        first = arg.elts[0]
        return isinstance(first, ast.Constant) and first.value == "scan"
    return False


def _fresh_scan_calls(stem: str, fn: ast.AST) -> list[str]:
    """Source of every call in `fn` that would compute a scan itself."""
    found = []
    for n in ast.walk(fn):
        if not isinstance(n, ast.Call):
            continue
        f = n.func
        name = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ""
        if name in FRESH_PRODUCERS:
            found.append(_segment(stem, n))
        elif n.args and _starts_with_scan(n.args[0]):
            found.append(_segment(stem, n))
        if name == "run" and isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) \
                and f.value.id == "subprocess":
            found.append(_segment(stem, n))
    return found


SITES = sorted(CONVERTED)
SITE_IDS = [f"{m.removeprefix('test_').removesuffix('_behavior')}::{f[:40]}" for m, f in SITES]


# --------------------------------------------------------------------------- the seam works

def test_premise_the_fresh_scan_detector_is_two_sided():
    """A grep that never fires would make behavior 5 vacuous; one that always fires, unmeetable."""
    tree = ast.parse(
        "def fresh():\n    main(['scan', '.', '--gaps', 'gaps'])\n"
        "def direct():\n    run_direct(('--json',))\n"
        "def helper():\n    _cli(['scan', str(REPO), '--json'], capsys)\n"
        "def concat():\n    run(['scan'] + extra + ['--gaps', 'g', 'r'])\n"
        "def api():\n    render_scan(scan(load_all(g), r))\n"
        "def cached():\n    selfscan(('--gaps', 'gaps'))\n"
        "def other_verb():\n    _run(['show', 'GAP-001', '.'])\n")
    got = {fn.name: bool(_fresh_scan_calls("<memory>", fn)) for fn in tree.body}
    assert got == {"fresh": True, "direct": True, "helper": True, "concat": True,
                   "api": True, "cached": False, "other_verb": False}, got


def test_premise_the_key_resolver_reads_every_spelling_the_converted_sites_use():
    """Each converted site's request must resolve to a concrete key, else behavior 5's
    'shared key' check would silently skip it."""
    unresolved = []
    for stem, name in SITES:
        fn = _function(stem, name)
        for call in _run_wide_calls(fn):
            if not _keys(stem, fn, call):
                unresolved.append((stem, name, _segment(stem, call)))
    assert unresolved == [], unresolved


def test_premise_the_key_census_sees_the_hot_keys_in_several_modules():
    census = _key_census()
    for key in (("--gaps", "gaps"), ("--gaps", "gaps", "--json")):
        assert len(census.get(key, ())) >= 2, (key, sorted(census.get(key, ())))


# --------------------------------------------------------------------------- behavior 5

@pytest.mark.parametrize(("stem", "name"), SITES, ids=SITE_IDS)
def test_b5_each_converted_site_reads_its_document_from_the_run_wide_cache(stem, name):
    fn = _function(stem, name)
    calls = _run_wide_calls(fn)
    assert calls, f"{stem}.{name} no longer asks the run-wide selfscan cache"


@pytest.mark.parametrize(("stem", "name"), SITES, ids=SITE_IDS)
def test_b5_each_converted_site_keeps_no_fresh_scan_of_its_own(stem, name):
    fn = _function(stem, name)
    fresh = _fresh_scan_calls(stem, fn)
    assert fresh == [], f"{stem}.{name} still computes a scan itself: {fresh}"


@pytest.mark.parametrize(("stem", "name"), SITES, ids=SITE_IDS)
def test_b5_each_converted_key_is_a_hot_key_another_module_also_requests(stem, name):
    """A conversion saves a scan only when its key is computed elsewhere in the run."""
    fn = _function(stem, name)
    census = _key_census()
    for call in _run_wide_calls(fn):
        for key in _keys(stem, fn, call) or ():
            assert key in HOT_KEYS, (stem, name, key)
            others = census.get(key, frozenset()) - {stem}
            assert others, f"{stem}.{name}: key {key} is requested by no other module"


# --------------------------------------------------------------------------- behavior 3

@pytest.mark.parametrize(("stem", "name"),
                         [s for s in SITES if CONVERTED[s] is not None],
                         ids=[i for s, i in zip(SITES, SITE_IDS) if CONVERTED[s] is not None])
def test_b3_no_converted_test_lost_an_assertion(stem, name):
    floor = CONVERTED[(stem, name)]
    got = _assert_count(_function(stem, name))
    assert got >= floor, f"{stem}.{name}: {got} assertions, pre-change floor {floor}"


def test_b3_the_converted_fixture_still_feeds_its_reader():
    """`live_document` has no asserts; its reader (iter220 b3) must still consume it."""
    readers = [fn.name for fn in _module("test_iter220_behavior")[1].body
               if isinstance(fn, ast.FunctionDef) and fn.name.startswith("test_")
               and "live_document" in {a.arg for a in fn.args.args}]
    assert readers, "no test reads live_document any more"
    assert all(_assert_count(_function("test_iter220_behavior", r)) >= 1 for r in readers)


# --------------------------------------------------------------------------- behavior 4

def test_b4_iter376_memo_pair_still_computes_both_arms_itself():
    for name in ("test_b1_text_byte_identical_memo_on_and_off",
                 "test_b2_json_byte_identical_memo_on_and_off"):
        fn = _function("test_iter376_behavior", name)
        src = _segment("test_iter376_behavior", fn)
        assert "selfscan(" not in src, name
        assert "live[" in src, name
    helper = _function("test_iter376_behavior", "_scan")
    assert _calls(helper, "main"), "iter376 `_scan` no longer runs the CLI in process"
    assert "selfscan(" not in _segment("test_iter376_behavior", helper)


def test_b4_iter364_real_vs_stub_keeps_one_fresh_stubbed_scan():
    fn = _function("test_iter364_behavior", "scan_pair")
    src = _segment("test_iter364_behavior", fn)
    assert "_folded_fast_path" in src and "setattr" in src, "the stub arm lost its monkeypatch"
    assert _calls(fn, "_scan"), "the stubbed arm no longer scans fresh"


def test_b4_iter405_counting_site_scans_twice_fresh():
    fn = _function("test_iter405_behavior",
                   "test_b9_self_scan_runs_fewer_regex_passes_and_renders_the_same")
    assert len(_calls(fn, "_self_scan")) == 2
    assert "selfscan(" not in _segment("test_iter405_behavior", fn)
    helper = _function("test_iter405_behavior", "_self_scan")
    assert _calls(helper, "main"), "iter405 `_self_scan` no longer runs the CLI in process"


def test_b4_iter375_cache_oracle_keeps_its_private_direct_side():
    fn = _function("test_iter375_behavior", "test_b1_cached_value_equals_a_direct_run")
    private = [c for c in _calls(fn, "selfscan") if "cache_dir" in {k.arg for k in c.keywords}]
    assert private, "the oracle lost its private-cache (direct) side"
    assert _run_wide_calls(fn), "the oracle lost its run-wide side"


def test_b4_every_determinism_test_in_a_converted_module_keeps_a_fresh_side():
    """A determinism site served twice from the cache would compare a document to itself."""
    modules = sorted({stem for stem, _ in SITES})
    seen = []
    for stem in modules:
        for fn in _module(stem)[1].body:
            if not (isinstance(fn, ast.FunctionDef) and fn.name.startswith("test_")):
                continue
            low = fn.name.lower()
            if any(w in low for w in ("determinis", "byte_stable", "byte_identical")):
                seen.append((stem, fn.name))
                if not _calls(fn, "selfscan"):
                    continue  # no cached side at all: every side is computed here
                src = _segment(stem, fn)
                fresh = _fresh_scan_calls(stem, fn) or [
                    c for c in ("_cli(", "_run(", "show(", "subprocess", "_cli_json(",
                                "_cli_prd(", "_render_out_of_process(") if c in src]
                assert fresh, f"{stem}.{fn.name} takes every side from the cache"
    assert seen, "anti-vacuity: no determinism test found in the converted modules"


# --------------------------------------------------------------------------- behavior 8

@pytest.mark.parametrize(("stem", "name"), [
    ("test_iter26_behavior", "test_scan_on_this_repo_still_succeeds_and_ends_in_one_newline"),
    ("test_iter69_behavior", "test_scan_on_this_repo_still_succeeds_quietly"),
])
def test_b8_entry_point_sites_stay_subprocess_runs(stem, name):
    fn = _function(stem, name)
    assert "selfscan(" not in _segment(stem, fn), name
    assert _calls(fn, "_scan"), name
    helper = _function(stem, "_scan")
    runs = [c for c in _calls(helper, "run")
            if isinstance(c.func, ast.Attribute) and isinstance(c.func.value, ast.Name)
            and c.func.value.id == "subprocess"]
    assert runs, f"{stem}._scan is no longer a subprocess run"


# --------------------------------------------------------------------------- hygiene

def test_this_module_runs_no_scan_and_names_no_machine_path():
    src = pathlib.Path(__file__).read_text(encoding="utf-8")
    for root in ("Users", "home"):
        assert f"/{root}/" not in src, root
    tree = ast.parse(src)
    assert not _calls(tree, "run_direct") and not _calls(tree, "main")
