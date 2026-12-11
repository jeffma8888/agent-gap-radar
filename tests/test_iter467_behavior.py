"""Iteration 467 -- `radar prd --near TEXT` hands off the gap `list --near` ranks first.

ISOLATION: black-box.  No implementation source was read to write this module -- not
`src/`, not `tools/`, not `git diff`, not the engineer's or reviewer's notes.  Every
expectation comes from the spec's Expected Behaviors (state/iter-467/pm.md), from the
conventions of files under `tests/`, or from RUNNING the product.

THE ORACLE.  Behaviour 2 defines `prd --near` by `list --near --json`: the selected record
is the FIRST listed row whose `below_floor` is false and whose status is not terminal, and
the document is `prd --gap <that id>`.  So `list --near --json` plus `prd --gap` is the
oracle for every pitch, and the measured ids (GAP-058, GAP-105, GAP-057, GAP-010) are the
spec's literals over the repo's own register.  Behaviour 10's "unchanged when --near is
absent" is pinned as sha256 literals captured once from a `git archive` copy of the
pre-change tree (H1: never a `git show HEAD` baseline) over a fully synthetic register.

COSTS.  Every invocation runs in-process; no `radar scan` of the repo, no network.
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import pathlib

import pytest

from agent_gap_radar.cli import main

# Hard imports, never `importorskip`: the shipped minimal record and the iter-456 register.
from test_iter217_behavior import RECORD
from test_iter456_behavior import RECORDS as SYNTH_RECORDS

REPO = pathlib.Path(__file__).resolve().parents[1]

P = "a coding agent that runs shell commands in a sandbox with my cloud credentials"
TERMINAL = ("addressed", "retired")

NEAR_WORDLESS = (
    "Error: --near needs TEXT with at least one word to match (3 or more letters, digits "
    "or hyphens, starting with a letter, and not a stop word such as 'the' or 'agent'); "
    "omit the flag to select from every record\n"
)
LIST_NEAR_WORDLESS = (
    "Error: --near needs TEXT with at least one word to match (3 or more letters, digits "
    "or hyphens, starting with a letter, and not a stop word such as 'the' or 'agent'); "
    "omit the flag to list every record\n"
)
FROM_SCAN_NEAR = (
    "Error: --from-scan cannot be combined with --near: the scan document's PRESENT "
    "findings are the selection domain, ranked by the register\n"
)
GAP_NEAR = "Error: --gap names the record, so it cannot be combined with --near\n"
GAP_LAYER = "Error: --gap names the record, so it cannot be combined with --layer or --match\n"
GAP_AFTER = "Error: --gap names the record, so it cannot be combined with --after\n"


def no_share(floor: int) -> str:
    return f"Error: no gap that clears the confidence floor {floor} shares a word with --near\n"


def run(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = main(argv)
        except SystemExit as exc:  # argparse refusals
            code = exc.code if isinstance(exc.code, int) else 2
    return code or 0, out.getvalue(), err.getvalue()


@pytest.fixture
def repo(monkeypatch):
    monkeypatch.chdir(REPO)
    return "."


def ok(argv: list[str]) -> tuple[str, str]:
    code, out, err = run(argv)
    assert code == 0, (argv, code, out, err)
    return out, err


def refused(argv: list[str]) -> str:
    code, out, err = run(argv)
    assert code == 2, (argv, code, out[-200:], err)
    assert out == "", (argv, out[-200:])
    return err


def gap_doc(gap_id: str, *extra: str) -> str:
    out, err = ok(["prd", "--gap", gap_id, *extra, "."])
    assert err == ""
    return out


def oracle(text: str, *flags: str, finished: tuple[str, ...] = ()) -> str | None:
    """The first above-floor, non-terminal, unfinished row of `list --near --json`."""
    out, _err = ok(["list", "--near", text, "--json", *flags, "."])
    for row in json.loads(out)["records"]:
        if row["below_floor"] or row["status"] in TERMINAL or row["gap_id"] in finished:
            continue
        return row["gap_id"]
    return None


def _one_newline(text: str) -> None:
    assert text.endswith("\n") and not text.endswith("\n\n"), repr(text[-40:])


# --- 1. the measured pitch hands off GAP-058 -------------------------------------------------
def test_b1_pitch_hands_off_gap_058(repo):
    code, out, err = run(["prd", "--near", P, "."])
    assert (code, err) == (0, "")
    assert out == gap_doc("GAP-058")
    assert json.loads(out)["sourceGap"]["id"] == "GAP-058"


def test_b1_plain_prd_is_not_the_near_pick(repo):
    """The point of the flag: the global top is not the pitch's nearest gap."""
    out, _ = ok(["prd", "."])
    assert json.loads(out)["sourceGap"]["id"] != "GAP-058"


