"""Declarative, offline rule evaluation for gap checks.

Design constraints that are not negotiable:

* Rules are DATA, not code. A gap record is JSON in git; letting it carry
  executable code would make the register a remote-execution surface.
* A rule that matches must report WHERE. A finding with no location is not
  actionable, and an unactionable finding trains people to ignore the tool.
* Absence of a bad pattern is NEVER evidence of safety. That is the fail-open
  detector, and it is worse than no detector at all, because it reports health.
  Only positive evidence of a mitigation may produce ABSENT.
"""

from __future__ import annotations

import contextlib
import enum
import functools
import os
import pathlib
import re
import subprocess
from collections.abc import Iterator
from dataclasses import dataclass, field

MAX_FILE_BYTES = 512 * 1024
#: Locations reported per rule. A lexical check on a large repo can match
#: hundreds of times; an unranked, uncapped list is noise a reader cannot act on.
MAX_LOCATIONS = 10
#: Files a content rule READS per evaluation. It bounds the `_read` and regex
#: passes below -- independently measured at 80-95% of a scan's wall clock, so
#: it bounds the dominant cost. It does NOT bound the walk, the sort or the
#: tracked-set intersection: those have all finished by the time it applies. The
#: earlier wording ("before the walk stops") named the one thing it does not
#: bound, and led a reader to conclude it bounds nothing. Where it DOES cut, the
#: cut is reported through `RuleHit.truncated_files` and never applied in
#: silence, because a search that stopped early cannot support a safety verdict.
MAX_SCAN_FILES = 4000
SKIP_DIRS = frozenset({
    ".git", ".venv", "venv", "node_modules", "__pycache__", ".pytest_cache",
    "dist", "build", ".mypy_cache", ".ruff_cache", ".tox", "target",
})
#: Git settings the SCANNED repository must not be allowed to choose for us.
#: `git ls-files` honours the target tree's own `.git/config`, and that tree is
#: the artifact under inspection, so any setting naming a command git RUNS hands
#: execution to the data we were asked to judge. `core.fsmonitor` was measured
#: doing exactly that: a scan of a scratch victim repo ran the target's script,
#: exited 0 and printed a normal-looking document, silent in both directions --
#: and pointed at a downloader it would also buy the network access this
#: product's own contract says a run does not have. Each element is neutralised
#: by an empty override, which git reads as unset, and `tracked_files` BUILDS
#: its argv from this tuple, so the pin that EXECUTES and the pin published in
#: `docs/CONSUMER_CONTRACT.md` cannot drift apart. NOT a completeness claim:
#: the rest of the hostile-configuration space is unaddressed, and the contract
#: states that in writing rather than implying coverage it does not have.
UNTRUSTED_GIT_SETTINGS: tuple[str, ...] = ("core.fsmonitor",)
#: Git's repo-local environment variables, exactly as `git rev-parse
#: --local-env-vars` prints them, stripped from the listing's environment by
#: NAME. A scan's two natural homes are a git hook and a CI step, and both export
#: some of these (`git commit -a` runs a pre-commit hook with an absolute
#: `GIT_INDEX_FILE`; a CI step may export `GIT_DIR`). Each one OVERRIDES
#: `git -C <target>`, so an inherited one made `ls-files` answer with the
#: CALLER's repository: none of those names exist in the target, every check
#: read NOT_APPLICABLE and `--exit-code` passed -- a gate failing open precisely
#: because it was well integrated. This is the list git itself clears when it
#: steps into a submodule; it is a literal rather than a per-scan subprocess, so
#: stripping costs nothing and the contract can publish it verbatim.
GIT_LOCAL_ENV_VARS: tuple[str, ...] = (
    "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_CONFIG", "GIT_CONFIG_PARAMETERS",
    "GIT_CONFIG_COUNT", "GIT_OBJECT_DIRECTORY", "GIT_DIR", "GIT_WORK_TREE",
    "GIT_IMPLICIT_WORK_TREE", "GIT_GRAFT_FILE", "GIT_INDEX_FILE",
    "GIT_NO_REPLACE_OBJECTS", "GIT_REPLACE_REF_BASE", "GIT_PREFIX",
    "GIT_SHALLOW_FILE", "GIT_COMMON_DIR",
)


class Verdict(str, enum.Enum):
    """Deliberately five-valued. Collapsing these is how tools start lying."""

    PRESENT = "PRESENT"                # the gap's signature was found
    ABSENT = "ABSENT"                  # a mitigation was POSITIVELY found
    NOT_APPLICABLE = "NOT_APPLICABLE"  # the gap cannot apply to this target
    MANUAL = "MANUAL"                  # undecidable statically; ask the question
    UNKNOWN = "UNKNOWN"                # no verdict; the gloss is UNKNOWN_MEANING


#: The ONE published gloss for `UNKNOWN`, and it must be true of BOTH its causes.
#: Iteration 63 gave the verdict a second cause that INVERTS on the safety axis:
#: there the check DID execute, and refuses `ABSENT` because `present_when` read
#: only the head of a domain `MAX_SCAN_FILES` cut. A gloss naming only the first
#: cause tells a consumer to retry a tool that never failed, so this one names
#: neither cause and delegates the distinction to the finding's own `reason`,
#: which states it in full. Every reader-facing surface reads THIS name: a second
#: copy of the wording is precisely how the two drift apart.
UNKNOWN_MEANING = "no verdict: the check could not run, or its search was incomplete"


class LocationNote(str):
    """A PROSE entry carried in a location list beside the `path:line` locators.

    Two producers write prose into `RuleHit.locations`: `_scope_note` (what an
    absence search covered) and `_rank_locations` (the remainder the cap cut).
    The markdown brief renders locators and prose as ONE list, and its frozen
    digests hold that shape, so the list stays one list on this object. The
    JSON surface must NOT: a CI gate turns `locations` into file annotations,
    and a regex source or a `(+N more)` tail is not a file. Tagging the prose by
    TYPE at the point it is written lets `scan._finding_json` partition the list
    without re-parsing a string this module wrote -- a shape regex in another
    module is exactly the copy that drifts the day a third dialect is added.
    Equal to its plain-`str` value, so every existing reader is unaffected.
    """


@dataclass
class RuleHit:
    matched: bool
    locations: list[str] = field(default_factory=list)
    #: Total files the rule's domain held when `MAX_SCAN_FILES` cut it, else 0.
    #: A NEGATIVE result over a cut domain is INCOMPLETE, not clean, and this
    #: field is how that incompleteness survives the slice and reaches
    #: `run_check`. It is deliberately the domain TOTAL rather than a boolean:
    #: a reader deciding whether to widen the cap needs the size it was cut to.
    truncated_files: int = 0
    #: Files `_decode` returned None for during a content rule evaluation:
    #: oversized, non-UTF-8, or unreadable. A non-zero count means the search
    #: skipped bytes it never examined, and the consumer can use it to assess
    #: whether an ABSENT verdict rests on a complete search.
    skipped_files: int = 0
    #: The subset of `skipped_files` whose read raised `OSError` (permission
    #: denied, say): bytes that EXIST in the domain but were never seen. Kept apart
    #: from the oversized and non-UTF-8 causes because only this one is weighed --
    #: by `run_check`'s `applies_when` leg, where a non-match over a file that
    #: could not be opened would otherwise claim the gap cannot apply at all.
    unreadable_files: int = 0
    #: Directories below a NON-GIT target that the walk could not list, counted
    #: toward every walked domain unless `scan --exclude` covers them. The same
    #: unseen-bytes fact as `unreadable_files`, one level up -- a refused listing
    #: hides every file beneath it -- and weighed on the same `applies_when` leg.
    #: Kept apart only so the reason can say "directory" rather than "file".
    unreadable_dirs: int = 0

    def __bool__(self) -> bool:
        return self.matched


@dataclass
class CheckOutcome:
    verdict: Verdict
    locations: list[str] = field(default_factory=list)
    question: str = ""
    reason: str = ""
    skipped_files: int = 0


class GitListingFailed(Exception):
    """A target holding a `.git` entry whose `git ls-files` could not answer.

    Deliberately NOT a `ValueError`: `run_check` turns a `ValueError` into one
    gap's UNKNOWN, and this failure is not about one gap -- it means the scan
    cannot say which files the project SHIPS, so no verdict over it is sound.
    Falling back to the walk was measured to be fail-open: the walk reads
    gitignored scratch, and a gitignored file holding a mitigation turned
    `scan --exit-code` from 1 to 0 with an empty stderr. So the scan REFUSES.
    """

    PREFIX = "cannot list the tracked files of git target"

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(f"{self.PREFIX} ({reason}); refusing to walk it instead, "
                         "because the walk reads untracked and gitignored files")


#: Per resolved target: the tracked set, `None` (walk), or the REASON a git
#: target's listing failed. The reason is cached, never `None`, so a second ask
#: in the same process refuses again instead of quietly walking.
_TRACKED_CACHE: dict[pathlib.Path, frozenset[pathlib.Path] | str | None] = {}


def _has_git_entry(target: pathlib.Path) -> bool:
    """True if `target` holds a `.git` directory, gitfile or (dangling) symlink.

    The refusal keys on this ENTRY, not on git being installed: a plain directory
    has no tracked set to lose, so walking it is the documented behaviour, while a
    target that declares itself a repository promises one.
    """
    entry = target / ".git"
    return entry.is_symlink() or entry.exists()


def _listing_failure(proc: subprocess.CompletedProcess[bytes]) -> str:
    """The reason text for a non-zero `git ls-files`: its code and first stderr line."""
    lines = proc.stderr.decode("utf-8", "replace").strip().splitlines()
    first = lines[0].strip() if lines else ""
    return f"git exited {proc.returncode}: {first}" if first else f"git exited {proc.returncode}"


def tracked_files(target: pathlib.Path) -> frozenset[pathlib.Path] | None:
    """The files the target actually SHIPS, via `git ls-files`, or None.

    Judging a project by its gitignored scratch is judging the wrong artifact.
    A loop's per-iteration state, a virtualenv and a build dir are not the
    project's code, and findings located inside them are noise that trains a
    reader to distrust the tool. `git ls-files` is the authoritative answer to
    "what is this project", so it is preferred over any hand-maintained skip
    list; the skip list remains the fallback for a non-git target and for an
    empty repository. A target holding a `.git` entry whose listing FAILS raises
    `GitListingFailed` instead, because walking it would read exactly the files
    the listing exists to leave out.

    Local subprocess only - this keeps the offline contract (no network), and
    the invocation is PINNED against the target's own git configuration: see
    `UNTRUSTED_GIT_SETTINGS` for the settings a scanned tree may not choose.
    """
    key = target.resolve()
    if key not in _TRACKED_CACHE:
        _TRACKED_CACHE[key] = _list_tracked(key)
    cached = _TRACKED_CACHE[key]
    if isinstance(cached, str):
        raise GitListingFailed(cached)
    return cached


def _list_tracked(key: pathlib.Path) -> frozenset[pathlib.Path] | str | None:
    """One `git ls-files` run: the tracked set, None (walk), or a failure reason.

    The caller's environment is passed through minus `GIT_LOCAL_ENV_VARS`, so a
    scan from a hook or CI step lists the TARGET, not the repo it was launched in.
    """
    pins = [tok for name in UNTRUSTED_GIT_SETTINGS for tok in ("-c", f"{name}=")]
    env = {k: v for k, v in os.environ.items() if k not in GIT_LOCAL_ENV_VARS}
    try:
        proc = subprocess.run(
            ["git", "-C", str(key), *pins, "ls-files", "-z"],
            capture_output=True, timeout=30, env=env)
    except OSError:
        failure = "git not found"
    except subprocess.TimeoutExpired:
        failure = "timed out"
    else:
        if proc.returncode == 0:
            names = [n for n in proc.stdout.decode("utf-8", "replace").split("\0") if n]
            # An empty repo falls back to the walk rather than matching nothing.
            return frozenset((key / n) for n in names) or None
        failure = _listing_failure(proc)
    return failure if _has_git_entry(key) else None


#: A mitigation found only in a test is not a mitigation. Credited from a test
#: file, a thorough suite reads as HEALTHIER than untested code, which inverts
#: the signal the whole tool exists to produce. Proven on a real target: GAP-009
#: was reported ABSENT because a test merely SPELLED `importlib.reload`, while
#: the target exhibited that gap continuously and shipped a verb to measure it.
TEST_PATH_RE = re.compile(
    r"(^|/)(tests?|testing|spec|specs|__tests__|fixtures?|conftest\.py)(/|$)"
    r"|(^|/)test_[^/]*$|[^/]*_test\.[a-z]+$|[^/]*\.spec\.[a-z]+$",
    re.IGNORECASE,
)


def is_test_path(target: pathlib.Path, path: pathlib.Path) -> bool:
    """True if this path is test scaffolding rather than code that runs.

    The scan's hot paths (`_match_globs`, `evaluate`) do NOT call this: they
    already hold the target-relative string, and re-deriving it here cost one
    `relative_to` per file per rule per hit -- 2,854 of a self-scan's 4,998.
    They apply `TEST_PATH_RE` to that string directly, which is the same
    question asked of the same string. This stays the entry point for a caller
    holding only a path.
    """
    try:
        rel = path.relative_to(target).as_posix()
    except ValueError:
        rel = path.as_posix()
    return bool(TEST_PATH_RE.search(rel))


#: Dependency lockfiles, by lower-cased basename. A lockfile is GENERATED data
#: that never runs, and a package's NAME is not a gate: proven on GAP-016's bad
#: fixture, a one-line `package-lock.json` naming a package `sandbox` flipped
#: PRESENT rc 1 to ABSENT rc 0 through the `**/*.json` mitigation glob. It is
#: the CHK-009 test-file fail-open again, arriving through a file `TEST_PATH_RE`
#: cannot name. Compared case-insensitively, because the filesystems this tool
#: scans most (macOS) are, and `Package-Lock.json` is the same generated file.
LOCKFILE_BASENAMES = frozenset({
    "package-lock.json", "npm-shrinkwrap.json", "pnpm-lock.yaml", "yarn.lock",
    "bun.lock", "poetry.lock", "uv.lock", "pipfile.lock", "cargo.lock",
    "composer.lock", "gemfile.lock",
})


def _names_literally(glob: str, basename: str) -> bool:
    """True if the glob's last `/` segment IS this basename, a plain string compare.

    The carve-out that keeps GAP-011 honest: there a pinned lockfile IS the
    mitigation, and its record says so by naming `**/package-lock.json`
    literally. A wildcard segment (`*.json`, `*`, `package-lock.*`) asked for a
    file KIND, so a lockfile reached through it was swept in, not asked for.
    """
    return glob.rsplit("/", 1)[-1] == basename


def _drop_wildcard_lockfiles(target: pathlib.Path, files: list[pathlib.Path],
                             globs: list[str]) -> list[pathlib.Path]:
    """`files` minus every lockfile that no glob of the rule names literally.

    Judged PER GLOB: a lockfile stays only if some glob both names it literally
    and matches it, so a rule mixing `**/*.json` with `**/package-lock.json`
    keeps the file the second glob asked for and nothing the first swept in.

    Applied by `evaluate` to the domain `iter_files` hands out, never inside the
    memo, so `file_cache_scope` only ever holds UNFILTERED domains and its key
    needs no new dimension: no cached list can be a filtered answer handed to a
    rule that did not ask for one, or the reverse, because none is ever stored.
    The cost is one lower-cased basename lookup per file in the domain.
    """
    kept: list[pathlib.Path] = []
    for path in files:
        if path.name.lower() not in LOCKFILE_BASENAMES:
            kept.append(path)
            continue
        literal = [glob for glob in globs if _names_literally(glob, path.name)]
        # `_match_globs` and not a second `_glob_regex` loop: it is the ONE match
        # loop, and a lockfile is rare enough that its stat costs nothing here.
        rel = _relative_posix(target, path)
        if literal and _match_globs(target, [rel], literal, False):
            kept.append(path)
    return kept


#: Prose suffixes, lower-cased. A README or roadmap that NAMES a control is what
#: a project WITHOUT that control writes ("we do not commit a uv.lock yet"), so
#: prose reached through a glob that asked for no file kind is the CHK-009
#: test-file fail-open again: measured on GAP-020's `bad` fixture plus one such
#: README line, PRESENT rc 1 became ABSENT at `README.md:3`, rc 0. `.txt` is
#: deliberately absent: `requirements.txt` is dependency data, not prose.
PROSE_SUFFIXES = frozenset({".md", ".markdown", ".rst", ".adoc"})


def _names_kind(glob: str, suffix: str) -> bool:
    """True if the glob's last `/` segment ends in this suffix (`*.md`, `README.md`)."""
    return glob.rsplit("/", 1)[-1].lower().endswith(suffix)


