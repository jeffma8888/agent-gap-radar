"""Apply the register's checks to a concrete target repository.

This is what turns the register from a reading list into an instrument: point it
at a service or an agent project and it reports which known gaps that specific
target exhibits, with file:line locations, plus the questions a human must
answer where static analysis honestly cannot decide.
"""

from __future__ import annotations

import pathlib
from dataclasses import dataclass, field

from pydantic import BaseModel, ConfigDict

from .checks import (CheckOutcome, LocationNote, UNKNOWN_MEANING, Verdict,
                     _read, _relative_posix, _skip_in_scope, file_cache_scope,
                     iter_files, read_cache_scope, run_check, tracked_files)
from .models import GAP_ID_RE, Gap
from .registry import NotARegularFile, RegistryError, read_json_file
from .render import document, json_document, table
from .scoring import CONFIDENCE_FLOOR_DEFAULT, confidence, priority
from .taxonomy import terminal_statuses

#: What an all-zero verdict census means when the register itself was empty.
#: Deliberately names NO path: `scan()` receives a list of gaps and never learns
#: where they came from, so a claimed register path would be a guess.
EMPTY_REGISTER_NOTE = (
    "**No records were applied, so this scan verdicted nothing.** An all-zero "
    "census is vacuous here, not a clean target: check the register path.")


@dataclass
class Finding:
    gap: Gap
    outcome: CheckOutcome

    @property
    def verdict(self) -> Verdict:
        return self.outcome.verdict

    @property
    def priority(self) -> float:
        return priority(self.gap)

    @property
    def confidence(self) -> int:
        return confidence(self.gap)


@dataclass
class ScanResult:
    target: pathlib.Path
    findings: list[Finding]
    uncheckable: list[Gap]
    #: How the caller spelled the target, verbatim -- or `None` when a caller
    #: constructed the result directly and named no spelling. Carried BESIDE the
    #: resolved `target` and never instead of it: the file walk, `target_name`
    #: and the document heading never read it, so the document still states
    #: WHAT was scanned. Defaulted because committed
    #: callers pass the first three fields positionally.
    requested_spelling: str | None = None
    #: The name the caller pinned with `scan --name`, or `None` to report the
    #: resolved base name. Defaulted for the same positional callers as above.
    name_override: str | None = None
    #: `scan --exclude` globs, sorted and deduplicated, or `()` for none. Carried so
    #: both documents DISPLAY the narrowing: an exclusion a reader cannot see would
    #: silently shrink the domain a gate's verdicts were decided on.
    exclude: tuple[str, ...] = ()
    #: How many enumerated target files those globs removed (0 with no globs).
    excluded_files: int = 0
    #: Target-relative paths, ascending, of radar's own scan documents found in
    #: the target and left out of every rule (`()` for none). Displayed, because a
    #: skipped file is a narrowed domain and a narrowing a reader cannot see is
    #: the fail-open `exclude` already refuses to hide.
    radar_documents: tuple[str, ...] = ()

    @property
    def target_name(self) -> str:
        """The name every surface reports for this target: the pinned name, else the base name.

        The SINGLE accessor for that identity. The markdown heading, `--json`'s
        `target_name`, `--prd`'s `project` and the `--baseline` mismatch check are
        one claim about which target this is, so they read one property rather than
        each re-deriving `target.name` -- otherwise a pinned name could reach the
        heading and miss the gate's comparison.

        WHY a pin exists at all: a CI checkout's directory is named by the runner
        (`app`, `workspace`, a job id), not by the project, so a baseline written
        on a laptop compared base names that were an accident of placement. A
        caller who pins the same name on both runs makes the identity a value they
        commit. It only renames: two different names still mismatch.
        """
        return self.target.name if self.name_override is None else self.name_override

    @property
    def displayed_target(self) -> str:
        """The target as both DOCUMENTS name it: the caller's spelling, when there was one.

        The SINGLE accessor for that value. `scan_json`'s `target` and
        `render_scan`'s `Target:` line are the same claim about one scan, and this
        repo has paid four times (roadmap rows 26, 32, 46, 72) for an invariant
        that had two implementations -- two copies of the fallback below would hold
        only while they happened to agree.

        WHY the spelling and not the resolved path: `docs/CONSUMER_CONTRACT.md`
        points a CI gate at `scan --json` as an artifact to COMMIT and DIFF, and a
        resolved root makes that artifact reproducible only on the machine that
        produced it -- so the same committed invocation (`radar scan .`) reports a
        change that did not happen, and exports an account name nobody asked the
        tool to invent. The portable identity is already published beside it:
        `target_name` stays the resolved base name (or the caller's `--name`
        pin), so this removes an invented value rather than information.

        The echo is VERBATIM -- no expansion, no resolution, no trailing-slash
        normalisation -- because a normalised spelling is a value the caller never
        typed, and relativising against the cwd can emit `../..` chains or fail
        outright across volumes. The property bought is therefore byte-equality
        per INVOCATION, not per target: two spellings of one directory still
        differ here, and in nothing else.

        Falls back to the resolved path when there is no spelling to echo, so a
        directly-constructed result names the path it was given rather than
        rendering a blank field.
        """
        return (str(self.target) if self.requested_spelling is None
                else self.requested_spelling)

    def by_verdict(self, verdict: Verdict) -> list[Finding]:
        return [f for f in self.findings if f.verdict is verdict]

    @property
    def records_applied(self) -> int:
        """How many register records this scan actually reached.

        DERIVED from the two collections that partition the register -- every gap
        either got its check run (a `Finding`) or had no check to run
        (`uncheckable`) -- so it cannot disagree with them the way a counter
        incremented at the call site could, and neither renderer needs a second
        source for the number.

        This is the denominator the rest of both documents is relative to. An
        all-zero verdict census over an emptied or misdirected register is
        otherwise indistinguishable from a target that exhibits none of the
        register's gaps, and the indistinguishable reading is the REASSURING one,
        on the exact payload `docs/CONSUMER_CONTRACT.md` points a CI gate at.
        """
        return len(self.findings) + len(self.uncheckable)

    @property
    def actionable(self) -> list[Finding]:
        """PRESENT findings, worst first. This is the work queue."""
        rows = self.by_verdict(Verdict.PRESENT)
        rows.sort(key=lambda f: (-f.priority, f.gap.id))
        return rows


