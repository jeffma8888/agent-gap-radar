# agent-gap-radar

> **Layer: an instrument above the stack.** It names where in an agent stack a gap lives and ranks it by evidence class; it implements no layer itself.

Evidence-first gap radar for AI agent infrastructure: find where agents actually break, rank it honestly, then hand the top gap to a build loop.

Most "state of AI agents" content is a reading list. This is a register, and then an instrument: `radar scan` points the register at one of *your* repos and tells you which of these gaps that specific project actually has. Every gap in `gaps/` is a JSON record with a fixed schema, a closed taxonomy, at least one verbatim citation with a resolvable locator, and two scores that are deliberately kept apart: how much the gap matters, and how well we actually know it is real. The last command turns the top-ranked gap into a `prd.json` that an autonomous build loop consumes directly, so research changes what gets built instead of accumulating.

## Why the two scores never get blended

`priority` is a weighted sum of the three 1-5 inputs -- severity x3, frequency x2, tractability x1 -- normalised to 0.0-10.0. `confidence` is derived only from evidence quality: the strongest source class sets the ceiling, two citations differing in both class and source document add a point (two labels on one URL earn nothing), and anything sourced solely from model output scores zero no matter how much of it there is.

Blend them and a well-cited small problem outranks a poorly-cited large one, with no way to see which input moved. So the ranking sorts on `priority` and applies a visible `confidence` floor instead. Records below the floor are printed in their own section rather than deleted, because a weakly-sourced gap is a research task, not a mistake.

That distinction is the whole reason `GAP-010` is in the register: it is a widely-repeated market statistic whose primary survey is not linked, so it scores confidence 1 and is excluded from the ranking by the tool's own rule. A credibility ladder that never excludes anything is decoration.

## Quickstart

```bash
uv sync
uv run radar validate .          # schema-check every record; exit 2 on any problem or on zero records
uv run radar validate . --json   # the same verdict as one object per problem (kind, file, loc, msg), for a CI gate; no document when nothing was examined
uv run radar list .              # one line per record, below-floor rows flagged
uv run radar list . --match memory  # only records whose title, problem, symptom, why_now, existing, build_hypothesis or tags contain the text (case-folded literal substring, not a regex); below-floor matches are still shown, flagged
uv run radar list . --near sandbox,snapshot,file,checkpoint  # a builder's pitch (a quoted sentence works too; punctuation separates words): records whose title, problem or symptom share a word with it, most shared words first; a display order only, never a change to priority, confidence or the floor; below-floor rows stay listed and flagged, and the records left out are counted on stderr
uv run radar list . --floor 3       # the same listing against a stricter confidence floor (default 2); below-floor rows are flagged, never dropped
uv run radar list . --layer context-memory --json  # one taxonomy layer's listing as a stable JSON object, for a consumer
uv run radar report .            # the full ranked radar (markdown)
uv run radar report . --floor 3 --layer context-memory  # the radar of one layer at a stricter confidence floor (default 2); below-floor records keep their own section
uv run radar report . --match memory  # the radar of one idea: every section narrowed to the records `list --match` shows
uv run radar show GAP-003 .      # one gap in depth, with evidence and quotes
uv run radar show GAP-003 . --json  # the same gap as a stable JSON object, for a consumer
uv run radar prd .               # emit a build-loop prd.json for the top gap
uv run radar prd . --floor 3       # the top-ranked gap that clears a stricter confidence floor (default 2)
uv run radar prd . --gap GAP-003 --project my-agent --with-fixtures  # a chosen gap under your project name, inlining the reproduction sample's file contents instead of a pointer
uv run radar prd . --layer cost-governance --match spend   # the top-ranked gap inside the domain `list` would show under the same flags
uv run radar prd . --after prd.json > next.json   # once the loop has set every story in prd.json to "passes": true, skip its gap and write the next; no status is changed
uv run radar prd . --from-scan scan.json > prd.json   # the prd `scan --prd` would print for a committed scan --json document, without scanning again; confidence still comes from the register
uv run radar prd . --near sandbox,shell,cloud,credentials   # a builder's pitch (a quoted sentence works too): hand off the gap `list --near` ranks first for it, among gaps above the floor; a pitch that shares no word with one is refused, never swapped for the top gap
uv run radar taxonomy            # the fixed vocabularies
uv run radar taxonomy --json     # the same vocabularies as one object, for a consumer
uv run radar diff OLD NEW        # what changed between two register states (two directories you materialise)
uv run radar diff OLD NEW --json  # the same comparison as a stable object, for a machine consumer
uv run radar diff OLD NEW --exit-code  # same document, but exit 1 when NEW lost a record or reopened a gap, 2 when OLD is an empty baseline
uv run radar diff old-scan.json new-scan.json  # two committed `scan --json` documents of one target: verdict transitions only (add --json for an object)

uv run radar scan ../my-service --gaps gaps          # which gaps does THIS repo have?
uv run radar scan ../my-service --gaps gaps --json   # the same, for a CI gate
uv run radar scan ../my-service --gaps gaps --prd    # build against its worst finding that clears the floor; the prd carries that finding's verdict and path:line locators under "finding"
uv run radar scan ../my-service --gaps gaps --layer context-memory  # only gaps in one taxonomy layer
uv run radar scan ../my-service --gaps gaps --match memory  # only gaps whose prose mentions memory, as `list --match`
uv run radar scan ../my-service --gaps gaps --gap GAP-003 --exit-code --floor 3  # apply only that record's checks (an unknown id is refused); exit 1 only if it is PRESENT and clears a stricter confidence floor (default 2)
uv run radar scan ../my-service --gaps gaps --exit-code  # same report, but exit 1 if it has an above-floor gap, 2 with an empty stdout if it has no verdict, e.g. an above-floor UNKNOWN (for CI)
uv run radar scan ../my-service --gaps gaps --prd > prd.json && uv run radar scan ../my-service --gaps gaps --closes prd.json  # after the build loop: exit 0 only if that prd's gap now scans ABSENT, 1 while it is still PRESENT, 2 for any other verdict, e.g. NOT_APPLICABLE once the code was merely deleted; a prd written with --exclude records its globs and --closes re-applies them
uv run radar scan ../my-service --gaps gaps --exclude 'vendor/**'  # leave a committed vendored copy out of every check; the document names the glob and how many files it removed
uv run radar scan ../my-service --gaps gaps --name my-service --json > baseline.json && uv run radar scan ../my-service --gaps gaps --name my-service --exit-code --baseline baseline.json  # exit 1 only for an above-floor gap the baseline did not carry
```

