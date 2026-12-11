# Foundry directions

foundry directions -- agent-gap-radar
  iter-467
    lenses: narrative-and-docs (HEAD `07aaa10`, clean tree), new-capability (HEAD `07aaa10`, clean tree)
    - Candidate A1 -- The contract's published reason for `--floor 2` is arithmetically false: confidence 2 cannot be reached, and 8 above-floor records rest on ONE source (re-proposal of iter-449 A1 / iter-455 A2)
    - Candidate A2 -- The Defaults section's own warning against remembered counts remembers a stale count: "there are ten", while the table has had 11 rows since iter 294
    - Candidate A3 -- Open roadmap row 118 still prices its prize at "23 patterns ... a quarter of the regex wall", but the committed census says 2 of 370 proofs on the self-scan, and iter 465 (row 187) shipped next to it without touching it (re-proposal of iter-466 B1)
    - Candidate B1 -- `radar prd --near TEXT`: a builder's one-sentence pitch picks the build-loop hand-off, as `list --near` already ranks the screen (re-proposal of iter-462 A1 / iter-457 B3)
    - Candidate B2 -- `radar scan --gap` accepts a SET: a team gates CI on exactly the gaps it has fixed, in one scan (re-proposal of iter-462 A3)
    - Candidate B3 -- `radar report --void DOC`: the register-wide retraction what-if, re-deriving every citing record's confidence with one source document voided and DISPLAYING who sinks below the floor (re-proposal of iter-456 A2 / iter-437 B3 / iter-436 A2)
    winner: B1
    ship: pending (not yet decided)
  iter-466
    lenses: performance-and-throughput (HEAD `4b5645f`, clean tree), narrative-and-docs (HEAD `4b5645f`, clean tree)
    - Candidate A0 -- OPERATOR pin 2026-12-11 (ride-along): behaviour cells for the iter-465 clause gate's `(?i)` fold of RUNS
    - Candidate A1 -- anchored first-match search: an alternation whose every alternative opens with a literal is tried only where one of those literals occurs (79 % of the self-scan's regex passes, 1.93 s -> 0.87 s, 0 differing first matches)
    - Candidate A2 -- ski-rental for the per-rule prefilter proofs: a rule pays its ~0.3 ms proof only after its unfiltered regex passes have read about as many bytes as the proof costs (warm small-target scan 0.136 s -> ~0.035 s, cold CLI 0.53 s -> ~0.40 s)
    - Candidate A1 -- OPERATOR PIN 2026-12-11 (ride-along): behaviour cells for the iter-465 clause gate's `(?i)` fold of RUNS
    - Candidate B1 -- Roadmap row 118 reports a prize that is gone: "23 patterns prefilter on NOTHING ... a quarter of the regex wall" vs 1 pattern (2 of 370 evaluations) at HEAD
    - Candidate C1 -- `radar --help` still says `diff` "Report[s] what changed between two register states", and `diff --exit-code` help omits that it refuses two scan documents with exit 2 (re-proposal of iter-455 A3 / iter-461 A2)
    winner: C1
    ship: PUSHED 07aaa10
  iter-465
    lenses: simplification-and-deletion (HEAD `c083d71`, clean tree), performance-and-throughput (HEAD `c083d71`, clean tree)
    - Candidate A1 -- repair the 3 malformed shipped roadmap rows (108, 109, 134) and archive them by the general iter-368 rule, deleting the `MALFORMED_RESIDUE` special case
    - Candidate A2 -- delete `checks.is_test_path`, the test-only second entry point to `TEST_PATH_RE`, and retarget its classification rows at the path the scan runs (re-proposal of iter-464 B2)
    - Candidate A3 -- collapse `cli._fail` into `cli.fail`: one refusal emitter under one name (re-proposal of iter-423 A1)
    - Candidate B1 -- the literal prefilter adds an any-of clause for EVERY mandatory group alternation, so 5,373 of the self-scan's 14,240 no-match regex passes (1.46 s, 19 %) are skipped
    - Candidate B2 -- the default side of the suite's remaining "variant vs default" two-scan nodes is served from `tests/_selfscan.py`: 45 full-register self-scans (759 worker-s) drop to 30 or fewer
    - Candidate B3 -- memoise the per-pattern literal-set proof and fast-path classification for the life of the process: a small in-process scan goes 0.091 s -> 0.035 s (re-proposal of iter-393 B2 / iter-399 B3 / iter-400 A2)
    winner: B1
    ship: PUSHED 4b5645f
  iter-464
    lenses: integration-and-adoption (HEAD `ec77211`, clean tree), simplification-and-deletion (HEAD `ec77211`, clean tree)
    - Candidate A1 -- `scan --json` names the check rule behind each verdict, so a committed `--baseline` gate can tell "the register changed this check" from "the target regressed"
    - Candidate A2 -- `radar diff OLD NEW` reports a changed check, so the upgrade preview stops printing `Changed (0)` for an edit that flips verdicts on real targets (re-proposal of iter-410 A1 / iter-420 A1)
    - Candidate A3 -- a source-checkout run (`uv run --project <checkout> radar ...`) reads the checkout's own `gaps/`, instead of silently answering from an empty register (re-proposal of iter-458 B2 / iter-463 B2)
    - Candidate B1 -- retire the 4 `open` roadmap rows whose defect is gone at HEAD (64, 70, 81, 144) and take them out of the `**Next up:**` pointer, before the committed 100,000-char brake turns the suite red (re-proposal of iter-459 A1)
    - Candidate B2 -- delete `checks.is_test_path`, the test-only second entry point to `TEST_PATH_RE`, and point its 15 classification rows at the path the scan actually runs
    - Candidate B3 -- retire `tools/promote.py`'s three private aliases of `agent_gap_radar.lookalike` (`_LOOKALIKE_STOP`, `_LOOKALIKE_TOKEN`, `_lookalike_tokens`), so "resembles" has one definition under one name (re-proposal of iter-459 A2)
    winner: B1
    ship: PUSHED c083d71
  iter-463
    lenses: integration-and-adoption (HEAD `eb5dae0`, clean tree)
    - Candidate A1 -- (OPERATOR PIN 2026-12-08) CHK-070 / GAP-071: generic `namespace:` / `namespace=` / `rls` tokens count only next to tenant vocabulary on the same line
    - Candidate A2 -- CHK-071 / GAP-072: the reversed-order arm credits prose, so a comment saying "tenant_id ... filter" reads ABSENT
    - Candidate A3 -- A committed decoy-corpus brake: every record's own `bad` fixture must not flip to ABSENT when the pin's six unrelated files are added
    - Candidate A1 -- OPERATOR PIN 2026-12-08: CHK-070 (GAP-071) counts its generic `namespace:` / `namespace=` / `rls` tokens only when tenant vocabulary is on the same line
    - Candidate B1 -- a published `.pre-commit-hooks.yaml`, so a consumer adopts the gate in three lines of config, with `pass_filenames: false` and the baseline form held by a test
    - Candidate B2 -- a source-checkout run (`uv run --project <checkout> radar ...`) reads the checkout's own `gaps/` instead of silently answering from an empty register
    winner: A1
    ship: PUSHED ec77211
  iter-462
    lenses: new-capability (HEAD `71db7cc`, clean tree), hardening/DX (HEAD `71db7cc`, clean tree)
    - Candidate A1 -- `radar prd --near TEXT`: a builder's pitch picks the build-loop hand-off, as `list --near` already ranks the screen
    - Candidate A2 -- A record carries named near-miss `cases` beyond its one good/bad pair, and the promote door plus the anti-fail-open harness run them
    - Candidate A3 -- `radar scan --gap` is repeatable: a team gates on exactly the set of gaps it has fixed, as `--layer` already unions
    - Candidate B1 -- a repeated single-valued flag is refused when its values differ, so `--floor 9 --floor 1` stops silently lowering the floor
    - Candidate B2 -- CHK-062 (GAP-063)'s exact-match assert pattern gets a measured linear rewrite, and a brake pins its time on adversarial input
    - Candidate B3 -- the roadmap goes red in about 8 iterations: move the 160 shipped board rows verbatim into PRODUCT_ARCHIVE.md before `PRODUCT_MAX_CHARS` fails the suite
    winner: B1
    ship: PUSHED eb5dae0
  iter-461
    lenses: narrative-and-docs (HEAD `384f6bb`, clean tree)
    - Candidate A1 -- OPERATOR PIN 2026-12-08b: CHK-057 (GAP-058) brace-side span widened to one level of balanced braces, and the rationale names the depth-2 blind spot and every verdict it promises
    - Candidate A2 -- `radar --help` and `diff --exit-code` help still describe a register-only diff; the `--exit-code` line promises exit 0/1 for an invocation that refuses with exit 2
    - Candidate A3 -- roadmap rows 64 and 70 claim "no `*_ARCHIVE.md` file exists" and "this product never did the index/archive split"; both are false, and the committed brake is 3,393 chars away
    - Candidate P1 -- OPERATOR 2026-12-08b pin: CHK-057 credits one level of balanced braces before `for`, so a nested-brace whole-environment comprehension reads PRESENT
    - Candidate B1 -- A record carries named near-miss `cases` beyond its one good/bad pair, and the anti-fail-open harness and the promote door both run them
    - Candidate B2 -- An ABSENT finding in `scan --json` quotes the line it credited as the mitigation (`mitigated_by: [{locator, line}]`), so a fail-open shows up in the document
    winner: A1
    ship: PUSHED 71db7cc
  iter-460
    lenses: performance-and-throughput (HEAD `44273dd`, clean tree)
    - Candidate A1 -- OPERATOR PIN 2026-12-08: CHK-057 (GAP-058) tempered token `(?:(?!\bfor\b)[^{}])*\bfor\b` replaces the `[^{}]{0,400}` bound, so long comprehensions read PRESENT again, as they did at 5fac240
    - Candidate A2 -- CHK-062 (GAP-063)'s exact-match assert pattern gets a linear, exact-semantics rewrite: one 50 KB test file stops costing `radar scan` 77 s
    - Candidate A3 -- CHK-069 (GAP-070)'s tool-signature parameter span becomes tempered + possessive, ending a CUBIC blow-up in decorator count
    - Candidate A0 -- OPERATOR PIN 2026-12-08: CHK-057 (GAP-058) tempered token replaces the `[^{}]{0,400}` bound, and the rationale stops documenting a fail-open
    - Candidate B -- GAP-058's rationale says a whole-environment pass-through "reads MANUAL", but an inline pass-through reads PRESENT; state both verdicts and execute each one the rationale names
    - Candidate C -- Open roadmap rows 64 and 70 say the index/archive split was never done and "no `*_ARCHIVE.md` file exists"; both have been false since iters 368 and 428, while the real wall is 3,747 chars away
    winner: A1
    ship: PUSHED 384f6bb
  iter-459
    lenses: simplification-and-deletion (HEAD `5fac240`, clean tree)
    - Candidate A0 -- OPERATOR pin 2026-12-07: bound CHK-057's (GAP-058's) `[^{}]*` spans so one 400 KB file stops costing a scan about 60 s
    - Candidate A1 -- retire the 4 `open` roadmap rows whose defect is gone at HEAD (64, 70, 81, 144), with no reader migration: 4,447 chars of the 4,108 headroom left before the committed 100,000-char brake
    - Candidate A2 -- retire `tools/promote.py`'s three private aliases of `agent_gap_radar.lookalike` (`_LOOKALIKE_STOP`, `_LOOKALIKE_TOKEN`, `_lookalike_tokens`), so "resembles" has one definition under one name
    - Candidate A0 -- OPERATOR PIN 2026-12-07: bound CHK-057's (GAP-058's) `[^{}]*` spans so one 400 KB file stops costing a scan about 60 s
    - Candidate B1 -- CHK-062 (GAP-063)'s exact-match assert pattern is CUBIC on one long test line: a single 50 KB test file stalls `radar scan` for 47 s
    - Candidate B2 -- a structural brake over all 362 distinct patterns: no sequence may hold two unbounded wildcard spans, and the 3 other offenders it finds get bounded
    winner: A0
    ship: PUSHED 44273dd
  iter-458
    lenses: integration-and-adoption (HEAD `e079f41`, clean tree), simplification-and-deletion (HEAD `e079f41`, clean tree)
    - Candidate A1 -- OPERATOR pin: CHK-057 (GAP-058) stops crediting a pass-through of the whole environment as a scoped env
    - Candidate B1 -- a published `.pre-commit-hooks.yaml`, so the hook gate iter 457 made correct can be adopted in three lines of the user's config
    - Candidate B2 -- a source-checkout run (`uv run --project <checkout> radar ...`) reads the checkout's own `gaps/`, instead of silently answering from an empty register
    - Candidate B0 -- OPERATOR pin: CHK-057 (GAP-058) stops crediting a pass-through of the whole environment as a scoped env
    - Candidate B1 -- one helper replaces the four hand-matched push/pop ladders over checks.py's 12 scan-lifetime cache stacks
    - Candidate B2 -- retire the 4 provably-spent `open` roadmap rows and move the 156 `shipped` index rows into the archive, before the committed 100,000-char brake turns the suite red
    winner: A1
    ship: PUSHED 5fac240
  iter-457
    lenses: unknown
    - Candidate A1 -- the scan markdown names every uncheckable record, so `scan T --gap GAP-010` stops printing a document in which GAP-010 never appears
    - Candidate A2 -- move PRODUCT.md's shipped board rows verbatim into the archive before the COMMITTED 100,000-char wall turns the suite red
    - Candidate A3 -- a repeated single-valued flag is refused when its values differ (the `--layer` rule, generalised), so `scan --gap GAP-001 --gap GAP-002` stops silently scanning only GAP-002
    - Candidate B1 -- a `radar scan` run from a git hook or CI step lists ANOTHER repo's files: the inherited `GIT_INDEX_FILE` / `GIT_DIR` flips `--exit-code` from 1 to 0 (re-measure of iter-445 A1 / iter-446 A2)
    - Candidate B2 -- `scan --json` records `--gap` the way it records `--layer` and `--match`, and `diff` of two scan documents refuses unequal scan domains as it already refuses unequal `--exclude` globs (re-proposal of iter-451 B1)
    - Candidate B3 -- `radar prd --near TEXT`: a builder's pitch selects the build-loop hand-off, so the iter-456 `list --near` order gets a consumer beyond the screen
    winner: B1
    ship: PUSHED e079f41
  iter-456
    lenses: new-capability (HEAD `5635174`, clean tree)
    - Candidate A1 -- `radar list --near TEXT`: rank the register against a builder's one-sentence project pitch, so "check the register before you build" works without knowing the register's wording
    - Candidate A2 -- `radar list --void DOC`: a register-wide retraction what-if that re-derives every citing record's confidence with one source document voided, and DISPLAYS who sinks below floor (re-proposal of iter-444 A2 and two later slates)
    - Candidate A3 -- `radar validate --fixtures`: the installed gate runs every automated check against its own two-sided sample, so a check that cannot fire is refused (re-proposal of iter-252 A2, iter-426 A2, iter-450 A2)
    - Candidate B1 -- `prd --from-scan` refuses a document whose `confidence_floor` differs from the floor in force when `--floor` was not typed, so the hand-off never builds a gap the gate it came from called below-floor
    - Candidate B2 -- the one scan-document reader enforces the closed shape its writer emits (`GAP-NNN` ids, the five verdicts, printable `target_name`, `path:line` locators), now that a THIRD consumer copies document text into the build loop's hand-off
    - Candidate B3 -- the reader refuses a document whose own census disagrees with its findings (`counts` vs the verdict tally, `records_applied` vs findings + `uncheckable`), so a one-token hand edit of a committed baseline cannot silence the gate
    winner: A1
    ship: PUSHED bdfc81c
  iter-455
    lenses: narrative-and-docs (HEAD `c6199f2`, clean tree), new-capability (HEAD `c6199f2`, clean tree)
    - Candidate A1 -- The `Gaps with no check yet: N` line counts a record but never names it, so `scan --gap GAP-010` prints a document in which GAP-010 does not appear
    - Candidate A2 -- The published reason for `--floor 2` is arithmetically false: confidence 2 is unreachable, 8 above-floor records rest on ONE source, and floors 2/3/4 rank the same 119
    - Candidate A3 -- `radar --help` still says `diff` reports "what changed between two register states", 6 iterations after it learned to read two `scan --json` documents
    - Candidate B1 -- `radar prd --from-scan SCAN.json`: build the build-loop hand-off from a committed `scan --json` document, with no second scan
    - Candidate B2 -- `radar scan T --rev REF`: scan a git target as it stood at a commit (re-proposal of iter-449 B3 / iter-450 A1)
    - Candidate B3 -- `tools/overlap.py`: the register checked against ITSELF for behavioural duplicates (roadmap row 86, re-measured at HEAD)
    winner: B1
    ship: PUSHED 5635174
  iter-454
    lenses: performance-and-throughput (HEAD `266fcea`, clean tree)
    - Candidate A1 -- `radar scan --jobs N`: run the per-gap checks in N worker processes (default 1, output byte-identical)
    - Candidate A2 -- line-local search for the 198 patterns that cannot match `\n`: run the regex only over the lines that hold a full conjunction
    - Candidate A3 -- row 118 re-scoped: "one of the group's alternatives" clauses in the prefilter, with the ENUMERATED-alphabet soundness proof as the deliverable (re-proposal of iter-453 B1)
    - Candidate B1 -- A committed `prd.json` hand-off is called "radar's own scan output" by the scan document, the contract and the README
    - Candidate B2 -- Four `open` roadmap rows describe defects that are gone; flip them and make row 64's "no archive exists" claim testable
    - Candidate B3 -- README says "cost claims are re-derived, never remembered", but no tool can re-derive the headline figures of row 174 (iter 453)
    winner: B1
    ship: PUSHED c6199f2
  iter-453
    lenses: unknown
    - Candidate A1 -- Move the 151 `shipped` rows of PRODUCT.md's index table verbatim into PRODUCT_ARCHIVE.md, taking the roadmap from 93,290 to 47,384 chars (under the 54,000 wall), and move their 12 reader modules onto the `_roadmap` splice
    - Candidate A2 -- One `_pushed(*frames)` context manager replaces the four hand-kept push/pop ladders in checks.py's scan-lifetime caches
    - Candidate A3 -- Retire the spent open roadmap rows 64 and 70 (and, if the PM agrees, 92) through the iter-368 notes-archive mechanism, with no test retarget
    - Candidate B1 -- the literal prefilter also requires "one of the group's alternatives", so a pattern like `(filter|where|...)\s*[=:]...(tenant|org_id|...)` stops admitting every file that merely says `key`
    - Candidate B2 -- answer pure-word prefilter literals against the file's DEDUPED word set instead of the whole folded text (1.96 s -> 1.04 s per self-scan)
    - Candidate B3 -- prove a rule's literal sets lazily, at its first readable file, so a cold process scanning a small or empty target skips the 0.19 s proof of patterns whose domain is empty
    winner: B2
    ship: PUSHED 266fcea
  iter-451
    lenses: hardening/DX (HEAD `f8ce589`, clean tree), integration-and-adoption (HEAD `f8ce589`, clean tree)
    - Candidate P1 -- OPERATOR 2026-12-03 pin: cut the in-tree suite wall to at most 360 s by sharing the remaining read-only live self-scans (tests only, no src change)
    - Candidate A1 -- the one scan-document reader enforces the closed shape its writer emits: `gap_id` is `GAP-` plus three digits, `verdict` is one of the five, `target_name` has no control characters
    - Candidate A2 -- a suite-time ratchet: an AST brake that fails when a new test module adds a fresh live self-scan of the repo outside `_selfscan`
    - Candidate A0 -- OPERATOR pin 2026-12-03: cut the in-tree suite wall to at most 360 s by sharing the remaining read-only live self-scans (tests only, no src change)
    - Candidate B1 -- `diff` of two scan documents names each side's scan DOMAIN, and `scan --json` records `--gap` the way it already records `--layer` and `--match`
    - Candidate B2 -- the scan-document mode of `diff` is discoverable from the help surfaces a user actually runs
    winner: P1
    ship: PUSHED d563805
  iter-450
    lenses: new-capability (HEAD `3c665c1`, clean tree), hardening/DX (HEAD `3c665c1`, clean tree)
    - Candidate A1 -- `radar scan T --rev REF`: scan a git target as it stood at a commit, so the OLD side of the shipped `diff A.json B.json` is one command, not a checkout
    - Candidate A2 -- `radar validate --fixtures`: the register gate runs every automated check against its own two-sided sample, so a check that cannot fire is refused at the door
    - Candidate A3 -- `radar matrix A.json B.json ...`: which above-floor PRESENT gaps recur across N committed `scan --json` documents of a builder's repos
    - Candidate B1 -- `radar diff A.json B.json` refuses two scan documents read under different `--exclude` globs, as `scan --baseline` already does
    - Candidate B2 -- the one scan-document reader enforces the closed shape its writer emits: `gap_id` is `GAP-` plus three digits, `verdict` is one of the five, and `target_name` is printable
    - Candidate B3 -- every refusal is ONE `Error: ` line: `fail()` escapes control characters, so neither typed text nor a committed document's text can push an unprefixed line last (re-proposal of iter-426 B2)
    winner: B1
    ship: PUSHED f8ce589
  iter-449
    lenses: narrative-and-docs (HEAD `6d80dfa`, clean tree), new-capability (HEAD `6d80dfa`, clean tree)
    - Candidate A1 -- The published reason for `--floor 2` is arithmetically false: confidence 2 is unreachable, 8 above-floor records rest on ONE source, and floor 3 ranks the same 119
    - Candidate A2 -- `scan --help` says `--gaps` defaults to "current dir" and the Defaults table says `path` = `.`, but an installed radar outside a register reads its bundled copy; 7 arguments have no help at all
    - Candidate A3 -- Roadmap rows 81 and 144 still read `open` though `d15a7a8` (iter 307) and `533ee74` (iter 308) fixed them; flip both and land row 91's first `ROADMAP_ROW` brake
    - Candidate B1 -- `radar scan T1 T2 ...` (or a matrix over N committed `scan --json` docs): which above-floor PRESENT gaps recur across a builder's repos
    - Candidate B2 -- `radar diff OLD_SCAN.json NEW_SCAN.json`: the full verdict-transition table between two committed scans of one target, with no checkout
    - Candidate B3 -- `radar scan T --rev REF`: scan a git target as it stood at any commit, so a baseline (and a B2 comparison) is one command, not a checkout
    winner: B2
    ship: PUSHED 3c665c1
  iter-448
    lenses: performance-and-throughput (HEAD `997ae08`, clean tree), narrative-and-docs (HEAD `997ae08`, clean tree)
    - Candidate A1 -- Line-local regex fast path: a pattern that provably cannot match `\n` searches only the lines that hold its required literal, not the whole file
    - Candidate A2 -- Retired-pin STEP 2, extended: share the last plain-reader full scans, including iter25 b1's subprocess control
    - Candidate A3 -- `tools/scan_cost.py` counts the dominant term: regex passes, no-match passes, and characters handed to regex
    - Candidate B1 -- Roadmap rows 81 and 144 still read `open`, though iter 307 and iter 308 shipped their fixes; flip both and land row 91's first `ROADMAP_ROW` brake
    - Candidate B2 -- Four published `python3 tools/...` commands crash as typed; publish them in the `uv run python tools/...` form and add a brake
    - Candidate B3 -- README "What a scan reads" says a git scan reads "exactly the files `git ls-files` lists", but the scanner also skips radar's own scan documents and prd hand-offs
    winner: B2
    ship: PUSHED 6d80dfa
  iter-447
    lenses: unknown
    - Candidate A1 -- OPERATOR PIN (2026-12-02 rev 08:30): re-land `state/iter-446/UNSHIPPED_477d006.patch` unchanged, which fixes the 600 s post-release cap
    - Candidate A2 -- Roadmap row 117: delete the hand-spelled `Error: ` writes in the 6 package-importing `tools/` scripts and route each through `cli.fail`
    - Candidate A3 -- Delete `checks.is_test_path`, the ONLY non-live symbol left in `src/`
    - Candidate B1 -- OPERATOR PIN (2026-12-02 rev 08:30): re-land `state/iter-446/UNSHIPPED_477d006.patch` unchanged
    - Candidate B2 -- pin STEP 2, priced: route the 5 remaining PLAIN-READER full self-scans through `_selfscan`, saving about 4 full scans (about 44 CPU-s) on top of B1
    - Candidate B3 -- price the dominant scan cost term in `tools/scan_cost.py`: count regex passes and NO-MATCH passes, split code vs test
    winner: A1
    ship: PUSHED 997ae08
  iter-446
    lenses: integration-and-adoption (HEAD `7934d75`, clean tree), simplification-and-deletion (HEAD `7934d75`, clean tree)
    - Candidate P1 -- OPERATOR 2026-12-02 HOTFIX pin: fit the suite well inside preship's 480 s by sharing the last three redundant self-scans
    - Candidate A1 -- `list --json` carries `problem` and a derived `strongest_locator`, so the declared consumer's PM block takes ONE call
    - Candidate A2 -- a git hook's exported `GIT_DIR` / `GIT_INDEX_FILE` takes over the scan's tracked-file listing, so `radar scan` called from a hook lists the wrong files
    - Candidate A0 -- OPERATOR 2026-12-02 HOTFIX pin: suite headroom, done by collapsing the last fresh-vs-FRESH self-scan pairs onto the shared `_selfscan` cache
    - Candidate B1 -- Delete the 148 `shipped` rows from PRODUCT.md's index table (moving them verbatim under an archive heading), so the planning file drops from 91,511 to 46,765 chars, under the 54,000 wall
    - Candidate B2 -- Delete `checks.is_test_path` (classifier: `test-only`), and move its 10 test references to the `TEST_PATH_RE` question the scan itself asks
    winner: P1
    ship: unknown
  iter-445
    lenses: integration-and-adoption (HEAD `cf9446a`, clean tree)
    - Candidate A1 -- A git hook's exported `GIT_INDEX_FILE` / `GIT_DIR` takes over the scan's tracked-file listing: from a `git commit -a` pre-commit hook, `radar scan T --exit-code` goes from rc 1 to rc 0
    - Candidate A2 -- A SUBDIRECTORY of a git repo whose listing fails still walks gitignored files: row 169 refuses at the root but rc 0 at `T/sub` (iter-444 REV NIT)
    - Candidate A3 -- Ctrl-C during any verb dumps a 57-line traceback with 9 absolute-machine-path lines and dies by signal, outside the published `EXIT_CODES` (re-proposal of iter-438 B2 / iter-439 A3 / iter-444 B3)
    - Candidate B1 -- The prd hand-off names its own closure gate: US-002 gains the criterion "`radar scan <target> --closes prd.json` exits 0"
    - Candidate B2 -- An installed radar's quickstart works from inside your own repo: a README block with no `uv run` and no `--gaps gaps`, held by a test that runs every line
    - Candidate B3 -- The declared consumer's multi-layer read: `radar list --layer A --layer B` returns ONE ranking over the union instead of silently keeping the last layer
    winner: B3
    ship: PUSHED 7934d75
  iter-444
    lenses: hardening/DX (HEAD `5ba1989`, clean tree)
    - Candidate A1 -- `radar diff OLD_SCAN.json NEW_SCAN.json`: per-gap verdict transitions between two committed `scan --json` documents, with no checkout needed
    - Candidate A2 -- `radar report --void LOCATOR` (and `list --void`): a register-wide retraction what-if that re-derives every citing record's confidence with one source document voided
    - Candidate A3 -- `radar validate --lookalikes` (advisory, rc unchanged): the register's own near-duplicate pairs at or above a strict cut, closing roadmap row 119's "no surface" gap
    - Candidate B1 -- When `git ls-files` fails on a git target, the scan silently falls back to a full walk that reads gitignored scratch, so an ignored file can mitigate a gap (PRESENT rc 1 -> ABSENT rc 0)
    - Candidate B2 -- A real `git sparse-checkout` silently drops the skip-worktree files a check needs: PRESENT rc 1 -> NOT_APPLICABLE rc 0, `uncheckable: []` (re-proposal of iter-433 A3 / iter-439 A2)
    - Candidate B3 -- Ctrl-C on any verb prints a 29-line traceback with absolute machine paths and exits 130, a code outside the published `EXIT_CODES` (0, 1, 2, 141) (re-proposal of iter-438 B2 / iter-439 A3)
    winner: B1
    ship: PUSHED cf9446a
  iter-443
    lenses: narrative-and-docs (HEAD `c9d98d7`, clean tree), new-capability (HEAD `c9d98d7`, clean tree)
    - Candidate A1 -- OPERATOR HOTFIX pin: render each (gap, shape) prd once, shared by test_iter442_behavior and test_iter442_tester_behavior
    - Candidate A2 -- The documented `python3 tools/...` commands crash as typed; publish them as `uv run python tools/...` and add a brake test
    - Candidate A3 -- README's "What a scan reads" says a git scan reads "exactly the files `git ls-files` lists", but since iter 433 it skips radar's own documents
    - Candidate B1 -- OPERATOR HOTFIX pin (2026-12-01): render each (gap, shape) prd once, shared by test_iter442_behavior and test_iter442_tester_behavior
    - Candidate B2 -- `radar diff OLD_SCAN.json NEW_SCAN.json`: per-gap verdict transitions between two committed `scan --json` documents of one target, with no checkout needed
    - Candidate B3 -- `radar show GAP-X` names the record's closest register lookalike, so the per-gap brief tells a builder which other record to read next (row 119, per-record shape)
    winner: A1
    ship: PUSHED 5ba1989
  iter-442
    lenses: unknown
    - Candidate A1 -- The last two fresh-vs-FRESH self-scan determinism pairs take iter28's fresh-vs-cached shape (iter265 b5, iter25 b7 `[scan <repo>]`)
    - Candidate A2 -- test_iter399 b12's working-tree arm reuses the run-wide self-scan cache: 6 fresh self-scans per run -> 3
    - Candidate A3 -- `_selfscan.cache_key` aliases `--gaps gaps` away, so `scan . --json` and `scan . --gaps gaps --json` stop being two fresh self-scans (re-proposal of iter-441 B2; its beater B1 shipped as `b119be7`)
    - Candidate A1 -- Publish the `sourceGap.check` object's keys in the consumer contract (retire row 124), held by a two-way derived test
    - Candidate A2 -- A roadmap row a shipped commit fixed cannot stay `open`: build row 91's `ROADMAP_ROW` brake, with row 144 as its first declaration
    - Candidate A3 -- `radar <verb> --help` tells the truth about where the register comes from: 1 false help string, 7 blank ones, 0 contract mentions of the bundle
    winner: A1
    ship: PUSHED c9d98d7
  iter-441
    lenses: simplification-and-deletion (HEAD `dd65e0a`, clean tree), performance-and-throughput (HEAD `dd65e0a`, clean tree)
    - Candidate A1 -- Take the 144 `shipped` backlog rows out of PRODUCT.md's index table, and retire rows 64 and 70, which ask for exactly this split
    - Candidate A2 -- One "swept-in file" filter, `_drop_swept_in`, replaces the twin `_drop_wildcard_lockfiles` / `_drop_wildcard_prose` loops in checks.py
    - Candidate A3 -- Delete `checks.is_test_path`: the dormancy classifier marks it `test-only`, and no production, tool or prose caller exists
    - Candidate B1 -- Re-land iter-436's index-only git fixture targets (test_iter394 b5 + test_iter433 `sweep`): the iter-438 de-flake removed the only blocker
    - Candidate B2 -- `_selfscan` computes byte-identical documents twice because equivalent argv get separate keys: canonicalise `--gaps gaps` away before hashing
    - Candidate B3 -- A self-scan spends 65% of its wall-clock in regex passes the literal prefilter admitted but that never match: publish that cost, then tighten the worst admitter
    winner: B1
    ship: PUSHED b119be7
  iter-440
    lenses: simplification-and-deletion (HEAD `638e5e5`, clean tree)
    - Candidate A1 -- `scan --exclude ... --prd` records its scan domain in the prd, and `scan --closes` re-applies it, so the closure gate cannot be passed by reading the vendored tree the scan excluded
    - Candidate A2 -- the prd's US-002 checklist names the closure door: a criterion "`radar scan . --closes prd.json` exits 0", so the build loop actually runs the gate `84231bf` shipped
    - Candidate A3 -- the scan brief names its next command: `## Actionable now` ends with the `--prd` -> `--closes` round trip for its worst finding, so a first-time user learns the loop from the output, not the README
    - Candidate B1 -- Take the 143 `shipped` backlog rows out of PRODUCT.md's index table: the roadmap drops from 90,073 to 47,224 chars, below the 54,000-char wall
    - Candidate B2 -- One "swept-in file" filter, `_drop_swept_in`, replaces the twin `_drop_wildcard_lockfiles` / `_drop_wildcard_prose` loops in checks.py (re-proposal of iter-434 B1)
    - Candidate B3 -- Delete `checks.is_test_path`: the dormancy classifier marks it `test-only`, and no production caller exists
    winner: A1
    ship: PUSHED dd65e0a
  iter-439
    lenses: hardening/DX (HEAD `84231bf`, clean tree), integration-and-adoption (HEAD `84231bf`, clean tree)
    - Candidate A1 -- an unreadable directory in a non-git target is silently skipped, so an above-floor PRESENT reads NOT_APPLICABLE and `scan --exit-code` passes rc 0
    - Candidate A2 -- a sparse-checkout (or partial CI) git target silently drops tracked files: GAP-020 goes PRESENT rc 1 -> NOT_APPLICABLE rc 0 with no disclosure
    - Candidate A3 -- Ctrl-C on any verb prints a 20-line Python traceback (7 lines with absolute machine paths) instead of the contract's stderr discipline
    - Candidate B1 -- the prd hand-off names its own closure gate: US-002 gains a criterion `radar scan . --closes prd.json exits 0`, carrying the scan's `--exclude`/`--name`, so the build loop actually runs the door `84231bf` shipped
    - Candidate B2 -- radar becomes the first real consumer of its own CI gate: commit a self-scan baseline and fail the suite on `scan . --exit-code --baseline` (re-proposal of iter-434 A3; its beater has shipped)
    - Candidate B3 -- the scan brief names its next command: `## Actionable now` ends with the `--prd` -> `--closes` round trip for its worst finding, so a first-time user learns the loop from the output instead of the README
    winner: A1
    ship: PUSHED 638e5e5
  iter-438
    lenses: new-capability (HEAD `17d433d`, clean tree)
    - Candidate A1 -- OPERATOR PIN (2026-11-29): filter test_iter427's `BATCHED` by the current `world` base, lock the fix with the 3-node repro, then re-land `state/iter-437/SHIP_CANDIDATE_bbc3b0f.patch` (`scan --closes PRD.json`)
    - Candidate A2 -- `radar report --lookalikes [--json]`: the register's own near-duplicate pairs become a rendered, deterministic section (roadmap row 119)
    - Candidate A3 -- `radar diff OLD_SCAN.json NEW_SCAN.json`: verdict transitions between two committed scan documents of one target, with no live checkout needed
    - Candidate B1 -- OPERATOR 2026-11-29 pin: de-flake test_iter427's BATCHED seam, then re-land iter-437/SHIP_CANDIDATE_bbc3b0f.patch
    - Candidate B2 -- Ctrl-C ends every verb with a ~47-line traceback full of absolute machine paths and an exit code the contract says cannot happen
    - Candidate B3 -- an unreadable directory in a non-git target is silently skipped, so an above-floor PRESENT reads NOT_APPLICABLE and `scan --exit-code` passes rc 0
    winner: A1
    ship: PUSHED 84231bf
  iter-437
    lenses: new-capability (HEAD `17d433d`, clean tree)
    - Candidate A1 -- `radar scan --help` says `--gaps` defaults to "current dir", the register verbs' `path` positional has no help at all, and the consumer contract never mentions the bundled register that iter 434 made the real default
    - Candidate A2 -- Four roadmap rows still read `open` although shipped iterations removed their defect: 144 (shipped iter 308), 64 and 70 (archive split shipped in iters 368 and 428), and 118 (iter 399)
    - Candidate A3 -- The scan document labels a committed `prd.json` hand-off "(radar's own scan output)", the contract says the same at line 457, and README's "What a scan reads" (README:97) never says a scan skips radar's own documents
    - Candidate B1 -- `radar scan <T> --closes PRD.json`: a closure gate that exits 0 only when the prd's source gap is positively ABSENT, so "the loop deleted the code" stops exiting the same as "the loop fixed it"
    - Candidate B2 -- `radar show GAP-X` names the record's closest in-register lookalike, so the 213 overlapping pairs already in the register get a surface (roadmap row 119)
    - Candidate B3 -- `radar report --void LOCATOR`: a register-wide retraction what-if that re-derives every citing record's confidence with one source document voided and shows who would sink below floor
    winner: B1
    ship: REVERTED
  iter-436
    lenses: performance-and-throughput (HEAD `17d433d`, clean tree), narrative-and-docs (HEAD `17d433d`, clean tree)
    - Candidate A1 -- test_iter433 `sweep`: one cheaper build per run instead of one slow build per worker (re-proposal of iter-435 B2; what changed: the pin that beat it has shipped, and preship now goes INCOMPLETE)
    - Candidate A2 -- test_iter394 b5's 480 fixture arms: index-only git targets cut the module's CPU by 36%, with output byte-equal across all 12 shards
    - Candidate A3 -- one cross-worker build for path-valued module fixtures: `tests/_shared.py::once`, applied to test_iter427 `world` and test_iter220 `grown_clone`
    - Candidate B1 -- `radar scan --help` says `--gaps` defaults to "current dir", and the consumer contract never mentions the bundled register that iter 434 made the real default
    - Candidate B2 -- the scan document calls a committed prd.json "radar's own scan output", and README:97 still says a git scan reads "exactly the files `git ls-files` lists"
    - Candidate B3 -- two roadmap rows still read `open` although shipped iterations removed their defect: row 118 (iter 399) and row 144 (iter 308)
    winner: A2
    ship: REVERTED
  iter-435
    lenses: simplification-and-deletion (HEAD `1dbc1e2`, clean tree), performance-and-throughput (HEAD `1dbc1e2`, clean tree)
    - Candidate A1 -- OPERATOR PIN (2026-11-29): the no-path cwd probe and the loader's near-miss rule share ONE casefolded predicate, so `gap-*.json` / `GAP-*.JSON` cwds are never swapped for the bundle
    - Candidate A2 -- Roadmap paydown through the EXISTING iter368 pointer archive: move the 3 malformed shipped rows' notes (108, 109, 134), delete the special case the brake carries for them, and retire duplicate row 64
    - Candidate A3 -- Collapse checks.py's five lockstep scan-frame stacks into ONE `_ScanFrame` stack
    - Candidate B1 -- OPERATOR PIN (2026-11-29): the no-path cwd probe uses the loader's casefolded `gap-` + `.json` rule, so a local register is never silently swapped for the bundle
    - Candidate B2 -- test_iter433's register-wide `sweep` fixture: 88 s / 82 CPU-s -> 17 s / 36 CPU-s per build, built ONCE per run instead of per worker
    - Candidate B3 -- One cross-worker build for the other expensive module fixtures: iter427 `world` is built 10 times per run, iter421 `all_json` 4 times, iter420 3 times
    winner: A1
    ship: PUSHED 17d433d
  iter-434
    lenses: unknown
    - Candidate A1 -- The installed `radar` ships the register: the built wheel holds 0 of 120 records, so an installed `radar scan .` applies 0 records and exits rc 0 (re-proposal of iter-398 A2)
    - Candidate A2 -- From a directory with no register, five refusal doors give a FALSE reason, and the one honest door never names `--gaps`
    - Candidate A3 -- radar becomes the first real consumer of its own CI gate: commit a self-scan `--baseline` and gate the suite on `scan . --exit-code --baseline`
    - Candidate B1 -- One "swept-in file" filter replaces the twin lockfile and prose filters that iter 432 copied side by side in checks.py
    - Candidate B2 -- One strict-JSON shape door for radar's own output: `is_scan_document` and `is_prd_document` share the prefilter/strict-parse ladder, and the one-call wrapper `is_radar_document` goes
    - Candidate B3 -- Retire roadmap rows 64 and 70 (the index/archive split they ask for has shipped twice), and archive the three malformed shipped rows that evade the notes-archive brake
    winner: A1
    ship: PUSHED 1dbc1e2
  iter-433
    lenses: unknown
    - Candidate A1 -- A `#` comment line in code mitigates a gap: radar's OWN `scan . --gap GAP-009 --exit-code` exits 0 ("positively mitigated") only because the comment documenting the CHK-009 fail-open spells `importlib.reload`
    - Candidate A2 -- Prose near-shapes the iter-432 filter misses still mitigate through `**/*`: an extensionless `README`/`CHANGELOG`, `.mdx`, `.txt`, `.org`, `.html` and `.ipynb` each turn GAP-020 from PRESENT to ABSENT, and rc goes from 1 to 0
    - Candidate A3 -- A tracked path radar never reads is silently dropped: a file missing from disk (sparse or partial CI checkout) or a submodule gitlink turns an above-floor PRESENT into NOT_APPLICABLE, rc goes from 1 to 0, and `scan --json` has no key that discloses it
    - Candidate B1 -- The build loop's own hand-off file closes the gap it orders built: a `prd.json` committed into the target flips 32 of 114 records' `--gap X --exit-code` from rc 1 (19 to rc 0, 13 to rc 2), with GAP-020 going ABSENT at `prd.json:88` before any code is written
    - Candidate B2 -- `scan --exclude ... --prd` hands the loop a prd that never records its scan domain, so the closure re-scan it implies reads the excluded vendored tree and exits rc 0 with zero code written; carry the domain under the scan-only `finding` key
    - Candidate B3 -- A scan-driven loop has no "next gap" door: `prd --after` on a finished `scan --prd` hand-off returns the REGISTER's top gap (GAP-041, NOT_APPLICABLE on that target), not the target's next PRESENT (GAP-027); `scan T --prd --after FILE` closes the round trip
    winner: B1
    ship: PUSHED 905ffb8
  iter-432
    lenses: new-capability (HEAD `3418058`, clean tree), hardening/DX (HEAD `3418058`, clean tree)
    - Candidate A1 -- `radar scan <T> --closes PRD.json`: gate on the prd's own `sourceGap.check.closure.verdict`, so "the loop deleted the code" stops exiting the same as "the loop fixed it"
    - Candidate A2 -- `radar list --void DOC [--json]` (and the same flag on `report`): a register-wide retraction what-if, re-deriving every record's confidence with one source document voided
    - Candidate A3 -- `radar show GAP-X [--floor N] [--json]` carries the derived `needs` prescription, so the per-gap brief tells a researcher which source class would promote the record
    - Candidate B1 -- A mitigation found in PROSE closes the gap: a README line saying "we do NOT commit a uv.lock yet" turns an above-floor PRESENT GAP-020 into ABSENT, and `--exit-code` goes from rc 1 to rc 0
    - Candidate B2 -- A tracked file missing from disk (sparse or partial CI checkout) is silently dropped: an above-floor PRESENT becomes NOT_APPLICABLE and `--exit-code` goes from rc 1 to rc 0 with no disclosure
    - Candidate B3 -- The README's published re-derivation commands crash as typed: `python3 tools/{verify_quotes,scan_cost}.py` (README:150, 156) and `python3 tools/promote.py` exit rc 1 with `ModuleNotFoundError: pydantic`; publish them as `uv run python ...` and pin every documented `tools/` command with a test
    winner: B1
    ship: PUSHED ee6a3a9
  iter-431
    lenses: narrative-and-docs (HEAD `e109964`, clean tree), new-capability (HEAD `e109964`, clean tree)
    - Candidate A1 -- OPERATOR HOTFIX 431: the iter-430 BROKEN is settled as a timeout (measured green on a fresh clone); next, cut the slowest redundant self-scan work so the suite fits well inside 480 s under load
    - Candidate A2 -- The contract's scan row says `"exclude"` sits "directly before `"records_applied"`", but with a committed baseline `radar_documents` sits between them. README:95 still says a git scan reads "exactly the files `git ls-files` lists"
    - Candidate A3 -- PRODUCT.md's **Next up** still calls the index/archive split "this product has never done", and rows 64/70 still read `open` while asserting "no `*_ARCHIVE.md` file exists"
    - Candidate B1 -- OPERATOR HOTFIX 431 (pin, listed first regardless of lens): settle the 430 BROKEN as a load-cap timeout, then cut the slowest redundant self-scan work so the suite fits well inside 480 s under load
    - Candidate B2 -- `radar scan <T> --closes PRD.json`: the first door that reads a prd's own `closure.verdict`, so "the loop fixed the gap" stops exiting the same as "the loop deleted the code"
    - Candidate B3 -- `radar show GAP-X [--floor N] [--json]` carries the derived `needs` prescription, so the per-gap brief a researcher opens tells them which source class would promote the record
    winner: A1
    ship: PUSHED 3418058
  iter-430
    lenses: unknown
    - Candidate A1 -- The "fast path stubbed vs live gives the same self-scan bytes" oracle runs twice, in iter364 b10 and iter370 b9: 6 fresh in-process self-scans and about 83 CPU-s for one claim. Keep one stub arm and serve the live arm from `_selfscan`
    - Candidate A2 -- Six child-process probes whose claim does not depend on document size each pay a full 7 s self-scan: iter25 b1/b2/b4 `[scan <repo>]` and iter111 b6 x2 `[scan]`, about 78 CPU-s. Narrow them to `scan <repo> --gap GAP-020`, which costs 0.32 CPU-s
    - Candidate A3 -- iter399 b12 runs every self-scan twice in concurrent children, once on the frozen `110d1d5` src and once on the WORKTREE src. The worktree half is already a `_selfscan` key: serve it from the cache and keep only the frozen half fresh
    - Candidate B1 -- The contract says "Every key the tool emits must appear in this list" and "names no key the tool does not emit", but the `scan --json` enumeration omits three emitted keys: `match`, `exclude`, `radar_documents`
    - Candidate B2 -- README's "What a scan reads" says a git scan reads "exactly the files `git ls-files` lists"; since iter 427 it skips radar's own scan documents, and the README never says so. The contract's "`exclude` directly before `records_applied`" is also now false.
    - Candidate B3 -- Three of the README's published re-derivation commands crash as typed: `python3 tools/verify_quotes.py` and `python3 tools/scan_cost.py` (README:150, 156) die rc 1 on `ModuleNotFoundError: pydantic`
    winner: B1
    ship: PUSHED e109964
  iter-429
    lenses: unknown
    - Candidate A1 -- Retire roadmap rows 64 and 70 (iters 368 and 428 did the split they ask for) and archive the Notes of malformed shipped rows 108/109/134: PRODUCT.md drops 86,285 -> ~77,000 chars
    - Candidate A2 -- Collapse `file_cache_scope`'s five lockstep stacks into one stack of a `_ScanFrame` record (re-proposal of iter-428 B3)
    - Candidate A3 -- Six hand-rolled `json.loads(path.read_text())` sites in `tools/` become calls to the one `registry.read_json_file` door (closes row 129)
    - Candidate B1 -- test_iter427's module fixture `world` is computed once per WORKER, about 7 times per run, and each copy pays two fresh self-scans. Serve its self-scans from `_selfscan`, and share or slim the rest
    - Candidate B2 -- 77 fresh full self-scans per suite run (871 worker-s, about 47% of suite CPU) bypass the cross-worker cache; route the plain readers through `_selfscan` (re-proposal of iter-423 B2)
    - Candidate B3 -- test_iter394 b5 rebuilds and re-scans a frozen pre-change tree on every run: 12 shards, each about 5.2 s solo and 12-13.4 s under load. Cut the git materialisation and the frozen half (re-proposal of iter-423 B1)
    winner: B1
    ship: PUSHED 4e49eea
  iter-428
    lenses: simplification-and-deletion (HEAD `a240466`, clean tree)
    - Candidate A1 -- radar reads its own prd.json hand-off as target code: the declared consumer's default `<repo>/prd.json` closes the gap it orders built, at `prd.json:88`, before any code is written
    - Candidate A2 -- a sparse or partial CI checkout silently narrows the scan: `git ls-files` lists tracked files that are not on disk, radar drops them without saying so, and an above-floor PRESENT becomes NOT_APPLICABLE with rc 1 -> 0
    - Candidate A3 -- `scan --exclude ... --prd` hands the loop a prd that never records its scan domain, so the loop's closure re-run reads the excluded vendored tree and fakes the closure (re-proposal of iter-427 B-slate A2, now with a measured fake closure)
    - Candidate B1 -- Move done-ledger rows iter 01..399 out of PRODUCT.md into `PRODUCT_ARCHIVE.md` before the committed 240,000-char brake turns red (re-proposal of iter-422 B2, now with a measured deadline)
    - Candidate B2 -- One `tests/_cli.py::run(*argv) -> (rc, out, err)` replaces 57 hand-copied in-process `_run` helpers that disagree about SystemExit (re-proposal of iter-422 B3; the copy count has nearly doubled)
    - Candidate B3 -- Collapse checks.py's five lockstep scan-frame stacks into ONE stack of a `_ScanFrame` record
    winner: B1
    ship: PUSHED fc05fff
  iter-427
    lenses: unknown
    - Candidate A1 -- `scan --exclude` refuses a glob that cannot match a repo-relative path by its shape (`./x/**`, `/x/**`, an absolute path, a trailing `/`, a `..` segment, a control character), instead of printing "Excluded: ... 0 files" and scanning the code the user meant to leave out
    - Candidate A2 -- Ctrl-C (SIGINT) ends any verb with a 20-line traceback holding 7 absolute machine paths and a return code the contract says cannot happen; absorb `KeyboardInterrupt` beside `BrokenPipeError` and publish 130
    - Candidate A3 -- Three published `tools/` commands crash exactly as the docs type them: `python3 tools/{verify_quotes,promote,scan_cost}.py` exits rc 1 with `ModuleNotFoundError: pydantic`; publish them as `uv run python ...` and pin every documented tool invocation against a real run
    - Candidate A1 -- radar reads its own committed output as target code: a baseline committed next to the code flips an above-floor PRESENT GAP-020 to ABSENT and turns the gate from rc 1 to rc 0
    - Candidate A2 -- `scan --exclude ... --prd` hands the build loop a prd.json that never records the scan domain, so the closure check cannot be re-run against the scan that chose the gap
    - Candidate A3 -- `scan --exclude-from FILE`: one committed glob list feeds every scan and its baseline
    winner: A1
    ship: PUSHED a240466
  iter-426
    lenses: new-capability (HEAD `0c16f36`, clean tree)
    - Candidate A1 -- `scan --exit-code --baseline` notices that the read domain changed: a baseline written without `--exclude` cannot silently gate a scan that excludes files
    - Candidate A2 -- `radar validate --fixtures`: the register gate runs every automated check against its own two-sided sample, so a check that cannot fire on its own known-bad tree is refused at the door, not discovered in this repo's pytest
    - Candidate A3 -- `radar scan --gap GAP-X --require ABSENT`: the first door that reads the PRD's own `closure.verdict`, so "the loop fixed it" stops passing the same as "the loop deleted or excluded the code"
    - Candidate B1 -- An `applies_when` NOT_APPLICABLE decided over an oversized or non-UTF-8 file reports `skipped_files: 0`, which breaks the contract's "tallied in skipped_files" promise. Count the skip; do not weigh it.
    - Candidate B2 -- Every refusal is ONE `Error: ` line: `fail()` escapes control characters, so typed text can no longer split a refusal into an unprefixed second line
    - Candidate B3 -- `scan --exclude` refuses a non-printable GLOB using the `--name` rule, because a newline glob forges a line in the byte-stable markdown document
    winner: A1
    ship: PUSHED aa8c673
  iter-425
    lenses: narrative-and-docs (HEAD `edc93a4`, clean tree), new-capability (HEAD `edc93a4`, clean tree)
    - Candidate A1 -- The contract says "Every code `radar` can return is above, and nothing else", but Ctrl-C ends any verb by SIGINT death (shell `130`) with a 25-line traceback holding 7 absolute machine paths; publish what an interrupted run looks like, and pin it
    - Candidate A2 -- Three published `tools/` commands crash exactly as typed: `python3 tools/{verify_quotes,promote,scan_cost}.py` exits rc 1 with `ModuleNotFoundError: No module named 'pydantic'`, while two sibling tools already document `uv run python`
    - Candidate A3 -- README's "From gap to build" ends at emitting the prd and never mentions `--after`; the return half it omits has a live trap, because a loop that started from `scan --prd` and hands its finished prd to `prd --after` gets the register's top gap, not the target's next PRESENT one
    - Candidate B1 -- `radar scan --exclude GLOB` (repeatable): a consumer keeps committed vendored or third-party code out of the scan, and the document names what it excluded
    - Candidate B2 -- `radar show` (markdown and `--json`) carries `needs`, the below-floor prescription `list --json` already publishes, and gains `--floor N` so the prescription follows the floor the caller gates on
    - Candidate B3 -- `radar scan --accept GAP-ID=REASON` (repeatable): a per-gap, reasoned risk acceptance that keeps the finding DISPLAYED as PRESENT (accepted) and only removes it from `--exit-code`
    winner: B1
    ship: PUSHED 0c16f36
  iter-424
    lenses: narrative-and-docs (HEAD `6b70973`, clean tree)
    - Candidate A1 -- Sharpen the literal prefilter so the 12,524 no-match regex passes (6.36 s, 61% of a self-scan) shrink
    - Candidate A2 -- `tools/scan_cost.py --json` counts regex passes and no-match regex passes, so the prefilter's false-admission rate becomes a committed, re-derivable figure
    - Candidate A3 -- Prove each pattern's folded and ASCII literal DNFs in one walk instead of four
    - Candidate B1 -- The contract's `--baseline` and `--after` refusal lists are wrong after iter 422's one read door: a permission-denied VALID scan document is published as "not a scan document", and `prd --after`'s cell never names the `cannot read the file (...)` sentence it emits
    - Candidate B2 -- Three of the nine `tools/` commands the docs publish crash as typed: `python3 tools/{verify_quotes,promote,scan_cost}.py` dies rc 1 with a `ModuleNotFoundError: pydantic` traceback, while two sibling tools already document `uv run python`
    - Candidate B3 -- `registry.load_all`'s docstring still claims to be "the ONLY record-reading site under `src/`" that lets `parse_record` hold the strict-parse rule "from one line", but since iter 422 that line lives in `read_json_file`, which three doors call
    winner: B1
    ship: PUSHED edc93a4
  iter-423
    lenses: simplification-and-deletion (HEAD `f6ec0ab`, clean tree), performance-and-throughput (HEAD `f6ec0ab`)
    - Candidate A1 -- Delete the `cli._fail` alias: 35 call sites call `fail` directly, and the three tests that pin "two names, one object" are re-pinned
    - Candidate A2 -- One closed-vocabulary validator replaces the four hand-copied `_known_*` validators in models.py (measured: +16/-24, byte-identical on 10/10 cells)
    - Candidate A3 -- One blank-`--match` refusal replaces four hand-copied ones (scan, list, report, prd)
    - Candidate B1 -- Collapse iter394 b5's 11 parametrized fixture arms, each a fresh full-tree comparison, into one computed-once pass
    - Candidate B2 -- The remaining fresh self-scan nodes (iter63 b9 50 s, iter257 b9 x2 39/34 s, iter376 b1/b2 35/30 s, iter298 b7 35 s, iter29 b5 32 s, iter25 scan<repo> x2 29/28 s, iter265 b5 28 s, iter63 determinism 28 s, iter110 b7 25 s) read the cross-worker `tests/_selfscan.py` cache
    - Candidate B3 -- Halve the setup cost of iter420/iter221/iter364/iter370/iter399 module fixtures (setup 26-38 s each)
    winner: A2
    ship: PUSHED 6b70973
  iter-422
    lenses: integration-and-adoption (HEAD `ed765a7`, clean tree), simplification-and-deletion (HEAD `ed765a7`, clean tree)
    - Candidate A1 -- `radar scan TARGET --prd --after FILE`: the scan-driven PRD door honours the finished hand-off
    - Candidate A2 -- `radar list --json` records carry the same `check` summary `show --json` just gained, so whole-register triage needs one call, not 120
    - Candidate A3 -- `radar taxonomy --json` publishes the scan verdict vocabulary and the detectability kinds, the two closed sets every `scan --json` / `show --json` script branches on
    - Candidate B1 -- One `registry.read_json_file` door replaces the three hand-rolled "regular-file check, then read, then parse_record" ladders in prd.py, scan.py and registry.py
    - Candidate B2 -- Move done-ledger rows iter 01..399 out of PRODUCT.md into `PRODUCT_ARCHIVE.md`, and delete the two tests that forbid that file
    - Candidate B3 -- One `tests/_cli.py::run(argv) -> (rc, out, err)` replaces the 34 hand-copied in-process `_run` helpers
    winner: B1
    ship: PUSHED f6ec0ab
  iter-421
    lenses: hardening/DX (HEAD `7eb646c`, clean tree; iter 420 did NOT ship -- its final gate died on push auth, so iter-420's A2 `show --json` check key is still unlanded), integration-and-adoption (HEAD `7eb646c`, clean tree)
    - Candidate A1 -- A NOT_APPLICABLE decided over an oversized or non-UTF-8 file reports `skipped_files: 0`, so a 600 KB `loop.py` that exhibits GAP-009 reads as "cannot apply here" with no disclosure at all
    - Candidate A2 -- `scan --exit-code --baseline` still crashes with a traceback and rc 1 (the published "new regression found" code) on a too-long path, and calls a permission-denied baseline "not a scan document"
    - Candidate A3 -- Ctrl-C during any verb prints a 19-line Python traceback with 7 absolute machine paths; absorb `KeyboardInterrupt` the way `BrokenPipeError` already is
    - Candidate B1 -- `radar scan TARGET --prd --after FILE`: the scan-driven PRD door honours the finished hand-off, so a loop that started from a scan is handed the target's NEXT PRESENT gap, not a gap this target does not have
    - Candidate B2 -- `radar validate FILE...`: the register gate accepts the record paths a pre-commit hook or an editor passes it, and validates each file's whole register
    - Candidate B3 -- `radar scan`'s markdown names the next command for each actionable finding, so the first document a consumer reads leads into `show`, `--prd` and `--baseline`
    winner: B1
    ship: PUSHED ed765a7
  iter-420
    lenses: new-capability (HEAD `7eb646c`, clean tree), hardening/DX (HEAD `7eb646c`, clean tree)
    - Candidate A1 -- `radar diff` reports a changed CHECK, so an edit that flips a record's scan verdict on every target is no longer `Changed (0)`
    - Candidate A2 -- `radar show --json` carries the record's check (`id`, `detectability`, declared rule kinds), so the one-record machine surface says whether and how `radar scan` can test this gap
    - Candidate A3 -- A gated evidence-amendment door: `tools/promote.py` accepts `{"amends": "GAP-X", "evidence": [...]}`, so a research pass that finds the primary source for a below-floor record can land it (re-proposal of iter-408 A3, now measured)
    - Candidate B1 -- `scan --exit-code --baseline` dies with a traceback and rc 1 on a too-long path, which a CI gate reads as "new regression found". It also calls an unreadable baseline "not a scan document"
    - Candidate B2 -- Make the suite's offline brake reach test CHILD processes, not just in-process sockets
    - Candidate B3 -- An EMPTY hand-off or baseline file is the shell's in-place redirect trap. Name the trap instead of blaming "not valid JSON"
    winner: A2
    ship: unknown
  iter-419
    lenses: narrative-and-docs (HEAD `bbc2e81`, clean tree), new-capability (HEAD `bbc2e81`, clean tree)
    - Candidate A1 -- The suite-wide offline brake says "no test in any module may open a network socket", but any test's child process opens one freely: state the brake's real reach in conftest and README and pin it
    - Candidate A2 -- README's "From gap to build" ends at emitting the prd: write the return half, including the trap that a loop started from `scan --prd` cannot hand its finished prd back to the scan door
    - Candidate A3 -- README says "cost claims are re-derived, never remembered", yet the newest shipped cost claim (row 150: "675 -> 566 compiles") is one the committed census cannot re-derive: make `tools/scan_cost.py` count pattern compiles, or restate the README rule's real scope
    - Candidate B1 -- `radar diff` names WHICH sources a record gained or lost, so swapping its entire evidence basis is no longer "Changed (0)"
    - Candidate B2 -- the per-gap brief (`show`, and `show --json`) names the source class that would lift a below-floor record to the floor
    - Candidate B3 -- `radar diff` reports a changed CHECK, so an edit that flips a record's scan verdict on every target is no longer invisible
    winner: B1
    ship: PUSHED 7eb646c
  iter-418
    lenses: performance-and-throughput (HEAD `a81d5b2`), narrative-and-docs (HEAD `a81d5b2`)
    - Candidate A1 -- A scan compiles each check pattern once, not twice: load-time validation and the scan share one `(pattern, re.MULTILINE)` compile memo
    - Candidate A2 -- The suite's ~1000 `radar` subprocess spawns pay about 0.1 s of interpreter startup each: route plain argv-to-(rc, out, err) `_run` helpers through one in-process runner
    - Candidate A3 -- Parse each check pattern ONCE for all three literal derivations (`required_literals`, `required_literal_sets`, `_required_literal_sets_ascii`)
    - Candidate B1 -- The suite-wide offline brake shipped in iter 417 claims "no test in any module may open a network socket", but a test's child process opens one freely: state the brake's real reach in conftest and README and pin it
    - Candidate B2 -- The refusals iter 414 added are published nowhere: `prd --after`'s refusal list omits `cannot read the file (...)`, and `validate --json`'s `invalid-json` kind silently covers a non-regular record. Publish them and pin the contract against the raise sites
    - Candidate B3 -- PRODUCT.md, the roadmap every role opens first, is 231623 chars, and 65% of it is the done ledger. Move ledger rows iter 01..399 into the `PRODUCT_ARCHIVE.md` that `tools/roadmap_integrity.py` already reads, and close rows 64/70, which have asked for this since iter 31/65
    winner: A1
    ship: PUSHED bbc2e81
  iter-417
    lenses: simplification-and-deletion (HEAD `e7380e8`), performance-and-throughput (HEAD `e7380e8`)
    - Candidate A1 -- Move done-ledger rows iter 01..399 out of PRODUCT.md into the `PRODUCT_ARCHIVE.md` that `tools/roadmap_integrity.py` already reads, and repoint the ledger-reading tests at `ledger_union`
    - Candidate A2 -- One `tests/conftest.py` socket tripwire replaces six hand-copied per-module autouse tripwires
    - Candidate A3 -- Delete the test-only `checks.is_test_path` wrapper; production already applies `TEST_PATH_RE` to the relative string
    - Candidate B1 -- The suite's fresh self-scan nodes read the cross-worker `tests/_selfscan.py` cache, so CI pays for one `scan .` per render mode instead of one per node (re-proposal of iter-412 A1, now measured)
    - Candidate B2 -- Prove both literal DNFs from ONE parse per pattern: `_required_literal_sets_ascii` re-derives what `required_literal_sets` already walked (0.69 s, 10% of a self-scan, paid on every scan)
    - Candidate B3 -- Answer each file's prefilter literals in one pass instead of up to about 675 separate full-text `in` scans: 1.67 s of substring search (23% of a self-scan)
    winner: A2
    ship: PUSHED a81d5b2
  iter-416
    lenses: integration-and-adoption (HEAD `977830d`)
    - Candidate A1 -- `radar validate FILE...`: the register gate accepts the record paths a pre-commit hook or an editor passes it, and validates each file's WHOLE register, instead of failing with `not a directory`
    - Candidate A2 -- `radar scan TARGET --prd --after FILE`: the scan-driven PRD door honours the finished hand-off, so a loop that started from a scan gets the target's NEXT PRESENT gap and not a gap this target does not exhibit
    - Candidate A3 -- `radar scan`'s markdown names the next command for each actionable finding, since 0 of its 281 lines mention a `radar` verb
    - Candidate B1 -- Delete iter303 b6's append-only whole-suite census node, which every commit since iter 401 has had to edit
    - Candidate B2 -- One scan frame on one stack replaces checks.py's eight lockstep module stacks
    - Candidate B3 -- Delete 10 hand-copied "this module has no machine path" self-checks the repo-wide gate already answers
    winner: B1
    ship: PUSHED e7380e8
  iter-415
    lenses: hardening/DX (HEAD `5dfee3a`), integration-and-adoption (HEAD `5dfee3a`)
    - Candidate A1 -- `scan --exit-code --baseline` crashes with a traceback (rc 1) on a too-long or permission-denied path: the same stat-before-try door iter 414's reviewer found, still open at the third read door
    - Candidate A2 -- One unreadable entry inside a scan target aborts the WHOLE scan as `cannot scan target: <target>` (rc 2), so the contract's designed "unreadable file" channel cannot be reached for it
    - Candidate A3 -- `validate --json` still puts the caller's absolute path on stdout for an unreadable record, under a kind that now covers three causes (re-proposal of iter-408 B2 / iter-413 A2 / iter-414 B2)
    - Candidate B1 -- `radar scan --prd --after FILE`: the scan-driven PRD door honours the finished hand-off, so it stops re-handing the gap the loop just built
    - Candidate B2 -- `radar prd --after prd.json --output prd.json`: the loop can replace its hand-off file in place, written only on success, instead of a shell redirect that destroys the finished hand-off before radar reads it
    - Candidate B3 -- `radar scan .` in a consumer's own repo blames their `package.json` with an 11-field schema dump: a register directory holding no `GAP-*` record gets "no gap register here; pass --gaps DIR"
    winner: A2
    ship: PUSHED 977830d
  iter-414
    lenses: new-capability (HEAD `3922897`)
    - Candidate A1 -- `radar close GAP-X TARGET`: a gap's status flips to `addressed` only when the radar's own scan of the built repo reads ABSENT. The verb emits that flip as a `git apply`-able patch
    - Candidate A2 -- `radar report` and text `radar list` show each record's status, and report's rank 1 agrees with the top gap `diff` already names (re-proposal of iter-408 A1 / iter-413 B3, with a new discriminator)
    - Candidate A3 -- `radar diff` names closures: a `Closed (N)` / `Reopened (N)` section and `closed`/`reopened` keys in `--json`, so the done-state is a reportable event
    - Candidate B1 -- A non-regular file makes `radar validate`/`list` and `prd --after` hang forever: refuse it as `not a file` before reading
    - Candidate B2 -- `validate --json` puts the caller's full machine path on stdout and calls a permission error "invalid JSON": give an unreadable record its own kind and a path-free `msg`
    - Candidate B3 -- `validate` refuses a check pattern with catastrophic backtracking (nested unbounded repeat, or an empty/overlapping branch under one), so one record cannot make `scan` hang
    winner: B1
    ship: PUSHED 5dfee3a
  iter-413
    lenses: narrative-and-docs (HEAD `ba99ee7`), new-capability (HEAD `ba99ee7`)
    - Candidate A1 -- README's "From gap to build" stops at emitting the prd: write the return half ("Closing the loop") and pin each sentence with a test that runs the sequence
    - Candidate A2 -- validate --json's `file` is "never a path", yet `msg` for an unreadable record carries the caller's full path: make the contract tell the truth (or make the msg path-free)
    - Candidate A3 -- CONSUMER_CONTRACT:649's "one of the register's top three records by priority is exactly that [partially-addressed]" is a register-derived fact that no test pins, and it holds only by an id tie-break
    - Candidate B1 -- `radar prd --after` accepts the loop's WHOLE hand-off history (repeatable flag), so the second finished hand-off cannot get the first gap back
    - Candidate B2 -- A terminal status must carry closing evidence: `Gap.resolution` (an `Evidence` citation), rendered by `show`, with confidence unchanged
    - Candidate B3 -- `radar report` and text `radar list` show a record's status, so a closed gap stops reading as the register's #1 open problem (still displayed, never dropped)
    winner: B1
    ship: PUSHED 3922897
  iter-412
    lenses: narrative-and-docs (HEAD `daacbea`)
    - Candidate A0 -- OPERATOR PIN: land iter-410 `radar prd --after DONE.json` from ABORTED_IMPLEMENTATION.patch
    - Candidate A1 -- The remaining plain-reader self-scan nodes read the cross-worker `selfscan` cache instead of scanning fresh
    - Candidate A2 -- The literal prefilter stops paying a Python call per literal: 423k `_contains` calls become a per-file inline loop
    - Candidate B1 -- OPERATOR PIN: land iter-410 `radar prd --after DONE.json` from ABORTED_IMPLEMENTATION.patch
    - Candidate B2 -- Publish the exact test-path and lockfile rules the mitigation exclusion uses, with a table a test re-derives from the code
    - Candidate B3 -- The contract's two remembered facts are wrong: "there are ten" defaults (the parser has 11) and `target_name` = "the directory's base name" (false since `--name`)
    winner: A0
    ship: PUSHED ba99ee7
  iter-410
    lenses: unknown
    - Candidate A1 -- `radar prd --after DONE.json`: the build loop hands back its finished prd.json and gets the NEXT gap, not the one it just built
    - Candidate A2 -- `radar scan .` inside a consumer's own repo blames their `package.json`: a directory with no `GAP-*` file gets "no gap register here", not a schema dump
    - Candidate A3 -- `radar show GAP-X --practices DIR`: the radar side of the ECOSYSTEM `gap:GAP-NNN` link answers its own question
    - Candidate B1 -- One scan frame on one stack replaces checks.py's eight lockstep module stacks
    - Candidate B2 -- Delete the 11 hand-copied "this module has no machine path" self-checks that the repo-wide gate already covers
    - Candidate B3 -- One scan-memo helper replaces the three copies of the "frame or uncached" memo body in checks.py (`_read`, `_folded`, first-match)
    winner: A1
    ship: unknown
  iter-408
    lenses: new-capability (HEAD `9488358`), hardening/DX (HEAD `9488358`)
    - Candidate A1 -- `radar report` shows each record's status, so its rank 1 is the gap `radar prd` actually builds
    - Candidate A2 -- A terminal status must carry a closing citation (`Gap.resolution`): re-land iteration 263's design, whose src patch applies clean at HEAD
    - Candidate A3 -- The ingest door accepts an evidence amendment to an existing record, so "promoting below-floor records" has a gated path
    - Candidate B1 -- `scan --prd` applies the same terminal-status exclusion as `radar prd`, so the two PRD doors cannot build different gaps from one register
    - Candidate B2 -- `validate --json` never writes a machine path on stdout: an unreadable record gets its own `unreadable` kind and a path-free `msg`
    - Candidate B3 -- `validate` refuses a check pattern whose unbounded repeat holds an ambiguous alternation (empty or overlapping branches), because one such pattern makes `scan` hang on a 50-character line
    winner: B1
    ship: PUSHED daacbea
  iter-407
    lenses: narrative-and-docs (HEAD `885fad0`), new-capability (HEAD `885fad0`)
    - Candidate A1 -- README:91's new "What a scan reads" paragraph is false for a git repo with zero tracked files: untracked files ARE read. It also says "exactly" and "directories named", though the code has size/count caps and prunes entries of any kind
    - Candidate A2 -- CONSUMER_CONTRACT has two stale facts a gate author relies on: `target_name` is "the resolved directory's base name" (false under `--name`), and "there are ten" defaults (the table has 11 rows)
    - Candidate A3 -- PRODUCT.md rows 81 and 144 still read `open`, though ledger rows 295/296 record them shipped (iter 307/308) and the behaviour is live. Flip both and add an open-but-shipped brake to `tools/roadmap_integrity.py`
    - Candidate B1 -- `radar validate --json`: a refused register gets per-error `[{file, loc, msg}]` objects on stdout, exit code still 2 (roadmap row 126, `open`)
    - Candidate B2 -- A scan's ABSENT finding shows the matched line (`evidence: [{locator, line}]`) so the reader can see what the "mitigation" is (re-proposal of iter-395 B2 / iter-396 A2 / iter-401 B2, now measured)
    - Candidate B3 -- `radar prd --skip GAP-ID` (repeatable): the build loop asks for the top-ranked gap it has NOT already claimed (third proposal: iter-383 B3, iter-384 A3)
    winner: B1
    ship: PUSHED 9488358
  iter-406
    lenses: performance-and-throughput (HEAD `06c9d5a`), narrative-and-docs (HEAD `06c9d5a`)
    - Candidate A1 -- Top-level alternative dispatch: an admitted file runs only the `|` alternatives whose literal conjunction it satisfied (re-proposal of iter-405 B2)
    - Candidate A2 -- Self-scan cost brake: pin the pass census (regex passes AND prefilter substring tests) of `scan` over a frozen tree, so a register promotion or refactor cannot silently double scan cost (re-proposal of iter-405 B3, widened)
    - Candidate A3 -- One self-scan computation serves both `scan .` and `scan . --json` in the cross-worker cache (`tests/_selfscan.py`)
    - Candidate A1 -- README:91's safety claim is false in BOTH scan modes: committed or walked vendored code DOES manufacture findings. Restate the rule exactly, and derive the published skip names from `SKIP_DIRS`
    - Candidate A2 -- PRODUCT.md marks rows 81 and 144 `open` although their own ledger lines record them shipped. Flip both and add an "open-but-shipped" brake to `tools/roadmap_integrity.py`
    - Candidate A3 -- CONSUMER_CONTRACT.md:490 defines `target_name` as "the resolved directory's base name", false since `--name` shipped (iter 398). Correct it and pin the definition, not just the phrase
    winner: A1
    ship: PUSHED 885fad0
  iter-405
    lenses: simplification-and-deletion (HEAD `bd9b161`), performance-and-throughput (HEAD `bd9b161`)
    - Candidate A1 -- iter303 b6 accepts a new test module by RULE: delete the 54-set, append-only `iterNNN_new` allowlist
    - Candidate A2 -- Collapse the twin literal provers (`_prove_literals` / `_prove_literal_sets`) and delete the unreachable "DNF fails to intersect" fallback
    - Candidate A3 -- Retire the remaining frozen-commit control arms (`PRECHANGE_COMMIT` + `git archive`) in 11 test modules
    - Candidate B1 -- Per-scan `(pattern, path)` first-match memo: the 639 regex passes that repeat an identical (pattern, text) pair go away
    - Candidate B2 -- Top-level alternative dispatch: run only the alternatives whose literal conjunction the file satisfies
    - Candidate B3 -- Self-scan budget brake: pin the measured pass census so a register or code change cannot silently double scan cost
    winner: B1
    ship: PUSHED 06c9d5a
  iter-404
    lenses: simplification-and-deletion (HEAD `cf6e10f`)
    - Candidate A1 -- OPERATOR PIN: re-land iteration 402 from state/iter-402/PRE_INTERRUPT_FULL.patch at cf6e10f
    - Candidate B1 -- `list` (text and `--json`) refuses a register that loaded ZERO records, and `show` names the real cause, both with exit 2 like `validate`
    - Candidate B2 -- `python -m agent_gap_radar` runs the CLI, as the quality-reference repo's `python -m repolens` does
    - Candidate B3 -- every register-reading verb's `--help` says what `path` is
    - Candidate A1 -- OPERATOR PIN: re-land iteration 402 from `state/iter-402/PRE_INTERRUPT_FULL.patch` (`--exclude=PRODUCT.md`) at `cf6e10f`, with NO new sha-pinned tester module
    - Candidate B1 -- Collapse the twin literal provers into ONE walk and delete the unreachable "DNF fails to intersect" fallback (in both `required_literal_sets` and `_required_literal_sets_ascii`)
    - Candidate C1 -- One `tests/conftest.py` socket tripwire replaces six hand-copied per-module tripwires
    winner: A1
    ship: PUSHED bd9b161
  iter-403
    lenses: hardening/DX (HEAD `cf6e10f`)
    - Candidate A1 -- OPERATOR PIN: land state/iter-402/PRE_INTERRUPT_FULL.patch (tests-only, reviewer already APPROVED)
    - Candidate A2 -- Re-land the iter-397 test-path widening: Django `tests.py`, plain `test.py`, Jest/Vitest `x.test.ts`/`x.test.js` count as test paths
    - Candidate A3 -- iter303 b6 accepts a NEW test module by rule, not by an append-only hand allowlist
    - Candidate B1 -- OPERATOR PIN: land iter-402's PRE_INTERRUPT_FULL.patch (tests-only suite-time trim)
    - Candidate B2 -- A bare install can find a register: ship the 120 records as package data behind an explicit `--gaps builtin` (re-proposal of iter-398 A2 and four earlier slates)
    - Candidate B3 -- `list`, `list --json` and `report` refuse a register holding zero records, as `validate` and `scan --exit-code` already do (re-proposal of iter-14-era C2 "list writes zero bytes over an empty register")
    winner: A1
    ship: REVERTED
  iter-402
    lenses: new-capability (HEAD `cf6e10f`), hardening/DX (HEAD `cf6e10f`)
    - Candidate A1 -- `radar validate --json`: emit per-error `[{file, loc, msg}]` objects so a CI gate can act on a refusal without parsing one prose line (roadmap row 126, still `open`)
    - Candidate A2 -- `radar show GAP-X` names the records that cite the same or a nested document set, so the per-gap brief stops presenting a record as if it stood alone
    - Candidate A3 -- `scan --annotations`: print one GitHub workflow-command line per above-floor PRESENT location, so CI marks the exact PR lines with no converter (re-proposal of iter-398 A3)
    - Candidate B1 -- Preship returns a verdict again: the clone suite fits inside PRESHIP_BUDGET_SECONDS=240 with margin
    - Candidate B2 -- Django `tests.py`, plain `test.py` and Jest/Vitest `x.test.ts` count as test paths, so a test that only NAMES a mitigation cannot read ABSENT (re-land of iter-397 A2)
    - Candidate B3 -- A `prd.json` the radar itself wrote at the target root is not mitigation evidence (re-proposal of iter-397 A3)
    winner: B1
    ship: unknown
  iter-401
    lenses: narrative-and-docs (HEAD `f9e8357`), new-capability (HEAD `f9e8357`)
    - Candidate A1 -- PRODUCT.md marks rows 81 and 144 `open` although their own ledger rows record them shipped, and `roadmap_integrity` cannot see it; flip both and add an `open-but-shipped` brake
    - Candidate A2 -- CONSUMER_CONTRACT defines `target_name` as "the resolved directory's base name", false since iter 398's `--name`; correct it and pin the definition, not just the phrase (re-proposal of iter-400 B1, folding iter-394 B2's "there are ten")
    - Candidate A3 -- README:91 says scanning "is restricted to what `git ls-files` reports", but off-git the scan walks the tree minus a 12-name `SKIP_DIRS` set that no doc publishes (re-proposal of iter-394 B1 / iter-395 A2)
    - Candidate B1 -- `radar overlaps`: list the record pairs whose cited documents are identical or nested, so a gap filed twice becomes visible (re-proposal of iter-395 B1 / iter-396 A3, now measured)
    - Candidate B2 -- A scan's ABSENT finding quotes the line that matched, so the reader sees what the "mitigation" actually is (re-proposal of iter-395 B2 / iter-396 A2, now measured)
    - Candidate B3 -- `radar report` publishes the layer × gap-type matrix, so the register shows where the taxonomy is thin or doesn't fit (re-proposal of iter-96 A3 / iter-119 B3 / iter-372 A3; still not at HEAD)
    winner: B1
    ship: PUSHED cf6e10f
  iter-400
    lenses: unknown
    - Candidate A1 -- Determinism nodes pay ONE fresh self-scan and compare it with the cross-worker cached document, not two fresh scans (re-proposal of iter-388 A2; preship now overruns)
    - Candidate A2 -- Memoise the per-pattern literal-set proof for the life of the process, so every in-process scan after the first skips ~0.5 s of proof work (re-proposal of iter-393 B2 / iter-399 B3)
    - Candidate A3 -- Register validation compiles every pattern with the scanner's own flags through one shared cache: 998 → ~640 compiles per `scan .` (re-proposal of iter-388 A3 / iter-399 B2, re-measured honestly small)
    - Candidate B1 -- CONSUMER_CONTRACT still defines `target_name` as "the resolved directory's base name", which has been false since iter 398's `scan --name`
    - Candidate B2 -- The contract claims the test-path exclusion was "FIXED structurally ... a future research candidate cannot reintroduce it", but 103 of 114 `present_when` rules carry an absence-shaped leaf that still reads test files, and the test-path set itself is published nowhere (re-proposal of iter-395 A1 / iter-396 B3, re-measured)
    - Candidate B3 -- Three literal figures in the docs are stale or vaguer than the code: "there are ten" defaults (the parser has 11), lockfiles "and the like" (the code holds exactly 11), and README's "restricted to what `git ls-files` reports" (re-proposal merging iter-394 B1/B2/B3 and iter-395 A2/A3; still unfixed 6 iterations later)
    winner: A1
    ship: PUSHED f9e8357
  iter-399
    lenses: simplification-and-deletion (HEAD `110d1d5`)
    - Candidate A1 -- One closed-vocabulary validator instead of four copy-pasted membership checks in `models.py`
    - Candidate A2 -- Retire the hand-copied network vocabularies that `tools/check_offline.py` already supersedes, one of which can never fire
    - Candidate A3 -- Delete test-only `checks.is_test_path`; the oracle pins `TEST_PATH_RE`, the predicate the scan actually runs (re-proposal of iter-398 B1)
    - Candidate B1 -- The literal prefilter proves a conjunction through a mandatory group alternation, so the 45 unproven patterns stop paying 2.55 s of full-text regex per self-scan (re-proposal of iter-393 B1 / iter-394 A3, now measured)
    - Candidate B2 -- One compile per (pattern, flags) per process: models validation and the scanner share `_cached_compile`, so a scan compiles each register pattern once instead of twice (983 → ~622 compiles) (re-proposal of iter-388 A3, re-measured)
    - Candidate B3 -- Memoise the per-pattern literal-set proof (`required_literal_sets` + ASCII twin) for the life of the process: 0.50 s per in-process scan, re-derived by every scan the suite runs (re-proposal of iter-393 B2, re-measured)
    winner: B1
    ship: PUSHED 283e32b
  iter-398
    lenses: unknown
    - Candidate A1 -- A committed `scan --json` baseline survives a checkout under a different directory name: `scan --name NAME` pins `target_name` (re-proposal of iter-391 B1 / iter-392 A3)
    - Candidate A2 -- The installed `radar` ships the register: the built wheel holds 0 of the 120 gap records, so `pip install` / `uvx` gets a radar with nothing on it
    - Candidate A3 -- `scan --annotations`: one GitHub workflow-command line per above-floor PRESENT locator, so a CI run marks the exact lines on the PR diff without a SARIF uploader
    - Candidate B1 -- Delete `checks.is_test_path`: the classifier calls it `test-only`, and the scanner asks `TEST_PATH_RE` directly
    - Candidate B2 -- One shared in-process CLI runner: 51 AST-identical `_run`/`_cli` copies in 17 shapes become imports from `tests/_cli.py` (re-proposal of iter-392 B3, re-measured)
    - Candidate B3 -- `_required_literal_sets_ascii` and `required_literal_sets` share one floor-and-fallback tail instead of two byte-identical copies (re-proposal of iter-393 A2)
    winner: A1
    ship: PUSHED 110d1d5
  iter-397
    lenses: hardening/DX (HEAD `a33a4a6`), integration-and-adoption (HEAD `a33a4a6`)
    - Candidate A1 -- A test that names the mitigation turns PRESENT into MANUAL in 104 of 114 checks, not 13: `content_absent` in `present_when` reads test files (re-proposal of iter-396 B1, re-measured)
    - Candidate A2 -- Django's `tests.py`, a plain `test.py`, and Jest/Vitest's `x.test.ts` / `x.test.js` are not test paths, so a test that names the mitigation reads ABSENT, "mitigation positively identified" (re-proposal of iter-396 B2, widened and measured)
    - Candidate A3 -- The radar's own `prd.json` at the target root is mitigation evidence, closing the gap it describes (re-proposal of iter-392 A1; not fixed at HEAD)
    - Candidate B1 -- A committed `scan --json` baseline survives a checkout under a different directory name: `scan --name NAME` pins `target_name` (re-proposal of iter-391 B1 / iter-392 A3)
    - Candidate B2 -- `python -m agent_gap_radar` runs the CLI, as the quality-reference repo's `python -m repolens` does (re-proposal of iter-386 A3)
    - Candidate B3 -- `--gaps R` is accepted by every verb that reads one register (`validate/list/report/show/prd`), not only `scan` (re-proposal of iter-391 B2)
    winner: A2
    ship: REVERTED
  iter-396
    lenses: hardening/DX (HEAD `2daf422`)
    - Candidate A1 -- `scan --baseline` names the carried gaps that are no longer PRESENT, and what they are now, so a closed gap is visible instead of silent
    - Candidate A2 -- A scan's ABSENT evidence shows the line that matched, so the reader sees what the "mitigation" actually is (re-proposal of iter-395 B2)
    - Candidate A3 -- `radar overlaps`: name the same-layer record pairs that rest on the same cited documents, so a curator can spot one gap filed twice (re-proposal of iter-395 B1)
    - Candidate B1 -- A test that names the mitigation still downgrades PRESENT to MANUAL: the `not` inside `present_when` reads test files, so the CHK-009 fix is half-applied in 13 checks
    - Candidate B2 -- `x.test.ts` / `x.test.js` (Jest and Vitest's default name) is not a test path, while `x.spec.ts` is, so a JS test that names the mitigation reads ABSENT, "mitigation positively identified"
    - Candidate B3 -- Re-land iter-395's test-path paragraph (`PRE_REVERT_FULL.patch`), with its self-scan-vs-base test hardened so it no longer depends on DIRECTIONS.md churn
    winner: A1
    ship: PUSHED a33a4a6
  iter-395
    lenses: narrative-and-docs (HEAD `2daf422`), new-capability (HEAD `2daf422`)
    - Candidate A1 -- Publish what a "test path" is: no consumer or research-facing doc says that `spec/`, `fixtures/` and `testing/` are excluded from mitigation evidence
    - Candidate A2 -- The scan domain off-git is published nowhere, and README:89 states it wrong (re-proposal of iter-394 B1, re-measured; what is different stated)
    - Candidate A3 -- CONSUMER_CONTRACT publishes a stale count ("there are ten") and a vague set ("`package-lock.json`, `uv.lock` and the like") where the code holds exact values (re-proposal merging iter-394 B2+B3)
    - Candidate B1 -- `radar overlaps`: name the record pairs in one layer that rest on the same cited documents, so a curator can spot one gap filed twice
    - Candidate B2 -- A scan's ABSENT evidence shows the line that matched, so the reader sees what the mitigation actually is without opening the file
    - Candidate B3 -- `radar show GAP` gains a "Related records" section: the records that cite the same documents, with how many each shares
    winner: A1
    ship: REVERTED
  iter-394
    lenses: unknown
    - Candidate A1 -- Re-land iter393's literal-proof memo (`05cb629`), now that the clone-only red is identified
    - Candidate A2 -- One `relative_to` per tracked file per scan: 4,998 -> about 400 calls, and the iter322 brake gets its headroom back
    - Candidate A3 -- The literal prefilter descends ONE group-alternation level (re-proposal; what is different stated)
    - Candidate B1 -- README says scanning "is restricted to what `git ls-files` reports", but on a non-git or not-yet-staged target a vendored file produces PRESENT
    - Candidate B2 -- CONSUMER_CONTRACT's Defaults prose says "there are ten" beside the 11-row table its own test pins to the parser
    - Candidate B3 -- The iter-391 lockfile rule is published only inside a "kept verbatim" 2026-08-16 incident narrative, as "`package-lock.json`, `uv.lock` and the like", while the code holds an exact set of 11
    winner: A2
    ship: PUSHED 2daf422
  iter-393
    lenses: simplification-and-deletion (HEAD `cbf1426`)
    - Candidate A1 -- One narrowing-refusal guard in `cli._dispatch`, replacing 6 copied sites of 2 rules
    - Candidate A2 -- Collapse the byte-identical floor-and-fallback tail shared by `required_literal_sets` and `_required_literal_sets_ascii`
    - Candidate A3 -- Fold `RuleHit`'s three completeness counters with one rule, not three hand-written `max` lines per combinator
    - Candidate B1 -- Prove a literal prefilter through a group alternation, so the 39 evaluations that "proved nothing" stop paying a regex pass on every file
    - Candidate B2 -- Memoise the per-pattern literal-set proof for the life of the process: 142 ms per scan, re-derived by every in-process scan in the suite
    winner: B2
    ship: REVERTED
  iter-392
    lenses: simplification-and-deletion (HEAD `cbf1426`)
    - Candidate A1 -- The radar's own artifacts are never evidence: a `prd.json` the build loop commits into the target closes the gap it describes (32 of 114 records)
    - Candidate A2 -- `scan --baseline` names the carried gaps that are no longer PRESENT, so a fix can be locked in instead of silently regressing
    - Candidate A3 -- A committed baseline survives a CI checkout under a different directory name: `scan --name NAME` pins `target_name` (re-proposal of iter-391 B1)
    - Candidate B1 -- One refusal helper for the narrowing flags: 4 blank-`--match` copies and 2 unknown-`--layer` copies in `_dispatch` become one `_refuse_narrowing(args)` called from the two places they live today
    - Candidate B2 -- Move the spent Done ledger (65.8 % of PRODUCT.md) into the `PRODUCT_ARCHIVE.md` that `roadmap_integrity` already unions, and retire the two iter-368 "no archive" pins
    - Candidate B3 -- One shared in-process CLI runner: the 43 AST-identical `_run`/`_cli` copies (152 lines in 6 shapes) become imports from `tests/_cli.py`
    winner: A1
    ship: unknown
  iter-391
    lenses: hardening/DX (HEAD `f8c1b5f`), integration-and-adoption (HEAD `f8c1b5f`)
    - Candidate A1 -- A dependency lockfile is never mitigation evidence unless the check names it: `package-lock.json` listing a package called `sandbox` turns a PRESENT gap ABSENT
    - Candidate A2 -- The citation gates in `tools/` refuse a near-miss `GAP-*.JSON` record, as `radar validate` has since iter 390
    - Candidate A3 -- One document cited with a tracking query (`?utm_source=...`) or an empty `?` earns an independent-source corroboration point that the same page with `#s2` does not
    - Candidate B1 -- A committed `scan --json` baseline survives a CI checkout under a different directory name: `scan --name NAME` pins `target_name`
    - Candidate B2 -- `--gaps R` is accepted by every register-reading verb, not only `scan`, so the spelling README teaches 8 times stops being a dead end on the other six
    - Candidate B3 -- `show --json` carries `needs`, the research prescription its `list --json` twin already publishes, so the one-record surface a research pass opens tells it what source would lift the record
    winner: A1
    ship: PUSHED cbf1426
  iter-390
    lenses: new-capability (HEAD `ac15e81`)
    - Candidate A1 -- A `retired` record can name the record that supersedes it (`superseded_by: GAP-NNN`), and `validate` refuses a pointer that does not resolve
    - Candidate A2 -- `radar list` (markdown and `--json`) carries `distinct_sources`, so confidence 5 resting on ONE document reads differently from confidence 5 on five (re-proposal of iter-389 B3)
    - Candidate A3 -- `radar validate FILE` checks ONE draft record before it enters the register
    - Candidate B1 -- `validate` refuses two records that share a check id, as it already refuses two that share a gap id
    - Candidate B2 -- a register entry named like a record but not ending in `.json` is refused, never silently left out of the radar
    - Candidate B3 -- a red `scan --exit-code` names the unreadable files in its `Error:` line, stderr only (re-proposal of 380 A3 / 385 B1 / 386 A2, re-sliced)
    winner: B2
    ship: PUSHED f8c1b5f
  iter-389
    lenses: unknown
    - Candidate A1 -- Every `tools/` command the docs publish runs as typed: 3 of 4 `python3 tools/...` lines die with `ModuleNotFoundError: pydantic` (re-proposal of iter-388 B1, named "the next candidate" by PM 388)
    - Candidate A2 -- `radar <verb> --help` describes every argument: 7 have no description, including `prd --project`, whose default is this tool's own name
    - Candidate A3 -- The interpreter claim says what the repo pins and why: README says "Python 3.12+" beside a `.python-version` of 3.13 whose reason lives only in the foundry state dir (re-proposal of iter-388 B3)
    - Candidate B1 -- `radar scan --match TEXT`: the builder's own words narrow the one verb that inspects their code
    - Candidate B2 -- `radar diff` names floor CROSSINGS: a record that entered or left the ranking is called that (re-proposal of iter-378 A3)
    - Candidate B3 -- `list --json` rows carry `distinct_sources`, so a consumer can tell a confidence-5 record resting on ONE source from one resting on five
    winner: B1
    ship: PUSHED ac15e81
  iter-388
    lenses: narrative-and-docs (HEAD `2c01af8`)
    - Candidate A1 -- Worker-duplicated live-scan fixtures: iter376's 4-scan `live` fixture is set up 3 times per suite run (130 s), so make each heavy instrumented fixture run once per run
    - Candidate A2 -- Determinism nodes pay ONE fresh self-scan compared with the cross-process cached document, not two back-to-back scans (about 300 -> about 150 worker-s over 11 nodes)
    - Candidate A3 -- Check patterns are compiled twice per scan and fully compiled for verbs that never search: validate with the scanner's own flags through one shared cache (`radar list` about 253 -> about 210 ms, about 39 ms off every scan)
    - Candidate B1 -- Every `tools/` command the docs publish runs as typed: 3 of 4 `python3 tools/...` lines die with `ModuleNotFoundError: pydantic`
    - Candidate B2 -- Publish the prd `sourceGap.check` object: 13 of its 14 emitted key names, `closure` included, appear nowhere in the consumer contract (roadmap row 124, re-proposal of iter-376 B2)
    - Candidate B3 -- The interpreter claim states what the repo pins and why: README says "Python 3.12+" while `.python-version` pins 3.13 for a reason recorded only outside the repo
    winner: A1
    ship: PUSHED f899990
  iter-387
    lenses: simplification-and-deletion (HEAD `1b1c872`), performance-and-throughput (HEAD `1b1c872`)
    - Candidate A1 -- Re-land iter 386's frozen-arm deletion (iter264/265/296), now that the clone-red cause is known and is not the patch
    - Candidate A2 -- One refusal site per narrowing flag in `_dispatch`: the 3 blank-`--match` copies and 2 unknown-`--layer` copies become one each
    - Candidate A3 -- Delete src helpers that the shipped dormancy classifier reports as `test-only`/`dormant`
    - Candidate B1 -- Re-land iter 386's frozen-arm deletion as the throughput fix it is, gated on a fresh-clone run (perf framing of scout A's A1)
    - Candidate B2 -- The suite's machinery-only self-scan nodes scan a `tests/`-free snapshot of HEAD: about 7.8 s -> 2.4 s per scan, about 190 worker-s per suite run
    - Candidate B3 -- One self-scan per suite run for the verdict-pinning nodes: share the live `scan --json .` payload across modules through one cached helper, not 35 subprocesses
    winner: A1
    ship: PUSHED 2c01af8
  iter-386
    lenses: integration-and-adoption (HEAD `1b1c872`), simplification-and-deletion (HEAD `1b1c872`)
    - Candidate A1 -- `scan --gap X --require VERDICT`: the first consumer of the PRD's `closure.verdict`, so "fixed" and "matched code deleted" stop reading the same
    - Candidate A2 -- An UNKNOWN finding names the target-relative file it could not read, in the existing `location_notes` key and in the `Error:` line
    - Candidate A3 -- `python -m agent_gap_radar` runs the CLI; today it fails with "is a package and cannot be directly executed"
    - Candidate B1 -- Retire the frozen-commit arms in only the 3 modules that hold 83 % of their cost (iter264, iter265, iter296)
    - Candidate B2 -- One refusal site per narrowing flag in `_dispatch`: 3 blank-`--match` copies and 2 unknown-`--layer` copies become one each
    - Candidate B3 -- Move the spent Done ledger (66 % of PRODUCT.md) out of the roadmap into the `PRODUCT_ARCHIVE.md` that `roadmap_integrity` already unions
    winner: B1
    ship: REVERTED
  iter-385
    lenses: hardening/DX (HEAD `8386df2`), integration-and-adoption (HEAD `8386df2`)
    - Candidate A1 -- A locator holding whitespace is refused at the door: `U` and `U\n` are one document, but they earn a corroboration point and pass as "resolvable"
    - Candidate A2 -- `validate` refuses a citation dated in the future (re-proposal of iter-384 B1, with what is different)
    - Candidate A3 -- One document reached over `http://` and `https://` counts as two independent sources
    - Candidate B1 -- A red `scan --exit-code` names the file it could not read: today the gate lists 105 gap ids and never the one cause
    - Candidate B2 -- `scan --gap X --require ABSENT`: the first consumer of the PRD's `closure.verdict`, because today the closure check reads exit 0 when the loop has merely made the gap NOT_APPLICABLE
    - Candidate B3 -- `prd`'s `branchName` carries the gap id, so "a gap closed by a loop that started from `radar prd`" is traceable in git history
    winner: A1
    ship: PUSHED 1b1c872
  iter-384
    lenses: unknown
    - Candidate A1 -- `--cites TEXT` on `list`/`report`/`prd`: narrow the register to records whose EVIDENCE cites a source
    - Candidate A2 -- `--match` repeatable as an AND of terms on `list`/`prd`/`report` (re-proposal of iter-383 B2, with what changed)
    - Candidate A3 -- `prd --skip GAP-ID` (repeatable): the build loop gets the top-ranked gap it has NOT already claimed (re-proposal of iter-383 B3)
    - Candidate B1 -- `validate` refuses a citation dated in the future: one typo re-anchors every evidence age in the register
    - Candidate B2 -- `scan --exit-code` refuses a `--floor` above the ladder's ceiling (5), because no finding can clear it and the gate can never go red
    - Candidate B3 -- A repeated single-valued flag is `Error:` exit 2, not a silent last-wins (third proposal, now with a gate flip on the self-scan)
    winner: B2
    ship: PUSHED 8386df2
  iter-383
    lenses: narrative-and-docs (HEAD `5d8d81f`), new-capability (HEAD `5d8d81f`)
    - Candidate A1 -- `show`'s `## Detection` docstring still describes a 16-record register; the live register has 120
    - Candidate A2 -- README names every gate script in `tools/`: 5 of 9 still appear in it zero times
    - Candidate A3 -- Every `--json` key is published in CONSUMER_CONTRACT.md: `list --json` `counts.total`/`counts.ranked` are not
    - Candidate B1 -- `radar report --match TEXT`: the builder's project-scoped radar, with the below-floor section kept
    - Candidate B2 -- `--match` is repeatable as an AND of terms on `list`/`prd`, so a two-word idea is not a literal-phrase lookup
    - Candidate B3 -- `radar prd --skip GAP-ID` (repeatable): the build loop gets the top gap it has NOT already claimed
    winner: B1
    ship: PUSHED abb6f4b
  iter-382
    lenses: unknown
    - Candidate A1 -- memoise the first-match search per (compiled regex, path) inside the scan's read-cache scope: 816 repeat searches, `scan .` ~8.0 s -> ~7.35 s, byte-identical
    - Candidate A2 -- route the suite's 28 direct `scan <repo>` call sites through the shared `_selfscan` payload: 17 modules take 121 s wall at -n 12, slowest nodes 76 / 60 / 47 / 47 / 43 s
    - Candidate A3 -- a gate that blocks AND hands the loop a PRD pays two full scans; `scan --exit-code` and `--prd` are mutually exclusive (~16 s -> ~8 s per CI run)
    - Candidate B1 -- `radar scan --help` still describes the pre-iter-380 two-code gate: "0 when it has none; same document either way", but the process exits 2 with a 0-byte stdout
    - Candidate B2 -- `list --json` publishes `counts.total` and `counts.ranked`, and the consumer contract never names them; the scan and prd payloads have two-way key brakes, list has none
    - Candidate B3 -- Board Status drift brake, re-proposed with what is different: rows 81 and 144 still read `open` 6 iterations after iter 376 measured them as shipped
    winner: B1
    ship: PUSHED 5d8d81f
  iter-381
    lenses: simplification-and-deletion (HEAD `16de0b9`)
    - Candidate A1 -- One shared in-process CLI runner: 52 copy-pasted `_run`/`_cli`/`_radar` helpers (361 lines) become one `tests/_cli.py`
    - Candidate A2 -- Retire the frozen-commit arms: 36 top-level defs and 467 lines in 11 modules re-run `git archive PRECHANGE_COMMIT` on every suite run (third proposal)
    - Candidate A3 -- One refusal per flag in `_dispatch`: fold the duplicate `--layer` check (cli.py:974 and :1153) and the duplicate blank-`--match` check (:1159 and :1162) into one site each (re-proposal of 380 B2)
    winner: absent (no pm.md)
    ship: unknown
  iter-380
    lenses: integration-and-adoption (HEAD `8e091a8`), simplification-and-deletion (HEAD `8e091a8`)
    - Candidate A1 -- `scan --exit-code` over the whole register exits 2 when an above-floor finding is UNKNOWN (re-proposal of iter-379 B1, now with its red count)
    - Candidate A2 -- `scan --json` says where its locators are rooted, so a monorepo gate's file annotations point at real files
    - Candidate A3 -- an UNKNOWN finding names the file it could not read, in `--json` and in the brief
    - Candidate B1 -- Retire the 11 modules' frozen-commit arms (`PRECHANGE_COMMIT` + `git archive`): one-time refactor proofs re-paid on every suite run
    - Candidate B2 -- One refusal site per flag in `_dispatch`: the unknown-`--layer` check (2 sites) and the blank-`--match` check (2 sites) collapse to one each
    - Candidate B3 -- "The record bare `prd` builds from" gets ONE construction site: `diff.prd_target` and cli's bare-prd path stop deriving it twice
    winner: A1
    ship: PUSHED 16de0b9
  iter-379
    lenses: hardening/DX (HEAD `eac2256`), integration-and-adoption (HEAD `eac2256`)
    - Candidate A1 -- A deeply nested JSON file crashes `validate`/`list`/`diff`/`scan --baseline` with a RecursionError traceback, exit 1
    - Candidate A2 -- `--floor` accepts any integer, so `scan --exit-code --floor 6` turns a red gate green over identical findings (re-proposal of iter-258 B2)
    - Candidate A3 -- A repeated single-valued flag silently keeps the LAST value; iter 378's new `prd --match/--layer` and `scan --baseline` inherit it
    - Candidate B1 -- `scan --exit-code` gives a green gate to a scan that is 105/119 UNKNOWN, the verdict the contract says a gate must "never" treat as a pass
    - Candidate B2 -- The PRD's `closure` object names the command that reads it, so the build loop can run its own definition of done
    - Candidate B3 -- `prd`'s `branchName` carries the gap id, so the vision's "done" (a gap closed by a loop that started from `radar prd`) can be traced in git history
    winner: A1
    ship: PUSHED 8e091a8
  iter-378
    lenses: new-capability (HEAD `7c97301`), hardening/DX (HEAD `7c97301`)
    - Candidate A1 -- `radar prd` takes `list`'s narrowing flags (`--match TEXT`, `--layer L`), so the build loop gets the top gap in the builder's area, not just the global top
    - Candidate A2 -- `radar show GAP` states the record's derived standing, "rank 2= of 119 (tied with 21)" or "below floor (2)", in the brief and in `show --json`
    - Candidate A3 -- `radar diff` names floor crossings: a record that ENTERED or LEFT the ranking is called that, not just "confidence: 4 -> 1"
    - Candidate B1 -- `radar validate` enforces the contract's "the id is the file name's PREFIX": today a file named `GAP-077-wrong.json` holding GAP-001 validates OK
    - Candidate B2 -- A directory that is not a register gets one sentence, not a 44 KB `Error:` line
    - Candidate B3 -- `radar list` over a zero-record domain writes a bare `\n`, while the code's own justification says documents "show their own emptiness"
    winner: A1
    ship: PUSHED eac2256
  iter-377
    lenses: narrative-and-docs (HEAD `4f265e6`), new-capability (HEAD `4f265e6`)
    - Candidate A1 -- README names 4 of the 9 `tools/` scripts; the 5 gates that enforce its own "Design constraints" appear in it zero times
    - Candidate A2 -- The iter-376 prefilter figure in `checks.py` decayed within ONE commit; make `tools/scan_cost.py` re-derive it as README promises
    - Candidate A3 -- `read_cache_scope`'s docstring describes a scope that memoises `_read`; it now owns FOUR stacks and its own comment says "Both frames"
    - Candidate B1 -- `radar diff` names what the ranking did: "Top gap: GAP-041 -> GAP-003", in the report and as a `ranking` key in `--json`
    - Candidate B2 -- Honest ranks: tied records share a rank ("2=") and the report says how much of the order is a tiebreak
    - Candidate B3 -- `radar show GAP` states where the record stands: "rank 2= of 119 (tied with 21 others)" or "below floor (2)"
    winner: B1
    ship: PUSHED 7c97301
  iter-376
    lenses: narrative-and-docs (HEAD `1e5369f`)
    - Candidate A1 -- Memoise the literal prefilter per (path, literal) inside the read-cache scope: `radar scan .` 8.7 s -> 7.7 s, byte-identical
    - Candidate A2 -- Opt-in `scan --jobs N`: spread the 119 checks over a process pool, same bytes
    - Candidate A3 -- A deterministic work-count brake: pin the scan's regex-pass and containment-test counts, not its seconds
    - Candidate B1 -- Board Status drift brake, ledger-vs-board form: rows 81 and 144 read `open` although Done-ledger bullets ship them in full (iters 307, 308)
    - Candidate B2 -- Publish the whole `prd.json` shape: 13 emitted key paths under `sourceGap.check`, `evidence[]` and `stories[]` exist nowhere in the consumer contract (row 124, open since iter 221)
    - Candidate B3 -- Rows 64/70 and the Next-up ship order still say "the index/archive split this product has never done", but iter 368 did it, and this suite now enforces a 240,000-char wall the rows say does not exist
    winner: A1
    ship: PUSHED 4f265e6
  iter-375
    lenses: simplification-and-deletion (HEAD `0971a65`), performance-and-throughput (HEAD `0971a65`)
    - Candidate A1 -- Retire the last frozen-commit arms: 11 test modules still `git archive` a pinned PRECHANGE_COMMIT sha
    - Candidate A2 -- Move the 120 pre-iter-300 Done-ledger rows verbatim into `PRODUCT_ARCHIVE.md`, the archive `roadmap_integrity` already unions and nobody has created
    - Candidate A3 -- Collapse the duplicated in-process `_cli` runners in tests/ onto one `tests/_cli_runner.py`
    - Candidate B1 -- Self-scan once per suite run, not once per xdist worker per module: one shared cache of the live self-scan payload
    - Candidate B2 -- `required_literal_sets` distributes over a grouped top-level alternation: 27 unprovable patterns cost 1.56 s (19 % of the scan)
    - Candidate B3 -- Strengthen weak proved literals: 50 zero-hit patterns still pay 0.94 s because their DNF is `{d}` / `{id}` / `{len}`
    winner: B1
    ship: PUSHED 1e5369f
  iter-374
    lenses: simplification-and-deletion (HEAD `1898b12`)
    - A1 -- `scan --json --baseline` publishes WHICH gaps are new, not only the exit code
    - A2 -- a renamed checkout can still use its baseline: `scan --target-name NAME` (the refusal stays the default)
    - A3 -- `radar scan` markdown ends with the next commands it already supports (`show`, `--prd`, `--baseline`)
    - Candidate A1 -- Collapse 36 copy-pasted in-process CLI runners in tests/ into one shared `tests/_cli_runner.py`
    - Candidate A2 -- Move the pre-iter-300 Done-ledger bullets whole into `PRODUCT_ARCHIVE.md`, the archive `roadmap_integrity` already reads and nobody has created
    - Candidate A3 -- Collapse row 117's 20 hand-spelled `Error: ` emit sites in `tools/` onto one emitter per portability class
    winner: A1
    ship: PUSHED 0971a65
  iter-373
    lenses: hardening/DX (HEAD `460fad2`), integration-and-adoption (HEAD `460fad2`)
    - Candidate A1 -- One self-referencing symlink aborts a whole non-git scan with a reasonless `Error: cannot scan target: <path>`
    - Candidate A2 -- A repeated single-valued flag is `Error:` exit 2 on every verb, not a silent last-wins
    - Candidate A3 -- A NOT_APPLICABLE decided over oversized or non-UTF-8 files reports `skipped_files: 0`: the contract's "counted, not weighed" disclosure never reaches applies_when
    - Candidate B1 -- `radar scan` names the bridge it already has: a PRESENT finding tells the reader how to hand it to a build loop
    - Candidate B2 -- REGISTER.md, the builder's reference, links each ranked row to its evidence record
    - Candidate B3 -- `radar scan TARGET --closure PRD`: the loop checks its own work against the prd.json it was handed (re-proposal of iter-368 A1)
    winner: A3
    ship: PUSHED 1898b12
  iter-372
    lenses: new-capability (HEAD `df9097f`), hardening/DX (HEAD `df9097f`)
    - Candidate A1 -- `scan --gap` is repeatable: a team scans exactly the gaps it owns, and a second `--gap` stops being silently dropped
    - Candidate A2 -- Honest ranks: tied records share a rank ("2=") and the report says how much of the order is a tiebreak
    - Candidate A3 -- `radar report` gains `## By gap type`: the taxonomy's second axis gets its first census, zeros kept
    - Candidate B1 -- A tracked file the scanner cannot read turns PRESENT into NOT_APPLICABLE, silently, with `skipped_files: 0`
    - Candidate B2 -- One self-referencing symlink aborts a whole non-git scan with a reasonless `Error: cannot scan target: <path>`
    - Candidate B3 -- A repeated single-valued flag is `Error:` exit 2 on every verb, not a silent last-wins
    winner: B1
    ship: PUSHED 460fad2
  iter-371
    lenses: narrative-and-docs (HEAD `00cf58b`), new-capability (HEAD `00cf58b`)
    - Candidate A1 -- README names every flag the parser accepts: `list --match` (iter 366's headline) and `--floor` appear in README zero times
    - Candidate A2 -- Publish the `prd.json` shape: 11 emitted keys exist nowhere in the consumer contract (row 124 open since iter 221)
    - Candidate A3 -- src/ docstrings stop restating live-register figures they do not derive: "0 of 361 live patterns" and an unprovenanced "2.96x" (measures 3.34x today)
    - Candidate B1 -- `radar diff` reports what the ranking did, not only what the fields did: the top gap changed and diff said "Changed (0)"
    - Candidate B2 -- `radar report --match TEXT`: the full ranked radar narrowed to the builder's project idea, below-floor section kept
    - Candidate B3 -- `radar show GAP` states the record's rank: "2 of 119 ranked", or "below floor", in the brief and in `show --json`
    winner: A1
    ship: PUSHED df9097f
  iter-370
    lenses: performance-and-throughput (HEAD `0aa36aa`), narrative-and-docs (HEAD `0aa36aa`)
    - Candidate A1 -- The folded fast path accepts the case-insensitive patterns it declines today: `radar scan .` 8.0 s -> 7.2 s, byte-identical
    - Candidate A2 -- Session-shared self-scan: compute each distinct `radar scan .` output once per test session
    - Candidate A3 -- Literal sets prove through a grouped alternation, so the prefilter skips files for the 45 patterns it now runs blind
    - Candidate B1 -- Board Status drift brake: rows 81 and 144 still read `open` 60+ iterations after shipping; flip them and make `roadmap_integrity` see the class (row 91)
    - Candidate B2 -- The machine-consumer contract publishes every JSON key the verbs emit: 15 keys are unpublished today, and a brake keeps it that way
    - Candidate B3 -- State the roadmap's REAL size cap where a PM looks: 240,000 chars (13,967 headroom) is written nowhere, while rows 64 and 70 still steer by the foundry's 54,000 and claim no archive exists
    winner: A1
    ship: PUSHED 00cf58b
  iter-369
    lenses: simplification-and-deletion (HEAD `f1c9136`), performance-and-throughput (HEAD `f1c9136`)
    - Candidate A1 -- Retire the last frozen-commit arms: 11 test modules still pin a PRECHANGE_COMMIT sha
    - Candidate A2 -- Stub long Done-ledger bullets in PRODUCT.md, bodies verbatim to an archive
    - Candidate A3 -- One `--layer` refusal site in `_dispatch` instead of two
    - Candidate B1 -- Session-shared self-scan: compute each distinct `radar scan .` output once per test session
    - Candidate B2 -- Collapse the duplicated self-scan determinism nodes into one parametrized node
    - Candidate B3 -- `required_literal_sets` distributes over a grouped alternation so the prefilter can skip files
    winner: B1
    ship: PUSHED 0aa36aa
  iter-368
    lenses: integration-and-adoption (HEAD `2619ae3`), simplification-and-deletion (HEAD `2619ae3`)
    - Candidate A1 -- `radar scan TARGET --closure PRD`: the build loop checks its own work against the prd.json it was handed
    - Candidate A2 -- `scan --prd --with-fixtures`: the target-driven bridge cannot inline the reproduction bytes the register-driven one can
    - Candidate A3 -- `python -m agent_gap_radar` runs the CLI
    - Candidate B1 -- Retire the last frozen-commit arms: 33 test nodes in 10 modules still `git archive`/`git show` a pinned sha
    - Candidate B2 -- Move shipped board rows' Notes prose out of PRODUCT.md: 376,325 -> 222,987 chars with 1 real pin to re-word
    - Candidate B3 -- One `--layer` refusal site instead of two in `_dispatch` (cli.py:962 and :1121-1122)
    winner: B2
    ship: PUSHED f1c9136
  iter-367
    lenses: hardening/DX (HEAD `51c0587`), integration-and-adoption (HEAD `51c0587`)
    - Candidate A1 -- A gap id typed into a register-path slot gets told what it is, not just "not a directory"
    - Candidate A2 -- Suite-wide socket tripwire: the "no network in tests" clause is witnessed in 6 of 165 modules
    - Candidate A3 -- Stop the one-way ratchet pins: a new flag should cost one inventory edit, not four hand-kept literals
    - Candidate B1 -- `radar prd --match TEXT`: hand the build loop the top-ranked gap that matches the builder's project idea
    - Candidate B2 -- The register travels with the tool: the installed wheel carries 0 of 120 gap records
    - Candidate B3 -- `python -m agent_gap_radar` runs the CLI (today: "is a package and cannot be directly executed")
    winner: A1
    ship: PUSHED 2619ae3
  iter-366
    lenses: new-capability (HEAD `5cbf659`), hardening/DX (HEAD `5cbf659`)
    - Candidate A1 -- `radar list --match TEXT`: find the gaps that match a builder's project idea, searching prose and not just titles
    - Candidate A2 -- `radar source LOCATOR`: what the register stands on if one document is retracted
    - Candidate A3 -- `radar scan --gap` repeatable: scan exactly the subset of gaps a team owns
    - Candidate B1 -- `_scope_note` stops silently dropping globs past the 4th: re-land the one-liner whose blocker (frozen-sha tests) iter 362 deleted
    - Candidate B2 -- CLI error-contract sweep: every verb on hostile input exits 2 with `Error: ` on stderr, never a traceback
    - Candidate B3 -- `verify_mutations.py` counts a mutant as caught only on pytest exit 1, not on any non-zero
    winner: unparsed (pm.md present)
    ship: PUSHED 51c0587
  iter-365
    lenses: narrative-and-docs (HEAD `6e69748`)
    - Candidate A1 -- Board Status drift brake: rows 81 and 144 read `open` after shipping; flip them and add a brake that would have caught them
    - Candidate A2 -- Write row 114's iter-342 decision where readers look: the contract's search-cap paragraph, the `Next up` head and row 114's Status
    - Candidate A3 -- checks.py:944-951 comment says the fast-path BODY is "byte-identical"; since `6e69748` it is lower-cased, so restate the real invariant and pin it
    - Candidate B1 -- Source concentration gains a retraction blast-radius column: "if this source is retracted, N records lose confidence, M leave the ranking"
    - Candidate B2 -- `radar prd --layer L`: emit the build-loop PRD for the top-ranked gap IN a layer
    - Candidate B3 -- `## One retraction from the floor`: the above-floor records whose place in the ranking rests on a single document
    winner: A2
    ship: PUSHED 5cbf659
  iter-364
    lenses: performance-and-throughput, narrative-and-docs
    - Candidate A1 -- `_folded_fast_path` accepts uppercase LITERAL letters by lowercasing them: `radar scan .` 8.5 s -> 7.3 s, byte-identical
    - Candidate A2 -- Teach `required_literal_sets` to distribute over a grouped alternation: 26 unprovable patterns cost 2.52 s, 30 % of the scan
    - Candidate A3 -- Collapse the seven duplicated live-scan determinism nodes into one parametrized node: about 188 worker-seconds of suite time
    - Candidate B1 -- Two ledgered ships still read `open` (rows 81 and 144): flip them and ship row 91's missing brake, "a ledgered row id must be `shipped`"
    - Candidate B2 -- Row 114's decision shipped in iter 342 but was never written where readers look: the contract's search-cap paragraph and the `Next up` pointer both still describe the pre-decision world
    - Candidate B3 -- Row 35 ("memoise the decision") stays `open` and eligible after three refutations; iter 363's measurement (0 of 282 hits) exists nowhere in the product repo
    winner: A1
    ship: PUSHED 6e69748
  iter-363
    lenses: simplification-and-deletion, performance-and-throughput
    - Candidate A1 -- Retire the git-archived frozen-tree (`PRECHANGE_COMMIT`) tests in iters 219-296 + an AST brake
    - Candidate A2 -- Collapse `_scope_note`'s inline `", ".join(globs[:4])` into `_render_scope` (re-land the reverted iter-360 one-liner)
    - Candidate A3 -- Archive-paydown of PRODUCT.md: move shipped-row Notes prose to `PRODUCT_ARCHIVE.md`
    - Candidate B1 -- Move target-independent self-scan tests onto a small fixture tree (77 -> <=25 self-scans)
    - Candidate B2 -- Memoise content-rule results per scan by `(kind, pattern, globs, exclude_tests, boolean_only)`
    - Candidate B3 -- Run each determinism test's second scan on the same parsed register, in-process, instead of a second subprocess
    winner: B2
    ship: REVERTED
  iter-362
    lenses: integration-and-adoption, simplification-and-deletion
    - Candidate A1 -- `validate --json`: a machine-readable verdict for CI
    - Candidate A2 -- `scan --answers FILE`: a way back in for MANUAL findings
    - Candidate A3 -- `diff --layer L`: match the other register-reading verbs
    - B1 -- Retire the 29 frozen-commit two-arm byte-identity tests (and their 13 harness copies)
    - B2 -- Collapse the two `--layer` validation sites in `_dispatch` into one pre-dispatch check
    - B3 -- Consolidate the 13 copies of the two-arm harness into one `tests/_two_arm.py`
    winner: B1
    ship: PUSHED 0771e11
  iter-360
    lenses: unknown
    - Candidate A1 — `diff --layer L`: narrow a register diff to one taxonomy layer
    - Candidate A2 — `validate --json`: machine-readable validation output for CI consumers
    - Candidate A3 — `list --gap-type T`: filter the gap listing by gap type
    - Candidate B1 — Add `help=` text to the 5 bare `add_argument` calls and a brake test
    - Candidate B2 — `_scope_note` silently drops globs beyond the 4th; call `_render_scope` instead
    - Candidate B3 — `verify_mutations.py` exit-code strictness: `!= 0` → `== 1` (unshipped iter-354)
    winner: B2
    ship: REVERTED
  iter-354
    lenses: new-capability, hardening/DX
    - Candidate A1 -- `diff --layer L` filter for layer-scoped gap diffing
    - Candidate A2 -- `validate --json` structured error output
    - Candidate A3 -- `list --gap-type T` filter by gap type
    - Candidate B1 -- Add `help=` text to the 7 bare `add_argument` calls plus a no-bare-argument brake
    - Candidate B2 -- `validate --json`: machine-readable validation error output
    - Candidate B3 -- `verify_mutations.py`: distinguish test failure from framework error
    winner: B3
    ship: unknown
  iter-353
    lenses: unknown
    - Candidate B1 -- 3 of 9 tool scripts absent from every hand-maintained .md file
    - Candidate B2 -- Scan feature flags (`--prd`, `--exit-code`, `--baseline`) absent from "Scanning a real target" prose
    - Candidate B3 -- 6 of 27 CLI `add_argument` calls carry no `help=` text
    - Candidate B1 -- `scan --answers <file>`: resolve MANUAL findings with a target-side answer file
    - Candidate B2 -- `validate --json`: machine-readable validation output for CI consumers
    - Candidate B3 -- `diff --layer L`: scope register-state comparisons to one layer
    winner: B3
    ship: unknown
  iter-347
    lenses: unknown
    - Candidate A1 -- README stale hard-coded count ("ten records spanning six")
    - Candidate A2 -- 5 of 9 tool scripts missing from hand-maintained docs
    - Candidate A3 -- Scan feature flags absent from narrative prose section
    - Candidate B1 -- `scan --answers <file>`: resolve MANUAL findings with a target-side answer file
    - Candidate B2 -- `validate --json`: machine-readable validation output for CI consumers
    - Candidate B3 -- `diff --layer L`: scope register-state comparisons to one layer
    winner: A1
    ship: PUSHED 4aabe40
  iter-345
    lenses: unknown
    - Candidate B1 — Collapse `_scope_note`'s inline glob formatting into a call to `_render_scope`
    - Candidate B2 — Extract the shared prove-and-fallback tail of `required_literal_sets` / `_required_literal_sets_ascii`
    - Candidate B3 — Collapse `_read` and `_folded` duplicate caching pattern into one helper
    - Candidate B1 — Cache `re.compile` results per `(pattern, flags)` across the full scan
    - Candidate B2 — Cache `required_literal_sets` and `_required_literal_sets_ascii` per pattern string
    - Candidate B3 — Parallelise the 58 non-trivial gap checks with `concurrent.futures.ProcessPoolExecutor`
    winner: B1
    ship: PUSHED e7b827a
  iter-344
    lenses: unknown
    - Candidate A1 — `show --json`: the machine-readable brief for one gap record
    - Candidate A2 — `scan --answers <file>`: resolve MANUAL findings with a target-side answer file
    - Candidate A3 — `validate --json`: machine-readable validation output for CI consumers
    - Candidate B1 — Collapse `_scope_note`'s inline glob formatting into a call to `_render_scope`
    - Candidate B2 — Extract the shared prove-and-fallback tail of `required_literal_sets` / `_required_literal_sets_ascii`
    - Candidate B3 — Collapse `_read` and `_folded` duplicate caching pattern into one helper
    winner: A1
    ship: PUSHED 230f460
  iter-343
    lenses: unknown
    - Candidate A1 — Four `tools/*.py` scripts treat `--help` as a filesystem path and exit 2
    - Candidate A2 — Bidirectional tool inventory: 2 of 9 tools missing from `test_iter206_behavior.py`
    - Candidate A3 — Five CLI `add_argument` calls carry no `help=` text, and no brake prevents more
    - Candidate B1 — `show --json`: machine-readable brief for one gap record
    - Candidate B2 — `scan --answers <file>`: resolve MANUAL findings with a target-side answer file
    - Candidate B3 — `validate --json`: machine-readable validation output for CI consumers
    winner: A1
    ship: PUSHED 094b8c4
  iter-342
    lenses: unknown
    - Candidate A1 — `scan --answers <file>`: resolve MANUAL findings with a target-side answer file
    - Candidate A2 — `report --json`: the register document as a machine-readable object
    - Candidate A3 — `validate --json`: machine-readable validation output for CI consumers
    - Candidate B1 -- Row 114: the product decision on `ABSENT` over unread bytes
    - Candidate B2 -- Row 89: `verify_mutations.py` counts any non-zero exit as CAUGHT
    - Candidate B3 -- Five positional arguments across four verbs have no `help=` text
    winner: B1
    ship: PUSHED 74e0219
  iter-341
    lenses: unknown
    - Candidate B1 — README:123 stale "ten records spanning six" claim replaced with derivation sentence plus drift brake
    - Candidate B2 — Five `tools/*.py` scripts absent from any hand-maintained `.md` file
    - Candidate B3 — `scan --prd` and `scan --exit-code --baseline` are documented in quickstart but not in the "Scanning a real target" prose section
    - Candidate B1 — `scan --layer L`: narrow the scan domain to one layer of the closed taxonomy
    - Candidate B2 — `scan --answers <file>`: resolve MANUAL findings with a target-side answer file
    - Candidate B3 — `report --json`: the register document as a machine-readable object
    winner: B1
    ship: PUSHED b058e8d
  iter-337
    lenses: unknown
    - Candidate A1 — Five CLI arguments have no `help=` text and no brake prevents more
    - Candidate A2 — Four `tools/*.py` scripts treat `--help` as a filesystem path and refuse with exit 2
    - Candidate A3 — `test_iter206_behavior.py`'s tool inventory covers 7 of 9 tools, and the completeness test is one-directional
    - Candidate B1 — `show --json`: the machine-readable brief for one gap record
    - Candidate B2 — `scan --answers <file>`: a return channel for the 29 MANUAL findings every self-scan produces
    - Candidate B3 — `test_iter206_behavior.py` tool inventory is one-directional: 7 of 9 tools covered, and drift is undetectable
    winner: B1
    ship: unknown
  iter-335
    lenses: narrative-and-docs, new-capability
    - Candidate B1 — README stale record/layer counts
    - Candidate B2 — Five CLI arguments have no `help=` text
    - Candidate B3 — Tool scripts absent from contributor-facing docs
    - Candidate B1 — `show --json`: the machine-readable brief for one gap record
    - Candidate B2 — `scan --answers <file>`: resolve MANUAL findings with a target-side answer file
    - Candidate B3 — `list --gap-type T`: filter the listing by gap type
    winner: B1
    ship: unknown
  iter-334
    lenses: unknown
    - Candidate A1 — Cache `required_literal_sets` and `_required_literal_sets_ascii` per pattern string
    - Candidate A2 — Pre-compile regex patterns once per register load and reuse via a module-level cache dict
    - Candidate A3 — Sort literal-set conjunctions by descending literal length for earlier `all()` short-circuit
    winner: absent (no pm.md)
    ship: unknown
  iter-327
    lenses: unknown
    - Candidate B1 — Extract the shared prove-and-fallback tail of `required_literal_sets` / `_required_literal_sets_ascii` into a private helper
    - Candidate B2 — Replace `radar_report`'s hard-coded `= 2` default with `CONFIDENCE_FLOOR_DEFAULT`
    - Candidate B3 — Collapse `_scope_note`'s inline glob formatting into a call to `_render_scope`
    - Candidate B1 — Pre-compile the `_FOLD_UNSAFE` split pattern in `_leading_literal_run`
    - Candidate B2 — Cache compiled regexes in `evaluate` across rules sharing the same pattern string
    - Candidate B3 — Sort literal-set conjunctions by descending length so the prefilter short-circuits earlier
    winner: B2
    ship: unknown
  iter-326
    lenses: unknown
    - Candidate A1 — `radar show --json`: the machine-readable brief for one gap record
    - Candidate A2 — `radar scan --answers <file>`: resolve MANUAL findings with a target-side answer file
    - Candidate A3 — `radar list --status S`: filter the listing by the record axis the gate keys on
    - Candidate B1 — Delete test-only `layer_names()` and `gap_type_names()` convenience wrappers from taxonomy.py
    - Candidate B2 — Extract the shared prove-and-fallback tail of `required_literal_sets` / `_required_literal_sets_ascii` into a private helper
    - Candidate B3 — README:123 stale "seeded with ten records spanning ... six layers" claim replaced with a derivation sentence
    winner: B1
    ship: PUSHED 8bffe14
  iter-325
    lenses: unknown
    - Candidate B1 -- Five `add_argument` calls across five verbs carry no `help=` text, and no brake prevents more
    - Candidate B2 -- Four `tools/*.py` scripts treat `--help` as a filesystem path and refuse with exit 2
    - Candidate B3 -- The research contract's self-verify command (row 50) is not round-tripped against `promote.py`'s parser
    - Candidate B1 — `radar scan --answers <file>`: resolve MANUAL findings with a target-side answer file
    - Candidate B2 — `radar report --layer L`: the register document scoped to one layer
    - Candidate B3 — `radar list --status S`: filter the listing by the record axis the gate keys on
    winner: B2
    ship: PUSHED 7957a75
  iter-324
    lenses: unknown
    - Candidate A1 — `radar scan --answers <file>`: resolve MANUAL findings with a target-side answer file
    - Candidate A2 — `radar report --layer L`: the register document scoped to one layer
    - Candidate A3 — `radar show --json`: the machine-readable brief for one gap record
    - Candidate B1 -- Five arguments across four verbs have no `help=` text in `build_parser()`
    - Candidate B2 -- `radar scan` error messages leak the resolved absolute path instead of echoing the user's input
    - Candidate B3 -- Five of nine `tools/*.py` scripts appear in zero hand-maintained `.md` files
    winner: B2
    ship: PUSHED f7b3fe9
  iter-323
    lenses: unknown
    - Candidate B1 — README:123 stale "seeded with ten records spanning … six" claim
    - Candidate B2 — Confidence floor = 2: the constant is published, the reasoning is nowhere
    - Candidate B3 — Five of nine `tools/*.py` scripts are unnamed in any hand-maintained document
    - Candidate B1 — `radar scan --answers <file>`: a home for the 29 MANUAL questions every scan asks
    - Candidate B2 — `radar report --layer L`: the register document scoped to the one layer a builder owns
    - Candidate B3 — `radar show --json`: the machine-readable brief for one gap record
    winner: B2
    ship: PUSHED 27a8448
  iter-322
    lenses: performance-and-throughput
    - Candidate A1 -- Hoist the tracked-to-relative conversion out of _iter_tracked
    - Candidate A2 -- Memoize `pathlib.relative_to` per (path, target) inside the evaluate loop
    - Candidate A3 -- Pre-compute the per-scan `target.resolve()` once instead of per _iter_tracked call
    - Candidate B1 — README:123 stale "seeded with ten records spanning" claim
    - Candidate B2 — Confidence floor = 2: the constant is published, the reasoning is nowhere
    - Candidate B3 — Five of nine `tools/*.py` scripts are unnamed in any hand-maintained document
    winner: A1
    ship: PUSHED 624ad28
  iter-310
    lenses: unknown
    - Candidate A1 — hoist `_iter_tracked`'s relative-path list out of the per-glob loop
    - Candidate A2 — cache compiled regexes across `_validate_rule` and `evaluate`
    - Candidate A3 — the suite still spawns the live self-scan from 8+ test files; share one snapshot
    - Candidate B1 — CONSUMER_CONTRACT:469 stale NOT_APPLICABLE count and ratio
    - Candidate B2 — confidence floor = 2: the constant is published, the reasoning is nowhere
    - Candidate B3 — README:123 "seeded with ten records spanning" six layers: stale at 120 records and 11 layers
    winner: B1
    ship: PUSHED a64f0aa
  iter-309
    lenses: unknown
    - Candidate A1 -- Delete the `_PublishedErrorParser` alias and its self-referential test
    - Candidate A2 -- Extract the shared assembly-and-fallback tail of `required_literal_sets` / `_required_literal_sets_ascii` into a private helper
    - Candidate A3 -- Inline `_status_list` in `cli.py:50-57`: a 2-line body behind an 8-line definition used at exactly 2 call sites
    - Candidate B1 -- hoist the relative-path list out of _iter_tracked so it is built once per scan, not 160 times
    - Candidate B2 -- the test suite's slowest 20 tests are dominated by repeated subprocess scans that share identical HEAD output
    - Candidate B3 -- cache compiled regexes per pattern string so the hot-path re.compile runs ~282 times instead of ~1,146
    winner: A1
    ship: PUSHED 3f2cc32
  iter-308
    lenses: unknown
    - Candidate A1 -- `show GAP-9`, `show gap-009`, `scan --gap 9` all refuse where the canonical spelling is unambiguous
    - Candidate A2 -- `scan --json` does not publish the register identity, so two scans from different registers look comparable
    - Candidate A3 -- `list --status S`: the record axis the gate keys on has no listing filter
    - Candidate B1 -- Delete the `_PublishedErrorParser` alias in `cli.py:470` and its self-referential test assertion
    - Candidate B2 -- Extract the shared assembly-and-fallback tail of `required_literal_sets` / `_required_literal_sets_ascii` into a private helper
    - Candidate B3 -- Inline `_status_list` in `cli.py:50-57`: a 2-line body behind an 8-line definition used at exactly 2 call sites
    winner: A1
    ship: PUSHED 533ee74
  iter-307
    lenses: hardening/DX -- iteration 307
    - Candidate A1 -- `show GAP-9`, `show gap-009`, `scan --gap 9` all refuse where the canonical spelling is unambiguous
    - Candidate A2 -- `list --json --layer L` does not echo the layer it was narrowed to
    - Candidate A3 -- `scan --json` does not publish the register identity, so two scans built from different registers look comparable
    - Candidate B1 -- `list --json --layer L` does not echo the layer it was narrowed to (roadmap row 81)
    - Candidate B2 -- `show GAP-9`, `show gap-009`, `scan --gap 9` all refuse where the canonical spelling is unambiguous
    - Candidate B3 -- `scan --json` does not publish the register identity, so two scans built from different registers look comparable
    winner: A2
    ship: PUSHED d15a7a8
  iter-306
    lenses: unknown
    - Candidate A1 -- `radar scan --answers <answers.json>`: a MANUAL finding gets a target-side citation the tool verifies offline
    - Candidate A2 -- `radar list --status S`: filter the listing by the record axis the gate already keys on
    - Candidate A3 -- `radar report --layer L`: the register document scoped to the one layer a builder owns
    - Candidate B1 -- re-land the iter-305 baseline partition (reviewer APPROVED, only tester + gate remain)
    - Candidate B2 -- a newline in `title` passes `radar validate` and breaks `list`, `show`, and `report`
    - Candidate B3 -- `show GAP-9`, `show gap-009`, `scan --gap 9` all refuse where the canonical spelling is unambiguous
    winner: B1
    ship: PUSHED 7731896
  iter-305
    lenses: narrative-and-docs, new-capability
    - Candidate A1 -- re-land the iteration-304 ledger repair (now 11 revert rows + `unexplained_reverts` brake) with the clean-clone question ANSWERED, not guessed
    - Candidate A2 -- README shows 0 of 5 flags a builder needs to run the gate the docs describe, and its `radar prd .` line promises what the verb refuses
    - Candidate A3 -- the nine `tools/*.py` brakes: four refuse `--help` with exit 2, five are named in no hand-maintained document, and the roadmap brake that gates every ship is one of the undocumented ones
    - Candidate B1 -- `scan --exit-code --baseline` tells a register update apart from a target regression: the one baseline line partitions "new" into REGRESSED (the baseline scanned it and it was not PRESENT) and UNSCANNED (the baseline never carried the id)
    - Candidate B2 -- `radar diff OLD.json NEW.json` over two `scan --json` documents of one target: verdict moves per gap (`PRESENT -> ABSENT`), findings added/removed, `--json` object, `--exit-code` = 1 on a move INTO PRESENT
    - Candidate B3 -- `radar show GAP-XXX` gains a `## Lookalikes` section: the record's neighbours at containment >= 0.20 from the detector `tools/promote.py` already runs at the door (roadmap row 119, re-shaped from a `report` section to a `show` section)
    winner: B1
    ship: unknown
  iter-304
    lenses: performance-and-throughput, narrative-and-docs
    - Candidate A1 -- the suite still spawns the live self-scan from every test module except the one iteration 297 memoized; count the spawns and the wall-clock at HEAD, then share one snapshot across modules
    - Candidate A2 -- `pathlib.relative_to` is called once per (file, check) inside the scan critical path for ~300 distinct answers; memoize per scan
    - Candidate A3 -- `scan --json` on the self-scan is ~144 KB and every gate run re-emits and re-parses it; measure repeated prose share and bound the payload
    - Candidate B1 -- the done ledger promises a row for every iteration whose ship never landed, and 10 of the 16 reverts the committed `DIRECTIONS.md` records have none: write the 10 rows and make `tools/roadmap_integrity.py` cross `ship: REVERTED` against `- iter NN`
    - Candidate B2 -- the confidence floor `2` is spelled by hand in seven places in `src/` with no named constant and no sentence saying WHY 2; publish one constant whose docstring is the reasoning, derive the three `(default 2)` help strings from it, and pin `--help` to the `confidence_floor` `--json` publishes
    - Candidate B3 -- README never shows 5 of the 11 published long flags (`--floor`, `--layer`, `--project`, `--with-fixtures`, `--version`) and its `radar prd .` line says "for the top gap" where the verb is floor-gated and refuses with exit 2; add the missing lines and a test that reads README's flag coverage off `tests/_surface_inventory.py`
    winner: B1
    ship: REVERTED
  iter-303
    lenses: simplification-and-deletion, performance-and-throughput
    - Candidate A1 -- the CLI's flag inventory is pinned by equality in SIX test files plus a seventh that reads three of them as TEXT, so iteration 302 re-baselined 61 lines in 7 files to add ONE flag; keep one pin, delete the other five and the text-reading meta-pin
    - Candidate A2 -- `checks.py:1632` `required_literal_sets` and `:1675` `_required_literal_sets_ascii` are the same four statements copied twice (one call differs); collapse the two DNF bodies into one private function and keep the audited floor -- the wide "three provers to one" version is priced here (134 test refs, 12 seam substitutions, one tool counter) and NOT recommended
    - Candidate A3 -- `cli.py:469` still binds one class to two names (`_PublishedErrorParser = PublishedErrorParser`), and the ONLY consumer of the second name is a test asserting the two names are the same object; delete the alias and that assertion
    - Candidate B1 -- the suite still spawns the live self-scan from every test module except the one iteration 297 memoized; measure the spawn count and wall-clock at HEAD and share one snapshot across modules
    - Candidate B2 -- `pathlib.relative_to` is still called once per (file, check) inside the scan critical path for ~300 distinct answers; memoize per scan
    - Candidate B3 -- `scan --json` on the self-scan is ~144 KB and the gate re-emits and re-parses it per run; measure repeated prose share and bound the payload
    winner: A1
    ship: PUSHED b21ec25
  iter-302
    lenses: simplification-and-deletion
    - Candidate A1 -- `scan --json` publishes the identity of the register it applied, and `--baseline` (shipped 300) refuses a baseline built from a DIFFERENT register the way it already refuses a different target
    - Candidate A2 -- `radar taxonomy --json`, wired to the one out-of-process consumer that hand-copies the vocabularies today: the research pass's `research/CANDIDATE_CONTRACT.md`
    - Candidate A3 -- `radar scan --sarif`: the five verdicts on the exchange format a CI gate's existing consumers already read
    - Candidate B1 -- `cli.py` still spells one parser class two ways (`PublishedErrorParser` / `_PublishedErrorParser`); retire the alias
    - Candidate B2 -- the suite still special-cases the `(no match)` diagnostic that iteration 265 moved OUT of `scan --json`'s `locations`; delete the workaround and assert purity directly
    - Candidate B3 -- `checks.py` runs two literal provers per pattern (`required_literals` and `required_literal_sets`, plus iteration 298's private unfolded DNF) although production reads only the DNF result; collapse to one prover and keep the cross-check as a test
    winner: A2
    ship: PUSHED 8308ab4
  iter-301
    lenses: hardening/DX -- iteration 301
    - Candidate A1 -- harden the one-iteration-old `scan --baseline`: a baseline built from a DIFFERENT target or register must be refused, not silently compared
    - Candidate A2 -- `radar <verb> <dir-with-no-register>` still answers with a pydantic schema dump (iteration 300 B3 says the log's "shipped in 296" is false); make `_resolve` refuse with `no register at <path>`
    - Candidate A3 -- a downstream consumer closing the pipe (`radar report . | head -1`) or a hash-seed change must not break the error contract or byte-stability
    - Candidate B1 -- `scan --prd` still hands the build loop a PRD with 0 of the 20 `path:line` locators the same scan found; the 295 deferral reason ("byte-compared against `prd --gap`") is narrower than recorded, so the re-baseline is 2 files, not 10
    - Candidate B2 -- two machine payloads still do not echo the argument that shaped them: `list --json --layer L` (roadmap row 81, open since iteration 84) and `prd --floor N` (shipped 294 with no echo)
    - Candidate B3 -- `radar taxonomy` is the only verb with no `--json`: the closed vocabularies every consumer must validate against (`layer`, `gap_type`, `status`, the evidence ladder) exist as a markdown document and four Python functions, and nothing outside this process can read them without scraping
    winner: B1
    ship: PUSHED 5e016da
  iter-300
    lenses: new-capability, hardening/DX -- iteration 300
    - Candidate A1 -- re-land `radar scan --baseline <prior scan.json>`, with the six old-cell pins named as engineering step ONE
    - Candidate A2 -- `radar scan --answers <answers.json>`: a MANUAL finding is resolved by a target-side CITATION the tool verifies byte-for-byte, never by a bare claim
    - Candidate A3 -- `radar list --status S`: the one record axis the contract says "the consumer selects on" and the gate keys a verdict on, with no listing
    - Candidate B1 -- one suite-owned oracle for the stable-surface cells, so a contract-cell change is ONE pin edit, not six files found by the gate
    - Candidate B2 -- a line break inside `title` passes `radar validate` and splits `list` (README promises "one line per record" twice), `show`'s H1 and `report`'s ranked table row
    - Candidate B3 -- `radar <verb> <dir-with-no-register>` still answers with a 12-item pydantic schema dump; make `_resolve` say `no register at <path>` (the log records this as SHIPPED in 296; it is not)
    winner: A1
    ship: PUSHED 989336e
  iter-299
    lenses: narrative-and-docs, new-capability
    - Candidate A1 -- README.md:74 and CONSUMER_CONTRACT.md:463 both make a quantitative claim about the self-scan's verdict split, both claims are FALSE at HEAD, and each document says two screens earlier that it never restates such a figure
    - Candidate A2 -- five of the nine `tools/*.py` brakes that enforce the quality bar are named in no hand-maintained document, and four of the nine refuse `--help`, so the enforcement of "offline", "public repo" and "byte-identical REGISTER.md" is undiscoverable from anything a reader is told to read
    - Candidate A3 -- the confidence floor is `2`, every surface publishes the number, and no document or comment anywhere says WHY 2 -- a decision the ladder makes derivable is left as an unexplained constant
    - Candidate B1 -- `radar scan --baseline <prior scan.json>`: the target-side non-regression half of the gate, so a target with a pre-existing PRESENT backlog can fail on NEW gaps instead of never going green
    - Candidate B2 -- `Gap.resolution`: a terminal status still closes a gap with a one-word edit and zero evidence; re-land iteration 263 with the fixture re-baseline as engineering step ONE, because the log's "shipped" is false
    - Candidate B3 -- roadmap row 119: give the 213 lookalike pairs already IN the register a surface, because the duplicate detector the vision names as in-scope only ever runs on a candidate at the door and never on the ranking a builder reads
    winner: B1
    ship: REVERTED
  iter-298
    lenses: performance-and-throughput, narrative-and-docs
    - Candidate A1 -- the `(?i)` literal prefilter proves only the `i`/`s`-free FRAGMENT of every literal (`vector_store` -> `tore`, `thread_id` -> `d`), and 95% of the self-scan's regex time is zero-hit passes it admitted; prove the whole run for ASCII texts
    - Candidate A2 -- `pathlib.relative_to` is still 0.88 s of the 10.3 s scan (50,091 calls for ~295 distinct answers); roadmap row 122 re-priced at HEAD after iteration 249's revert
    - Candidate A3 -- the suite still spawns the 10 s live self-scan from 26 call sites in 9 files; iteration 297 memoized ONE file, the other 8 pay full price
    - Candidate B1 -- `docs/CONSUMER_CONTRACT.md` restates a self-scan count (62 of 119, 2.7x) that the same document, 440 lines earlier, says it never restates; live is 61 of 119 and 2.5x -- replace the figure with the derived claim and add the lint the contract already promises
    - Candidate B2 -- README.md:74 says `MANUAL` is "usually the majority verdict"; on the only target the repo measures offline it is third of five (29/119) and NOT_APPLICABLE is the plurality (61/119), which is what the contract already says -- reconcile the two documents and pin the one claim a test can hold
    - Candidate B3 -- the `roadmap-index` WARN prescribes a remedy the numbers do not support: archiving the whole done ledger (141,214 chars) leaves PRODUCT.md at 221,112 chars, 4.1x the 54,000 wall, and the wall "the quality suite enforces" exists nowhere in `tests/` or `tools/` -- write the arithmetic down where the next PM will read it before acting on the WARN, and give the roadmap the size figure its brake actually measures
    winner: A1
    ship: PUSHED 95a0a55
  iter-297
    lenses: simplification-and-deletion, performance-and-throughput
    - Candidate A1 -- Collapse near-duplicate render paths (report vs brief) into one shared table renderer
    - Candidate A2 -- Retire a superseded flag or tool brake that a later verb made redundant
    - Candidate A3 -- Replace a special case with the general rule in the confidence-ladder derivation
    - Candidate B1 -- `radar scan` critical path re-reads and re-decodes the same target files once per check; measure reads-per-scan with `tools/scan_cost.py` and cache decoded text per scan
    - Candidate B2 -- the quality suite is the loop's most-paid-for unit of work (6543 tests, ~172-180 s per full run at the gate, three to four runs per iteration); measure how many tests spawn a `radar` subprocess and how much wall-clock that costs
    - Candidate B3 -- `scan --json` on the self-scan is 143,602 B and the gate re-emits and re-parses it per run; measure what share is repeated prose (`location_notes` diagnostics, `evidence` text) and target a bounded payload
    winner: B2
    ship: PUSHED c22994d
  iter-296
    lenses: simplification-and-deletion
    - Candidate A1 -- the first command a new user types, `radar scan .` from inside their own project, answers with a 1,153 B pydantic dump about `package.json`; make `_resolve` refuse "no register at <path>" instead
    - Candidate A2 -- `show`, `prd --gap`, `scan --gap` refuse `9`, `GAP-9` and `gap-009` with `no such gap`, although `GAP_ID_RE` makes the canonical spelling unambiguous; canonicalize the id before lookup
    - Candidate A3 -- neither scan document names the register it applied: `Register records applied: 120` / `"records_applied": 120` is the whole provenance, so two gate artifacts built from different registers look comparable; publish the register's identity
    - Candidate B1 -- `cli.py` carries two names for one parser class (`PublishedErrorParser` at line 370 and `_PublishedErrorParser` at 420); retire the alias so the class has one spelling
    - Candidate B2 -- the suite still special-cases the `(no match)` diagnostic that iteration 265 moved OUT of `scan --json`'s `locations` (`test_iter81_behavior.py:471 _DIAGNOSTIC_PREFIX`); delete the workaround and assert purity directly
    - Candidate B3 -- `checks.py` runs two literal provers on every pattern (`required_literals` and `required_literal_sets`) although production reads only the DNF result; collapse to one and keep the cross-check as a test
    winner: A1
    ship: PUSHED 34db28f
  iter-295
    lenses: hardening/DX, integration-and-adoption
    - Candidate A1 -- every long flag on every verb (and 5 tools scripts) answers to any unambiguous PREFIX, an unpublished alias surface that the next flag added silently rebinds; set `allow_abbrev=False` once, in `PublishedErrorParser.__init__`
    - Candidate A2 -- a newline inside a record's single-line fields passes `radar validate` (and therefore every verb, since all load through `Gap.model_validate`), then `radar list` prints TWO lines for ONE record (README promises "one line per record" twice), `report`'s ranked table row is split, and `show`'s H1 is split; add a schema-level single-line rule for the fields rendered in a heading or table cell
    - Candidate A3 -- 20 test call sites in 8 files scan the LIVE working tree (`"scan", "."`), and 12 of them compare two arms enumerated at different moments, so a `git add` mid-run flips them red (iter 294 gate: 3 red against a tree two stages had measured green); snapshot the target once per module so both arms scan a tree that cannot move
    - Candidate B1 -- `scan --prd` hands the build loop a PRD with 0 of the 20 `path:line` locators the same scan just found for that gap; carry the finding's `locations` into `sourceGap`
    - Candidate B2 -- two machine payloads do not echo the argument that shaped them: `list --json --layer L` (row 81, open since iteration 84) and, since last iteration, `prd --floor N`; publish both
    - Candidate B3 -- the installed `radar` still cannot scan anything: the wheel packages `src/agent_gap_radar` only, the 120 records live outside it, and the default `--gaps .` points at the CONSUMER's tree; bundle the register so `radar scan <target>` works from a bare install
    winner: A1
    ship: unknown
  iter-294
    lenses: new-capability -- iteration 294, hardening/DX
    - Candidate A1 -- `radar scan --baseline <prior scan.json>`: the target-side non-regression half of the gate, so a target with a pre-existing PRESENT backlog can fail on NEW findings instead of never going green
    - Candidate A2 -- `radar report --layer L`: the whole register document scoped to the one layer a builder owns, reusing the closed-vocabulary refusal `list --layer` already has
    - Candidate A3 -- `radar prd --floor N` (roadmap row 133, open): the one floor-applying verb whose floor a consumer can neither set nor read
    - Candidate B1 -- Execute the done-ledger archive split iter 261 enabled, and commit a size brake so PRODUCT.md cannot regrow past the wall
    - Candidate B2 -- Every tools/*.py brake gets a suite-owned runner test, because a brake nothing runs is not enforced
    - Candidate B3 -- Make `uv run pytest -q` print its summary line again (addopts already carries -q, so a second -q silences the count)
    winner: A3
    ship: PUSHED 3eea489
  iter-293
    lenses: narrative-and-docs -- iteration 293, new-capability
    - Candidate A1 -- the roadmap is 360,169 chars against the 54,000-char wall its own brake publishes, the archive door that iteration 261 shipped to fix that has NO archive file behind it (zero `*_ARCHIVE.md` tracked), and the brake still says `0 violation(s)`
    - Candidate A2 -- README.md is the only user-facing document and its hard figures (record count, check count, verb table, exit codes) are asserted by hand; measure each against the tree and pin the ones that drift
    - Candidate A3 -- `docs/CONSUMER_CONTRACT.md` publishes a stable-key table for `scan --json`; iteration 265 added `location_notes` and the contract mentions it 3 times, but no test asserts the table is set-equal to the payload the way the Defaults table (iter 256) is pinned to the parser
    - Candidate B1 -- `radar scan --prd` emits a PRD byte-identical to `radar prd --gap <ID>`: 4,230 B, 0 target locators, while the same scan holds 20 `path:line` hits for that gap
    - Candidate B2 -- a terminal status is still a one-word edit: `Gap.resolution` (iteration 263's approved design) is NOT in the tree, although DIRECTIONS.md records iteration 264 as its re-land
    - Candidate B3 -- `radar prd` is the one floor-applying verb whose floor a consumer can neither set nor read: `Error: no gap clears the confidence floor` (rc 2) names no number, and `--floor` is `unrecognized arguments` (row 133, open, never slated)
    winner: A1
    ship: REVERTED
  iter-265
    lenses: hardening/DX, integration-and-adoption
    - Candidate A1 -- `radar scan` trusts `git ls-files` as a list of readable files: an index entry whose worktree file is deleted, a submodule gitlink, or a non-UTF-8 blob may crash a verb with a traceback and exit 1 instead of an `Error: ` line and exit 2
    - Candidate A2 -- byte-stable output is asserted by the suite under ONE hash seed: any renderer that iterates a `set`/`dict` built from unsorted input is nondeterministic under `PYTHONHASHSEED`, and no test varies it
    - Candidate A3 -- `radar report . | head -1` (a downstream consumer closing the pipe) ends in a `BrokenPipeError` traceback on stderr, breaching the error contract's "stderr carries `Error: `, exit 2" on the most common shell composition
    - Candidate B1 -- `scan --json`'s `locations` array is the one field a gate annotates FILES from, and on the self-scan all 5 PRESENT findings end that array with a string that is not a locator: 13 of 210 elements are prose in two dialects, one of which publishes the check's regex source
    - Candidate B2 -- `radar scan --sarif`: the five verdicts the README refuses to collapse map one-to-one onto SARIF 2.1.0's five `result.kind` values, and the consumers that read SARIF (GitHub code scanning, the VS Code SARIF viewer, reviewdog) are the ones a CI gate already has
    - Candidate B3 -- the installed `radar` cannot scan anything: the built wheel is 16 files and 0 gap records, so every README recipe (`--gaps gaps`) presumes a second checkout of this repository, and the default `--gaps .` points at the CONSUMER's tree
    winner: B1
    ship: PUSHED 946ee04
  iter-264
    lenses: new-capability, hardening/DX
    - A1 -- re-land iteration 263: `Gap.resolution`, the closing citation a terminal status must carry, with the five-module re-baseline named as the FIRST engineering step
    - A2 -- `radar scan --prd` hands the build loop a PRD that names none of the target locators the scan just found
    - A3 -- the ingest door refuses an evidence-strengthening submission as a duplicate, so the vision's named in-scope activity has no door
    empty: scout b -- file present, 0 candidate headings
    winner: A1
    ship: PUSHED a4193db
  iter-263
    lenses: new-capability
    - Candidate A1 -- placeholder, being measured
    - Candidate A2 -- placeholder, being measured
    - Candidate A3 -- placeholder, being measured
    - Candidate B1 -- closing a gap is a one-word edit: `status: addressed` passes every door with no closing citation, and the schema REFUSES the evidence a curator would attach
    - Candidate B2 -- roadmap row 119, with row 86's number computed for the first time: 0 committed record pairs are behavioural twins, 76 are one-way stand-ins, and 6 of the 7 strongest lexical lookalikes are among the 76
    - Candidate B3 -- the vision names "strengthening the evidence on existing records" as in-scope, and the only gated door REJECTS a strengthening submission as a duplicate
    stubs: 3 of 6 candidate line(s) are write-early placeholders, not measured candidates
    winner: B1
    ship: REVERTED
  iter-262
    lenses: performance-and-throughput
    - Candidate A1 -- placeholder, being measured
    - Candidate A2 -- placeholder, being measured
    - Candidate A3 -- placeholder, being measured
    - Candidate B1 -- placeholder, being measured
    - Candidate B2 -- placeholder, being measured
    - Candidate B3 -- placeholder, being measured
    stubs: 6 of 6 candidate line(s) are write-early placeholders, not measured candidates
    winner: B3
    ship: REVERTED
  iter-261
    lenses: unknown
    - Candidate A1 -- placeholder, being measured
    - Candidate A2 -- placeholder, being measured
    - Candidate A3 -- placeholder, being measured
    - Candidate B1 -- placeholder, being measured
    - Candidate B2 -- placeholder, being measured
    - Candidate B3 -- placeholder, being measured
    stubs: 6 of 6 candidate line(s) are write-early placeholders, not measured candidates
    winner: unparsed (pm.md present)
    ship: PUSHED ea5812b
  iter-260
    lenses: integration-and-adoption, simplification-and-deletion
    - Candidate A1 -- all seven register doors diagnose a NON-register directory as a corrupt register: `package.json: 13 schema error(s)`, 764 B, identical on every verb
    - Candidate A2 -- the flagship ranked report is 39,022 B that exist nowhere in the repo, so the register cannot be READ as a register on GitHub
    - Candidate A3 -- `diff --exit-code` is half of the published gate rule, and the two documents a consumer reads publish NO way to obtain the OLD register state
    - Candidate B1 -- placeholder, being measured
    - Candidate B2 -- placeholder, being measured
    - Candidate B3 -- placeholder, being measured
    stubs: 3 of 6 candidate line(s) are write-early placeholders, not measured candidates
    winner: A2
    ship: PUSHED fd89d19
  iter-259
    lenses: hardening/DX, integration-and-adoption
    - Candidate A1 -- the offline door covers 19 of 154 tracked Python files, and the half it skips is the half the quality bar names: `tests/`
    - Candidate A2 -- `radar show` breaches both halves of the error contract on a machine whose stdout is not UTF-8, over a perfectly legal record
    - Candidate A3 -- an empty-by-construction search domain yields `ABSENT`, the one verdict `checks.py` says may never be asserted without looking
    - Candidate B1 -- `radar validate --json`: the one door every contributor and CI runs answers four problems in ONE 819-byte prose line, and a naive split of it yields FIVE fragments for FOUR errors
    - Candidate B2 -- `list --json` publishes the ONE narrowing argument that is free and not the one that changes the domain, and the sibling verb on the same CLI already publishes its own
    - Candidate B3 -- bare `radar` exits 0 with 923 bytes of usage on stdout, which this product's own exit-code table defines as "the verb produced its document"
    winner: A2
    ship: PUSHED 8103588
  iter-258
    lenses: new-capability, hardening/DX
    - Candidate A1 -- the register's 114 two-sided fixtures are never executed against their own rules, and iteration 257 just published their bytes to the build loop
    - Candidate A2 -- re-land `scan --answers`: iteration 251's WINNER was reverted on a tester sentinel, not on merit, and MANUAL findings still have nowhere to answer
    - Candidate A3 -- the retraction counterfactual is computed per citation and no surface answers it for a SHARED source
    - Candidate B1 -- `radar validate` blesses a record no renderer can print: one `\ud800` escape in a quote passes all four gates and `radar show` dies with a 12-line traceback, exit 1
    - Candidate B2 -- `--floor 6` turns `scan --exit-code` from 1 into 0 over identical findings: the knob iteration 255 shipped to decide a CI verdict accepts any integer
    - Candidate B3 -- the tool declares its input encoding at every read and leaves its OUTPUT encoding ambient, so byte-stable output is byte-stable only on a UTF-8 machine
    winner: B1
    ship: PUSHED 4735c85
  iter-257
    lenses: narrative-and-docs -- iteration 257, new-capability
    - Candidate A1 -- the rule that decides `ABSENT` is published in three documents as "test files", and its real 4-branch vocabulary silently turns a mitigated target into `PRESENT`
    - Candidate A2 -- roadmap row 50, OPEN: the research contract is the ingest door's only instruction sheet, and the flag that makes the door WRITE appears in zero tracked documents
    - Candidate A3 -- `--floor` occurs zero times in README.md, the only user-facing document, and since iteration 255 it is the argument that decides the CI verdict README teaches
    - Candidate B1 -- roadmap row 54, OPEN: the bridge artifact hands the build loop a GLOB into another repo instead of the 364 sample files the register already holds inline
    - Candidate B2 -- confidence is blind to DATE by construction, so 49 of 120 records rest on nothing newer than six months and the register cannot name one of them
    - Candidate B3 -- the register's primary key is now load-bearing on four verbs, and nothing maps a word a user has to a `GAP-NNN`
    winner: B1
    ship: PUSHED 66965b7
  iter-256
    lenses: performance-and-throughput, narrative-and-docs
    - Candidate A1 -- 36 of 282 content evaluations enter the scan with NO literal prefilter, and the census counts them without attributing one file to them
    - Candidate A2 -- roadmap row 122 is still OPEN, its winning iteration was REVERTED, and the term it names is now the LARGER one
    - Candidate A3 -- every document verb pays one 6-module import block, and the ONE verb whose document is stdlib-only pays the whole pydantic graph for a 6-line join
    - Candidate B1 -- 4 of the 8 tracked `tools/` scripts are named in ZERO hand-maintained document, including both doors that enforce a clause of the quality bar
    - Candidate B2 -- roadmap row 52, OPEN: the contract's stable-surface table publishes NONE of the CLI's defaults, and the one that now decides a CI verdict is published in no document at all
    - Candidate B3 -- rows 64 and 70, OPEN: the roadmap that steers this loop is 6.28x its budget, and all three size figures those rows publish are stale by 2.3x to 5.5x
    winner: B2
    ship: PUSHED 38628c4
  iter-255
    lenses: simplification-and-deletion (iteration 255), performance-and-throughput (iteration 255)
    - Candidate A1 -- placeholder, being measured
    - Candidate A2 -- placeholder, being measured
    - Candidate A3 -- placeholder, being measured
    - Candidate B1 -- the suite pays the same live whole-repo `radar scan` dozens of times
    - Candidate B2 -- one module's serialized module-scoped fixtures are the suite's critical path
    - Candidate B3 -- the per-scan cost, re-priced: what a scan pays for the register's own corpus
    stubs: 3 of 6 candidate line(s) are write-early placeholders, not measured candidates
    winner: A1
    ship: PUSHED de51ce8
  iter-254
    lenses: integration-and-adoption, simplification-and-deletion
    - Candidate A1 -- `radar diff` returns exit 0 over a register that LOST a record and DOWNGRADED another, so the non-regression half of the contract's own gate rule has a payload and no verdict
    - Candidate A2 -- iteration 252's `NOT_APPLICABLE` witness is a rendered rule expression inside a prose string, so the 51% of findings a gate must skip still cannot be attributed to a rule by machine
    - Candidate A3 -- the confidence floor is settable exactly where it only changes DISPLAY, and hardcoded on both verbs where it decides whether a gate goes RED or what gets BUILT
    - Candidate B1 -- HEAD shipped ONE reachable no-network vocabulary and left all FIVE hand-copied ones live, and the widest survivor still reports CLEAN on all 7 imports the new door catches
    - Candidate B2 -- the public-repo bar is enforced by SIX disagreeing hand-assembled needle vocabularies over 1 file each, beside one committed 4-rule tool over 279 -- and three needle classes exist ONLY in the copies
    - Candidate B3 -- the product's ONLY duplicated region is the twin literal provers' shared decomposition, and the docstring that depends on their being identical is the only thing enforcing it
    winner: A1
    ship: PUSHED ad647a5
  iter-253
    lenses: hardening/DX, integration-and-adoption
    - Candidate A1 -- the src-wide no-network ban cannot see `http.*`: its `http.client` entry is unreachable by construction, and the only check that CAN see it covers 1 of 11 files at import time
    - Candidate A2 -- `filterwarnings = ["error"]` is the suite's loudest brake and it is silent for all 103 out-of-process CLI runs
    - Candidate A3 -- the configured `-n auto --dist worksteal` costs a flat ~13.5s on every narrow selection: 13.908s vs 0.419s on a 12-test file, 33x
    - Candidate B1 -- `list --json` names the strongest evidence CLASS and no way to reach the citation, so the declared consumer's own block spec cannot be built on it
    - Candidate B2 -- the record file surface is the contract's blessed read path and has no machine schema: `model_json_schema` occurs ZERO times in this repo
    winner: A1
    ship: PUSHED 83d19fc
  iter-252
    lenses: new-capability, hardening/DX
    - Candidate A1 -- 52.1% of every scan's findings claim safety with ZERO locators and one identical eight-word reason: `NOT_APPLICABLE` has no witness
    - Candidate A2 -- the register ships 207,075 B of its own two-sided proof corpus and no verb can execute it: `radar selftest`
    - Candidate A3 -- 97.5% of the register sits in a priority tie, the largest tie is 42 records deep, and no machine surface publishes the three numbers that produced the tie
    - Candidate B1 -- the ingest door's malformed-file behaviour is unmeasured: BOM, invalid UTF-8, 0-byte and CRLF records
    - Candidate B2 -- 30 `pytest.skip` sites in 19 test files: a brake that stands down is invisible in the configured `-q` run
    - Candidate B3 -- the falsifiability harness still plants 1 of 20 defects in `src/`, and 0 in the modules holding the invariant
    winner: A1
    ship: PUSHED 60db604
  iter-251
    lenses: narrative-and-docs, new-capability
    - Candidate A1 -- the prd `check` object emits five keys and the contract that exists to be the machine consumer's complete key list names four of them ZERO times
    - Candidate A2 -- the contract publishes ONE of the scan's three domain-narrowing caps, under the one verdict that claims safety, and the other two appear in zero tracked documents
    - Candidate A3 -- the README's "ported verbatim" claim about `tools/check_locators.py` went stale on the very commit that byte-pinned the sentence
    - B1 -- 24% of every scan's findings are outside the gate's domain BY CONSTRUCTION, and the target has nowhere to answer them: `radar scan --answers <file>`
    - B2 -- `scan --exit-code` is all-or-nothing, so a target with a real backlog can never adopt it: `radar scan --baseline <file>`
    - B3 -- the 213 lookalike pairs already IN the register still have no reader: the detector runs only at the ingest door (roadmap row 119, OPEN)
    winner: B1
    ship: REVERTED
  iter-250
    lenses: performance-and-throughput, narrative-and-docs
    - Candidate A1 -- 75.7% of every live scan matches the register's own tests/, a corpus growing 22.7% per 8 iterations
    - Candidate A2 -- 278 leaf evaluations for 221 distinct patterns: the repeats are re-searched at full price
    - Candidate A3 -- the per-scan cost is flat, so the remaining lever is the corpus, not the pattern
    - Candidate B1 -- HEAD's own commit rewrote `tools/check_locators.py`, and two tests now guard a README claim whose stated premise that commit destroyed
    - Candidate B2 -- the ingest door prints a line kind its governing contract does not know exists, and the contract's claims about its output are stated as exhaustive
    - Candidate B3 -- the repo's two loop-generated narrative artifacts disagree about what iteration 245 shipped, and nothing compares them
    winner: A2
    ship: unknown
  iter-249
    lenses: simplification-and-deletion, performance-and-throughput (iteration 249)
    - Candidate A1 -- delete the minority `Error: ` dialect: 7 sites, all in the 3 tools that already import `cli`, each one 2 lines that become 1
    - Candidate A2 -- `render.py` exports 6 constants that nothing outside the file names, and the same file already spells the private form for the same kind of sentence
    - Candidate A3 -- the strict record parser iteration 246 published has ZERO callers outside its own file, three iterations later
    - Candidate B1 -- roadmap row 122, priced at last: `pathlib.relative_to` alone is 0.768 s of the 8.51 s scan, 46,489 calls for 276 distinct answers
    - Candidate B2 -- the literal prefilter asks the same (path, literal) membership question many times per scan: 152,789 generator frames, 1.156 s
    - Candidate B3 -- the regex phase is invisible to the profiler and is the whole remaining wall: `evaluate`'s own frame holds 6.994 s of 8.51 s
    winner: B1
    ship: REVERTED
  iter-248
    lenses: integration-and-adoption, simplification-and-deletion
    - Candidate A1 -- `radar validate --json`: the door every contributor and CI runs answers 4 problems with ONE 680-byte prose line whose two separators are outnumbered by the same characters inside its own payload
    - Candidate A2 -- no machine payload names its producer: 0 of 4 JSON surfaces carry a tool or register version, so a consumer that pins keys cannot attribute a change to a release
    - Candidate A3 -- the bridge artifact has no stand-in consumer in this repo: `prd_status` appears in zero tracked files, so `prd.json` is only ever checked by its own emitter
    - Candidate B1 -- roadmap row 129, OPEN: six hand-rolled `json.loads` at the ingest doors, and the strict reader they should call has been published and unused for two iterations
    - Candidate B2 -- delete the LAST hand-spelled locator rule: `tools/check_locators.py:92` still asks `url.startswith("http")` while every other consumer imports `models.is_resolvable_locator`
    - Candidate B3 -- collapse the twin literal provers: production reads only the DNF walk, and the older public walk now runs on every pattern purely to check it
    winner: B2
    ship: PUSHED 2987dea
  iter-247
    lenses: hardening/DX, integration-and-adoption
    - Candidate A1 -- roadmap row 129, OPEN: iteration 246 shut the forged-ladder door at `radar validate` and left it open at the two evidence gates the README names by path
    - Candidate A2 -- the same two gates CRASH where the product REFUSES: `KeyError: 'locator'`, exit 1, 10 stderr lines, over bytes `radar validate` rejects in one clean sentence
    - Candidate A3 -- nothing binds a record's filename to its `id`, and three surfaces already treat the filename AS the id
    - Candidate B1 -- placeholder, being measured
    - Candidate B2 -- placeholder, being measured
    - Candidate B3 -- placeholder, being measured
    stubs: 3 of 6 candidate line(s) are write-early placeholders, not measured candidates
    winner: A1
    ship: unknown
  iter-246
    lenses: new-capability, hardening/DX
    - Candidate A1 -- the scan asks 29 distinct questions per run and there is nowhere to put the answer
    - Candidate A2 -- the scan publishes locators with no quoted line, in a product whose own rule is that a locator without a verbatim quote is not evidence
    - Candidate A3 -- the register's only cross-layer axis is an ungoverned 275-value vocabulary, and 175 of those values are invisible by design
    - Candidate B1 -- a duplicate JSON key silently rewrites a record's evidence ladder, and both doors call the register clean
    - Candidate B2 -- the harness that proves this suite can fail mutates `src/` exactly once, and never the three modules holding the invariant
    - Candidate B3 -- the register's refusal joins files with a separator its own comment says appears inside the messages
    winner: B1
    ship: PUSHED d0fd819
  iter-245
    lenses: narrative-and-docs, new-capability -- iteration 245
    - Candidate A1 -- the one generated artifact with no content check publishes "not yet decided" about the commit that contains it, in 95 of 95 commits
    - Candidate B1 -- the roadmap states its OWN size three times, at three mutually inconsistent stale values, in rows still marked open
    - Candidate C1 -- the repo's only field evidence contradicts itself twenty lines later, and no test reads it
    - Candidate D1 -- `radar validate --json`: the door every contributor and CI runs answers with ONE prose string, and the register's own most common enum error contains that string's separator
    - Candidate D2 -- `radar show --json`: the deep per-record view a builder is told to consult is human-only, and the derivation that answers "what if this source is wrong" has exactly one caller in the tree
    - Candidate D3 -- there is no way INTO the register except by knowing a `GAP-NNN` id: `radar find <text>`
    winner: A1
    ship: PUSHED 927dc38
  iter-244
    lenses: performance-and-throughput, narrative-and-docs
    - Candidate A1 -- the register pays a 3.13x IGNORECASE tax on 160 patterns that provably do not need it, and the folded text is already computed
    - Candidate A2 -- 68% of the scan's regex passes are provably wasted, and the prefilter that exists lets them through
    - Candidate A3 -- roadmap row 122, priced at last: the enumeration's fixed cost is 0.44 s, about 3.6% of a scan
    - Candidate B1 -- the loop's own published notes say iteration 219 was REVERTED, and its 967 lines are live at HEAD
    - Candidate B2 -- the consumer contract's only field measurement is 13x stale, and README publishes the doctrine it breaks
    - Candidate B3 -- the ingest door grew a register-consulting advisory in iteration 216 and the contract that governs the door never mentions it
    winner: A1
    ship: REVERTED
  iter-243
    lenses: simplification-and-deletion, performance-and-throughput -- iteration 243
    - Candidate A1 -- placeholder, being measured
    - Candidate A2 -- placeholder, being measured
    - Candidate A3 -- placeholder, being measured
    - Candidate B1 -- the ~25 live-scan tests sweep a corpus that is 58.3% their own source, so the suite's cost is quadratic in iteration count; freeze the corpus the way iteration 220 already did
    - Candidate B2 -- row 118 re-measured at HEAD: the patterns that prefilter on NOTHING grew from 23 of 182 to 36 of 278, and the product's own committed instrument prints the number
    - Candidate B3 -- the CPU grew 38.3% while the wall grew 10.0%, and nothing has asked whether `--dist worksteal` re-pays expensive module-scoped fixtures once per worker
    stubs: 3 of 6 candidate line(s) are write-early placeholders, not measured candidates
    winner: B3
    ship: REVERTED
  iter-242
    lenses: integration-and-adoption, simplification-and-deletion
    - Candidate A1 -- the door every contributor and CI runs names ONE of N schema problems and never the field, while the ingest gate on the same models publishes all of them
    - Candidate A2 -- `radar report` derives five register-health censuses and publishes none of them to a machine: there is no `report --json`
    - Candidate A3 -- the no-install on-ramp the contract prescribes has no runnable artifact: nothing carries a reader from `gaps/*.json` to a ranking
    - Candidate B1 -- finish iteration 218's job: 18 public names in `src/` that nothing outside their own module names, and the brake iteration 218 shipped is blind to 7 of them because it only looks at callables
    - Candidate B2 -- two scan-scoped cache scopes, entered on ONE line in production, kept apart for a reason only tests exercise
    - Candidate B3 -- the roadmap every stage reads is 302,742 B, and 83.9% of it is the history of work already shipped
    winner: A1
    ship: PUSHED 4f66cc6
  iter-221
    lenses: new-capability
    - Candidate A1 -- placeholder, being measured
    - Candidate A2 -- placeholder, being measured
    - Candidate A3 -- placeholder, being measured
    - Candidate B1 -- the PRD tells a loop how to REPRODUCE the gap and never how to prove it CLOSED: `mitigated_when` exists on 114 of 120 records and `prd.py` reads it zero times
    - Candidate B2 -- the 213 lookalike pairs already IN the register have no reader: the detector runs only at the door, and the record `radar prd` builds from has three partners nobody can see
    - Candidate B3 -- the register ships 181 KB of its own two-sided proof corpus as DATA, and no verb can run it: a pulled register is schema-checkable and never behaviour-checkable
    stubs: 3 of 6 candidate line(s) are write-early placeholders, not measured candidates
    winner: B1
    ship: PUSHED 4284f49
  iter-220
    lenses: performance-and-throughput, narrative-and-docs (iteration 220)
    - Candidate A1 -- being measured
    - Candidate A2 -- being measured
    - Candidate A3 -- being measured
    - Candidate B1 -- placeholder, being measured
    - Candidate B2 -- placeholder, being measured
    - Candidate B3 -- placeholder, being measured
    stubs: 6 of 6 candidate line(s) are write-early placeholders, not measured candidates
    winner: unparsed (pm.md present)
    ship: PUSHED 7a32d85
  iter-219
    lenses: simplification-and-deletion -- iteration 219, performance-and-throughput -- iteration 219
    - Candidate A1 -- retire the `not` rule kind: 12 of its 13 sites are a hand-spelled `content_absent` that throws away the scope note
    - Candidate A2 -- placeholder, being measured
    - Candidate A3 -- placeholder, being measured
    - Candidate B1 -- one operation is the whole cost of this product: a live `radar scan` is 11.60 s while every other verb is under 0.03 s, and the suite pays it dozens of times
    - Candidate B2 -- the committed cost instrument prices ONE scan in counts, and nothing counts how many scans the suite runs, so row 92's "nothing has measured WHERE it goes" survives a suite-scheduling iteration
    - Candidate B3 -- the file-domain cache is keyed on the whole glob SET, so one scan re-matches `**/*.py` against every tracked path 88 times: 0.910 s, 7.3 % of the operation that dominates this product
    stubs: 2 of 6 candidate line(s) are write-early placeholders, not measured candidates
    winner: B3
    ship: REVERTED
  iter-218
    lenses: integration-and-adoption, simplification-and-deletion
    - Candidate A2 -- the wheel ships the tool WITHOUT the register, so the only supported on-ramp is a clone
    - Candidate A3 -- the register-path DEFAULT is `.`, so a register-less directory answers as a clean register
    - Candidate A1 -- the only process that writes the register never hands `radar diff` the two states it needs
    - Candidate B1 -- two DNF literal provers walk every pattern twice, and the divergence branch they exist for fires on ZERO of the register's 506 patterns
    - Candidate B2 -- the roadmap every stage reads is 288,037 B, and 94 shipped rows own most of it
    - Candidate B3 -- two public census families in `scoring.py`, 128 lines and 8 exported names, that no test, tool or doc ever calls
    winner: B3
    ship: PUSHED 0356b8b
  iter-217
    lenses: hardening/DX, integration-and-adoption -- iteration 217
    - Candidate A1 -- an UNREADABLE register loads as an EMPTY register, so four verbs publish a zero-record document at exit 0 and three refuse for the wrong reason
    - Candidate A2 -- one byte of file size flips the only verdict that claims safety: 524,288 B says MANUAL, 524,289 B says "mitigation positively identified" (roadmap row 114)
    - Candidate A3 -- the harness that proves this suite can fail plants 19 of its 20 defects in `tools/`, and none at all in the module that derives the confidence `VISION.md` protects (roadmap row 87)
    - Candidate B1 -- the byte-stable renderer has no committed consumer: 39,022 B of ranked register, and a PUBLIC repo where the ranking is unreadable without `uv sync`
    - Candidate B2 -- `radar diff` has no consumer anywhere in the tree, and the only way to run it is to hand-materialise two register directories
    - Candidate B3 -- the "Part of a pipeline" join is published on the front door and reachable from no surface and no record
    winner: A1
    ship: PUSHED 31e5864
  iter-216
    lenses: new-capability, hardening/DX -- iteration 216
    - Candidate A1 -- the register's own duplicate detector has never been run over the register: 93 of 120 records have a lookalike above the product's own threshold, and no verb reaches it
    - Candidate A2 -- 58% of a scan's verdicts are one byte-identical sentence, and the machine surface cannot say what the check looked for: the `--json`-only slice
    - Candidate A3 -- a closed gap ranks #1 in the report and looks identical to open work on `radar list`, while `radar prd` refuses to build it and cites nothing
    - Candidate B1 -- placeholder, see refinement
    - Candidate B2 -- placeholder, see refinement
    - Candidate B3 -- placeholder, see refinement
    winner: A1
    ship: PUSHED e718714
  iter-215
    lenses: new-capability
    - Candidate B1 -- the majority verdict of a scan is invisible in the human brief and unfalsifiable in the machine one: 69 findings, one identical reason, no rule, no domain
    - Candidate B2 -- the confidence axis has saturated at 118 of 120 records, and the one number that still separates them is computed, published per-record only, and aggregated nowhere
    - Candidate B3 -- both coverage censuses now read "complete" while 38 of the 88 taxonomy cells have never held a record
    empty: scout a -- file present, 0 candidate headings
    winner: B1
    ship: PUSHED 734a21e
  iter-207
    lenses: simplification-and-deletion, performance-and-throughput
    - Candidate A1 -- one `Error: ` emitter, 20 hand-spelled sites across all 7 `tools/` scripts, two dialects
    - Candidate A2 -- one register-path rule, not five: every tool hand-resolves "where is the register"
    - Candidate A3 -- one PRD-eligibility predicate, not two: `scan --prd` never applies the terminal-status exclusion `radar prd` does
    - Candidate B1 -- row 106's per-alternative literal DNF, re-measured at HEAD: the prize grew 9.8% and the committed figures are stale
    - Candidate B2 -- the committed cost instrument prices the PROOF and never the PASS, so the 85.2% term has no committed number and I hand-rolled the third throwaway script to get one
    - Candidate B3 -- placeholder, see refinement
    winner: B1
    ship: PUSHED e4eda92
  iter-206
    lenses: integration-and-adoption, simplification-and-deletion
    - Candidate A1 -- `list --json` publishes the retraction counterfactual iteration 204 stranded on the one verb with no machine surface
    - Candidate A2 -- the front door names 4 of the 9 flags the CLI accepts, and two of the three machine surfaces are invisible on it
    - Candidate A3 -- the contract points a machine gate at a markdown heading: `radar taxonomy` is the only verb with no machine surface
    - Candidate B1 -- the three census sections in `render.py` are one skeleton hand-copied three times, including a three-line comment written verbatim three times
    - Candidate B2 -- the quality bar's `Error: ` rule has ONE canonical emitter and 20 hand-spelled copies in `tools/`, in two dialects
    - Candidate B3 -- three of the seven tools hand-parse `sys.argv` instead of using the argparse the other four already use
    winner: B2
    ship: PUSHED 5e8127a
  iter-205
    lenses: hardening/DX, integration-and-adoption
    - Candidate A1 -- `radar scan` executes a command the SCANNED repository chooses
    - Candidate A2 -- `radar prd`'s refusal blames the evidence when the register is EMPTY
    - Candidate A3 -- the offline guarantee is enforced over 4 of 10 modules, and over none of the declared dependencies
    - Candidate B1 -- the CI-gate recipe this product publishes has never been pointed at this product, and it FAILS
    - Candidate B2 -- roadmap row 99: bare `radar` exits 0 with 923 bytes of non-document on stdout
    - Candidate B3 -- `radar --version` is the only producer stamp a consumer has, and it is on no published surface
    winner: A1
    ship: PUSHED 9a0ce0f
  iter-204
    lenses: new-capability -- iteration 204, hardening/DX -- iteration 204
    - Candidate A1 -- `radar prd --with-fixtures`: the PRD orders a failing test and withholds the bytes that prove one fails
    - Candidate A2 -- the demotion counterfactual: what a record's confidence BECOMES if one cited source is voided
    - Candidate A3 -- the per-gap brief cannot be produced for a SET, so the layer a builder is about to work in is 28 invocations away
    - Candidate B1 -- one file over 512 KiB flips the partial-mitigation verdict into the only verdict that claims safety
    - Candidate B2 -- the harness that proves this suite can fail scores exit 5 and exit 2 as CAUGHT (roadmap row 89)
    - Candidate B3 -- the ingest door type-checks the `globs` LIST and never an element, so `""` and `/etc/**` are schema-valid (roadmap rows 61 + 62)
    winner: A2
    ship: PUSHED f5d7f61
  iter-203
    lenses: narrative-and-docs, new-capability (iteration 203)
    - Candidate A1 -- the front door's census enumeration is missing the row iteration 202 shipped, and the gate that owned the item declined it in writing
    - Candidate A2 -- roadmap row 80 bite 2: the README publishes four of the inbox gate's five refusals, and the sixth is published nowhere
    - Candidate A3 -- the number that bounds every ABSENT verdict is published in no document a consumer reads
    - Candidate B1 -- a `scan` verdict cites a locator with no quote, so the tool holds a target to a weaker evidence rule than it holds its own records to
    - Candidate B2 -- `radar report` publishes a 100-row tag census and no verb can select on it
    - Candidate B3 -- the build-loop PRD hands the loop a locator and drops the quote the register already validated
    winner: A3
    ship: PUSHED 617e331
  iter-202
    lenses: performance-and-throughput (iteration 202)
    - Candidate A1 -- one import block serves eight verbs, so `radar taxonomy` pays 93 ms of pydantic for a document derived from a stdlib-only module
    - Candidate A2 -- the register's 506 detection patterns are compiled at load by a schema gate, then compiled again by the only consumer, under a different flag
    - Candidate A3 -- `radar scan` decodes 23,195 times to cover 255 files, and the literal prefilter now proves a set for 226 of 254 evaluations, so the remaining regex prize is 11% of the passes and shrinking
    empty: scout b -- file present, 0 candidate headings
    winner: A3
    ship: PUSHED 3a0d1cc
  iter-125
    lenses: narrative-and-docs, new-capability (iteration 125)
    - Candidate A1 -- the front door tells a contributor which documents are safe to hand-edit, and it is wrong about the two the loop rewrote most recently
    - Candidate A2 -- the last key enumeration in the consumer contract held in ONE direction, and its expectation is a hand-typed tuple
    - Candidate A3 -- a register record asserts its own derived confidence in prose, and no door checks it
    - Candidate B1 -- the register cannot hold a CLOSED gap: `radar prd` builds against a `retired` record at exit 0
    - Candidate B2 -- roadmap row 86, sliced to ONE record: which other records' evidence does this detector reproduce?
    - Candidate B3 -- `radar scan --layer L`: the target owner's domain is a layer, and only 1 or 120 records are reachable
    winner: B1
    ship: PUSHED 3111a38
  iter-124
    lenses: performance-and-throughput (iteration 124), narrative-and-docs
    - Candidate A1 -- the 23 patterns that prove NOTHING are the largest single remaining term: 3,218 passes, 2.470 s, 23.6% of the regex wall
    - Candidate A2 -- row 106 as filed: the per-alternative literal DNF, the one measured AND prototyped perf prize still open
    - Candidate A3 -- the census prices the PROOF and never the PASS, so the 86% term has no committed instrument and this scout hand-rolled one again
    - Candidate B1 -- the research contract prints an "unconditional" promise that a live promote path breaks, and the only brake on it checks the PROSE
    - Candidate B2 -- the front door enumerates the scan flag surface one flag per line and omits the one iteration 120 shipped
    - Candidate B3 -- the public README asserts byte-equality with a file in another repo, and the claim is measurably false
    winner: B1
    ship: PUSHED f0d4982
  iter-123
    lenses: simplification-and-deletion, performance-and-throughput (iteration 123)
    - Candidate A1 -- 42 test modules hand-copy the register's record shape; the largest identical cluster (18) becomes ONE fixture factory
    - Candidate A2 -- the library's LAST code clone: `render.py:151` and `render.py:321`
    - Candidate A3 -- a superseded doc section in `docs/CONSUMER_CONTRACT.md`
    - Candidate B1 -- the suite wall is the cost paid most often in this whole product, and `tests/conftest.py` does not exist
    - Candidate B2 -- roadmap row 35, re-measured: the duplicate-evaluation premise has GROWN from 19.6% to 24.9%, and the row's own memo key has a dead third component
    - Candidate B3 -- six shipped performance rows, zero committed instruments: land the deterministic scan cost census
    winner: B3
    ship: PUSHED 668b495
  iter-122
    lenses: integration-and-adoption (iteration 122), simplification-and-deletion
    - Candidate A1 -- `radar taxonomy` is the only verb with no machine surface, and it is the verb the contract tells a gate to read
    - Candidate A2 -- the deep per-record view has no machine surface, while a per-gap gate now exists
    - Candidate A3 -- the product sells byte-stable output "so reports can be committed and diffed" and commits zero derived artifacts
    - Candidate B1 -- three hand-spelled copies of the locator rule survive in `tools/`, in two dialects that disagree with iteration 121's shared predicate on 7 of 13 register-legal locators
    - Candidate B2 -- `PRODUCT.md` is 227,194 chars, rows 64 and 70 are two open rows for one defect, and both carry composition figures the file has outgrown
    - Candidate B3 -- the confidence floor is hand-typed three more times in `src/`, and a measurement refutes the reason iteration 117 gave for leaving it that way
    winner: B1
    ship: PUSHED d126ec7
  iter-121
    lenses: hardening/DX, integration-and-adoption (iteration 121)
    - Candidate A1 -- the "resolvable locator" clause of the quality bar is enforced at ONE of the two doors the register is fed through, and the schema is the one that skips it
    - Candidate A2 -- the only artifact proving this suite can FAIL plants 19 of its 20 defects in `tools/`, and none at all in the module that derives the confidence VISION.md names as the one rule it protects
    - Candidate A3 -- two test docstrings promise the test "stands down LOUDLY", and the configured run prints a bare count with no reason, so the product's own answer to its worst landmine class is not delivered
    - Candidate B1 -- the per-gap gate payload is BYTE-IDENTICAL to a register that lost 119 records, because `scan --json` publishes the SIZE of the domain it applied and never WHICH domain
    - Candidate B2 -- `list --json` is the PM block's feed, and the ONE partition the contract forbids a consumer to guess is the one the payload makes them guess
    - Candidate B3 -- `--gaps` defaults to `.`, so the invocation the neighbour's doc publishes returns a clean-looking all-zero census with exit 0 from any cwd
    winner: A1
    ship: PUSHED 0af2fb9
  iter-120
    lenses: new-capability, hardening/DX
    - Candidate A1 -- re-land iteration 119: the corroboration denominator, and the `show --json` twin it rides on, which HEAD does not have
    - Candidate A2 -- 120 records, 17 KB of `list`, and no way to LOOK ONE UP: selection exists only over a CLOSED vocabulary
    - Candidate A3 -- `radar scan` is all-or-nothing, so the gate that owns ONE gap cannot ask about it
    empty: scout b -- file present, 0 candidate headings
    winner: A3
    ship: PUSHED 75cb548
  iter-119
    lenses: narrative-and-docs (iteration 119), new-capability (iteration 119)
    - Candidate A1 -- a doc-brake declares the roadmap row it discharges, so a fixed row cannot keep reading `open`
    - Candidate A2 -- three committed gates are named on NO document a reader will open, including the one that enforces the PUBLIC REPO clause
    - Candidate A3 -- every command line the docs tell a reader to COPY is unparsed, and the one in the research spec is not runnable as written
    - Candidate B1 -- a target's gap posture cannot be compared to its own past, so the target-side half of the contract's own gate rule has no instrument, and the artifact it tells a gate to diff is 12 lines of noise against 511 lines of signal
    - Candidate B2 -- the corroboration denominator that makes `confidence` non-trivial reaches no machine surface, so a gate can read the register's core invariant but never audit it
    - Candidate B3 -- `gap_type` is the register's only closed axis with no census anywhere, and the status vocabulary's terminal half has never held a record
    winner: B2
    ship: REVERTED
  iter-118
    lenses: performance-and-throughput, narrative-and-docs (iteration 118)
    - Candidate A1 -- both runs of `\s+git\s+push\b` are mandatory and the extractor keeps only the longer one, so 75% of the register's patterns prefilter on one literal when they could prove several
    - Candidate A2 -- the 23 patterns that still prefilter on nothing carry 24% of the regex wall, and 21 of them fail on an unquantified group of pure literals
    - Candidate A3 -- every hot pattern pays a runtime IGNORECASE tax, and the lower-cased text it would need is already computed and memoised
    - Candidate B1 -- the roadmap asks for a measurement that iteration 117 already made, because the answer landed only in the foundry's private log
    - Candidate B2 -- the contract's `scan --json` key list is braked in ONE direction; its sibling prd list is braked in TWO
    - Candidate B3 -- the `radar scan` contract section's heading promises a debt its own body has discharged, and it restates a 9-record-era census
    winner: B2
    ship: PUSHED 1f549ab
  iter-117
    lenses: simplification-and-deletion, performance-and-throughput
    - Candidate A1 -- the confidence floor default is spelled FOUR times, and the one place that cannot reach the constant is the reason
    - Candidate A2 -- (in progress)
    - Candidate A3 -- (in progress)
    - Candidate B1 -- half of every regex pass in a scan is UNPREFILTERABLE, because the literal extractor reads only the LEADING run of an alternative
    - Candidate B2 -- roadmap row 92, measured at last: the suite wall is 171.83 s and 57.6% of the slowest 40 tests is ONE recomputed live scan
    - Candidate B3 -- `required_literals` is the one hot helper in `checks.py` with no memo, and roadmap row 35's premise has DECAYED to 13.2%
    stubs: 2 of 6 candidate line(s) are write-early placeholders, not measured candidates
    winner: B1
    ship: PUSHED 526edd6
  iter-116
    lenses: integration-and-adoption -- iteration 116, simplification-and-deletion
    - Candidate A1 -- the release gate's widened domain has exactly ONE consumer, the suite, and no command line can reach it
    - Candidate B1 -- `radar validate` is the first door a pipeline hits, and its refusal is one unsplittable line
    - Candidate C1 -- `scan` is the verb a gate consumes, it is floor-GATED, it PUBLISHES the floor it applied, and it is the one verb with no `--floor`
    - Candidate B1 -- eleven hand-built copies of `None found.` become ONE section frame
    - Candidate B2 -- retire `file_absent`, the rule kind used by 1 of 761 live rule nodes
    - Candidate B3 -- `PRODUCT.md` sheds its spent prose, and open rows 64 and 70 collapse into one
    winner: A1
    ship: PUSHED b7b8cb7
  iter-115
    lenses: hardening/DX -- iteration 115, integration-and-adoption -- iteration 115
    - Candidate A1 -- the release gate enumerates paths in a spelling it cannot read back, and `checks.py` already ships the fix
    - Candidate A2 -- one derived locator-shape predicate, because the three locator doors disagree and the register can hold an uncheckable citation
    - Candidate A3 -- half the committed gates answer `--help` with `Error: not a directory: --help`
    - Candidate B1 -- the verb a gate consumes answers a vacuous register with exit 0 on the two surfaces a gate scrapes, and exit 2 on the two it does not
    - Candidate B2 -- the two-register link runs one way only: a practice names its gap, a gap names no practice
    - Candidate B3 -- nothing derived is committed, so "byte-stable so it can be committed and diffed" has no consumer
    winner: A2
    ship: unknown
  iter-114
    lenses: new-capability (iteration 114), hardening/DX (iteration 114)
    - Candidate A1 -- the register cannot be asked which of its OWN records describe one gap (roadmap rows 11 + 86)
    - Candidate A2 -- `radar prd --with-fixtures`: the build-loop PRD names the reproduction sample but carries none of its bytes (roadmap row 54)
    - Candidate A3 -- `radar report --age-days N`: the evidence-age view has one threshold and a dormant knob behind it
    - Candidate B1 -- the public-repo safety gate cannot see the file class every iteration ships
    - Candidate B2 -- the mutation harness reads "the oracle could not run" as "the defect was caught" (roadmap row 89)
    - Candidate B3 -- `addopts` spends the only `-q` the run can afford, so a caller's own `-q` deletes the suite's PASS line while the exit code stays 0
    winner: B1
    ship: PUSHED fb8ccb8
  iter-113
    lenses: narrative-and-docs (iteration 113), new-capability
    - Candidate A1 -- the roadmap and two docstrings publish a "single copy of the automated/manual predicate" claim that a grep falsifies, and they name the wrong reader set
    - Candidate B1 -- the front door names one of the three machine-readable surfaces the product ships, while the consumer contract publishes all three
    - Candidate C1 -- the README's one worked example of the ladder excluding a record is pinned to one gap id, and promoting that record is a stated goal
    - Candidate B1 -- `radar report` gains a tag-coverage census: re-land iteration 97 (roadmap row 94)
    - Candidate B2 -- the register cannot be asked which of its OWN records may describe one gap (roadmap rows 11 + 86)
    - Candidate B3 -- `radar report --age-days N`: the dormant knob on the evidence-age view (roadmap row 10 follow-on)
    winner: B1
    ship: PUSHED 7c5a435
  iter-112
    lenses: performance-and-throughput, narrative-and-docs (iteration 112)
    - Candidate A1 -- roadmap row 47 bite 2: a boolean-only content rule scans 44.5% of its files after its answer is already decided
    - Candidate A2 -- every verb pays the import cost of the seven modules its branch never calls
    - Candidate A3 -- roadmap row 92: the raised suite-wall advisory, and the measurement the row says must come first
    - Candidate B1 -- half the committed `tools/` are named on NO user-facing surface, including the gate that enforces the PUBLIC REPO clause
    - Candidate B2 -- roadmap row 80: `promote.py`'s refusal set is published three times and no publication is complete
    - Candidate B3 -- the one spec handed to context-free research agents hand-copies four closed vocabularies and two gate numerics, and the suite reads none of them
    winner: A1
    ship: PUSHED b23b4ed
  iter-111
    lenses: simplification-and-deletion, performance-and-throughput
    - Candidate A1 -- four hand-copied closed-vocabulary validators become ONE derived rule
    - Candidate A2 -- `checks._TRACKED_CACHE`, the module's only unscoped cache, moves into the scan-scoped frame
    - Candidate A3 -- (being measured) one statement of a derived-score rule, not several
    - Candidate B1 -- every `radar` invocation imports all eight modules, so the exit-2 refusal path costs 3.8x a bare interpreter to do nothing
    - Candidate B2 -- row 47 bite 2: a boolean-only `content_matches` node scans 44.6% of its files after its answer is decided (3,271.9 ms)
    - Candidate B3 -- (measurement in flight)
    stubs: 1 of 6 candidate line(s) are write-early placeholders, not measured candidates
    winner: B1
    ship: PUSHED 80e9b6a
  iter-110
    lenses: integration-and-adoption, simplification-and-deletion
    - Candidate A1 -- `radar taxonomy --json`: the citation gate a release gate is TOLD to read becomes data
    - Candidate A2 -- roadmap row 21: `list --json` carries the below-floor prescription, so the register's weakest records are actionable by a machine
    - Candidate A3 -- roadmap row 99: bare `radar` is a scripted SUCCESS carrying a non-document
    - Candidate B1 -- the rule language spells negation THREE ways; retire `file_absent`, the one kind used by 1 record of 120
    - Candidate B2 -- four hand-copied closed-vocabulary validators become ONE derived rule
    - Candidate B3 -- `checks.py` holds FIVE memo mechanisms and spells ONE of them three times
    winner: A2
    ship: PUSHED 4c179f1
  iter-109
    lenses: hardening/DX, integration-and-adoption
    - Candidate A -- a mis-shaped glob string is schema-valid, and it silently DOWNGRADES a real finding
    - Candidate B -- the mutation harness reads ANY non-zero pytest exit as CAUGHT, with no green control
    - Candidate C -- the public-safety gate cannot be pointed at the file the iteration just wrote
    - Candidate B1 -- exit 2 speaks two vocabularies and the first door a consumer hits uses the unpublished one
    - Candidate B2 -- the below-floor prescription is human-only, so a gate must scrape a markdown table column
    - Candidate B3 -- `scan --exit-code` has no committed consumer, and self-scanning this repo returns 1
    winner: B1
    ship: PUSHED 2e7736e
  iter-108
    lenses: new-capability, hardening/DX
    - Candidate A1 -- the per-gap brief publishes `Check.rationale`, the largest authored field NO surface reads
    - Candidate B1 -- re-land iteration 97's `Tag coverage` census section in `radar report` (roadmap row 94)
    - Candidate C1 -- `radar list --status S`, the selection the consumer contract already promises
    - Candidate B1 -- the falsifiability harness scores a NON-RUNNING oracle as CAUGHT (roadmap row 89)
    - Candidate B2 -- the public-safety gate cannot be pointed at the file the current iteration is adding
    - Candidate B3 -- a brake against the closed-set live-register id census (roadmap row 28)
    winner: A1
    ship: PUSHED e8e490e
  iter-100
    lenses: performance-and-throughput, narrative-and-docs
    - Candidate A -- row 47 bite 2: a boolean-only content rule stops at its first hit
    - Candidate B -- row 35: memoise the (pattern, file, exclude_tests) decision
    - Candidate C -- row 92: the owed suite-wall measurement
    - Candidate B1 -- README's published record shape omits `tags`, the one key every record carries, while only the contract's twin table is braked
    - Candidate B2 -- the one door the register is fed through publishes three different refusal sets, and the outcome that decides whether a whole pass lands is published nowhere
    - Candidate B3 -- the contract tells a gate to require `status == open`, the tool never filters on status, and the roadmap row recording this is now stale in its own premise
    winner: B3
    ship: PUSHED 68777ab
  iter-99
    lenses: simplification-and-deletion, performance-and-throughput
    - Candidate A1 -- one offline tripwire instead of five hand-copied ones
    - Candidate B1 -- PRODUCT.md: archive the spent Notes prose of `shipped` rows
    - Candidate C1 -- one inline-code-span reader instead of six spellings
    - Candidate B1 -- `radar scan` calls the literal prefilter it shipped dormant six iterations ago (roadmap row 51, bite 2)
    - Candidate B2 -- (being measured) row 47 bite 2, boolean-only contexts
    - Candidate B3 -- (being measured) row 92, where the 164 s suite wall goes
    winner: B1
    ship: PUSHED 89d262e
  iter-98
    lenses: integration-and-adoption, simplification-and-deletion
    - Candidate A1 -- `radar list --json` publishes the below-floor prescription, `null` when it would be vacuous
    - Candidate A2 -- `radar list --json` names the filter that produced it
    - Candidate A3 -- `radar taxonomy --json`: the closed vocabularies get a machine surface
    - Candidate B1 -- four hand-copied closed-vocabulary validators become ONE derived rule
    - Candidate B2 -- three caches in `checks.py`, one mechanism: the process-lifetime special case is deleted
    - Candidate B3 -- the roadmap index sheds 44% of itself into an archive, keyed by row id
    winner: unparsed (pm.md present)
    ship: PUSHED c1c1b7f
  iter-97
    lenses: hardening/DX, integration-and-adoption
    - Candidate A1 -- the public-safety gate publishes the working-tree files it did NOT scan
    - Candidate A2 -- row 89: the mutation harness must require the REAL failure code, and one green control per oracle
    - Candidate A3 -- row 28: a shared `live_ids()` test helper plus a brake scoped to its callers
    - Candidate B1 -- `radar list --json` publishes the ranked ordinal, because the one declared consumer re-derives the order and disagrees
    - Candidate B2 -- `list --json` publishes the layer filter that produced the payload (roadmap row 81)
    - Candidate B3 -- `radar report` gains a tag-coverage section: the register's only cross-layer axis gets its first reader (roadmap row 94, on an existing surface)
    winner: B3
    ship: REVERTED
  iter-96
    lenses: new-capability, hardening/DX
    - A1 -- `radar report` publishes the theme census, the one field every record writes and no surface reads
    - A2 -- `radar report --layer L`: the whole register document, scoped to the one layer a builder owns
    - A3 -- `radar report` publishes the layer-by-gap-type matrix: 38 of 88 cells hold nothing
    - B1 -- the stderr-purity contract the code declares in prose, and nothing enforces
    - B2 -- two fail-closed refusals a CI gate depends on, asserted by zero tests
    - B3 -- the quality-check command's PASS marker is suppressible, and it has already cost this loop time
    winner: B1
    ship: PUSHED 9180159
  iter-95
    lenses: narrative-and-docs, new-capability
    - Candidate A1 -- The front door names no sibling document, so the contract a CI gate consumes is unreachable from the README
    - Candidate A2 -- README's "Current register" section breaks the no-restated-count rule it publishes three lines earlier
    - Candidate A3 -- A doc-brake declares the roadmap row it discharges (row 91's specced mechanism)
    - Candidate B1 -- `radar tags`: publish the cross-layer axis every record carries and no surface reads
    - Candidate B2 -- Scan results become comparable, so the non-regression half of the published gate rule has a surface
    - Candidate B3 -- The register can name a relation between two records, which it cannot today
    winner: A1
    ship: PUSHED 9c1bc7d
  iter-94
    lenses: performance-and-throughput, narrative-and-docs (iteration 94)
    - Candidate A1 -- the dormant literal prefilter reaches its call site (row 51, bite 2)
    - Candidate A2 -- `content_absent` stops scanning once its boolean is decided (row 47, bite 1)
    - Candidate A3 -- count newlines in place instead of copying a prefix slice (row 63)
    - Candidate B1 -- A row whose defect is provably gone cannot stay `open`: two measured today, and no brake can see it
    - Candidate B2 -- One derived statement of the ingest door's refusal set, instead of three that disagree
    - Candidate B3 -- The roadmap stops restating its own size, because both figures it publishes are stale and one of its two prescriptions is refuted
    winner: A2
    ship: PUSHED 5856169
  iter-93
    lenses: simplification-and-deletion, performance-and-throughput
    - Candidate A1 -- `cli.py` spells the confidence-floor default three times; delete two of them
    - Candidate A2 -- `PRODUCT.md` is 143,768 chars against a 54,000-char hard budget; archive the spent prose
    - Candidate A3 -- retire the `file_absent` rule kind (1 of 7; used ONCE in 120 records)
    - Candidate B1 -- one live `radar scan` costs 16.8s and is 78% of the suite's slowest 25 tests; find where
    - Candidate B2 -- `radar prd --gap X` loads and validates the whole register twice
    - Candidate B3 -- the suite loads the live register 2,239 times, 109.7s of CPU
    winner: A2
    ship: PUSHED fbf86b2
  iter-92
    lenses: integration-and-adoption (iteration 92), simplification-and-deletion (iteration 92)
    - A1 -- `status` reaches the two payloads a build loop consumes, so the published gate rule's "is open" clause becomes answerable
    - A2 -- `radar list --json` publishes WHICH layer filter produced the payload
    - A3 -- a scan-to-scan comparison, so the NON-REGRESSION half of the published gate rule has a surface at all
    - Candidate B1 -- split `PRODUCT.md` into a terse index plus a tracked `PRODUCT_ARCHIVE.md`
    - Candidate B2 -- one locator predicate instead of four that disagree
    - Candidate B3 -- one offline tripwire instead of five hand-rolled ones, and the weakest copy stops being a copy
    winner: A1
    ship: PUSHED 05e6fa9
  iter-91
    lenses: hardening/DX -- iteration 91, integration-and-adoption -- iteration 91
    - Candidate A1 -- the mutation harness counts ANY non-zero exit as CAUGHT, with no control run
    - Candidate A2 -- extend the planted-defect set into `src/`, starting with `scoring.py`
    - Candidate A3 -- one repo-wide, fail-closed public-repo brake over the tracked set
    - Candidate B1 -- the machine payloads a gate consumes cannot answer the published gate rule's "is open" clause
    - Candidate B2 -- roadmap row 21: `list --json` publishes the below-floor prescription as a field
    - Candidate B3 -- the README never names the machine-consumer contract, and omits 4 of 9 flags
    winner: A3
    ship: PUSHED d9d95b6
  iter-90
    lenses: new-capability -- iteration 90, hardening/DX
    - Candidate A1 -- `tools/overlap.py`: check the register against ITSELF for behavioural duplicates
    - Candidate B1 -- `radar scan --layer L`: scope a gate's record domain to the layers a team owns
    - Candidate C1 -- `radar scan --baseline <file>`: the target-side half of the gate the contract prescribes
    - Candidate B1 -- an in-suite brake over `tools/verify_mutations.py`, so a refactor cannot silently disarm the proof that the suite can fail
    - Candidate B2 -- the quantified-wildcard ban moves from the suite to the ingest door (roadmap row 62)
    - Candidate B3 -- `checks.tracked_files` loses its process-lifetime cache, so a second scan cannot answer from the first scan's tree (roadmap row 43)
    winner: B1
    ship: PUSHED 15afe2f
  iter-89
    lenses: narrative-and-docs, new-capability
    - Candidate A1 -- the promote gate's capacity stand-down is documented nowhere, and it silently breaks a promise the research contract prints as unconditional
    - Candidate B1 -- roadmap rows 49, 20 and 39 assert things that are false today, so the loop chooses its work from stale measurements
    - Candidate C1 -- the consumer contract's scan section promises outstanding debt it has already discharged, and mixes a dated field report into a normative document
    - Candidate A1 -- `radar report` publishes source CONCENTRATION, so 120 records stop reading as 120 independent findings
    - Candidate B1 -- `radar list --json` carries the below-floor promotion prescription, so a gate can assert what only a human table prints
    - Candidate C1 -- publish the register's own SUBSUMPTION relation, which the ingest door measures and then throws away
    winner: A1
    ship: PUSHED 6fbb6d1
  iter-88
    lenses: performance-and-throughput, narrative-and-docs
    - Candidate A1 -- Compile each register pattern once per scan instead of leaning on the stdlib's private 512-entry cache
    - Candidate A2 -- A boolean-only content rule stops reading files once its answer is decided
    - Candidate A3 -- Cut the suite wall clock the engineer stage pays out of a zero-headroom budget
    - Candidate B1 -- the stable-surface table publishes a REQUIREDNESS its own brake never reads, and three rows disagree with `build_parser()`
    - Candidate B2 -- the JSON key-order guarantee for four machine surfaces exists only in a private docstring, and the one place a key ORDER is published is backed by a set-only brake
    - Candidate B3 -- the `radar scan` section's heading claims debt its own body marks FIXED, and its headline result is a 10-record-era figure printed beside a paragraph explaining why restated figures decay
    winner: B1
    ship: PUSHED 4d245b1
  iter-87
    lenses: simplification-and-deletion, performance-and-throughput
    - Candidate A1 -- one JSON document tail, not four: the same 60-character terminator is written out four times, and the census that guards its text twin cannot see it
    - Candidate A2 -- one offline tripwire, not five divergent ones: the quality bar's most load-bearing rule is hand-copied per module and has already drifted
    - Candidate A3 -- retire `tools/check_locators.py`: its domain is now provably a subset of the quote checker's, and the repo pays an offline-seam tax twice for one question
    empty: scout b -- file present, 0 candidate headings
    winner: A1
    ship: PUSHED e1285df
  iter-86
    lenses: integration-and-adoption, simplification-and-deletion
    - Candidate A1 -- `radar list --json` publishes each record's newest citation date, so the evidence-age axis reaches the one surface the declared consumer reads
    - Candidate A2 -- `radar diff --json`'s key set is published nowhere, and it is the payload the contract's own gate rule points at
    - Candidate A3 -- `radar scan --json`'s `target` is the scanning machine's absolute path, so the artifact a CI gate commits cannot be diffed against a laptop's
    - Candidate B1 -- one scan-scoped memo mechanism, two instances: `file_cache_scope` and `read_cache_scope` are the same nine lines written twice
    - Candidate B2 -- the roadmap index/archive split, smallest honest slice: 57 shipped rows' notes move out byte-for-byte, and `PRODUCT.md` halves
    - Candidate B3 -- delete the third cache lifetime: `_TRACKED_CACHE` is process-lifetime beside two scan-scoped caches, and the suite pays for it 8 times
    winner: A3
    ship: PUSHED a5c6f1b
  iter-85
    lenses: hardening/DX, integration-and-adoption
    - Candidate A1 -- the offline guarantee is honoured by a seam `main()` does not use, so patching `verify_quotes.fetch` is silently ineffective on the one path the tool actually runs
    - Candidate A2 -- `radar scan` can answer a second scan from the first scan's file list, in the module whose own docstring argues against exactly that (roadmap row 43)
    - Candidate A3 -- the repo has no `conftest.py`, so both of its cross-cutting test preconditions are hand-copied per module
    - Candidate B1 -- `radar diff --json` is the only machine payload with no published key set, while the contract instructs a consumer to gate on exactly that diff
    - Candidate B2 -- the below-floor prescription reaches only the human table, so a gate can scrape a marker but cannot read a field (roadmap row 21)
    - Candidate B3 -- the scan surface a CI gate consumes is machine-specific, so the same scan of the same target differs between CI and a laptop (roadmap row 34)
    winner: A1
    ship: PUSHED afc6582
  iter-84
    lenses: new-capability, hardening/DX
    - Candidate A1 -- the ranked view publishes each record's `status`, so a builder can see that the register's #3 gap says the industry has partly moved
    - Candidate A2 -- `radar list --layer L`, the filter roadmap row 16 deferred on purpose
    - Candidate A3 -- `radar report` publishes which sources several records rest on (roadmap row 56)
    - Candidate B1 -- the register's core invariant has no planted-defect proof, and the harness that would give it one is run by nothing
    - Candidate B2 -- the ingest door admits a detector shape the suite only refuses after it is committed (roadmap row 62)
    - Candidate B3 -- teach the roadmap brake to read an archive, because the file the PM reads every iteration is 2.07x its own wall
    winner: A2
    ship: PUSHED 5ea1dcb
  iter-83
    lenses: narrative-and-docs, new-capability
    - Candidate A -- retire the contract's unpaid promise: a SHIPPED verb section that advertises outstanding work it no longer has
    - Candidate B -- publish the promote gate's COMPLETE refusal set, derived from the code
    - Candidate C -- a measurement receipt in the docs must carry the register size it was measured over
    - Candidate A -- `radar report` publishes evidence AGE, so a record can be old without anyone noticing (roadmap row 10)
    - Candidate B -- a shared-source view, so 13 records resting on ONE blog post stop reading as 13 independent findings (roadmap row 56)
    - Candidate C -- ask the COMMITTED register which of its own records duplicate each other (roadmap row 11)
    winner: B1
    ship: PUSHED e617f64
  iter-82
    lenses: performance-and-throughput, narrative-and-docs
    - Candidate A1 -- a necessary-literal prefilter in front of every content rule
    - Candidate A2 -- memoise a content rule's evaluation for the lifetime of one scan
    - Candidate A3 -- publish per-rule scan cost so the next expensive record is visible on the pass that lands it
    - Candidate B1 -- the roadmap's `Next up` pointer names a shipped row as the strongest remaining candidate
    - Candidate B2 -- roadmap row 20 is `open` for a defect that was fixed outside the loop, and nothing stops the count coming back
    - Candidate B3 -- the front door never names the two machine surfaces built for the declared consumer
    winner: B1
    ship: PUSHED 1da0c54
  iter-81
    lenses: simplification-and-deletion, performance-and-throughput (iteration 81)
    - Candidate A1 -- re-land the one-slug-rule collapse iteration 80 lost at the clean-clone gate
    - Candidate A2 -- one JSON tail, not four: `render.json_document()`
    - Candidate A3 -- delete the copied helper set: `test_iter77_behavior.py` is `test_iter11_behavior.py`'s helpers
    - Candidate B1 -- one register pattern costs 29% of every scan; anchor it and prove the document is byte-identical
    - Candidate B2 -- placeholder (rule-result memo, ~3.5% measured) -- see refinement
    - Candidate B3 -- placeholder (literal prefilter) -- see refinement
    winner: B1
    ship: PUSHED 5a51837
  iter-80
    lenses: integration-and-adoption, simplification-and-deletion
    - Candidate A1 -- the four register doors have no doc round-trip: assert every documented `tools/*.py` command against that tool's own parser (roadmap row 50)
    - Candidate A2 -- `radar diff` gained a machine payload in iter 77 and the one door that CREATES a register delta still cannot speak it
    - Candidate A3 -- three of the four tools answer `--help`; the one the README tells you to run first answers `Error: not a directory: --help`
    - Candidate B1 -- one record slug, not two: re-land the collapse iteration 75 built, approved and lost
    - Candidate B2 -- one cache-lifetime rule in `checks.py`, not three: retire `_TRACKED_CACHE` (roadmap row 43)
    - Candidate B3 -- collapse duplicate open rows 64 and 70, and do the index/archive split the foundry already did to itself
    winner: B1
    ship: REVERTED
  iter-79
    lenses: hardening/DX, integration-and-adoption
    - Candidate A1 -- the public-repo bar is enforced file-by-file by whichever iteration touched a doc, and the 120-record register is covered by nothing
    - Candidate A2 -- the mutation harness that proves the suite can fail is referenced by nothing in the repo, and its 20 anchors rot silently
    - Candidate A3 -- `check_locators.py` reports "0 broken" after checking zero locators, and has no seam to test it offline
    - Candidate B1 -- two of the three `--json` machine surfaces are invisible at the front door, and `--floor` is named nowhere
    - Candidate B2 -- the register's only door has an on-ramp describing a pipeline that no longer exists
    - Candidate B3 -- the machine payload a CI consumer commits is machine-local (row 34)
    winner: A3
    ship: PUSHED df23fc7
  iter-78
    lenses: new-capability, hardening/DX
    - Candidate A1 -- the newest-citation date becomes a DERIVED published fact, and the age threshold is deliberately split off
    - Candidate A2 -- `radar list --layer L`: a closed-vocabulary filter that REFUSES a typo and SPEAKS when it matches nothing
    - Candidate A3 -- a status past `open` must cite the evidence that earned it, keyed on the DOCUMENT and not on a list position
    - Candidate B1 -- do the roadmap index/archive split: `PRODUCT.md` is 94,641 chars against a 54,000-char wall, and the committed brake that would police the split does not know an archive exists
    - Candidate B2 -- `checks._TRACKED_CACHE` is process-lifetime in the one module that argues in its own comments against process-lifetime caches; a second scan in the same process answers from the first scan's file list
    - Candidate B3 -- `_validate_rule` type-checks the `globs` LIST and never looks at an element, so `""`, `"   "`, a bare newline, `"/etc/**"` and `"../../**"` are all schema-valid checks
    winner: B3
    ship: PUSHED 27d96da
  iter-77
    lenses: narrative-and-docs, new-capability
    - Candidate A1 -- the consumer contract restates a register count, is wrong on both numbers, and breaks a rule it publishes itself
    - Candidate A2 -- the contract tells a release gate to require `status == open`, which would refuse the register's top-ranked record
    - Candidate A3 -- the roadmap says `open` for something iteration 64 shipped, and nothing in the repo can detect that
    - Candidate B1 -- a status past `open` must cite the evidence that earned it, and `radar show` publishes it
    - Candidate B2 -- `radar show` publishes what each citation CONTRIBUTES to the derived confidence
    - Candidate B3 -- `radar diff --json`, so the non-regression half of the published gate rule is implementable
    winner: B3
    ship: PUSHED fe680e1
  iter-76
    lenses: performance-and-throughput, narrative-and-docs
    - Candidate A -- memoise `iter_files` for the lifetime of one scan (roadmap row 67)
    - Candidate B -- to be completed (CLI import cost paid per subprocess)
    - Candidate C -- to be completed (per-pattern regex cost)
    - Candidate A1 -- the stable-surface table marks three verbs' arguments REQUIRED that the parser makes optional
    - Candidate B1 -- the contract restates a register cardinality, and it is now wrong in both numerator and denominator
    - Candidate C1 -- the ingest door is stricter than the schema, and no consumer-facing document says so
    winner: A1
    ship: PUSHED 11752d7
  iter-75
    lenses: simplification-and-deletion, performance-and-throughput
    - Candidate A1 -- Collapse the two divergent `_slug` implementations into one
    - Candidate A2 -- Archive spent measurement prose from the 49 shipped rows, not the ledger
    - Candidate A3 -- Collapse the duplicate open rows 64 and 70 into one open row
    - Candidate B1 -- memoise the per-scan file-set enumeration in the frame the read cache already owns
    - Candidate B2 -- memoise the content-rule verdict per (pattern, globs, exclude_tests, kind) within one scan
    - Candidate B3 -- pay for pydantic only on the verbs that need a register
    winner: A1
    ship: REVERTED
  iter-74
    lenses: integration-and-adoption, simplification-and-deletion
    - Candidate A1 -- both published documents state the priority formula, both state it WRONG, and the contract obliges a file-reading consumer to implement it
    - Candidate A2 -- `radar list --json` says a record is below the floor and never what would lift it (roadmap row 21)
    - Candidate A3 -- the consumer switches on members of our closed vocabularies, and the contract promises they are switchable but never that they are stable
    - Candidate B1 -- One `_slug`, not two, and the trailing dash goes with the copy
    - Candidate B2 -- Move shipped-row detail out of `PRODUCT.md` into an archive
    - Candidate B3 -- Delete the byte-identical duplicated test helpers
    winner: A1
    ship: PUSHED 761bcd1
  iter-73
    lenses: hardening/DX, integration-and-adoption
    - Candidate A -- `tools/check_locators.py` returns "all locators resolve" after checking zero of them
    - Candidate B -- the ingest door admits a content pattern the suite bans, so a research pass reds a green suite
    - Candidate C -- a derived brake that every tool is DRIVEN by a test, not merely mentioned by one
    - Candidate A1 -- `agent_gap_radar.scoring` becomes importable without pydantic, so the declared consumer stops ordering the register by a third rule (roadmap row 33)
    - Candidate C1 -- the published gate rule tells a consumer to require `status == open`, which refuses the joint-highest-priority record
    - Candidate D1 -- `radar diff` has no machine payload, so the non-regression half of our own gate rule is unimplementable
    winner: A1
    ship: PUSHED 0a611c5
  iter-72
    lenses: new-capability, hardening/DX
    - Candidate A -- the ranked report publishes each record's newest-citation date
    - Candidate B -- the report gains a shared-source section: which records rest on the same locator
    - Candidate C -- opt-in `radar prd --with-fixtures` inlines the reproduction sample bytes
    - Candidate B1 -- the tracked-set cache gets the scan lifetime this module already argues for
    - Candidate B2 -- the quote gate gets a network seam, so its verdict logic is testable offline
    - Candidate B3 -- byte-exact goldens for one renderer, over a SYNTHETIC register
    winner: B2
    ship: PUSHED 5701bb8
  iter-71
    lenses: narrative-and-docs, new-capability
    - Candidate A1 -- publish the fourth closed vocabulary: `radar taxonomy` names three of four, and the missing one is the one a consumer is told to switch on
    - Candidate A2 -- the stable-surface table has no declared bracket convention, so it marks four optional arguments as required and hides `prd`'s shipped default
    - Candidate A3 -- delete the contract's restated register cardinality, wrong twice, and the heading obligation its own body discharges
    - Candidate B1 -- `radar report` publishes the CROSS-record shared-evidence view (roadmap row 56)
    - Candidate B2 -- `radar diff --json`, so the non-regression gate the contract already prescribes has a machine surface
    - Candidate B3 -- `radar show` states a record's floor position and the prescription that would lift it, DERIVED
    winner: A1
    ship: PUSHED 4e1bd39
  iter-70
    lenses: performance-and-throughput, narrative-and-docs
    - Candidate A -- `content_absent` stops reading once its boolean is decided
    - Candidate B -- memoise ENUMERATION (`iter_files`) for the scope of one scan
    - Candidate C -- to be decided from measurement (row 63 fold-in / row 68 bounded enumeration)
    - Candidate B1 -- `UNKNOWN` means two things and every surface, including the tool's own output, publishes only one
    - Candidate B2 -- the consumer contract restates a register count, and it is now wrong on BOTH numbers
    - Candidate B3 -- the contract tells a consumer to gate on a status the register's joint-top record does not have
    winner: B1
    ship: PUSHED 6e69680
  iter-69
    lenses: simplification-and-deletion, performance-and-throughput
    - Candidate A1 -- two enumeration branches, ONE matcher: delete the duplicated match loop in `checks.py`
    - Candidate A2 -- four closed-vocabulary validators are ONE general rule (`models.py`)
    - Candidate A3 -- retire `tools/check_locators.py`: one out-of-band network checker, not two
    - Candidate B1 -- memoize a content rule's verdict per (pattern, file) inside the existing read-cache scope
    - Candidate B2 -- memoize `iter_files` per (target, globs, exclude_tests) for the life of one scan
    - Candidate B3 -- stop evaluating `any_of` sub-rules whose result can no longer change a byte of output
    winner: A1
    ship: PUSHED 773afda
  iter-68
    lenses: integration-and-adoption, simplification-and-deletion
    - Candidate A1 -- `radar prd` emits a wrapper key the one declared consumer cannot parse
    - Candidate A2 -- the derived ranking is unreachable without pydantic, so the wired consumer ranks the register differently from `radar list`
    - Candidate A3 -- `registry.load_all` returns `[]` where `radar validate` exits 2, and I tripped over it in this run
    - Candidate B1 -- four closed-vocabulary validators collapse into one general rule
    - Candidate B2 -- retire the two vocabulary accessors the product itself never calls
    - Candidate B3 -- delete the restated register count in the published contract rather than updating it
    winner: A1
    ship: PUSHED 962df3b
  iter-67
    lenses: hardening/DX, integration-and-adoption
    - Candidate A1 -- `radar scan` publishes the operator's home directory on both surfaces, so a committed report is machine-local
    - Candidate A2 -- `tools/verify_quotes.py` certifies a vacuous domain, is the outlier of three doors, and has no tests
    - Candidate A3 -- `checks._TRACKED_CACHE` outlives the scan, in the module whose own docstring forbids that
    - Candidate B1 -- `radar prd` emits `userStories`, and the one declared consumer's reader answers `valid=False, total=0` on our bytes
    - Candidate B2 -- `radar scan` finds 2 PRESENT gaps and exits 0, while the published contract has already RESERVED exit 1 for the verdict code
    - Candidate B3 -- the below-floor prescription shipped as a human table column, so no gate can assert it
    winner: B2
    ship: PUSHED c86a51e
  iter-66
    lenses: new-capability, hardening/DX
    - Candidate A1 -- `radar sources`: a register-wide source inventory, so one document carrying three records becomes visible
    - Candidate B1 -- deterministic evidence staleness (roadmap row 10), anchored to a supplied date and never to the wall clock
    - Candidate C1 -- `radar list --layer <L>` (roadmap row 16), publishing the denominator it omits
    - Candidate B1 -- `radar list` reaches the published `document()` renderer, closing the last zero-byte verb (roadmap row 23)
    - Candidate B2 -- one `live_ids()` test helper, then a census brake scoped to its callers (roadmap row 28)
    - Candidate B3 -- the roadmap index/archive split, sized from where the bytes actually are (roadmap rows 64 and 70)
    winner: B1
    ship: PUSHED 920cb29
  iter-65
    lenses: narrative-and-docs, new-capability
    - Candidate A1 -- UNKNOWN acquired a second meaning in iteration 63 and no published document says so
    - Candidate A2 -- the contract's honesty rule requires `is open`, and the register's #2 record fails it
    - Candidate A3 -- the contract restates two counts it does not derive, both now wrong, and contradicts itself twenty lines later
    - Candidate B1 -- publish the distinct-SOURCE denominator that the corroboration rule already keys on
    - Candidate B2 -- evidence staleness, with the as-of input made explicit
    - Candidate B3 -- `radar list --layer L`, the filter row 16 deliberately deferred
    winner: B1
    ship: PUSHED fe59e55
  iter-64
    lenses: performance-and-throughput, narrative-and-docs
    - Candidate A -- memoise the file ENUMERATION for the life of a scan, and correct row 67's headline figure
    - Candidate B -- stop the content scan once its boolean is already decided (row 47, first bite only)
    - Candidate C -- a verb that needs no records still pays the full pydantic import: 100.7 ms of fixed startup, on every invocation
    - Candidate B1 -- the consumer contract restates a record count it does not derive, and it is now wrong by 60% (roadmap row 20)
    - Candidate B2 -- the README's confidence rule describes the pre-iteration-18 behaviour (roadmap row 49)
    - Candidate B3 -- iteration 63 changed what ABSENT and UNKNOWN MEAN, and no published document says so (no roadmap row yet)
    winner: B2
    ship: PUSHED c591b7e
  iter-63
    lenses: simplification-and-deletion, performance-and-throughput
    - Candidate A1 -- delete `MAX_SCAN_FILES`: a cap applied after the walk it claims to bound, which silently shrinks the scan domain
    - Candidate A2 -- delete `_TRACKED_CACHE`, so `checks.py` has ONE cache lifetime instead of two (roadmap row 43)
    - Candidate A3 -- retire `tools/check_locators.py`: one out-of-band network checker, not two
    - Candidate A -- one alternation pass per file instead of one pass per pattern
    - Candidate B -- memoise the enumeration per scan, like the read cache already does
    - Candidate C -- charge the register for its own scan cost (`scan --timing`)
    winner: A1
    ship: PUSHED bee84a0
  iter-62
    lenses: integration-and-adoption, simplification-and-deletion
    - Candidate A1 -- make the derived scores reachable without pydantic, so the one real consumer can read the ranking (roadmap row 33)
    - Candidate A2 -- an opt-in, floor-gated verdict exit code for `radar scan` (roadmap row 25)
    - Candidate A3 -- the scan document names an absolute machine path, so a committed scan is not portable (roadmap row 34)
    - Candidate B1 -- delete `taxonomy.layer_names()` and `gap_type_names()`, two public aliases nothing in production calls
    - Candidate B2 -- collapse FOUR locator predicates into one shared definition (roadmap row 57)
    - Candidate B3 -- `PRODUCT.md` is 8,705 chars past the roadmap wall and the breach grows every iteration (roadmap row 64)
    winner: A1
    ship: PUSHED 98be130
  iter-61
    lenses: hardening/DX, integration-and-adoption
    - Candidate A1 -- three literal iteration-number pins red the next ship commit, and the product's own tool says the document is CLEAN
    - Candidate A2 -- the ingest door admits the one pattern shape the suite forbids, so a research pass can red an unrelated future iteration
    - Candidate A3 -- the public-repo safety bar is prose in 19 files and an executable check over 2
    - Candidate B1 -- `radar prd` wraps its stories in `userStories`; the one declared consumer reads `stories`, so the hand-off answers `valid=False, total=0`
    - Candidate B2 -- `radar scan` finds three above-floor PRESENT gaps and exits 0, so a CI gate learns nothing from the exit code (roadmap row 25)
    - Candidate B3 -- `status` is OPTIONAL in our schema and REQUIRED by the declared consumer, so a schema-valid record can vanish from the only surface anything consumes
    winner: A1
    ship: REVERTED
  iter-60
    lenses: new-capability, hardening/DX -- iteration 60
    - A1 -- Evidence staleness: a record publishes the age of its newest citation
    - A2 -- The report publishes distinct SOURCE DOCUMENTS, not just a citation count
    - A3 -- `radar list --layer L`, with the count it excluded stated in the output
    - Candidate B1 -- `radar list` answers a zero-record register with zero bytes, while every sibling surface answers
    - Candidate B2 -- the ingest door admits the check-pattern shape the suite brakes, so bad data detonates later as a RED suite
    - Candidate B3 -- the locator resolver reports `0 broken` and exits 0 over locators it never checked
    winner: B1
    ship: REVERTED
  iter-31
    lenses: hardening/DX, integration-and-adoption
    - Candidate A1 -- The roadmap-ledger brake cannot fire until the commit it judges exists, so a forgotten row destroys an iteration instead of failing a check
    - Candidate A2 -- A brake against a closed-set live-register id census (row 28), plus the measurement showing both cheap versions of it are wrong
    - Candidate A3 -- `checks._TRACKED_CACHE` is process-lifetime in the one module that argues against process-lifetime caches (row 43)
    - Candidate B1 -- `radar prd` output is `valid=False` to the declared consumer's prd reader, over one wrapper key
    - Candidate B2 -- `radar scan` exits 0 while reporting PRESENT findings, and exit 1 is already reserved for it
    - Candidate B3 -- the one wired consumer cannot reach `priority` at all, and its ordering agrees with ours only because of its layer filter
    winner: B1
    ship: PUSHED 60a0fce
  iter-30
    lenses: new-capability, hardening/DX
    - Candidate A1 -- `radar report --as-of DATE` flags a record whose newest citation is older than N months
    - Candidate A2 -- a source-independence view: publish the distinct-source count the corroboration rule already keys on
    - Candidate A3 -- `radar scan` gains an opt-in, floor-gated non-zero exit code
    - Candidate B1 -- `_iter_walked` gains the escaping-symlink containment `_iter_tracked` already has
    - Candidate B2 -- the public-repo safety bar becomes one derived brake instead of 19 prose claims
    - Candidate B3 -- a suite brake against a closed-set live-register id census
    winner: B1
    ship: REVERTED
  iter-29
    lenses: narrative-and-docs, new-capability -- iteration 29
    - Candidate A1 -- the fence iteration 28 added says the loader accepts it as a check; measured, the loader refuses it twice
    - Candidate A2 -- the contract tells a gate to require `open`, and two of the register's top four are `partially-addressed` (row 39)
    - Candidate A3 -- delete the restated register count from the machine-consumer contract (row 20)
    - Candidate B1 -- a derived review-due axis: how old is each record's newest citation, measured against the register's own clock
    - Candidate B2 -- `radar show` states whether the gap is DETECTABLE, and how
    - Candidate B3 -- publish the DISTINCT-SOURCE count wherever the citation count is already published
    winner: B2
    ship: PUSHED 813038f
  iter-28
    lenses: performance-and-throughput, narrative-and-docs
    - Candidate A1 -- memoise file selection for the duration of one scan
    - Candidate A2 -- a necessary-literal prefilter before the regex pass
    - Candidate A3 -- stop paying a 126 ms pydantic import on invocations that never touch a model
    - Candidate B1 -- the research contract documents a rule shape the loader REJECTS, so a candidate written exactly to spec dies at the door
    - Candidate B2 -- the machine-consumer contract restates a register count, is wrong by six records, and the row-30 oracle is structurally blind to it
    - Candidate B3 -- the contract's honesty rule tells a gate to require `open`, and two of the register's top four are `partially-addressed`
    winner: B1
    ship: PUSHED 2cb1c2f
  iter-27
    lenses: simplification-and-deletion, performance-and-throughput
    - Candidate A1 -- One match stage: the two `iter_files` branches stop carrying two copies of the loop the function already documents as shared
    - Candidate A2 -- One record slug, not two: `prd._slug` and `promote._slug` disagree on all 16 live titles
    - Candidate A3 -- Delete `MAX_SCAN_FILES`: a bound applied after the work it claims to bound, which silently drops files from a sorted list
    - Candidate B1 -- one register pattern is 57% of the whole scan, and its leading `[\w/.-]*` is provably free
    - Candidate B2 -- resolve each (globs, exclude_tests) file list once per scan
    winner: B1
    ship: PUSHED 23f9405
  iter-26
    lenses: integration-and-adoption, simplification-and-deletion
    - Candidate A1 -- `radar list --json` carries the below-floor prescription a gate can assert
    - Candidate A2 -- `radar scan` gains the opt-in, floor-gated verdict exit code that iteration 25 pre-reserved
    - Candidate A3 -- the scan document's `target` is portable, so a scan artifact can be committed and diffed
    - Candidate B1 -- delete the second glob dialect: `_iter_walked` matches with `_glob_regex` instead of `Path.glob`
    - Candidate B2 -- delete one of the two slug dialects, so the register has one filename convention
    - Candidate B3 -- one membership rule for four closed vocabularies, and one way to name one
    winner: B1
    ship: PUSHED 7570c39
  iter-25
    lenses: hardening/DX -- iteration 25, integration-and-adoption -- iteration 25
    - Candidate A1 -- the CLI's published error contract does not survive a reader that stops reading
    - Candidate A2 -- the tracked-set cache outlives the scan it belongs to (roadmap row 43)
    - Candidate A3 -- an UNREADABLE register is reported as an EMPTY register
    - Candidate B1 -- a scan that finds three above-floor PRESENT gaps exits 0, so nothing but a JSON parser can consume it (roadmap row 25)
    - Candidate B2 -- the `prd.json` payload is the vision's whole bridge and no document lists a single one of its keys
    - Candidate B3 -- the below-floor prescription reaches the human table and not the machine payload (roadmap row 21)
    winner: A1
    ship: PUSHED 13ed4c9
  iter-24
    lenses: new-capability, hardening/DX
    - Candidate A -- `radar show` states whether the gap is DETECTABLE, and how
    - Candidate B -- evidence staleness: surface how old a record's newest citation is
    - Candidate C -- publish the DISTINCT-SOURCE count, not just the citation count
    - Candidate B1 -- `Evidence.locator` gains the validator its twin `quote` already has (row 44)
    - Candidate B2 -- the tracked-file memo moves into the scan scope that already exists (row 43)
    - Candidate B3 -- the research contract's rule-kind sentence is wrong, and the brake row 38 proposes cannot see it (row 38)
    winner: B1
    ship: PUSHED 2389ba8
  iter-23
    lenses: narrative-and-docs, new-capability
    - Candidate A1 -- the research contract documents a rule shape the schema gate REJECTS, and the gate still exits 0
    - Candidate A2 -- the front door still publishes the pre-iteration-18 confidence rule, and the consumer contract publishes the corrected one
    - Candidate A3 -- the stable-surface table marks `radar prd --gap` REQUIRED, it is optional, and the row-30 oracle is provably blind to the difference
    - Candidate B1 -- `radar prd` throws away the two-sided fixtures the register already holds, so its first story asks a build loop to invent the reproduction the register could hand it
    - Candidate B2 -- 15 of the register's 41 citations re-use a locator already cited elsewhere, and no surface names a source that three records depend on
    - Candidate B3 -- `radar list --layer L`, the product's first omission mechanism, with the omission counted out loud
    winner: B1
    ship: PUSHED 6a9e175
  iter-22
    lenses: performance-and-throughput, narrative-and-docs
    - Candidate A1 -- reject a file before the regex runs, using literals the pattern itself requires
    - Candidate B1 -- memoise the target file enumeration for the life of one scan
    - Candidate C1 -- stop paying pydantic's import on verbs that load no records
    - Candidate B1 -- README states the pre-iteration-18 corroboration rule, so the front door and the consumer contract now disagree about the one invariant VISION.md protects
    - Candidate B2 -- the stable-surface table's `<>` versus `[]` notation carries no meaning, and none of the six real defaults is published
    - Candidate B3 -- the research spec's self-verify step cannot tell "my candidate was accepted" from "the gate never saw my file"
    winner: B3
    ship: PUSHED 57c0407
  iter-21
    lenses: simplification-and-deletion, performance-and-throughput
    - Candidate A1 -- the `taxonomy` verb hand-rolls the one-newline tail, and the row-32 brake is structurally blind to it
    - Candidate A2 -- one JSON tail, not three, and `sort_keys=False` is a no-op spelled three times
    - Candidate A3 -- the consumer contract re-enumerates the promote gate's refusal rules, so the document carries a second copy of a rule `tools/promote.py` owns
    - Candidate B1 -- `content_absent` stops at the first hitting file
    - Candidate B2 -- a boolean-only context stops at the first hit (`applies_when`, `not`)
    - Candidate B3 -- resolve each `(globs, exclude_tests)` file list once per scan
    winner: A1
    ship: PUSHED 7c09e77
  iter-20
    lenses: integration-and-adoption (iteration 20), simplification-and-deletion (iteration 20)
    - Candidate A1 -- the only surface a live consumer reads is the record file, and the contract never mentions it
    - Candidate A2 -- `radar scan` spends the one universal integration surface on nothing (roadmap row 25)
    - Candidate A3 -- the derived scores are unreachable without pydantic, and the consumer has now SHIPPED the workaround (roadmap row 33)
    - Candidate B1 -- two caps on "locations reported per rule": one named constant and one magic `10`
    - Candidate B2 -- `taxonomy.gap_type_names()` is a dead public accessor; its sibling is called only by tests
    - Candidate B3 -- roadmap row 20: DELETE the restated seed-record count, do not correct it
    winner: A1
    ship: PUSHED 707bdff
  iter-19
    lenses: hardening/DX, integration-and-adoption
    - Candidate A1 -- `Evidence.locator` has no validator, so a citation nobody can check passes `radar validate`
    - Candidate A2 -- `_TRACKED_CACHE` is process-lifetime, inside the one module that argues against process-lifetime caches
    - Candidate A3 -- bare `radar` writes 923 bytes of help to STDOUT and exits 0
    - Candidate B1 -- `radar scan` reports a clean target when the register is EMPTY, on the one verb the consumer contract points a CI gate at
    - Candidate B2 -- the below-floor promotion prescription reaches ONLY a human markdown table, so a gate must scrape prose to read it
    - Candidate B3 -- `radar scan` publishes an absolute machine path, so the same scan of the same target is not the same document on two machines
    winner: B1
    ship: PUSHED a152804
  iter-18
    lenses: new-capability, hardening/DX
    - Candidate A1 -- `radar show` never shows the check, so the register's deep view cannot say whether a record is detectable at all
    - Candidate A2 -- one source cited under two class labels earns a corroboration point, so a record can lift its own confidence without new evidence
    - Candidate A3 -- evidence staleness measured against the register's own newest citation, so the age is derived and needs no clock
    - Candidate B1 -- four live-register content premises keep the iteration-09 landmine armed, and row 28's brake as written cannot see them
    - Candidate B2 -- the quote verifier passes an unbounded fabricated tail and exits 0, and it has no test at all
    - Candidate B3 -- the suite's own PASS marker is suppressible: addopts carries `-q`, so any caller adding `-q` composes to `-qq` and the summary line vanishes while the exit code stays 0
    winner: A2
    ship: PUSHED 2ccba93
  iter-17
    lenses: narrative-and-docs, new-capability
    - Candidate A1 -- the research pass's own spec documents the `not` combinator with the wrong key, and the register disproves it
    - Candidate A2 -- the consumer contract's honesty gate says a cited gap must be "open"; the register's number-two record is `partially-addressed`
    - Candidate A3 -- roadmap row 20, sixth nomination, and the defect that is NOT the stale count
    - Candidate B1 -- `radar report` names every layer in the taxonomy, so an unexamined layer stops being invisible
    - Candidate B2 -- evidence staleness as a derived age with an explicit `--as-of`, and no wall clock
    - Candidate B3 -- overlap detection keyed on shared citations, because the roadmap's title-token mechanism is measurably dead
    winner: B1
    ship: PUSHED be89396
  iter-16
    lenses: performance-and-throughput (iter 16), narrative-and-docs (iter 16)
    - Candidate A1 -- one register pattern is 39% of all regex time, and 7.4x of it is provably free
    - Candidate A2 -- the per-scan memo covers file CONTENT but not the PATH FACTS around it
    - Candidate A3 -- the register cannot see the cost of its own patterns
    - Candidate B1 -- the consumer contract advertises a ninth verb that has no roadmap row, no owner and no code
    - Candidate B2 -- the contract's two restated register counts go, and the brake distinguishes the two kinds of restated number
    - Candidate B3 -- the pydantic-free import surface gets written down BEFORE row 33 gets a line of code
    winner: B1
    ship: PUSHED 2ddb360
  iter-15
    lenses: simplification-and-deletion, performance-and-throughput
    - Candidate B1 -- one JSON document contract, not three
    - Candidate B2 -- one way to ask whether a rule matched, and `RuleHit.__bool__` goes
    - Candidate B3 -- the confidence floor default stops being declared four times
    - Candidate B1 -- scan-scoped read cache (roadmap row 29), with its ceiling corrected to 23%
    - Candidate B2 -- memoise the (pattern, file) decision, not just the file
    - Candidate B3 -- pending suite measurement
    winner: B1
    ship: PUSHED 62ab326
  iter-14
    lenses: integration-and-adoption (iteration 14)
    - Candidate A1 -- The derived scores are unreachable without installing pydantic, so the one real consumer re-implements the ranking and inverts it
    - Candidate A2 -- `radar scan` still reports a clean target over an empty register, and it is now the LAST verb that does (roadmap row 24)
    - Candidate A3 -- Scan output embeds an absolute machine path, so the artifact a consumer commits is neither portable nor byte-stable across machines
    - Candidate B1 -- `scan.py` stops carrying private copies of `render.py` document primitives
    - Candidate B2 -- the confidence floor default stops being spelled as an unnamed `2`
    - Candidate B3 -- `tools/check_locators.py` stops carrying a second register loader
    winner: B1
    ship: PUSHED 4c5968b
  iter-13
    lenses: hardening/DX, integration-and-adoption
    - Candidate A1 -- Derive the confidence-floor default from the scoring constant instead of hand-copying it
    - Candidate A2 -- One renderer contract test, enumerated from the module surface, that reds the suite when a new renderer arrives uncovered
    - Candidate A3 -- Settle the vacuous edge of the one-newline contract: `radar list` over a zero-record register writes zero bytes
    - Candidate B1 -- `scan --json` publishes the confidence floor it applied, and flags each finding against it
    - Candidate B2 -- `radar diff --json`: the contract's own non-regression mechanism has no machine surface
    - Candidate B3 -- `list --json` carries the below-floor prescription a gate can assert (roadmap row 21)
    winner: B1
    ship: PUSHED dc35e78
  iter-12
    lenses: new-capability, hardening/DX
    - Candidate A1 -- `radar coverage`: name the layers the register has never examined
    - Candidate B1 -- `radar list --layer L`, the product's first omission mechanism
    - Candidate C1 -- evidence staleness, flagged against an explicit `--as-of` date
    - Candidate A2 -- the quote verifier passes an unbounded fabricated tail and exits 0
    - Candidate B2 -- `radar scan` states how many records it applied, and the count is asserted as an identity
    - Candidate C2 -- `radar list` writes zero bytes over an empty register while its own `--json` twin writes a document
    winner: A2
    ship: PUSHED 6d0ec8b
  iter-11
    lenses: narrative-and-docs, new-capability
    - Candidate A -- roadmap row 20, reframed: the contract's Promise cells are structurally unchecked
    - Candidate B -- the published surface's third axis: four measured optionality disagreements, and two tracked docs contradicting each other
    - Candidate C -- the contract never says what `radar scan`'s exit code means, and a gate author's default guess is wrong
    - Candidate A1 -- `radar diff OLD NEW`: make an unattended research pass reviewable (roadmap row 12)
    - Candidate A2 -- the two AUTOMATIC prd paths stop building against a record the register itself calls addressed
    - Candidate A3 -- evidence staleness as a third axis, computed from an explicit `--as-of` (roadmap row 10)
    winner: A1
    ship: unknown
  iter-10
    lenses: performance-and-throughput (iteration 10), narrative-and-docs (iteration 10)
    - Candidate A -- `radar scan` reads each file once per scan (roadmap row 29)
    - Candidate B -- glob resolution is recomputed per rule
    - Candidate C -- the suite re-loads and re-validates the live register per test
    - Candidate B1 -- the consumer contract's record count decays by scope, not by arithmetic (roadmap row 20)
    - Candidate B2 -- the "stable surface" table is hand-copied, and 5 of its 7 rows omit a real flag
    - Candidate B3 -- two repos agree on `radar ingest`; neither roadmap has a row for it
    winner: B2
    ship: PUSHED 108bc65
  iter-09
    lenses: simplification-and-deletion, performance-and-throughput
    - Candidate A1 -- delete the live-register twin of a synthetic test that already proves the same thing
    - Candidate A2 -- one confidence-floor default, not three spellings; delete cli.py's two dead imports
    - Candidate A3 -- one document-terminator contract, not five implementations
    - Candidate B1 -- one read per file per scan: 173 MB decoded to cover a 2 MB repo
    - Candidate B2 -- the tracked set is re-projected to relative paths on every rule
    - Candidate B3 -- placeholder, being measured
    stubs: 1 of 6 candidate line(s) are write-early placeholders, not measured candidates
    winner: A1
    ship: PUSHED 1e00bfe
  iter-08
    lenses: integration-and-adoption (iteration 08), simplification-and-deletion (iteration 08)
    - Candidate A1 -- `radar scan` states the size of the register it applied, so a zero-record domain stops reading as a clean target
    - Candidate A2 -- `radar scan --gaps` stops defaulting to the current directory, the one verb whose register and target are different paths
    - Candidate A3 -- `radar list --json` carries the below-floor prescription and the strongest source class a gate can assert
    - B1 -- delete `taxonomy.layer_names()` and `taxonomy.gap_type_names()`, which nothing has ever called
    - B2 -- collapse `rank()` and `below_floor()` into one partition, so never-dropping a record stops being a coincidence
    - B3 -- delete `RuleHit.__bool__`, the dormant second way to ask the question the fail-open boundary turns on
    winner: B2
    ship: PUSHED 04b81e0
  iter-07
    lenses: hardening/DX, integration-and-adoption
    - Candidate A1 -- `strongest_source()` derived from the ladder, killing the alphabetical `min()`
    - Candidate A2 -- `radar scan` reports the size of the register it applied
    - Candidate A3 -- the CLI contract test derives its verb list from `build_parser()`
    - Candidate B1 -- commit the derived index as a file, so a consumer needs no install to read the register honestly
    - Candidate B2 -- `radar scan` gains an opt-in, floor-gated non-zero exit code
    - Candidate B3 -- `radar taxonomy` publishes the status vocabulary, and gains `--json`
    winner: A1
    ship: PUSHED a181ae8
  iter-06
    lenses: new-capability -- iteration 06, hardening/DX (iteration 06)
    - Candidate A1 -- the report's layer table drops every layer with zero records, so "never examined" is a thing the register cannot say
    - Candidate A2 -- the `status` lifecycle field is inert, so a gap the register itself calls addressed still ranks and can still be handed to a build loop
    - Candidate A3 -- a review-due axis: records whose newest citation has aged past a threshold, kept strictly out of confidence
    - B1 -- `radar validate` must fail when it examined zero records
    - B2 -- One ladder-order helper: "Strongest source" is currently sorted alphabetically
    - B3 -- Offline two-sided tests for the quote verifier, the one guard nothing tests
    winner: B1
    ship: PUSHED dc737f9
  iter-05
    lenses: narrative-and-docs, new-capability
    - A1 -- The contract a machine consumer reads still describes a ten-record register with nine checks; it is sixteen and fifteen (roadmap #20)
    - A2 -- The published verb table omits the exact flag the same document tells a CI gate to consume
    - A3 -- The README's coverage sentence is three layers stale, and the two layers that have never had a record are the fact worth stating
    - Candidate B1 -- the below-floor queue names the exact citation that would lift each record
    - Candidate B2 -- name the layers the register has never examined
    - Candidate B3 -- flag records whose newest citation has aged past a threshold
    winner: B1
    ship: PUSHED 60b2320
  iter-04
    lenses: performance-and-throughput, narrative-and-docs
    - Candidate A -- read each file at most once per scan
    - Candidate B -- resolve each distinct globset once per scan
    - Candidate C -- being measured
    - Candidate B1 -- the consumer contract tells a release gate the register has ten records; it has sixteen
    - Candidate B2 -- PRODUCT.md lost iteration 03, and still marks a shipped row as "currently landing"
    - Candidate B3 -- three documents rest on GAP-010 scoring confidence 1, and no test defends it
    stubs: 1 of 6 candidate line(s) are write-early placeholders, not measured candidates
    winner: B2
    ship: PUSHED b91ceef
  iter-03
    lenses: simplification-and-deletion, performance-and-throughput
    - Candidate A1 -- retire `tools/check_locators.py`: one out-of-band network checker, not two
    - Candidate A2 -- one confidence-floor default, not three spellings (and delete cli.py's two dead imports)
    - Candidate A3 -- one register fixture builder, not four; delete the pair whose bodies match
    - Candidate B1 -- scan globs 181,440 paths to read 222: drive the walk from the tracked set
    - Candidate B2 -- the same glob is re-walked 32 times in one scan; memoise per scan
    - Candidate B3 -- MAX_SCAN_FILES documents a bound the code does not enforce
    winner: B1
    ship: PUSHED f2ad079
  iter-02
    lenses: integration-and-adoption (iteration 02), simplification-and-deletion
    - Candidate A1 -- `radar scan --prd` hands a build loop a below-floor gap that `radar prd` refuses
    - Candidate A2 -- an empty or misdirected register reports health: `validate` prints OK on zero records
    - Candidate A3 -- `radar list --layer L`, the one flag the in-flight consumer contract names and the CLI does not have
    - Candidate B1 -- delete the code an AST census proves nothing calls
    - Candidate B2 -- one markdown document contract, not two, and the duplicate is the untested one
    - Candidate B3 -- one two-sided fixture proof, not two gates and three tree-builders
    winner: A1
    ship: PUSHED 4b7bba7
  iter-01
    lenses: hardening/DX -- iteration 01, integration-and-adoption (iteration 01)
    - Candidate A -- "Strongest source" is computed alphabetically, not from the evidence ladder
    - Candidate B -- the two-sided fixture proof exists three times and is reachable from none of them
    - Candidate C -- pin the renderer contract against a frozen fixture register (roadmap #8)
    - Candidate B1 -- `radar list` drops below-floor records and is missing both flags its own consumer contract publishes
    - Candidate B2 -- `radar scan` hands a CI gate no exit-code signal, so the only universal integration surface carries nothing
    - Candidate B3 -- scan output embeds an absolute machine path, so the artifact a consumer commits is not portable
    winner: B1
    ship: PUSHED c143c3b
266 scouted iterations