@dataclass
class PrdSelection:
    """Which PRESENT finding `--prd` may build against, and what the floor cost.

    `passed_over` is an audit trail, not a leftover. The register's one protected
    rule is that a below-floor record is DISPLAYED rather than silently dropped;
    a selection that quietly stepped past one would re-create that drop on the
    single surface deciding what actually gets built. Empty when the floor
    changed nothing, which is the common case.

    `terminal_skipped` is the same audit trail for the OTHER reason a finding is
    stepped past: its gap carries a terminal status, so the work is already done
    and building against it would re-dispatch a loop at finished work. Filled only
    when the caller asked for that skip, so the gate's walk never sees it.
    """

    selected: Finding | None
    passed_over: list[Finding]
    terminal_skipped: list[Finding] = field(default_factory=list)


def clears_floor(finding: Finding, confidence_floor: int) -> bool:
    """THE floor comparison: does this finding's EVIDENCE reach `confidence_floor`?

    One spelling for the rule every verdict surface applies. `select_for_prd` walks
    with it (so `--prd`'s selection and `--exit-code`'s verdict inherit it), and
    `new_since_baseline` filters with it, so a change to the comparison moves every
    surface together and no surface can tell a consumer a different story about one
    record than the others do. `_finding_json`'s `below_floor` is documented as this
    predicate's exact complement and keeps its own `<` deliberately: it must read a
    confidence it has ALREADY evaluated once, and passing the finding here would score
    the record a second time.
    """
    return finding.confidence >= confidence_floor


def select_for_prd(result: ScanResult,
                   confidence_floor: int = CONFIDENCE_FLOOR_DEFAULT,
                   *, skip_terminal: bool = False) -> PrdSelection:
    """The worst PRESENT finding whose EVIDENCE clears `confidence_floor`.

    Walks `actionable` in its own `(-priority, id)` order, so the floor changes
    WHICH finding is built against and never what the scan found or reported.

    `passed_over` collects only the below-floor findings ranked AHEAD of the
    selection: one ranked below it cost nothing, so naming it would be noise.
    When nothing clears the floor the walk runs off the end and collects every
    PRESENT finding, which is exactly the list a refusal has to name -- one
    loop, both outcomes, no second predicate to drift.

    A displayed record is not an actionable one: `radar prd` already refuses to
    auto-select below the floor, and this is the same automatic path. An
    explicitly named `radar prd --gap X` still bypasses it, because a human
    named it.

    `skip_terminal` is OFF by default because `gate_verdict` derives from this walk
    and must keep counting terminal findings: a target that exhibits the pattern is
    not made healthy by a register edit (fail-closed). `scan --prd` turns it ON,
    since it is a SELECTION door and the contract acts on terminal status there,
    exactly as `radar prd` does. The status set comes from `terminal_statuses()`
    so the vocabulary is never re-spelled here.
    """
    terminal = terminal_statuses() if skip_terminal else ()
    passed_over: list[Finding] = []
    terminal_skipped: list[Finding] = []
    for finding in result.actionable:
        if finding.gap.status in terminal:
            terminal_skipped.append(finding)
        elif clears_floor(finding, confidence_floor):
            return PrdSelection(finding, passed_over, terminal_skipped)
        else:
            passed_over.append(finding)
    return PrdSelection(None, passed_over, terminal_skipped)


def gate_verdict(result: ScanResult,
                 confidence_floor: int = CONFIDENCE_FLOOR_DEFAULT) -> bool | None:
    """Does this target exhibit a PRESENT gap whose EVIDENCE clears the floor?

    THREE-valued on purpose, because "no" has two meanings a gate must not be
    handed as one. `None` says the scan applied ZERO register records, so there is
    no verdict to report at all: an all-zero verdict census over an emptied,
    moved, or one-level-too-high register is otherwise indistinguishable from a
    target that exhibits none of the register's gaps, and the indistinguishable
    reading is the REASSURING one. `radar validate` already refuses that exact
    input rather than certifying it, and a caller asking for a verdict code is
    asking the same kind of question, so it gets the same answer.

    DERIVED from `select_for_prd`, never from a second floor comparison. That walk
    already answers "is there a PRESENT finding at or above the floor" -- its
    `selected` is precisely that finding -- so reusing it means the exit code and
    `--prd` cannot tell a consumer two different stories about one target, and the
    floor rule keeps exactly one spelling. A below-floor PRESENT finding therefore
    reports False here for the same reason `--prd` refuses to build against it: it
    is a research task, not a verdict. It is still DISPLAYED, because this
    function changes no document -- only the code the process exits with.
    """
    if result.records_applied == 0:
        return None
    return select_for_prd(result, confidence_floor).selected is not None


