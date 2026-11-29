"""Load and validate gap records from a directory of JSON files."""

from __future__ import annotations

import itertools
import json
import pathlib
import re
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from pydantic import ValidationError

from .models import Gap


class RegistryError(Exception):
    """Raised when the register on disk is not loadable or not self-consistent."""


#: The CLOSED set of `Problem.kind` values, in the order their clauses can appear.
#: Published by `radar validate --json` and enumerated in `docs/CONSUMER_CONTRACT.md`,
#: so a new failure shape is a deliberate contract change rather than a stray string.
PROBLEM_KINDS = ("near-miss", "invalid-json", "duplicate-key", "schema", "duplicate-id")


@dataclass(frozen=True)
class Problem:
    """ONE thing wrong with an examined register, before any sentence is spelled.

    The structured form exists because the text form cannot be split back into it:
    pydantic messages and echoed input values may contain every separator the
    `Error:` line uses (` | `, `; `, `: `). So the list is built FIRST and the line
    is RENDERED from it by `render_problems` -- one construction, two dialects, and
    the machine one can never disagree with the human one about what was found.

    `file` is a basename (never a path) or None for a register-level problem; `loc`
    is a dotted field path, or None when the problem has no field to point at.
    """

    kind: str
    file: str | None
    loc: str | None
    msg: str


class RegisterInvalid(RegistryError):
    """An EXAMINED register refused: carries the structured problems and the count.

    A subclass, so every existing `except RegistryError` keeps publishing the same
    `Error:` line, while `validate --json` can tell "examined, invalid" (this) apart
    from "could not be examined at all" (a plain `RegistryError`) without parsing.
    """

    def __init__(self, problems: list[Problem], records: int) -> None:
        self.problems = tuple(problems)
        self.records = records
        super().__init__(render_problems(self.problems))


def gaps_dir(root: pathlib.Path | str) -> pathlib.Path:
    return pathlib.Path(root) / "gaps"


def unreadable(d: pathlib.Path | str) -> RegistryError:
    """The ONE constructor for "this register directory cannot be read".

    Two sites raise it -- `_record_paths` when the listing itself fails, and
    `cli._resolve` when the nested-`gaps/` probe is unanswerable -- and neither may
    spell the sentence: the text is pinned, so one failure keeps one dialect in the
    published `Error: ` vocabulary no matter which door notices first. Returns the
    exception instead of raising it, so each caller keeps its own `from exc` chain,
    and the errno is deliberately not quoted -- `cli` publishes this string verbatim
    and the directory already names itself.
    """
    return RegistryError(f"cannot read register directory: {d}")


def _record_paths(d: pathlib.Path) -> tuple[list[pathlib.Path], list[str]]:
    """Every `*.json` entry of `d` plus every NEAR-MISS name, both sorted -- or refuse.

    This exists because the obvious spelling -- `sorted(d.glob("*.json"))` -- is
    FAIL-OPEN at the register's front door: `pathlib.Path.glob` swallows a
    directory-level `OSError` and yields nothing, so a register whose DIRECTORY is
    unreadable arrives at every caller as a register holding zero records. The
    asymmetry that made it a defect rather than a taste question is measured in both
    directions over the same files: unreadable FILES inside a readable directory are
    already reported as problems below, one clause each, while the same files behind
    an unreadable directory were a silent success. `d.is_dir()` cannot catch it --
    it returns True on a mode-`0o000` directory -- so the listing must be ATTEMPTED,
    which is why this enumerates with `iterdir()` and converts the failure instead of
    inspecting `st_mode` bits or asking `os.access`: both answer a different question
    than "can I list this".

    Filtering on the `.json` suffix reproduces `glob("*.json")` exactly, hidden names
    included, so no readable register's record set moves.

    The SAME pass collects the names `_is_near_miss` flags, because the suffix filter
    is fail-open in its own way: a record saved as `GAP-002-x.JSON` (a case-insensitive
    filesystem, an editor) or left as `GAP-002-x.json.bak` was simply not in the list,
    so `validate` certified a register one record short. Returning the near-misses from
    the enumeration itself, rather than from a second listing, keeps one `iterdir()` and
    so one answer to "what is in this directory".
    """
    try:
        names = [path.name for path in d.iterdir()]
    except OSError as exc:
        raise unreadable(d) from exc
    records = sorted(d / name for name in names if name.endswith(".json"))
    near_misses = sorted(name for name in names if _is_near_miss(name))
    return records, near_misses


