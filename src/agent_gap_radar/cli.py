"""radar -- command line entry point.

Conventions (shared with sibling tools): errors go to stderr prefixed with
"Error: " and exit 2; stdout carries only the document, so output is pipeable.
"Pipeable" is the reason `EXIT_BROKEN_PIPE` exists: a reader that stops reading is
the consumer's own decision, not a defect in the register, so it gets a code of
its own and a silent stderr rather than this module's error vocabulary.

IMPORT INVARIANT: no verb pays for a module it does not use. Only `taxonomy`
(stdlib-only) and `__version__` are imported at module level; every other
`agent_gap_radar` module loads behind a seam taken after argparse has decided a
document will be produced. So `import agent_gap_radar.cli` leaves `pydantic`
absent from `sys.modules`, and the no-document paths -- the seven structural
refusals, `--version`, `--help` -- construct no pydantic model
class to emit one line and zero document bytes. Stated as an INVARIANT rather
than a speed target on purpose: an import graph is assertable offline and
deterministically, while a millisecond threshold would be flaky on this machine
and wrong on the next one.
"""

from __future__ import annotations

import argparse
import os
import pathlib
import sys
import textwrap
from typing import TYPE_CHECKING, Any, NamedTuple, NoReturn

from . import __version__
# `taxonomy` STAYS module-level, and it is the only sibling that does:
# `build_parser()`, `_unknown_layer()` and the `taxonomy` verb read it, it is
# stdlib-only, and measured against a bare interpreter it costs nothing. Every
# other sibling is deferred -- including pydantic-free `scoring`, which pulls
# `dataclasses` and therefore `inspect`, so deferring only the pydantic modules
# would have left half the cost on the no-document paths.
from .taxonomy import (GAP_TYPES, LAYERS, SOURCE_CLASSES, SOURCE_WEIGHTS,
                       STATUS_GLOSSES, STATUSES, citable_statuses,
                       terminal_statuses)

if TYPE_CHECKING:
    # Typing-only, exactly as `scoring.py` already does it: `models` IS the
    # pydantic schema, so importing it for annotations alone would defeat the
    # whole seam. `from __future__ import annotations` is in force above, so
    # every `Gap` annotation below stays a string at runtime and needs no
    # quoting -- the one exception is the `ListRow` assignment, which is an
    # expression rather than an annotation and quotes the name itself.
    from collections.abc import Sequence

    from .models import Gap
    from .registry import Problem
    from .scan import Baseline, ScanResult


def _status_list(statuses: tuple[str, ...]) -> str:
    """Render one side of the citation partition as backticked names.

    `(none)` for an empty side rather than an empty string: patching `STATUSES` can
    legitimately empty either side, and a bare `-- ` would leave trailing whitespace on a
    published line, which the byte-stability bar treats as output the renderer owns.
    """
    return ", ".join(f"`{s}`" for s in statuses) if statuses else "(none)"


#: The register copy a built wheel carries (`pyproject.toml` force-includes
#: `gaps/` here). It exists ONLY inside an installed wheel, never in the source
#: tree, so a checkout resolves exactly as it always has.
BUNDLED_REGISTER = pathlib.Path(__file__).parent / "_register"


class _Untyped(str):
    """The parser's `.` default, told apart by identity from a typed `.`."""


#: The register-location default every register verb's parser carries. It EQUALS
#: `"."`, so the published defaults are unchanged; only `_register_arg` asks
#: whether the caller typed it.
UNTYPED_DOT = _Untyped(".")

#: `prd --project`'s default, told apart the same way: it EQUALS the published
#: `agent-gap-radar`, so the defaults table and every plain `prd` byte are unchanged,
#: and only `prd --from-scan` asks whether the caller typed a name (it refuses one,
#: because the scan document's `target_name` is the project).
UNTYPED_PROJECT = _Untyped("agent-gap-radar")


def _register_arg(path_arg: str) -> str | pathlib.Path:
    """The register location a verb reads: the argument as given -- unless it was
    not typed, a bundled copy exists, `./gaps/` is not a directory and the current
    directory is not itself a register: none of its entries passes
    `registry.looks_like_record`, the loader's own casefolded record-name rule, so
    a `gap-1.json` or a near-miss `GAP-1.JSON` keeps the cwd local (read or refused).

    The bundle is probed FIRST so a source checkout (no bundle) never stats the
    cwd here at all. The cwd probes are guarded: an unanswerable probe (EACCES)
    falls back to the argument as given, so `_resolve` raises its own pinned
    `unreadable` refusal rather than a traceback escaping -- never a guess that
    would silently swap in the bundled records. `os.listdir` rather than
    `Path.glob`, because `glob` swallows a directory-level `OSError`. The
    `registry` import is local per the module's import invariant, and is reached
    only once a bundle exists.
    """
    if path_arg is not UNTYPED_DOT or not BUNDLED_REGISTER.is_dir():
        return path_arg
    try:
        if pathlib.Path("gaps").is_dir():
            return path_arg
        from .registry import looks_like_record
        if any(looks_like_record(n) for n in os.listdir(".")):
            return path_arg
    except OSError:
        return path_arg
    return BUNDLED_REGISTER


def _is_regular_file(spelling: str) -> bool:
    """Whether `diff`'s argument names a regular file (a scan document side).

    An unanswerable stat (`EACCES` on a parent) counts as "not a file", so the
    argument falls through to the register path, which owns that refusal today.
    """
    try:
        return pathlib.Path(spelling).is_file()
    except OSError:
        return False


def _diff_scan_documents(old: str, new: str, *, as_json: bool, exit_code: bool) -> int:
    """`radar diff OLD.json NEW.json`: report verdict transitions, or refuse.

    `--exit-code` is refused BEFORE either file is read: the regression rule for a
    target already has one spelling (`scan --exit-code --baseline`), and a second
    rule over the same two documents could disagree with it. Both sides are then
    read by `load_baseline` -- the one scan-document parser, so a document this
    verb accepts is exactly one `--baseline` accepts -- OLD first, and every check
    runs before a byte is written, so stdout stays empty on each refusal.
    """
    from .diff import diff_scans, render_scan_diff, scan_diff_json
    from .scan import BaselineError, load_baseline, render_globs

    if exit_code:
        return _fail("--exit-code gates a register pair only; for two scan "
                     "documents the regression gate is radar scan --exit-code "
                     "--baseline")
    sides: list[Baseline] = []
    for spelling in (old, new):
        try:
            side = load_baseline(spelling)
        except BaselineError as exc:
            return _fail(str(exc))
        # A repeated id has no single verdict to compare, and silently keeping one
        # copy would report a transition the document does not assert.
        if side.has_repeated_ids:
            return _fail(f"not a scan document: {spelling}")
        sides.append(side)
    old_side, new_side = sides
    if old_side.target_name != new_side.target_name:
        return _fail(f"scan target mismatch: {old_side.target_name} (old) vs "
                     f"{new_side.target_name} (new)")
    # Refused, not disclosed, exactly as `scan --baseline` refuses the same pair
    # through the same reader: a side that stopped reading the code a gap lives in
    # shows that gap's verdict as changed although no code moved. Both tuples are
    # the reader's sorted, deduplicated globs, so `!=` is the set compare.
    if old_side.exclude != new_side.exclude:
        return _fail(f"scan exclude mismatch: {render_globs(old_side.exclude)} "
                     f"(old) vs {render_globs(new_side.exclude)} (new); write "
                     "both scans with the same --exclude globs")
    comparison = diff_scans(old_side, new_side)
    sys.stdout.write(scan_diff_json(comparison) if as_json
                     else render_scan_diff(comparison))
    return EXIT_OK


def _resolve(path_arg: str | pathlib.Path) -> pathlib.Path:
    """Accept either a repo root (containing gaps/) or the gaps dir itself.

    Local import per the module's import invariant: this is only ever reached
    under a verb that has already committed to loading records.

    `Path.is_dir()` swallows only a fixed errno set (missing, not-a-directory, loop),
    so `EACCES` propagates: stat-ing `<arg>/gaps` needs search permission on `<arg>`
    itself. An unanswerable shape probe is REFUSED with the register's pinned
    unreadable message, never guessed. Guessing "no nested `gaps/`" would resolve to
    `<arg>`, whose OWN listing can succeed and yield zero records -- the silent
    zero-record answer this door exists to close -- so the guess is fail-open, not
    neutral. `registry.unreadable` is the single source of the sentence, and the
    refusal names the argument as typed, which is the directory that could not be read.
    """
    from .registry import gaps_dir, unreadable

    p = pathlib.Path(path_arg).expanduser()
    candidate = gaps_dir(p)
    try:
        nested = candidate.is_dir()
    except OSError as exc:
        raise unreadable(p) from exc
    return candidate if nested else p


#: Every exit code `main()` can return, each named so no call site spells an
#: integer. `docs/CONSUMER_CONTRACT.md` publishes exactly this set under
#: `## Exit codes`, and a test asserts the document's table EQUALS `EXIT_CODES` in
#: both directions -- so a fourth code cannot ship undocumented, and a row for a
#: code the CLI cannot produce cannot survive either.
#:
#: `1` was held unused by iteration 25 for exactly one purpose, and this is it:
#: `EXIT_GAPS_PRESENT` below. The reservation is now SPENT, not free.
EXIT_OK = 0
#: The verdict code of BOTH gate surfaces, deliberately ONE integer rather than a
#: code per verb: `scan --exit-code` reports that this target exhibits at least one
#: PRESENT gap whose EVIDENCE clears the confidence floor, and `diff --exit-code`
#: reports that the NEW register state lost a record or reopened a gap it had called
#: done. `docs/CONSUMER_CONTRACT.md` binds a consumer to gate on honesty AND on
#: non-regression, so the two halves of one published rule answer in one vocabulary:
#: a consumer running both writes `|| exit 1` once, and a fifth code would have made
#: the rule's second half look like a different KIND of answer.
#: OPT-IN on both, so no verb can return it unless a caller asked a verdict question
#: -- a code that appeared by default would turn every existing consumer red on the
#: day it shipped. Distinct from `EXIT_ERROR` because nothing went wrong: the tool
#: answered, and the answer is bad news about the target.
EXIT_GAPS_PRESENT = 1
EXIT_ERROR = 2
#: The shell's own 128+SIGPIPE, so `head`, `grep -q` and `less` see the code they
#: already expect from a pipeline they closed. Chosen over `1` for that reason
#: back when `1` was still being held; see above.
EXIT_BROKEN_PIPE = 141
#: Numeric order, which is the order the published table lists them in too.
EXIT_CODES: tuple[int, ...] = (EXIT_OK, EXIT_GAPS_PRESENT, EXIT_ERROR,
                               EXIT_BROKEN_PIPE)


def fail(msg: str) -> int:
    """Refuse in the vocabulary this repo publishes: one `Error: ` line, then code 2.

    PUBLIC since iteration 206, because the promise is REPO-wide and not CLI-wide. The
    quality bar and `docs/CONSUMER_CONTRACT.md` state one rule for any refusal here, and
    the `tools/` scripts are held to it too -- four of them answered a mistyped invocation
    in argparse's own `<prog>: error: ...` spelling instead. Exporting this name lets them
    reach the ONE construction site of the prefix rather than grow a second one; the
    message after the prefix stays each caller's own words.
    """
    sys.stderr.write(f"Error: {msg}\n")
    return EXIT_ERROR


#: The name this module's OWN refusals resolve at call time, kept deliberately rather than
#: rewritten to `fail`: a committed test replaces `cli._fail` with a recording wrapper to
#: prove a structural refusal routes through the single emitter, and that proof is live
#: only while the call sites look THIS name up -- renaming them would leave the patch a
#: silent no-op and the routing claim vacuous. One object under two names, never a copy.
_fail = fail


#: Marker appended to a row whose record sits below the confidence floor. A
#: SUFFIX, not a new column, so the leading `id / p= / c= / title` field order a
#: consumer already cuts on stays byte-stable.
BELOW_FLOOR_MARKER = "  [below-floor]"

#: One row of `radar list`: the scored record plus whether it is below the floor.
#: `Gap` is QUOTED because this line is a runtime ASSIGNMENT, not an annotation:
#: `from __future__ import annotations` defers every annotation in this file but
#: not this expression, so an unquoted name here would need `models` at import
#: time and re-create the module-level pydantic load the seam above removes.
#: The alias itself stays a module attribute -- a consumer that imports the name
#: keeps importing it -- only its parameter becomes a forward reference.
ListRow = tuple["Gap", float, int, bool]


def _list_rows(gaps: list[Gap], confidence_floor: int) -> list[ListRow]:
    """Every record, ranked rows first, then below-floor rows in id order.

    Deliberately ONE sequence rather than a ranked list plus a below-floor list.
    The register's single protected rule is that a below-floor record is
    displayed and never silently dropped, and handing a caller two collections is
    exactly how that drop gets re-created downstream: consuming only the first
    one looks like reading the ranking and is in fact hiding the research queue.
    Reuses `scoring.below_floor()`, so no second below-floor predicate exists.
    """
    from .scoring import below_floor, rank

    return ([(g, pri, conf, False) for g, pri, conf in rank(gaps, confidence_floor)]
            + [(g, pri, conf, True)
               for g, pri, conf in below_floor(gaps, confidence_floor)])


