"""Iteration 434 fix-review regressions for the bundled-register fallback.

1. An unanswerable cwd probe (a cwd without search permission) is REFUSED with the
   pinned unreadable sentence at rc 2 -- bundle present or absent -- never a raw
   ``PermissionError`` traceback.
2. A cwd that is itself a register (holds a ``GAP-*.json``) wins over the bundle:
   the untyped verb reads the same records as a typed ``.``.

In-process: ``cli.main`` with ``BUNDLED_REGISTER`` patched and a temp cwd. No network.
"""

from __future__ import annotations

import os
import pathlib
import shutil

import pytest

from agent_gap_radar import cli

REPO = pathlib.Path(__file__).resolve().parents[1]
GAPS = REPO / "gaps"
UNREADABLE = "Error: cannot read register directory: .\n"


def _run(capsys, args):
    rc = cli.main(args)
    out, err = capsys.readouterr()
    return rc, out, err


@pytest.fixture
def bundle(tmp_path):
    b = (tmp_path / "bundle").resolve()
    shutil.copytree(GAPS, b)
    return b


@pytest.mark.skipif(not hasattr(os, "geteuid") or os.geteuid() == 0,
                    reason="root ignores directory permissions")
@pytest.mark.parametrize("with_bundle", [True, False])
@pytest.mark.parametrize("verb", [["list"], ["validate"]])
def test_unsearchable_cwd_is_refused_not_a_traceback(
        tmp_path, monkeypatch, capsys, bundle, with_bundle, verb):
    target = bundle if with_bundle else (tmp_path / "missing").resolve()
    monkeypatch.setattr(cli, "BUNDLED_REGISTER", target)
    locked = (tmp_path / "locked").resolve()
    locked.mkdir()
    monkeypatch.chdir(locked)
    locked.chmod(0)
    try:
        rc, out, err = _run(capsys, verb)
    finally:
        locked.chmod(0o755)
    assert rc == 2
    assert out == ""
    assert err == UNREADABLE


def test_cwd_that_is_a_register_wins_over_the_bundle(
        tmp_path, monkeypatch, capsys, bundle):
    monkeypatch.setattr(cli, "BUNDLED_REGISTER", bundle)
    own = (tmp_path / "own").resolve()
    own.mkdir()
    first = sorted(GAPS.glob("GAP-*.json"))[0]
    shutil.copy(first, own / first.name)
    monkeypatch.chdir(own)

    rc, out, err = _run(capsys, ["validate"])
    assert (rc, err) == (0, "")
    assert out == "OK: 1 gap record(s) valid.\n"

    untyped = _run(capsys, ["list"])
    typed = _run(capsys, ["list", "."])
    assert untyped == typed
    assert untyped[0] == 0


def test_package_json_cwd_still_falls_back(tmp_path, monkeypatch, capsys, bundle):
    monkeypatch.setattr(cli, "BUNDLED_REGISTER", bundle)
    js = (tmp_path / "js").resolve()
    js.mkdir()
    (js / "package.json").write_text("{}\n")
    monkeypatch.chdir(js)
    rc, out, err = _run(capsys, ["validate"])
    n = len(list(GAPS.glob("*.json")))
    assert (rc, err) == (0, "")
    assert out == f"OK: {n} gap record(s) valid.\n"