@dataclass(frozen=True)
class Baseline:
    """A prior `scan --json` document, reduced to the four facts a target gate reads.

    `present` is every gap id whose baseline verdict was PRESENT, at ANY confidence:
    the baseline's `below_floor` flags and `confidence_floor` are deliberately not
    read. A finding the prior scan already displayed is CARRIED whatever the floor
    said about it then, because the question this object answers is "was it there?",
    not "did it clear a floor?" -- the floor is applied exactly once, to the CURRENT
    scan, by `new_since_baseline`, so raising the floor between two scans cannot turn
    an old finding into a "new" one. `scanned` is every gap id the baseline holds a
    finding for, at ANY verdict, so `present <= scanned` always: it tells a NEW id's
    two possible histories apart -- scanned-then-not-PRESENT means the target (or the
    record's check) moved, while never-scanned means the record joined the register
    after the baseline was written, or the baseline was narrowed with `--gap`, and the
    remedy is to re-baseline rather than to hunt a phantom regression. `spelling` is
    the path as the caller typed it, echoed into the document for the reason
    `ScanResult.requested_spelling` is: a resolved path makes the document
    reproducible only on the machine that wrote it.
    """

    spelling: str
    target_name: str
    present: frozenset[str]
    scanned: frozenset[str]
    #: The `--exclude` globs the baseline was written under, sorted and deduplicated;
    #: `()` when its document has no `exclude` key, which every flagless scan omits.
    exclude: tuple[str, ...] = ()
    #: Every finding as `(gap_id, verdict)`, in DOCUMENT order and with repeats kept.
    #: Kept raw rather than as a map so the reader stays the one parser: `diff` over
    #: two scan documents needs each id's verdict, and it must be able to SEE a
    #: repeated id (`has_repeated_ids`) instead of a dict silently keeping one copy.
    verdicts: tuple[tuple[str, str], ...] = ()
    #: Each finding's published `locations`, parallel to `verdicts` (same index).
    #: Carried so `prd --from-scan` can hand a build loop the locators the committed
    #: scan found without re-scanning; `()` per finding when its key is absent.
    locations: tuple[tuple[str, ...], ...] = ()

    @property
    def has_repeated_ids(self) -> bool:
        """True when some gap id carries two findings, so no single verdict is its own.

        Derived from `scanned` (the deduplicated id set) rather than by a second walk,
        so the two cannot disagree about which ids the document holds.
        """
        return len(self.verdicts) != len(self.scanned)


class ExclusionEmpty(Exception):
    """Raised when `scan --exclude` removes every file the scan would read.

    Refused rather than reported: with no file left, every check answers
    NOT_APPLICABLE, so `--exclude '**'` would turn any gate green while looking
    like a scan. A target that had no files to begin with is not this case.
    """


class BaselineError(Exception):
    """Raised when a `--baseline` argument is not a scan document this gate can read."""


class _BaselineFinding(BaseModel):
    """The two keys of a published finding the baseline reads.

    `extra="ignore"` (never `forbid`) on both models: the payload's keys are APPENDED
    over time, and a gate holding last release's baseline must still read a document
    this release wrote. Anything less than these two keys is not a finding at all.
    """

    model_config = ConfigDict(extra="ignore")

    gap_id: str
    verdict: str
    #: Defaulted, so a finding without the key is still a finding; typed, so a
    #: document whose locators are not strings is not a scan document.
    locations: list[str] = []


class _BaselineExclude(BaseModel):
    """The `exclude` key's globs; `files` is ignored, since a target's file count moves."""

    model_config = ConfigDict(extra="ignore")

    globs: list[str]


class _BaselineDocument(BaseModel):
    """As much of the shape `scan_json` publishes as `load_baseline` needs to trust."""

    model_config = ConfigDict(extra="ignore")

    target_name: str
    findings: list[_BaselineFinding]
    exclude: _BaselineExclude = _BaselineExclude(globs=[])


def load_baseline(spelling: str) -> Baseline:
    """Read a prior `scan --json` document, or refuse in one of three sentences.

    Every refusal names the path AS TYPED, because that is the token the caller can fix.
    `not a file` covers a missing path and a directory alike; `cannot read the file
    (<reason>)` covers a regular file the OS will not hand over -- permission denied,
    an over-long name -- so a CI author is sent to the permissions or the path rather
    than told to regenerate a document that is fine; `not a scan document`
    covers everything a readable file can be that is not the payload `scan_json`
    writes -- not JSON, not an object, no `target_name` or `findings`, a finding
    without `gap_id` and `verdict`, or an object that repeats a key. The last goes
    through `registry.parse_record` rather than `json.loads` on purpose: Python keeps
    the LAST of two identical keys and raises nothing, so a `findings` array pasted
    twice into a committed baseline would hand this gate whichever copy came second,
    silently. pydantic's `ValidationError` and a `UnicodeDecodeError` are both
    `ValueError`s, which is why the clause names no third class.

    WHY REFUSE RATHER THAN FALL BACK TO "NO BASELINE": a gate whose baseline could not
    be read and that then reported 0 would publish a clean gate it never earned -- the
    fail-open direction `gate_verdict`'s `None` exists to stop. Refusing the OTHER way,
    to the flagless verdict, would red a build over a typo in a path, which teaches a
    consumer to drop the flag. Exit 2 with the path named is the only answer that
    sends the caller to the actual defect.
    """
    path = pathlib.Path(spelling)
    try:
        parsed = _BaselineDocument.model_validate(read_json_file(path))
    except NotARegularFile as exc:
        raise BaselineError(f"not a file: {spelling}") from exc
    except OSError as exc:  # a regular file the OS will not hand over (EACCES, ENAMETOOLONG)
        raise BaselineError(f"cannot read the file ({exc.strerror or exc}): {spelling}") from exc
    except (ValueError, RegistryError) as exc:
        raise BaselineError(f"not a scan document: {spelling}") from exc
    present = frozenset(f.gap_id for f in parsed.findings
                        if f.verdict == Verdict.PRESENT.value)
    scanned = frozenset(f.gap_id for f in parsed.findings)
    return Baseline(spelling=spelling, target_name=parsed.target_name,
                    present=present, scanned=scanned,
                    exclude=tuple(sorted(set(parsed.exclude.globs))),
                    verdicts=tuple((f.gap_id, f.verdict) for f in parsed.findings),
                    locations=tuple(tuple(f.locations) for f in parsed.findings))