def _list_text(rows: list[ListRow]) -> str:
    """Line-oriented form: one line per record, below-floor rows flagged.

    Builds the row lines and hands them to the PUBLISHED `render.document()` rather
    than appending a newline per row. The per-row append was a THIRD private
    construction of the one-newline tail this product has already collapsed twice,
    and unlike the other two it was WRONG in the vacuous case: over zero rows it
    returned the empty string, so `list` was the single verb that could exit 0
    having written no bytes at all, against a guarantee `VISION.md` publishes for
    every renderer. Routing here does not DECIDE that question -- `document([])`
    decided it long ago -- it stops this call site from answering it privately.

    Byte-identical on any non-empty register: no row can equal "" (every row opens
    with a GAP-NNN id, which the schema requires), so `document`'s trailing-blank
    normalisation has nothing to strip, and joining on one newline plus a tail is
    the same string as appending one newline per row. The list is built fresh here
    because `document` pops from the sequence it is handed.
    """
    from .render import document

    return document([
        f"{gap.id}  p={pri:>4.1f}  c={conf}  {gap.title}"
        + (BELOW_FLOOR_MARKER if is_below else "")
        for gap, pri, conf, is_below in rows
    ])


def _needs(gap: Gap, is_below: bool, confidence_floor: int) -> list[str] | None:
    """The prescription for one record: what one further citation would have to be.

    `null` ABOVE the floor is a DECIDED answer, not an omission and not
    `promotion_options`' own reply. That function is total, so it answers an
    at-floor record with the weakest positive class -- every class already
    satisfies the floor, so the cheapest one wins -- and published verbatim that
    answer reads as "this record needs a secondary summary" about a record that
    needs nothing. `null` says the question does not apply. It is the same call
    `render._needs_cell` already makes in prose for the human table, where an
    unreachable floor says so rather than rendering an empty cell.

    The key is emitted for every record either way, so a consumer reads the
    biconditional `needs is null <=> not below_floor` off the payload instead of
    having to distinguish "absent" from "nothing needed" -- an absent key is the
    one shape a gate cannot assert on.

    A list rather than the tuple `promotion_options` returns. `json.dumps` would
    emit either as an array, so this is not a correctness fix; it makes the
    payload builder hold only JSON-native values, which is what lets the whole
    document be compared against `json.loads` of itself without a shape caveat.
    Order is untouched -- ladder order, strongest rung first -- because the
    cheapest option a reader should reach for first is the one printed first.
    """
    from .scoring import promotion_options

    return list(promotion_options(gap, confidence_floor)) if is_below else None


def _validate_json(records: int, problems: Sequence[Problem]) -> str:
    """`radar validate --json`: the verdict, the validated count, one object per problem.

    `valid` is derived from `problems` rather than passed in, so the document cannot
    claim a clean register while listing errors. The problems come from the SAME
    `registry.Problem` list the `Error:` line is rendered from, so the two dialects
    report one finding set. `file` is a basename or None, so the same register at two
    locations yields byte-identical documents.
    """
    from .render import json_document

    return json_document({
        "valid": not problems,
        "records": records,
        "errors": [{"kind": p.kind, "file": p.file, "loc": p.loc, "msg": p.msg}
                   for p in problems],
    })


def _list_json(rows: list[ListRow], confidence_floor: int,
               layer: str | tuple[str, ...] | None,
               match: str | None = None,
               near: NearListing | None = None) -> str:
    """A stable record list for a machine consumer.

    A flat array with a `below_floor` boolean, not two arrays: the text marker
    can be scraped, but a boolean can be ASSERTED by a consumer's gate, which is
    where the never-drop invariant stops being prose and becomes checkable.
    Carries `priority` and `confidence` as distinct fields and never a blended
    score, matching `scan_json` -- a composite would launder the one distinction
    the register exists to preserve.

    `strongest_source` and `needs` are appended LAST, and both are DERIVED by
    calling `scoring` rather than re-deriving anything here: this module holds no
    second copy of the ladder order or of `SOURCE_WEIGHTS`, so a published
    prescription cannot disagree with the score it is prescribing for. They close
    the same gap on the machine surface that the markdown report's below-floor
    table already closed for a human: the payload used to publish the RESULT of
    the confidence derivation (an integer) and nothing about the ladder rung
    behind it or the remedy, so `tools/promote.py` -- the one door the register is
    fed through -- could see that a record was weak and never what would clear it,
    and the only alternative was to scrape a markdown table or re-implement
    `confidence()` across a repo boundary.

    `strongest_source` is published for EVERY record and not just the tail,
    because "what is this record's confidence derived FROM" is exactly as
    answerable above the floor as below it, and it is the register's core
    invariant made readable rather than a below-floor annotation.

    `match` is echoed ONLY when `--match` was given, inserted after `layer`: an
    unconditional `"match": null` would move the bytes of every existing
    `list --json` document, and a consumer that never asked for a text filter has
    no domain narrowing to be told about.

    `layer` is an ARRAY only for a union of two or more distinct layers (already in
    `taxonomy.LAYERS` order, see `_layer_union`), so every single-layer and unfiltered
    document keeps the string-or-`null` bytes it has always published.

    `near` follows the `match` rule for the same reason: echoed (after `match`, or
    after `layer`), the elided count appended to `counts` and each record's
    `shared_words` appended last ONLY under `--near`, so every other document keeps
    its bytes. The ROWS are already the listed ones, in display order, so `counts`
    counts what the reader sees and `no_shared_word` counts what they do not.
    """
    from .render import json_document
    from .scoring import strongest_source

    shared = near.shared if near is not None else [None] * len(rows)
    payload = {
        "confidence_floor": confidence_floor,
        "layer": list(layer) if isinstance(layer, tuple) else layer,
        **({"match": match} if match is not None else {}),
        **({"near": near.text} if near is not None else {}),
        "counts": {
            "total": len(rows),
            "ranked": sum(1 for row in rows if not row[3]),
            "below_floor": sum(1 for row in rows if row[3]),
            **({"no_shared_word": near.elided} if near is not None else {}),
        },
        "records": [
            {
                "gap_id": gap.id,
                "title": gap.title,
                "layer": gap.layer,
                "gap_type": gap.gap_type,
                "status": gap.status,
                "priority": pri,
                "confidence": conf,
                "below_floor": is_below,
                "strongest_source": strongest_source(gap),
                "needs": _needs(gap, is_below, confidence_floor),
                **({"shared_words": words} if words is not None else {}),
            }
            for (gap, pri, conf, is_below), words in zip(rows, shared, strict=True)
        ],
    }
    return json_document(payload)


class NearListing(NamedTuple):
    """What `--near` adds to a listing: the pitch, each row's shared words, the elided.

    `shared` is parallel to the listed rows (alphabetical words per row), so the JSON
    renderer never recomputes an overlap and cannot disagree with the order the rows
    were sorted in.
    """

    text: str
    shared: list[list[str]]
    elided: int


#: The `--near` refusal. TEXT is not echoed: a pitch can be long, and the rule it
#: failed is what the caller needs to fix it.
_NEAR_NEEDS_A_WORD = ("--near needs TEXT with at least one word to match (3 or "
                      "more letters, digits or hyphens, starting with a letter, "
                      "and not a stop word such as 'the' or 'agent'); omit the "
                      "flag to ")
_NEAR_NO_WORDS = _NEAR_NEEDS_A_WORD + "list every record"
#: `prd --near`'s form of the same rule: one tokenizer, so one sentence, ending in
#: what omitting the flag does on THAT verb, as the `--match ""` refusals do.
_PRD_NEAR_NO_WORDS = _NEAR_NEEDS_A_WORD + "select from every record"


def _near_rows(rows: list[ListRow],
               pitch: set[str]) -> tuple[list[ListRow], list[list[str]]]:
    """The rows sharing a word with PITCH, most shared words first, ties in list order.

    A FILTER over `_list_rows`'s output rather than a new ranking: the plain order
    (ranked rows, then below-floor rows by id) is the tie-break via a stable sort, and
    the overlap never touches priority, confidence or the `below_floor` flag. A
    below-floor row is therefore kept, still flagged, and outranks an above-floor row
    that shares fewer words -- the pitch decides relevance, the ladder decides trust,
    and the display shows both rather than letting one hide the other.
    """
    from .lookalike import record_tokens

    hits = [(row, sorted(pitch & record_tokens(row[0]))) for row in rows]
    hits = sorted((hit for hit in hits if hit[1]), key=lambda hit: -len(hit[1]))
    return [row for row, _ in hits], [words for _, words in hits]


def _prd_near(ranked: list[tuple[Gap, float, int]],
              pitch: set[str]) -> list[ListRow]:
    """`prd --near`'s domain: the ranked rows `list --near` would order first.

    `ranked` is already the above-floor, citable, not-yet-finished selection, so
    the rows are handed to `_near_rows` flagged `below_floor=False` and the first
    survivor is the first row `list --near --json` shows that `prd` may hand off --
    one ordering, so the screen and the hand-off cannot disagree.
    """
    return _near_rows([(g, pri, conf, False) for g, pri, conf in ranked], pitch)[0]


def _list_near(rows: list[ListRow], args: argparse.Namespace) -> int:
    """`list --near TEXT`: the domain rows that resemble a builder's pitch.

    Refused only AFTER the register is read, so a broken or missing register is
    reported as itself and never masked by a pitch with no words. The elided rows are
    COUNTED on stderr, never silently dropped: a listing that only shows the hits
    would read as the whole register to someone who did not type the flag.
    """
    from .lookalike import text_tokens

    pitch = text_tokens(args.near)
    if not pitch:
        return _fail(_NEAR_NO_WORDS)
    listed, shared = _near_rows(rows, pitch)
    near = NearListing(args.near, shared, len(rows) - len(listed))
    sys.stdout.write(_list_json(listed, args.floor, args.layer, args.match, near)
                     if args.json else _list_text(listed))
    if near.elided:
        sys.stderr.write(f"Note: {near.elided} record(s) share no word with --near "
                         "and are not listed\n")
    return EXIT_OK


def _show_json(gap: Gap) -> str:
    """The full gap brief as a stable JSON object for a machine consumer.

    Mirrors `gap_brief`'s content — the full evidence ladder with per-citation
    `confidence_without` — so the two surfaces cannot disagree about one record.
    `confidence_without` uses `CONFIDENCE_FLOOR_DEFAULT` for the floor annotation,
    matching the markdown brief's derivation in `_without_line`.
    """
    from .render import json_document
    from .scoring import (CONFIDENCE_FLOOR_DEFAULT, confidence,
                          confidence_without, priority, strongest_source)

    payload = {
        "gap_id": gap.id,
        "title": gap.title,
        "layer": gap.layer,
        "gap_type": gap.gap_type,
        "status": gap.status,
        "priority": priority(gap),
        "confidence": confidence(gap),
        "below_floor": confidence(gap) < CONFIDENCE_FLOOR_DEFAULT,
        "strongest_source": strongest_source(gap),
        "problem": gap.problem,
        "symptom": gap.symptom,
        "why_now": gap.why_now,
        "existing": list(gap.existing) if gap.existing else [],
        "build_hypothesis": gap.build_hypothesis or None,
        "tags": list(gap.tags) if gap.tags else [],
        "evidence": [
            {
                "source_class": ev.source_class,
                "title": ev.title,
                "locator": ev.locator,
                "date": ev.date,
                "quote": ev.quote,
                "confidence_without": confidence_without(gap, ev.locator),
            }
            for ev in gap.evidence
        ],
        "check": _show_check(gap),
    }
    return json_document(payload)


def _show_check(gap: Gap) -> dict[str, Any] | None:
    """`show --json`'s `check`: what the register holds to find this gap in a target.

    Machine parity with the markdown brief's `## Detection` block, so a consumer
    scripting "which gaps can CI gate on" need not parse prose. `null` (not an
    omitted key) when the record has no check: GAP-010 is a real `none`, and a
    missing key would read as an older document. `detectability` is DERIVED by
    `models.detectability` -- the same value `prd`'s `sourceGap.check` carries --
    never read from the record, and `rules` comes from the brief's own slot
    traversal. Rationale, question and patterns stay out: this states WHAT is
    declared, not the check's prose or its signatures.
    """
    from .models import detectability
    from .render import declared_rule_kinds

    check = gap.check
    if check is None:
        return None
    return {
        "id": check.id,
        "detectability": detectability(check),
        "rules": [{"slot": slot, "kind": kind}
                  for slot, kind in declared_rule_kinds(check)],
    }


def _is_valid_name(name: str) -> bool:
    """Whether `scan --name` may report NAME as the target's identity.

    Non-empty, unpadded and printable, because the name is compared byte-for-byte
    against a committed baseline and echoed in the mismatch refusal: a padded or
    control-character name would fail that comparison in a line whose difference
    no reader can see. Interior spaces are fine -- they render.
    """
    return bool(name) and name == name.strip() and name.isprintable()