def _is_near_miss(name: str) -> bool:
    """True when `name` is plainly meant as a gap record but will not load as one.

    The rule is NARROW on purpose: casefolded, the name starts `gap-` AND contains
    `.json`, yet it does not end in exactly `.json`. Both conditions are needed. The
    prefix alone would refuse `GAP-002-notes.md`, a curator's legitimate side file; the
    `.json` substring alone would refuse `notes.JSON` or `schema.jsonc`, which claim to
    be no record at all. Only a name that says "gap record" twice -- by its id prefix
    and by its extension -- and is still skipped is the silent drop the register's
    never-silently-dropped invariant forbids. It is refused, never auto-loaded under
    its odd spelling: guessing which of `x.json` and `x.json.bak` is the real record is
    exactly the call a curator, not the loader, must make.
    """
    return looks_like_record(name) and not name.endswith(".json")


def looks_like_record(name: str) -> bool:
    """True when `name` says "gap record": a loadable record OR a near-miss of one.

    Casefolded, the name starts `gap-` and contains `.json`. This is the ONE spelling
    of the record-name rule: `_is_near_miss` is this minus the exact `.json` ending,
    and the CLI's no-path cwd probe asks this same question. A second, case-sensitive
    dialect there once let a cwd holding only `gap-020-lower.json` or `GAP-020-x.JSON`
    be silently swapped for the bundled register instead of read or refused locally.
    """
    folded = name.casefold()
    return folded.startswith("gap-") and ".json" in folded


def _near_miss_problem(name: str) -> Problem:
    """The ONE spelling of the near-miss clause, `<name>: ...` like every file clause."""
    return Problem("near-miss", name, None,
                   "looks like a gap record but is not named *.json, so it was not loaded")


#: Rendered in place of an EMPTY error `loc`. pydantic reports a RECORD-level failure
#: -- a `model_validator`, e.g. `_one_citation_is_resolvable` -- with `loc == ()`,
#: because the whole record is at fault rather than one of its fields. Without a token
#: that item would begin `": Value error, ..."`, and a consumer splitting an item on its
#: first `": "` could not tell a record-level failure from a field whose name is blank.
_RECORD_LEVEL_LOC = "<record>"

#: Separates the rendered errors of ONE record. Deliberately not `"; "`, which already
#: separates per-FILE blocks below AND occurs inside pydantic's own messages
#: (`unknown status 'opne'; allowed: (...)`): reusing it would make a nesting level
#: invisible instead of merely unsplittable.
_ITEM_JOIN = " | "


def _dotted_loc(loc: tuple[int | str, ...]) -> str:
    """One pydantic error `loc` as a dotted field path, or the record-level token.

    `("evidence", 0, "excerpt")` -> `evidence.0.excerpt`. List indices are rendered as
    BARE digits rather than `[0]` so the whole path stays one `.`-splittable token; every
    field name in this schema is an identifier, so a bare integer between two dots is
    unambiguously an index and needs no brackets to be read as one.
    """
    return ".".join(str(part) for part in loc) or _RECORD_LEVEL_LOC


def _counted_items(kind: str, items: list[str]) -> str:
    """`N <kind>: <item>{_ITEM_JOIN}<item>...` -- the ONE shape of a per-file clause.

    Both clauses this module composes for one refused file -- the schema one and the
    duplicate-key one below -- are a COUNT of what follows plus the items themselves,
    and the count is taken from `items` HERE rather than passed in by each caller, so
    a clause can never publish a head that disagrees with its own body. That is not a
    hypothetical: it is the exact defect iteration 242 fixed, where the head came from
    `exc.error_count()` and the body from a list that had dropped every error but the
    first. Each caller supplies only its own noun, so the two clauses cannot drift
    into two shapes for one job, and `_ITEM_JOIN` stays spelled once.
    """
    return f"{len(items)} {kind}: {_ITEM_JOIN.join(items)}"