def new_since_baseline(result: ScanResult, confidence_floor: int,
                       baseline_present: frozenset[str]) -> tuple[str, ...]:
    """The above-floor PRESENT gap ids of `result` the baseline did not carry, ascending.

    THE non-regression predicate for a TARGET, kept beside `gate_verdict` because it
    answers the other half of the gate rule `docs/CONSUMER_CONTRACT.md` binds a consumer
    to. `gate_verdict` asks "is anything above-floor PRESENT here?" and reddens a target
    with a backlog forever, until the whole backlog is fixed or the floor is raised until
    it is vacuous; this asks "is anything above-floor PRESENT here that was NOT PRESENT
    last time?", so a team can adopt the gate today and pay the backlog down under it.
    `diff --exit-code` answers non-regression for the REGISTER and refuses a scan payload
    outright, so before this a target had no non-regression surface at all.

    The exit code is this tuple's truthiness. It returns the IDS rather than a bool
    because the document names them: a bool here plus a second walk for the names would
    be two predicates that agree only while nobody edits one of them.

    The floor is applied ONCE, to the CURRENT scan, through `clears_floor` -- the same
    comparison `select_for_prd` and the exit code already make -- and never to the
    baseline (see `Baseline.present`). Three shapes are therefore NOT new, on purpose: a
    gap PRESENT both times (carried), a gap PRESENT then and fixed now (a fix is never
    bad news), and a gap below the floor now (a research task, exactly as `gate_verdict`
    treats it). A gap ABSENT or unverdicted then and PRESENT now IS new: that is the
    regression this predicate exists to catch. Nothing here filters the DOCUMENT -- every
    finding is still displayed -- so the register's protected rule is untouched.

    Ordered by id rather than by priority so the document's list reads the same for two
    scans that happen to rank the same new gaps differently.
    """
    return tuple(sorted(
        f.gap.id for f in result.by_verdict(Verdict.PRESENT)
        if clears_floor(f, confidence_floor) and f.gap.id not in baseline_present))


def no_longer_present(result: ScanResult, baseline_present: frozenset[str],
                      ) -> tuple[tuple[str, str], ...]:
    """The baseline-PRESENT ids whose CURRENT finding is not PRESENT, with that verdict.

    The closure half of the gate, kept beside `new_since_baseline` because it reads
    the same two inputs from the other side. Without it a fixed gap passes the gate
    as one more count inside `carried`, so the builder cannot see WHICH gap the loop
    closed. Each id is paired with its current verdict's value rather than labelled
    "fixed", because only `ABSENT` means a mitigation was positively found: a gap
    that now reads `NOT_APPLICABLE` (the matched code was deleted), `MANUAL` or
    `UNKNOWN` was not shown to be fixed, and calling it fixed would be a claim made
    without evidence. The reader judges the closure from the verdict.

    Only ids with a finding in THIS scan qualify: a baseline id the current domain
    did not reach (`--gap`, `--layer`, `--match`, or a record that left the
    register) was not scanned, so it was not closed. The floor plays no part -- a
    gap still PRESENT below the floor is still PRESENT -- and nothing here feeds
    the exit code. Ascending by id, like every other id list on the baseline line.
    """
    return tuple(sorted(
        (f.gap.id, f.verdict.value) for f in result.findings
        if f.gap.id in baseline_present and f.verdict is not Verdict.PRESENT))


def partition_by_baseline(new_ids: tuple[str, ...], scanned: frozenset[str],
                          ) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """Split the NEW ids into (scanned by the baseline, unscanned by the baseline).

    Both halves keep `new_ids`' order, so they read ascending whenever it does, and
    they are a partition by construction: every id lands in exactly one half. Taken
    over `new_ids` rather than the whole current PRESENT set so the floor is applied
    ONCE, upstream, by `new_since_baseline` -- an id below the floor now is not new,
    and so is in neither half, whatever the baseline knew about it.

    WHY THIS EXISTS: the two halves have different remedies and print the same `new
    above-floor PRESENT: 1 (<id>)` without it. A scanned id had a finding in the
    baseline at some non-PRESENT verdict, so the target (or the record's check) moved
    -- fix the target. An unscanned id had NO finding, so the register grew after the
    baseline was written, or the baseline was built with `--gap` -- re-baseline. The
    exit code is deliberately NOT split along this line (see `new_since_baseline`): a
    `--gap`-narrowed baseline that passed a full scan would be a fail-open gate.
    """
    scanned_new = tuple(i for i in new_ids if i in scanned)
    unscanned_new = tuple(i for i in new_ids if i not in scanned)
    return scanned_new, unscanned_new


def _id_list(ids: tuple[str, ...]) -> str:
    """`(GAP-001, GAP-002)` or `(none)`: one shape for an id list whatever its length."""
    return f"({', '.join(ids) or 'none'})"


