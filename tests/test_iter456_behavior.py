"""Iteration 456 -- `radar list --near TEXT` ranks the register against a builder's pitch.

ISOLATION: black-box.  No implementation source was read to write this module -- not
`src/`, not `tools/`, not `git diff`, not the engineer's or reviewer's notes.  Every
expectation comes from the spec's Expected Behaviors (state/iter-456/pm.md), from the
conventions of files under `tests/`, or from RUNNING the product.

THE ORACLE.  Each `--near` row must be byte-identical to its plain `list` row, so plain
`list` on the same synthetic register at the same floor is the oracle for every row; the
expected ORDER and the expected shared-word sets are hand-written literals derived from the
spec's word rule.  Behavior 9's "unchanged from HEAD" is pinned as sha256 literals captured
once from a `git archive` copy of the pre-change tree (H1: never a `git show HEAD`
baseline), over a register that is fully synthetic and path-free in its output.

COSTS.  A SIX-record synthetic register in tmp, every invocation in-process.  No live
self-scan, no `radar scan` of any tree, no network.  One subprocess (the pydantic-free
import probe).
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import pathlib
import subprocess
import sys

import pytest

from agent_gap_radar.cli import main

# Hard import, never `importorskip`: the shipped minimal schema-valid record.
from test_iter217_behavior import RECORD

REPO = pathlib.Path(__file__).resolve().parents[1]

#: The pitch most behaviors use.  Every word in it is >= 3 chars and not a stop word.
PITCH = "sandbox snapshot filesystem checkpoint replay"


def _ev(source_class: str) -> list[dict]:
    return [{**RECORD["evidence"][0], "source_class": source_class}]


#: Measured with plain `radar list` (floor 2):
#:   GAP-001 p=9.3 c=5   GAP-002 p=7.7 c=5   GAP-005 p=5.7 c=5   GAP-006 p=5.7 c=4
#:   GAP-003 p=9.3 c=0 [below-floor]   GAP-004 p=6.7 c=1 [below-floor]
#: At --floor 5 GAP-006 also turns below-floor.
#: Shared words with PITCH (title + problem + symptom only):
#:   003 {checkpoint, replay, sandbox, snapshot} = 4   002 {checkpoint, filesystem, snapshot} = 3
#:   001 {sandbox} = 1   006 {replay} = 1   004 {replay} = 1
#:   005 none -- every PITCH word sits only in its build_hypothesis/why_now/existing/tags.
RECORDS = (
    dict(RECORD, id="GAP-001", title="Sandbox escape goes unnoticed", severity=5,
         frequency=5, layer="sandbox-isolation"),
    dict(RECORD, id="GAP-002", title="Snapshot and checkpoint are lost",
         problem="filesystem state vanishes", severity=4),
    dict(RECORD, id="GAP-003", title="Sandbox snapshot replay", problem="no checkpoint",
         evidence=_ev("model-output"), severity=5, frequency=5),
    dict(RECORD, id="GAP-004", title="Replay drift", severity=3,
         evidence=_ev("secondary-summary")),
    dict(RECORD, id="GAP-005", title="Quota contention", problem="the agent ab",
         symptom="tool run", build_hypothesis="sandbox", why_now="snapshot",
         existing=["checkpoint"], tags=["replay"], severity=2, layer="cost-governance"),
    dict(RECORD, id="GAP-006", title="Cost meter missing", symptom="replay", severity=2,
         evidence=_ev("vendor-primary")),
)

ORDER = ["GAP-003", "GAP-002", "GAP-001", "GAP-006", "GAP-004"]
SHARED = {
    "GAP-003": ["checkpoint", "replay", "sandbox", "snapshot"],
    "GAP-002": ["checkpoint", "filesystem", "snapshot"],
    "GAP-001": ["sandbox"],
    "GAP-006": ["replay"],
    "GAP-004": ["replay"],
}


def note(k: int) -> str:
    return f"Note: {k} record(s) share no word with --near and are not listed\n"


@pytest.fixture(scope="module")
def reg(tmp_path_factory) -> str:
    directory = tmp_path_factory.mktemp("iter456") / "gaps"
    directory.mkdir()
    for record in RECORDS:
        (directory / f"{record['id']}.json").write_text(json.dumps(record),
                                                        encoding="utf-8")
    return str(directory)


def run(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = main(argv)
        except SystemExit as exc:  # argparse refusals
            code = exc.code if isinstance(exc.code, int) else 2
    return code or 0, out.getvalue(), err.getvalue()


def ok(argv: list[str]) -> tuple[str, str]:
    code, out, err = run(argv)
    assert code == 0, (argv, code, out, err)
    return out, err


def ids(out: str) -> list[str]:
    return [line.split()[0] for line in out.splitlines() if line.strip()]


def plain_rows(reg: str, *extra: str) -> dict[str, str]:
    out, err = ok(["list", reg, *extra])
    assert err == ""
    return {line.split()[0]: line for line in out.splitlines()}


def _one_newline(text: str) -> None:
    assert text.endswith("\n") and not text.endswith("\n\n"), repr(text[-40:])


# --- 0. the synthetic register is what the comments say -----------------------------------

def test_register_plain_listing_is_as_measured(reg):
    out, err = ok(["list", reg])
    assert err == ""
    assert ids(out) == ["GAP-001", "GAP-002", "GAP-005", "GAP-006", "GAP-003", "GAP-004"]
    assert [line.endswith("  [below-floor]") for line in out.splitlines()] == [
        False, False, False, False, True, True]


# --- 1. listed set + byte-identical rows + one newline -------------------------------------

def test_b1_lists_exactly_sharing_records_with_plain_rows(reg):
    out, err = ok(["list", reg, "--near", PITCH])
    rows = plain_rows(reg)
    assert set(ids(out)) == set(SHARED)
    assert "GAP-005" not in ids(out)
    for line in out.splitlines():
        assert line == rows[line.split()[0]]
    _one_newline(out)


def test_b1_rows_match_plain_at_same_floor(reg):
    for floor in ("3", "5"):
        out, _ = ok(["list", reg, "--near", PITCH, "--floor", floor])
        rows = plain_rows(reg, "--floor", floor)
        for line in out.splitlines():
            assert line == rows[line.split()[0]], (floor, line)
    out5, _ = ok(["list", reg, "--near", PITCH, "--floor", "5"])
    assert "GAP-006  p= 5.7  c=4  Cost meter missing  [below-floor]" in out5.splitlines()


def test_b1_default_path_reads_local_gaps(reg, monkeypatch):
    monkeypatch.chdir(pathlib.Path(reg).parent)
    assert run(["list", "--near", PITCH]) == run(["list", reg, "--near", PITCH])


# --- 2. order + determinism -----------------------------------------------------------------

def test_b2_order_by_shared_count_then_plain_order(reg):
    out, _ = ok(["list", reg, "--near", PITCH])
    assert ids(out) == ORDER
    counts = [len(SHARED[g]) for g in ids(out)]
    assert counts == sorted(counts, reverse=True)
    # The tie group (1 shared word) keeps plain order: ranked 001, 006 then below-floor 004.
    plain = ids(ok(["list", reg])[0])
    tie = [g for g in ids(out) if len(SHARED[g]) == 1]
    assert tie == [g for g in plain if g in tie]


def test_b2_two_runs_byte_identical(reg):
    for extra in ([], ["--json"], ["--floor", "5"]):
        first = run(["list", reg, "--near", PITCH, *extra])
        assert first == run(["list", reg, "--near", PITCH, *extra])


# --- 3. below-floor displayed, outranks weaker above-floor hits -----------------------------

def test_b3_below_floor_listed_flagged_and_above_weaker(reg):
    out, _ = ok(["list", reg, "--near", PITCH])
    lines = out.splitlines()
    assert lines[0] == "GAP-003  p= 9.3  c=0  Sandbox snapshot replay  [below-floor]"
    order = ids(out)
    assert order.index("GAP-003") < order.index("GAP-002") < order.index("GAP-001")
    # A below-floor record that is the ONLY hit is still listed.
    only, _ = ok(["list", reg, "--near", "drift"])
    assert only == "GAP-004  p= 6.7  c=1  Replay drift  [below-floor]\n"


# --- 4. word rules ----------------------------------------------------------------------------

def test_b4_case_insensitive(reg):
    assert run(["list", reg, "--near", "SANDBOX"]) == run(["list", reg, "--near", "sandbox"])
    assert run(["list", reg, "--near", PITCH.upper()]) == run(["list", reg, "--near", PITCH])
    out, _ = ok(["list", reg, "--near", "SANDBOX"])
    assert ids(out) == ["GAP-001", "GAP-003"]  # a 1-word tie: plain order


def test_b4_short_and_stop_words_never_match(reg):
    # GAP-005's problem is literally "the agent ab"; GAP-002's title holds "and are".
    out, err = ok(["list", reg, "--near", "the agent ab and are escape"])
    assert ids(out) == ["GAP-001"]
    assert err == note(5)
    # control: GAP-005 is listable at all via a real word.
    assert ids(ok(["list", reg, "--near", "quota"])[0]) == ["GAP-005"]


def test_b4_punctuation_separates_words(reg):
    out, _ = ok(["list", reg, "--near", "sandbox,snapshot"])
    assert "GAP-002" in ids(out)  # holds snapshot, not sandbox
    assert run(["list", reg, "--near", "sandbox,snapshot"]) == run(
        ["list", reg, "--near", "sandbox snapshot"])
    assert run(["list", reg, "--near", "(filesystem)."]) == run(
        ["list", reg, "--near", "filesystem"])
    assert ids(ok(["list", reg, "--near", "(filesystem)."])[0]) == ["GAP-002"]


@pytest.mark.parametrize("word,field", [("sandbox", "build_hypothesis"),
                                        ("snapshot", "why_now"),
                                        ("checkpoint", "existing"),
                                        ("replay", "tags")])
def test_b4_only_title_problem_symptom_are_read(reg, word, field):
    # control: `--match` reads that field, so the word really is in GAP-005.
    assert "GAP-005" in ids(ok(["list", reg, "--match", word])[0]), field
    assert "GAP-005" not in ids(ok(["list", reg, "--near", word])[0]), field


# --- 5. elision census ----------------------------------------------------------------------

def test_b5_note_counts_left_out_records(reg):
    _, err = ok(["list", reg, "--near", PITCH])
    assert err == note(1)
    _, err = ok(["list", reg, "--near", "sandbox"])
    assert err == note(4)


def test_b5_k_zero_empty_stderr(reg):
    out, err = ok(["list", reg, "--near", "escape snapshot replay quota cost"])
    assert err == ""
    assert sorted(ids(out)) == [r["id"] for r in RECORDS]
    _, jerr = ok(["list", reg, "--near", "escape snapshot replay quota cost", "--json"])
    assert jerr == ""


def test_b5_text_never_echoed_and_json_same_note(reg):
    pitch = "zebrafish sandbox"
    _, err = ok(["list", reg, "--near", pitch])
    assert "zebrafish" not in err and err == note(4)
    _, jerr = ok(["list", reg, "--near", pitch, "--json"])
    assert jerr == note(4)


# --- 6. no record shares a word -------------------------------------------------------------

def test_b6_no_shared_word_empty_listing(reg):
    out, err = ok(["list", reg, "--near", "zebrafish platypus"])
    assert out == "\n"
    assert out == ok(["list", reg, "--match", "zzzz-no-such"])[0]
    assert err == note(6)


# --- 7. refusal -----------------------------------------------------------------------------

@pytest.mark.parametrize("text", ["", "   ", "the agent run", "a b", "ab, of; to!"])
def test_b7_wordless_text_refused(reg, text):
    for extra in ([], ["--json"]):
        code, out, err = run(["list", reg, "--near", text, *extra])
        assert code == 2, (text, extra)
        assert out == ""
        assert len(err.splitlines()) == 1 and err.endswith("\n"), err
        assert err.startswith("Error: --near"), err


def test_b7_register_error_not_masked(tmp_path):
    missing = str(tmp_path / "nope")
    plain = run(["list", missing])
    assert plain[0] == 2 and plain[2].startswith("Error: ")
    assert run(["list", missing, "--near", PITCH]) == plain
    # even with a wordless TEXT, the register error is the one reported
    assert run(["list", missing, "--near", "the"]) == plain


# --- 8. --json ------------------------------------------------------------------------------

def _doc(reg: str, *extra: str) -> dict:
    out, _ = ok(["list", reg, *extra])
    _one_newline(out)
    return json.loads(out)


def test_b8_json_keys_counts_and_records(reg):
    doc = _doc(reg, "--near", PITCH, "--json")
    assert list(doc) == ["confidence_floor", "layer", "near", "counts", "records"]
    assert doc["near"] == PITCH
    assert doc["counts"] == {"total": 5, "ranked": 3, "below_floor": 2, "no_shared_word": 1}
    assert list(doc["counts"])[-1] == "no_shared_word"
    assert [r["gap_id"] for r in doc["records"]] == ORDER
    plain = {r["gap_id"]: r for r in _doc(reg, "--json")["records"]}
    for record in doc["records"]:
        assert list(record)[-1] == "shared_words"
        assert record["shared_words"] == SHARED[record["gap_id"]]
        rest = {k: v for k, v in record.items() if k != "shared_words"}
        assert rest == plain[record["gap_id"]]
        assert list(rest) == list(plain[record["gap_id"]])


def test_b8_json_near_after_match(reg):
    doc = _doc(reg, "--near", PITCH, "--match", "a", "--json")
    assert list(doc) == ["confidence_floor", "layer", "match", "near", "counts", "records"]
    assert doc["match"] == "a" and doc["near"] == PITCH


def test_b8_json_floor_fields_follow_plain(reg):
    doc = _doc(reg, "--near", PITCH, "--json", "--floor", "5")
    plain = {r["gap_id"]: r for r in _doc(reg, "--json", "--floor", "5")["records"]}
    assert doc["counts"] == {"total": 5, "ranked": 2, "below_floor": 3, "no_shared_word": 1}
    for record in doc["records"]:
        rest = {k: v for k, v in record.items() if k != "shared_words"}
        assert rest == plain[record["gap_id"]]


def test_b8_json_empty_listing(reg):
    doc = _doc(reg, "--near", "zebrafish", "--json")
    assert doc["records"] == []
    assert doc["counts"] == {"total": 0, "ranked": 0, "below_floor": 0, "no_shared_word": 6}


# --- 9. without --near, bytes unchanged from the pre-change tree ----------------------------

#: sha256 of (stdout + "\x00" + stderr + "\x00" + str(rc)), captured once from a
#: `git archive` copy of the pre-change tree on this module's synthetic register.
HEAD_HASHES = {
    "list":
        "b0f2935c964e4984f16793925a36f1243bf9fc0b471683dd54a38d5ed47fff13",
    "list --json":
        "fe19709c7c77286ca2f61e8875bf79656db5b47d276a8d4fe7ebddd68280f2d3",
    "list --floor 5":
        "a43276f62506087048e054459e19702c74f96fe5e2d11ae9470415ca54564087",
    "list --floor 5 --json":
        "2e8f7dde92989fc0a0b6ab74bf023ecb2f862409586c7359ddcb38c13c816787",
    "list --layer orchestration":
        "7cc7b70d292f60062aa55ea42d15cbb1158a2a3839e7ce8936344a36fa337236",
    "list --layer orchestration --json":
        "3422381a48f1c7064d090176396b7ca5679b665f4169cfe2535186907de8f81e",
    "list --layer orchestration --layer cost-governance --json":
        "eccda4a49bf532d58afc1cdb9c2865be334ae0dd3104c68199c82f4a34958d42",
    "list --match replay":
        "6c08193e457edf9016cf27ca1c57395a62afa267e0df1908cc0548f1585a502a",
    "list --match replay --json":
        "03c9380d790893a09206781d6631e576c51dc663bebccb516caa1ef57d933d32",
    "list --match replay --layer orchestration --floor 3 --json":
        "f9fe61545ff2566c8eeb93e05ec4a0c1b885463fc3643e0d5c5c63a75726441f",
    "report":
        "c4437870fce59339cd00d6b903374d1ae287991e06da9772e7ff9d2368079646",
    "show GAP-001":
        "3c93bb4dc1ee3a9c216abb0b2e0ec16f6eb4a1ec8fd0d62a525f7f80e86a6179",
    "show GAP-003 --json":
        "ac7eb30efef7ed9e7e5b20e21270bd2c001d994afdf353815ba8449e3af3ddd0",
    "prd":
        "879c5c3888d643c40442fd4c5ddcc85245c31bf12034217890f0fcf8cd753dc7",
    "prd --gap GAP-002":
        "8b8a6fab254736a3ac485ffcd0b6b2dfbb1ff5054140eb2b03c64839d8d030a8",
}

UNCHANGED_ARGV = [
    ["list"], ["list", "--json"], ["list", "--floor", "5"], ["list", "--floor", "5", "--json"],
    ["list", "--layer", "orchestration"], ["list", "--layer", "orchestration", "--json"],
    ["list", "--layer", "orchestration", "--layer", "cost-governance", "--json"],
    ["list", "--match", "replay"], ["list", "--match", "replay", "--json"],
    ["list", "--match", "replay", "--layer", "orchestration", "--floor", "3", "--json"],
    ["report"], ["show", "GAP-001"], ["show", "GAP-003", "--json"], ["prd"],
    ["prd", "--gap", "GAP-002"],
]


def _fingerprint(argv: list[str], reg: str) -> str:
    verb, rest = argv[0], argv[1:]
    if verb == "show":
        full = [verb, rest[0], reg, *rest[1:]]
    else:
        full = [verb, reg, *rest]
    code, out, err = run(full)
    blob = f"{out}\x00{err}\x00{code}".encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


@pytest.mark.parametrize("argv", UNCHANGED_ARGV, ids=lambda a: " ".join(a))
def test_b9_no_near_bytes_unchanged(reg, argv):
    assert _fingerprint(argv, reg) == HEAD_HASHES[" ".join(argv)]


# --- 10. composition ------------------------------------------------------------------------

def test_b10_layer_narrows_first(reg):
    out, err = ok(["list", reg, "--near", PITCH, "--layer", "orchestration"])
    assert ids(out) == ["GAP-003", "GAP-002", "GAP-006", "GAP-004"]
    assert err == ""  # every orchestration record shares a word: K = 0
    out, err = ok(["list", reg, "--near", PITCH, "--layer", "cost-governance"])
    assert out == "\n" and err == note(1)
    out, err = ok(["list", reg, "--near", PITCH, "--layer", "sandbox-isolation",
                   "--layer", "cost-governance"])
    assert ids(out) == ["GAP-001"] and err == note(1)


def test_b10_match_narrows_first(reg):
    # --match "lost" keeps only GAP-002 in the domain.
    out, err = ok(["list", reg, "--near", PITCH, "--match", "lost"])
    assert ids(out) == ["GAP-002"] and err == ""
    # --match "replay" (incl. GAP-005 via tags): domain 003, 004, 005, 006.
    out, err = ok(["list", reg, "--near", PITCH, "--match", "replay"])
    assert ids(out) == ["GAP-003", "GAP-006", "GAP-004"] and err == note(1)


def test_b10_floor_changes_only_flags(reg):
    out2, err2 = ok(["list", reg, "--near", PITCH])
    out5, err5 = ok(["list", reg, "--near", PITCH, "--floor", "5"])
    assert set(ids(out2)) == set(ids(out5))
    assert err2 == err5
    assert [len(SHARED[g]) for g in ids(out2)] == [len(SHARED[g]) for g in ids(out5)]
    # Records whose below-floor status is the same at both floors keep their order.
    stable = [g for g in ids(out2) if g != "GAP-006"]
    assert [g for g in ids(out5) if g in stable] == stable
    strip = [line.removesuffix("  [below-floor]") for line in out2.splitlines()]
    strip5 = {line.split()[0]: line.removesuffix("  [below-floor]")
              for line in out5.splitlines()}
    for line in strip:
        assert strip5[line.split()[0]] == line


# --- 11. one definition of "resembles" ------------------------------------------------------

def test_b11_lookalike_module_and_promote_aliases():
    from agent_gap_radar import lookalike
    sys.path.insert(0, str(REPO / "tools"))
    try:
        import promote
    finally:
        sys.path.remove(str(REPO / "tools"))
    assert promote._LOOKALIKE_STOP is lookalike.STOP_WORDS
    assert promote._LOOKALIKE_TOKEN is lookalike.TOKEN
    assert promote._lookalike_tokens is lookalike.record_tokens
    assert lookalike.TOKEN.pattern == "[a-z][a-z0-9-]{2,}"
    assert {"the", "agent"} <= set(lookalike.STOP_WORDS)
    assert lookalike.text_tokens("The SANDBOX, snapshot ab agent") == {"sandbox", "snapshot"}
    assert isinstance(lookalike.text_tokens("the"), set)


def test_b11_record_tokens_reads_title_problem_symptom(reg):
    from agent_gap_radar import lookalike, registry
    gaps = {g.id: g for g in registry.load_all(pathlib.Path(reg))}
    tokens = lookalike.record_tokens(gaps["GAP-005"])
    assert tokens == {"quota", "contention"}
    assert lookalike.record_tokens(gaps["GAP-002"]) >= {"snapshot", "checkpoint",
                                                       "filesystem", "lost", "vanishes"}


def test_b11_lookalike_import_is_pydantic_free():
    probe = ("import sys, agent_gap_radar.lookalike; "
             "print('pydantic' in sys.modules)")
    done = subprocess.run([sys.executable, "-c", probe], capture_output=True, text=True,
                          cwd=REPO, check=False)
    assert done.returncode == 0, done.stderr
    assert done.stdout.strip() == "False"


# --- 12. surface ----------------------------------------------------------------------------

def test_b12_help_documents_near():
    code, out, _ = run(["list", "--help"])
    assert code == 0 and "--near TEXT" in out


# `prd` left this list at iteration 467, which gave it `--near` (the hand-off side).
@pytest.mark.parametrize("argv", [["report", "--near", "x"],
                                  ["scan", ".", "--near", "x"]])
def test_b12_other_verbs_reject_near(argv):
    code, out, err = run(argv)
    assert code == 2 and out == ""
    assert "usage:" in err and "--near" in err


def test_b12_docs_name_near():
    contract = (REPO / "docs" / "CONSUMER_CONTRACT.md").read_text(encoding="utf-8")
    list_rows = [line for line in contract.splitlines() if line.startswith("| `radar list")]
    assert list_rows and "--near TEXT" in list_rows[0]
    readme = (REPO / "README.md").read_text(encoding="utf-8")
    assert any(line.startswith("uv run radar list") and "--near" in line
               for line in readme.splitlines())
    assert "display order" in list_rows[0].lower()