In CI the runner names the checkout's directory (`app`, `workspace`), which is why the last line above pins the same `--name my-service` on both runs: the gate then compares the name you chose rather than the directory's, and a different name is still refused.

An installed radar (for example through uv tool install or pip install) carries a bundled copy of the register it was built with, so it works from inside your own repository with no checkout of this one: when no register path is given and the current directory has no gaps/ directory, every register verb (validate, list, report, show, prd, and scan without --gaps) reads that bundled copy. A typed path, including a typed `.`, a local gaps/ directory, even an empty one, and a current directory that is itself a register always take precedence over it. The current directory counts as a register when any file name in it, read in any letter case, starts with gap- and contains .json, the same rule the loader uses, so gap-020-lower.json is read and a near-miss such as GAP-020-x.JSON is refused locally rather than swapped for the bundled copy.

## Documents in this repo

The other tracked Markdown documents carry the parts of this project the README only points at. The Provenance column is the part to read before typing: some of these are written by the build loop, so a hand edit there is lost on its next pass.

| Document | What it is | Provenance |
|---|---|---|
| `REGISTER.md` | The whole register as one ranked document -- what a builder reads before starting a project, with nothing installed and nothing to run. Generated, so never hand-edit it: regenerate with `uv run radar report . > REGISTER.md` | generated by the build loop |
| `VISION.md` | The fixed intent: what this register is for, what is out of scope, and what done means | hand-maintained |
| `docs/CONSUMER_CONTRACT.md` | What a build loop or a CI job may rely on -- the stable CLI surface, the on-disk record shape, and the keys each JSON payload publishes. Read it before wiring the `--json` invocation above into a gate | hand-maintained |
| `research/CANDIDATE_CONTRACT.md` | What an unattended research pass must hand back for the inbox gate (`tools/promote.py`) to accept it | hand-maintained |
| `PRODUCT.md` | The roadmap: one row per increment with its state, plus a done ledger entry per iteration | generated by the build loop |
| `DIRECTIONS.md` | The build loop's own working notes -- the candidate slate each iteration chose from, and what it shipped | generated by the build loop |
| `docs/ROADMAP_NOTES_ARCHIVE.md` | The long Notes of shipped roadmap rows, moved here verbatim so the roadmap index stays terse; each shipped row keeps a pointer to its entry | generated by the build loop |
| `PRODUCT_ARCHIVE.md` | The oldest done ledger entries of the roadmap, moved here verbatim so the roadmap index stays short; the roadmap keeps a one-line pointer to it | generated by the build loop |

## Scanning a real target

A register tells you what tends to break. A scan tells you what *your* project has. Each record can carry a `check`: a declarative rule, evaluated against a target repository, that reports one of five verdicts per gap with file:line evidence.

The rules are **data, not code**. A register that carried executable rules would be a remote-code-execution surface for anyone who pulled a shared one.

### Five verdicts, never collapsed -- collapsing them is how a tool starts lying

