"""Iteration 464, tester-side black-box checks: four spent roadmap rows retired.

Written from the spec's Expected Behaviors only. Rows 64, 70, 81 and 144 of the
``PRODUCT.md`` board flip to ``shipped`` with a one-line pointer, their Notes move
verbatim into ``docs/ROADMAP_NOTES_ARCHIVE.md``, and the ``**Next up:**`` ship
order stops naming 64 and 70.

Ship-hazard notes: no commit sha is pinned and no ``git show`` baseline is read.
The Item cells are pinned as fixed literals. Counts that a LATER retirement may
legitimately move (archive section total, pointer total, the exact ship order)
skip once the Done ledger names a ``- iter N `` with N above 464, so a future
paydown is not forced to edit this module.
"""

from __future__ import annotations

import pathlib
import re
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
ROADMAP = ROOT / "PRODUCT.md"
ARCHIVE = ROOT / "docs" / "ROADMAP_NOTES_ARCHIVE.md"
INTEGRITY = ROOT / "tools" / "roadmap_integrity.py"
POINTER = "Notes archived verbatim in `docs/ROADMAP_NOTES_ARCHIVE.md`."
BOARD_END = "## Non-goals for this roadmap"
ROW_START = re.compile(r"^\| (\d+) \| ")
HEADING = re.compile(r"^## Row (\d+)$")
LEDGER_LINE = re.compile(r"^- iter (\d+) ", re.MULTILINE)
THIS_ITER = 464
RETIRED = (64, 70, 81, 144)

#: Item cells as they stood before this iteration, written down as literals.
ITEMS = {
    64: "`PRODUCT.md` has outgrown the index/archive split its own tooling assumes, "
    "and no `*_ARCHIVE.md` file exists",
    70: "`PRODUCT.md` is past the foundry's roadmap index hard budget, and this "
    "product never did the index/archive split",
    81: "`radar list --json` does not publish WHICH layer filter produced a payload, "
    "so a filtered object and a whole register are indistinguishable",
    144: "`show GAP-9`, `show gap-009`, `scan --gap 9` all refuse where the canonical "
    "spelling is unambiguous",
}
NOTES = {
    64: POINTER,
    70: POINTER,
    81: "Iteration 31. " + POINTER,
    144: POINTER,
}
BODY_LENGTHS = {64: 902, 70: 1808, 81: 643, 144: 555}
BODY_PREFIXES = {
    64: "Measured in iteration 31 from the foundry's `doctor`: ",
    70: "Measured in iter 65 with the foundry's OWN judges",
    81: "Split from #16 on RISK, not size.",
    144: "Measured at HEAD `d15a7a8`: ",
}


def _text(path: pathlib.Path) -> str:
    return path.read_bytes().decode("utf-8", errors="strict")


def _board() -> dict[int, list[str]]:
    """Map row id -> the raw board lines starting ``| id | `` above the Non-goals."""
    text = _text(ROADMAP)
    assert text.count(BOARD_END) == 1
    rows: dict[int, list[str]] = {}
    for line in text.split(BOARD_END, 1)[0].split("\n"):
        match = ROW_START.match(line)
        if match:
            rows.setdefault(int(match.group(1)), []).append(line)
    return rows


def _row(row_id: int) -> tuple[str, str, str]:
    """Return (item, status, notes) for a well-formed ``| id | item | status | notes |`` row."""
    lines = _board()[row_id]
    assert len(lines) == 1, f"row {row_id} appears {len(lines)} times on the board"
    line = lines[0]
    assert line.endswith(" |"), f"row {row_id} lost its closing pipe"
    inner = line[len(f"| {row_id} | "): -len(" |")]
    match = re.search(r" \| (shipped|open) \| ", inner)
    assert match is not None, f"row {row_id}: no status cell"
    return inner[: match.start()], match.group(1), inner[match.end():]


def _sections() -> list[tuple[int, list[str]]]:
    """Walk the archive: every ``## Row N`` heading with the lines up to the next heading."""
    lines = _text(ARCHIVE).split("\n")
    out: list[tuple[int, list[str]]] = []
    for line in lines:
        match = HEADING.match(line)
        if match:
            out.append((int(match.group(1)), []))
        elif out:
            out[-1][1].append(line)
    return out


def _body(row_id: int) -> str:
    found = [tail for rid, tail in _sections() if rid == row_id]
    assert len(found) == 1, f"## Row {row_id} appears {len(found)} times"
    tail = found[0]
    # one empty line, a single body line, then an empty separator (or EOF's empty split)
    assert tail[0] == "", f"Row {row_id}: heading not followed by an empty line"
    assert tail[1].strip(), f"Row {row_id}: empty body"
    assert all(ln == "" for ln in tail[2:]), f"Row {row_id}: body spans more than one line"
    return tail[1]


def _later_iteration_shipped() -> bool:
    return any(int(n) > THIS_ITER for n in LEDGER_LINE.findall(_text(ROADMAP)))


