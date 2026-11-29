"""Iteration 434 behaviors: an installed ``radar`` reads the register it was built with.

THE ISOLATION CONTRACT IS HONORED.  Every expectation comes from ``pm.md``'s Expected
Behaviors 1-10, the README, ``pyproject.toml`` and from running the CLI in-process;
no test was written from the implementation source, the engineer's or reviewer's
notes, or any diff.

Seam: ``cli.BUNDLED_REGISTER`` is monkeypatched to a temp copy of ``gaps/`` (or to a
missing path) and the cwd is a temp git repo with no ``gaps/`` and no ``*.json``.
The "bundle NOT read" claims are witnessed by a POISONED bundle: a copy whose only
record carries a unique title, which must never appear in any output.

Ship hazards: no sha, no ``git show HEAD`` baseline, no file:line locator (H1); no
wall-clock bound (H2); no optional extra (H3).  In-process, no self-scan, no network,
no wheel build.
"""

from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import tomllib

import pytest

from agent_gap_radar import cli

REPO = pathlib.Path(__file__).resolve().parents[1]
GAPS = REPO / "gaps"
N_RECORDS = len(list(GAPS.glob("GAP-*.json")))
POISON = "QQPOISONBUNDLEQQ"
VACUOUS_EXIT = ("so --exit-code has no verdict to report; an all-zero census is "
                "vacuous, not a clean target -- check the register path")

GIT_ENV = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid")


def _run(capsys, args):
    try:
        rc = cli.main(args)
    except SystemExit as e:  # argparse-level exits
        rc = e.code if isinstance(e.code, int) else (0 if e.code is None else 2)
    out, err = capsys.readouterr()
    return (rc or 0), out, err


def _git_repo(path: pathlib.Path) -> pathlib.Path:
    path.mkdir(parents=True)
    (path / "a.py").write_text("x = 1\n")
    subprocess.run(["git", "init", "-q"], cwd=path, check=True, env=GIT_ENV)
    subprocess.run(["git", "add", "a.py"], cwd=path, check=True, env=GIT_ENV)
    subprocess.run(["git", "commit", "-qm", "init"], cwd=path, check=True, env=GIT_ENV)
    return path


@pytest.fixture
def emptycwd(tmp_path, monkeypatch):
    cwd = _git_repo((tmp_path / "cwd").resolve())
    assert not (cwd / "gaps").exists()
    assert not list(cwd.glob("*.json"))
    monkeypatch.chdir(cwd)
    return cwd


@pytest.fixture
def target(tmp_path):
    return str(_git_repo((tmp_path / "target").resolve()))


@pytest.fixture
def bundle(tmp_path, monkeypatch):
    b = (tmp_path / "bundle" / "_register").resolve()
    shutil.copytree(GAPS, b)
    assert len(list(b.glob("GAP-*.json"))) == N_RECORDS > 0
    monkeypatch.setattr(cli, "BUNDLED_REGISTER", b)
    return b


@pytest.fixture
def poisoned(tmp_path, monkeypatch):
    """A bundle that, if read, makes its presence visible in any output."""
    b = (tmp_path / "poison" / "_register").resolve()
    b.mkdir(parents=True)
    src = next(GAPS.glob("GAP-020-*.json"))
    rec = json.loads(src.read_text())
    rec["title"] = f"{POISON} bundled title"
    (b / src.name).write_text(json.dumps(rec, indent=2) + "\n")
    monkeypatch.setattr(cli, "BUNDLED_REGISTER", b)
    return b


# --- b1 / b2: packaging --------------------------------------------------------

def test_b1_wheel_force_includes_gaps_as_bundled_register():
    data = tomllib.loads((REPO / "pyproject.toml").read_text())
    wheel = data["tool"]["hatch"]["build"]["targets"]["wheel"]
    assert wheel["force-include"] == {"gaps": "agent_gap_radar/_register"}
    assert wheel["packages"] == ["src/agent_gap_radar"]


def test_b2_source_tree_carries_no_bundled_copy():
    assert not (REPO / "src" / "agent_gap_radar" / "_register").exists()
    assert isinstance(cli.BUNDLED_REGISTER, pathlib.Path)
    assert cli.BUNDLED_REGISTER == pathlib.Path(cli.__file__).parent / "_register"
    assert cli.BUNDLED_REGISTER.is_dir() is False


# --- b3: scan fallback ----------------------------------------------------------

@pytest.mark.parametrize("fmt", [[], ["--json"]])
def test_b3_untyped_scan_reads_the_bundle(capsys, emptycwd, bundle, target, fmt):
    untyped = _run(capsys, ["scan", target, *fmt])
    typed = _run(capsys, ["scan", target, "--gaps", str(REPO), *fmt])
    assert untyped == typed
    if fmt:
        assert json.loads(untyped[1])["records_applied"] == N_RECORDS


# --- b4: positional verbs fallback --------------------------------------------

@pytest.mark.parametrize("verb", [
    ["validate"], ["list"], ["list", "--json"], ["report"],
    ["show", "GAP-020"], ["prd", "--gap", "GAP-020"],
], ids=lambda v: "-".join(v))
def test_b4_untyped_positional_verbs_read_the_bundle(capsys, emptycwd, bundle, verb):
    untyped = _run(capsys, verb)
    # the positional register path goes last (``show`` has ``gap_id`` before it)
    typed = _run(capsys, [*verb, str(REPO)])
    assert untyped == typed
    assert untyped[0] == 0
    assert untyped[1].strip()