def _unknown_layer(layer: str) -> str:
    """The refusal for a `--layer` value outside the closed vocabulary.

    The accepted values are JOINED FROM `taxonomy.LAYERS`, so `cli.py` holds no
    second copy of a vocabulary that is meant to be debated in one place, and the
    message carries no COUNT of them -- a hand-maintained size of a machine-published
    vocabulary decays silently and then misleads with authority, which is the reason
    the contract's `radar taxonomy` cell already refuses to restate one.

    Naming every accepted value rather than just refusing is what makes a typo fixable
    without a second command, and it is affordable precisely because the vocabulary is
    CLOSED: an open label set could not be printed, which is the argument for closing
    it in the first place.
    """
    return (f"unknown layer '{layer}'; the layer vocabulary is closed: "
            + ", ".join(LAYERS))


def _select_layer(gaps: list[Gap],
                  layer: str | tuple[str, ...] | None) -> list[Gap]:
    """Narrow the record DOMAIN to one layer (or a union of them), or hand it back.

    Applied to the LOADED RECORDS, before `_list_rows`, and that ordering is the whole
    design of this filter rather than an implementation detail. `rank()`/`below_floor()`
    partitions whatever domain it is handed, so filtering upstream of it keeps ONE
    below-floor predicate in the product: a filtered listing cannot arrive at a
    different answer to "is this record below the floor" than the unfiltered one.
    Filtering rendered rows -- or a JSON payload after the fact -- would put an
    omission mechanism DOWNSTREAM of the single rule this register protects, which is
    exactly how a below-floor record gets dropped by a filter that never mentions the
    floor.

    Total by construction, which is what makes the per-layer documents a PARTITION of
    the register and not a sample of it: `models.Gap` validates `layer` against
    `taxonomy.LAYERS` at load, so every loaded record falls under exactly one layer and
    concatenating one document per layer reproduces the unfiltered line multiset.

    A tuple (only `list` accepts one, see `_layer_values`) is the UNION, kept here on
    the loaded records for the same reason: the union is ranked ONCE by the single
    `rank()`, so a consumer asking for several layers never has to merge per-layer
    rankings -- a second copy of the priority order across a repo boundary.
    """
    if layer is None:
        return gaps
    wanted = (layer,) if isinstance(layer, str) else layer
    return [gap for gap in gaps if gap.layer in wanted]


def _layer_values(values: list[str] | None) -> str | tuple[str, ...] | None:
    """Collapse the `append`-ed `--layer` values into what one verb selects on.

    Repeats of ONE value are that value, so `--layer X --layer X` is byte-identical
    to `--layer X` on every verb. Two or more DISTINCT values stay a tuple in argv
    order (unvalidated: the unknown-layer refusal names the first bad value in argv
    order at its usual site) -- and only `list` may reach that site with one. Every
    other verb is refused by `_dispatch` before anything is read, because `store`'s
    last-wins silently narrowed `report`/`prd`/`scan` to the last layer typed.
    """
    if values is None:
        return None
    distinct = tuple(dict.fromkeys(values))
    return distinct[0] if len(distinct) == 1 else distinct


def _layer_union(layers: tuple[str, ...]) -> tuple[str, ...]:
    """Reorder a validated union into `taxonomy.LAYERS` order.

    DERIVED from the vocabulary rather than argv, so the argv order of the flags
    cannot move a byte of the document: two consumers asking for the same set get
    one answer.
    """
    return tuple(name for name in LAYERS if name in layers)


def _match_fields(gap: Gap) -> list[str]:
    """The prose a builder's own words are searched in, in one named place.

    Titles alone miss most relevant records (on the live register `memory` hits 8
    titles but 24 records), so the search covers the fields a reader would scan:
    title, problem, symptom, why_now, existing, build_hypothesis and tags.
    Evidence quotes are deliberately excluded -- they are third-party text, and a
    record should not surface because a source it cites happens to use a word.
    """
    return [gap.title, gap.problem, gap.symptom, gap.why_now, *gap.existing,
            gap.build_hypothesis, *gap.tags]


def _select_match(gaps: list[Gap], match: str | None) -> list[Gap]:
    """Narrow the record DOMAIN to records whose prose contains `match`.

    A case-folded LITERAL substring, not a regex: user text never compiles, so
    there is no ReDoS surface and no escaping rule to document, and the answer is
    deterministic. No word-boundary semantics are promised (`eval` also hits
    `retrieval`). Applied upstream of `_list_rows` for the `_select_layer` reason:
    the below-floor partition stays the single rule, so a matching below-floor
    record is DISPLAYED with its marker, never dropped by the filter.
    """
    if match is None:
        return gaps
    needle = match.casefold()
    return [gap for gap in gaps
            if any(needle in field.casefold() for field in _match_fields(gap))]


def _select_gap(gaps: list[Gap], gap_id: str | None) -> list[Gap]:
    """Narrow the record DOMAIN to one named record, or hand it back untouched.

    The `_select_layer` ordering, for the `_select_layer` reason: applied to the LOADED
    RECORDS, UPSTREAM of `scan()`, so the narrowing is a smaller domain rather than a
    filter over answers. A domain of one is then indistinguishable from a register of
    one to everything downstream -- the checks, the floor rule, both renderers -- which
    is what makes the narrowed finding EQUAL to its unnarrowed twin by construction
    rather than by test: nothing that could differ ever sees the flag. Filtering
    `result.findings` after
    the scan, or the rendered lines after that, would put an omission mechanism
    DOWNSTREAM of the one rule this register protects, and that is exactly how a
    below-floor record gets dropped by a filter that never mentions the floor.

    Raising `RegistryError` for an unknown id rather than returning an empty list is
    the whole safety property: an empty domain scans cleanly, `records_applied` reads
    0, and a mistyped id would report a target as healthy. `registry.select_one` owns
    that refusal so its sentence has one construction site package-wide.
    """
    from .registry import select_one

    return gaps if gap_id is None else [select_one(gaps, gap_id)]


#: The four `scan --json` per-finding keys `scan --prd` carries under `finding`, in
#: published order. A PROJECTION of the object `scan._finding_json` builds, never a
#: second derivation: every value is the one the `--json` surface emits for the same
#: finding at the same floor, so the two surfaces cannot tell a build loop different
#: stories about one record. `gap_id` and `priority` are left out because
#: `sourceGap.id` and `sourceGap.priority` already publish them; `location_notes` is
#: left out because the one array a loop turns into file annotations must hold pure
#: `path:line` locators and nothing that has to be parsed first.
_FINDING_KEYS: tuple[str, ...] = ("verdict", "confidence", "below_floor", "locations")


def _prd_with_finding(prd: dict, finding: dict[str, object],
                      exclude: tuple[str, ...]) -> dict:
    """The `scan --prd` document: `radar prd`'s object plus the scan's own `finding`.

    APPENDED as a sixth top-level key AFTER `stories` and never nested in `sourceGap`,
    so every key `radar prd` publishes keeps its index and the first five keys of the
    two prd surfaces stay byte-comparable. Exists because `scan --prd` is the only
    surface that hands a TARGET's finding to a build loop, and until now its document
    was byte-identical to `radar prd --gap <id>`: the locators the scan had just found
    never reached the loop that was built to fix them.

    `exclude` -- the scan's sorted, deduplicated `--exclude` globs -- is appended as the
    finding's LAST key and only when non-empty, so a flagless scan's prd keeps its bytes.
    It is recorded because `scan --closes` re-applies it: a closure gate that forgot the
    exclusion would re-read the vendored copy the user excluded and pass on it.
    """
    projected: dict[str, object] = {key: finding[key] for key in _FINDING_KEYS}
    if exclude:
        projected["exclude"] = list(exclude)
    return {**prd, "finding": projected}


def _emit_prd_for_scan(result: ScanResult, floor: int, *, no_present: str) -> int:
    """Select from a scan's PRESENT findings and write its prd, or refuse. ONE walk.

    Shared by `scan --prd` and `prd --from-scan` so the two doors cannot disagree
    about which finding is built against, which findings were stepped past, or why:
    the second door rebuilds the `ScanResult` the first one scanned, and from there
    every byte -- the `Note:` lines, the refusals, the document -- comes from here.
    `no_present` is the only sentence the doors spell differently, because each one
    names the remedy for its own input.
    """
    from .prd import prd_for
    from .render import json_document
    from .scan import _finding_json, select_for_prd

    if not result.actionable:
        return _fail(no_present)
    selection = select_for_prd(result, floor, skip_terminal=True)
    if selection.selected is None and not selection.passed_over:
        # Every PRESENT finding is finished work. Naming `prd --gap`
        # here would send the caller to a door that refuses it too.
        listed = ", ".join(
            f"{f.gap.id} (status {f.gap.status})"
            for f in selection.terminal_skipped)
        return _fail(
            f"every PRESENT finding carries a terminal status: "
            f"{listed}; the work is already done, so no prd is "
            f"emitted.")
    # Announced, one line each, BEFORE the document or the refusal, in
    # the walk's own rank order: a build loop reading stdout is
    # unaffected, and a human reading stderr sees every finding the
    # selection stepped past and why, rather than a silent substitution.
    terminal_ids = {f.gap.id for f in selection.terminal_skipped}
    floor_ids = ({f.gap.id for f in selection.passed_over}
                 if selection.selected is not None else set())
    for finding in result.actionable:
        if finding.gap.id in terminal_ids:
            sys.stderr.write(
                f"Note: skipped {finding.gap.id} "
                f"(priority {finding.priority:.1f}, "
                f"status {finding.gap.status}) -- a terminal status; "
                f"the work is already done.\n")
        elif finding.gap.id in floor_ids:
            sys.stderr.write(
                f"Note: skipped {finding.gap.id} "
                f"(priority {finding.priority:.1f}, "
                f"confidence {finding.confidence}) -- below the "
                f"confidence floor {floor}.\n")
    if selection.selected is None:
        listed = ", ".join(
            f"{f.gap.id} (confidence {f.confidence})"
            for f in selection.passed_over)
        named = selection.passed_over[0].gap.id
        return _fail(
            f"no PRESENT finding clears the confidence floor "
            f"{floor}: {listed}. Strengthen the evidence, or name "
            f"it explicitly with 'radar prd --gap {named}'.")
    sys.stdout.write(json_document(
        _prd_with_finding(prd_for(selection.selected.gap,
                                  project=result.target_name),
                          _finding_json(selection.selected, floor),
                          result.exclude)))
    return EXIT_OK


#: The `prd` flags `--from-scan` refuses beside it, in the order they are checked,
#: each with the reason the refusal states. Every one would choose the record or shape
#: the document by a rule the committed scan did not apply, so the output would stop
#: being the `scan --prd` document of that scan.
_SELECTION_REASON = ("the scan document's PRESENT findings are the selection domain, "
                     "ranked by the register")
_FROM_SCAN_CONFLICTS: dict[str, str] = {
    "--gap": _SELECTION_REASON,
    "--layer": _SELECTION_REASON,
    "--match": _SELECTION_REASON,
    "--after": _SELECTION_REASON,
    "--project": "the scan document's target_name is the project",
    "--with-fixtures": "the prd is the one scan --prd emits, which inlines no fixtures",
    "--near": _SELECTION_REASON,
}


def _from_scan_conflict(args: argparse.Namespace) -> str | None:
    """The first flag in `_FROM_SCAN_CONFLICTS` this `prd --from-scan` argv also carries."""
    given = {"--gap": args.gap_id is not None, "--layer": args.layer is not None,
             "--match": args.match is not None, "--after": args.after is not None,
             "--project": args.project is not UNTYPED_PROJECT,
             "--with-fixtures": args.with_fixtures, "--near": args.near is not None}
    return next((flag for flag in _FROM_SCAN_CONFLICTS if given[flag]), None)