# --- 2. selection rule: equivalence with list --near --json ----------------------------------
EQUIV_CASES = [
    (P, ()),
    ("credentials", ()),
    (P, ("--layer", "observability")),
    ("memory context window summarisation", ()),
    ("prompt injection through tool output", ("--floor", "3")),
    ("budget spend tokens cost", ("--match", "spend")),
    ("sandbox shell", ("--floor", "4")),
    (P, ("--floor", "1")),
]


@pytest.mark.parametrize("text,flags", EQUIV_CASES)
def test_b2_selects_first_eligible_list_near_row(repo, text, flags):
    expected = oracle(text, *flags)
    code, out, err = run(["prd", "--near", text, *flags, "."])
    if expected is None:
        assert code == 2 and out == ""
        assert err.startswith("Error: "), err
        return
    assert (code, err) == (0, ""), (text, flags, err)
    assert out == gap_doc(expected)


def test_b2_equivalence_is_not_vacuous(repo):
    """At least three of the pitches select a record, and not all the same one."""
    picks = {oracle(text, *flags) for text, flags in EQUIV_CASES} - {None}
    assert len(picks) >= 3, picks


@pytest.mark.parametrize("text,flags,expected", [
    (P, ("--layer", "observability"), "GAP-105"),
    ("credentials", (), "GAP-057"),
])
def test_b2_measured_cases(repo, text, flags, expected):
    assert oracle(text, *flags) == expected
    out, err = ok(["prd", "--near", text, *flags, "."])
    assert err == ""
    assert out == gap_doc(expected)


def test_b2_project_and_fixtures_carry_through(repo):
    extra = ("--project", "my-agent", "--with-fixtures")
    out, err = ok(["prd", "--near", P, *extra, "."])
    assert err == ""
    assert out == gap_doc("GAP-058", *extra)
    assert json.loads(out)["project"] == "my-agent"


def _write_register(directory: pathlib.Path, records) -> str:
    directory.mkdir(parents=True)
    for record in records:
        (directory / f"{record['id']}.json").write_text(json.dumps(record), encoding="utf-8")
    return str(directory)


def test_b2_terminal_status_never_selected(tmp_path):
    """Synthetic register: the most-sharing above-floor record is `addressed`."""
    recs = []
    for r in SYNTH_RECORDS:
        recs.append(dict(r, status="addressed") if r["id"] == "GAP-002" else r)
    reg = _write_register(tmp_path / "gaps", recs)
    pitch = "sandbox snapshot filesystem checkpoint replay"
    code, out, err = run(["list", "--near", pitch, "--json", reg])
    if code != 0:
        pytest.fail(f"synthetic register with an addressed record refused: {err}")
    rows = json.loads(out)["records"]
    # GAP-003 is below floor, GAP-002 is terminal: the pick is the third row.
    assert [r["gap_id"] for r in rows][:3] == ["GAP-003", "GAP-002", "GAP-001"]
    assert rows[1]["status"] == "addressed" and rows[0]["below_floor"] is True
    out, err = ok(["prd", "--near", pitch, reg])
    assert json.loads(out)["sourceGap"]["id"] == "GAP-001"
    gap_out, _ = ok(["prd", "--gap", "GAP-001", reg])
    assert out == gap_out