def render_baseline_line(baseline: Baseline, new_ids: tuple[str, ...], *,
                         no_longer: tuple[tuple[str, str], ...] = ()) -> str:
    """The ONE line `--baseline` adds to the markdown document.

    Spelled here, beside the predicate that produced `new_ids`, so `render_scan`
    inserts a string and never re-derives a count the exit code was decided from.
    `carried` is the baseline's WHOLE PRESENT set, floor included, because that is
    the set the gate compared against; the literal `none` stands in for an empty id
    list so the line keeps one shape whatever the verdict. The prefix through the
    `new above-floor PRESENT` clause is the line as it was first published; the two
    clauses after it are `partition_by_baseline`'s halves of that same id list, so
    `scanned + unscanned == new` on every line this renders. The last clause is
    `no_longer_present`'s pairs, taken as an argument rather than re-derived so the
    line and `--json`'s `no_longer_present` key print one computation; keyword-only
    and defaulted empty so every caller of the two-argument form still renders.
    """
    scanned_new, unscanned_new = partition_by_baseline(new_ids, baseline.scanned)
    return (f"Baseline: {baseline.spelling} -- carried PRESENT: "
            f"{len(baseline.present)}; new above-floor PRESENT: {len(new_ids)} "
            f"{_id_list(new_ids)}; scanned by the baseline: {len(scanned_new)} "
            f"{_id_list(scanned_new)}; unscanned by the baseline: "
            f"{len(unscanned_new)} {_id_list(unscanned_new)}; no longer PRESENT: "
            f"{len(no_longer)} "
            f"{_id_list(tuple(f'{gap_id} {verdict}' for gap_id, verdict in no_longer))}")


#: The verdicts that ANSWER a gate's question about a target. Named positively and
#: kept beside `unanswered()` so the partition is stated once: PRESENT says the
#: signature is there, ABSENT says a mitigation was positively found, and
#: NOT_APPLICABLE says the gap cannot apply here -- three different answers, all of
#: them answers. `MANUAL` and `UNKNOWN` are the complement by construction, so a
#: sixth verdict added to `checks.Verdict` lands OUTSIDE this set and is treated as
#: unanswered until someone argues otherwise, which is the safe default for a set
#: whose members are allowed to gate a release.
AUTOMATED_VERDICTS = frozenset(
    {Verdict.PRESENT, Verdict.ABSENT, Verdict.NOT_APPLICABLE})


def unknown_above_floor(result: ScanResult, confidence_floor: int) -> list[Gap]:
    """Every UNKNOWN finding whose evidence clears the floor, in scan order.

    WHY a whole-register gate needs it: `gate_verdict` reads only PRESENT, so a scan
    that could not read (or was cut short of) the files its checks needed returns
    `False` -- and `False` is published as `0`, "no above-floor PRESENT gap". An
    unreadable tree would then gate healthier than a readable one. Filtering through
    `clears_floor` keeps the floor rule's one spelling, so a below-floor UNKNOWN stays
    displayed without gating. MANUAL is deliberately excluded: it is a question for a
    human, not a search that failed.
    """
    return [f.gap for f in result.findings
            if f.verdict == Verdict.UNKNOWN and clears_floor(f, confidence_floor)]


def unanswered(result: ScanResult) -> list[Gap]:
    """Every applied record this scan reached no automated verdict for, in scan order.

    TOTAL over the record domain, which is the whole point: a record either produced
    a finding whose verdict is in `AUTOMATED_VERDICTS`, or it is unanswered -- because
    its check ran and honestly could not decide (`MANUAL`), because the check could not
    run or its search was cut (`UNKNOWN`), or because the record declares no check at
    all and never became a `Finding` (`uncheckable`). All three are the same fact to a
    consumer asking for a verdict code: nothing was decided about this record.

    WHY a caller needs it even though `gate_verdict` is already three-valued: that
    function's `None` is derived from `records_applied == 0`, and `records_applied`
    counts BOTH halves of the partition above. Over the whole register the two rarely
    coincide, but over a domain narrowed to ONE record the denominator is 1 even when
    that record's check could not decide -- so `gate_verdict` returns `False`, and
    `False` is published as "this target has no above-floor PRESENT gap". That is a
    fail-open: the reassuring reading of an absence of information, which is the exact
    failure the `None` case was introduced to stop.

    Returns the RECORDS, not a bool and not a message: the caller names them in its own
    published `Error: ` line, so this module holds no consumer-facing wording. Empty
    list means every applied record was answered, which is the common case over a
    whole-register scan of a real target.
    """
    return ([f.gap for f in result.findings
             if f.verdict not in AUTOMATED_VERDICTS]
            + list(result.uncheckable))