def test_b4_validate_counts_bundled_records(capsys, emptycwd, bundle):
    assert _run(capsys, ["validate"]) == (
        0, f"OK: {N_RECORDS} gap record(s) valid.\n", "")


# --- b5: a typed path always wins ---------------------------------------------

def test_b5_typed_dot_list_is_zero_records(capsys, emptycwd, poisoned):
    assert _run(capsys, ["list", "."]) == (0, "\n", "")


def test_b5_typed_dot_validate_refuses(capsys, emptycwd, poisoned):
    rc, out, err = _run(capsys, ["validate", "."])
    assert (rc, out) == (2, "")
    assert err == "Error: no gap records found in .\n"


def test_b5_typed_dot_scan_applies_nothing(capsys, emptycwd, poisoned, target):
    rc, out, err = _run(capsys, ["scan", target, "--gaps", ".", "--json"])
    assert json.loads(out)["records_applied"] == 0
    assert POISON not in out + err


def test_b5_typed_empty_dir_exit_code_refuses(capsys, emptycwd, poisoned, target, tmp_path):
    empty = (tmp_path / "empty").resolve()
    empty.mkdir()
    rc, out, err = _run(capsys, ["scan", target, "--gaps", str(empty), "--exit-code"])
    assert rc == 2
    assert err.startswith("Error: ")
    assert VACUOUS_EXIT in err
    assert POISON not in out + err


def test_b5_poison_bundle_is_live_when_untyped(capsys, emptycwd, poisoned):
    """Control: the poisoned bundle IS visible when the fallback is allowed to fire."""
    rc, out, err = _run(capsys, ["list"])
    assert rc == 0
    assert POISON in out


# --- b6: a local ./gaps/ wins even when empty ----------------------------------

def test_b6_empty_local_gaps_dir_wins(capsys, emptycwd, poisoned):
    (emptycwd / "gaps").mkdir()
    untyped = _run(capsys, ["list"])
    assert untyped == (0, "\n", "")
    assert untyped == _run(capsys, ["list", "gaps"])
    rc, out, err = _run(capsys, ["validate"])
    assert (rc, out) == (2, "")
    assert err == "Error: no gap records found in gaps\n"


# --- b7: no bundle means unchanged behaviour -------------------------------------

@pytest.fixture
def nobundle(tmp_path, monkeypatch):
    missing = (tmp_path / "nowhere" / "_register").resolve()
    monkeypatch.setattr(cli, "BUNDLED_REGISTER", missing)
    return missing


def test_b7_no_bundle_list(capsys, emptycwd, nobundle):
    assert _run(capsys, ["list"]) == (0, "\n", "")
    assert _run(capsys, ["list"]) == _run(capsys, ["list", "."])


def test_b7_no_bundle_validate(capsys, emptycwd, nobundle):
    assert _run(capsys, ["validate"]) == (2, "", "Error: no gap records found in .\n")


def test_b7_no_bundle_show(capsys, emptycwd, nobundle):
    assert _run(capsys, ["show", "GAP-020"]) == (2, "", "Error: no such gap: GAP-020\n")


def test_b7_no_bundle_scan_json(capsys, emptycwd, nobundle, target):
    untyped = _run(capsys, ["scan", target, "--json"])
    assert json.loads(untyped[1])["records_applied"] == 0
    assert untyped == _run(capsys, ["scan", target, "--gaps", ".", "--json"])


# --- b8: published defaults unchanged ------------------------------------------

def test_b8_register_defaults_still_equal_dot():
    parser = cli.build_parser()
    sub = next(a for a in parser._actions if a.__class__.__name__ == "_SubParsersAction")
    seen = {}
    for verb in ("validate", "list", "report", "show", "prd"):
        action = next(a for a in sub.choices[verb]._actions if a.dest == "path")
        seen[verb] = action.default
    action = next(a for a in sub.choices["scan"]._actions if "--gaps" in a.option_strings)
    seen["scan"] = action.default
    assert seen == {v: "." for v in ("validate", "list", "report", "show", "prd", "scan")}
    assert all(isinstance(d, str) for d in seen.values())


# --- b9: no machine path leaks ---------------------------------------------------

@pytest.mark.parametrize("verb", [
    ["scan", "TARGET"], ["scan", "TARGET", "--json"], ["report"],
    ["prd", "--gap", "GAP-020"],
], ids=lambda v: "-".join(v))
def test_b9_no_bundle_path_in_documents(capsys, emptycwd, bundle, target, verb):
    args = [target if a == "TARGET" else a for a in verb]
    rc, out, err = _run(capsys, args)
    assert out.strip()
    assert "_register" not in out
    assert str(bundle) not in out
    assert str(bundle.parent) not in out
    assert out.endswith("\n") and not out.endswith("\n\n")


# --- b10: README -------------------------------------------------------------------

def test_b10_readme_paragraph_mentions_gaps_and_bundled():
    paragraphs = (REPO / "README.md").read_text().split("\n\n")
    hits = [p for p in paragraphs if "gaps/" in p and "bundled" in p.lower()]
    assert hits, "no README paragraph mentions both `gaps/` and 'bundled'"