def _schema_problems(name: str, exc: ValidationError) -> list[Problem]:
    """EVERY error in a refused record, each named with the FIELD it occurred at.

    One `Problem` per pydantic error; `render_problems` is the ONE construction site
    of this product's schema-refusal sentence built from them -- deliberately
    the only place its words are spelled, so a census over `src/` finds it once and a fix
    cannot become a second private copy. It exists because the obvious spelling --
    `error_count()` plus `errors()[0]["msg"]` -- was FAIL-QUIET at the door the register
    grows through: it printed a count it then contradicted, dropping every error after the
    first and, worse, dropping every `loc`. So `severity` going missing refused with a
    bare `Field required` naming no field, and an unknown key inside a citation refused
    with `Extra inputs are not permitted` -- a sentence that names neither the key, nor
    the field, nor which citation. `radar validate` is what CI gates and unattended
    research passes run, and neither can ask a follow-up question, so a fixer had to
    re-run the door once per error to discover errors two and three.

    The count is derived by `_counted_items` from the problems themselves rather than
    from `exc.error_count()` on purpose: head and body come from the SAME list, so the
    number can never again disagree with what follows it. Messages are pydantic's
    own, verbatim -- this renderer adds the locator and nothing else, because
    paraphrasing a validator's words is how the two dialects (`tools/promote.py`
    prints the full multi-error string) drifted apart in the first place.
    """
    return [Problem("schema", name, _dotted_loc(err["loc"]), err.get("msg", "?"))
            for err in exc.errors()]


def render_problems(problems: Iterable[Problem]) -> str:
    """The text dialect's ONE line, derived from the structured problems.

    A record's schema problems collapse into one counted clause, as they always have,
    so a fixer still reads one clause per file. Duplicate ids collapse into the one
    register-level clause. Every other problem is already one whole clause.
    """
    clauses: list[str] = []
    for (kind, name), group in itertools.groupby(problems, key=lambda p: (p.kind, p.file)):
        items = list(group)
        if kind == "schema":
            body = _counted_items("schema error(s)", [f"{p.loc}: {p.msg}" for p in items])
            clauses.append(f"{name}: {body}")
        elif kind == "duplicate-id":
            clauses.append(f"duplicate gap id(s): {', '.join(p.msg for p in items)}")
        else:
            clauses.extend(f"{p.file}: {p.msg}" for p in items)
    return "; ".join(clauses)


def parse_record(text: str) -> Any:
    """One record file's JSON, REFUSED when any object in it repeats a key.

    WHY THIS EXISTS AND WHY IT IS NOT `json.loads`
    Python keeps the LAST of two identical keys and raises nothing, so ~40 appended
    bytes -- a second `"evidence"` array pasted after the first -- silently replace the
    ladder a record's confidence is DERIVED from, which is the one rule `VISION.md`
    names as the rule it protects and the quality bar's core invariant. Measured over
    the committed register before this was written: the doctored file is valid RFC 8259
    JSON and valid against the schema, so `radar validate` certified it at exit 0 while
    `radar report` moved that record out of the below-floor section into the ranked
    table at confidence 5 instead of 1. Both shipped doors called it clean. `gaps/` is
    the UNTRUSTED path by this repo's own account -- `tools/check_public_safety.py`
    documents it as written by an outside research pipeline from arbitrary primary
    sources -- so this is a live door, not a hypothetical one.

    WHY REPETITION AND NOT DISAGREEMENT
    Two byte-identical values refuse too. A file that answers a question twice has no
    single answer whatever the bytes say, and a rule keyed on the values differing
    would accept the shape while rejecting only the instances that happen to differ --
    which reads as "duplicates are fine" to whatever writes the next record.

    WHY THE PATHS ARE BUILT BOTTOM-UP
    `object_pairs_hook` is called once per object, innermost first, and it is told
    NOTHING about where that object sits in the document, so a dotted path cannot be
    built top-down. Each call therefore reports its own repeats relative to itself and
    ADOPTS what its children reported, prefixed by the key the child was reached
    through. `adopt` walks lists itself because `json` calls no hook for an array, and
    it walks EVERY pair rather than the deduplicated mapping, so a repeat nested inside
    the copy the parser is about to discard is still named.

    WHY THE PENDING MAP IS KEYED ON `id()` WITH A KEEPALIVE LIST
    A hook cannot return anything but the object it built if the parsed value is to
    stay a plain `dict` for pydantic, so the side channel has to be keyed on identity.
    Every registered object is also appended to `keepalive`, because the value of a
    discarded duplicate key becomes garbage the moment `dict(pairs)` drops it and CPython
    would be free to hand its `id()` to a later object -- which would attribute one
    file's repeats to the wrong path.

    `dict(pairs)` reproduces `json.loads` exactly for an accepted file -- first
    insertion position, last value -- so no register that loads today parses differently.

    Raises `RegistryError` carrying the CLAUSE only. The `<basename>: ` prefix belongs
    to the caller, exactly as it does for the schema clause, so a future second door
    (the `tools/` scripts of roadmap row 129) can reuse this refusal instead of growing
    a second dialect for one failure.
    """
    pending: dict[int, list[tuple[int | str, ...]]] = {}
    keepalive: list[object] = []

    def adopt(value: object) -> list[tuple[int | str, ...]]:
        """Repeat paths recorded anywhere inside `value`, relative to `value`."""
        if isinstance(value, dict):
            return pending.pop(id(value), [])
        if isinstance(value, list):
            return [(index, *below)
                    for index, item in enumerate(value)
                    for below in adopt(item)]
        return []

    def hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        obj = dict(pairs)
        found: list[tuple[int | str, ...]] = []
        seen: set[str] = set()
        for key, value in pairs:
            if key in seen:
                found.append((key,))
            seen.add(key)
            found.extend((key, *below) for below in adopt(value))
        if found:
            pending[id(obj)] = found
            keepalive.append(obj)
        return obj

    try:
        parsed = json.loads(text, object_pairs_hook=hook)
        repeat_paths = adopt(parsed)
    except RecursionError:
        # Both the C scanner and `adopt` recurse per nesting level, so a file nested
        # past the interpreter's stack is refused as unreadable -- a ValueError, which
        # every caller already turns into its `Error:` line -- never a traceback.
        # The message carries no depth: the limit is a fact about the stack.
        raise ValueError("nested too deeply to read") from None
    repeats = sorted({_dotted_loc(path) for path in repeat_paths})
    if repeats:
        raise RegistryError(_counted_items("duplicate JSON key(s)", repeats))
    return parsed