def _drop_wildcard_prose(target: pathlib.Path, files: list[pathlib.Path],
                         globs: list[str]) -> list[pathlib.Path]:
    """`files` minus every prose file that no glob of the rule asks for by kind.

    Judged PER GLOB, exactly as `_drop_wildcard_lockfiles` is: a prose file stays
    only if some glob both names its suffix and matches it, so `**/*.md` keeps
    every markdown file it asked for and `**/*` keeps none it swept in.
    """
    kept: list[pathlib.Path] = []
    for path in files:
        suffix = path.suffix.lower()
        if suffix not in PROSE_SUFFIXES:
            kept.append(path)
            continue
        asked = [glob for glob in globs if _names_kind(glob, suffix)]
        rel = _relative_posix(target, path)
        if asked and _match_globs(target, [rel], asked, False):
            kept.append(path)
    return kept


#: Regex metacharacters that carry no glob meaning and must be escaped.
_GLOB_META = ".^$+{}()|[]\\"


def _class_body_regex(body: str) -> str:
    """Escape a glob character-class body, keeping `-` as the range operator.

    The body cannot be spliced in raw. `[[]x` splices to `[[]` and emits
    `FutureWarning: Possible nested set` -- and this tool contracts that stderr
    carries `Error: ` lines only, so a warning there is itself a defect. A `^`
    from the body is escaped rather than passed through, because glob spells
    negation `!`: `[^a]` is the class containing `^` and `a`, which the raw
    splice silently inverted into "not a".
    """
    return "".join(c if c == "-" else re.escape(c) for c in body)


def _component_regex(part: str) -> str:
    """Translate ONE path component; `*` and `?` must NOT cross a separator.

    `fnmatch.translate` is the wrong tool here. It renders `*` as `.*`, and `.`
    matches `/`, so `**/*eval*.json` would match `evals/basic.json` whose own
    FILENAME contains no "eval". Measured against the committed register: that
    over-match hit 2 of its 41 patterns, so the sloppy version is not merely
    theoretically wrong.
    """
    out: list[str] = []
    i = 0
    while i < len(part):
        char = part[i]
        if char == "*":
            out.append("[^/]*")
        elif char == "?":
            out.append("[^/]")
        elif char == "[":
            negated = part[i + 1:i + 2] == "!"
            start = i + 2 if negated else i + 1
            # POSIX: a `]` in the FIRST body position is a literal member of the
            # class rather than the terminator, so `[]]` is the class containing
            # `]`. Searching from `start` would find that `]` and build the empty
            # class `[]`, which is not valid regex at all.
            first_is_bracket = part[start:start + 1] == "]"
            close = part.find("]", start + 1 if first_is_bracket else start)
            if close == -1:
                out.append("\\[")          # unterminated class: a literal bracket
            else:
                body = _class_body_regex(part[start:close])
                out.append("[" + ("^" if negated else "") + body + "]")
                i = close + 1
                continue
        elif char in _GLOB_META:
            out.append("\\" + char)
        else:
            out.append(char)
        i += 1
    return "".join(out)


@functools.lru_cache(maxsize=512)
def _glob_regex(pattern: str) -> re.Pattern[str]:
    """Full-match regex for one glob over a relative POSIX path.

    Glob semantics are defined HERE rather than inherited from `Path.glob`,
    because `Path.glob` disagrees with itself across supported interpreters: a
    trailing `**` yields directories only on 3.12 and files as well on 3.13, so
    every register pattern ending in `/**` silently matched NOTHING on 3.12.
    A scan of one commit must return one answer, so `/**` means "everything at
    or below here" by construction.

    Case-SENSITIVE on purpose: the tracked path is what git recorded, so the
    same commit scans identically on a case-insensitive macOS filesystem and on
    Linux. Matching case-insensitively would make a verdict depend on which
    laptop ran it. Cached because the register holds ~41 distinct patterns and
    a scan evaluates each many times.
    """
    parts = pattern.split("/")
    out: list[str] = []
    for index, part in enumerate(parts):
        last = index == len(parts) - 1
        if part == "**":
            out.append(".*" if last else "(?:[^/]+/)*")
        else:
            out.append(_component_regex(part) + ("" if last else "/"))
    try:
        return re.compile("^" + "".join(out) + "$")
    except re.error:
        # A malformed glob must MATCH NOTHING, never abort the scan. A register
        # is data that consumers write and share, so a bad class body such as
        # `[a-\]` is reachable input; letting `re.error` escape gives rc=1 with
        # a traceback and zero bytes of document, which is the one outcome the
        # CLI contract forbids. Falling back to the literal pattern text is the
        # same lenient reading `a[b.py` already gets: no tracked path is spelled
        # like a broken glob, so in practice it matches nothing. NOTE `re.error`
        # is not a `ValueError`, so no upstream `except ValueError` catches it.
        return re.compile("^" + re.escape(pattern) + "$")


def _is_file_or_unreadable(entry: os.DirEntry[str] | pathlib.Path) -> bool:
    """Admit an entry that is a file OR that cannot be stat'ed at all.

    WHY: `is_file()` follows links and raises `PermissionError` when the stat
    itself is refused (a link into a mode-000 directory, a tracked file under
    one). Raising here aborted the WHOLE scan as `cannot scan target: <root>`,
    naming the wrong path and producing no document. Admitting the entry hands
    it to `_decode`, whose own failed read records it as unread, so it surfaces
    through `skipped_files` and `applies_when unreadable:` -- disclosed, never
    silently dropped and never passed unearned. This wraps the existing call,
    so the happy path costs no extra stat.
    """
    try:
        return entry.is_file()
    except OSError:
        return True


def _match_globs(target: pathlib.Path, relatives: list[str],
                 globs: list[str], exclude_tests: bool, *,
                 refused: tuple[str, ...] = ()) -> list[pathlib.Path]:
    """Match register globs against already-enumerated target-relative paths.

    The ONE match loop behind both branches of `iter_files`, so their shared
    rule is code rather than a promise. As a promise it drifted TWICE, each
    time as a fix landed on one branch that the other already had: `7570c39`
    gave a non-git scan the same glob dialect as a git one, and `60a0fce`
    re-landed the walked branch's containment guard.

    Stats unconditionally and takes NO branch-selecting flag: the existence
    check states something about the path this loop is about to PUBLISH as a
    locator, not about how that path was enumerated. `git ls-files` names
    staged-but-deleted files and submodule gitlinks, and a walk is not atomic,
    so a file that passed `entry.is_file()` during the descent can be gone by
    the time matching reaches it. Priced on the walked branch, which did not
    stat before: 2,146 extra `Path.is_file()` calls per full non-git scan,
    min-of-5 wall 489.9 ms against 500.1 ms unpatched -- inside the noise.

    `root` is derived, not accepted, so containment cannot be judged against a
    root a caller picked; the wrong one publishes outside evidence silently.

    Matching is `_glob_regex` and NOT `Path.glob`, because a register pattern is
    consumer-supplied data and `Path.glob` answers it three different ways. All
    three were measured against a git target that answered correctly on the same
    register bytes, so the verdict depended on whether the target happened to be
    a repository:

    * a trailing `/**` yields directories only on 3.12 and files as well on 3.13
      -- the divergence `_glob_regex` was written for, fixed on the tracked path
      only;
    * an absolute pattern such as `/etc/**` raises `NotImplementedError`, which
      like `re.error` is NOT a `ValueError`, so no upstream handler catches it:
      rc=1, zero bytes of document and a traceback on stderr, the one outcome the
      CLI contract forbids;
    * `""` raises `ValueError`, which the caller maps to a fabricated `UNKNOWN --
      Unacceptable pattern: PosixPath('.')`, rendering an interpreter-internal
      repr into a document meant to be committed and diffed.

    `_glob_regex` answers match-nothing for the last two, so one matcher removes
    both wrong answers and the interpreter divergence at once.

    `refused` is the walked branch's directories that could not be listed. They are
    judged against `--exclude` HERE for the reason exclusion lives in this loop at
    all: one exclusion rule, applied in one place, means a directory the consumer
    excluded is ignored by exactly the patterns that ignore its files. Only an
    exclusion covering EVERYTHING beneath counts (see `_REFUSED_PROBE`).
    """
    root = target.resolve()
    seen: set[pathlib.Path] = set()
    # `scan --exclude` is applied HERE, in the one match loop, so it reaches every
    # rule kind (`present_when`, `mitigated_when`, `applies_when`) through the one
    # door they all share: a vendored copy the consumer does not run can then
    # neither mitigate nor exhibit a gap. Same `_glob_regex` dialect as the
    # register's own globs, so one pattern means one thing on both sides.
    excludes = [_glob_regex(g) for g in _EXCLUDE_STACK[-1]] if _EXCLUDE_STACK else []
    for rel in refused:
        if not any(rx.match(rel + _REFUSED_PROBE) for rx in excludes):
            _record_refused_dir(target, rel)
    for pattern in globs:
        regex = _glob_regex(pattern)
        for rel in relatives:
            if not regex.match(rel):
                continue
            if excludes and any(rx.match(rel) for rx in excludes):
                continue
            path = target / rel
            if not _is_file_or_unreadable(path):
                continue
            # A SYMLINK may not drag content in from outside the target.
            # `is_file()` follows links, so without this a tracked
            # `escape.py -> ../outside.py` is scanned and its lines are quoted
            # as evidence about a commit that does not contain them; on the
            # walked branch the same commit answered PRESENT 1 with `.git` and
            # PRESENT 0 without, a verdict flip on byte-identical inputs.
            # Resolved-vs-resolved, because a target whose own root is reached
            # through a link (macOS `/var` -> `/private/var`, where `tempfile`
            # puts everything) would otherwise have every one of its files
            # rejected. Settled once per MATCH rather than once per enumerated
            # path because that is strictly cheaper: measured on a non-git copy
            # of this repo against the live 16-record register, guarding during
            # the walk would cost 34 x 83 = 2,822 `resolve()` calls where this
            # loop reaches only 1,826 -- 1.5x cheaper for the same answer,
            # since a file matching no register glob never needs judging.
            try:
                if not path.resolve().is_relative_to(root):
                    continue
            except OSError:
                continue  # unreadable link chain: not a file we can judge
            # `rel` IS `path.relative_to(target)`, since `path` was built as
            # `target / rel`, so the test verdict is judged on it directly.
            if exclude_tests and TEST_PATH_RE.search(rel):
                continue
            seen.add(path)
            if _RELPATH_CACHE_STACK:
                _RELPATH_CACHE_STACK[-1][(target, path)] = rel
    return sorted(seen)


def _relative_posix(target: pathlib.Path, path: pathlib.Path) -> str:
    """`path.relative_to(target).as_posix()`, answered from the scan memo if held.

    Every path `evaluate` reports came out of `_match_globs`, which already held
    its relative string, so inside a scan this is a dict lookup instead of a
    re-derivation per hit (1,727 per self-scan for the locators alone). Outside
    a scan, or for a path the memo never saw, it derives the string exactly as
    the callers did before, so a miss can only cost time, never change a byte.
    """
    if _RELPATH_CACHE_STACK:
        rel = _RELPATH_CACHE_STACK[-1].get((target, path))
        if rel is not None:
            return rel
    return path.relative_to(target).as_posix()


def _tracked_relatives(target: pathlib.Path,
                       tracked: frozenset[pathlib.Path]) -> list[str]:
    """Build the target-relative POSIX path list ONCE per scan, not per call.

    The conversion is pure -- same resolved target, same tracked set, same
    result -- and `_iter_tracked` is called 159 times per self-scan, each
    rebuilding ~307 `relative_to` calls for ~49,000 total. Caching the list
    under `_RELATIVES_CACHE_STACK` (managed by `file_cache_scope`) reduces that
    to ~307 calls total. Outside a scope, the list is computed and returned
    without caching, matching the uncached-by-default contract of `iter_files`.
    """
    root = target.resolve()
    if _RELATIVES_CACHE_STACK:
        frame = _RELATIVES_CACHE_STACK[-1]
        if root in frame:
            return frame[root]
    relatives: list[str] = []
    for path in tracked:
        try:
            relatives.append(path.relative_to(root).as_posix())
        except ValueError:
            continue
    if _RELATIVES_CACHE_STACK:
        _RELATIVES_CACHE_STACK[-1][root] = relatives
    return relatives


def _iter_tracked(target: pathlib.Path, tracked: frozenset[pathlib.Path],
                  globs: list[str], exclude_tests: bool) -> list[pathlib.Path]:
    """Match globs against the tracked paths instead of walking the filesystem.

    Same answer, a fraction of the work. The old order globbed the whole tree
    and only afterwards filtered against the tracked set, so on a git target
    `SKIP_DIRS` was never consulted and the walk descended `.git`, `.venv` and
    every gitignored loop state dir: measured 181,440 yielded paths and 181,477
    `Path.resolve()` calls to arrive at 222 files on a real 229-file target.
    The tracked set is loaded before the first glob, so the information needed
    to skip that walk was already in hand and thrown away.
    """
    return _match_globs(target, _tracked_relatives(target, tracked),
                        globs, exclude_tests)


def _iter_walked(target: pathlib.Path, globs: list[str],
                 exclude_tests: bool) -> list[pathlib.Path]:
    """Fallback for a non-git target: ENUMERATE by walking, then match as usual.

    There is no authoritative "what does this project ship" answer without git,
    so the hand-maintained `SKIP_DIRS` is the best available approximation and it
    prunes the descent rather than filtering matches afterwards. That is the only
    thing this branch decides differently from `_iter_tracked`. Everything after
    enumeration is `_match_globs`, which is where the matching rules live.
    """
    # The target-relative POSIX path is accumulated during the descent, so the
    # match loop needs no `relative_to` call per file and the string it matches is
    # built exactly like the one `_iter_tracked` matches. MEASURED, so it is not a
    # bug fix: the old form handled a relative target such as `.` correctly too.
    relatives: list[str] = []
    refused: list[str] = []
    stack: list[tuple[pathlib.Path, str]] = [(target, "")]
    while stack:
        current, prefix = stack.pop()
        try:
            with os.scandir(current) as entries:
                children = list(entries)
        except OSError:
            # Never abort the scan, but never forget the refusal either: a
            # listing that failed hides every file beneath it, so a non-match
            # over this domain would otherwise read as a clean search. The ROOT
            # (`prefix == ""`) is left to the existing target refusal.
            if prefix:
                refused.append(prefix[:-1])
            continue
        for entry in children:
            # Pruned by NAME on the entry the walk already holds, so a vendored
            # tree costs one stat instead of a full descent. The name test also
            # catches a FILE called `build`, which the previous `parts` filter
            # excluded too: this change is about matching, not about skipping.
            if entry.name in SKIP_DIRS:
                continue
            rel = prefix + entry.name
            if entry.is_dir(follow_symlinks=False):
                # A directory SYMLINK is not descended, which is what the old
                # `Path.glob("**/...")` walk did, and it also bounds a cycle.
                stack.append((pathlib.Path(entry.path), rel + "/"))
            elif _is_file_or_unreadable(entry):
                # `is_file()` FOLLOWS links, as the old walk's did, so an entry
                # whose target lies outside the tree is ENUMERATED here and
                # rejected later by `_match_globs`. Containment is a rule about
                # evidence, separate from enumeration, and settling it there
                # per match rather than here per walked path is 1.5x cheaper on
                # the same answer -- `_match_globs` carries the measurement.
                relatives.append(rel)
    return _match_globs(target, relatives, globs, exclude_tests,
                        refused=tuple(sorted(refused)))


#: One memoised enumeration: `(target as given, globs as asked, exclude_tests)`.
_FileDomainKey = tuple[str, tuple[str, ...], bool]

#: Enumeration frames, innermost last. A STACK for the same reason
#: `_READ_CACHE_STACK` is one: a nested scan is a DIFFERENT scan, so it gets its
#: own snapshot, and leaving it must leave the enclosing scan's snapshot intact.
_FILE_CACHE_STACK: list[dict[_FileDomainKey, list[pathlib.Path]]] = []

#: Target-relative path list frames, innermost last. The tracked-to-relative
#: conversion is pure -- same target, same tracked set, same result -- but was
#: recomputed on every `_iter_tracked` call (~49,000 `relative_to` calls per
#: scan). This stack gives it the scan lifetime `file_cache_scope` manages.
_RELATIVES_CACHE_STACK: list[dict[pathlib.Path, list[str]]] = []

#: Per-path relative-string frames, innermost last, keyed `(target as given,
#: path)` because one path is a different relative string under a different
#: target. Written by `_match_globs` for each path it publishes and read by
#: `_relative_posix`; scan lifetime only, for the reason `file_cache_scope` gives.
_RELPATH_CACHE_STACK: list[dict[tuple[pathlib.Path, pathlib.Path], str]] = []

