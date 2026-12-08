"""Iteration 432: prose swept in by a wildcard glob can never MITIGATE a gap.

THE ISOLATION CONTRACT IS HONORED.  Every expectation comes from ``pm.md``'s
Expected Behaviors 1-10, the README / consumer contract and from running the CLI;
no test was written from the implementation source, the engineer's or reviewer's
notes, or any diff.

Why this matters: ``--exit-code`` is the release gate and ABSENT is the only verdict
that calls a target safe.  GAP-020's own ``bad`` reproduction sample plus ONE README
line ("we do not commit a uv.lock yet") used to read ABSENT at ``README.md:3`` with
rc 0 -- the very sentence a project WITHOUT the control writes cleared the gap.  A
prose file (``.md``, ``.markdown``, ``.rst``, ``.adoc``, any case) reached by a glob
that does not name its kind is now out of every ``mitigated_when`` and every
``content_absent`` domain; a kind-naming glob (``**/*.md``) still admits it, and a
signature rule (``present_when`` / ``applies_when``) still reads it (prose may still
EXHIBIT a gap -- the conservative direction).

Black-box: drives ``agent_gap_radar.cli.main`` in-process.  Targets are small tmp git
repos built from the committed register's fixtures plus literal strings below.
Ship hazards: no sha, no ``file:line`` of a ship-rewritten file (H1); no wall-clock
bound (H2); no extras (H3).  Offline; every path derives from this file's location.
"""

from __future__ import annotations

import contextlib
import copy
import io
import json
import os
import pathlib
import re
import subprocess

import pytest

from _selfscan import selfscan, selfscan_run_cache  # noqa: F401  (autouse: run-wide cache)
from agent_gap_radar.cli import main

REPO = pathlib.Path(__file__).resolve().parents[1]
LIVE_GAPS = REPO / "gaps"
CONTRACT = REPO / "docs" / "CONSUMER_CONTRACT.md"
README = REPO / "README.md"

GIT_ENV = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid")

README_TODO = "# t\n\nTODO: we do not commit a uv.lock yet, so results are not reproducible.\n"
ROADMAP_TODO = "- [ ] stamp image_digest into each result row\n"
PROSE_SUFFIXES = (".md", ".markdown", ".rst", ".adoc")


# ---- helpers ----------------------------------------------------------------------------


def _run(*argv: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = main(list(argv))
        except SystemExit as exc:  # pragma: no cover - argparse refusal
            code = exc.code if isinstance(exc.code, int) else 2
    return int(code or 0), out.getvalue(), err.getvalue()


def _record_path(gap: str) -> pathlib.Path:
    (path,) = sorted(LIVE_GAPS.glob(f"{gap}-*.json"))
    return path


def _fixture(gap: str, side: str) -> dict[str, str]:
    return json.loads(_record_path(gap).read_text(encoding="utf-8"))["check"]["fixtures"][side]


def _git(root: pathlib.Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, env=GIT_ENV, check=True, capture_output=True)


def _git_target(root: pathlib.Path, files: dict[str, str]) -> pathlib.Path:
    root.mkdir(parents=True)
    for rel, body in files.items():
        dest = root / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(body, encoding="utf-8")
    _git(root, "init", "-q")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "init")
    return root


def _gate_json(target: pathlib.Path, gap: str, gaps: pathlib.Path = LIVE_GAPS) -> tuple[int, dict]:
    """`radar scan T --gap G --exit-code --json`: (rc, the one finding)."""
    code, out, err = _run("scan", str(target), "--gaps", str(gaps), "--gap", gap,
                          "--exit-code", "--json")
    assert err == "", err
    assert out.endswith("\n") and not out.endswith("\n\n")
    doc = json.loads(out)
    (finding,) = [f for f in doc["findings"] if f["gap_id"] == gap]
    return code, finding


def _scan_json(target: pathlib.Path, gap: str, gaps: pathlib.Path = LIVE_GAPS) -> dict:
    code, out, err = _run("scan", str(target), "--gaps", str(gaps), "--gap", gap, "--json")
    assert code == 0, err
    assert err == ""
    assert out.endswith("\n") and not out.endswith("\n\n")
    (finding,) = [f for f in json.loads(out)["findings"] if f["gap_id"] == gap]
    return finding