def _finding_json(finding: Finding, confidence_floor: int) -> dict[str, object]:
    """One finding as a stable object, with its floor status derived in place.

    `confidence()` is evaluated exactly ONCE, into `conf`, and both the published
    `confidence` and `below_floor` read that same local. Reading the property
    twice would score the record twice and leave the consumer's only cross-check
    -- the printed confidence against the published floor -- resting on two
    evaluations agreeing rather than on one value. `below_floor` is the exact
    complement of the `>=` that `select_for_prd` applies, so the two surfaces
    cannot tell a caller different stories about the same record.
    """
    conf = finding.confidence
    locators, notes = _split_locations(finding.outcome.locations)
    return {
        "gap_id": finding.gap.id,
        "title": finding.gap.title,
        "layer": finding.gap.layer,
        "gap_type": finding.gap.gap_type,
        "verdict": finding.verdict.value,
        "priority": finding.priority,
        "confidence": conf,
        "below_floor": conf < confidence_floor,
        "reason": finding.outcome.reason,
        "question": finding.outcome.question,
        # Lexical evidence of the signature, ranked code-first. NOT a
        # fix list: a regex match is not a proof of the defect's site.
        # Every element is a `path:line` locator: this is the one array a
        # gate turns into file annotations, so the prose the checks write
        # beside the locators goes to `location_notes` instead.
        "locations": locators,
        "build_hypothesis": finding.gap.build_hypothesis,
        # APPENDED on purpose: the declared consumer's traceability gate
        # asserts a cited gap "is open", and until now that clause was
        # unanswerable from this payload. Passed straight through from the
        # record -- publishing is not selecting, so nothing here filters on it.
        "status": finding.gap.status,
        # APPENDED last, after `status`, so every earlier key keeps its index.
        # The `(+N more matches)` remainder and the `(no match) searched ...`
        # witness, in the order the check wrote them: MOVED here, never dropped,
        # because a cut remainder or an absence with no matched line is part of
        # the evidence and hiding it would overstate what the search covered.
        "location_notes": notes,
        "skipped_files": finding.outcome.skipped_files,
    }


def _split_locations(entries: list[str]) -> tuple[list[str], list[str]]:
    """Partition a check's location list into locators and prose, order kept.

    Decided by the producer's TYPE, not by the string's shape: `checks` tags
    every prose entry it writes as a `LocationNote`, so this function never
    re-parses a string another module wrote and cannot drift from it. Both
    halves are plain `str` so the payload carries no subclass of its own.
    """
    locators = [str(e) for e in entries if not isinstance(e, LocationNote)]
    notes = [str(e) for e in entries if isinstance(e, LocationNote)]
    return locators, notes


def scan_json(result: ScanResult,
              confidence_floor: int = CONFIDENCE_FLOOR_DEFAULT,
              layer: str | None = None,
              baseline: dict | None = None,
              match: str | None = None) -> str:
    """A stable object for machine consumers (a CI gate, a build loop).

    Separate from the markdown brief on purpose: a gate that regex-scrapes prose
    breaks the first time a heading is reworded. Emits `priority` and
    `confidence` as distinct fields and never a blended score, so a consumer
    cannot accidentally launder a low-confidence record into a high-priority one.

    Publishes the floor it APPLIED, and flags every finding against it. Without
    the floor on this surface a consumer has to hard-code the threshold across a
    repo boundary -- where no test in this repo can ever see it drift -- to obey
    the two rules the contract binds it to: a record whose only evidence is
    model-output may never block anything, and a below-floor finding must carry
    its floor status. Publishing both makes the register's one protected rule
    (below-floor records are DISPLAYED, never dropped) assertable on the surface
    a gate actually reads, rather than only in the prose that describes it.

    The floor changes no verdict and drops no finding: it is reported, never
    applied as a filter. `counts` stays a pure verdict census for the same
    reason -- a stray non-verdict key would break a consumer iterating it.

    `records_applied` sits BESIDE that census rather than inside it, for the same
    reason: it is the denominator, not a verdict. Summing `counts` and
    `uncheckable` already yields the number, and leaving a consumer to re-derive
    it across the repo boundary -- where no test here can see the arithmetic drift
    -- is precisely how a register that never loaded reads as a clean target.

    `match` is echoed ONLY when `--match` was given, inserted after `layer`, as
    `list --json` does: an unconditional `"match": null` would move the bytes of
    every existing scan document a consumer has already committed.
    """
    payload = {
        "target": result.displayed_target,
        "target_name": result.target_name,
        "confidence_floor": confidence_floor,
        "layer": layer,
        **({"match": match} if match is not None else {}),
        **({"exclude": {"globs": list(result.exclude), "files": result.excluded_files}}
           if result.exclude else {}),
        **({"radar_documents": list(result.radar_documents)}
           if result.radar_documents else {}),
        "records_applied": result.records_applied,
        "counts": {v.value: len(result.by_verdict(v)) for v in Verdict},
        "uncheckable": [g.id for g in result.uncheckable],
        "findings": [
            _finding_json(f, confidence_floor)
            for f in sorted(result.findings,
                            key=lambda f: (f.verdict.value, -f.priority, f.gap.id))
        ],
        # The `--baseline` gate's partition, or `null` when no baseline was read.
        # Always present so the key set is one shape; built by the caller from the
        # SAME walk that decided the exit code, never re-derived here.
        "baseline": baseline,
    }
    return json_document(payload)


