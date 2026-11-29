"""Iteration 435 behaviors: the no-path cwd probe uses the loader's record-name rule.

THE ISOLATION CONTRACT IS HONORED.  Every expectation comes from ``pm.md``'s Expected
Behaviors 1-7, the README and from running the CLI in-process; no test was written
from the implementation source, the engineer's or reviewer's notes, or any diff.
(The acceptance criterion "no case-sensitive ``startswith("GAP-")`` probe remains in
``cli.py``" is checked as a text census of the module, not by reading it.)

Seam (same as iter 434): ``cli.BUNDLED_REGISTER`` is monkeypatched to a temp
directory and the cwd is a fresh temp directory with no ``gaps/``.  A POISONED
bundle is one GAP-020 copy whose title carries a unique token; "bundle not read"
means the token is in neither stdout nor stderr.  "Untyped" is a verb with no
register path; "typed" is the same verb with ``.``.

Ship hazards: no sha, no ``git show HEAD`` baseline, no file:line locator (H1); no
wall-clock bound (H2); no optional extra (H3).  In-process, no network, no wheel.
"""

from __future__ import annotations

import inspect
import json
import os
import pathlib
import re

import pytest

from agent_gap_radar import cli, registry

REPO = pathlib.Path(__file__).resolve().parents[1]
GAPS = REPO / "gaps"
GAP020 = next(GAPS.glob("GAP-020-*.json"))
POISON = "QQPOISON435BUNDLEQQ"
UNREADABLE = "Error: cannot read register directory: .\n"


def _run(capsys, args):
    try:
        rc = cli.main(args)
    except SystemExit as e:  # argparse-level exits
        rc = e.code if isinstance(e.code, int) else (0 if e.code is None else 2)
    out, err = capsys.readouterr()
    return (rc or 0), out, err


def _typed(verb):
    # the positional register path goes last (``show`` has ``gap_id`` before it)
    return [*verb, "."]


@pytest.fixture
def poisoned(tmp_path, monkeypatch):
    b = (tmp_path / "poison" / "_register").resolve()
    b.mkdir(parents=True)
    rec = json.loads(GAP020.read_text())
    rec["title"] = f"{POISON} bundled title"
    (b / GAP020.name).write_text(json.dumps(rec, indent=2) + "\n")
    # a SECOND record, so the bundle's count (2) differs from any one-file cwd's
    # (1): without it ``validate`` cannot tell the bundle from the cwd.
    other = sorted(p for p in GAPS.glob("GAP-*.json") if p != GAP020)[0]
    (b / other.name).write_bytes(other.read_bytes())
    monkeypatch.setattr(cli, "BUNDLED_REGISTER", b)
    return b


@pytest.fixture
def nobundle(tmp_path, monkeypatch):
    missing = (tmp_path / "nowhere" / "_register").resolve()
    monkeypatch.setattr(cli, "BUNDLED_REGISTER", missing)
    return missing


@pytest.fixture
def make_cwd(tmp_path, monkeypatch):
    def make(name, content=None):
        cwd = (tmp_path / "cwd").resolve()
        cwd.mkdir()
        if name is not None:
            data = GAP020.read_bytes() if content is None else content
            (cwd / name).write_bytes(data)
        assert not (cwd / "gaps").exists()
        monkeypatch.chdir(cwd)
        return cwd
    return make


def _no_poison(*results):
    for rc, out, err in results:
        assert POISON not in out
        assert POISON not in err


VERBS = [["validate"], ["list"], ["report"], ["show", "GAP-020"]]
VID = lambda v: "-".join(v)  # noqa: E731


# --- b1: lower-case record name ------------------------------------------------

@pytest.mark.parametrize("verb", VERBS, ids=VID)
def test_b1_lowercase_record_name_is_local_register(capsys, poisoned, make_cwd, verb):
    make_cwd("gap-020-lower.json")
    untyped = _run(capsys, verb)
    typed = _run(capsys, _typed(verb))
    assert untyped == typed
    _no_poison(untyped, typed)
    assert untyped[0] == 0
    assert untyped[1].strip()


def test_b1_lowercase_validate_counts_one(capsys, poisoned, make_cwd):
    make_cwd("gap-020-lower.json")
    assert _run(capsys, ["validate"]) == (0, "OK: 1 gap record(s) valid.\n", "")


# --- b2: upper-case extension near-miss ----------------------------------------

def test_b2_uppercase_extension_is_refused_locally(capsys, poisoned, make_cwd):
    make_cwd("GAP-020-x.JSON")
    untyped = _run(capsys, ["validate"])
    typed = _run(capsys, ["validate", "."])
    rc, out, err = untyped
    assert rc == 2
    assert out == ""
    assert err.startswith("Error: ")
    assert "GAP-020-x.JSON" in err
    assert "Traceback" not in err
    assert untyped == typed
    _no_poison(untyped, typed)


@pytest.mark.parametrize("verb", VERBS[1:], ids=VID)
def test_b2_uppercase_extension_other_verbs_match_typed(capsys, poisoned, make_cwd, verb):
    make_cwd("GAP-020-x.JSON")
    untyped = _run(capsys, verb)
    typed = _run(capsys, _typed(verb))
    assert untyped == typed
    _no_poison(untyped, typed)
    # the bundle (rc 0) was not swapped in: the local near-miss is refused
    assert untyped[0] == 2