#: `scan --exclude` globs per scan frame, innermost last. Frame-scoped like the
#: caches beside it, so an exclusion can never outlive the scan that asked for it
#: and leak into a later scan's verdicts.
_EXCLUDE_STACK: list[tuple[str, ...]] = []

#: Files left out of every rule per scan frame, innermost last: radar's OWN scan
#: documents found in the target (`_skip_in_scope`). Applied by `_rule_domain`, after
#: the memo, so a cached domain is never a filtered one -- the lockfile precedent.
_SKIP_STACK: list[set[pathlib.Path]] = []

#: Directories a non-git walk could not list, per frame innermost last, keyed by
#: the target AS GIVEN (the `iter_files` key convention) and holding target-relative
#: POSIX paths, so no absolute path can ever reach a reason string. Pushed by
#: `file_cache_scope` beside the domain memo it must outlive: a memoised domain is
#: answered WITHOUT re-walking, so the refusal has to be remembered for exactly as
#: long as the domain that omitted it. `_refused_frame` supplies a fresh frame
#: outside any scan, where every leaf rule walks again anyway.
_REFUSED_DIR_STACK: list[dict[pathlib.Path, set[str]]] = []

#: Two components below the refused directory, so an exclusion counts as covering
#: it only if it covers EVERYTHING beneath: `sub/**` and `**` match the probe,
#: while `sub/*` (one level) and `sub/*.py` (one suffix) do not, and those leave
#: the refusal counted -- the fail-closed direction. NUL cannot occur in a real
#: path name, so the probe can never collide with an entry the walk listed.
_REFUSED_PROBE = "/\0/\0"


def _record_refused_dir(target: pathlib.Path, rel: str) -> None:
    """Remember that the walk could not list `target / rel`.

    Called by `_match_globs` only after `scan --exclude` has been weighed, so the
    one exclusion rule stays in the one match loop. A no-op with no frame open,
    like the other frame writers.
    """
    if _REFUSED_DIR_STACK:
        _REFUSED_DIR_STACK[-1].setdefault(target, set()).add(rel)


@contextlib.contextmanager
def _refused_frame() -> Iterator[dict[pathlib.Path, set[str]]]:
    """The open scan's refused-directory frame, or a fresh one for this call only.

    The `_unreadable_frame` shape: inside a scan the scan's frame is reused, never
    shadowed, because a memo hit skips the walk that would re-record a refusal;
    outside one, nothing is memoised, so one leaf rule's own walk sees it all.
    """
    if _REFUSED_DIR_STACK:
        yield _REFUSED_DIR_STACK[-1]
        return
    frame: dict[pathlib.Path, set[str]] = {}
    _REFUSED_DIR_STACK.append(frame)
    try:
        yield frame
    finally:
        _REFUSED_DIR_STACK.pop()


def _leaf_domain(rule: dict, target: pathlib.Path,
                 exclude_tests: bool) -> tuple[list[pathlib.Path], int]:
    """`_rule_domain`, plus how many directories its walk could not list.

    The COARSE rule, deliberately: every refused directory counts toward every
    walked domain, whatever the glob, because a directory outside `SKIP_DIRS` is
    not known to be irrelevant and narrowing by glob would be one more matcher that
    could be subtly wrong in the fail-open direction. A git target never walks, so
    its count is always 0 and its tracked-file path is untouched.
    """
    with _refused_frame() as refused:
        files = _rule_domain(rule, target, exclude_tests)
        return files, len(refused.get(target, ()))


def _skip_in_scope(paths: list[pathlib.Path]) -> None:
    """Leave `paths` out of every rule for the rest of the open `file_cache_scope`.

    A no-op with no scope open, like the `--exclude` globs that ride the same frame.
    """
    if _SKIP_STACK:
        _SKIP_STACK[-1].update(paths)


@contextlib.contextmanager
def file_cache_scope(
        exclude: tuple[str, ...] = ()) -> Iterator[dict[_FileDomainKey, list[pathlib.Path]]]:
    """Memoise `iter_files` for the duration of ONE scan, then forget everything.

    The other half of the iteration that memoised the DECODE beside this and left
    the ENUMERATION per-rule, and it is the same two arguments. Cost: a domain is
    re-derived once per rule that asks for it -- measured on this repo as its own
    target, 38 calls resolve to 11 distinct keys, so 27 of 38 (71%) re-derive a
    list already in hand and one key is asked 18 times. Coherence: two rules
    asking the same question of one tree must receive one answer, and a writer
    touching the tree mid-scan is not hypothetical when this verb is pointed at a
    live agent checkout.

    The lifetime is the SCAN, not the process, for the reason `read_cache_scope`
    states in full: a process-lifetime enumeration answers a LATER scan from a
    tree that has since changed, and a wrong answer costs more here than a
    redundant walk. `_TRACKED_CACHE` above is process-lifetime and that asymmetry
    is a known open roadmap item; this scope deliberately does not extend it.

    A separate stack rather than a widened `read_cache_scope`: the two memoise
    different questions under differently-shaped keys, and that scope publishes a
    decode-specific contract its own tests patch BY NAME. `scan()` enters both on
    one line, so one scan still holds exactly one snapshot of each kind.

    `exclude` is the scan's `--exclude` globs, held for the same lifetime. It rides
    THIS scope rather than the `_FileDomainKey` because every domain in one frame is
    answered under one exclusion, so the key needs no new dimension, and a fresh
    frame per scope means no cached domain is ever handed across exclusions.
    """
    frame: dict[_FileDomainKey, list[pathlib.Path]] = {}
    _FILE_CACHE_STACK.append(frame)
    _RELATIVES_CACHE_STACK.append({})
    _RELPATH_CACHE_STACK.append({})
    _EXCLUDE_STACK.append(tuple(exclude))
    _SKIP_STACK.append(set())
    _REFUSED_DIR_STACK.append({})
    try:
        yield frame
    finally:
        # Pop rather than clear, and in `finally`: an exception raised mid-scan
        # must not leave a frame open for the next scan to answer from.
        _FILE_CACHE_STACK.pop()
        _RELATIVES_CACHE_STACK.pop()
        _RELPATH_CACHE_STACK.pop()
        _EXCLUDE_STACK.pop()
        _SKIP_STACK.pop()
        _REFUSED_DIR_STACK.pop()


def _enumerate_files(target: pathlib.Path, globs: list[str],
                     exclude_tests: bool) -> list[pathlib.Path]:
    """Resolve globs under target, restricted to what the project ships.

    Two branches, chosen by whether the target is a git repo, because the two
    cases have different authoritative answers to "which files COUNT": git names
    what the project ships, and without git the walk plus `SKIP_DIRS` is the best
    approximation of it. They differ in ENUMERATION only -- both then match the
    same register pattern with the same `_glob_regex`, because a glob dialect
    that depends on whether the target is a repository is a wrong answer, not a
    deliberate split.
    """
    tracked = tracked_files(target)
    if tracked is not None:
        return _iter_tracked(target, tracked, globs, exclude_tests)
    return _iter_walked(target, globs, exclude_tests)


def _memoised_domain(frame: dict[_FileDomainKey, list[pathlib.Path]],
                     target: pathlib.Path, globs: list[str],
                     exclude_tests: bool) -> list[pathlib.Path]:
    """The frame's OWN list for one domain, a multi-glob one assembled per glob.

    Recurses so that a glob asked for by many rules is MATCHED once per scan rather
    than once per set that mentions it. Measured on this repo as its own target
    against the committed register: one `radar scan` asks for 68 distinct glob sets
    spanning 675 glob mentions, which resolve to only 159 distinct
    `(target, one glob, exclude_tests)` triples -- 4.25x fewer glob passes.

    The prize is stated as that COUNT and never as seconds, the doctrine
    `tools/scan_cost.py` already carries, because the two disagree: splitting a set
    into its globs RAISES `_enumerate_files` calls from 88 to 159, and the per-call
    regex saving was measured at 1.5% of an 11.6s scan when the target-relative path
    list was rebuilt on every call. That per-call fixed cost is now hoisted into
    `_tracked_relatives`, cached under `_RELATIVES_CACHE_STACK` for the scan lifetime,
    so `target.resolve()` and the `relative_to` loop run once rather than 159 times.

    The base case is a set of at most ONE glob, where the set key IS its own per-glob
    key: a single-glob ask therefore stores exactly one entry and enumerates exactly
    once, which is the shape every pin in `tests/test_file_cache_unit.py` asserts.

    Returns the frame's own list rather than a copy: `iter_files` is the sole caller
    and it owns the copy that keeps a snapshot from being aliased by a consumer.
    Copying here would cost one list per glob per set and buy nothing, and the union
    loop below only READS what it is handed.
    """
    key: _FileDomainKey = (str(target), tuple(globs), exclude_tests)
    if key in frame:
        return frame[key]
    if len(globs) <= 1:
        frame[key] = _enumerate_files(target, globs, exclude_tests)
        return frame[key]
    # `set` then `sorted` is not a normalisation choice, it is a REPRODUCTION of what
    # `_match_globs` does across its own glob loop -- it accumulates every match into
    # a `set` and returns `sorted(seen)` -- and that is exactly why the union of the
    # per-glob domains IS the set's domain. `tests/test_iter219_domain_union_unit.py`
    # carries the identity over every glob set the committed register asks for.
    union: set[pathlib.Path] = set()
    for glob in globs:
        union.update(_memoised_domain(frame, target, [glob], exclude_tests))
    frame[key] = sorted(union)
    return frame[key]


def iter_files(target: pathlib.Path, globs: list[str],
               exclude_tests: bool = False) -> list[pathlib.Path]:
    """`_enumerate_files`, memoised if and only if a `file_cache_scope()` is open.

    Uncached by default on purpose, exactly as `_read` is: this is a public entry
    point, and a caller reaching it outside a scan must see the tree as it is now.

    THE KEY CARRIES `exclude_tests` because dropping it is a fail-open, not a
    tidier cache. Measured on this repo: of the 8 distinct glob sets one scan
    asks for, 3 are asked under BOTH values, and all 3 answer DIFFERENTLY -- 73
    files against 15, 73 against 15, and 90 against 32. A globs-only key would
    hand the 15-file domain to a rule that asked for 73, so a mitigation rule
    could search a domain its own `present_when` sibling had already narrowed,
    which is the fail-open this module's header forbids arriving through a cache
    instead of through a bad rule. It is also what explains the discrepancy an
    earlier measurement left open: 38 calls are 11 keys but only 8 glob sets.

    The target is keyed AS GIVEN, unresolved, for the reason `_read` documents:
    two spellings of one directory miss each other, which costs one redundant
    enumeration and can never return another target's files -- the safe direction
    for a cache in a tool whose whole value is that its verdicts are honest.

    The globs are still keyed in the ORDER ASKED and are neither sorted nor deduped,
    and the SET-LEVEL key remains this function's API: two rules asking for the same
    globs in different orders get their own entry, and a consumer reading the frame
    sees the question it asked. Normalising that key would buy a few more hits by
    ASSERTING through the key that order and repetition cannot change the answer, and
    a key that encodes an invariant belonging to another function starts answering
    wrongly the day that function changes, silently.

    What changed is the ASSEMBLY behind that key, not the key: a multi-glob domain is
    now built by `_memoised_domain` as the union of its per-glob domains, memoised in
    the same frame under the same key type, so the invariant is no longer argued in
    this docstring but EXERCISED on every ask and asserted over every glob set the
    committed register holds by `tests/test_iter219_domain_union_unit.py`. The union
    is an internal step: it adds per-glob entries beside the set entry and removes
    none, so the cost of not normalising the key is now one dictionary entry instead
    of a redundant enumeration.
    """
    if not _FILE_CACHE_STACK:
        return _enumerate_files(target, globs, exclude_tests)
    frame = _FILE_CACHE_STACK[-1]
    cached = _memoised_domain(frame, target, globs, exclude_tests)
    # A FRESH list on every hand-out, including the first, so the snapshot is
    # never aliased by a caller. `evaluate` slices this list today, but a caller
    # that sorted or truncated it in place would silently narrow the domain of
    # every later rule asking the same question -- the same fail-open one layer
    # down, arriving through an aliased list rather than through a bad rule.
    # A shallow copy suffices: `pathlib.Path` is immutable. It is taken for BOTH key
    # kinds, because a single-glob ask is answered from the very entry a later
    # multi-glob union will read.
    return list(cached)


#: Read frames, innermost last. A STACK rather than one dict because the scope
#: has to nest: an inner scan is a DIFFERENT scan, so it gets its own snapshot,
#: and leaving it must leave the enclosing scan's snapshot intact.
_READ_CACHE_STACK: list[dict[pathlib.Path, str | None]] = []

#: Folded (lower-cased) text frames, innermost last, one frame per open scan, and
#: kept SEPARATE from the read frames rather than added as a second value inside
#: them. `read_cache_scope()` yields its read frame to the caller, so widening that
#: object would change a published shape to buy an internal optimisation. One scope
#: owns both stacks, which is what keeps a fold from outliving the scan that made it.
_FOLD_CACHE_STACK: list[dict[pathlib.Path, str]] = []

#: Paths whose read raised `OSError`, innermost frame last. A SIDE channel rather
#: than a new value in the read frame, for two reasons: the read frame is yielded
#: to callers and stores a bare `None` for every skip cause, and `_read` is a
#: published `str | None` seam. Without it the cause died in the cache -- the first
#: rule to read an unreadable file knew why it got `None`, and every later rule
#: answered from a cached `None` it could not tell from an oversized file.
#: `read_cache_scope` pushes and pops one frame per scan beside the read frame;
#: `_unreadable_frame` supplies a short-lived one to a caller outside any scan.
_UNREADABLE_STACK: list[set[pathlib.Path]] = []

#: Prefilter answers, innermost frame last: per path, each literal already tested
#: against that path's fold maps to the bool `literal in folded` returned. A
#: literal such as `def` is asked of one file once per rule that reaches it, so
#: without this a scan repeats the same substring search many times over --
#: measured at iter 376 on this repo, 341,444 tests answering 189,029 distinct
#: (path, literal) questions. Keyed on the path for the reason `_folded` is: the
#: SAME scope memoises the read, so inside one scan a path has exactly one text
#: and therefore one fold. Pushed and popped beside the other frames.
_LITERAL_HIT_STACK: list[dict[pathlib.Path, dict[str, bool]]] = []

#: Word-run indexes, innermost frame last: per path, the `\0`-joined distinct
#: `\w+` runs of that path's fold, in first-appearance order. A pure-word literal
#: such as `def` that MISSES a file has to scan the whole fold to say so, and 80%
#: of the prefilter's questions are pure-word -- measured at iter 453 on this
#: repo, 286,020 distinct questions costing 1.96 s, against 1.04 s answered here
#: from an index about 4x smaller than the folds it summarises. Keyed on the path
#: for the reason `_folded` is: the SAME scope memoises the read, so a path has one
#: fold here and therefore one index. Pushed and popped beside the other frames.
_WORD_INDEX_STACK: list[dict[pathlib.Path, str]] = []

#: First-match answers, innermost frame last: `(pattern, path)` maps to the line
#: of that pattern's first match in that path's text, or None for "no match".
#: Twin rules (a mitigation and its `content_absent` twin over the same globs)
#: and shared patterns ask the same question of the same file -- measured at
#: iter 405 on this repo, 639 repeated passes per `scan .`. Exact for the reason
#: `_folded` is: the SAME scope memoises the read, so a path has one text here,
#: and every arm `evaluate` may take is a pure function of (pattern, text).
_FIRST_MATCH_STACK: list[dict[tuple[str, pathlib.Path], int | None]] = []


@contextlib.contextmanager
def read_cache_scope() -> Iterator[dict[pathlib.Path, str | None]]:
    """Memoise `_read` for the duration of ONE scan, then forget everything.

    Two reasons the lifetime is a scan rather than the process. Cost: a content
    rule is evaluated per (rule, file) pair, so one file was decoded once per
    rule that reached it -- measured on a real 231-file target, 4,461 decodes
    covering 226 distinct files, the hottest three decoded 32 times each.
    Coherence: two rules reading one file could otherwise observe two different
    versions of it if a writer touched the tree mid-scan, and a live agent tree
    is exactly what this verb is pointed at.

    A process-lifetime cache would fix the cost and buy the opposite defect --
    a later scan answering from a file that has since changed. So the SCOPE is
    the invalidation: there is deliberately no mtime, size or hash check here,
    because an invalidation rule is a thing that can be subtly wrong, and a
    wrong answer in this tool costs more than a redundant read.
    """
    frame: dict[pathlib.Path, str | None] = {}
    _READ_CACHE_STACK.append(frame)
    _FOLD_CACHE_STACK.append({})
    _UNREADABLE_STACK.append(set())
    _LITERAL_HIT_STACK.append({})
    _WORD_INDEX_STACK.append({})
    _FIRST_MATCH_STACK.append({})
    try:
        yield frame
    finally:
        # Pop rather than clear, and in `finally`: an exception raised mid-scan
        # must not leave a frame open for the next scan to answer from.
        #
        # Both frames are popped by the SAME `finally`, so the fold cache has
        # exactly the lifetime argued for above and a later scan can never answer
        # from a fold of a file that has since changed. Pushing them together and
        # popping them together is what makes that a structural property of the
        # scope rather than a rule a future caller has to remember.
        _READ_CACHE_STACK.pop()
        _FOLD_CACHE_STACK.pop()
        _UNREADABLE_STACK.pop()
        _LITERAL_HIT_STACK.pop()
        _WORD_INDEX_STACK.pop()
        _FIRST_MATCH_STACK.pop()