class NotARegularFile(OSError):
    """`read_json_file` refused the path BEFORE any read: missing, or not a regular file."""

    def __init__(self, *, missing: bool, reason: str = "not a regular file") -> None:
        super().__init__("not a regular file")
        self.missing = missing
        self.strerror = reason  # what `exc.strerror or exc` doors print; str() is unchanged


def read_json_file(path: pathlib.Path) -> object:
    """Strict-parse one JSON file: THE read door for records, `--after` and `--baseline`.

    A non-regular path is refused BEFORE the read (a FIFO blocks `read_text` forever);
    a missing one keeps the OS's reason (ELOOP too), which `is_file()` swallows.
    """
    if not path.is_file():
        try:
            path.stat()
        except OSError as gone:
            raise NotARegularFile(missing=True, reason=gone.strerror or str(gone)) from gone
        raise NotARegularFile(missing=False)
    return parse_record(path.read_text(encoding="utf-8"))


def load_all(directory: pathlib.Path | str) -> list[Gap]:
    """Load every *.json in `directory`, sorted by filename for determinism.

    The ONLY record-reading site under `src/`, which is what lets `parse_record`
    hold the strict-parse rule for the whole product from one line. Every failure a
    file can have -- unreadable, not JSON, a repeated key, a schema error -- becomes
    ONE clause naming that file, and the whole set is raised together, so a fixer
    reads every bad file per run rather than one per run.

    A NEAR-MISS entry (see `_is_near_miss`) is one more clause, placed FIRST: it is a
    record that never reached the parser at all, and a fixer who renames it may find
    that it was also the missing half of a duplicate id reported later in the line.
    """
    d = pathlib.Path(directory)
    if not d.is_dir():
        raise RegistryError(f"not a directory: {d}{_gap_id_hint(str(directory))}")

    gaps: list[Gap] = []
    record_paths, near_misses = _record_paths(d)
    problems = [_near_miss_problem(name) for name in near_misses]
    for path in record_paths:
        try:
            raw = read_json_file(path)
        except (OSError, ValueError) as exc:
            problems.append(Problem("invalid-json", path.name, None,
                                    f"unreadable/invalid JSON: {exc}"))
            continue
        except RegistryError as exc:
            # A SECOND branch rather than the free routing: the clause above would
            # catch this for nothing, because a hook that raised `ValueError` arrives
            # as one -- but the file IS readable and IS valid JSON, so that sentence
            # would name the wrong defect and tell a fixer nothing about which key to
            # delete. The record is not validated: a file that answers twice yields no
            # record to validate, so this file contributes exactly one clause.
            problems.append(Problem("duplicate-key", path.name, None, str(exc)))
            continue
        try:
            gaps.append(Gap.model_validate(raw))
        except ValidationError as exc:
            problems.extend(_schema_problems(path.name, exc))

    ids = [g.id for g in gaps]
    dupes = sorted({i for i in ids if ids.count(i) > 1})
    problems.extend(Problem("duplicate-id", None, "id", dupe) for dupe in dupes)

    if problems:
        raise RegisterInvalid(problems, len(gaps))
    return gaps