# --- 3. below-floor records are never selected ------------------------------------------------
def test_b3_below_floor_only_match_refused(repo):
    assert refused(["prd", "--near", "unaudited statistics", "."]) == no_share(2)


def test_b3_list_still_displays_below_floor_record(repo):
    out, _ = ok(["list", "--near", "unaudited statistics", "--json", "."])
    rows = json.loads(out)["records"]
    assert [r["gap_id"] for r in rows] == ["GAP-010"]
    assert rows[0]["below_floor"] is True and rows[0]["confidence"] == 1
    text, _ = ok(["list", "--near", "unaudited statistics", "."])
    assert "GAP-010" in text


def test_b3_floor_one_selects_gap_010(repo):
    out, err = ok(["prd", "--near", "unaudited statistics", "--floor", "1", "."])
    assert err == ""
    assert out == gap_doc("GAP-010", "--floor", "1")
    assert out == gap_doc("GAP-010")


def test_b3_no_silent_fallback_to_global_top(repo):
    top, _ = ok(["prd", "."])
    code, out, _ = run(["prd", "--near", "unaudited statistics", "."])
    assert code == 2 and out != top and out == ""


# --- 4. the refusal names the floor it applied ------------------------------------------------
def test_b4_refusal_names_applied_floor(repo):
    assert refused(["prd", "--floor", "3", "--near", "unaudited statistics", "."]) == no_share(3)


def test_b4_no_gap_clears_floor_comes_first(repo):
    err = refused(["prd", "--floor", "6", "--near", P, "."])
    assert err.startswith("Error: no gap clears the confidence floor 6"), err
    assert "shares a word" not in err
    assert err == refused(["prd", "--floor", "6", "."])


# --- 5. wordless pitch -----------------------------------------------------------------------
@pytest.mark.parametrize("text", ["", "the agent and"])
def test_b5_wordless_pitch_refused(repo, text):
    assert refused(["prd", "--near", text, "."]) == NEAR_WORDLESS


@pytest.mark.parametrize("text", ["", "the agent and"])
def test_b5_list_refusal_unchanged(repo, text):
    assert refused(["list", "--near", text, "."]) == LIST_NEAR_WORDLESS


# --- 6. --after composes ---------------------------------------------------------------------
def _finished(tmp_path: pathlib.Path, gap_id: str) -> str:
    doc = json.loads(gap_doc(gap_id))
    for story in doc["stories"]:
        story["passes"] = True
    path = tmp_path / f"{gap_id}.prd.json"
    path.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    return str(path)


def test_b6_after_skips_finished_handoff(repo, tmp_path):
    done = _finished(tmp_path, "GAP-058")
    code, out, err = run(["prd", "--near", P, "--after", done, "."])
    assert code == 0, err
    assert out == gap_doc("GAP-057")
    assert out == gap_doc(oracle(P, finished=("GAP-058",)))
    lines = err.splitlines()
    assert len(lines) == 1 and lines[0].startswith("Note: skipped GAP-058 -- "), err


def test_b6_after_note_matches_plain_after_note(repo, tmp_path):
    done = _finished(tmp_path, "GAP-058")
    _, near_err = ok(["prd", "--near", P, "--after", done, "."])
    _, plain_err = ok(["prd", "--after", done, "."])
    assert near_err == plain_err


# --- 7. --gap + --near -----------------------------------------------------------------------
def test_b7_gap_with_near_refused(repo):
    assert refused(["prd", "--gap", "GAP-001", "--near", P, "."]) == GAP_NEAR


@pytest.mark.parametrize("argv,message", [
    (["--layer", "observability"], GAP_LAYER),
    (["--match", "spend"], GAP_LAYER),
    (["--after", "missing.prd.json"], GAP_AFTER),
])
def test_b7_existing_gap_refusals_unchanged(repo, argv, message):
    assert refused(["prd", "--gap", "GAP-001", *argv, "."]) == message