def _decode(path: pathlib.Path) -> str | None:
    """Read one file as text, or None if it cannot contribute to a scan.

    `None` is a VALUE, not a failure: an oversized, unreadable or non-UTF-8
    file simply has no scannable text, and the caller skips it rather than
    failing the scan over it.
    """
    try:
        if path.stat().st_size > MAX_FILE_BYTES:
            return None
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return None
    except OSError:
        # Still a `None` VALUE, but the one cause that is remembered: these bytes
        # exist and were never seen. Recorded HERE, at the only real read, so the
        # memo in `_read` can return its cached `None` and the cause still holds.
        if _UNREADABLE_STACK:
            _UNREADABLE_STACK[-1].add(path)
        return None


@contextlib.contextmanager
def _unreadable_frame() -> Iterator[set[pathlib.Path]]:
    """The open scan's unreadable-path frame, or a fresh one for this call only.

    A content rule can be evaluated outside any scan (`run_check` is public), and
    there `_read` is uncached, so every read reaches `_decode` again and a frame
    that lives for one rule evaluation sees every cause it needs. Inside a scan the
    SCAN'S frame is reused, never shadowed: shadowing it would lose the cause for
    exactly the cached reads the frame exists to serve.
    """
    if _UNREADABLE_STACK:
        yield _UNREADABLE_STACK[-1]
        return
    frame: set[pathlib.Path] = set()
    _UNREADABLE_STACK.append(frame)
    try:
        yield frame
    finally:
        _UNREADABLE_STACK.pop()


def _read(path: pathlib.Path) -> str | None:
    """`_decode`, memoised if and only if a `read_cache_scope()` is open.

    Uncached by default on purpose: `run_check` is a public entry point, and a
    caller reaching it outside a scan must see the file as it is now.

    The key is the path AS GIVEN, unresolved. Two spellings of one file
    therefore miss each other, which costs one redundant decode and can never
    return another file's text -- the safe direction for a cache in a tool
    whose whole value is that its verdicts are honest. `None` is stored like
    any other value, so an oversized or undecodable file is stat'ed and decoded
    once per scan instead of once per rule.
    """
    if not _READ_CACHE_STACK:
        return _decode(path)
    frame = _READ_CACHE_STACK[-1]
    if path in frame:
        return frame[path]
    text = _decode(path)
    frame[path] = text
    return text


def _folded(path: pathlib.Path, text: str) -> str:
    """`text.lower()`, memoised if and only if a `read_cache_scope()` is open.

    The fold serves the mandatory-literal prefilter in `evaluate`, which tests
    membership against lower-cased text. A content rule is evaluated per (rule,
    file) pair, so without memoisation one file is folded once per rule that
    reaches it and a scan pays for the same allocation many times over -- the same
    cost shape, and the same fix, as the decode `_read` memoises.

    Keyed on the path alone rather than on the text, which is sound only because
    the read is memoised by the SAME scope: inside one scan a path has exactly one
    text, so a path key cannot hand back the fold of another version of the file.

    Uncached by default for the reason `_read` is: outside a scan there is no key
    at all, the fold is computed and discarded, and the cache stays an
    optimisation rather than a precondition. `evaluate` answers identically with
    no scope open, only slower.
    """
    if not _FOLD_CACHE_STACK:
        return text.lower()
    frame = _FOLD_CACHE_STACK[-1]
    if path in frame:
        return frame[path]
    folded = text.lower()
    frame[path] = folded
    return folded


def _literal_hits(path: pathlib.Path) -> dict[str, bool] | None:
    """The open scan's prefilter answers for `path`, or None outside any scan.

    None means "do not memoise": outside a scope there is no read memo, so a
    path key could pair one answer with a later, different text. The caller then
    tests every literal directly, which answers identically, only slower.
    """
    if not _LITERAL_HIT_STACK:
        return None
    return _LITERAL_HIT_STACK[-1].setdefault(path, {})


def _first_matches() -> dict[tuple[str, pathlib.Path], int | None] | None:
    """The open scan's first-match memo, or None outside any scan.

    None means "do not memoise", for the reason `_literal_hits` gives: with no
    read memo a path key could pair one answer with a later, different text.
    """
    if not _FIRST_MATCH_STACK:
        return None
    return _FIRST_MATCH_STACK[-1]


#: One maximal run of word characters. The SAME pattern both builds the word
#: index and decides which literals it may answer: the equivalence argued in
#: `_search` holds only if "word character" means one thing on both sides, so
#: there is deliberately no second spelling (`str.isalnum`, `isidentifier`) of it.
_WORD_RUN_RE = re.compile(r"\w+")


def _build_word_index(folded: str) -> str:
    r"""The distinct `\w+` runs of `folded`, joined by `\0`, first appearance first.

    `dict.fromkeys` rather than `set` so the index is a pure function of the fold
    and never of `PYTHONHASHSEED`; deduplication is where the size win comes
    from, since a source file repeats the same identifiers on most lines. A
    module-level function so tests can count builds through it.
    """
    return "\0".join(dict.fromkeys(_WORD_RUN_RE.findall(folded)))


def _word_index(path: pathlib.Path, folded: str) -> str | None:
    """The open scan's word index for `path`, built once, or None outside any scan.

    None means "do not use one", for the reason `_literal_hits` gives: with no
    read memo a path key could pair one index with a later, different text, and
    building an index for a single question would cost more than the search it
    replaces. The caller then searches the fold, which answers identically.
    """
    if not _WORD_INDEX_STACK:
        return None
    frame = _WORD_INDEX_STACK[-1]
    index = frame.get(path)
    if index is None:
        index = frame[path] = _build_word_index(folded)
    return index


def _search(folded: str, literal: str, words: str | None) -> bool:
    r"""`literal in folded`, searched in the word index when that is EQUAL.

    Equal, not approximate, for a literal that is one `\w+` run in full: every
    character of it is a word character, so any occurrence in `folded` lies
    inside ONE maximal run, and that run is in the index. Conversely the `\0`
    separator is not a word character, so no occurrence in the index can span
    two runs and invent a match the fold does not have. Every other literal --
    empty, or holding a space, punctuation or `\0` -- may span runs, so it is
    searched in the full fold exactly as before.
    """
    if words is not None and _WORD_RUN_RE.fullmatch(literal):
        return literal in words
    return literal in folded


def _contains(folded: str, literal: str, hits: dict[str, bool] | None,
              words: str | None = None) -> bool:
    """`literal in folded`, answered from `hits` when this scan already asked."""
    if hits is None:
        return _search(folded, literal, words)
    answer = hits.get(literal)
    if answer is None:
        answer = hits[literal] = _search(folded, literal, words)
    return answer


def _scope_note(globs: list[str], pattern: str | None = None) -> LocationNote:
    """Describe an ABSENCE in actionable terms: what was searched, and for what.

    An absent pattern has no file:line, so returning an empty location list makes
    the finding unactionable. Naming the searched scope lets a reader disagree
    with the check instead of merely distrusting it.
    """
    scope = ", ".join(globs[:4])
    if pattern:
        return LocationNote(f"(no match) searched {scope} for /{pattern}/")
    return LocationNote(f"(no files) searched {scope}")


def _rank_locations(code_hits: list[str], test_hits: list[str]) -> list[str]:
    """Code before tests, capped, with the suppressed remainder named.

    A lexical signature match in a test file is real but rarely where a reader
    should start, and on a repo with a large suite the test hits crowd out every
    line of code that actually runs. Ranking is honest only if the reader can
    see what was dropped, so the remainder is reported rather than silently cut.
    """
    ranked = code_hits + test_hits
    shown = ranked[:MAX_LOCATIONS]
    hidden = len(ranked) - len(shown)
    if not hidden:
        return shown
    # Derive the test count from the boundary rather than re-guessing from the
    # string: code_hits come first, so everything past max(shown, code) is a test.
    in_tests = len(ranked) - max(len(shown), len(code_hits))
    note = f"(+{hidden} more match{'es' if hidden != 1 else ''}"
    if in_tests > 0:
        note += f", {in_tests} in test files"
    return shown + [LocationNote(note + ")")]


_COMPILE_CACHE: dict[tuple[str, int], re.Pattern[str]] = {}


def _memo_compile(pattern: str, flags: int = 0) -> re.Pattern[str]:
    """Compile-once memo keyed on `(pattern, flags)`.

    Record validation calls this directly to prime the memo at load time, so a
    scan never compiles a validated pattern twice. It is deliberately NOT the
    `_cached_compile` seam: tests count that seam's calls as the scan's own
    regex passes, and load-time priming must not show up in that count.
    """
    key = (pattern, flags)
    cached = _COMPILE_CACHE.get(key)
    if cached is not None:
        return cached
    compiled = re.compile(pattern, flags)
    _COMPILE_CACHE[key] = compiled
    return compiled


def _cached_compile(pattern: str, flags: int = 0) -> re.Pattern[str]:
    """The scan's compile seam: every scan-time regex pass goes through here."""
    return _memo_compile(pattern, flags)


def _rule_domain(rule: dict, target: pathlib.Path,
                 exclude_tests: bool) -> list[pathlib.Path]:
    """The files one leaf rule searches: `iter_files`, minus swept-in lockfiles
    exactly where a lockfile could only ever LOWER the verdict.

    Two places, and only two:

    * a MITIGATION (`exclude_tests`, so every node under `mitigated_when`): a
      lockfile credited as evidence makes generated dependency data read as a
      gate, which is a false ABSENT -- the claim of safety;
    * any `content_absent` rule: there a lockfile spelling the vocabulary can
      only SUPPRESS a signature. GAP-016 pairs its mitigation with a
      `content_absent` twin over the same globs, so filtering the mitigation
      alone measured MANUAL rc 0 -- still a passing gate on an exhibiting target.

    A `content_matches`, `file_exists` or `file_absent` SIGNATURE rule keeps
    every lockfile: dropping one there could hide a signature, the fail-open.
    `iter_files` is reached through its module-global name with its published
    three-argument call, so `tools/scan_cost.py`'s census wrapper still sees
    exactly one ask per rule.
    """
    files = iter_files(target, rule["globs"], exclude_tests)
    if _SKIP_STACK and _SKIP_STACK[-1]:
        # Radar's own output (scan documents, prd hand-offs) is prose about the
        # register, never code that runs, so it may neither mitigate nor exhibit:
        # dropped for EVERY rule.
        files = [path for path in files if path not in _SKIP_STACK[-1]]
    if exclude_tests or rule.get("kind") == "content_absent":
        files = _drop_wildcard_lockfiles(target, files, rule["globs"])
        return _drop_wildcard_prose(target, files, rule["globs"])
    return files