def scan(gaps: list[Gap], target: pathlib.Path | str,
         name: str | None = None, exclude: tuple[str, ...] = ()) -> ScanResult:
    # `name` is carried, never applied to the walk: it changes what the target
    # is CALLED (`ScanResult.target_name`), not which files are read.
    # Captured BEFORE resolution, because resolution destroys it: this is the one
    # value in the result the tool did not compute, and echoing it is what makes a
    # committed invocation's document reproducible off this machine. An empty
    # argument spells no target at all, so it takes `displayed_target`'s
    # resolved-path fallback instead of emitting a blank field.
    requested = str(target) or None
    target = pathlib.Path(target).expanduser().resolve()
    if not target.is_dir():
        raise NotADirectoryError(str(target))

    # Probe the enumeration ONCE, before anything is counted or checked: a git
    # target whose listing fails raises `GitListingFailed` here, so the refusal
    # comes before any partial document exists rather than surfacing mid-loop.
    tracked_files(target)
    findings: list[Finding] = []
    uncheckable: list[Gap] = []
    exclude = tuple(sorted(set(exclude)))
    excluded_files = _count_excluded(target, exclude)

    # One read snapshot and one enumeration snapshot per scan. Every gap's rules
    # reach the target through these scopes, so a file reached by several rules is
    # decoded once, a domain asked for by several rules is walked once, and every
    # rule in THIS scan sees the same bytes and the same file list; both scopes
    # close before the result is returned, so no later scan can be answered from
    # either. Entered together because a scan that held one and not the other
    # would answer two rules from one snapshot and one stale walk.
    with read_cache_scope(), file_cache_scope(exclude):
        own = _radar_documents(target)
        for gap in sorted(gaps, key=lambda g: g.id):
            if gap.check is None:
                uncheckable.append(gap)
                continue
            outcome = run_check(gap.check.model_dump(exclude_none=True), target)
            findings.append(Finding(gap=gap, outcome=outcome))

    return ScanResult(target=target, findings=findings,
                      uncheckable=uncheckable,
                      requested_spelling=requested, name_override=name,
                      exclude=exclude, excluded_files=excluded_files,
                      radar_documents=own)


#: Keys every `scan --json` document carries whatever its flags (`scan_json`).
_SCAN_JSON_KEYS = frozenset({"target", "target_name", "confidence_floor",
                             "records_applied", "counts", "findings", "baseline"})


def is_scan_document(path: pathlib.Path, text: str) -> bool:
    """True if `text` is a document `radar scan` writes, markdown or `--json`.

    By SHAPE, not by name, because a consumer chooses the file name: the markdown
    heading plus its `Target:` line, or a JSON object holding every key `scan_json`
    always writes. Such a file is radar's prose about the register, never code that
    runs, so a word in it can neither mitigate nor exhibit a gap.
    """
    if text.startswith("# Gap scan: "):
        lines = text.split("\n", 3)
        return len(lines) > 2 and lines[1] == "" and lines[2].startswith("Target: `")
    # A cheap prefilter on the decode already in hand, so only a JSON object that
    # names a key `scan_json` always writes pays the strict parse.
    if not text.lstrip().startswith("{") or '"records_applied"' not in text:
        return False
    try:
        parsed = read_json_file(path)
    except (OSError, ValueError, RegistryError):
        return False
    return isinstance(parsed, dict) and _SCAN_JSON_KEYS <= parsed.keys()


#: Keys every prd document carries, `radar prd` and `scan --prd` alike (`prd_for`).
_PRD_KEYS = frozenset({"project", "branchName", "description", "sourceGap", "stories"})


def is_prd_document(path: pathlib.Path, text: str) -> bool:
    """True if `text` is a prd hand-off radar wrote (`radar prd` or `scan --prd`).

    By SHAPE, like `is_scan_document`: a JSON object holding every key `prd_for`
    always writes whose `sourceGap.id` is a register gap id. A loop commits its
    hand-off into the target it builds, and the hand-off quotes the gap's own
    check, so a word in it can neither mitigate nor exhibit that gap.
    """
    if not text.lstrip().startswith("{") or '"sourceGap"' not in text:
        return False
    try:
        parsed = read_json_file(path)
    except (OSError, ValueError, RegistryError):
        return False
    if not (isinstance(parsed, dict) and _PRD_KEYS <= parsed.keys()):
        return False
    source = parsed["sourceGap"]
    return (isinstance(source, dict) and isinstance(source.get("id"), str)
            and GAP_ID_RE.match(source["id"]) is not None)


def is_radar_document(path: pathlib.Path, text: str) -> bool:
    """A scan document or a prd hand-off: radar's own output, never target code."""
    return is_scan_document(path, text) or is_prd_document(path, text)


def _radar_documents(target: pathlib.Path) -> tuple[str, ...]:
    """Skip, and name, every file in the scan's domain that is radar's own output.

    A scan document or a prd hand-off (`is_radar_document`), never target code.

    Called inside the scan's own scopes, so the files judged are the ones the
    checks read (an `--exclude`d file is not judged), and each read is the decode
    the rules then reuse.
    """
    own = [path for path in iter_files(target, ["**"])
           if (text := _read(path)) is not None and is_radar_document(path, text)]
    _skip_in_scope(own)
    return tuple(sorted(_relative_posix(target, path) for path in own))


def render_globs(globs: tuple[str, ...]) -> str:
    """`--exclude` globs as one backticked, comma-joined phrase; `(none)` if empty.

    Shared by the document's `Excluded:` line and the baseline-mismatch refusal,
    so the two spell the same domain the same way and a reader can match them.
    """
    return ", ".join(f"`{g}`" for g in globs) or "(none)"


def _count_excluded(target: pathlib.Path, exclude: tuple[str, ...]) -> int:
    """How many enumerated target files `exclude` removes; refuses removing all.

    Counted as the domain outside the exclusion minus the same domain inside it,
    through `iter_files` itself, so the number is the files the CHECKS would have
    read -- git-tracked or walked, symlink containment applied -- and not a second
    enumeration that could disagree with the one the verdicts used.
    """
    if not exclude:
        return 0
    total = len(iter_files(target, ["**"]))
    with file_cache_scope(exclude):
        kept = len(iter_files(target, ["**"]))
    if total and not kept:
        raise ExclusionEmpty(
            f"--exclude matched every file in the target (all {total} "
            f"file(s)); nothing is left to scan")
    return total - kept