# --- 8. --from-scan + --near -----------------------------------------------------------------
def test_b8_from_scan_with_near_refused_before_reading(tmp_path):
    missing = tmp_path / "no-such-scan.json"
    assert refused(["prd", "--from-scan", str(missing), "--near", P]) == FROM_SCAN_NEAR
    junk = tmp_path / "junk.json"
    junk.write_text("not json\n", encoding="utf-8")
    assert refused(["prd", "--from-scan", str(junk), "--near", P]) == FROM_SCAN_NEAR
    assert refused(["prd", "--near", P, "--from-scan", str(junk)]) == FROM_SCAN_NEAR


def test_b8_from_scan_without_near_still_reads_document(tmp_path):
    junk = tmp_path / "junk.json"
    junk.write_text("not json\n", encoding="utf-8")
    err = refused(["prd", "--from-scan", str(junk)])
    assert "--near" not in err and err.startswith("Error: ")


# --- 9. single-valued ------------------------------------------------------------------------
def test_b9_two_values_refused(repo):
    err = refused(["prd", "--near", "shell", "--near", "cloud", "."])
    assert err == "Error: --near takes one value for radar prd (got: shell, cloud)\n"


def test_b9_repeated_identical_value_accepted(repo):
    once, _ = ok(["prd", "--near", "credentials", "."])
    twice, err = ok(["prd", "--near", "credentials", "--near", "credentials", "."])
    assert err == "" and twice == once


def test_b9_census_contains_prd_near():
    from agent_gap_radar.cli import build_parser

    parser = build_parser()
    subs = next(a for a in parser._actions if a.__class__.__name__ == "_SubParsersAction")
    prd = subs.choices["prd"]
    near = [a for a in prd._actions if "--near" in a.option_strings]
    assert len(near) == 1
    action = near[0]
    assert action.nargs is None and action.default is None
    assert action.__class__.__name__ != "_AppendAction"


# --- 10. no --near: every existing invocation byte-identical --------------------------------
#: sha256 over (exit code, stdout, stderr with the tmp register path replaced by <REG> and
#: the --after file by <FILE>), captured from a `git archive` copy of the pre-change tree.
FINGERPRINTS = {
    "plain": "828331560cf190a7c6f75c1e3f4bd94ceb50eddd96bc62f1b542c2e7d4b00981",
    "gap": "75760612564bac518cf69591e5ea3e8b426a83990fc810ac6392faf9f8dceb12",
    "layer": "828331560cf190a7c6f75c1e3f4bd94ceb50eddd96bc62f1b542c2e7d4b00981",
    "match": "75760612564bac518cf69591e5ea3e8b426a83990fc810ac6392faf9f8dceb12",
    "after": "21f15c2a9d2a4006fc58fe5951f2fb4ad789c155802a07d6fc9c9137781c4913",
    "floor": "828331560cf190a7c6f75c1e3f4bd94ceb50eddd96bc62f1b542c2e7d4b00981",
    "fixtures": "b29e014932e67395e12ee020ca986090f76940359be381623cca2c40604a34d6",
    "gap-layer": "b57cb0d2417270af2e62b2014fee59971b3067c75092bc003cefed08d2239ac9",
    "from-scan-missing": "0aec54e58a2e5fde430e77a171d9b3cc749afab87221c6d162dec878e2802918",
    "from-scan-junk": "d383f762eed917054591d834a308f9dd4c9f8e7a110ca9c4ba961521c9e2eb6f",
}


def _argvs(reg: str, after: str) -> dict[str, list[str]]:
    return {
        "plain": ["prd", reg],
        "gap": ["prd", "--gap", "GAP-002", reg],
        "layer": ["prd", "--layer", "sandbox-isolation", reg],
        "match": ["prd", "--match", "snapshot", reg],
        "after": ["prd", "--after", after, reg],
        "floor": ["prd", "--floor", "5", reg],
        "fixtures": ["prd", "--with-fixtures", "--project", "demo", reg],
        "gap-layer": ["prd", "--gap", "GAP-002", "--layer", "cost-governance", reg],
        "from-scan-missing": ["prd", "--from-scan", reg + "-missing.json", reg],
        "from-scan-junk": ["prd", "--from-scan", after + ".junk", reg],
    }