def evaluate(rule: dict, target: pathlib.Path,
             exclude_tests: bool = False, *,
             boolean_only: bool = False) -> RuleHit:
    """Evaluate one rule against a target directory.

    An unknown rule kind raises: silently returning False would be the
    fail-open failure this module exists to prevent.

    `exclude_tests` is set when evaluating a MITIGATION. It propagates through
    every nested combinator, because a mitigation credited from test text is a
    false negative and a false negative here reads as safety.

    `RuleHit.truncated_files` propagates the same way and for the same reason: a
    content rule whose domain `MAX_SCAN_FILES` cut answers over a PREFIX of that
    domain, and a combinator that dropped the fact would let the composite claim
    a completeness none of its parts had.

    `boolean_only` is set by a caller that provably DISCARDS
    `RuleHit.locations`, and all it licenses is the guarded exit
    `content_absent` already takes: a `content_matches` node leaves its file
    loop once its own boolean can no longer change. It is KEYWORD-ONLY so it can
    never be mistaken for the positionally passed `exclude_tests` in a recursive
    call. This table is the entire safety argument, and it is exhaustive -- a
    True anywhere else would truncate a list a reader acts on:

    * `not` -> True for its inner rule, unconditionally. Its own return is
      `RuleHit(not matched, [], ...)`, so those locations are thrown away one
      line later whatever the inner rule computed.
    * `run_check`'s `applies_when` -> True. It is read only through
      `RuleHit.__bool__` and the `unreadable_files` count, so no location escapes.
    * `any_of` / `all_of` -> the CALLER'S value, unchanged. They only forward
      locations upward, so they discard exactly when their caller discards.
    * `present_when` / `mitigated_when` -> nothing. Both publish their locations
      into a `CheckOutcome` that a reader opens, so a short list there would
      silently break the code-before-test ranking.

    Only `locations` can differ under the flag, and that is by construction
    rather than by care -- this propagation shape has already produced one
    fail-open in this module, so it is not enough for the flag to look safe.
    `matched` is monotone in the content loop (`found` reads
    `bool(code_hits or test_hits)` and nothing is ever removed from either), and
    `truncated_files` is derived from the domain size BEFORE the loop, so neither
    the verdict nor the completeness signal can move when the loop stops early.
    """
    kind = rule.get("kind")

    if kind == "any_of":
        locations: list[str] = []
        matched = False
        # `max` over the sub-rules ACTUALLY evaluated. A combinator that dropped
        # this would let a capped sub-rule launder its incompleteness into a
        # clean-looking composite answer, which is the same fail-open one level up.
        truncated = 0
        skipped = 0
        unreadable = 0
        dirs = 0
        for sub in rule.get("rules", []):
            # `boolean_only` forwarded, never invented: this combinator hands its
            # sub-rules' locations straight up, so it discards them exactly when
            # its own caller does.
            hit = evaluate(sub, target, exclude_tests, boolean_only=boolean_only)
            truncated = max(truncated, hit.truncated_files)
            skipped = max(skipped, hit.skipped_files)
            unreadable = max(unreadable, hit.unreadable_files)
            dirs = max(dirs, hit.unreadable_dirs)
            if hit.matched:
                matched = True
                locations.extend(hit.locations)
        return RuleHit(matched, locations, truncated, skipped, unreadable, dirs)

    if kind == "all_of":
        subs = rule.get("rules", [])
        if not subs:
            raise ValueError("all_of with no sub-rules is vacuously true; forbidden")
        locations = []
        truncated = 0
        skipped = 0
        unreadable = 0
        dirs = 0
        for sub in subs:
            hit = evaluate(sub, target, exclude_tests, boolean_only=boolean_only)
            # Accumulated BEFORE the short circuit: the sub-rule that failed was
            # evaluated, so if the cap cut its domain the composite `False` rests
            # on an incomplete search and must say so.
            truncated = max(truncated, hit.truncated_files)
            skipped = max(skipped, hit.skipped_files)
            unreadable = max(unreadable, hit.unreadable_files)
            dirs = max(dirs, hit.unreadable_dirs)
            if not hit.matched:
                return RuleHit(False, [], truncated, skipped, unreadable, dirs)
            locations.extend(hit.locations)
        return RuleHit(True, locations, truncated, skipped, unreadable, dirs)

    if kind == "not":
        inner = rule.get("rule")
        if inner is None:
            raise ValueError("not requires a 'rule'")
        # `boolean_only=True` UNCONDITIONALLY, and the line below is the proof
        # rather than a promise: this branch returns `[]`, so whatever list the
        # inner rule built is discarded here no matter who called `not`.
        hit = evaluate(inner, target, exclude_tests, boolean_only=True)
        # Negation flips the BOOLEAN, never the completeness: a search that read
        # part of its domain is equally partial whichever way its answer is read.
        return RuleHit(not hit.matched, [], hit.truncated_files,
                       hit.skipped_files, hit.unreadable_files, hit.unreadable_dirs)

    if kind in ("file_exists", "file_absent"):
        files, dirs = _leaf_domain(rule, target, exclude_tests)
        found = bool(files)
        if kind == "file_exists":
            return RuleHit(found, [_relative_posix(target, p) for p in files[:10]],
                           unreadable_dirs=dirs)
        # An absence has no line to point at, but it does have a searched scope.
        # Naming that scope is what makes the finding actionable.
        return RuleHit(not found, [_scope_note(rule["globs"])] if not found else [],
                       unreadable_dirs=dirs)

    if kind in ("content_matches", "content_absent"):
        try:
            regex = _cached_compile(rule["pattern"], re.MULTILINE)
        except re.error as exc:
            raise ValueError(f"invalid pattern {rule.get('pattern')!r}: {exc}") from exc
        code_hits: list[str] = []
        test_hits: list[str] = []
        files, dirs = _leaf_domain(rule, target, exclude_tests)
        # The slice below is the iterable of the read/regex loop, so the cap bounds
        # the dominant cost of a scan. What it does not do is stay quiet about it:
        # the files past the cap go UNREAD, so a non-match here is a fact about a
        # PREFIX of the domain, and the total is carried out for `run_check` to
        # weigh. Reads stay the first `MAX_SCAN_FILES` in the existing order, so
        # no file that is read today becomes unread.
        #
        # The size is NAMED rather than compared inline as a length call against
        # an upper-case constant, and that is not style. This tool scans ITSELF,
        # and that exact shape is a token in GAP-014's mitigation vocabulary, so
        # the inline form credits this tree with artifact-shape validation it
        # does not implement and turns its own GAP-014 verdict from MANUAL into
        # ABSENT -- a false safety claim of precisely the class the truncation
        # branch below exists to prevent. Measured: the inline form moves
        # `radar scan .` by two verdicts. Keep it named.
        domain_size = len(files)
        truncated = domain_size if domain_size > MAX_SCAN_FILES else 0
        # Proved ONCE per rule evaluation, because a mandatory-literal set is a
        # property of the pattern and not of any file. `None` means the extractor
        # could not prove one, and `None` is the fail-open-proof default: it skips
        # nothing, so every file under an unprovable pattern still pays its regex
        # pass and can never lose a verdict to this optimisation.
        #
        # The name is looked up as a module global at CALL time, which is this
        # repo established seam convention: a test substitutes the extractor to
        # prove that a skip is this guard decision rather than an accident
        # somewhere in the regex path.
        #
        # A DNF, not a flat set: the accessor proves ALL mandatory runs of each
        # alternative, so `\s+git\s+push\b` skips a file missing EITHER `git`
        # or `push` where a flat set could only ever test the longer one.
        literal_sets = required_literal_sets(rule["pattern"])
        # The ASCII refinement of the DNF above, proved ONCE per rule for the same
        # reason: which runs a pattern has is a property of the PATTERN. Consulted
        # per file only behind `is_ascii`, and only AFTER the seam above has
        # admitted the file -- so a seam substituted with an impossible literal
        # still skips every file, and a seam substituted with `None` still runs
        # every regex pass, exactly as before this refinement existed.
        ascii_sets = _required_literal_sets_ascii(rule["pattern"])
        # Decided ONCE per rule evaluation for exactly the reason above it: which
        # pattern text runs is a property of the PATTERN, not of any file, and this
        # loop is the cost term the substitution exists to shrink, so classifying
        # per file would spend part of the saving on computing it. `None` is the
        # fail-open default -- it declines the substitution and the ORIGINAL pattern
        # over the RAW text is what runs, so an unclassifiable pattern can never
        # cost a verdict.
        #
        # Reached as a module GLOBAL at call time, the same seam convention
        # `required_literal_sets` above already follows: a test substitutes a
        # classifier that returns `None` and renders a byte-identical scan, which is
        # what proves the routing below IS this decision rather than an accident.
        #
        # Compiling the rewritten text needs no `re.error` guard of its own. Its
        # BODY is the body the compile above already accepted with only `A-Z`
        # literals lowered (a range lowers only when both ends are `A-Z`, so it
        # stays ordered), and the flags are that same body's leading group(s) or
        # whole-span scoped group, minus `i`; `x` is excluded from the accepted
        # flags, so no edit this classifier makes changes how a character PARSES.
        # The clause gate's terms, proved ONCE per rule evaluation for the same
        # reason as everything above: they are a property of the PATTERN, and the
        # loop below is the cost they exist to shrink. Reached as a module global
        # at call time, so a test substituting an accessor that returns `None`
        # renders the scan with this gate absent and can compare the bytes.
        clause_terms = _required_clause_terms(rule["pattern"])
        ascii_terms = _required_clause_terms(rule["pattern"], ascii_text=True)
        fast_pattern = _folded_fast_path(rule["pattern"])
        fast_regex = (None if fast_pattern is None
                      else _cached_compile(fast_pattern, re.MULTILINE))
        # Decided ONCE, above the loop: neither operand can change inside it, and
        # this loop is the exact cost term the flag exists to reduce, so paying for
        # the test per file would spend part of the saving on computing it.
        stop_at_first_hit = kind == "content_absent" or boolean_only
        skipped = 0
        unreadable = 0
        memo = _first_matches()
        with _unreadable_frame() as unreadable_paths:
            for path in files[:MAX_SCAN_FILES]:
                text = _read(path)
                if text is None:
                    skipped += 1
                    unreadable += path in unreadable_paths
                    continue
                # Looked up AFTER the skip accounting, so `skipped`/`unreadable`
                # count exactly as before. A miss stores None up front: every
                # prefilter `continue` below means "no match", and a match
                # overwrites it with its line.
                key = (rule["pattern"], path)
                if memo is not None and key in memo:
                    cached = memo[key]
                    if cached is not None:
                        rel = _relative_posix(target, path)
                        is_test = bool(TEST_PATH_RE.search(rel))
                        (test_hits if is_test else code_hits).append(f"{rel}:{cached}")
                        if stop_at_first_hit:
                            break
                    continue
                if memo is not None:
                    memo[key] = None
                # Read once per file and reused by the fast-path gate below: it is the
                # ONE fact that makes the unfolded DNF sound for this text.
                is_ascii = text.isascii()
                if literal_sets is not None:
                    # Folded once into a local: the membership test below runs once per
                    # literal, and re-deriving the fold inside that loop would pay for
                    # it per literal instead of per file.
                    folded = _folded(path, text)
                    hits = _literal_hits(path)
                    words = _word_index(path, folded)
                    if not any(all(_contains(folded, literal, hits, words)
                                   for literal in conjunction)
                               for conjunction in literal_sets):
                        # `any` over the alternatives and `all` within one of them, and
                        # neither may be swapped. Top-level alternation is a disjunction,
                        # so ONE satisfied conjunction is enough to keep the file; the
                        # members of a single conjunction are each mandatory for that
                        # alternative, so one missing member rules that alternative out.
                        #
                        # A text completing NO conjunction cannot match, so
                        # the regex pass over it is provably wasted. The one-directional
                        # guarantee is the entire safety argument: a match IMPLIES some
                        # alternative's whole conjunction is present, so an INCOMPLETE
                        # conjunction is decisive while a complete one proves nothing.
                        # This skip can therefore only ever
                        # drop a pass that would have found nothing; it cannot turn a
                        # match into a non-match, which is the inverted verdict -- the
                        # false claim of safety -- that this module exists to prevent.
                        #
                        # Placed after the read on purpose: the literal test needs the
                        # text, so no file that is read today becomes unread and
                        # `truncated` keeps meaning exactly what it meant.
                        continue
                    if is_ascii and ascii_sets is not None and not any(
                            all(_contains(folded, literal, hits, words)
                                for literal in conjunction)
                            for conjunction in ascii_sets):
                        # The whole-run test, reached only by an ASCII file the folded
                        # DNF already admitted. Same `any`/`all` shape, same fold,
                        # same one-directional argument: an incomplete conjunction is
                        # decisive, and every ASCII conjunction is at least as strong
                        # as the folded one it refines, so this can only drop a pass
                        # that would have found nothing. A non-ASCII file never
                        # reaches it and keeps today's verdict byte for byte.
                        continue
                    terms = (ascii_terms if is_ascii and ascii_terms is not None
                             else clause_terms)
                    if terms is not None and not any(
                            all(_contains(folded, literal, hits, words)
                                for literal in runs)
                            and all(any(_contains(folded, literal, hits, words)
                                        for literal in clause)
                                    for clause in clauses)
                            for runs, clauses in terms):
                        # The mandatory-group clauses, reached only by a file both
                        # DNFs above admitted. `any` across terms, because a term is
                        # one flattened alternative and a match goes through exactly
                        # one; `all` over a term's runs and over its clauses, because
                        # each is mandatory for that alternative; `any` WITHIN a
                        # clause, because a group's body is satisfied by ONE of its
                        # own literals. Swap any of the three and a file the regex
                        # matches is skipped -- a PRESENT read ABSENT. Same
                        # one-directional argument as above: an unsatisfied term is
                        # decisive, a satisfied one proves nothing.
                        continue
                if fast_regex is not None and is_ascii:
                    # The substitution, and it is an EQUALITY rather than an
                    # approximation: for an ASCII text, `(?i)` over the raw text and the
                    # same body with `i` dropped over `text.lower()` accept the same
                    # strings, so both arms yield the same spans in the same order. The
                    # per-file gate is what makes that true and it is one-directional --
                    # a non-ASCII text takes the `else` and keeps today's verdict
                    # exactly, because `(?i)s` matches U+017F in RAW text while
                    # `str.lower()` leaves U+017F alone, so folding there could only turn
                    # a match into a NON-match. Declining is free; inverting a verdict is
                    # the one thing this module may never do.
                    #
                    # `m.start()` is read against `text` below rather than against the
                    # fold, and it does not have to be translated: ASCII `str.lower()` is
                    # length-preserving and leaves every newline where it was, so an
                    # offset means the same thing in both strings and a reported
                    # `path:line` cannot move.
                    #
                    # The fold comes from `_folded`, the same accessor and the same
                    # per-scan cache the literal prefilter above uses -- no second cache
                    # and no new lifetime. Inside a scan this is the prefilter's own
                    # entry, already computed; outside one there is no cache at all and
                    # the fold is recomputed, which is the cost `_folded` documents for
                    # every caller and is why it is asked for rather than passed down.
                    matches: Iterator[re.Match[str]] = fast_regex.finditer(
                        _folded(path, text))
                else:
                    matches = regex.finditer(text)
                for m in matches:
                    # Counted over a BOUNDED RANGE, never over a copied prefix.
                    # Slicing the text up to the hit allocates a fresh string as long
                    # as that prefix, once per hit reported, to answer a question
                    # `str.count` answers in place. Same number, no allocation.
                    #
                    # The slice form is deliberately not spelled anywhere in this file,
                    # comments included: an acceptance check for its absence is a
                    # substring test, and this tool scans ITSELF, so naming the banned
                    # shape here would red that check from inside a comment.
                    line_no = text.count("\n", 0, m.start()) + 1
                    if memo is not None:
                        memo[key] = line_no
                    # One derivation serves both the locator and the verdict.
                    rel = _relative_posix(target, path)
                    is_test = bool(TEST_PATH_RE.search(rel))
                    (test_hits if is_test else code_hits).append(f"{rel}:{line_no}")
                    break
                if stop_at_first_hit and (code_hits or test_hits):
                    # The answer is settled here and cannot change, so every further
                    # read and regex pass computes a result that is provably discarded.
                    # Two independent reasons the caller can no longer use more than
                    # the boolean, and either one alone is sufficient:
                    #
                    # * `content_absent`, whose branch below reads this loop only
                    #   through `bool(code_hits or test_hits)` -- monotone once
                    #   anything has been appended -- and throws `locations` away.
                    # * `boolean_only`, which the two sites in this module's own
                    #   propagation table set only where the RESULT's locations are
                    #   discarded in code a reader can follow.
                    #
                    # The exit still has to be EARNED rather than taken always,
                    # because a `content_matches` node evaluated for its locations
                    # publishes them: stopping there unasked would truncate the list
                    # and silently break the code-before-test ranking. `truncated` is
                    # derived from `domain_size` BEFORE this loop, so an exit here
                    # still reports the same `MAX_SCAN_FILES` incompleteness an
                    # unbroken loop reported -- a cut domain is never laundered into a
                    # clean-looking answer.
                    break
        found = bool(code_hits or test_hits)
        if kind == "content_matches":
            return RuleHit(found, _rank_locations(code_hits, test_hits), truncated,
                           skipped, unreadable, dirs)
        return RuleHit(not found,
                       [_scope_note(rule["globs"], rule["pattern"])] if not found else [],
                       truncated, skipped, unreadable, dirs)

    raise ValueError(f"unknown rule kind: {kind!r}")


def _render_rule(rule: dict) -> str:
    """Describe an `applies_when` rule AS AUTHORED, for a NOT_APPLICABLE reason.

    A `NOT_APPLICABLE` verdict is this product's largest published claim about a
    target -- 52.1% of a scan of this repo -- and it is the one claim that shipped
    with no witness at all: one identical eight-word sentence, no rule, no glob, no
    pattern.  A reader told a gap "cannot apply" could not distinguish a gap that
    genuinely does not apply from an `applies_when` glob that is simply wrong, which
    is the fail-open family this module's own `exclude_tests` comment exists to
    prevent.  Naming the predicate makes the claim falsifiable by hand.

    Describes the rule, never a result.  `all_of` fails as a whole while some arms
    matched, so no sub-render may claim `(no match)` -- that would be a per-leaf
    verdict this function cannot know and did not measure.

    Total by construction: a pure function of the dict, it reads no file, raises
    nothing and names an unrecognised kind rather than dropping it.  A raising
    renderer would turn a describable non-match into an `UNKNOWN`, spending a
    verdict on a formatting concern.
    """
    kind = rule.get("kind")

    if kind in ("any_of", "all_of", "not"):
        # Authored order, never sorted: the register's order is the author's
        # reading order, and reordering would describe a rule nobody wrote.
        subs = ([rule["rule"]] if kind == "not" and rule.get("rule") is not None
                else rule.get("rules", []))
        return f"{kind}({', '.join(_render_rule(sub) for sub in subs)})"

    if kind in ("content_matches", "content_absent"):
        return f"{kind} /{rule.get('pattern')}/ in {_render_scope(rule.get('globs', []))}"

    if kind in ("file_exists", "file_absent"):
        return f"{kind} {_render_scope(rule.get('globs', []))}"

    return f"unknown rule kind: {kind!r}"


def _render_scope(globs: list[str]) -> str:
    """Name a searched scope under the same cap `_scope_note` uses.

    `globs[:4]` keeps the two negative-witness renderings agreeing on how much of a
    wide glob list a reader is shown.  The suppressed remainder is COUNTED rather
    than dropped, because 61 of this register's 140 glob-bearing `applies_when`
    leaves carry more than four globs (max 19), so a silent cut would hide most of
    the scope on the majority of them -- naming the number is what keeps the render
    checkable.  The denominator is LEAVES (129 `content_matches` + 11 `file_exists`),
    not the 116 records that carry an `applies_when`: the 21 `all_of` and 3 `any_of`
    nodes hold no globs, so records is the wrong population for a glob-width claim.
    """
    head = ", ".join(globs[:4])
    suppressed = len(globs) - 4
    return f"{head}, +{suppressed} more" if suppressed > 0 else head


def _unreadable_gate(unreadable: int, dirs: int = 0) -> CheckOutcome:
    """UNKNOWN for an `applies_when` non-match over a file that could not be read.

    NOT_APPLICABLE is a claim about the target -- "this gap cannot arise here" --
    and a claim is only as wide as the bytes behind it. A file whose read raised
    `OSError` may hold exactly the signature that would have made the gap apply,
    so a non-match over it decides nothing. Left as NOT_APPLICABLE, a tree that is
    unreadable to the CI user would score cleaner than a readable one.

    Only this cause is weighed. Oversized and non-UTF-8 skips keep today's
    NOT_APPLICABLE: measured, weighing them flipped most of the NOT_APPLICABLE
    verdicts on a real repo full of large logs, while this cause left every real
    target scanned byte-identical. The reason deliberately does not reuse the
    NOT_APPLICABLE reason's wording, which has exactly one site in this tree.

    `dirs` is the same cause one level up -- a non-git walk that could not LIST a
    directory never saw any file beneath it, so it can hold no less than one
    unreadable file. It only ever adds words: with `dirs == 0` the reason is the
    file-only sentence byte for byte, so every existing document is unchanged.
    `skipped_files` counts both, because both are bytes the search never examined.
    """
    noun = "file" if unreadable == 1 else "files"
    dir_noun = "directory" if dirs == 1 else "directories"
    if not dirs:
        what = f"{unreadable} {noun} in its domain could not be read"
    elif not unreadable:
        what = f"{dirs} {dir_noun} in its domain could not be listed"
    else:
        what = f"{unreadable} {noun} and {dirs} {dir_noun} in its domain could not be read"
    return CheckOutcome(
        Verdict.UNKNOWN,
        reason=(f"applies_when unreadable: {what}, so its non-match cannot "
                "support NOT_APPLICABLE"),
        skipped_files=unreadable + dirs)