def _gap020(tmp_path: pathlib.Path, extra: dict[str, str], side: str = "bad") -> pathlib.Path:
    return _git_target(tmp_path / "svc", {**_fixture("GAP-020", side), **extra})


# ---- Behaviour 1: the README regression fixture -----------------------------------------


def test_b1_control_bad_fixture_alone_is_present_rc1(tmp_path):
    rc, finding = _gate_json(_gap020(tmp_path, {}), "GAP-020")
    assert (rc, finding["verdict"]) == (1, "PRESENT")


def test_b1_readme_naming_the_missing_lock_cannot_clear_gap020(tmp_path):
    rc, finding = _gate_json(_gap020(tmp_path, {"README.md": README_TODO}), "GAP-020")
    assert finding["verdict"] == "PRESENT"
    assert rc == 1
    assert finding["locations"], "a PRESENT verdict still cites its signature"
    assert not any(loc.startswith("README.md") for loc in finding["locations"])


def test_b1_markdown_surface_agrees(tmp_path):
    target = _gap020(tmp_path, {"README.md": README_TODO})
    code, out, err = _run("scan", str(target), "--gaps", str(LIVE_GAPS), "--gap", "GAP-020")
    assert (code, err) == (0, "")
    assert "| PRESENT | 1 |" in out
    assert "| ABSENT | 0 |" in out
    assert "README.md:" not in out
    assert out.endswith("\n") and not out.endswith("\n\n")


# ---- Behaviour 2: a roadmap TODO under docs/ --------------------------------------------


def test_b2_roadmap_todo_naming_image_digest_cannot_clear_gap020(tmp_path):
    rc, finding = _gate_json(_gap020(tmp_path, {"docs/ROADMAP.md": ROADMAP_TODO}), "GAP-020")
    assert (rc, finding["verdict"]) == (1, "PRESENT")
    assert not any(loc.startswith("docs/") for loc in finding["locations"])


# ---- Behaviour 3: every prose suffix, any case ------------------------------------------


@pytest.mark.parametrize("name", [
    "NOTES.markdown", "NOTES.rst", "NOTES.adoc", "NOTES.MD", "docs/Guide.Rst",
    "docs/x.ADOC", "sub/dir/README.Markdown",
])
def test_b3_each_prose_suffix_and_case_stays_present(tmp_path, name):
    rc, finding = _gate_json(_gap020(tmp_path, {name: README_TODO}), "GAP-020")
    assert (rc, finding["verdict"]) == (1, "PRESENT")
    assert not any(loc.startswith(name) for loc in finding["locations"])


# ---- Behaviour 4: .txt is NOT prose -----------------------------------------------------


def test_b4_txt_still_mitigates_through_the_wildcard(tmp_path):
    rc, finding = _gate_json(_gap020(tmp_path, {"NOTES.txt": README_TODO}), "GAP-020")
    assert (rc, finding["verdict"]) == (0, "ABSENT")
    assert any(re.fullmatch(r"NOTES\.txt:\d+", loc) for loc in finding["locations"]), \
        finding["locations"]


def test_b4_near_miss_suffixes_are_not_prose(tmp_path):
    # Only the four listed suffixes are prose: a name that merely CONTAINS ".md" is data.
    rc, finding = _gate_json(_gap020(tmp_path, {"notes.md.txt": README_TODO}), "GAP-020")
    assert (rc, finding["verdict"]) == (0, "ABSENT")
    assert any(loc.startswith("notes.md.txt:") for loc in finding["locations"])


# ---- Behaviour 5: good fixture + every register fixture pair ----------------------------


def test_b5_gap020_good_fixture_still_absent_with_its_two_locators(tmp_path):
    rc, finding = _gate_json(_gap020(tmp_path, {}, side="good"), "GAP-020")
    assert (rc, finding["verdict"]) == (0, "ABSENT")
    assert "Dockerfile:1" in finding["locations"]
    assert "harness/report.py:8" in finding["locations"]


def test_b5_good_fixture_plus_prose_still_absent(tmp_path):
    # Dropping prose never removes a real mitigation found in code.
    rc, finding = _gate_json(_gap020(tmp_path, {"README.md": README_TODO}, side="good"), "GAP-020")
    assert (rc, finding["verdict"]) == (0, "ABSENT")
    assert not any(loc.startswith("README.md") for loc in finding["locations"])


