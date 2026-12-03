"""What changed between two register states.

WHY THIS EXISTS
The register is grown by a schedule rather than by hand, and until now no artifact
anywhere said what a pass changed. `README.md` already sells deterministic output
"so a report can be committed and diffed", while the register's own change history
was unreviewable -- and this loop has already paid for that once: a research pass
wrote a new record, a live-register assertion went red, and the iteration was spent
on the mystery instead of on the test.

WHY THE COMPARED FIELD SET IS CLOSED
Every field in `COMPARED_FIELDS` is a closed-vocabulary string, a bounded integer,
or a value DERIVED by `scoring`. That is the property that keeps this verb a change
report rather than a prose review: free text (`title`, `problem`, `symptom`,
`why_now`, `existing`, `build_hypothesis`, `tags`, `check`, and a citation's
`title`, `quote` and `date` text) is deliberately never compared, because a diff
that reports rewording buries the one change that matters.

WHY A CITATION'S LOCATOR IS COMPARED (`sources`)
A locator is the IDENTITY of a document, not prose. `confidence` and `citations`
show the RESULT of the evidence derivation; `sources` shows its INPUT -- the
distinct documents, normalised exactly as `confidence()` counts them
(`scoring.source_documents`). Without it, a pass could replace every source a record
rests on, keeping the class and the count, and this report would read as if nothing
happened. A respelling of the SAME document (`#fragment`, trailing `/`, case) or a
reordering of citations is still no change, because the keys are normalised and
sorted before they are compared.

WHY `severity`, `frequency` AND `tractability` ARE COMPARED SEPARATELY FROM `priority`
`priority` is a weighted sum (3/2/1), so it can MASK a change in its own inputs: a
record losing one `frequency` point and gaining two `tractability` points has an
identical priority. Reporting only the derived number would call that record
unchanged.

WHY THE DERIVED NUMBERS ARE CALLED, NEVER RE-DERIVED
`priority` and `confidence` come from `scoring.priority()` / `scoring.confidence()`.
Re-implementing either arithmetic here would let this report disagree with every
other view of the same record, and `confidence` in particular is the register's core
invariant: derived from the evidence ladder, never asserted.

Pure by contract: no file is read, no clock is consulted, nothing is written. The
caller loads both sides through `registry.load_all`, which is also the only
duplicate-id gate -- this module deliberately does not carry a second one.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from .models import Gap
from .render import document, json_document
from .scoring import CONFIDENCE_FLOOR_DEFAULT, confidence, priority, rank, source_documents
from .taxonomy import citable_statuses, terminal_statuses

if TYPE_CHECKING:  # annotation only: comparing two scan documents never runs a scan
    from .scan import Baseline

#: The compared fields, in the ONE order the report emits them. A single tuple
#: rather than a per-section decision, so the nested lines of every changed record
#: read in the same order and two runs cannot order them differently.
COMPARED_FIELDS: tuple[str, ...] = (
    "status",
    "layer",
    "gap_type",
    "severity",
    "frequency",
    "tractability",
    "priority",
    "confidence",
    "citations",
    "sources",
)


@dataclass(frozen=True, slots=True)
class RecordRef:
    """A record named in the Added or Removed section: its id and its title."""

    gap_id: str
    title: str


@dataclass(frozen=True, slots=True)
class FieldChange:
    """One compared field that differs, with both sides already formatted."""

    field: str
    old: str
    new: str


@dataclass(frozen=True, slots=True)
class RecordChange:
    """A record present on both sides with at least one differing compared field."""

    gap_id: str
    changes: tuple[FieldChange, ...]


@dataclass(frozen=True, slots=True)
class RegisterDiff:
    """The whole comparison, ready to render and inspectable by a test.

    Carries both domain SIZES, not just the differences. A moved, emptied or
    one-level-too-high OLD path otherwise reads as "every record was added", and a
    count is what lets a reader see that instead of inferring it.
    """

    old_count: int
    new_count: int
    added: tuple[RecordRef, ...]
    removed: tuple[RecordRef, ...]
    changed: tuple[RecordChange, ...]
    # Defaulted, so instances built by hand without a ranking still construct; the
    # `diff_registers` path always fills both from `prd_target`.
    old_top: str | None = None
    new_top: str | None = None


def prd_target(gaps: list[Gap]) -> str | None:
    """The id bare `radar prd` builds from: rank-1 citable record at the default floor.

    DERIVED through the same two steps the `prd` verb applies (citable statuses, then
    `scoring.rank` at `CONFIDENCE_FLOOR_DEFAULT`) rather than asserted, so `diff` and
    `prd` cannot name different records. `None` means bare `prd` would refuse: an
    empty side, every record terminal, or every record below the floor.
    """
    citable = citable_statuses()
    ranked = rank([gap for gap in gaps if gap.status in citable], CONFIDENCE_FLOOR_DEFAULT)
    return ranked[0][0].id if ranked else None


def record_facts(gap: Gap) -> dict[str, str]:
    """Every compared field of one record, formatted as it will be printed.

    Formatting happens HERE, before comparison, so a difference is exactly a string
    inequality and the value a reader sees is the value that was compared. The
    alternative -- compare raw, format later -- lets two values that print
    identically be reported as a change, which is the shape a reader cannot check.

    `citations` is the COUNT of a record's evidence, never its text: a dropped or
    added citation moves `confidence`, and that is the corruption worth seeing.
    `sources` is the sorted distinct document keys joined by `", "`, so a swapped
    evidence basis is visible even when the class and the count are unchanged.
    """
    return {
        "status": gap.status,
        "layer": gap.layer,
        "gap_type": gap.gap_type,
        "severity": str(gap.severity),
        "frequency": str(gap.frequency),
        "tractability": str(gap.tractability),
        # One decimal, matching every other view of a priority in this product.
        "priority": f"{priority(gap):.1f}",
        "confidence": str(confidence(gap)),
        "citations": str(len(gap.evidence)),
        "sources": ", ".join(source_documents(gap)),
    }


def _changes(old: Gap, new: Gap) -> tuple[FieldChange, ...]:
    """Differing compared fields of one record, in `COMPARED_FIELDS` order.

    Iterates the constant rather than the fact dict, so the emitted order is owned
    by one declaration instead of by a dict literal's layout.
    """
    old_facts, new_facts = record_facts(old), record_facts(new)
    return tuple(
        FieldChange(field, old_facts[field], new_facts[field])
        for field in COMPARED_FIELDS
        if old_facts[field] != new_facts[field]
    )


def diff_registers(old: list[Gap], new: list[Gap]) -> RegisterDiff:
    """Compare two loaded registers. Pure, and ordered by id on every axis.

    Ordering by id is what makes the report independent of the FILENAMES records
    happen to be stored under: `registry.load_all` walks a directory in filename
    order, so a renamed file changes the input order, and a report that inherited it
    would differ for two identical registers.
    """
    old_by_id = {gap.id: gap for gap in old}
    new_by_id = {gap.id: gap for gap in new}

    added = tuple(RecordRef(gap_id, new_by_id[gap_id].title)
                  for gap_id in sorted(new_by_id.keys() - old_by_id.keys()))
    removed = tuple(RecordRef(gap_id, old_by_id[gap_id].title)
                    for gap_id in sorted(old_by_id.keys() - new_by_id.keys()))

    changed: list[RecordChange] = []
    for gap_id in sorted(old_by_id.keys() & new_by_id.keys()):
        field_changes = _changes(old_by_id[gap_id], new_by_id[gap_id])
        if field_changes:
            changed.append(RecordChange(gap_id, field_changes))

    return RegisterDiff(
        old_count=len(old),
        new_count=len(new),
        added=added,
        removed=removed,
        changed=tuple(changed),
        old_top=prd_target(old),
        new_top=prd_target(new),
    )


def regression_verdict(diff: RegisterDiff) -> bool | None:
    """Did the NEW register state LOSE ground the OLD one had already recorded?

    THE ONE PREDICATE, so a consumer never has to invent its own.
    `docs/CONSUMER_CONTRACT.md` binds every consumer to gate "on non-regression (the
    diff did not reintroduce a known gap)", and until now this verb published a
    PAYLOAD and no verdict: every gate had to re-derive the rule by parsing our JSON,
    and none of those private predicates would have been the register's. This function
    is that rule, in one place, pure over a comparison that is already built -- so the
    markdown report, the `--json` object and the exit code cannot tell three stories
    about one pair of register states.

    THREE-VALUED FOR THE REASON `scan.gate_verdict` IS
    `None` says the OLD side held ZERO records, so there is no baseline to regress
    FROM. Measured before this shipped: an OLD path that is empty, moved, or one level
    too high loads 0 records with no error, every NEW record then reads as ADDED, and
    `removed` is empty -- so a gate keyed on it reads CLEAN precisely when it has lost
    its baseline. That is the fail-open direction, and the reassuring reading is the
    wrong one, so the caller is handed a third answer rather than a comfortable False.

    WHAT COUNTS AS A REGRESSION, AND WHAT DELIBERATELY DOES NOT
    Two shapes only: a record the OLD side carried is GONE (`removed`), or a record
    whose `status` moved OUT of the terminal set -- a gap that was called done and is
    open again. Everything else is honest work: a record ADDED is the register growing,
    and a FALLING `confidence` or `priority` is the evidence ladder being re-scored
    after a source was voided. Reporting either as a regression would red a build for
    telling the truth, which is the failure mode that teaches a loop to stop
    re-scoring.

    THE TERMINAL SET IS DERIVED, WHICH IS THE FAIL-CLOSED DIRECTION
    `taxonomy.terminal_statuses()` is called rather than a pair of literals being
    matched here, so a fifth status added to `STATUSES` later is NON-terminal by
    construction and a move out of `addressed` into it counts as a reintroduction.
    A hand-copied `{"addressed", "retired"}` would instead let the new status fall out
    of the predicate silently -- a gap reopened into a vocabulary this function had
    never heard of, reported as no regression at all.

    ONE-DIRECTIONAL BY CONSTRUCTION: `open -> addressed` has `old` outside the terminal
    set, so it cannot satisfy the test. Pure and repeatable -- no file is opened, no
    clock is read, and nothing on `diff` is mutated -- so two calls on one
    `RegisterDiff` answer identically, and a hand-built comparison answers with no
    register on disk at all.
    """
    if diff.old_count == 0:
        return None
    if diff.removed:
        return True
    # Bound ONCE outside the walk: `terminal_statuses()` filters `STATUSES` on every
    # call, and re-calling it per field would make this predicate's cost quadratic in
    # a changed-record count that grows with the register.
    terminal = terminal_statuses()
    return any(
        change.field == "status"
        and change.old in terminal
        and change.new not in terminal
        for record in diff.changed
        for change in record.changes
    )


def _section(heading: str, record_count: int, body: list[str]) -> list[str]:
    """One always-present section: a counted heading and a body that is never empty.

    `record_count` is passed rather than measured from `body` because the Changed
    section's body carries nested lines too, so its line count is not its record
    count. A section with nothing to report says `None.` instead of being omitted,
    so "nothing changed" stays distinguishable from "the tool did not look".
    """
    return [f"## {heading} ({record_count})", ""] + (body or ["None."]) + [""]


def _top_line(diff: RegisterDiff) -> str:
    """One line naming each side's PRD target, so a re-score that silently moves the
    record a build loop picks up is visible to the reviewer approving the change.

    The floor is rendered from the constant rather than spelled, so the sentence names
    the floor it APPLIED; a missing target renders as `none`, never as an omitted line.
    """
    old, new = diff.old_top or "none", diff.new_top or "none"
    head = f"Top gap at the default floor ({CONFIDENCE_FLOOR_DEFAULT}): "
    if diff.old_top == diff.new_top:
        return head + f"{new} (unchanged)."
    return head + f"{old} -> {new} (changed)."


def render_diff(diff: RegisterDiff) -> str:
    """The markdown change report. Deterministic, ending in exactly one newline.

    `priority` and `confidence` are emitted as two separate nested lines and never
    combined: a blended figure here would launder the one distinction the register
    exists to preserve, in the very document a reviewer reads to approve a change.
    """
    lines: list[str] = [
        "# Register diff",
        "",
        f"Old: {diff.old_count} record(s). New: {diff.new_count} record(s).",
        _top_line(diff),
        "",
    ]
    lines += _section(
        "Added", len(diff.added),
        [f"- {ref.gap_id}  {ref.title}" for ref in diff.added])
    lines += _section(
        "Removed", len(diff.removed),
        [f"- {ref.gap_id}  {ref.title}" for ref in diff.removed])

    changed_body: list[str] = []
    for record in diff.changed:
        changed_body.append(f"- {record.gap_id}")
        changed_body += [f"  - {change.field}: {change.old} -> {change.new}"
                         for change in record.changes]
    lines += _section("Changed", len(diff.changed), changed_body)

    return document(lines)


def _ref_json(ref: RecordRef) -> dict[str, str]:
    """One Added/Removed entry. Its id AND its title, matching the markdown line.

    The title is carried even though a gate keys on the id: a consumer reporting a
    reintroduced gap has to name it to a human, and the alternative -- a second
    `radar show` call per id, across a repo boundary -- is a second read of a
    register that may already have moved.
    """
    return {"gap_id": ref.gap_id, "title": ref.title}


def diff_json(diff: RegisterDiff) -> str:
    """The comparison as a stable object for a machine consumer (a CI gate).

    WHY THIS EXISTS SEPARATELY FROM `render_diff`
    `docs/CONSUMER_CONTRACT.md` binds a consumer to gate on non-regression -- "the
    diff did not reintroduce a known gap" -- and until now `render_diff` was this
    verb's only surface. A gate that regex-scrapes prose breaks the first time a
    heading is reworded, so half of a rule this product publishes across a repo
    boundary had no surface any test here could protect.

    PURE OVER THE DATACLASS, AND THAT IS THE POINT
    Nothing is re-read and nothing is re-derived: every value is already inside
    `RegisterDiff`, which took `priority` and `confidence` from `scoring`. A
    serializer that recomputed either would give this payload a second opinion about
    the register's core invariant, and it could then disagree with the markdown
    report emitted from the same comparison.

    WHY EVERY `old`/`new` IS A STRING
    `record_facts` formats before comparing, so the values a `FieldChange` carries
    ARE the compared strings. Parsing `"8.3"` back to a float here would re-derive a
    number this module deliberately does not own, and it would type one field
    differently from its eight siblings -- a consumer switching on `field` would then
    need a per-field type table. The payload reports what was compared.

    NO BLENDED SCORE, ASSERTED BY ABSENCE OF THE KEY
    `priority` and `confidence` appear as two distinct `field` entries, exactly as
    the markdown emits them, and no object at any depth carries a composite `score`.
    Laundering the two into one figure here would erase the one distinction the
    register exists to preserve, on the surface a gate reads automatically -- where
    no human sees it happen.
    """
    payload = {
        # Both domain SIZES first, for the reason `RegisterDiff` carries them: an
        # emptied or one-level-too-high OLD path otherwise reads as "every record
        # was added", and a gate keyed on `added` would fire on a path typo.
        "counts": {"old": diff.old_count, "new": diff.new_count},
        "added": [_ref_json(ref) for ref in diff.added],
        "removed": [_ref_json(ref) for ref in diff.removed],
        "changed": [
            {
                "gap_id": record.gap_id,
                # `COMPARED_FIELDS` order, inherited from `_changes` rather than
                # re-sorted here, so the payload and the markdown list one record's
                # fields in the same order and neither owns a second opinion.
                "changes": [
                    {"field": change.field, "old": change.old, "new": change.new}
                    for change in record.changes
                ],
            }
            for record in diff.changed
        ],
        # LAST, so every pre-existing key keeps its position; `changed` is derived
        # from the two ids, never stored, so it cannot contradict them.
        "ranking": {"old_top": diff.old_top, "new_top": diff.new_top,
                    "changed": diff.old_top != diff.new_top},
    }
    # One published tail for every `--json` surface: `render.json_document` owns the
    # indent, the INSERTION key order and the single trailing newline, so the key
    # sequence above is the published one and this verb cannot drift from
    # `scan --json` or `list --json` by carrying its own copy of the expression.
    return json_document(payload)


@dataclass(frozen=True)
class VerdictChange:
    """One gap whose verdict differs between two scan documents of one target."""

    gap_id: str
    old: str
    new: str


@dataclass(frozen=True)
class ScanDiff:
    """Verdict transitions between two `scan --json` documents of ONE target.

    WHY ONLY `verdict` IS COMPARED
    A report-only consumer records one scan verdict per iteration and needs the
    TRANSITIONS (NOT_APPLICABLE -> PRESENT, ABSENT -> MANUAL, ...). Confidence,
    priority, the floor and the locator lists all move for reasons that are not a
    change in the target, so comparing them would bury the one fact asked for.

    WHY NO FLOOR IS APPLIED
    Every finding on both sides is compared, `below_floor` ones included: a floor
    filter here would silently drop below-floor findings, which the register's core
    invariant forbids, and the floor changes no verdict anyway.
    """

    target_name: str
    old_path: str
    new_path: str
    old_count: int
    new_count: int
    changed: tuple[VerdictChange, ...]
    only_in_old: tuple[tuple[str, str], ...]
    only_in_new: tuple[tuple[str, str], ...]


def diff_scans(old: Baseline, new: Baseline) -> ScanDiff:
    """Compare two already-loaded scan documents. Pure: no file is read.

    The caller has refused a target mismatch and a repeated gap id on either side
    before calling, so each side's `verdicts` is a function of the gap id here.
    Every list is sorted by gap id in plain string order, so swapping the two
    sides swaps `old`/`new` and the two only-in lists and changes nothing else.
    """
    old_map, new_map = dict(old.verdicts), dict(new.verdicts)
    changed = tuple(VerdictChange(gap_id, old_map[gap_id], new_map[gap_id])
                    for gap_id in sorted(old_map.keys() & new_map.keys())
                    if old_map[gap_id] != new_map[gap_id])
    return ScanDiff(
        target_name=old.target_name, old_path=old.spelling, new_path=new.spelling,
        old_count=len(old.verdicts), new_count=len(new.verdicts), changed=changed,
        only_in_old=tuple((g, old_map[g]) for g in sorted(old_map.keys() - new_map.keys())),
        only_in_new=tuple((g, new_map[g]) for g in sorted(new_map.keys() - old_map.keys())))


def render_scan_diff(diff: ScanDiff) -> str:
    """The markdown verdict-transition report, ending in exactly one newline.

    Every section is always present (`_section`), so "no gap moved" reads as
    `Verdict changed (0)` / `None.` rather than as a report that did not look.
    """
    lines: list[str] = [
        f"# Scan diff: {diff.target_name}",
        "",
        f"Old: {diff.old_path} -- {diff.old_count} finding(s). "
        f"New: {diff.new_path} -- {diff.new_count} finding(s).",
        "",
    ]
    lines += _section("Verdict changed", len(diff.changed),
                      [f"- {c.gap_id}: {c.old} -> {c.new}" for c in diff.changed])
    lines += _section("Only in old", len(diff.only_in_old),
                      [f"- {g}: {v}" for g, v in diff.only_in_old])
    lines += _section("Only in new", len(diff.only_in_new),
                      [f"- {g}: {v}" for g, v in diff.only_in_new])
    return document(lines)


def scan_diff_json(diff: ScanDiff) -> str:
    """The same comparison as a stable object, read from the one `ScanDiff`.

    Same entries and order as `render_scan_diff`, so the two surfaces cannot
    disagree; no `score` key at any depth, for the reason `diff_json` gives.
    """
    return json_document({
        "target_name": diff.target_name,
        "old": {"path": diff.old_path, "findings": diff.old_count},
        "new": {"path": diff.new_path, "findings": diff.new_count},
        "changed": [{"gap_id": c.gap_id, "old": c.old, "new": c.new}
                    for c in diff.changed],
        "only_in_old": [{"gap_id": g, "verdict": v} for g, v in diff.only_in_old],
        "only_in_new": [{"gap_id": g, "verdict": v} for g, v in diff.only_in_new],
    })