def fingerprint(argv: list[str], reg: str, after: str) -> str:
    code, out, err = run(argv)
    blob = f"{code}\x00{out}\x00{err}".replace(after, "<FILE>").replace(reg, "<REG>")
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


@pytest.fixture(scope="module")
def synth(tmp_path_factory):
    root = tmp_path_factory.mktemp("iter467")
    reg = _write_register(root / "gaps", SYNTH_RECORDS)
    code, out, err = run(["prd", "--gap", "GAP-001", reg])
    assert code == 0, err
    doc = json.loads(out)
    for story in doc["stories"]:
        story["passes"] = True
    after = root / "done.prd.json"
    after.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    (root / "done.prd.json.junk").write_text("not json\n", encoding="utf-8")
    return reg, str(after)


@pytest.mark.parametrize("key", sorted(FINGERPRINTS))
def test_b10_no_near_bytes_unchanged(synth, key):
    reg, after = synth
    assert fingerprint(_argvs(reg, after)[key], reg, after) == FINGERPRINTS[key]


def test_b10_near_document_has_no_extra_key(repo):
    near, _ = ok(["prd", "--near", P, "."])
    assert list(json.loads(near)) == list(json.loads(gap_doc("GAP-058")))
    assert "near" not in near.split('"sourceGap"')[0]


# --- 11. help and docs -----------------------------------------------------------------------
def _prd_help() -> str:
    code, out, _ = run(["prd", "--help"])
    assert code == 0
    return out


def test_b11_help_lists_near_last():
    text = _prd_help()
    options = text.split("options:", 1)[1]
    flags = [line.split()[0] for line in options.splitlines()
             if line.startswith("  -")]
    assert flags[-1] == "--near", flags
    assert flags[-2] == "--from-scan", flags
    assert "--near TEXT" in options and "--from-scan DOC" in options
    usage = text.split("positional arguments:", 1)[0]
    assert usage.index("[--from-scan DOC]") < usage.index("[--near TEXT]")


def test_b11_near_help_content():
    options = " ".join(_prd_help().split("options:", 1)[1].split())
    entry = options[options.index("--near TEXT"):]
    assert "list --near" in entry
    assert "floor" in entry
    assert "--gap" in entry and "--from-scan" in entry
    fs = options[options.index("--from-scan DOC"):options.index("--near TEXT")]
    assert "--near" in fs, fs


def test_b11_docs_synopsis_ends_with_near():
    readme = (REPO / "README.md").read_text(encoding="utf-8")
    contract = (REPO / "docs" / "CONSUMER_CONTRACT.md").read_text(encoding="utf-8")
    # AMBIGUITY (noted for the PM): README carries no bracketed `radar prd [...]` synopsis,
    # only quickstart examples, so README must instead document a `prd ... --near` example.
    assert any("radar prd" in line and "--near" in line and "--from-scan" not in line
               for line in readme.splitlines()), "README has no prd --near example"
    for name, text in (("CONSUMER_CONTRACT.md", contract),):
        synopses = [line for line in text.splitlines()
                    if "radar prd [" in line and "[--from-scan DOC]" in line]
        assert synopses, name
        for line in synopses:
            head = line.split("|")[1] if line.startswith("|") else line
            assert head.rstrip().rstrip("`").rstrip().endswith("[--from-scan DOC] [--near TEXT]"), (
                name, head)
    assert "--near TEXT` selects the FIRST row of `radar list --near" in contract


def test_b11_near_has_no_defaults_row():
    for path in sorted((REPO / "docs").rglob("*.md")):
        text = path.read_text(encoding="utf-8")
        if "## Defaults" not in text:
            continue
        section = text.split("## Defaults", 1)[1].split("\n## ", 1)[0]
        for line in section.splitlines():
            assert not ("prd" in line and "--near" in line), (path.name, line)


# --- 12. deterministic -----------------------------------------------------------------------
def test_b12_two_runs_byte_identical_one_newline(repo):
    first = run(["prd", "--near", P, "."])
    second = run(["prd", "--near", P, "."])
    assert first == second
    _one_newline(first[1])
