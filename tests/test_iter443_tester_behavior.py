"""Iteration 443 tester checks: the session `prd_docs` fixture and its two consumers.

Black-box over the fixture contract (spec behaviors 1-4), complementing
`test_iter443_behavior.py`:

* **B1 bytes**: the session values equal an UNMEMOIZED in-process render of the FIRST
  register record in both shapes (the iter442 premise test already covers one record per
  detectability plus the last id), so the memo is transparent at the other end too.
* **B2 seam count**: the fixture body is re-run over a two-record COPY of the register,
  with `registry.load_all` swapped for a counting stand-in first. Each directory must be
  parsed at most once per build, the stand-in must be back in place afterwards, and a
  build that dies mid-way (a render returning rc 2) must still restore it.
* **B3/B4 consumers**: the two iter442 modules' fixture bodies are called with a FAKE
  `prd_docs`. A missing record must raise (so `checks` reads every record), a value
  ending in two newlines must raise (the `}\\n` check survives), and neither body may
  reach `cli.main` (a tripwire replaces it while they run).

Nothing here renders the whole register; it costs two real renders plus a two-record
rebuild. No sha, no line number, no wall-clock bound.
"""

from __future__ import annotations

import contextlib
import importlib
import io
import json
import pathlib
import shutil
import sys

import pytest

from agent_gap_radar import cli, registry

TESTS = pathlib.Path(__file__).resolve().parent
GAPS = TESTS.parent / "gaps"


def _mod(name: str):
    return sys.modules.get(name) or importlib.import_module(name)


# Import at COLLECTION time: an in-test import would run under conftest's socket brake.
CONFTEST = _mod("conftest")
BEHAVIOR = _mod("test_iter442_behavior")
TESTER = _mod("test_iter442_tester_behavior")


def _body(fixture):
    getter = getattr(fixture, "_get_wrapped_function", None)
    return getter() if getter is not None else fixture.__wrapped__


def _ids() -> list[str]:
    ids = sorted({p.name[:7] for p in GAPS.glob("GAP-*.json")})
    assert len(ids) >= 2, ids
    return ids


def _render(gid: str, with_fixtures: bool) -> tuple[int, str]:
    argv = ["prd", str(GAPS), "--gap", gid] + (["--with-fixtures"] if with_fixtures else [])
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        rc = cli.main(argv)
    return rc, out.getvalue()


def _two_record_register(tmp_path: pathlib.Path) -> tuple[pathlib.Path, list[str]]:
    ids = _ids()
    picks = [ids[0], ids[-1]]
    dest = tmp_path / "gaps"
    dest.mkdir()
    for gid in picks:
        for src in GAPS.glob(f"{gid}*.json"):
            shutil.copy(src, dest / src.name)
    return dest, picks


# ---------------------------------------------------------------- B1


@pytest.mark.parametrize("with_fixtures", [False, True])
def test_b1_first_record_matches_an_unmemoized_render(prd_docs, with_fixtures):
    gid = _ids()[0]
    rc, text = _render(gid, with_fixtures)
    assert rc == 0, (gid, with_fixtures)
    assert prd_docs[(gid, with_fixtures)] == text, (gid, with_fixtures)
    assert text.endswith("}\n") and not text.endswith("\n\n")


def test_b1_values_are_str_and_keys_are_str_bool_pairs(prd_docs):
    assert type(prd_docs) is dict
    for key, text in prd_docs.items():
        gid, flag = key
        assert isinstance(gid, str) and gid.startswith("GAP-") and type(flag) is bool, key
        assert isinstance(text, str) and text.strip(), key
    # each plain value names its own record
    for gid in _ids():
        assert json.loads(prd_docs[(gid, False)])["sourceGap"]["id"] == gid, gid


# ---------------------------------------------------------------- B2


def test_b2_rebuild_parses_each_directory_once_and_restores(tmp_path, monkeypatch):
    register, picks = _two_record_register(tmp_path)
    real = registry.load_all
    calls: list[str] = []

    def counting(directory):
        calls.append(str(pathlib.Path(directory).resolve()))
        return real(directory)

    monkeypatch.setattr(CONFTEST, "GAPS", register)
    monkeypatch.setattr(registry, "load_all", counting)
    docs = _body(CONFTEST.prd_docs)()
    assert list(docs) == [(g, f) for g in sorted(picks) for f in (False, True)]
    assert calls, "the build never read the register"
    assert len(calls) == len(set(calls)), calls  # 4 renders, each directory parsed once
    assert registry.load_all is counting  # the pre-build function is back
    for key, text in docs.items():
        assert text.endswith("}\n") and not text.endswith("\n\n"), key
        assert json.loads(text)["sourceGap"]["id"] == key[0], key


def test_b2_a_failed_build_still_restores_load_all(tmp_path, monkeypatch):
    register, _ = _two_record_register(tmp_path)
    before = registry.load_all
    monkeypatch.setattr(CONFTEST, "GAPS", register)
    monkeypatch.setattr(CONFTEST, "main", lambda argv: 2)
    with pytest.raises(AssertionError):
        _body(CONFTEST.prd_docs)()
    assert registry.load_all is before


# ---------------------------------------------------------------- B3 / B4 consumers


def _no_main(monkeypatch):
    def tripwire(*_a, **_k):
        raise AssertionError("a consumer fixture re-rendered prd")

    for mod in (cli, BEHAVIOR, TESTER, CONFTEST):
        if hasattr(mod, "main"):
            monkeypatch.setattr(mod, "main", tripwire)


def test_b3_behavior_docs_is_the_session_renders(prd_docs, monkeypatch):
    _no_main(monkeypatch)
    docs = _body(BEHAVIOR.docs)(dict(prd_docs))
    assert docs == prd_docs and list(docs) == list(prd_docs)
    checks = _body(BEHAVIOR.checks)(docs)
    assert len(checks) == len(prd_docs)
    assert [c["detectability"] for c in checks] == [
        json.loads(t)["sourceGap"]["check"]["detectability"] for t in prd_docs.values()
    ]


def test_b4_tester_checks_reads_every_record_without_rendering(prd_docs, monkeypatch):
    _no_main(monkeypatch)
    checks = _body(TESTER.checks)(prd_docs)
    assert sorted(checks) == _ids()
    assert len(checks) == len(list(GAPS.glob("GAP-*.json")))
    by_det = _body(TESTER.by_detectability)(checks)
    fx = _body(TESTER.fixture_checks)(prd_docs, by_det)
    expected = sorted({g for ids in by_det.values() for g in (ids[0], ids[-1])})
    assert sorted(fx) == expected
    for gid in fx:
        assert fx[gid] == json.loads(prd_docs[(gid, True)])["sourceGap"]["check"], gid


def test_b4_tester_checks_fails_when_a_record_is_missing(prd_docs):
    gid = _ids()[len(_ids()) // 2]
    short = {k: v for k, v in prd_docs.items() if k[0] != gid}
    with pytest.raises(KeyError):
        _body(TESTER.checks)(short)


@pytest.mark.parametrize("which", ["plain", "fixtures"])
def test_b4_double_newline_is_still_rejected(prd_docs, which):
    gid = _ids()[-1]
    flag = which == "fixtures"
    bad = dict(prd_docs)
    bad[(gid, flag)] = bad[(gid, flag)] + "\n"
    checks = _body(TESTER.checks)(prd_docs)
    by_det = _body(TESTER.by_detectability)(checks)
    with pytest.raises(AssertionError):
        if flag:
            _body(TESTER.fixture_checks)(bad, by_det)
        else:
            _body(TESTER.checks)(bad)