def run_check(check: dict, target: pathlib.Path) -> CheckOutcome:
    """Decide one check against a target. Fail-CLOSED by construction.

    Order matters. `mitigated_when` is not allowed to override a positive
    `present_when` hit: a target exhibiting BOTH signatures is the genuinely
    dangerous case (a partial mitigation), so it escalates to MANUAL rather
    than being reported as safe.

    Truncation is weighed on ONE transition, `ABSENT` to `UNKNOWN`, and the
    asymmetry is the point. Positive evidence is unaffected by an unread tail --
    a signature that WAS found is found whatever went unread -- so `PRESENT`,
    `MANUAL` and `NOT_APPLICABLE` are decided without consulting it. `MANUAL`
    for "neither signature detected" already tells the reader that absence of a
    pattern is not evidence of safety, so downgrading it would cost the reader
    its `manual_question` and buy nothing. `ABSENT` is the only verdict that
    asserts safety, so it is the only one a cut domain can lie with.
    """
    applies = check.get("applies_when")
    if applies is not None:
        try:
            # `boolean_only=True`: this call is read only for its boolean and its
            # unreadable count, so the location list cannot escape into the
            # `CheckOutcome` returned below.
            gate = evaluate(applies, target, boolean_only=True)
            if not gate and (gate.unreadable_files or gate.unreadable_dirs):
                return _unreadable_gate(gate.unreadable_files, gate.unreadable_dirs)
            if not gate:
                return CheckOutcome(
                    Verdict.NOT_APPLICABLE,
                    reason=f"applies_when did not match: {_render_rule(applies)}")
        except ValueError as exc:
            return CheckOutcome(Verdict.UNKNOWN, reason=f"applies_when: {exc}")

    question = check.get("manual_question", "")
    present_rule = check.get("present_when")
    mitigated_rule = check.get("mitigated_when")

    if present_rule is None and mitigated_rule is None:
        return CheckOutcome(Verdict.MANUAL, question=question,
                            reason="check is manual by declaration")

    try:
        present = evaluate(present_rule, target) if present_rule else RuleHit(False)
        # exclude_tests=True: a mitigation named only by a test is not a
        # mitigation. Crediting it makes a well-tested repo look safer than
        # an untested one, which inverts the signal.
        mitigated = (evaluate(mitigated_rule, target, exclude_tests=True)
                     if mitigated_rule else RuleHit(False))
    except ValueError as exc:
        return CheckOutcome(Verdict.UNKNOWN, reason=str(exc))

    skipped = max(present.skipped_files, mitigated.skipped_files)

    if present.matched and mitigated.matched:
        return CheckOutcome(
            Verdict.MANUAL, locations=present.locations + mitigated.locations,
            question=question or
            "Both the gap signature and a mitigation were found. Confirm the "
            "mitigation actually covers the code path where the signature appears.",
            reason="ambiguous: both signatures present",
            skipped_files=skipped)

    if present.matched:
        return CheckOutcome(Verdict.PRESENT, locations=present.locations,
                            reason="gap signature found",
                            skipped_files=skipped)

    if mitigated.matched:
        if present.truncated_files:
            # `ABSENT` is the only one of the five verdicts that CLAIMS safety,
            # and a claim is only as wide as the search behind it. `present_when`
            # found nothing over a domain `MAX_SCAN_FILES` cut, so the signature
            # may sit in the tail that was never read: that is UNKNOWN. The
            # mitigation hit is real but cannot carry the claim on its own, and
            # its locations are dropped deliberately -- publishing them beside an
            # UNKNOWN verdict would read as evidence of safety.
            return CheckOutcome(
                Verdict.UNKNOWN,
                reason=("present_when read only the first "
                        f"{MAX_SCAN_FILES} of {present.truncated_files} files "
                        "(MAX_SCAN_FILES), so its non-match cannot support "
                        "ABSENT over the unread remainder"),
                skipped_files=skipped)
        return CheckOutcome(Verdict.ABSENT, locations=mitigated.locations,
                            reason="mitigation positively identified",
                            skipped_files=skipped)

    # Nothing found either way. This is NOT absence of the gap.
    return CheckOutcome(
        Verdict.MANUAL, question=question or
        "Neither the gap signature nor a mitigation was detected. Absence of a "
        "pattern is not evidence of safety - confirm by hand.",
        reason="no signature and no mitigation detected",
        skipped_files=skipped)


# --- Required-literal extraction ---------------------------------------------
#
# A content rule proves ABSENCE the expensive way: `evaluate` compiles the
# pattern and runs it over every file in the rule's domain, so the budget is
# `patterns x corpus bytes` and it is spent overwhelmingly proving a pattern is
# NOT there. Rejecting a file without running the regex is the one lever on that
# term, and it needs a literal every match must contain.
#
# `evaluate`'s content branch is the only caller. The failure an unsound literal
# causes is the INVERTED one -- a skipped file turns a PRESENT into an ABSENT, a
# false claim of safety, which this module's header and VISION.md both forbid --
# so the extractor and its proof shipped one bite ahead of this call site.

#: Regex metacharacters. An UNESCAPED one of these ENDS a literal run, because
#: past it the characters a match must contain are no longer decidable one at a
#: time: `a*` requires no `a`, `[ab]` requires neither, `(x|y)` requires neither.
#: `}` and `]` outside their opener are literal to `re` and are still treated as
#: enders here -- over-conservatism costs one wasted regex pass, and only
#: under-conservatism costs a verdict. A backslash is absent because the escape
#: branch in `_leading_literal_run` consumes it before this set is consulted.
_RUN_ENDERS = frozenset(".^$*+?{}[]()|")

#: Escapes whose second character IS a character every match must contain.
#: Punctuation only, and that is the whole safety argument: `\b`, `\w`, `\d`,
#: `\s`, `\A`, `\1` and every other alphanumeric escape denote a CLASS, an
#: ASSERTION or a BACKREFERENCE, so reading one as a literal would invent a
#: requirement the pattern does not have -- the fail-open direction.
_LITERAL_ESCAPES = frozenset(".-_/()[]{}+*?|^$" + "\\")

#: Quantifier openers that can make the atom BEFORE them optional: `a?`, `a*`
#: and `a{0,3}` all match without a single `a`. `+` is deliberately absent
#: because it requires at least one, so a run ending at `+` keeps its last
#: character.
_OPTIONAL_QUANTIFIER_OPENERS = frozenset("?*{")

#: Characters Python's IGNORECASE table equates with a NON-ASCII character whose
#: `str.lower()` is not itself: `(?i)s` matches U+017F LATIN SMALL LETTER LONG S,
#: and `(?i)i` matches U+0130 and U+0131. Enumerated over U+0080..U+24FF against
#: every ASCII letter, these are the only two. A literal carrying one is not
#: provable under an in-effect `(?i)`, because the lowered text would not contain
#: it -- which is the rejection direction, so it must be excluded rather than
#: noted.
_FOLD_UNSAFE = "is"

#: Stack bound for nested alternation. `(((( ... ))))` 2,000 deep is a legal
#: 4,000-character pattern, and a register is data that consumers write, so an
#: unbounded walk would raise RecursionError -- while the contract below is that
#: no input raises. Past the bound the answer is `None`, the no-claim direction.
#: This is NOT what terminates the recursion; see `_prove_literals`.
_MAX_ALTERNATION_DEPTH = 32

#: One leading GLOBAL flag group. Only `i`, `m` and `s`: `(?x)` must never be
#: stripped, because VERBOSE changes what a literal IS -- unescaped whitespace
#: and `#` comments stop being characters -- so a run read under it would be
#: wrong rather than merely weak.
_INLINE_FLAGS_RE = re.compile(r"\(\?[ims]+\)")

#: A `{m,n}` REPEAT COUNT body: braces around digits and at most one comma. Its
#: characters are a COUNT, not text a match must contain, and -- unlike every
#: other structural character -- digits and `,` are absent from `_RUN_ENDERS`,
#: so a run STARTED inside one reads `0,70` out of `[^.\n]{0,70}` and claims a
#: literal no match has. `_run_start_offsets` refuses those offsets, and that is
#: a soundness requirement rather than tidiness: a prototype of this fallback
#: without the refusal skipped 40 files whose text the regex does match.
_BRACE_BODY_RE = re.compile(r"\{\d*(?:,\d*)?\}")

#: ANY inline flag group whose letters include `x` -- global `(?x)`, `(?ix)`, or
#: scoped `(?x:`/`(?-x:` -- found ANYWHERE. VERBOSE changes what a literal IS:
#: unescaped whitespace and `#` comments stop being characters, so `(?x)foo bar`
#: matches `foobar` while a run read off its text claims `foo bar`. A pattern
#: carrying one is therefore unprovable. Over-matching (an escaped `\(?x)`) only
#: refuses a proof, which costs a regex pass and never a verdict.
_VERBOSE_FLAG_RE = re.compile(r"\(\?[a-zA-Z-]*x[a-zA-Z-]*[:)]")


def _scan_unescaped(pattern: str) -> Iterator[tuple[int, str, int, bool]]:
    """Yield `(index, char, depth, in_class)` for every UNESCAPED character.

    ONE walk behind both the wrapper balance check and the alternation split, so
    the two cannot drift on what a `|` inside `[...]` means. `depth` is the group
    nesting OUTSIDE the yielded character, so the `)` closing a group opened at
    top level is yielded with `depth == 0`.

    A `]` in the FIRST body position is a literal member of the class rather than
    its terminator, so `[]]` is the class containing `]`. Reading that `]` as the
    terminator would end the class early and leave a stray `]` at top level,
    which could mis-locate the group boundary the balance check trusts.
    """
    depth = 0
    in_class = False
    body_start = -1
    index = 0
    while index < len(pattern):
        char = pattern[index]
        if char == "\\":
            # The escaped character can open or close nothing, so the pair is
            # skipped whole. A TRAILING backslash steps past the end, which the
            # loop condition absorbs: `a\` must not raise.
            index += 2
            continue
        if in_class:
            yield index, char, depth, True
            if char == "]" and index > body_start:
                in_class = False
        elif char == "[":
            in_class = True
            body_start = index + 2 if pattern[index + 1:index + 2] == "^" else index + 1
            yield index, char, depth, False
        elif char == "(":
            yield index, char, depth, False
            depth += 1
        elif char == ")":
            # Floored at zero so an unbalanced `)` cannot drive the depth
            # negative and make a later top-level `|` invisible to the split.
            depth = max(0, depth - 1)
            yield index, char, depth, False
        else:
            yield index, char, depth, False
        index += 1


def _strip_inline_flags(pattern: str) -> tuple[str, bool]:
    """Remove ONE leading flag group, reporting whether `i` was among its letters.

    The flag itself is not a run character, so leaving it in place would end
    every run at the `(` and make every case-insensitive pattern unprovable. The
    `i` has to travel with the stripped text rather than be forgotten: it is what
    decides whether the run may carry an `i` or an `s`.
    """
    match = _INLINE_FLAGS_RE.match(pattern)
    if match is None:
        return pattern, False
    return pattern[match.end():], "i" in match.group(0)


def _strip_full_wrapper(pattern: str) -> str:
    """Remove ONE group enclosing the WHOLE pattern, else return it unchanged.

    Only a plain `(...)` or a non-capturing `(?:...)`, because those are the only
    wrappers that leave the match SET unchanged. `(?=...)` and `(?!...)` are not
    stripped -- the negative form would invert the requirement outright -- and
    neither are `(?<=...)`, `(?P<n>...)` or `(?i:...)`, which simply keep the `(`
    that ends a run at once.

    The balance check is what makes this safe rather than merely convenient.
    `(foo)|(bar)` LOOKS wrapped: it opens with `(` and its last character is `)`.
    A naive strip yields `foo)|(bar`, whose second alternative has no literal at
    all, so the whole pattern would be reported unprovable. Here the group opened
    at index 0 closes at index 4 rather than at the end, so nothing is stripped
    and the split sees both alternatives intact.
    """
    if pattern.startswith("(?:"):
        opener = 3
    elif pattern.startswith("(") and not pattern.startswith("(?"):
        opener = 1
    else:
        return pattern
    for index, char, depth, in_class in _scan_unescaped(pattern):
        if char == ")" and depth == 0 and not in_class:
            return pattern[opener:-1] if index == len(pattern) - 1 else pattern
    return pattern  # the `(` never closes: an unbalanced pattern, strip nothing


def _split_alternatives(pattern: str) -> list[str]:
    """Split on depth-0 `|` only, so `a[|]b|c` is TWO alternatives, not three.

    Top-level alternation is the lowest-precedence operator in a regex, so a
    match of the whole is a match of one alternative -- which is what lets the
    caller UNION the alternatives' literals instead of intersecting them.
    """
    bars = [index for index, char, depth, in_class in _scan_unescaped(pattern)
            if char == "|" and depth == 0 and not in_class]
    if not bars:
        return [pattern]
    parts: list[str] = []
    start = 0
    for bar in bars:
        parts.append(pattern[start:bar])
        start = bar + 1
    parts.append(pattern[start:])
    return parts


def _leading_literal_run(alternative: str, fold: bool) -> str:
    """The lowercased characters EVERY match of one alternative must contain.

    Returns `""` when nothing is provable, which the caller reads as "no claim".
    Three conditions end the run, each in the conservative direction: an
    unescaped metacharacter, an escape outside the punctuation whitelist, and a
    NON-ASCII character. The last one is a soundness requirement, not tidiness:
    `str.lower()` is context-dependent outside ASCII -- a Greek capital sigma
    lowercases to one codepoint at the end of a word and a different one inside
    it -- so a non-ASCII literal lowered in isolation need not be a substring of
    the lowered text.

    The last run character is DROPPED when the next pattern character is `?`, `*`
    or `{`, because a quantifier binds the single atom before it and all three
    admit zero of it: `foobar?` matches `fooba`, and `ab{0,3}c` matches `ac`.

    `_longest_literal_run` also calls this on a SUFFIX of an alternative, which is
    sound for the same reason and needs nothing here: every rule above reads
    forward from offset 0 of whatever string it is handed and stops at the first
    character it cannot decide, so a suffix is judged exactly as its own text.
    Choosing WHICH suffixes may be handed in is that caller's job, not this one's.
    """
    chars: list[str] = []
    index = 0
    while index < len(alternative):
        char = alternative[index]
        if char == "\\":
            escaped = alternative[index + 1:index + 2]
            if escaped not in _LITERAL_ESCAPES:
                break  # a class, an assertion, a backreference, or a bare `\`
            chars.append(escaped)
            index += 2
            continue
        if char in _RUN_ENDERS or not char.isascii():
            break
        chars.append(char)
        index += 1
    if chars and alternative[index:index + 1] in _OPTIONAL_QUANTIFIER_OPENERS:
        chars.pop()
    run = "".join(chars).lower()
    if not fold:
        return run
    # Under an in-effect `(?i)` the run may not carry `i` or `s`, so the LONGEST
    # fold-safe segment of it stands in. Any contiguous piece of a mandatory run
    # is itself mandatory, so this weakens the filter without weakening the
    # proof. Ending the run at the first `i` or `s` instead would answer `o` for
    # `(?i)os\.walk\(` and nothing at all for `(?i)sk_live_`.
    return max(re.split(f"[{_FOLD_UNSAFE}]", run), key=len)


def _run_start_offsets(alternative: str) -> Iterator[int]:
    r"""Offsets in ONE alternative where a MANDATORY literal run may start.

    Three exclusions, each in the same conservative direction as the run reader
    itself -- refusing an offset can only cost a wasted regex pass, admitting a
    wrong one costs a verdict:

    * `depth > 0`. A character inside a group is not mandatory, because the group
      can be made optional (`(?:x)?`), alternated (`(a|b)`) or negated
      (`(?!x)`). Its enclosing depth-0 sequence is safe: the caller has already
      split every depth-0 `|` away, so what remains is a plain concatenation and
      each of ITS characters is one every match must contain.
    * `in_class`. `[ab]` requires neither member, and `]` closing the class is
      yielded inside it.
    * inside a `{m,n}` body. Those characters are a repeat COUNT, and they are
      the one structural text made of characters `_RUN_ENDERS` does not stop on.

    An offset that is the second half of an escape pair is never yielded, because
    `_scan_unescaped` steps over the pair whole -- so `\-\-hard` contributes
    `hard` rather than the unsound `-hard`, and no run can begin at a `\d`'s `d`.
    """
    brace_end = 0
    for index, char, depth, in_class in _scan_unescaped(alternative):
        if depth or in_class or index < brace_end:
            continue
        if char == "{":
            body = _BRACE_BODY_RE.match(alternative, index)
            if body is not None:
                brace_end = body.end()
            continue
        yield index