_LOOSE_GAP_ID_RE = re.compile(r"^(?:gap-)?0*(\d+)$", re.IGNORECASE)


def canonicalize_gap_id(raw: str) -> str:
    """Normalize a user-typed gap id to the canonical ``GAP-NNN`` form.

    Accepts ``GAP-9``, ``gap-009``, ``9``, ``GAP-009`` and anything else that
    is an optional case-insensitive ``GAP-`` prefix followed by digits.  The
    numeric part is zero-padded to three digits so the result always matches
    ``models.GAP_ID_RE``.  Returns the canonical string, or the ORIGINAL input
    unchanged when it cannot be interpreted -- ``select_one`` will then refuse
    it with the standard ``no such gap:`` sentence.
    """
    return _canonical_or_none(raw) or raw


def _canonical_or_none(raw: str) -> str | None:
    """The canonical ``GAP-NNN`` for `raw`, or None when `raw` is not id-shaped.

    The one place "id-shaped" is decided. `canonicalize_gap_id` falls back to the
    input, which cannot tell `GAP-000` (already canonical-LOOKING, but out of range)
    from a real id; the refusal hint needs that distinction, so both read this.
    """
    m = _LOOSE_GAP_ID_RE.match(raw)
    if m is None:
        return None
    num = int(m.group(1))
    if num < 1 or num > 999:
        return None
    return f"GAP-{num:03d}"


def _gap_id_hint(typed: str) -> str:
    """The trailing clause for a missing register path that is really a gap id.

    `radar show` takes the id positionally, so a builder's natural next command is
    `radar prd GAP-001` -- which lands the id in the register-path slot and used to
    read as a filesystem fault. The refusal keeps its exact prefix (consumers match
    `not a directory:`) and only appends a pointer to the two id-taking commands.
    Shares `canonicalize_gap_id`'s parser so "id-shaped" has one definition: the
    input counts only when it canonicalizes to a valid `GAP-NNN`, so `GAP-000`,
    `GAP-1000`, `nope` and any path with a separator get no hint. Empty when there
    is nothing to say.
    """
    canonical = _canonical_or_none(typed)
    if canonical is None:
        return ""
    return (f" (that looks like gap id {canonical}; "
            f"try 'radar show {canonical}' or 'radar prd --gap {canonical}')")


def select_one(gaps: Iterable[Gap], gap_id: str) -> Gap:
    """The one record named `gap_id`, or refuse naming it.

    Split out of `load_one` so a caller that ALREADY holds the register can narrow it
    without a second full load, and -- the reason it lives here rather than in `cli.py`
    -- so the sentence `no such gap: X` keeps exactly ONE construction site in this
    package. `radar prd --gap` and `radar scan --gap` refuse an unknown id with the same
    bytes because they run the same line, not because two strings happen to agree; a
    consumer matching that sentence cannot be told two stories about one input.

    Canonicalizes `gap_id` before lookup so that ``GAP-9``, ``gap-009``, and bare
    ``9`` all resolve to the same record as the canonical ``GAP-009``.  The refusal
    sentence names the CANONICAL form, so a builder who mistyped a valid shorthand
    never sees the shorthand echoed back as an unknown id.

    Raises rather than returning `None`: every caller here turns the miss into a
    published `Error: ` line and exit 2, and an ignorable `None` is how a mistyped id
    silently becomes "the whole register".
    """
    canonical = canonicalize_gap_id(gap_id)
    for gap in gaps:
        if gap.id == canonical:
            return gap
    raise RegistryError(f"no such gap: {canonical}")


def load_one(directory: pathlib.Path | str, gap_id: str) -> Gap:
    return select_one(load_all(directory), gap_id)