| Verdict | Meaning |
|---|---|
| `PRESENT` | the gap signature was found in this target |
| `ABSENT` | a mitigation was **positively identified** |
| `NOT_APPLICABLE` | the gap cannot apply here (the precondition is missing) |
| `MANUAL` | static analysis cannot honestly decide, so it asks a question instead |
| `UNKNOWN` | no verdict: the check could not run, or its search was incomplete |

Three invariants make the output trustworthy rather than merely confident:

**`ABSENT` requires positive evidence of a mitigation.** The absence of a bad pattern is silence, not safety. A target where neither signature appears is reported `MANUAL`, with the question a human should answer.

**Both signatures matching yields `MANUAL`, not a pass.** A partial mitigation is the genuinely dangerous case, so it escalates to a human instead of being reported as safe.

**A mitigation named only by a test is not a mitigation.** `mitigated_when` is evaluated with test paths excluded. This was a real, proven false negative before it was a rule: a target that exhibits a gap continuously came back `ABSENT` because a test file merely *spelled* the mitigation. Credited from test text, a thorough suite reads as healthier than untested code, which inverts the signal.

**What a scan reads.** In a git repository a scan reads exactly the files `git ls-files` lists, so untracked and gitignored files are never read, but committed vendored code is scanned like any other tracked file by default; a scan given --exclude GLOB (repeatable, matched against the target-relative path in the register's own glob dialect) leaves those files out of every check, and the document displays the globs and how many files they removed, so an exclusion never silently narrows a gate. A tracked file that is radar's own output -- a scan document or a prd hand-off a build loop committed into the target, recognised by its shape and never by its name -- is read by no rule, because it quotes the register's own vocabulary and is prose that never runs; the document names each such file on its Radar documents: line, so that skip is displayed, never silent. Outside git, a scan walks the whole tree and prunes only directories named `.git`, `.venv`, `venv`, `node_modules`, `__pycache__`, `.pytest_cache`, `dist`, `build`, `.mypy_cache`, `.ruff_cache`, `.tox` or `target`, so a vendored package is scanned there too. A locator inside vendored code is real evidence about the code you ship, not noise to discount. A prose file (.md, .markdown, .rst or .adoc, in any case) that a check reaches only through a wildcard glob that names no file kind can show a gap but never clear one, because a README that names a missing safeguard is what a project without that safeguard writes. Locators are ranked code-first and capped, with the suppressed remainder named; they are evidence that a signature exists, not a list of places to fix. A target holding a `.git` entry (a directory or a gitfile) whose tracked-file listing fails -- git not found, a non-zero exit such as a corrupt index, or a timeout -- is refused with exit 2 and an "Error: cannot list the tracked files of git target (reason)" line rather than walked, because the walk would read the untracked and gitignored files the listing exists to leave out; an empty repository, whose listing succeeds with no files, is still walked. A scan launched from a git hook or CI step lists the target's own tracked files, because git's repo-local environment variables are ignored.

`MANUAL` is a first-class result and usually the majority verdict. A tool that answered every question would be guessing at most of them.

## How a check earns its place

Every automated check ships a **known-bad and a known-good fixture**, and a parametrized test asserts it fires on one, stays silent on the other, and reports a location. A detector nobody proved against a known-bad sample reports health it never measured, which is worse than no detector. A separate test fails if the register ever contains zero automated checks, so the suite cannot pass vacuously.

New records arrive through a gated inbox (`tools/promote.py`), because the register is fed by unattended research passes. A candidate is refused, with a written reason, unless it parses, cites at least one non-zero-weight source with a fetchable locator and a real excerpt, proves its check two-sided against its own fixtures, and is not a restatement of a check already in the register. Ids are assigned by the gate: context-free parallel agents cannot coordinate numbering, so letting them try guarantees collisions.

Quotes are then checked against the live page (`tools/verify_quotes.py`, network, out of band). A fabricated quote on a real, resolving URL is the one defect every offline signal reports as fine.

## What a gap record looks like

Records are closed-vocabulary on purpose. A gap that does not fit an existing `layer` is an argument to change the taxonomy in a pull request, not a free-text label, because free text is what turns a register into a junk drawer.

| Field group | Purpose |
|---|---|
| `layer`, `gap_type`, `status` | Where in the stack it lives, what kind of gap it is, and how far it has moved from open to addressed. `status` is a closed vocabulary of several values, not a yes/no; `radar taxonomy` publishes them with a gloss each |
| `problem`, `symptom`, `why_now` | The gap in the voice of the person hurt by it, what an operator observes, and why it is not already solved |
| `existing` | Partial solutions, each with the reason it falls short |
| `severity`, `frequency`, `tractability` | The three inputs to `priority`, 1-5 each |
| `evidence[]` | Source class, title, locator, date, and a verbatim quote. A citation with no excerpt is rejected by the schema |
| `build_hypothesis` | If we built one thing against this gap, what would it be |

## The evidence ladder

Source classes are ranked, and the ranking is load-bearing because confidence is computed from it rather than asserted in prose.

Strongest first: `incident-postmortem`, `first-party-field`, `peer-reviewed`, `maintainer-primary`, `vendor-primary`, `practitioner-report`, `survey-aggregate`, `secondary-summary`, `model-output`.

`model-output` carries weight zero. An LLM's opinion about the state of agent infrastructure is a hypothesis to check, never evidence, and a record whose only support is model output cannot clear any floor above zero.

## From gap to build

`radar prd` emits the `prd.json` shape used by Ralph-style loops: ordered stories, `passes` flags, verifiable acceptance criteria. Three properties are enforced by tests:

The first story is always a failing reproduction of the gap, because a loop handed a specification optimises the specification. Give it a red test and the target is unambiguous.

The emitted document carries the source gap's evidence forward, so the loop building the mitigation can see the citation that justified the work.

The payload declares whether the gap is statically detectable at all -- and where it is, it names where the register's own two-sided sample lives, as a pattern matching the gap's record file, so the reproduction story is a transcription rather than an invention. Where the register holds no signature, it says so instead of sending a loop to hunt for one.

## Current register

The register grows: unattended research passes propose records and the gate above decides which land. For the current contents run `uv run radar list .`, one line per record with below-floor rows flagged, or `uv run radar report .`, which prints the count, the ranking, and the below-floor section separately. Counts are deliberately not restated here, because a hand-maintained summary of a machine-updated source decays silently and then misleads with authority.

To review what a pass actually changed, `radar diff OLD NEW` compares two register states you materialise yourself: records added, records removed, and for records on both sides the changes in a closed set of ten fields -- `status`, `layer`, `gap_type`, the three `priority` inputs, the two derived scores, the citation count, and the distinct source documents (`sources`, each locator normalised exactly as `confidence` counts it). Free prose is never compared, so a rewording is not a change, and the two derived scores are printed as separate lines, never blended. There is deliberately no git integration: it takes two directories, so the tool has no opinion about how you produced them. Given two regular files instead, it reads them as two `scan --json` documents of the same target and lists only verdict transitions (`Verdict changed`, `Only in old`, `Only in new`), applying no confidence floor; it is a report, not a gate, so it refuses `--exit-code`.

For the current record count and the layers they span, run `uv run radar list .`. `GAP-010` is retained *below* the confidence floor as a worked example of the ladder doing its job.

The first-party records cite specific incidents in [agent-failure-modes](https://github.com/jeffma8888/agent-failure-modes), a corpus of post-mortems from running autonomous multi-agent build loops, so a reader can check the claim rather than take it on trust.

## Checking the citations

Locators are verified out of band, never in the test suite: `uv run python tools/check_locators.py gaps` for reachability, and `uv run python tools/verify_quotes.py --gaps gaps` to confirm each quote is verbatim on the page it cites. The suite is offline by contract, and a test that needs the network fails on a plane and in CI without egress, which teaches a team to ignore red. Both tools read the register at run time, so neither claim needs to be restated in prose to stay true.

## Design constraints

Offline-first: no network access at runtime or in tests. One runtime dependency (pydantic v2). Deterministic output, so a report can be committed and diffed. Python 3.12+, uv-managed.

Cost claims are re-derived, never remembered: `uv run python tools/scan_cost.py --json` counts one real scan -- gap records, content-rule evaluations, file decodes against distinct decoded paths, literal-set proofs, and the distinct evaluation keys under each candidate memo key. It publishes counts and never durations, because a duration is not reproducible on another machine and a committed one decays while still looking precise, and it prints to stdout rather than writing a file, for the same reason.

## Part of a pipeline

A gap says what is missing; a practice says what to do. The two registers are linked by tag:

- Practices in [`agent-practice-index`](https://github.com/jeffma8888/agent-practice-index) that mitigate a gap here carry `gap:GAP-NNN`, so `practice list . --tag gap:GAP-003` answers "what does the industry already say about closing this gap?" while a gap's `build_hypothesis` says what to build.
- Both registers cite [`agent-failure-modes`](https://github.com/jeffma8888/agent-failure-modes) rules as evidence and grade confidence on the **same evidence ladder** (`model-output` = 0), so their numbers are comparable.
- `tools/check_locators.py` originated here and is ported verbatim into the practice index, so both registers prove their citations resolve the same way.

Full data flow and commands: the `ECOSYSTEM` document at the root of [`agent-practice-index`](https://github.com/jeffma8888/agent-practice-index).

## License

MIT