def _prd_from_scan(args: argparse.Namespace) -> int:
    """`radar prd [PATH] --from-scan DOC`: the `scan --prd` document of a committed scan.

    The document supplies ONLY the target's evidence -- each finding's `gap_id`,
    `verdict` and `locations`, plus `target_name` and the `exclude` globs -- read by
    `load_baseline`, the one scan-document parser. Everything the register owns is
    re-derived from the register: each finding is re-attached to its `Gap`, so its
    `confidence`, `below_floor`, `priority` and status come from the evidence ladder at
    the `--floor` in force. A forged `"confidence": 5` in the file therefore cannot lift
    a below-floor gap into the loop, and the floor the document was written under is
    never read. The rebuilt result then goes through `_emit_prd_for_scan`, the very
    walk `scan --prd` runs, so the stdout is that door's by construction.

    The target is never read: a CI job hands the loop the evidence it GATED on, not
    a second scan of a tree that may have moved since.
    """
    from .checks import CheckOutcome, Verdict
    from .registry import RegistryError, load_all
    from .scan import BaselineError, Finding, ScanResult, load_baseline

    conflict = _from_scan_conflict(args)
    if conflict is not None:
        return _fail(f"--from-scan cannot be combined with {conflict}: "
                     f"{_FROM_SCAN_CONFLICTS[conflict]}")
    spelling = args.from_scan
    # The document before the register, as `--after` reads its hand-off first: a bad
    # FILE is the caller's input, diagnosable without a healthy register.
    try:
        document = load_baseline(spelling)
    except BaselineError as exc:
        return _fail(str(exc))
    # `diff`'s refusal for the same input: a repeated id has no single verdict, and
    # keeping either copy would build against evidence the document does not assert.
    if document.has_repeated_ids:
        return _fail(f"not a scan document: {spelling}")
    try:
        verdicts = [Verdict(value) for _gap_id, value in document.verdicts]
    except ValueError:
        return _fail(f"not a scan document: {spelling}")
    try:
        records = {gap.id: gap for gap in load_all(_resolve(_register_arg(args.path)))}
    except RegistryError as exc:
        return _fail(str(exc))
    unknown = next((gap_id for gap_id, _value in document.verdicts
                    if gap_id not in records), None)
    if unknown is not None:
        return _fail(f"--from-scan {spelling}: the scan document has a finding for "
                     f"{unknown}, which the register does not hold; write the scan "
                     "and the prd with the same register")
    findings = [Finding(gap=records[gap_id],
                        outcome=CheckOutcome(verdict=verdict, locations=list(locators)))
                for (gap_id, _value), verdict, locators
                in zip(document.verdicts, verdicts, document.locations, strict=True)]
    result = ScanResult(target=pathlib.Path(document.target_name), findings=findings,
                        uncheckable=[], name_override=document.target_name,
                        exclude=document.exclude)
    return _emit_prd_for_scan(
        result, args.floor,
        no_present=f"--from-scan {spelling}: the scan document holds no PRESENT "
                   "finding to build against")


#: The flags `scan --closes` refuses beside it, in the order they are checked, each
#: with the reason the refusal states. Every one would ask `--closes` to answer a
#: second question with the same exit code: `--prd` and `--exit-code` carry their own
#: code vocabularies, `--gap` would name a record other than the prd's, and a baseline
#: verdict ("new since") is not a closure verdict ("gone, positively").
_CLOSES_CONFLICTS: dict[str, str] = {
    "--prd": "--closes reads a prd, it does not write one",
    "--exit-code": "--closes already sets the exit code from the prd's closure verdict",
    "--gap": "the prd's sourceGap.id names the record --closes scans",
    "--baseline": "--closes asks whether one gap is ABSENT, not what is new since a "
                  "baseline",
}


def _closes_conflict(args: argparse.Namespace) -> str | None:
    """The first flag in `_CLOSES_CONFLICTS` this `scan --closes` argv also carries."""
    given = {"--prd": args.prd, "--exit-code": args.exit_code,
             "--gap": args.gap_id is not None, "--baseline": args.baseline is not None}
    return next((flag for flag in _CLOSES_CONFLICTS if given[flag]), None)


def _closes_verdict(result: ScanResult, gap_id: str) -> str | None:
    """The verdict the scan reached for the prd's gap, or None when it reached none.

    None covers both ways a one-record domain can hold no finding: the record declares
    no check (it is in `uncheckable`), or `--layer`/`--match` narrowed it out.
    """
    return next((f.verdict.value for f in result.findings if f.gap.id == gap_id), None)


def _closes_refusal(result: ScanResult, gap_id: str, spelling: str) -> str | None:
    """Why this scan cannot answer `--closes`, or None when it can (PRESENT or ABSENT).

    THE reason the flag exists: `--gap --exit-code` exits 0 for NOT_APPLICABLE, so a
    loop that deleted or renamed the exhibiting code passed the same gate as one that
    mitigated the gap. ABSENT is the only verdict this product lets assert safety, so
    every verdict that is neither the gap nor its positively found mitigation is a
    refusal naming that verdict -- never a reassuring 0.
    """
    from .prd import CLOSURE_VERDICT

    verdict = _closes_verdict(result, gap_id)
    if verdict is None:
        why = ("the record declares no check" if any(
            gap.id == gap_id for gap in result.uncheckable)
            else "--layer or --match left it out of the scanned domain")
        return (f"--closes {spelling}: the scan reached no verdict for {gap_id} "
                f"({why}), so it cannot say whether the gap closed")
    if verdict in (CLOSURE_VERDICT, "PRESENT"):
        return None
    return (f"--closes {spelling}: {gap_id} scans {verdict}, not "
            f"{CLOSURE_VERDICT}, so this scan cannot certify the gap closed: only "
            "a positively found mitigation closes a gap, and a gap the scan does not "
            "see exhibited is not one it saw fixed")


def _citable_domain(gaps: list[Gap]) -> list[Gap]:
    """Narrow the record DOMAIN to the statuses a build loop may act on.

    The `_select_layer` ordering, for the `_select_layer` reason: applied to the LOADED
    RECORDS, UPSTREAM of `rank()`, so the narrowing is a smaller domain rather than a
    filter over answers and row 26's single `_partition()` pass stays the only
    below-floor predicate in the product.

    WHY a SELECTION verb may narrow at all, when the register's invariant is that a
    below-floor record is displayed and never silently dropped: that invariant binds the
    DISPLAY surfaces, and `prd` is not one. It already answers with exactly one record
    out of the whole register, and already excludes below-floor records from that
    choice. `list`, `report` and `show` keep showing every terminal record.

    Reads `citable_statuses()` at CALL TIME rather than binding the tuple once: the
    partition is derived from `STATUSES` minus `TERMINAL_STATUSES`, so a register that
    grows a fifth status -- or a test that patches either tuple -- must move this
    domain with it instead of consulting a snapshot taken at import.
    """
    citable = citable_statuses()
    return [gap for gap in gaps if gap.status in citable]


