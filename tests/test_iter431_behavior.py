"""Iteration 431 behaviors (hotfix 430): three slow self-scan fixtures keep ONE fresh arm.

iter364 `scan_pair`, iter370 `self_scan_json` and iter375 b1 used to pay one more full
self-scan than their claim needs. Their live side now comes from the cross-worker
`_selfscan` cache, and each keeps exactly one fresh in-node scan. These tests drive the
fixture BODIES in-process through seams (a recording `main`, a canned `selfscan`, a
counting `compute`), so they run no real self-scan; the real nodes still run in the suite.

Black-box over the test modules: only their public fixtures/test functions are called.
"""

from __future__ import annotations

import importlib
import inspect
import os
import pathlib
import subprocess
import sys
import types

import pytest

import _selfscan
from agent_gap_radar import checks

TESTS = pathlib.Path(__file__).resolve().parent
REPO = TESTS.parent
ORIGINAL = checks._folded_fast_path

MD_FLAGS = ("--gaps", "gaps")
JSON_FLAGS = ("--gaps", "gaps", "--json")
CANDIDATES = (r"(?i)foo\S+", r"(?i)abc", r"(?i)maxturnsexceeded", r"(?i)foo", r"(?i:abc)",
              r"(?i)x[A-z]", r"(?i)[\s\S]a", r"\bfoo\b", r"(?i:a)b", r"a(b")


def _mod(name: str):
    return sys.modules.get(name) or importlib.import_module(name)


def _body(fixture):
    getter = getattr(fixture, "_get_wrapped_function", None)
    return getter() if getter is not None else fixture.__wrapped__


def _classify(p):
    try:
        return ORIGINAL(p)
    except Exception:  # an unparsable candidate is simply not usable here
        return "unusable"


@pytest.fixture(scope="module")
def patterns():
    accepted = [p for p in CANDIDATES if _classify(p) not in (None, "unusable")]
    refused = [p for p in CANDIDATES if _classify(p) is None]
    assert accepted, "no candidate pattern is accepted by the real classifier"
    assert refused, "no candidate pattern is refused by the real classifier"
    return accepted[0], refused[0]


class Bed:
    """Seams around one fixture body: a canned `selfscan`, a recording `main`."""

    def __init__(self, mp, mod, patterns, live=(0, "LIVE\n", ""), doc="STUB\n",
                 asks=("acc", "acc", "ref")):
        self.mod, self.live, self.doc = mod, live, doc
        self.accepted, self.refused = patterns
        self.asks = asks
        self.selfscan_calls: list[tuple] = []
        self.scan_calls: list[list[str]] = []
        self.answers: list[object] = []
        self.cwds: list[str] = []
        mp.setattr(mod, "selfscan", self.selfscan, raising=True)
        mp.setattr(mod, "main", self.main, raising=True)

    def selfscan(self, *args, **kwargs):
        # order witness: the cached live arm must be read BEFORE the classifier stub
        self.selfscan_calls.append((args, kwargs, checks._folded_fast_path is ORIGINAL))
        return self.live

    def main(self, argv):
        argv = list(argv)
        if argv and argv[0] == "scan":
            self.scan_calls.append(argv)
            self.cwds.append(os.getcwd())
            for ask in self.asks:
                p = self.accepted if ask == "acc" else self.refused
                self.answers.append(checks._folded_fast_path(p))
        print(self.doc, end="")
        return 0


# behavior 1 -- node ids are unchanged ------------------------------------------------

EXPECTED_NODES = (
    "tests/test_iter364_behavior.py::test_b10_scan_bytes_identical_real_vs_stub[markdown]",
    "tests/test_iter364_behavior.py::test_b10_scan_bytes_identical_real_vs_stub[json]",
    "tests/test_iter370_behavior.py::test_b9_self_scan_json_byte_identical",
    "tests/test_iter375_behavior.py::test_b1_cached_value_equals_a_direct_run[markdown]",
    "tests/test_iter375_behavior.py::test_b1_cached_value_equals_a_direct_run[json]",
    "tests/test_iter375_behavior.py::test_b1_cached_value_equals_a_direct_run[floor]",
)