def _fixture_gaps() -> list[str]:
    ids = []
    for path in sorted(LIVE_GAPS.glob("GAP-*.json")):
        rec = json.loads(path.read_text(encoding="utf-8"))
        fx = (rec.get("check") or {}).get("fixtures") or {}
        if fx.get("bad") and fx.get("good"):
            ids.append(rec["gap_id"] if "gap_id" in rec else rec["id"])
    return ids


FIXTURE_GAPS = _fixture_gaps()


def test_b5_the_register_has_fixture_pairs_to_sweep():
    assert len(FIXTURE_GAPS) >= 20, FIXTURE_GAPS


@pytest.mark.parametrize("gap", FIXTURE_GAPS)
def test_b5_every_fixture_pair_keeps_its_two_sided_verdict(tmp_path, gap):
    bad = _git_target(tmp_path / "bad", _fixture(gap, "bad"))
    good = _git_target(tmp_path / "good", _fixture(gap, "good"))
    # The committed fixture contract (tests/test_checks_fixtures.py): bad FIRES and
    # good does NOT.  Spec ambiguity noted: pm.md says good "gives ABSENT", but several
    # committed good fixtures (GAP-003/004/006/008/015) read MANUAL at HEAD, so the
    # reasonable reading is "good never reads PRESENT".
    assert _scan_json(bad, gap)["verdict"] == "PRESENT"
    assert _scan_json(good, gap)["verdict"] != "PRESENT"


# ---- Behaviours 6-8: a one-record temp register -----------------------------------------

SIG_PY = {"kind": "content_matches", "globs": ["**/*.py"], "pattern": "QQSIGNATUREQQ"}
APPLY_PY = {"kind": "content_matches", "globs": ["**/*.py"], "pattern": "QQAPPLIESQQ"}
MIT_TOKEN = "QQMITIGATIONQQ"
CODE = "x = 'QQAPPLIESQQ QQSIGNATUREQQ'\n"


def _temp_register(root: pathlib.Path, check: dict) -> pathlib.Path:
    """Copy GAP-020's record (valid evidence, citations) with a replaced check."""
    src = _record_path("GAP-020")
    rec = json.loads(src.read_text(encoding="utf-8"))
    new = copy.deepcopy(rec["check"])
    for slot in ("applies_when", "present_when", "mitigated_when"):
        new.pop(slot, None)
    new.update(check)
    rec["check"] = new
    gaps = root / "reg" / "gaps"
    gaps.mkdir(parents=True)
    (gaps / src.name).write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")
    return gaps


def _mit_check(globs: list[str]) -> dict:
    return {
        "applies_when": APPLY_PY,
        "present_when": SIG_PY,
        "mitigated_when": {"kind": "content_matches", "globs": globs, "pattern": MIT_TOKEN},
        "fixtures": {
            "bad": {"app.py": CODE},
            "good": {"app.py": CODE, "safe.py": f"# {MIT_TOKEN}\n"},
        },
    }


# Measured verdict semantics (CLI): applies + mitigation found + NO signature -> ABSENT;
# applies + signature + mitigation -> MANUAL (both sides seen); applies + signature and
# no mitigation -> PRESENT.  So "ABSENT with the .md locator" needs a signature-free
# target, and "PRESENT when present_when matched" needs the signature.
APPLY_ONLY = "x = 'QQAPPLIESQQ'\n"
NOTES = {"docs/NOTES.md": f"ok\n{MIT_TOKEN}\n"}


@pytest.mark.parametrize("glob", ["**/*.md", "docs/NOTES.md", "**/NOTES.md"])
def test_b6_kind_naming_glob_still_admits_prose(tmp_path, glob):
    gaps = _temp_register(tmp_path, _mit_check([glob]))
    target = _git_target(tmp_path / "t", {"app.py": APPLY_ONLY, **NOTES})
    finding = _scan_json(target, "GAP-020", gaps)
    assert finding["verdict"] == "ABSENT"
    assert "docs/NOTES.md:2" in finding["locations"]


def test_b6_kind_naming_glob_with_signature_sees_the_mitigation(tmp_path):
    gaps = _temp_register(tmp_path, _mit_check(["**/*.md"]))
    target = _git_target(tmp_path / "t", {"app.py": CODE, **NOTES})
    assert _scan_json(target, "GAP-020", gaps)["verdict"] != "PRESENT"