later_ship = pytest.mark.skipif(
    _later_iteration_shipped(),
    reason="a later iteration's ledger row exists; its own retirements may move these totals",
)


def _next_up() -> str:
    paras = [p for p in _text(ROADMAP).split("\n\n") if p.startswith("**Next up:**")]
    assert len(paras) == 1
    return paras[0]


# --- B1 -----------------------------------------------------------------------


@pytest.mark.parametrize("row_id", RETIRED)
def test_b1_retired_row_is_shipped_with_item_unchanged_and_pointer_notes(row_id: int) -> None:
    item, status, notes = _row(row_id)
    assert status == "shipped"
    assert item == ITEMS[row_id]
    assert notes == NOTES[row_id]


def test_b1_row_81_stub_carries_iteration_31_as_its_body_leads_with() -> None:
    first = re.search(r"Iteration \d+", _body(81))
    assert first is not None and first.group(0) == "Iteration 31"
    assert _row(81)[2].startswith(first.group(0) + ". ")


# --- B2 -----------------------------------------------------------------------


@later_ship
def test_b2_archive_holds_exactly_109_row_sections() -> None:
    ids = [rid for rid, _ in _sections()]
    assert len(ids) == 109
    assert len(set(ids)) == 109


def test_b2_archive_gains_the_four_rows_as_well_formed_sections() -> None:
    ids = [rid for rid, _ in _sections()]
    for row_id in RETIRED:
        assert ids.count(row_id) == 1
        _body(row_id)


def test_b2_archive_heading_ids_strictly_ascending() -> None:
    ids = [rid for rid, _ in _sections()]
    assert ids, "no sections parsed"
    assert all(a < b for a, b in zip(ids, ids[1:])), ids


def test_b2_archive_ends_in_exactly_one_newline() -> None:
    raw = ARCHIVE.read_bytes()
    assert raw.endswith(b"\n")
    assert not raw.endswith(b"\n\n")


# --- B3 -----------------------------------------------------------------------


@pytest.mark.parametrize("row_id", RETIRED)
def test_b3_archived_body_length_and_prefix(row_id: int) -> None:
    body = _body(row_id)
    assert len(body) == BODY_LENGTHS[row_id]
    assert body.startswith(BODY_PREFIXES[row_id])


@pytest.mark.parametrize("row_id", RETIRED)
def test_b3_archived_body_is_not_the_pointer_and_not_on_the_board(row_id: int) -> None:
    body = _body(row_id)
    assert POINTER not in body
    assert body not in _text(ROADMAP)


# --- B4 -----------------------------------------------------------------------


def test_b4_next_up_names_neither_64_nor_70() -> None:
    para = _next_up()
    assert "rows 64 and 70" not in para
    assert not re.search(r"\b(64|70)\b", para), re.findall(r".{20}\b(?:64|70)\b.{20}", para)


def test_b4_roadmap_integrity_exits_zero_with_zero_violations() -> None:
    proc = subprocess.run(
        [sys.executable, str(INTEGRITY)], cwd=ROOT, capture_output=True, text=True, check=False
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "0 violation(s)" in proc.stdout
    order = re.search(r"ship order names row\(s\): (\[.*\])", proc.stdout)
    assert order is not None, proc.stdout
    assert "'64'" not in order.group(1) and "'70'" not in order.group(1)


@later_ship
def test_b4_ship_order_is_exactly_the_specified_list() -> None:
    proc = subprocess.run(
        [sys.executable, str(INTEGRITY)], cwd=ROOT, capture_output=True, text=True, check=False
    )
    assert "ship order names row(s): ['89', '61', '62', '91', '80', '92']" in proc.stdout


# --- B5 -----------------------------------------------------------------------


def test_b5_board_row_186_is_shipped_with_short_iteration_464_notes() -> None:
    _item, status, notes = _row(186)
    assert status == "shipped"
    assert len(notes) <= 200
    assert notes.startswith("Iteration 464")


def test_b5_exactly_one_short_ledger_line_for_464_naming_row_186() -> None:
    lines = [ln for ln in _text(ROADMAP).split("\n") if ln.startswith("- iter 464 ")]
    assert len(lines) == 1, lines
    assert len(lines[0]) <= 120
    assert re.search(r"\brow 186\b", lines[0])


# --- B6 -----------------------------------------------------------------------


def test_b6_roadmap_within_the_100000_char_brake() -> None:
    assert len(_text(ROADMAP)) <= 100_000


@later_ship
def test_b6_pointer_sentence_occurs_exactly_109_times() -> None:
    assert _text(ROADMAP).count(POINTER) == 109


def test_b6_every_pointer_row_has_an_archive_section_and_vice_versa() -> None:
    pointer_ids = {
        rid
        for rid, lines in _board().items()
        if len(lines) == 1 and lines[0].endswith(" " + POINTER + " |")
    }
    archived = {rid for rid, _ in _sections()}
    assert pointer_ids == archived
