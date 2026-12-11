"""Iteration 464: four spent ``open`` roadmap rows (64, 70, 81, 144) retired.

Their defects are gone at HEAD, so the rows flip to ``shipped``, their Notes
move verbatim into ``docs/ROADMAP_NOTES_ARCHIVE.md`` through the iteration-368
pointer mechanism, and the ``**Next up:**`` ship order stops naming 64 and 70.
These pins read both files in-process so the paydown cannot silently regress:
a row re-opened, an archived body edited, or the pointer re-aimed at a spent
row would each fail here rather than misdirect the next stage that reads the
roadmap under its time cap.
"""

from __future__ import annotations

import pathlib
import re
import subprocess
import sys

import pytest

from _roadmap import rejoined_roadmap

ROOT = pathlib.Path(__file__).resolve().parent.parent
ROADMAP = ROOT / "PRODUCT.md"
ARCHIVE = ROOT / "docs" / "ROADMAP_NOTES_ARCHIVE.md"
INTEGRITY = ROOT / "tools" / "roadmap_integrity.py"
BOARD_END = "## Non-goals for this roadmap"
POINTER = "Notes archived verbatim in `docs/ROADMAP_NOTES_ARCHIVE.md`."
ROW_RE = re.compile(r"^\| (\d+) \| (.*) \| (shipped|open) \| (.*) \|$")
HEADING_RE = re.compile(r"^## Row (\d+)$")
RETIRED = (64, 70, 81, 144)
# Archived body length and opening text per retired row (behavior 3): pinned
# by shape rather than whole body so the archive stays the single copy.
BODIES = {
    64: (902, "Measured in iteration 31 from the foundry's `doctor`: "),
    70: (1808, "Measured in iter 65 with the foundry's OWN judges"),
    81: (643, "Split from #16 on RISK, not size."),
    144: (555, "Measured at HEAD `d15a7a8`: "),
}
# A FLOOR, not an equality: the exact count is pinned by the iter-368 modules, and a
# second exact pin here would only add one more node to retarget per future retirement.
MIN_SECTIONS = 109
MAX_CHARS = 100_000


def _roadmap() -> str:
    return ROADMAP.read_text(encoding="utf-8")


def _board() -> dict[int, tuple[str, str, str]]:
    """Map row id -> (item, status, notes) for well-formed board lines."""
    rows: dict[int, tuple[str, str, str]] = {}
    for line in _roadmap().split(BOARD_END, 1)[0].splitlines():
        match = ROW_RE.match(line)
        if match:
            rows[int(match.group(1))] = (match.group(2), match.group(3), match.group(4))
    return rows


def _sections() -> dict[int, list[str]]:
    """Map archive row id -> the lines between its heading and the next one."""
    sections: dict[int, list[str]] = {}
    current: list[str] | None = None
    for line in ARCHIVE.read_text(encoding="utf-8").split("\n"):
        match = HEADING_RE.match(line)
        if match:
            current = sections.setdefault(int(match.group(1)), [])
            continue
        if current is not None:
            current.append(line)
    return sections


def _body(row_id: int) -> str:
    lines = _sections()[row_id]
    assert lines[0] == "", f"row {row_id}: heading not followed by one empty line"
    return lines[1]


def _next_up() -> str:
    paragraphs = [p for p in _roadmap().split("\n\n") if p.startswith("**Next up:**")]
    assert len(paragraphs) == 1
    return paragraphs[0]


@pytest.mark.parametrize("row_id", RETIRED)
def test_b1_retired_rows_are_shipped_with_pointer_stub(row_id: int) -> None:
    _item, status, notes = _board()[row_id]
    assert status == "shipped"
    expected = f"Iteration 31. {POINTER}" if row_id == 81 else POINTER
    assert notes == expected


def test_b2_archive_gains_the_four_sections_in_ascending_order() -> None:
    raw = ARCHIVE.read_text(encoding="utf-8")
    assert raw.endswith("\n") and not raw.endswith("\n\n")
    ids = [int(m.group(1)) for m in map(HEADING_RE.match, raw.splitlines()) if m]
    assert len(ids) == len(set(ids)) >= MIN_SECTIONS
    assert ids == sorted(ids)
    assert set(RETIRED) <= set(ids)


@pytest.mark.parametrize("row_id", RETIRED)
def test_b2_each_retired_section_is_one_empty_line_then_one_body_line(row_id: int) -> None:
    lines = [ln for ln in _sections()[row_id] if ln != ""]
    assert len(lines) == 1
    assert _sections()[row_id][0] == ""


@pytest.mark.parametrize("row_id", RETIRED)
def test_b3_archived_body_has_pinned_length_and_opening(row_id: int) -> None:
    length, prefix = BODIES[row_id]
    body = _body(row_id)
    assert len(body) == length
    assert body.startswith(prefix)


def test_b4_next_up_names_neither_spent_row() -> None:
    paragraph = _next_up()
    assert "rows 64 and 70" not in paragraph
    assert re.search(r"\brows? (?:64|70)\b", paragraph) is None
    assert re.search(r"(?<![\d,.])(?:64|70)(?![\d,])", paragraph) is None


def test_b4_roadmap_integrity_is_clean_and_names_the_live_ship_order() -> None:
    result = subprocess.run(
        [sys.executable, str(INTEGRITY)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "0 violation(s)" in result.stdout
    assert "ship order names row(s): ['89', '61', '62', '91', '80', '92']" in result.stdout


def test_b5_board_row_186_and_one_ledger_line_record_the_retirement() -> None:
    _item, status, notes = _board()[186]
    assert status == "shipped"
    assert len(notes) <= 200
    assert notes.startswith("Iteration 464")
    # Rejoined, so a later split that moves this row into PRODUCT_ARCHIVE.md keeps it found.
    ledger = [ln for ln in rejoined_roadmap(ROADMAP).splitlines() if ln.startswith("- iter 464 ")]
    assert len(ledger) == 1
    assert len(ledger[0]) <= 120
    assert "row 186" in ledger[0]


def test_b6_roadmap_fits_its_brake_and_pointer_count_matches_archive() -> None:
    text = _roadmap()
    assert len(text) <= MAX_CHARS
    assert text.count(POINTER) == len(_sections()) >= MIN_SECTIONS