@pytest.mark.parametrize("glob", ["**/*", "**", "docs/*"])
def test_b6_wildcard_glob_no_longer_admits_prose(tmp_path, glob):
    gaps = _temp_register(tmp_path, _mit_check([glob]))
    target = _git_target(tmp_path / "t", {"app.py": APPLY_ONLY, **NOTES})
    finding = _scan_json(target, "GAP-020", gaps)
    assert finding["verdict"] != "ABSENT"
    assert not any("NOTES.md" in loc for loc in finding["locations"])


@pytest.mark.parametrize("glob", ["**/*", "**", "docs/*"])
def test_b6_wildcard_glob_with_signature_reads_present(tmp_path, glob):
    gaps = _temp_register(tmp_path, _mit_check([glob]))
    target = _git_target(tmp_path / "t", {"app.py": CODE, **NOTES})
    finding = _scan_json(target, "GAP-020", gaps)
    assert finding["verdict"] == "PRESENT"
    assert not any("NOTES.md" in loc for loc in finding["locations"])


def test_b6_wildcard_glob_still_admits_code(tmp_path):
    # Positive control: the wildcard mitigation still works on a file that runs.
    gaps = _temp_register(tmp_path, _mit_check(["**/*"]))
    target = _git_target(tmp_path / "t", {"app.py": APPLY_ONLY, "docs/safe.py": f"# {MIT_TOKEN}\n"})
    finding = _scan_json(target, "GAP-020", gaps)
    assert finding["verdict"] == "ABSENT"
    assert "docs/safe.py:1" in finding["locations"]


def test_b7_signature_over_wildcard_still_reads_prose(tmp_path):
    check = {
        "applies_when": APPLY_PY,
        "present_when": {"kind": "content_matches", "globs": ["**/*"], "pattern": "QQSIGNATUREQQ"},
        "mitigated_when": {"kind": "content_matches", "globs": ["**/*.py"], "pattern": MIT_TOKEN},
        "fixtures": {"bad": {"app.py": CODE}, "good": {"app.py": CODE, "s.py": f"{MIT_TOKEN}\n"}},
    }
    gaps = _temp_register(tmp_path, check)
    target = _git_target(tmp_path / "t", {"app.py": "x = 'QQAPPLIESQQ'\n",
                                          "README.md": "# r\n\nQQSIGNATUREQQ here\n"})
    finding = _scan_json(target, "GAP-020", gaps)
    assert finding["verdict"] == "PRESENT"
    assert "README.md:3" in finding["locations"]


def test_b7_applies_when_over_wildcard_still_reads_prose(tmp_path):
    check = {
        "applies_when": {"kind": "content_matches", "globs": ["**/*"], "pattern": "QQAPPLIESQQ"},
        "present_when": SIG_PY,
        "mitigated_when": {"kind": "content_matches", "globs": ["**/*.py"], "pattern": MIT_TOKEN},
        "fixtures": {"bad": {"app.py": CODE}, "good": {"app.py": CODE, "s.py": f"{MIT_TOKEN}\n"}},
    }
    gaps = _temp_register(tmp_path, check)
    target = _git_target(tmp_path / "t", {"app.py": "x = 'QQSIGNATUREQQ'\n",
                                          "NOTES.rst": "QQAPPLIESQQ\n"})
    assert _scan_json(target, "GAP-020", gaps)["verdict"] == "PRESENT"


def _absent_check(globs: list[str]) -> dict:
    return {
        "applies_when": APPLY_PY,
        "present_when": {"kind": "all_of", "rules": [
            SIG_PY,
            {"kind": "content_absent", "globs": globs, "pattern": "QQSUPPRESSQQ"},
        ]},
        "mitigated_when": {"kind": "content_matches", "globs": ["**/*.py"], "pattern": MIT_TOKEN},
        "fixtures": {"bad": {"app.py": CODE}, "good": {"app.py": CODE, "s.py": f"{MIT_TOKEN}\n"}},
    }


def test_b8_content_absent_over_wildcard_ignores_prose(tmp_path):
    gaps = _temp_register(tmp_path, _absent_check(["**/*"]))
    target = _git_target(tmp_path / "t", {"app.py": CODE, "README.md": "QQSUPPRESSQQ\n"})
    assert _scan_json(target, "GAP-020", gaps)["verdict"] == "PRESENT"