# --- b3: other near-miss spellings ---------------------------------------------

@pytest.mark.parametrize("name", ["GAP-020-x.json.bak", "Gap-020-x.Json"])
def test_b3_other_near_miss_spellings_match_typed(capsys, poisoned, make_cwd, name):
    make_cwd(name)
    untyped = _run(capsys, ["validate"])
    typed = _run(capsys, ["validate", "."])
    assert untyped == typed
    _no_poison(untyped, typed)
    # the poisoned bundle validates OK (rc 0); a local read refuses the near-miss
    assert untyped[0] == 2
    assert name in untyped[2]
    listed = _run(capsys, ["list"])
    assert listed == _run(capsys, ["list", "."])
    _no_poison(listed)


# --- b4: non-record JSON still falls back (positive control) -------------------

@pytest.mark.parametrize("name", ["package.json", "gaps.json", ".gap-020.json"])
@pytest.mark.parametrize("content", ["gap-copy", "plain"])
def test_b4_non_record_json_reads_the_bundle(capsys, poisoned, make_cwd, name, content):
    make_cwd(name, None if content == "gap-copy" else b"{}\n")
    rc, out, err = _run(capsys, ["list"])
    assert rc == 0
    assert POISON in out
    assert _run(capsys, ["validate"]) == (0, "OK: 2 gap record(s) valid.\n", "")


# --- b5: unchanged cases -------------------------------------------------------

@pytest.mark.parametrize("verb", VERBS, ids=VID)
def test_b5_canonical_record_name_still_wins(capsys, poisoned, make_cwd, verb):
    make_cwd("GAP-020-x.json")
    untyped = _run(capsys, verb)
    typed = _run(capsys, _typed(verb))
    assert untyped == typed
    _no_poison(untyped, typed)
    assert untyped[0] == 0


def test_b5_empty_local_gaps_dir_still_wins(capsys, poisoned, make_cwd):
    cwd = make_cwd(None)
    (cwd / "gaps").mkdir()
    untyped = _run(capsys, ["list"])
    typed = _run(capsys, ["list", "gaps"])
    assert untyped == typed
    _no_poison(untyped, typed)


@pytest.mark.skipif(not hasattr(os, "geteuid") or os.geteuid() == 0,
                    reason="root ignores directory permissions")
@pytest.mark.parametrize("verb", [["list"], ["validate"]], ids=VID)
def test_b5_unsearchable_cwd_still_refused(capsys, poisoned, make_cwd, verb):
    cwd = make_cwd("gap-020-lower.json")
    cwd.chmod(0)
    try:
        rc, out, err = _run(capsys, verb)
    finally:
        cwd.chmod(0o755)
    assert (rc, out, err) == (2, "", UNREADABLE)


@pytest.mark.parametrize("name", [None, "gap-020-lower.json", "GAP-020-x.json",
                                  "GAP-020-x.JSON", "package.json"])
@pytest.mark.parametrize("verb", [["validate"], ["list"]], ids=VID)
def test_b5_no_bundle_untyped_equals_typed(capsys, nobundle, make_cwd, name, verb):
    make_cwd(name)
    assert _run(capsys, verb) == _run(capsys, _typed(verb))


def test_b5_iter434_modules_still_present():
    mods = sorted(p.name for p in (REPO / "tests").glob("test_iter434_*.py"))
    assert mods == ["test_iter434_behavior.py", "test_iter434_fix_review.py"]


# --- b6: one predicate ---------------------------------------------------------

TRUE_NAMES = ["GAP-1.json", "gap-1.json", "GAP-1.JSON", "Gap-1.json.bak"]
FALSE_NAMES = ["package.json", "gaps.json", "GAP.json", ".gap-1.json", "README.md"]


@pytest.mark.parametrize("name", TRUE_NAMES + FALSE_NAMES)
def test_b6_looks_like_record_table(name):
    assert registry.looks_like_record(name) is (name in TRUE_NAMES)


@pytest.mark.parametrize("name", TRUE_NAMES + FALSE_NAMES)
def test_b6_near_miss_is_defined_by_looks_like_record(name):
    expected = registry.looks_like_record(name) and not name.endswith(".json")
    assert bool(registry._is_near_miss(name)) is expected


def test_b6_signature():
    sig = inspect.signature(registry.looks_like_record)
    assert list(sig.parameters) == ["name"]


def test_b6_cli_has_no_case_sensitive_probe():
    text = pathlib.Path(cli.__file__).read_text()
    assert not re.search(r"""startswith\(\s*["']GAP-["']""", text)


# --- b7: README states the rule ------------------------------------------------

def test_b7_readme_precedence_sentence():
    readme = (REPO / "README.md").read_text()
    paras = [p for p in readme.split("\n\n") if "take precedence" in p]
    assert len(paras) == 1
    para = paras[0]
    assert "in any letter case" in para
    assert "GAP-020-x.JSON" in para
    assert "(it holds a `GAP-*.json` record)" not in readme


def test_b7_register_arg_docstring_drops_case_sensitive_claim():
    doc = inspect.getdoc(cli._register_arg) or ""
    assert doc.strip()
    if "GAP-*.json" in doc:
        assert "case" in doc.lower()