def _longest_literal_run(alternative: str, fold: bool) -> str:
    r"""The LONGEST mandatory literal run anywhere in one alternative, else `""`.

    The fallback for an alternative whose LEADING run proves nothing: one
    metacharacter at offset 0 (`["']--hard["']`, `\s+git\s+push\b`) told the
    caller a pattern was unprovable while a mandatory literal sat in plain sight,
    and an unprovable pattern costs a regex pass over every file in the domain.

    It re-applies `_leading_literal_run` to each candidate SUFFIX rather than
    walking characters itself, and that delegation is the safety argument, not a
    convenience: the escape whitelist, the non-ASCII stop, the optional-quantifier
    drop and the `(?i)` fold are ONE policy with one copy. A prototype of this
    change that re-enumerated characters instead welded `AGENTS\.md` into
    `agentsmd` -- a literal no text contains -- and skipped 155 files it should
    have read.

    LONGEST rather than first, because a longer literal rejects more files: the
    two runs of `\s+git\s+push\b` are `git` and `push`, and both are mandatory,
    so either is sound and the second is the better filter. Ties keep the
    earliest offset, so the answer is deterministic for a given pattern.
    """
    longest = ""
    for offset in _run_start_offsets(alternative):
        run = _leading_literal_run(alternative[offset:], fold)
        if len(run) > len(longest):
            longest = run
    return longest


def _mandatory_group_bodies(alternative: str) -> Iterator[str]:
    """Bodies of the depth-0 groups EVERY match of one alternative must pass through.

    The caller has split every depth-0 `|` away, so the alternative is a plain
    concatenation and each depth-0 ATOM in it must match -- a group included, as
    long as nothing after it can make it optional. So a match of `[ab](foo|bar)`
    contains a match of `foo|bar`, and whatever that body provably requires, the
    whole alternative requires too.

    Only a plain `(...)` or a non-capturing `(?:...)`, the two groups that match
    exactly their body. A lookaround consumes nothing (and `(?!` inverts), while
    `(?P<n>`, `(?i:` and every other `(?` extension stay refused rather than
    reasoned about. A group followed by `?`, `*` or `{` is refused too: the first
    two admit zero repetitions, and every `{` count is refused conservatively,
    `{1,2}` included. `+` qualifies, because it requires at least one.

    The close is located by the same `_scan_unescaped` walk the split trusts, so
    an escaped paren or one inside a class can never misplace it, and a group
    that never closes yields nothing. Earliest first, so the answer is
    deterministic.
    """
    opener: int | None = None
    for index, char, depth, in_class in _scan_unescaped(alternative):
        if depth or in_class:
            continue
        if char == "(":
            opener = index
        elif char == ")" and opener is not None:
            start, opener = opener, None
            if alternative[index + 1:index + 2] in _OPTIONAL_QUANTIFIER_OPENERS:
                continue
            if alternative.startswith("(?:", start):
                yield alternative[start + 3:index]
            elif not alternative.startswith("(?", start):
                yield alternative[start + 1:index]


def _prove_literals(pattern: str, depth: int, fold: bool) -> frozenset[str] | None:
    """One level of the public extractor, carrying the fold state down the walk.

    The recursion is what makes `(foo)|(bar)` provable. `_strip_full_wrapper`
    refuses to strip a group that does not enclose the whole pattern, so those
    alternatives arrive here still wrapped and each is normalised in its own
    right. At most ONE wrapper is stripped per level, so `((a|b))` costs two
    levels instead of being read as the single alternative `(a|b)`, whose run
    would stop at the `(` and report nothing provable.

    Every recursive call receives a STRICTLY shorter string -- a strip removes
    characters, and a split removes at least the bar -- so the walk terminates on
    its own. `_MAX_ALTERNATION_DEPTH` bounds the STACK rather than the walk,
    because a legal 4,000-character pattern can nest 2,000 deep and the contract
    is that no input raises.
    """
    if depth > _MAX_ALTERNATION_DEPTH:
        return None
    stripped, folded = _strip_inline_flags(pattern)
    fold = fold or folded
    stripped = _strip_full_wrapper(stripped)
    alternatives = _split_alternatives(stripped)
    if len(alternatives) == 1 and stripped == pattern:
        # `or` is the policy, not a shortcut: the fallback is consulted ONLY when
        # the leading run proves nothing, so every alternative that already
        # proves a literal keeps a byte-identical answer and the whole blast
        # radius of the fallback is claims that did not exist before it.
        run = _leading_literal_run(pattern, fold) or _longest_literal_run(pattern, fold)
        if run:
            return frozenset({run})
        # Reached ONLY where no depth-0 run proves anything, i.e. where the walk
        # answered None before group descent existed, so no prior claim moves.
        # Each descent costs one level of the stack bound.
        for body in _mandatory_group_bodies(pattern):
            proved = _prove_literals(body, depth + 1, fold)
            if proved is not None:
                return proved
        return None
    literals: set[str] = set()
    for alternative in alternatives:
        proved = _prove_literals(alternative, depth + 1, fold)
        if proved is None:
            # ONE alternative with no mandatory literal makes the WHOLE pattern
            # unprovable. A text missing every other alternative's literal can
            # still match through this one, so no member of the set would be
            # decisive and skipping the file would be a false ABSENT.
            return None
        literals |= proved
    return frozenset(literals) if literals else None


def required_literals(pattern: str) -> frozenset[str] | None:
    r"""Literals every match of `pattern` must contain, or None when unprovable.

    The published guarantee, and the only thing a caller may rely on:

        If it returns a set `L`, then `L` is non-empty and for every text `t`, if
        `re.compile(pattern, re.MULTILINE).search(t)` is not `None`, then at
        least one member of `L` is a substring of `t.lower()`.

    So a text containing no member of `L` cannot match, and the regex over it can
    be skipped. `evaluate`'s content branch is the only caller, and this shipped
    one bite ahead of it because the failure an unsound literal causes is the
    INVERTED one -- a wrongly skipped file turns a PRESENT into an ABSENT, a
    false claim of safety.

    Only ONE direction is proved, and that asymmetry is the design. A missing
    literal is decisive. A PRESENT literal proves nothing, and `None` proves
    nothing: both mean "run the regex", so every unproved pattern costs a regex
    pass and can never cost a verdict.

    Lowercasing is sound in the REJECTION direction, which is the only direction
    used. The caller tests membership against `text.lower()`, so folding can only
    ADMIT a file the regex then rejects -- a wasted pass -- and can never reject a
    file the regex would have matched. Two Unicode facts are what make that hold,
    and each costs a rule in `_leading_literal_run`: `str.lower()` is
    context-dependent outside ASCII, so a run stops at the first non-ASCII
    character; and Python's IGNORECASE table equates `i` and `s` with U+0130,
    U+0131 and U+017F, whose `str.lower()` stays outside ASCII, so under an
    in-effect `(?i)` the literal may not carry either letter.

    The escape whitelist is punctuation only -- `. - _ / ( ) [ ] { } + * ? | ^ $
    \` -- so `\.` contributes `.` and `os\.walk\(` proves `os.walk(`. Every
    alphanumeric escape (`\b`, `\w`, `\d`, `\s`, `\1`) ENDS the run, because it
    denotes a class, an assertion or a backreference rather than a character that
    must appear.

    A run is read at the START of each alternative and, ONLY when that proves
    nothing, at the longest unquantified depth-0 run ANYWHERE in it: one leading
    metacharacter otherwise made a whole pattern unprovable while a mandatory
    literal sat in plain sight, so `["']--hard["']` proves `--hard` and
    `\s+git\s+push\b` proves `push` -- the longer of its two mandatory runs. An
    offset inside a `{m,n}` body is refused, because those digits are a repeat
    COUNT: `[^.\n]{0,70}rollback` proves `rollback`, never `0,70`. An alternative
    that already proves a leading run keeps that exact answer.

    ONLY when no depth-0 run proves anything, the walk descends into ONE mandatory
    group: the earliest plain `(...)` or `(?:...)` at depth 0 that no `?`, `*` or
    `{` follows and whose body proves, so `\b(?:benchmark|evals?)\b` proves
    `benchmark` and `eval` -- any match passes through one of them. Lookarounds,
    named and scoped-flag groups and optional or counted groups never qualify, and
    the in-effect `(?i)` travels into the body unchanged. Because the descent is
    reached only where the walk would otherwise answer None, every pattern it
    proved before keeps a byte-identical answer.

    A pattern carrying ANY verbose (`x`) flag group, global or scoped, is
    unprovable: under VERBOSE `foo bar` matches `foobar`, so a run read off the
    pattern's text is a literal no match need contain.

    Returns `None` or a NON-EMPTY frozenset, never `frozenset()`: an empty set
    would read as "no literal is required", which is what a caller checking
    `if literals:` would treat as "skip nothing" while a caller checking
    `if literals is not None:` would treat as "skip everything".
    """
    if _VERBOSE_FLAG_RE.search(pattern):
        return None
    return _prove_literals(pattern, 0, False)


def _maximal_runs(alternative: str, fold: bool) -> frozenset[str] | None:
    r"""EVERY mandatory literal run of ONE alternative, redundant ones dropped.

    `_longest_literal_run` proves the same runs and then throws all but one away.
    Its own docstring states the premise this function acts on: "the two runs of
    `\s+git\s+push\b` are `git` and `push`, and both are mandatory". Keeping both
    turns one disjunctive test into a CONJUNCTION -- the file is skipped when
    EITHER is missing -- and 75.3% of the register's content patterns carry two or
    more mandatory runs in an alternative, so the discarded runs were most of the
    filter's reach.

    Every claim is a value `_leading_literal_run` returned for a suffix of this
    same alternative, which is the whole safety argument: the escape whitelist,
    the non-ASCII stop, the optional-quantifier drop and the `(?i)` fold stay ONE
    policy with one copy, and the offsets come from `_run_start_offsets`, which
    already refuses a group interior, a character class and a `{m,n}` body.

    Two rules shape the set, both about redundancy rather than soundness:

    * A run another kept run strictly CONTAINS is dropped. Every offset of `foo`
      yields a run (`foo`, `oo`, `o`), and testing the suffixes buys nothing: a
      text holding `foo` holds all three. Without this the set for a 10-character
      literal would carry 10 members and pay 10 substring searches per file.
    * The LEADING run is then re-added unconditionally. `required_literals`
      answers with the leading run whenever it proves anything, and a leading run
      can be a proper substring of a later one (`ab\wxaby`), so dropping it as
      redundant would make this function's answer no longer a refinement of the
      shipped one -- the monotonicity `required_literal_sets` relies on, held by
      construction here rather than argued about.

    Returns `None` when nothing is provable, never an empty set: an empty
    conjunction is satisfied by every text and would read as "skip nothing" from
    one caller and "skip everything" from another.
    """
    candidates: set[str] = set()
    leading = _leading_literal_run(alternative, fold)
    if leading:
        candidates.add(leading)
    for offset in _run_start_offsets(alternative):
        run = _leading_literal_run(alternative[offset:], fold)
        if run:
            candidates.add(run)
    kept = {run for run in candidates
            if not any(run != other and run in other for other in candidates)}
    if leading:
        kept.add(leading)
    return frozenset(kept) if kept else None


def _prove_literal_sets(pattern: str, depth: int,
                        fold: bool) -> tuple[frozenset[str], ...] | None:
    """One level of the DNF walk, carrying the fold state down exactly as `_prove_literals`.

    Deliberately the same shape as `_prove_literals`, level for level: the same
    flag strip, the same single-wrapper strip, the same depth-0 split and the same
    `_MAX_ALTERNATION_DEPTH` stack bound. That parallel is what makes the two
    answers comparable at all -- `required_literal_sets` refuses to publish a DNF
    whose sets do not intersect the shipped extractor's answer, and it can only
    make that check if both walks decompose a pattern into the same alternatives.

    Nested alternation FLATTENS: `(a|b)|c` yields three sets, not two, because a
    match still goes through exactly one leaf and the caller's rule reads a flat
    disjunction. `None` from any alternative makes the WHOLE pattern unprovable,
    for the same reason it does in `_prove_literals`: a text completing no other
    alternative's conjunction can still match through the unproved one, so no set
    would be decisive and skipping the file would be a false ABSENT.
    """
    if depth > _MAX_ALTERNATION_DEPTH:
        return None
    stripped, folded = _strip_inline_flags(pattern)
    fold = fold or folded
    stripped = _strip_full_wrapper(stripped)
    alternatives = _split_alternatives(stripped)
    if len(alternatives) == 1 and stripped == pattern:
        conjunction = _maximal_runs(pattern, fold)
        if conjunction is not None:
            return (conjunction,)
        # The same group descent, at the same point, as `_prove_literals`: the
        # parallel is what keeps every set intersecting that walk's answer.
        for body in _mandatory_group_bodies(pattern):
            proved = _prove_literal_sets(body, depth + 1, fold)
            if proved is not None:
                return proved
        return None
    sets: list[frozenset[str]] = []
    for alternative in alternatives:
        proved = _prove_literal_sets(alternative, depth + 1, fold)
        if proved is None:
            return None
        sets.extend(proved)
    return tuple(sets) if sets else None


def required_literal_sets(pattern: str) -> tuple[frozenset[str], ...] | None:
    r"""Mandatory literal CONJUNCTIONS, one per alternative, or None when unprovable.

    The published guarantee, and the only thing a caller may rely on:

        If it returns a tuple `T`, then `T` is non-empty, every member is a
        non-empty frozenset, and for every text `t`, if
        `re.compile(pattern, re.MULTILINE).search(t)` is not `None`, then some set
        `S` in `T` has EVERY member of `S` a substring of `t.lower()`.

    So the skip rule a caller uses, and the only one this proves: a file may be
    skipped iff for EVERY set in `T`, at least one of its literals is ABSENT from
    the folded text. `any` across the tuple, `all` within a set -- swap either and
    the rule skips a file the regex matches, which is the INVERTED verdict (a
    PRESENT reported ABSENT) this whole module exists to prevent.

    This is a REFINEMENT of `required_literals`, never a replacement: that
    function answers with ONE literal per alternative, this one with every
    mandatory run of each, so `\s+git\s+push\b` returns a single set holding both
    `git` and `push` and skips a file missing either. Only ONE direction is
    proved, exactly as there: a missing literal is decisive, a present one proves
    nothing, and `None` means "run the regex", so an unproved pattern costs a
    regex pass and can never cost a verdict.

    It inherits both rules of that walk unchanged: the single mandatory-group
    descent (taken at the same point, so `[ab](foo|bar)` yields the two sets
    `{foo}` and `{bar}`), and the verbose refusal -- a pattern with any `x` flag
    group gets None from `required_literals` below and therefore None here.

    The shipped extractor is consulted FIRST and is the floor, which is a
    soundness device and not deference. Its answer decides provability, so
    `required_literals(p) is not None` implies this returns a tuple; and if any
    set fails to intersect that answer, the DNF is not provably at-least-as-strong
    as the audited one, so the audited one is published instead as singletons --
    the weaker filter, which costs regex passes and never a verdict. Both walks
    read the same alternatives through the same primitive, so the fallback is
    unreachable for every pattern in the live register; it exists so that a future
    divergence degrades instead of inverting.
    """
    proved = required_literals(pattern)
    if proved is None:
        return None
    sets = _prove_literal_sets(pattern, 0, False)
    if sets is None or not all(conjunction & proved for conjunction in sets):
        return tuple(frozenset({literal}) for literal in sorted(proved))
    return sets


#: One flattened alternative's proof: its mandatory runs (ALL must occur) and its
#: mandatory-group clauses (each needs ANY one member). Runs may be empty.
_ClauseTerm = tuple[frozenset[str], tuple[frozenset[str], ...]]


def _alternative_terms(pattern: str, fold: bool, depth: int) -> list[_ClauseTerm] | None:
    r"""One level of the clause walk, the same decomposition as `_prove_literal_sets`.

    Same flag strip, single-wrapper strip, depth-0 split and stack bound, so a term
    here is exactly one leaf alternative there and nested alternation flattens the
    same way. The difference is at the leaf: instead of descending into ONE
    mandatory group only when no run proves anything, EVERY depth-0 mandatory
    group whose body the shipped walk proves becomes a clause, beside the runs.
    `len\s*\(\s*(?:self\.)?(?:messages|history)` thus also requires one of
    `messages`/`history`, where the DNF stops at `len`.

    Each clause is `_prove_literals` of a body `_mandatory_group_bodies` yields --
    both audited, neither changed -- so every clause is a set of which a match of
    that body, and hence of the alternative, contains one member lowered. An
    unprovable body simply contributes no clause. `None` only past the stack
    bound, which makes the whole pattern unprovable for the caller.
    """
    if depth > _MAX_ALTERNATION_DEPTH:
        return None
    stripped, folded = _strip_inline_flags(pattern)
    fold = fold or folded
    stripped = _strip_full_wrapper(stripped)
    alternatives = _split_alternatives(stripped)
    if len(alternatives) == 1 and stripped == pattern:
        runs = _maximal_runs(pattern, fold) or frozenset()
        clauses = []
        for body in _mandatory_group_bodies(pattern):
            proved = _prove_literals(body, depth + 1, fold)
            if proved is not None:
                clauses.append(proved)
        return [(runs, tuple(clauses))]
    terms: list[_ClauseTerm] = []
    for alternative in alternatives:
        proved_terms = _alternative_terms(alternative, fold, depth + 1)
        if proved_terms is None:
            return None
        terms.extend(proved_terms)
    return terms


