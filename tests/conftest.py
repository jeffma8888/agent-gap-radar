"""Suite-wide fixtures: the offline brake, and the register's prd renders shared once.

The quality bar says tests run with NO network access. A per-module fixture only keeps
that promise for the modules that remember to copy it (and the copies drift), so the
brake lives here, where pytest applies it to every test without an opt-in.

`prd_docs` lives here for the same reason: two modules check the consumer contract
against every register record's prd document, and rendering the register once per
module pushed the suite past its wall-clock cap under load.
"""

from __future__ import annotations

import contextlib
import io
import pathlib
import socket
from collections.abc import Callable

import pytest

from agent_gap_radar import registry
from agent_gap_radar.cli import main

GAPS = pathlib.Path(__file__).resolve().parent.parent / "gaps"


class NetworkAttempted(AssertionError):
    """Raised when a test reaches for the network.

    An `AssertionError` subclass so a breach reads as a test failure, never as an
    environment error a broad `except OSError` in product code could swallow.
    """


@pytest.fixture(autouse=True)
def _offline_brake(monkeypatch: pytest.MonkeyPatch) -> None:
    """Replace every socket entry point with a tripwire for the duration of each test.

    `monkeypatch` restores the originals afterwards, so pytest and xdist's own transport
    (which uses sockets/pipes between tests, never inside one) are untouched.
    """

    def _boom(*_args: object, **_kwargs: object) -> None:
        raise NetworkAttempted("network access attempted during test")

    monkeypatch.setattr(socket, "socket", _boom)
    monkeypatch.setattr(socket, "create_connection", _boom)
    monkeypatch.setattr(socket, "getaddrinfo", _boom)


def _memo_load_all(real: Callable[[pathlib.Path | str], list]) -> Callable[..., list]:
    """A `load_all` that parses each register directory once per build, not 480 times.

    Every `prd` call re-reads all records twice; the memo only elides re-reading files
    that cannot change mid-build, and `test_premise_the_memo_is_transparent` proves the
    bytes are identical to unmemoized renders.
    """
    memo: dict[str, list] = {}

    def load_all(directory: pathlib.Path | str) -> list:
        key = str(directory)
        if key not in memo:
            memo[key] = real(directory)
        return list(memo[key])

    return load_all


def _render_prd(gid: str, with_fixtures: bool) -> str:
    """`radar prd <gaps> --gap <gid> [--with-fixtures]` stdout, in-process; rc must be 0."""
    argv = ["prd", str(GAPS), "--gap", gid] + (["--with-fixtures"] if with_fixtures else [])
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        rc = main(argv)
    assert rc == 0, (gid, with_fixtures, rc)
    return out.getvalue()


@pytest.fixture(scope="session")
def prd_docs() -> dict[tuple[str, bool], str]:
    """`{(gap id, with_fixtures): prd stdout}` for every register record, both shapes.

    Insertion order is sorted by gap id with the plain shape first, because consumers
    zip these values with derived lists. Session scope means once per xdist worker;
    `MonkeyPatch.context()` restores the real `registry.load_all` when the build ends,
    so no test outside the build ever sees the memo.
    """
    ids = sorted({p.name[:7] for p in GAPS.glob("GAP-*.json")})
    assert ids, "premise: the register holds records"
    docs: dict[tuple[str, bool], str] = {}
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(registry, "load_all", _memo_load_all(registry.load_all))
        for gid in ids:
            for with_fixtures in (False, True):
                docs[(gid, with_fixtures)] = _render_prd(gid, with_fixtures)
    return docs