@pytest.fixture(scope="module")
def collected(tmp_path_factory):
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:xdist",
         "-o", "addopts=", "-p", "no:cacheprovider",
         "--basetemp", str(tmp_path_factory.mktemp("collect")),
         "tests/test_iter364_behavior.py", "tests/test_iter370_behavior.py",
         "tests/test_iter375_behavior.py"],
        cwd=REPO, capture_output=True, text=True, timeout=300,
    )
    assert proc.returncode == 0, proc.stdout[-2000:] + proc.stderr[-2000:]
    return [ln.strip() for ln in proc.stdout.splitlines() if "::" in ln]


@pytest.mark.parametrize("node", EXPECTED_NODES)
def test_b1_rerouted_node_ids_still_collect(collected, node):
    assert node in collected, f"{node} no longer collects"


def test_b1_rerouted_nodes_are_not_duplicated(collected):
    assert len(collected) == len(set(collected))
    assert sum(n.startswith("tests/test_iter364_behavior.py::test_b10_") for n in collected) == 2
    assert sum(n.startswith("tests/test_iter375_behavior.py::test_b1_") for n in collected) == 3
    assert sum(n.startswith("tests/test_iter370_behavior.py::test_b9_self_scan_json")
               for n in collected) == 1


# behaviors 2 and 4 -- iter364 scan_pair ------------------------------------------------

@pytest.mark.parametrize("param,flags", [("markdown", MD_FLAGS), ("json", JSON_FLAGS)])
def test_b2_scan_pair_runs_exactly_one_fresh_scan(monkeypatch, patterns, param, flags):
    m = _mod("test_iter364_behavior")
    bed = Bed(monkeypatch, m, patterns)
    out = _body(m.scan_pair)(types.SimpleNamespace(param=param))
    assert bed.scan_calls == [["scan", ".", *flags]], bed.scan_calls
    assert pathlib.Path(bed.cwds[0]).resolve() == REPO
    assert len(bed.selfscan_calls) == 1, bed.selfscan_calls
    args, kwargs, unpatched = bed.selfscan_calls[0]
    assert tuple(args[0]) == flags and not kwargs, (args, kwargs)
    assert unpatched, "live arm was read while the classifier stub was installed"
    kind, live, stub, accepts = out
    assert kind == param
    assert live == bed.live[:2]
    assert stub == (0, bed.doc)
    # behavior 4: refused every pattern during the fresh call, counted acceptances only
    assert bed.answers == [None, None, None], bed.answers
    assert accepts == 2, accepts
    assert checks._folded_fast_path is ORIGINAL, "stub leaked past the fixture"


def test_b4_scan_pair_restores_the_classifier_when_the_scan_raises(monkeypatch, patterns):
    m = _mod("test_iter364_behavior")
    bed = Bed(monkeypatch, m, patterns)

    def boom(argv):
        bed.scan_calls.append(list(argv))
        raise RuntimeError("scan blew up")

    monkeypatch.setattr(m, "main", boom)
    cwd = os.getcwd()
    with pytest.raises(RuntimeError):
        _body(m.scan_pair)(types.SimpleNamespace(param="json"))
    assert checks._folded_fast_path is ORIGINAL
    assert os.getcwd() == cwd


# behaviors 3 and 4 -- iter370 self_scan_json --------------------------------------------

def test_b3_self_scan_json_runs_exactly_one_fresh_scan(monkeypatch, patterns):
    m = _mod("test_iter370_behavior")
    bed = Bed(monkeypatch, m, patterns, live=(0, "{}\n", "err"))
    real, stubbed, calls = _body(m.self_scan_json)()
    assert bed.scan_calls == [["scan", ".", *JSON_FLAGS]], bed.scan_calls
    assert pathlib.Path(bed.cwds[0]).resolve() == REPO
    assert len(bed.selfscan_calls) == 1
    args, kwargs, unpatched = bed.selfscan_calls[0]
    assert tuple(args[0]) == JSON_FLAGS and not kwargs
    assert unpatched, "real arm was read while the classifier stub was installed"
    assert real == bed.live[:2]
    assert stubbed == (0, bed.doc)
    assert bed.answers == [None, None, None]
    assert calls["stub"] == 3 and calls["accepted"] == 2, calls
    assert checks._folded_fast_path is ORIGINAL


# behavior 5 -- the comparisons can still fail -------------------------------------------