def _required_clause_terms(pattern: str,
                           ascii_text: bool = False) -> tuple[_ClauseTerm, ...] | None:
    r"""Per-alternative (runs, clauses) terms for `evaluate`'s clause gate, or None.

    The guarantee: if it returns `T`, then for every text `t` matching `pattern`
    under `re.MULTILINE`, some term in `T` has every run, and at least one member of
    every clause, a substring of `t.lower()` -- with `ascii_text=True`, for every
    ASCII `t`. So a file satisfying no term cannot match and its regex pass is
    skipped. It closes the gap the DNF leaves for a pattern whose decisive literals
    sit inside a later group: `required_literal_sets` keeps only the runs, and only
    the FIRST group when no run exists, so `len` admitted almost every Python file.
    Measured once by the PM at iter 465 (not pinned): a self-scan went from 16,829
    regex passes to about 11,200.

    `ascii_text=True` strips every leading global flag group exactly as
    `_required_literal_sets_ascii` does and walks with `fold=False`, so a `(?i)` run
    stays whole; `evaluate` consults it only for a file with `text.isascii()`, the
    same gate and the same argument as that function. Under the folded variant a
    `(?i)` run keeps only its `i`/`s`-free fragment, so U+017F and U+0130 can never
    hide a match.

    `None`, the fail-open answer under which the gate does nothing, whenever the
    claim cannot be made or would be idle: a verbose (`x`) flag group anywhere
    (runs read off the text mean nothing under VERBOSE), a pattern the shipped
    walk cannot prove, a walk past the stack bound, a term with neither runs nor
    clauses (it admits every text, so no file could be skipped), and a pattern
    with no clause at all (the DNF gates above already test its runs). Reaches the
    private walks only, so the counters `tools/scan_cost.py` keeps on the public
    extractors do not move.
    """
    if _VERBOSE_FLAG_RE.search(pattern):
        return None
    stripped = pattern
    while ascii_text:
        body, _folded_flag = _strip_inline_flags(stripped)
        if body == stripped:
            break
        stripped = body
    if _prove_literals(stripped, 0, False) is None:
        return None
    terms = _alternative_terms(stripped, False, 0)
    if terms is None or not any(clauses for _runs, clauses in terms):
        return None
    if any(not runs and not clauses for runs, clauses in terms):
        return None
    return tuple(terms)


def _required_literal_sets_ascii(pattern: str) -> tuple[frozenset[str], ...] | None:
    r"""`required_literal_sets`, but a leading `(?i)` does NOT fold the runs.

    Sound ONLY for a text `t` with `t.isascii()`, and `evaluate` consults it
    behind exactly that per-file gate -- the same one-directional gate the folded
    fast path already takes. Under `(?i)` the shipped walk keeps the longest
    `i`/`s`-free FRAGMENT of every run (`_FOLD_UNSAFE`): `(?i)s` matches U+017F and
    `(?i)i` matches U+0130 in RAW text while `str.lower()` leaves both outside
    ASCII, so `(?i)vector_store` proves `vector_` and `tore` and a file holding
    those two anywhere is admitted. An ASCII text cannot hold either codepoint, so
    there the WHOLE run is fold-safe: a `(?i)` match of an ASCII literal in ASCII
    text is a case variant of it, whose lowercase IS a substring of `t.lower()`.
    Stripping the leading global flag groups once and walking the body with
    `fold=False` proves `vector_store` whole.

    Never LOOSER than the folded DNF on an ASCII text: every folded fragment is a
    substring of the unfolded run it was cut from, so a text holding the run holds
    the fragment. `evaluate` tests it AFTER the shipped DNF has admitted a file,
    never instead of it, which keeps the audited seam the floor and its
    substitution tests meaningful.

    Reaches the PRIVATE walks only -- never `required_literals` or
    `required_literal_sets` -- so a tool counting those two as module globals
    (`tools/scan_cost.py`) reads the same counters, and the pins on their call
    sites hold. Every leading group is stripped here, not just the first, because
    `(?m)(?i)foo` is a legal pattern whose `i` the walk would otherwise re-read
    one level down and turn the fold back on. For a pattern with no leading `(?i)`
    the walks receive the same body under the same `fold`, so the answer equals
    `required_literal_sets(pattern)` by construction. The verbose refusal is
    repeated here for the same reason the walks are reached directly: this path
    never passes through `required_literals`, where that guard lives.
    """
    if _VERBOSE_FLAG_RE.search(pattern):
        return None
    stripped = pattern
    while True:
        body, _folded_flag = _strip_inline_flags(stripped)
        if body == stripped:
            break
        stripped = body
    proved = _prove_literals(stripped, 0, False)
    if proved is None:
        return None
    sets = _prove_literal_sets(stripped, 0, False)
    if sets is None or not all(conjunction & proved for conjunction in sets):
        return tuple(frozenset({literal}) for literal in sorted(proved))
    return sets


#: One leading GLOBAL flag group, its letters captured. ANCHORED, unlike
#: `_INLINE_FLAGS_RE`: eligibility below is a claim about the flags in effect over
#: the WHOLE pattern, and a group appearing anywhere later is either scoped or a
#: pattern `re` refuses to compile at all, so neither says anything about them.
#: Only `i`, `m` and `s` for the reason `_INLINE_FLAGS_RE` gives -- `(?x)` changes
#: what a character IS, so a body read under it may not be reasoned about here.
_LEADING_FLAG_GROUP_RE = re.compile(r"\A\(\?([ims]+)\)")

#: A SCOPED flag group opening the pattern, letters captured. It says something
#: about the whole pattern only when its `)` is the pattern's last character, which
#: `_group_close` decides; flag-OFF spellings (`(?i-s:`) never match, so they stay
#: refused exactly as `_SAFE_GROUP_OPENERS` refuses them inside a body.
_LEADING_SCOPED_GROUP_RE = re.compile(r"\A\(\?([ims]+):")

#: Escape letters whose next characters NAME a code point rather than spell it:
#: `\x4a`, `\u004a`, `\U0000004a` and `\N{...}` all denote `J` without an `A-Z` in
#: sight, so the raw pass matches `J` and a folded pass can never see it. Digits
#: join them in `_fold_body` (`\112` is octal `J`; `\1` is a backreference).
_CODE_POINT_ESCAPES = frozenset("xuUN")

#: The only things a `(?` inside a body may open. Every other extension --
#: `(?P<Name>`, `(?P=name)`, `(?#Comment)`, a scoped `(?s:` or flag-OFF `(?-i:` --
#: carries text whose case is either significant or unknowable once folded.
_SAFE_GROUP_OPENERS = (":", "=", "!", "<=", "<!")


def _folded_fast_path(pattern: str) -> str | None:
    r"""The pattern to run over `text.lower()`, or None to run `pattern` as given.

    The published guarantee, and the only thing a caller may rely on:

        If it returns a string `q`, then for every text `t` where `t.isascii()`,
        `re.compile(pattern, re.MULTILINE).finditer(t)` and
        `re.compile(q, re.MULTILINE).finditer(t.lower())` yield the SAME spans in
        the same order.

    So the caller's rule, and the only one this proves: substitute `q` over the
    folded text only for a text that `isascii()`. `None` means "run the original",
    which is why every rejection below is free -- it costs a case-insensitive regex
    pass and can never cost a verdict. Measured on this repo's own register and
    corpus, the accepted patterns run 2.96x faster folded, because IGNORECASE
    defeats the literal prefilters inside `re` itself.

    Accepted only when all four hold, and each one is a soundness condition rather
    than a convenience:

    * The pattern OPENS with a global flag group (after the normalising below). A
      group anywhere else is scoped, so the flags in effect at the top are not
      knowable from it.
    * That group contains `i`. Without IGNORECASE the raw pass is already the fast
      one, and folding the text would CHANGE which strings match.
    * The body is ASCII. A non-ASCII body character may be a case-variant of an
      ASCII letter -- U+017F matches `s` and U+0130/U+0131 match `i` under
      IGNORECASE, the pair `_FOLD_UNSAFE` already names -- which the RAW pass
      finds in ASCII text while the folded pass cannot. 0 of 361 live patterns
      carry one (measured); refused anyway, because the register is data
      consumers write and the direction of that miss is an inverted verdict.
    * Every body token is one `_fold_body` classifies as fold-safe; anything else
      is refused, never guessed at. Refused: an uppercase escape (`\S`, `\B`,
      `\W` are COMPLEMENTS of classes the fold moves characters across); a
      numeric or named code point (`\x4a`, `\u004a`, `\U0000004a`, `\112`,
      `\N{...}` all spell `J` with no `A-Z` in sight); an uppercase ESCAPE inside
      a class (`[\S]`, `[\s\S]`); a class range that is not wholly `a-z`, `A-Z`
      or `0-9` (`[@-_]` holds `A-Z`, so it matches `a` raw and nothing folded,
      and `[A-z]` straddles both cases); and any `(?` other than
      `(?:`, `(?=`, `(?!`, `(?<=`, `(?<!` -- which is how every scoped flag-OFF
      spelling (`(?-i:`, `(?s-i:`, `(?m-i:`) is refused: it re-enables case
      sensitivity inside a region whose distinction the fold has ALREADY
      destroyed, so `(?i)a(?s-i:b)` over `"aB"` would match FOLDED and not raw.

    Three spellings are NORMALISED to that single leading group first
    (`_global_flags`), each because it denotes exactly the same flags over exactly
    the same body: consecutive leading groups merge (`(?is)(?i)x` reads as
    `(?is)x`, later groups adding only letters not yet seen), and a scoped group
    whose `)` is the pattern's LAST character is the whole pattern
    (`(?i:a|b)` reads as `(?i)a|b`). A scoped group that ends anywhere earlier
    (`(?i:a)b`, `(?i:a)+`) leaves text outside it case-SENSITIVE, so it is refused.

    The flag group is REWRITTEN rather than dropped: `(?is)x` -> `(?s)x`,
    `(?im)x` -> `(?m)x`, `(?i)x` -> `x`, with the surviving letters in their
    original order. Dropping the whole group would silently take DOTALL or
    MULTILINE with it and change the match. The ONLY body change is lower-casing
    an `A-Z` plain literal outside an escape, inside a class or not
    (`(?i)MaxTurnsExceeded` -> `maxturnsexceeded`, `(?i)[A-Z_]` -> `[a-z_]`):
    under IGNORECASE a class matches a letter iff it holds either case of it, and
    the lowered class holds the lowered letter in exactly those cases. Escapes are
    copied byte-for-byte, since lower-casing `\S` would rewrite it into `\s`.
    """
    parsed = _global_flags(pattern)
    if parsed is None:
        return None
    flags, body = parsed
    if "i" not in flags:
        return None
    folded = _fold_body(body) if body.isascii() else None
    if folded is None:
        return None
    kept = flags.replace("i", "")
    return (f"(?{kept})" if kept else "") + folded


def _global_flags(pattern: str) -> tuple[str, str] | None:
    """The flag letters in effect over the WHOLE pattern and the body they govern,
    or None when no leading group decides them.

    Leading global groups merge in first-seen order; a later group contributes
    only letters not already present, so a single group keeps its letters exactly
    as authored and every rewrite accepted before merging existed is unchanged.
    Failing that, a leading scoped `(?flags:` counts only when it closes on the
    final character -- otherwise some text sits outside its flags.
    """
    letters = ""
    rest = pattern
    while (match := _LEADING_FLAG_GROUP_RE.match(rest)) is not None:
        letters += "".join(ch for ch in match.group(1) if ch not in letters)
        rest = rest[match.end():]
    if letters:
        return letters, rest
    scoped = _LEADING_SCOPED_GROUP_RE.match(pattern)
    if scoped is None or _group_close(pattern, scoped.end()) != len(pattern) - 1:
        return None
    return scoped.group(1), pattern[scoped.end():-1]


def _group_close(pattern: str, start: int) -> int | None:
    """Index of the `)` closing the group whose contents begin at `start`, or None
    when it never closes. An escaped `\\(`/`\\)` and a paren inside a class are
    literals, so counting them would misplace the close and unwrap a group that
    does not in fact span the pattern."""
    depth = 1
    i = start
    while i < len(pattern):
        ch = pattern[i]
        if ch == "\\":
            i += 2
            continue
        if ch == "[":
            end = _class_span_end(pattern, i)
            if end is None:
                return None
            i = end
            continue
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return None


def _class_span_end(pattern: str, i: int) -> int | None:
    """Index just past the `]` closing the class opening at `pattern[i]`, by `re`'s
    own reading (a `]` first in the class is a literal), with no judgement on what
    the class holds -- `_class_end` makes that judgement once the body is known."""
    j = i + 1
    if pattern[j:j + 1] == "^":
        j += 1
    if pattern[j:j + 1] == "]":
        j += 1
    while j < len(pattern):
        if pattern[j] == "\\":
            j += 2
        elif pattern[j] == "]":
            return j + 1
        else:
            j += 1
    return None


def _bad_escape(nxt: str) -> bool:
    """True when `\\` + `nxt` is an escape the fold cannot carry: an uppercase one
    INVERTS a class (`\\S`), and a digit or `xuUN` names a code point by number."""
    return nxt.isdigit() or nxt in _CODE_POINT_ESCAPES or "A" <= nxt <= "Z"


def _range_ok(lo: str, hi: str) -> bool:
    """A class range survives the fold only when it cannot straddle a letter case:
    `[@-_]` holds `A-Z`, so under IGNORECASE it matches `a` raw and never folded,
    and `[A-z]` holds `[\\]^_` besides. A wholly `A-Z` range lowers to the same
    range in `a-z`, so it is as safe as one authored that way."""
    return any(first <= lo <= last and first <= hi <= last
               for first, last in (("a", "z"), ("A", "Z"), ("0", "9")))


def _class_end(body: str, i: int) -> int | None:
    """Index just past the `]` closing the class that opens at `body[i]`, or None
    when the class holds anything this module will not reason about."""
    j = i + 1
    if body[j:j + 1] == "^":
        j += 1
    first = j
    while j < len(body):
        ch = body[j]
        if ch == "]" and j > first:
            return j + 1
        if ch == "[":
            return None
        if ch == "\\":
            if j + 1 >= len(body) or _bad_escape(body[j + 1]):
                return None
            j += 2
            if body[j:j + 1] == "-" and body[j + 1:j + 2] not in ("]", ""):
                return None  # an escaped endpoint: `[\--/]` spans letters unseen
            continue
        j += 1
        if body[j:j + 1] == "-" and body[j + 1:j + 2] not in ("]", ""):
            if body[j + 1] == "\\" or not _range_ok(ch, body[j + 1]):
                return None
            j += 2
    return None


def _fold_body(body: str) -> str | None:
    """The body to run over folded text, or None when any token is not fold-safe.

    Refuse-by-default: every token is either classified safe or the whole pattern
    runs as authored. The ONLY rewrite is lower-casing an `A-Z` plain literal
    outside an escape -- `(?i)MaxTurnsExceeded` matches exactly what
    `maxturnsexceeded` matches in folded text. A class is lowered whole: the
    ASCII body and `_class_end`'s refusal of every uppercase escape (`[\\S]`) mean
    the only characters `.lower()` can change there are plain `A-Z` letters.
    Escapes outside a class are copied verbatim, because lower-casing `\\S` would
    turn it into its own complement.
    """
    out: list[str] = []
    i = 0
    while i < len(body):
        ch = body[i]
        if ch == "\\":
            if i + 1 >= len(body) or _bad_escape(body[i + 1]):
                return None
            out.append(body[i:i + 2])
            i += 2
        elif ch == "[":
            end = _class_end(body, i)
            if end is None:
                return None
            out.append(body[i:end].lower())
            i = end
        elif ch == "(" and body[i + 1:i + 2] == "?":
            if not body.startswith(_SAFE_GROUP_OPENERS, i + 2):
                return None
            out.append("(?")
            i += 2
        else:
            out.append(ch.lower() if "A" <= ch <= "Z" else ch)
            i += 1
    return "".join(out)