class PublishedErrorParser(argparse.ArgumentParser):
    """An `ArgumentParser` whose refusals speak the vocabulary this tool publishes.

    argparse answers a STRUCTURAL refusal -- a missing positional, an unknown verb, an
    unparseable flag value, an unrecognized option -- with `<prog>: error: <message>`
    and exit 2. That code is the one `docs/CONSUMER_CONTRACT.md` publishes as "stderr's
    last non-empty line begins `Error: `", so the default spelling makes the promise
    FALSE on the most common failure a consumer can produce: a mistyped invocation. A
    consumer implementing the published rule literally gets an empty match on that whole
    failure class, and its own error report then says nothing at all.

    Not a new rule. `build_parser()` below already argues it, refusing `choices=LAYERS`
    because argparse "would refuse a bad value with ITS vocabulary on stderr and exit 2
    -- a code this module reserves for a refusal it explains in its own published
    `Error: ` line", and routing that one check through `_fail` instead. The decision was
    applied to exactly one flag and to no structural refusal; this applies it to every
    door at once.

    Installed on the TOP-LEVEL parser only. `add_subparsers` defaults its `parser_class`
    to `type(self)`, so all eight verbs inherit the override with no per-verb edit and no
    second place to keep in sync -- and a verb added later inherits it by construction
    rather than by someone remembering. Abbreviation refusal (`__init__` below) rides the
    same inheritance: `add_subparsers` passes no kwargs, so a default set only on the
    top-level parser would leave every verb accepting prefixes.

    PUBLIC since iteration 206. The same argument holds for every door this repo owns, and
    the `tools/` scripts had four argparse parsers answering in argparse's spelling, so
    they import THIS class instead of each restating the rule -- one override, one emitter,
    seven scripts. Nothing about the class is CLI-specific: it names no verb and no `prog`.
    """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Refuse every strict prefix of a long flag; only exact spellings are published.

        argparse's default (`allow_abbrev=True`) makes every unambiguous prefix of every
        long flag a working alias -- `prd . --flo 3`, `scan . --exit`, `list . --lay` all
        parsed -- that `docs/CONSUMER_CONTRACT.md` never published. The hazard is not the
        alias itself but its REBINDING: iteration 120 added `scan --gap` next to `--gaps`,
        and `--gap` had been a legal abbreviation of `--gaps` until that day, so a consumer
        script spelling the prefix silently changed meaning. It survived only because the
        new meaning refused loudly; the next shared prefix may not. A loud refusal now
        beats a silent rebinding later.

        `setdefault` rather than a hard override, so a caller that spells
        `allow_abbrev=True` still gets it: this is the class's DEFAULT, not a rule it
        hides from its callers. Set here, in `__init__`, rather than on the top-level
        parser in `build_parser()`, because `add_subparsers` constructs each verb through
        `parser_class` with no kwargs -- a default set only at the top would leave every
        verb accepting prefixes, and the top level is the one door where it barely matters
        (`required=True` fires first there).
        """
        kwargs.setdefault("allow_abbrev", False)
        super().__init__(*args, **kwargs)

    def error(self, message: str) -> NoReturn:
        """Keep the usage block, then refuse through the one published error site.

        The usage block is printed and printed FIRST rather than dropped, which is why
        the contract promises the LAST non-empty line rather than a single line: usage is
        the only place a caller learns the arity it got wrong, and three committed tests
        read it off stderr for exactly these argv shapes. Ordering it above the message
        keeps `Error: ` last, so a consumer reads one deterministic line.

        Routed through `_fail` rather than writing its own prefixed line, so the prefix
        keeps exactly ONE construction site in this package and a later change to the
        error channel cannot reach half of it. `_fail` also supplies the code, so no
        integer is spelled here either. Raises because argparse's contract for `error()`
        is that it never returns to its caller.
        """
        self.print_usage(sys.stderr)
        raise SystemExit(_fail(message))


class WholeWordHelpFormatter(argparse.HelpFormatter):
    """Help formatter that wraps only on whitespace, never inside a hyphenated word.

    argparse's default wraps with `textwrap`'s `break_on_hyphens`, so at some terminal
    width "above-floor" prints as "above-" / "floor" and "--gap" can split from its
    sentence. The `--exit-code` help strings on `scan` and `diff` are a contract a CI
    author reads to learn every exit code; whitespace-normalising the output must give
    back the exact sentence at ANY `COLUMNS`, which only a whitespace-only wrap allows.
    """

    def _split_lines(self, text: str, width: int) -> list[str]:
        return textwrap.wrap(" ".join(text.split()), width, break_on_hyphens=False)


#: The namespace attribute `OneValueStore` records occurrences under. Not a valid
#: `dest` spelling for any published flag, so it can never collide with one.
OCCURRENCES = "_one_value_occurrences"


class OneValueStore(argparse._StoreAction):
    """argparse's `store`, plus a record of every value typed for the option.

    `store` keeps the LAST value and says nothing, so `scan T --floor 9 --floor 1`
    gated at floor 1 and `prd --gap A --gap B` handed off B. Storing is unchanged --
    dest, default, nargs and `--help` stay byte-identical -- and `_dispatch` refuses
    two distinct recorded values before anything is read. Recorded on the NAMESPACE,
    not the action, so one parser parsing twice cannot carry values across parses.
    Keyed by the action's first option string, so `--floor=9` and `--floor 9` are one
    option; positionals (`option_string is None`) cannot repeat and are not recorded.
    """

    # `ns`, not argparse's own parameter name, on purpose: that name annotated is a
    # mitigation token of CHK-070 (GAP-071), and an argparse signature mitigates
    # nothing, so the self-scan would read ABSENT where no guard exists. argparse
    # passes the argument positionally, so the name is free.
    def __call__(self, parser: argparse.ArgumentParser, ns: argparse.Namespace,
                 values: Any, option_string: str | None = None) -> None:
        super().__call__(parser, ns, values, option_string)
        if option_string is not None:
            occurrences = getattr(ns, OCCURRENCES, None)
            if occurrences is None:
                occurrences = {}
                setattr(ns, OCCURRENCES, occurrences)
            occurrences.setdefault(self.option_strings[0], []).append(values)


def _one_value_only(parser: argparse.ArgumentParser) -> None:
    """Make `OneValueStore` the default action of one verb's parser.

    Registered as the DEFAULT (`None`) and `store` action rather than spelled on each
    `add_argument`, so every single-valued option a ranking verb gains later is covered
    by construction rather than by someone remembering. Must run before the verb's
    first `add_argument`; argument groups share their parser's registry.
    """
    parser.register("action", None, OneValueStore)
    parser.register("action", "store", OneValueStore)


def _repeated_value(args: argparse.Namespace) -> str | None:
    """The refusal for the first option typed with two DISTINCT values, else `None`.

    Distinct values are compared after `type=` conversion (`--floor 03` is `--floor
    3`) and listed in first-seen argv order, so the message is derived from argv alone.
    """
    for option, values in getattr(args, OCCURRENCES, {}).items():
        distinct = list(dict.fromkeys(values))
        if len(distinct) > 1:
            return (f"{option} takes one value for radar {args.command} "
                    f"(got: {', '.join(str(value) for value in distinct)})")
    return None


def build_parser() -> argparse.ArgumentParser:
    parser = PublishedErrorParser(
        prog="radar",
        description="Evidence-first gap radar for AI agent infrastructure.")
    parser.add_argument("--version", action="version", version=__version__)
    # `required` makes the missing verb a STRUCTURAL refusal like the other six, so
    # bare `radar` reaches `PublishedErrorParser.error` (exit 2, usage above one
    # `Error: ` line on stderr, stdout empty) instead of printing help and exiting 0,
    # which `docs/CONSUMER_CONTRACT.md` defines as "the verb produced its document".
    sub = parser.add_subparsers(dest="command", required=True)

    for name, help_text in [
        ("validate", "Validate every gap record; exit 2 on any problem."),
        ("list", "One line per gap: id, priority, confidence, title."),
        ("report", "Full ranked radar report (markdown)."),
    ]:
        p = sub.add_parser(name, help=help_text)
        if name in ("list", "report"):
            _one_value_only(p)
        p.add_argument("path", nargs="?", default=UNTYPED_DOT)
        if name in ("list", "report"):
            p.add_argument("--floor", type=int, default=2,
                           help="confidence floor for the ranking (default 2)")
        if name == "list":
            p.add_argument("--json", action="store_true",
                           help="emit a stable record list for a machine "
                                "consumer")
        if name == "validate":
            p.add_argument("--json", action="store_true",
                           help="emit the verdict and one object per problem "
                                "for a machine consumer")
        # `append` on every verb so a repeat is SEEN rather than silently
        # last-wins; only `list` gives two distinct values a meaning (the union),
        # and `_dispatch` refuses them on the others.
        if name == "list":
            p.add_argument("--layer", action="append", default=None, metavar="L",
                           help="layer to narrow the listing to; one value "
                                "from the closed taxonomy that `radar "
                                "taxonomy` publishes; may be repeated to rank "
                                "the union of several layers in one listing")
        if name == "report":
            p.add_argument("--layer", action="append", default=None, metavar="L",
                           help="layer to narrow the listing to; one value "
                                "from the closed taxonomy that `radar "
                                "taxonomy` publishes")
        if name in ("list", "report"):
            p.add_argument("--match", default=None, metavar="TEXT",
                           help="keep only records whose title, problem, "
                                "symptom, why_now, existing, build_hypothesis "
                                "or tags contain TEXT (case-folded literal "
                                "substring, not a regex)")
        # Registered after `--match` so `EXPECTED_ARGUMENTS["list"]` is extended,
        # not reshuffled; `list` only, because only a LISTING has a display order to
        # give a pitch -- a report, a hand-off or a scan would need a new meaning.
        if name == "list":
            p.add_argument("--near", default=None, metavar="TEXT",
                           help="list only records whose title, problem or "
                                "symptom share a word with TEXT (a builder's "
                                "pitch), most shared words first; a display "
                                "order only, never a change to priority, "
                                "confidence or the floor")

    p_show = sub.add_parser("show", help="Full brief for one gap (markdown).")
    p_show.add_argument("gap_id")
    p_show.add_argument("path", nargs="?", default=UNTYPED_DOT)
    p_show.add_argument("--json", action="store_true",
                        help="emit the full gap brief as a stable object "
                             "for a machine consumer")

    p_prd = sub.add_parser("prd", help="Emit a build-loop prd.json for one gap.")
    _one_value_only(p_prd)
    p_prd.add_argument("path", nargs="?", default=UNTYPED_DOT)
    p_prd.add_argument("--gap", dest="gap_id", default=None,
                       help="gap id (default: the top-ranked gap)")
    # The floor the top-ranked selection applies, adjustable here since iteration 294
    # for the reason `scan --floor` gives below: a consumer that raised the floor on the
    # scan side to demand stronger evidence could not ask the register side of the same
    # build loop for the same standard. `2` is the same LITERAL `list` / `report` /
    # `scan` carry (the import invariant keeps `scoring` out of `build_parser()`), and
    # there is no range check, for the same reason. Not consulted when `--gap` names
    # the record: that flag stays the explicit escape hatch.
    p_prd.add_argument("--floor", type=int, default=2,
                       help="confidence floor for the top-ranked selection (default 2)")
    p_prd.add_argument("--project", default=UNTYPED_PROJECT)
    # Registered LAST so the argument order `tests/test_iter111_behavior.py`'s
    # `EXPECTED_ARGUMENTS["prd"]` reads is extended rather than reshuffled, and OPT-IN so
    # the pointer iteration 23 measured stays the default: a PRD enters a build loop's
    # prompt on every iteration, and this register's own GAP-005 cites a growing
    # required-reading file killing a loop on a step cap. Deliberately NOT added to
    # `scan --prd`: that surface is byte-compared against this one by
    # `tests/test_iter221_behavior.py`, and a flag on only one of them is what keeps the
    # two emitters one emitter.
    p_prd.add_argument("--with-fixtures", action="store_true",
                       help="inline the reproduction sample's file CONTENTS, not just "
                            "a pointer to the record that holds them")
    # Registered after `--with-fixtures` so `EXPECTED_ARGUMENTS["prd"]` is extended,
    # not reshuffled. The SAME selectors `list` narrows with, applied to the loaded
    # records upstream of the citable filter and `rank()`, so the floor rule stays
    # the one partition and a narrowed top is the first ranked row `list` shows.
    p_prd.add_argument("--layer", action="append", default=None, metavar="L",
                       help="select the top-ranked gap within one layer of the "
                            "closed taxonomy (not with --gap)")
    p_prd.add_argument("--match", default=None, metavar="TEXT",
                       help="select the top-ranked gap among records whose prose "
                            "contains TEXT, as `list --match` (not with --gap)")
    # Registered after `--match` so `EXPECTED_ARGUMENTS["prd"]` is extended, not
    # reshuffled. The INPUT side of the hand-off: `docs/CONSUMER_CONTRACT.md` says the
    # consuming loop writes `passes` back into this verb's document, and until this
    # flag nothing read it, so a finished loop was handed the same gap again. It
    # changes SELECTION only -- closure stays an evidence act on the record.
    # `append`, not `store`: after two finished hand-offs the register still says
    # `open` for both, so a `store` flag silently kept only the LAST file and handed
    # the loop the gap it finished before that. `append` keeps `nargs`/`default`.
    p_prd.add_argument("--after", action="append", default=None, metavar="FILE",
                       help="a prd.json the build loop finished (every story "
                            "passes): skip its source gap and select the next; "
                            "repeat for every finished hand-off (not with --gap)")
    # Registered LAST so every row of `EXPECTED_ARGUMENTS["prd"]` keeps its index. The
    # bridge from a COMMITTED scan to the loop: the document the gate already gated on
    # supplies the target's evidence (verdicts, locators, name, exclusions), so the
    # hand-off needs no second scan that might read a tree that has since moved on.
    # `None` default, so it earns no `## Defaults` row.
    p_prd.add_argument("--from-scan", default=None, metavar="DOC",
                       help="a committed scan --json document: emit the prd "
                            "scan --prd emits for that scan, without scanning; "
                            "confidence and the floor come from the register "
                            "(not with --gap, --layer, --match, --after, "
                            "--project, --with-fixtures or --near)")
    # Registered LAST so every row of `EXPECTED_ARGUMENTS["prd"]` keeps its index. The
    # hand-off side of `list --near`: a builder who screened the register with a pitch
    # is handed the record that screen ranked first, not the global top. Same
    # tokenizer and ordering as `list --near` (`_near_rows`), applied to the ranked,
    # citable domain, so a below-floor record is never handed off and a pitch that
    # matches nothing above the floor is refused rather than silently ignored.
    p_prd.add_argument("--near", default=None, metavar="TEXT",
                       help="select the gap nearest the pitch TEXT, as "
                            "`list --near` ranks it, above the floor (not with "
                            "--gap or --from-scan)")

    p_scan = sub.add_parser(
        "scan", help="Apply the register's checks to a target repo or service.",
        formatter_class=WholeWordHelpFormatter)
    _one_value_only(p_scan)
    p_scan.add_argument("target", help="path to the repository/service to inspect")
    p_scan.add_argument("--gaps", default=UNTYPED_DOT,
                        help="register location (default: current dir)")
    p_scan.add_argument("--layer", action="append", default=None, metavar="L",
                        help="layer to narrow the scanned register to; one "
                             "value from the closed taxonomy that `radar "
                             "taxonomy` publishes")
    # `--gap` (a record SELECTION) next to `--gaps` (the register LOCATION) is a
    # one-character difference, and until iteration 120 `--gap` was a legal
    # ABBREVIATION of `--gaps`: `radar scan . --gap ./` returned a full-register
    # document with exit 0. Adding the option string takes that spelling over --
    # argparse matches an exact option string before it tries any prefix -- so the
    # rebinding is total and, because an unknown id is refused with exit 2 and an
    # empty stdout, LOUD. A caller who meant the location gets a refusal naming what
    # it read as an id, never a silently different document. `--ga` becomes ambiguous
    # and argparse says so, which is the same loudness one letter earlier.
    #
    # `dest="gap_id"` and the flag name are both taken verbatim from `radar prd
    # --gap`, which has published this selection since iteration 88: one name for one
    # concept across the CLI, so a consumer that learned it on `prd` does not have to
    # learn a second spelling here. "gap id" leads the help text because argparse
    # wraps on whitespace.
    p_scan.add_argument("--gap", dest="gap_id", default=None,
                        help="gap id to narrow the scanned register to; the "
                             "checks of that ONE record are applied, and an "
                             "unknown id is refused")
    # Composes with `--gap` and `--layer` as an AND rather than being refused beside
    # `--gap` (as `prd` refuses it): scan's `--layer` already composes with `--gap`, and
    # one verb should not hold two composition rules for its domain filters.
    p_scan.add_argument("--match", default=None, metavar="TEXT",
                        help="narrow the scanned register to records whose prose "
                             "contains TEXT, as `list --match` (case-folded "
                             "literal substring)")
    p_scan.add_argument("--json", action="store_true",
                        help="emit a stable object for a machine consumer")
    # The floor the three verdict surfaces below APPLY. Until iteration 255 it was
    # hard-coded at all three sites while `list` / `report` took a `--floor` that only
    # changes what is DISPLAYED -- so the threshold was adjustable exactly where it was
    # free and fixed on the surfaces that decide a consumer's CI verdict and what gets
    # built, neither of which has the escape hatch `prd --gap` gives the register side.
    # A target whose only PRESENT gap sat at confidence 1 therefore got a GREEN gate
    # with no way to ask for a stricter one.
    #
    # `2` is a LITERAL, mirroring the `list` / `report` flag above rather than reading
    # `CONFIDENCE_FLOOR_DEFAULT`, because this module's IMPORT INVARIANT (module
    # docstring) keeps `scoring` out of `build_parser()` -- which runs on every refusal,
    # `--help` and `--version` path. The two are not asserted equal by a reader: a drift
    # shows up as `scan T` and `scan T --floor 2` producing different bytes.
    #
    # No range or validity check HERE, deliberately: `list --floor` has none, an
    # unclearable floor is a legitimate question ("is anything here evidenced that
    # well?"), and a second refusal dialect for one concept is what makes a CLI
    # unlearnable. The one exception lives in `_dispatch`: beside `--exit-code` a floor
    # above the ladder's ceiling is refused, because there it is a gate that can never
    # fail rather than a question. "confidence
    # floor" leads the help text for the reason the group below says: argparse wraps on
    # whitespace, so the phrase the docs promise must survive a narrow terminal.
    p_scan.add_argument("--floor", type=int, default=2,
                        help="confidence floor the verdict surfaces apply: "
                             "--json's below_floor flags, --exit-code's verdict, "
                             "--prd's selection (default 2)")
    # `--prd` and `--exit-code` are MUTUALLY EXCLUSIVE, and argparse enforces it
    # rather than a branch silently preferring one. Both are floor-gated verdict
    # surfaces with CONTRADICTORY code vocabularies: `--prd` already answers "a
    # finding cleared the floor" with 0 (it built against it) and "none did" with
    # 2, while `--exit-code` answers the first with 1. Accepting the pair would
    # make one of them lose without saying so, and the losing direction is
    # fail-open -- a gate would read 0 over a target with above-floor gaps.
    # Refusing the pair costs a consumer nothing that works today: the pair is
    # not accepted at HEAD either, because the flag did not exist.
    verdict_surface = p_scan.add_mutually_exclusive_group()
    # "confidence floor" LEADS this help text deliberately. argparse wraps
    # help on whitespace, and a phrase the docs promise a reader will find
    # is broken by a line split; leading it survives any width above ~33
    # columns instead of only the default 80.
    verdict_surface.add_argument("--prd", action="store_true",
                                 help="confidence floor gated: emit a prd.json "
                                      "for the worst PRESENT finding that clears "
                                      "the floor, instead of the report")
    verdict_surface.add_argument("--exit-code", action="store_true",
                                 help="confidence floor gated: exit 1 when this "
                                      "target has an above-floor PRESENT gap, 0 "
                                      "when it has none, 2 when the scan has no "
                                      "verdict to report -- zero records applied, "
                                      "a --gap record with no automated verdict, "
                                      "or an above-floor UNKNOWN finding -- with "
                                      "an empty stdout; same document whenever it "
                                      "exits 0 or 1")
    # OUTSIDE the group above, and registered LAST so the argument order
    # `tests/test_iter111_behavior.py` reads is extended rather than reshuffled. Not a
    # member of the group because it is not a verdict surface of its own: it MODIFIES
    # `--exit-code`'s verdict and carries no code vocabulary for `--prd` to contradict.
    # It is nonetheless meaningless without `--exit-code`, and argparse cannot express
    # "this flag requires that one", so `_dispatch` refuses the lone flag in the
    # published `Error: ` vocabulary rather than accepting it as a silent no-op -- a
    # consumer who typed the flag asked a question, and a document that ignored it
    # would answer a different one. `metavar` is spelled so `--help` and the contract's
    # surface row carry one token; `default=None` keeps it out of the `## Defaults`
    # table, exactly like `--gap`. "prior scan --json" leads the help text because
    # argparse wraps on whitespace and the artifact's name must survive a narrow
    # terminal.
    p_scan.add_argument("--baseline", default=None, metavar="BASELINE",
                        help="prior scan --json document to gate against: with "
                             "--exit-code, exit 1 only for an above-floor PRESENT "
                             "gap that document did not list as PRESENT; same "
                             "document plus one Baseline: line")
    # Registered AFTER `--baseline`, outside the verdict group, for the reason that
    # flag is: argument-order pins are extended rather than reshuffled, and it is not
    # a verdict surface. It RENAMES the target (heading, `--json`'s `target_name`,
    # `--prd`'s `project`, the name `--baseline` compares) so a baseline written in
    # one checkout gates another whose directory the CI runner named; it never
    # waives the mismatch check. `default=None` keeps it out of `## Defaults`.
    p_scan.add_argument("--name", default=None, metavar="NAME",
                        help="name to report for the target instead of its "
                             "directory name: the heading, --json's target_name, "
                             "--prd's project, and the name --baseline compares")
    # Registered LAST, after `--name`, so argument-order pins are extended rather
    # than reshuffled. Repeatable; `default=None` keeps it out of `## Defaults` and
    # keeps a flagless scan's documents byte-identical.
    p_scan.add_argument("--exclude", action="append", default=None, metavar="GLOB",
                        help="target-relative glob of files no check reads "
                             "(repeatable); the document names the globs")
    # Registered LAST, after `--exclude`, so argument-order pins are extended rather
    # than reshuffled, and OUTSIDE the verdict group even though it is a verdict
    # surface: its conflicts (`--prd`, `--exit-code`, `--gap`, `--baseline`) are four,
    # two of them outside that group, and `_dispatch` refuses all four in ONE published
    # sentence shape rather than splitting them between argparse's wording and ours.
    # `default=None` keeps it out of `## Defaults`. "prd document" leads the help text
    # because argparse wraps on whitespace and the artifact's name must survive.
    p_scan.add_argument("--closes", default=None, metavar="FILE",
                        help="prd document a build loop worked from: scan only its "
                             "source gap and exit 0 only when that gap is ABSENT, 1 "
                             "while it is still PRESENT, 2 for any other verdict "
                             "(not with --prd, --exit-code, --gap or --baseline)")

    p_diff = sub.add_parser(
        "diff", help="Report what changed between two register states, or between "
                     "two scan --json documents of one target.",
        formatter_class=WholeWordHelpFormatter)
    # Two REQUIRED positionals. Deliberately unlike `list`/`show`/`report`, whose
    # `nargs="?" default="."` lets a consumer copying a documented invocation read
    # whichever register sits in its own working directory -- a silent wrong answer,
    # not an error. A diff with a defaulted side is that shape twice, and it would
    # compare a register against itself and report "nothing changed".
    # Either both sides are register states or both are `scan --json` files; the
    # KIND is read off the filesystem (two regular files = two scan documents), so
    # no flag can disagree with the paths it names.
    p_diff.add_argument("old", help="register state, or a scan --json file, to "
                                    "compare FROM")
    p_diff.add_argument("new", help="register state, or a scan --json file, to "
                                    "compare TO")
    # Same help wording as `scan --json` deliberately: one machine surface should not
    # read as a different KIND of thing on a neighbouring verb. Not mutually exclusive
    # with anything: `--exit-code` below COMPOSES with it, because the verdict is about
    # the comparison and `--json` only chooses how that comparison is spelled.
    p_diff.add_argument("--json", action="store_true",
                        help="emit a stable object for a machine consumer")
    # NOT in a mutually exclusive group, unlike `scan`'s pair. That group exists there
    # because `--prd` and `--exit-code` are two verdict surfaces with CONTRADICTORY
    # code vocabularies; `diff` has no `--prd`, so there is no rival vocabulary for
    # this flag to lose to silently. OPT-IN for the reason `scan`'s is: the flagless
    # invocation must keep exiting 0 whatever it finds, or every consumer reading this
    # verb today goes red on the day the flag ships.
    p_diff.add_argument("--exit-code", action="store_true",
                        help="exit 1 when the new state lost a record or reopened "
                             "a gap, 0 when neither, 2 when the old side is an "
                             "empty baseline, with an empty stdout; same document "
                             "whenever it exits 0 or 1; register pair only: two scan "
                             "--json documents exit 2, and their regression gate is "
                             "scan --exit-code --baseline")

    p_tax = sub.add_parser("taxonomy", help="Print the fixed vocabularies.")
    # Same help wording as `scan --json` and `diff --json`, for the reason `diff` gives:
    # one machine surface must not read as a different KIND of thing on a neighbouring
    # verb. The only verb with no machine form until this flag: the closed vocabularies
    # reached humans as markdown and reached `list --layer nope` as an error line, so
    # the one document an out-of-process record writer reads before producing a record
    # (`research/CANDIDATE_CONTRACT.md`) hand-copied all four sets with no oracle.
    p_tax.add_argument("--json", action="store_true",
                       help="emit a stable object for a machine consumer")
    return parser


def _silence_stdout() -> None:
    """Point the process's stdout descriptor at the null device. Never raises.

    A broken pipe is answered by an exit code, but the undelivered bytes are still
    sitting in `sys.stdout`'s buffer, and CPython flushes `sys.stdout` during
    interpreter shutdown -- past every handler in this module. That second flush is
    what makes an unguarded run print `Exception ignored on flushing sys.stdout`
    and exit 120: the code below has already returned by then and cannot answer for
    it. So the fix has to happen at the FILE DESCRIPTOR the buffer will be flushed
    to, not at the exception, which is why this redirects rather than closes.

    Silent on failure on purpose, in both directions. An in-process consumer or a
    test double may have replaced `sys.stdout` with an object that has no real
    descriptor -- there is then no shutdown flush that can re-raise, so the absence
    is benign rather than something to report. And a guard that raises while
    handling a broken pipe would replace a quiet 141 with a traceback, which is the
    exact failure it exists to remove.
    """
    try:
        fd = sys.stdout.fileno()
    except (AttributeError, ValueError, OSError):
        # `io.UnsupportedOperation` (a StringIO double) subclasses both ValueError
        # and OSError, so it is covered without importing `io` for the name alone.
        return
    if not isinstance(fd, int):
        # A test double is under no obligation to return an int here, and a
        # `TypeError` out of `dup2` would escape the caller's `except
        # BrokenPipeError` and replace a quiet 141 with a traceback -- the exact
        # failure this guard exists to remove. No descriptor, nothing to redirect.
        return
    try:
        with open(os.devnull, "wb") as null:
            # dup2 duplicates onto `fd`, so `fd` outlives this block pointing at the
            # null device; closing `null` closes only the source descriptor.
            os.dup2(null.fileno(), fd)
    except OSError:
        return


def _force_stream_encoding() -> None:
    """Pin both output streams to the encoding named below. Never raises.

    The literal is spelled exactly once, on the single line at the bottom of
    this function, so the process's published encoding is one decision and the
    ambient locale is not a second one.

    Byte-stability is the reason. A record's core artifact is a VERBATIM quote
    lifted from a source, so a document routinely carries curly quotation
    marks, dashes and non-Latin script, while Python takes the text layer's
    encoding for `sys.stdout` from the environment. On a machine whose stdout
    layer is narrower than the document -- an ASCII locale, a `PYTHONIOENCODING`
    a consumer set for some other tool -- the write raised `UnicodeEncodeError`
    part-way through: exit 1 (no member of `EXIT_CODES`), ZERO document bytes,
    and a traceback on the stream this module promises carries only `Error: `
    lines, whose own last line contains that substring. So the published
    document was a property of the READER's locale rather than of this tool,
    and the loudest failure was reserved for the records that quote hardest.
    Pinning happens here, at the `main` boundary, rather than at the nine write
    sites, for the same reason the broken-pipe guard lives here: one decision
    covering every verb, argparse's own help and usage writes included.

    Both streams, because an `Error: ` line quoting a record's own text is
    subject to the identical failure -- and the error channel is the one that
    must still work when everything else has not.

    Each stream KEEPS its own error policy, which is NOT what the call below
    does by default: naming an encoding and no policy resets both streams to
    `strict`. CPython hands stderr `backslashreplace` precisely so a diagnostic
    is always deliverable, and resetting it would trade this crash for the same
    crash on, say, an undecodable filename echoed into a message. stdout keeps
    the `strict` it already had, for the opposite reason: a substituted byte is
    a silently WRONG document, which is worse than a refusal a consumer sees.

    Silent on failure, exactly as `_silence_stdout` is and for the same callers.
    An in-process consumer or a test double may have replaced a stream with an
    object that holds `str` and never encodes -- an `io.StringIO` has no text
    layer to adjust -- and there is then nothing to pin and nothing to report.
    """
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors=stream.errors)
        except (AttributeError, ValueError):
            # AttributeError: not a text layer at all (the `io.StringIO` double
            # above). ValueError: a closed or detached stream, which covers
            # `io.UnsupportedOperation` too. Both are the caller's own
            # bookkeeping; refusing to run the verb over one would be this
            # guard inventing a failure the verb does not have.
            continue


def main(argv: list[str] | None = None) -> int:
    """Run one verb, absorbing a reader that stopped reading.

    The FLUSH is inside the guard, and that placement is the whole fix. Writing to a
    pipe fills the text layer's buffer and returns, so a document smaller than that
    buffer never touches the pipe until interpreter shutdown -- where a broken pipe
    is past every handler and CPython answers with 120 plus a line on the stderr this
    tool promises carries only `Error: `. Flushing here moves that failure back
    inside the `try`, where it can be answered with an exit code.

    Only `BrokenPipeError` is absorbed. A wider `except OSError` would swallow a
    genuine write failure -- a full disk, a revoked descriptor -- and report the
    consumer's own early exit for it, so every other `OSError` propagates unchanged.

    `SystemExit` from argparse (`--help`, `--version`, a usage error) is deliberately
    NOT caught: callers assert on it today, and it carries its own code.

    The encoding pin is INSIDE the guard, and for the flush's own reason: pinning a
    text layer flushes it first, so on a pipe a reader has already closed the very
    first statement of this function can raise `BrokenPipeError`. Outside the `try`
    that would answer a consumer's early exit with a traceback instead of 141.
    """
    try:
        _force_stream_encoding()
        code = _dispatch(argv)
        sys.stdout.flush()
        return code
    except BrokenPipeError:
        _silence_stdout()
        return EXIT_BROKEN_PIPE


def _dispatch(argv: list[str] | None = None) -> int:
    """Parse `argv` and run the named verb. Every return value is in `EXIT_CODES`.

    Split from `main()` so the broken-pipe guard wraps ALL nine `sys.stdout.write`
    sites plus argparse's own help write at once, instead of nine copies of the same
    `try`. A guard confined to the `if __name__` block would miss the packaged
    console script entirely, which is what a consumer actually runs.
    """
    parser = build_parser()
    args = parser.parse_args(argv)
    # Collapsed and, off `list`, refused HERE -- ahead of every other argv check and
    # before any register or target is read -- so a union typed at a verb that cannot
    # rank one is never answered with a document narrowed to the last layer typed.
    # The same rule for every single-valued option, refused at the same point: a
    # repeat typed with two distinct values asked two questions, and `store` would
    # silently answer only the last one.
    repeated = _repeated_value(args)
    if repeated is not None:
        return _fail(repeated)
    if args.command in ("list", "report", "prd", "scan"):
        args.layer = _layer_values(args.layer)
        if isinstance(args.layer, tuple) and args.command != "list":
            return _fail(f"--layer takes one value for radar {args.command}; only "
                         "radar list accepts it repeated (got: "
                         f"{', '.join(args.layer)})")

    # THE SEAM. Everything above this line runs on the no-document paths --
    # `parse_args` has already exited for `--version`, `--help` and all seven
    # structural refusals, the bare invocation among them -- so no verb that
    # writes zero document bytes reaches this block. ONE block rather than a
    # per-branch import: eight verbs importing lazily on their own is eight
    # places for the graph to drift and, in a loop, eight repeated lookups.
    # Every name here is used by some branch below; the module-level helpers
    # import their own, because they are reachable from a caller other than this
    # function and must not depend on it having run.
    from .checks import GitListingFailed
    from .diff import (diff_json, diff_registers, regression_verdict,
                       render_diff)
    from .prd import (CLOSURE_VERDICT, HandoffInvalid, read_closure,
                      read_handoff, render_prd)
    from .registry import RegisterInvalid, RegistryError, load_all, load_one
    from .render import document, gap_brief, json_document, radar_report
    from .scan import (BaselineError, ExclusionEmpty,
                       gate_verdict, load_baseline,
                       new_since_baseline, no_longer_present,
                       partition_by_baseline,
                       render_baseline_line, render_globs, render_scan,
                       scan, scan_json, unanswered,
                       unknown_above_floor)
    from .scoring import rank

    if args.command == "taxonomy":
        if args.json:
            # The SAME six names the markdown below reads, in the order its sections
            # publish them, so the two surfaces cannot disagree: the maps keep their
            # module insertion order, the ladder stays ladder-ordered (strongest first,
            # which is why it is a list of objects and not a name -> weight map that
            # a consumer could re-sort), `statuses` is ordered by `STATUSES` -- the
            # tuple `models.py` validates against -- and the partition arrays come
            # from the taxonomy module's own derivation, never from `gaps/`.
            payload: dict[str, object] = {
                "layers": LAYERS,
                "gap_types": GAP_TYPES,
                "source_classes": [{"name": c, "weight": SOURCE_WEIGHTS[c]}
                                   for c in SOURCE_CLASSES],
                "statuses": {s: STATUS_GLOSSES[s] for s in STATUSES},
                "citable": list(citable_statuses()),
                "terminal": list(terminal_statuses()),
            }
            sys.stdout.write(json_document(payload))
            return EXIT_OK
        out = ["# Taxonomy", "", "## Layers", ""]
        out += [f"- `{k}` -- {v}" for k, v in LAYERS.items()]
        out += ["", "## Gap types", ""]
        out += [f"- `{k}` -- {v}" for k, v in GAP_TYPES.items()]
        out += ["", "## Evidence source classes (strongest first)", ""]
        out += [f"- `{c}` (weight {SOURCE_WEIGHTS[c]})" for c in SOURCE_CLASSES]
        # Ordered by `STATUSES`, not by the gloss mapping, so the tuple that
        # `models.py` VALIDATES against is the one thing that decides both the
        # membership and the order of what is published about it.
        out += ["", "## Record statuses", ""]
        out += [f"- `{s}` -- {STATUS_GLOSSES[s]}" for s in STATUSES]
        # The PARTITION, published because it is the only rule a citation gate can
        # implement without inventing one. Both sides are derived from `STATUSES` by the
        # taxonomy module, so this branch cannot publish a partition the library would
        # disagree with, and neither side is read from `gaps/`: a vocabulary rule must
        # hold for a status no record happens to carry yet.
        out += ["", "## Citation gate", ""]
        out += [f"- `citable` -- {_status_list(citable_statuses())}",
                f"- `terminal` -- {_status_list(terminal_statuses())}"]
        # Reach the published `render.document` rather than re-spell its tail here.
        # The one-newline rule is a published guarantee, and a second copy of it
        # holds only while the copies agree: this branch spelled the join tail
        # WITHOUT the trailing-blank normalisation, so it produced the right
        # bytes only because the taxonomy list happens to end on a bullet.
        # `document` pops trailing blanks IN PLACE; safe here because `out` is
        # never read after this write.
        sys.stdout.write(document(out))
        return EXIT_OK

    if args.command == "scan":
        # FIRST, ahead of every other refusal and every read: each pairing is a shape
        # defect of the argv, so it is reported whatever the target, the register or
        # FILE hold -- and `--closes --baseline` must name `--closes`, not be answered
        # by the `--baseline requires --exit-code` sentence below, which would send the
        # caller to add a flag that is refused here too.
        if args.closes is not None:
            conflict = _closes_conflict(args)
            if conflict is not None:
                return _fail(f"--closes cannot be combined with {conflict}: "
                             f"{_CLOSES_CONFLICTS[conflict]}")
        # The one pairing argparse cannot refuse for us, refused BEFORE any register or
        # target is touched: it is a shape defect of the invocation, like the
        # exclusive-group refusal argparse fires ahead of dispatch, not a fact about
        # either directory -- so no directory error may pre-empt it and no document may
        # be produced under it. `--prd --baseline` lands here too, because `--prd`
        # excludes `--exit-code` by construction.
        if args.baseline is not None and not args.exit_code:
            return _fail("--baseline requires --exit-code: a baseline only changes "
                         "the verdict, and without --exit-code there is no verdict "
                         "to change")
        # A floor above the ladder's ceiling is an off switch spelled as a number: no
        # finding can clear it, so `--exit-code` would answer 0 for every target. A
        # shape defect of the invocation, refused before any directory is touched.
        if args.exit_code:
            from .scoring import CONFIDENCE_MAX
            if args.floor > CONFIDENCE_MAX:
                return _fail(f"--floor {args.floor} exceeds the highest confidence the "
                             f"evidence ladder can derive ({CONFIDENCE_MAX}), so "
                             "--exit-code could never fail; use a floor of "
                             f"{CONFIDENCE_MAX} or less")
        if args.layer is not None and args.layer not in LAYERS:
            return _fail(_unknown_layer(args.layer))
        # The list/report/prd refusal, for their reason: an empty needle is a substring
        # of every field, so a blank `--match` would scan the whole register under a
        # narrowed-looking invocation. Decided before any directory is read.
        if args.match is not None and not args.match.strip():
            return _fail("--match needs non-blank TEXT; omit the flag to scan "
                         "every record")
        # A pinned name is an IDENTITY a baseline compares byte-for-byte, so a value
        # that renders invisibly (blank, padded, a control character) would be a
        # mismatch nobody can read in the error line. Decided before any directory
        # is read, so the refusal leaves stdout empty on every surface.
        if args.name is not None and not _is_valid_name(args.name):
            return _fail("--name needs a non-blank printable NAME with no leading "
                         "or trailing whitespace; omit the flag to use the "
                         "target's directory name")
        # A blank glob excludes nothing, so it would look like a narrowed scan that
        # is not one. Decided before any directory is read, like `--match`.
        if args.exclude is not None and any(not g.strip() for g in args.exclude):
            return _fail("--exclude needs a non-blank GLOB; omit the flag to scan "
                         "every file")
        # The hand-off is read BEFORE the register, as `prd --after` reads its own: a
        # malformed FILE is the caller's input, diagnosable without a healthy register
        # or a readable target. Its `sourceGap.id` then becomes the domain narrowing,
        # through the very `--gap` path below, so the document `--closes` prints is the
        # `--gap` document by construction rather than by a second selection.
        gap_id = args.gap_id
        exclude = tuple(args.exclude or ())
        if args.closes is not None:
            try:
                gap_id, closure_verdict, recorded = read_closure(args.closes)
            except HandoffInvalid as exc:
                return _fail(f"--closes {args.closes}: {exc}")
            if closure_verdict is None:
                return _fail(f"--closes {args.closes}: the prd's gap {gap_id} has no "
                             "closure verdict a scan can decide (its "
                             "sourceGap.check.closure.verdict is null or missing); "
                             "state the judgement that closes it instead")
            # UNIONED with any typed glob (`scan()` sorts and deduplicates), so the
            # gate re-asks the originating scan's question and can only narrow it more.
            exclude += recorded
        try:
            # `_resolve` is INSIDE the guard because it, too, can refuse in this
            # vocabulary: an unreadable argument makes the nested-`gaps/` probe
            # unanswerable, and that refusal must reach `_fail`, not a traceback.
            directory = _resolve(_register_arg(args.gaps))
            # Load and narrow inside ONE guard, because both halves refuse in the
            # same published vocabulary and the narrowing's own miss (`no such gap`)
            # is a `RegistryError` for exactly that reason. Narrowing here, before
            # `scan()`, is what keeps the domain -- not the answers -- the thing that
            # `--gap` changes.
            gaps = _select_match(_select_layer(
                _select_gap(load_all(directory), gap_id), args.layer),
                args.match)
        except RegistryError as exc:
            return _fail(str(exc))
        try:
            result = scan(gaps, args.target, name=args.name,
                          exclude=exclude)
        except (ExclusionEmpty, GitListingFailed) as exc:
            return _fail(str(exc))
        except (NotADirectoryError, OSError):
            return _fail(f"cannot scan target: {args.target}")
        # Read the floor ONCE, ahead of every surface branch, and let that one local
        # feed every decision and every message about it -- so a message can never
        # name a floor other than the one actually applied, and the three floor-gated
        # surfaces (`--prd` selection, `--exit-code` verdict, `--json` payload) cannot
        # tell one consumer three different stories about one target.
        floor = args.floor
        if args.closes is not None:
            # `--floor` is deliberately NOT consulted: a PRESENT gap is not closed at
            # any confidence, and an ABSENT one is closed at every confidence.
            refusal = _closes_refusal(result, gap_id, args.closes)
            if refusal is not None:
                return _fail(refusal)
            sys.stdout.write(scan_json(result, floor, args.layer, None, args.match)
                             if args.json else render_scan(result, None))
            return (EXIT_OK if _closes_verdict(result, gap_id) == CLOSURE_VERDICT
                    else EXIT_GAPS_PRESENT)
        if args.prd:
            return _emit_prd_for_scan(
                result, floor,
                no_present="no PRESENT finding to build against; "
                           "run without --prd to see MANUAL questions")
        # Decided BEFORE a byte is written, because a scan that verdicted NOTHING
        # is a refusal and the published `2` row promises stdout stays empty on
        # one. With the flag off `verdict` is False and the return is `EXIT_OK`,
        # so the default path keeps today's single exit code and today's bytes.
        verdict = gate_verdict(result, floor) if args.exit_code else False
        if verdict is None:
            return _fail(
                f"scan applied 0 register records from {directory}, so "
                "--exit-code has no verdict to report; an all-zero census is "
                "vacuous, not a clean target -- check the register path")
        # The SAME refusal as above, for the case that denominator cannot see.
        # `gate_verdict`'s `None` is derived from `records_applied == 0`, and a
        # domain narrowed to one record applies 1 record even when that record's
        # check reached no automated verdict -- so `None` never fires, `False` is
        # returned, and `False` is published as "this target has no above-floor
        # PRESENT gap". Deciding it from the FINDING's verdict (via `unanswered`),
        # never from a second floor comparison, keeps the floor rule's one spelling.
        #
        # Gated on `--gap`: over the whole register MANUAL and no-check records sit
        # beside answered ones and are questions for a human, so they do not gate.
        # An above-floor UNKNOWN does -- that refusal is decided below, AFTER the
        # baseline step, so a baseline can never certify an UNKNOWN as clean.
        if args.exit_code and args.gap_id is not None:
            # At most one element here -- `--gap` narrows to one record -- but joined
            # rather than indexed, so the line stays true if the domain ever widens.
            unanswered_ids = ", ".join(gap.id for gap in unanswered(result))
            if unanswered_ids:
                return _fail(
                    f"scan reached no automated verdict for {unanswered_ids}, so "
                    "--exit-code has no verdict to report: a one-record domain "
                    "applies 1 record even when its check cannot decide, and 0 "
                    "would publish a clean gate this scan never earned. Run "
                    "without --exit-code to read what the scan does say.")
        # Consulted only after every refusal above has had its turn, so the
        # zero-records and unanswered-record doors keep firing first: a baseline
        # can MODIFY a verdict, never manufacture one where the scan reached none.
        # Both refusals here are decided BEFORE a byte is written, so the published
        # `2` row (stdout empty) holds. The mismatch compares the EFFECTIVE name
        # (`--name`, else the resolved base name) on both sides -- the baseline's
        # `target_name` was written from the same accessor -- because a gate that silently compared two different targets
        # would report every one of this target's gaps as new, or none of them.
        baseline_line = None
        baseline_json = None
        if args.baseline is not None:
            try:
                baseline = load_baseline(args.baseline)
            except BaselineError as exc:
                return _fail(str(exc))
            if baseline.target_name != result.target_name:
                return _fail(f"baseline target mismatch: {baseline.target_name} "
                             f"(baseline) vs {result.target_name} (target)")
            # A different read domain is the same drift as a different target: a
            # baseline written without `--exclude` would read every gap the exclusion
            # hides as "no longer PRESENT" and pass a gate no code change earned.
            # Both sides are sorted, deduplicated tuples, so `!=` is the set compare.
            if baseline.exclude != result.exclude:
                return _fail(f"baseline exclude mismatch: "
                             f"{render_globs(baseline.exclude)} (baseline) vs "
                             f"{render_globs(result.exclude)} (scan); write the "
                             "baseline with the same --exclude globs")
            # ONE walk feeds the exit code, the document's line AND `--json`'s
            # `baseline` key, so the three cannot disagree about which gaps are new:
            # a gate needs WHICH ids are new, not only the exit code's WHETHER.
            new_ids = new_since_baseline(result, floor, baseline.present)
            verdict = bool(new_ids)
            # The closure list is computed ONCE too, and read by both surfaces below.
            no_longer = no_longer_present(result, baseline.present)
            baseline_line = render_baseline_line(baseline, new_ids, no_longer=no_longer)
            scanned_new, unscanned_new = partition_by_baseline(new_ids, baseline.scanned)
            baseline_json = {"path": baseline.spelling,
                             "carried": sorted(baseline.present),
                             "new": list(new_ids), "scanned": list(scanned_new),
                             "unscanned": list(unscanned_new),
                             "no_longer_present": [
                                 {"gap_id": gap_id, "verdict": value}
                                 for gap_id, value in no_longer]}
        # Keyed on `not verdict`, so a known above-floor PRESENT (1) still outranks
        # an unanswered record; otherwise `0` is never published while a finding
        # that clears the floor reached no verdict. Decided before a byte is written.
        if args.exit_code and not verdict:
            unknown_ids = [g.id for g in unknown_above_floor(result, floor)]
            if unknown_ids:
                return _fail(
                    f"{len(unknown_ids)} finding(s) at or above the confidence floor "
                    f"{floor} reached no verdict (UNKNOWN): {', '.join(unknown_ids)}; "
                    "--exit-code has no verdict to report, and 0 would publish a "
                    "clean gate this scan never earned. Run without --exit-code "
                    "to read each finding's reason.")
        sys.stdout.write(scan_json(result, floor, args.layer, baseline_json,
                                   args.match) if args.json
                         else render_scan(result, baseline_line))
        return EXIT_GAPS_PRESENT if verdict else EXIT_OK

    if args.command == "diff":
        # Two regular files are two `scan --json` documents; one of each is refused
        # rather than guessed, so a mistyped side is named instead of read as the
        # wrong KIND. Neither-a-file keeps the register path and its exact bytes.
        old_is_file, new_is_file = _is_regular_file(args.old), _is_regular_file(args.new)
        if old_is_file != new_is_file:
            return _fail(
                "diff compares two register states or two scan --json files, not "
                f"one of each: {args.old if old_is_file else args.new} is a regular "
                f"file and {args.new if old_is_file else args.old} is not")
        if old_is_file:
            return _diff_scan_documents(args.old, args.new, as_json=args.json,
                                        exit_code=args.exit_code)
        # Both sides load BEFORE anything is written, so a failure on either side
        # leaves stdout empty rather than half a document.
        try:
            # The OLD side's resolved path is BOUND rather than passed inline: the
            # empty-baseline refusal below has to name the directory it actually
            # read, and `_resolve` may have descended into a nested `gaps/`, so the
            # argument as typed is not always that directory.
            old_directory = _resolve(args.old)
            old_gaps = load_all(old_directory)
            new_gaps = load_all(_resolve(args.new))
        except RegistryError as exc:
            return _fail(str(exc))
        # Compared ONCE and bound, so both surfaces answer from the same comparison
        # rather than each calling `diff_registers` down its own branch. The two
        # serializers are then provably reading one object, which is what makes
        # "the markdown default is unchanged" a statement about the SURFACE only.
        comparison = diff_registers(old_gaps, new_gaps)
        # Decided BEFORE a byte is written, exactly as `scan --exit-code` decides:
        # a pair with no baseline is a refusal, and the published `2` row promises
        # stdout stays empty on one. ONE call over the already-bound comparison and
        # never a second `diff_registers`, so the code and the document cannot
        # disagree. With the flag off the verdict is False and the return is
        # `EXIT_OK`, so every invocation that works today keeps today's exit code
        # and today's bytes.
        verdict = regression_verdict(comparison) if args.exit_code else False
        if verdict is None:
            return _fail(
                f"diff loaded 0 register records from {old_directory}, so "
                "--exit-code has no baseline to regress from; against an empty "
                "OLD side every record reads as ADDED and none as removed, which "
                "publishes a CLEAN gate this pair never earned -- check the OLD "
                "register path")
        sys.stdout.write(diff_json(comparison) if args.json
                         else render_diff(comparison))
        return EXIT_GAPS_PRESENT if verdict else EXIT_OK

    # BEFORE `_resolve` and `load_all`, so an argument typo is diagnosable
    # independently of the register's health: `--layer <bogus>` over a path holding no
    # register must name the layer, not report a registry error, or the caller fixes
    # the wrong thing. Read off `args` only under the verb that declares the option
    # rather than through a `getattr` default -- a default would silently pass a
    # renamed `dest` as "no layer given", turning this whole branch dead.
    # `--after` first, and before the file is read: the conflict is in the argv, so it
    # is reported whatever FILE holds. Its own sentence, so the `--layer`/`--match`
    # refusal below stays byte-identical for every invocation without `--after`.
    # Its own door, decided before every plain-`prd` refusal below: each of them
    # checks a flag `--from-scan` refuses, so none may answer for it first.
    if args.command == "prd" and args.from_scan is not None:
        return _prd_from_scan(args)
    if args.command == "prd" and args.gap_id and args.after is not None:
        return _fail("--gap names the record, so it cannot be combined with "
                     "--after")
    if args.command == "prd" and args.gap_id and (
            args.layer is not None or args.match is not None):
        return _fail("--gap names the record, so it cannot be combined with "
                     "--layer or --match")
    if args.command == "prd" and args.gap_id and args.near is not None:
        return _fail("--gap names the record, so it cannot be combined with "
                     "--near")
    if args.command in ("list", "report", "prd") and args.layer is not None:
        named = (args.layer,) if isinstance(args.layer, str) else args.layer
        unknown = [name for name in named if name not in LAYERS]
        if unknown:
            return _fail(_unknown_layer(unknown[0]))
        if isinstance(args.layer, tuple):
            args.layer = _layer_union(args.layer)
    # An empty needle is a substring of every field, so `--match ""` would be a
    # filter that silently filters nothing; refuse it rather than publish a
    # narrowed-looking document over the whole register.
    if args.command == "list" and args.match is not None and not args.match.strip():
        return _fail("--match needs non-blank TEXT; omit the flag to list "
                     "every record")
    if args.command == "report" and args.match is not None and not args.match.strip():
        return _fail("--match needs non-blank TEXT; omit the flag to report "
                     "on every record")
    if args.command == "prd" and args.match is not None and not args.match.strip():
        return _fail("--match needs non-blank TEXT; omit the flag to select "
                     "from every record")
    # The hand-off is read BEFORE the register, like an argument typo: a malformed or
    # unfinished FILE is the caller's input, diagnosable without a healthy register.
    # Every FILE is read, in argv order, before anything else: the first bad one
    # refuses the whole invocation, because a selection that silently honoured only
    # some of the finished hand-offs would rebuild work the loop already did.
    after: list[tuple[str, str, int]] = []
    if args.command == "prd" and args.after is not None:
        for handoff in args.after:
            try:
                after_id, stories = read_handoff(handoff)
            except HandoffInvalid as exc:
                return _fail(f"--after {handoff}: {exc}")
            pending = [story_id for story_id, passes in stories if not passes]
            if pending:
                return _fail(
                    f"hand-off not finished: {len(stories) - len(pending)}/"
                    f"{len(stories)} stories pass (pending: {', '.join(pending)})")
            after.append((handoff, after_id, len(stories)))

    try:
        # Inside the guard for the same reason as `scan`'s: `_resolve` refuses an
        # unreadable argument with a `RegistryError`, which `except` below publishes.
        directory = _resolve(_register_arg(args.path))

        if args.command == "show":
            gap = load_one(directory, args.gap_id)
            sys.stdout.write(_show_json(gap) if args.json
                             else gap_brief(gap))
            return EXIT_OK

        gaps = load_all(directory)

        if args.command == "validate":
            # A verdict verb cannot show the size of the domain it examined:
            # one exit code has no room to say "there was nothing to parse".
            # So certifying an EMPTY register asserts the strongest available
            # claim on no evidence at all, and an emptied register, a moved
            # one, or a path a level too high becomes indistinguishable from a
            # healthy one to the CI reading this exit code. Refuse instead --
            # the same answer `tools/check_locators.py` already gives its own
            # empty domain. Deliberately NOT pushed down into `load_all`:
            # `list`/`report` emit a DOCUMENT, which shows its own emptiness
            # where the reader can see it, so only the verdict verb needs this.
            if not gaps:
                return _fail(f"no gap records found in {directory}")
            sys.stdout.write(_validate_json(len(gaps), ()) if args.json
                             else f"OK: {len(gaps)} gap record(s) valid.\n")
            return EXIT_OK

        if args.command == "list":
            rows = _list_rows(
                _select_match(_select_layer(gaps, args.layer), args.match),
                args.floor)
            if args.near is not None:
                return _list_near(rows, args)
            sys.stdout.write(_list_json(rows, args.floor, args.layer, args.match)
                             if args.json else _list_text(rows))
            return EXIT_OK

        if args.command == "report":
            sys.stdout.write(radar_report(
                _select_match(_select_layer(gaps, args.layer), args.match),
                args.floor))
            return EXIT_OK

        if args.command == "prd":
            if args.gap_id:
                gap = load_one(directory, args.gap_id)
                # The EXCLUDE side names what this refusal is ABOUT, while the
                # domain filter below names what the selection is FOR; the two
                # are complements over `STATUSES` by construction, so they
                # cannot disagree about one record.
                if gap.status in terminal_statuses():
                    return _fail(
                        f"{gap.id} carries the terminal status {gap.status!r}; "
                        "the work is already done, so no prd is emitted for it")
            else:
                # After the register is read, as `list --near` refuses: a broken
                # register is reported as itself, never masked by a wordless pitch.
                pitch: set[str] | None = None
                if args.near is not None:
                    from .lookalike import text_tokens

                    pitch = text_tokens(args.near)
                    if not pitch:
                        return _fail(_PRD_NEAR_NO_WORDS)
                # Looked up on the WHOLE register, before narrowing: the status the
                # Note reports is the record's, whatever `--layer`/`--match` keep.
                statuses = {g.id: g.status for g in gaps}
                # Every id is checked before any Note is written, so a refusal is
                # never preceded by a skip line for an invocation that did not run.
                for handoff, skip, _total in after:
                    if skip not in statuses:
                        return _fail(f"--after {handoff}: sourceGap.id {skip} "
                                     "is not in the register")
                # Said on stderr because the register still DISPLAYS the gap as
                # `status`: the skip is a selection fact, never a closure.
                for handoff, skip, total in after:
                    sys.stderr.write(
                        f"Note: skipped {skip} -- {handoff} reports "
                        f"{total}/{total} stories pass; the register still "
                        f"records it as {statuses[skip]}\n")
                skips = {skip for _handoff, skip, _total in after}
                narrowing = " ".join(
                    [f"--layer {args.layer}"] * (args.layer is not None)
                    + [f"--match {args.match}"] * (args.match is not None))
                if narrowing:
                    gaps = _select_match(_select_layer(gaps, args.layer),
                                         args.match)
                    if not gaps:
                        return _fail(f"no gap record matches {narrowing}")
                citable = _citable_domain(gaps)
                # `gaps and` is load-bearing: a register holding ZERO records has
                # not asserted that anything is finished, so it keeps the floor
                # sentence it has always answered with. Only a register that holds
                # records and offers no citable one has made the claim this line
                # reports back.
                if gaps and not citable:
                    # DERIVED, never a second literal copy of the partition: with
                    # the vocabulary patched, this line names the patched statuses.
                    # No `(none)` branch, because an empty citable side is
                    # unreachable here -- `citable_statuses()` is `STATUSES` minus
                    # the hand-enumerated `TERMINAL_STATUSES`, `open` is not in it,
                    # and a record whose status is outside `STATUSES` cannot load.
                    return _fail(
                        "every gap record carries a terminal status; the citable "
                        f"statuses are: {', '.join(citable_statuses())}")
                # AFTER narrowing and the citable filter, so the result is the
                # selection over a register without that record's file.
                ranked = rank([g for g in citable if g.id not in skips], args.floor)
                # The refusal names the floor it APPLIED, so a consumer can tell a
                # raised floor from an under-evidenced register: `scan --prd` has
                # published its floor in the same sentence since iteration 255.
                if not ranked:
                    return _fail(
                        f"no gap clears the confidence floor {args.floor}")
                if pitch is not None:
                    ranked = _prd_near(ranked, pitch)
                    # Never a fallback to the global top: a hand-off the pitch
                    # did not choose would start a loop on a gap nobody asked for.
                    if not ranked:
                        return _fail(
                            "no gap that clears the confidence floor "
                            f"{args.floor} shares a word with --near")
                gap = ranked[0][0]
            sys.stdout.write(render_prd(gap, args.project,
                                        with_fixtures=args.with_fixtures))
            return EXIT_OK

    except RegisterInvalid as exc:
        # An EXAMINED register: under `validate --json` its problems are published
        # as a document BEFORE the unchanged `Error:` line. A plain `RegistryError`
        # (not a directory, unreadable, nothing found) falls through to the clause
        # below and writes no document, so an empty stdout at exit 2 means "not
        # examined" and a document at exit 2 means "examined, invalid".
        if args.command == "validate" and args.json:
            sys.stdout.write(_validate_json(exc.records, exc.problems))
        return _fail(str(exc))
    except RegistryError as exc:
        return _fail(str(exc))

    return _fail(f"unknown command {args.command!r}")


if __name__ == "__main__":
    raise SystemExit(main())