@pytest.mark.parametrize("kind,doc", [("markdown", "# doc\n"), ("json", "{}\n")])
def test_b5_iter364_b10_is_two_sided(kind, doc):
    b10 = _mod("test_iter364_behavior").test_b10_scan_bytes_identical_real_vs_stub
    b10((kind, (0, doc), (0, doc), 1))
    with pytest.raises(AssertionError):
        b10((kind, (0, doc), (0, doc[:-1] + " \n"), 1))
    with pytest.raises(AssertionError):
        b10((kind, (0, doc), (0, doc), 0))


@pytest.mark.parametrize("calls,ok", [({"stub": 2, "accepted": 1}, True),
                                      ({"stub": 2, "accepted": 0}, False),
                                      ({"stub": 0, "accepted": 1}, False)])
def test_b5_iter370_b9_counters_are_two_sided(calls, ok):
    b9 = _mod("test_iter370_behavior").test_b9_self_scan_json_byte_identical
    args = ((0, "{}\n"), (0, "{}\n"), calls)
    if ok:
        b9(args)
    else:
        with pytest.raises(AssertionError):
            b9(args)


def test_b5_iter370_b9_one_byte_drift_is_red():
    b9 = _mod("test_iter370_behavior").test_b9_self_scan_json_byte_identical
    with pytest.raises(AssertionError):
        b9(((0, '{"a":1}\n'), (0, '{"a":2}\n'), {"stub": 1, "accepted": 1}))


# behavior 6 -- iter375 b1 computes once, compares to the run-wide entry ------------------

class Compute:
    def __init__(self, value):
        self.value, self.calls = value, []

    def __call__(self, argv, root):
        self.calls.append(tuple(argv))
        return self.value


@pytest.mark.parametrize("argv", [MD_FLAGS, JSON_FLAGS], ids=["markdown", "json"])
def test_b6_iter375_b1_makes_one_computation(monkeypatch, tmp_path, argv):
    b1 = _mod("test_iter375_behavior").test_b1_cached_value_equals_a_direct_run
    value = (0, "cached doc\n", "")
    runwide = tmp_path / "run"
    monkeypatch.setattr(_selfscan, "_cache_dir", runwide)
    published = _selfscan.selfscan(argv, compute=Compute(value))
    assert published == value
    counter = Compute(value)
    monkeypatch.setitem(_selfscan.selfscan.__kwdefaults__, "compute", counter)
    before = _selfscan.compute_count
    private = tmp_path / "private"
    private.mkdir()
    b1(argv, private)
    assert counter.calls == [tuple(argv)], counter.calls
    assert _selfscan.compute_count == before, "a real run_direct ran inside the node"


def test_b6_iter375_b1_is_red_on_a_one_byte_drift(monkeypatch, tmp_path):
    b1 = _mod("test_iter375_behavior").test_b1_cached_value_equals_a_direct_run
    runwide = tmp_path / "run"
    monkeypatch.setattr(_selfscan, "_cache_dir", runwide)
    _selfscan.selfscan(MD_FLAGS, compute=Compute((0, "cached doc\n", "")))
    counter = Compute((0, "cached doc!\n", ""))
    monkeypatch.setitem(_selfscan.selfscan.__kwdefaults__, "compute", counter)
    private = tmp_path / "private"
    private.mkdir()
    with pytest.raises(AssertionError):
        b1(MD_FLAGS, private)
    assert len(counter.calls) == 1


# behavior 7 -- reason comments and the shared cache fixture -----------------------------

@pytest.mark.parametrize("modname,fixture", [("test_iter364_behavior", "scan_pair"),
                                             ("test_iter370_behavior", "self_scan_json")])
def test_b7_fresh_site_carries_a_reason_and_module_shares_the_cache(modname, fixture):
    m = _mod(modname)
    assert getattr(m, "selfscan_run_cache", None) is _selfscan.selfscan_run_cache
    source = inspect.getsource(_body(getattr(m, fixture)))
    reasons = [ln.split("# direct:", 1)[1].strip() for ln in source.splitlines()
               if "# direct:" in ln]
    assert reasons and all(reasons), f"{modname}.{fixture}: no reasoned `# direct:` site"


def test_no_absolute_machine_path_in_this_module():
    source = pathlib.Path(__file__).read_text(encoding="utf-8")
    for needle in ("/" + "Users" + "/", "/" + "home" + "/", "C" + ":\\"):
        assert needle not in source, needle