def render_scan(result: ScanResult, baseline_line: str | None = None) -> str:
    """Markdown scan report.

    The one-newline tail and the table formatting are `render.document` and
    `render.table`, not copies of them: an invariant with two implementations
    holds only while the copies happen to agree.

    `baseline_line` is the string `render_baseline_line` built, or `None`, which is
    what every flagless caller passes: the document then carries exactly the bytes it
    always has. Taken as a rendered line rather than as a `Baseline` so this renderer
    holds no second copy of the gate's arithmetic.
    """
    # The heading names the target's identity (what was scanned) while the
    # Target line echoes the caller's spelling (what they asked for); both read
    # one accessor each, so neither can drift into the other's job.
    lines = [f"# Gap scan: {result.target_name}", "",
             f"Target: `{result.displayed_target}`", ""]
    if result.exclude:
        # Directly under `Target:`, because it qualifies WHAT was scanned; absent
        # without the flag, so a flagless document keeps its exact bytes.
        lines.insert(3, f"Excluded: {render_globs(result.exclude)} -- "
                        f"{result.excluded_files} "
                        f"target file(s) not scanned")
    if result.radar_documents:
        # Under `Target:`/`Excluded:` for the same reason: it qualifies WHAT was read.
        lines.insert(len(lines) - 1,
                     f"Radar documents: {render_globs(result.radar_documents)} -- "
                     f"{len(result.radar_documents)} target file(s) not scanned "
                     f"(radar's own output: scan documents and prd hand-offs)")

    counts = {v: len(result.by_verdict(v)) for v in Verdict}
    meaning = {
        Verdict.PRESENT: "gap signature found in this target",
        Verdict.ABSENT: "a mitigation was positively identified",
        Verdict.MANUAL: "static analysis cannot decide; a human must answer",
        Verdict.NOT_APPLICABLE: "this gap cannot apply to this target",
        Verdict.UNKNOWN: UNKNOWN_MEANING,
    }
    # Rows follow `Verdict` declaration order -- PRESENT, ABSENT,
    # NOT_APPLICABLE, MANUAL, UNKNOWN -- which is what the committed bytes
    # carry; `meaning` is keyed by member so a reordering cannot silently
    # pair a count with the wrong sentence.
    lines += table(["Verdict", "Count", "Meaning"],
                   [[v.value, str(counts[v]), meaning[v]] for v in Verdict])
    # The count LEADS the pair because it is the denominator: `Gaps with no check
    # yet` is a share of it, and a reader who takes the second number without the
    # first cannot tell a scan of nothing from a scan that found nothing.
    lines += ["", f"Register records applied: {result.records_applied}",
              f"Gaps with no check yet: {len(result.uncheckable)}"]
    if baseline_line is not None:
        # DIRECTLY under the census pair, because it is a third count of the same
        # kind -- what the gate compared and what it found new -- and a reader who
        # takes the exit code without this line cannot tell a carried backlog from
        # a clean target.
        lines.append(baseline_line)
    if result.records_applied == 0:
        lines.append(EMPTY_REGISTER_NOTE)
    lines.append("")

    lines += ["## Actionable now (PRESENT, worst first)", ""]
    if result.actionable:
        for f in result.actionable:
            lines += [f"### {f.gap.id} -- {f.gap.title}", "",
                      f"- Priority {f.priority:.1f}, evidence confidence {f.confidence}",
                      f"- Layer: `{f.gap.layer}` | type: `{f.gap.gap_type}`",
                      f"- Why this matters: {f.gap.problem}"]
            if f.outcome.locations:
                # "Signature seen at", not "fix here": these are lexical
                # matches evidencing the pattern, ranked code-first. Calling
                # them a fix list would overstate what a regex established.
                lines.append("- Signature seen at (evidence, ranked code first):")
                lines += [f"  - `{loc}`" for loc in f.outcome.locations]
            if f.gap.build_hypothesis:
                lines.append(f"- Suggested fix: {f.gap.build_hypothesis}")
            lines.append("")
    else:
        lines += ["None found.", ""]

    lines += ["## Needs a human answer (MANUAL)", "",
              "These are not passes. Static analysis cannot settle them, so the "
              "tool asks instead of guessing.", ""]
    manual = sorted(result.by_verdict(Verdict.MANUAL),
                    key=lambda f: (-f.priority, f.gap.id))
    if manual:
        for f in manual:
            lines += [f"- **{f.gap.id}** ({f.priority:.1f}) {f.gap.title}",
                      f"  - {f.outcome.question or 'Confirm by hand.'}"]
            if f.outcome.locations:
                lines.append(f"  - context: `{f.outcome.locations[0]}`")
        lines.append("")
    else:
        lines += ["None found.", ""]

    mitigated = result.by_verdict(Verdict.ABSENT)
    lines += ["## Positively mitigated (ABSENT)", ""]
    if mitigated:
        lines += [f"- **{f.gap.id}** {f.gap.title} (evidence: "
                  f"`{f.outcome.locations[0] if f.outcome.locations else 'n/a'}`)"
                  for f in sorted(mitigated, key=lambda f: f.gap.id)]
    else:
        lines.append("None found.")
    lines.append("")

    unknown = result.by_verdict(Verdict.UNKNOWN)
    if unknown:
        # Derived from the member, not spelled: a heading naming a CAUSE was
        # false for half the findings under it, and a hand-typed value drifts
        # from the enum the moment either is edited.
        lines += [f"## No verdict ({Verdict.UNKNOWN.value})", ""]
        lines += [f"- **{f.gap.id}** {f.outcome.reason}" for f in unknown]
        lines.append("")

    return document(lines)