def test_b8_content_absent_over_wildcard_still_reads_code(tmp_path):
    # Positive control: suppressing vocabulary in a file that runs still suppresses.
    gaps = _temp_register(tmp_path, _absent_check(["**/*"]))
    target = _git_target(tmp_path / "t", {"app.py": CODE, "conf.py": "QQSUPPRESSQQ\n"})
    assert _scan_json(target, "GAP-020", gaps)["verdict"] != "PRESENT"


def test_b8_content_absent_kind_naming_glob_still_reads_prose(tmp_path):
    gaps = _temp_register(tmp_path, _absent_check(["**/*.md"]))
    target = _git_target(tmp_path / "t", {"app.py": CODE, "README.md": "QQSUPPRESSQQ\n"})
    assert _scan_json(target, "GAP-020", gaps)["verdict"] != "PRESENT"


def test_b8_real_register_pip_freeze_in_readme_no_longer_suppresses_gap020(tmp_path):
    # `pip freeze` is in GAP-020's content_absent vocabulary but NOT in its mitigation
    # vocabulary, so this arm isolates the content_absent half on the live register.
    readme = "# t\n\nSomeday we will run pip freeze before each benchmark.\n"
    rc, finding = _gate_json(_gap020(tmp_path, {"README.md": readme}), "GAP-020")
    assert (rc, finding["verdict"]) == (1, "PRESENT")


# ---- Behaviour 9: self-scan verdicts unchanged ------------------------------------------


@pytest.fixture(scope="module")
def self_doc() -> dict:
    code, out, err = selfscan(["--json"])
    assert code == 0, err
    return json.loads(out)


def test_b9_self_scan_verdict_counts_unchanged(self_doc):
    counts = {k: v for k, v in self_doc["counts"].items() if v}
    # Iter 457 moved one record MANUAL -> ABSENT on purpose: `checks._list_tracked` now
    # hands its one subprocess an explicit `env = {...}` mapping (git's repo-local
    # variables stripped), which is exactly CHK-057's (GAP-058) mitigation signature.
    # The verdict is derived from the register's own rule, so the pin follows it.
    # Iter 458 moved that same record back ABSENT -> MANUAL: CHK-057 no longer credits a
    # comprehension over os.environ as a scoped env, and reads that whole-environment
    # pass-through as the signature, so `env=env` carrying it fails closed to MANUAL.
    assert counts == {"ABSENT": 34, "MANUAL": 40, "NOT_APPLICABLE": 36, "PRESENT": 9}


def test_b9_moved_findings_cite_no_prose_and_have_the_measured_counts(self_doc):
    by_id = {f["gap_id"]: f for f in self_doc["findings"]}
    assert len(by_id["GAP-020"]["locations"]) == 3
    assert len(by_id["GAP-109"]["locations"]) == 5
    for gap in ("GAP-020", "GAP-049", "GAP-109"):
        for loc in by_id[gap]["locations"]:
            path = loc.rsplit(":", 1)[0].lower()
            assert not path.endswith(PROSE_SUFFIXES), (gap, loc)


# ---- Behaviour 10: docs + determinism ---------------------------------------------------


def test_b10_contract_states_the_rule_next_to_the_lockfile_rule():
    text = CONTRACT.read_text(encoding="utf-8")
    lock = text.index("A dependency lockfile (`package-lock.json`")
    para = text[lock:lock + 1200]
    for token in (".md", ".markdown", ".rst", ".adoc", "content_absent"):
        assert token in para, token
    assert "prose" in para.lower()


def test_b10_readme_what_a_scan_reads_names_the_rule():
    text = README.read_text(encoding="utf-8")
    start = text.index("**What a scan reads.**")
    para = text[start:].split("\n\n", 1)[0]
    low = para.lower()
    for token in ("prose", ".md", ".markdown", ".rst", ".adoc"):
        assert token in low, token


def test_b10_output_is_byte_stable_and_ends_in_one_newline(tmp_path):
    target = _gap020(tmp_path, {"README.md": README_TODO, "NOTES.rst": README_TODO})
    for extra in ((), ("--json",)):
        argv = ("scan", str(target), "--gaps", str(LIVE_GAPS), "--gap", "GAP-020", *extra)
        first, second = _run(*argv), _run(*argv)
        assert first == second
        assert first[1].endswith("\n") and not first[1].endswith("\n\n")
