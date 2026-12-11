# Consumer contract

What a build loop, CI job, or PM tool may rely on when it consumes this
register, and the two things it must never do with it. Written 2026-08-16, when
the first consumer (`agent-foundry`) was specced against it.

The consumer-side design lives with the consumer:
`agent-foundry/docs/INTEGRATION_AGENT_GAP_RADAR.md`.

## The stable surface

| Verb | Promise |
|---|---|
| `radar validate [<repo>] [--json]` | exit 0 when at least one record was examined AND every record parses and satisfies the schema; a domain holding zero records is exit 2, never a green pass. `--json` publishes the verdict as one stable object -- `valid`, `records`, `errors`, in that order -- where `records` counts the record files that parsed AND validated, and each element of `errors` carries `kind`, `file`, `loc`, `msg`, in that order. `kind` is one of the closed set `near-miss`, `invalid-json`, `duplicate-key`, `schema`, `duplicate-id`; `file` is a record file's basename or `null` for a register-level problem, never a path; `loc` is the dotted field path the `Error: ` line prints (`<record>` for a record-level schema error), `id` for a duplicated id, or `null`; `msg` is the clause text verbatim, pydantic's message for a schema error and the bare id for a duplicated one. One object per schema error, in the order of the `Error: ` line's clauses, which a refusal still writes to stderr byte-identically with exit 2. When no register could be examined -- not a directory, an unreadable directory, or zero records -- `--json` emits NO document: stdout is empty, so an empty stdout at exit 2 means not examined and a document at exit 2 means examined and invalid |
| `radar list [<repo>] [--json] [--floor N] [--layer L] [--match TEXT] [--near TEXT]` | every record, ranked first; below-floor records are DISPLAYED, flagged, never omitted. `--match TEXT` narrows the record DOMAIN, before the ranking and after `--layer`, to records whose `title`, `problem`, `symptom`, `why_now`, `existing`, `build_hypothesis` or `tags` contain TEXT as a case-folded LITERAL substring -- never a regex and with no word-boundary semantics, so `eval` also matches `retrieval`; evidence quotes are not searched. A matching below-floor record is still displayed and still flagged; no match is exit 0 and an empty document; a blank TEXT is exit 2 and an `Error: ` line, because an empty needle matches everything. Under `--json` a `match` key echoing TEXT is inserted directly after `layer` ONLY when the flag is given, so every document without it is byte-identical. `--near TEXT` takes a builder's free-text pitch and lists only the domain records -- after `--layer` and `--match` -- whose `title`, `problem` or `symptom` share at least one WORD with it, most shared words first, ties in the plain listing's order; a word is a case-folded run matching `[a-z][a-z0-9-]{2,}` that is not a stop word (`the`, `agent`, `tool`, ...), the same rule `tools/promote.py`'s lookalike advisory applies, and punctuation separates words. The overlap is a DISPLAY ORDER only: it never changes priority, confidence, `below_floor` or the floor, each listed line is byte-identical to its plain `list` line, and a below-floor record that shares words is still displayed and flagged, above any record sharing fewer. The records left out are COUNTED, never silently dropped: when K of them share no word, stderr carries exactly `Note: K record(s) share no word with --near and are not listed` (TEXT is never echoed), and no shared word at all is exit 0 and an empty document. A TEXT with no word under that rule -- blank, `the agent run`, `a b` -- is exit 2 and one `Error: --near ...` line, refused after the register is read so a register error is never masked. Under `--json` a `near` key echoing TEXT follows `match` (or `layer`), `counts` counts the LISTED records and gains `no_shared_word` last, and each record gains `shared_words` (its shared words, sorted) last; without the flag every document is byte-identical. `--layer` narrows the record DOMAIN to one layer of the closed taxonomy before the ranking is computed, so a below-floor record in that layer is still displayed and still flagged, and one document per layer concatenates to exactly the unfiltered listing -- the filter partitions the register, it does not sample it. `--layer` may be repeated: the record DOMAIN is then the UNION of the named layers, ranked ONCE by the same rule, so the listing holds exactly the unfiltered listing's records in those layers, in the same order, and a below-floor record in any of them is still displayed and still flagged; repeating one value is byte-identical to giving it once, and argv order never moves a byte. A value outside the vocabulary `radar taxonomy` publishes is exit 2 and an `Error: ` line naming every accepted value, never an empty document, because an empty answer to a typo is indistinguishable from a layer that genuinely holds no record -- which is itself exit 0 and an empty document. `--json` publishes the same records as a stable object -- `confidence_floor`, `layer`, `counts`, `records` -- where `layer` echoes the `--layer` argument as a string or `null` when no layer filter is active, or is an array of the distinct named layers in the taxonomy order `radar taxonomy` publishes when two or more distinct layers are given, and where each record carries `gap_id`, `title`, `layer`, `gap_type`, `status`, `priority`, `confidence`, `below_floor`, `strongest_source`, `needs`, in that order. The last two are DERIVED from the evidence ladder and are never asserted by a record author, which makes the ladder itself machine-readable rather than only its result: `strongest_source` is the `source_class` of the record's best citation ranked by ladder RUNG and never alphabetically, published for EVERY record, so a consumer can read what the `confidence` integer was derived FROM; `needs` is the research prescription -- the cheapest source classes a single further citation could belong to that would lift the record to the floor this invocation APPLIED, in ladder order, strongest rung first, with `model-output` never offered because evidence that is exclusively model-output scores 0 and so can lift nothing. `needs` is `null` if and only if `below_floor` is false, and an array if and only if `below_floor` is true; neither key is ever omitted, so a gate asserts both halves instead of inferring one from an absence. An EMPTY array is an answer and not a missing one -- it means no single citation of any class reaches that floor -- and above the floor the question does not apply, which is what `null` says, because naming a class there would read as a prescription for a record that needs nothing |
| `radar show <ID> [<repo>] [--json]` | the full brief for one gap, markdown. `--json` publishes the same record as a stable object with top-level keys `gap_id`, `title`, `layer`, `gap_type`, `status`, `priority`, `confidence`, `below_floor`, `strongest_source`, `problem`, `symptom`, `why_now`, `existing`, `build_hypothesis`, `tags`, `evidence`, `check`, in that order. `below_floor` is derived from the register's default confidence floor, the same one the markdown brief's retraction annotation uses. `strongest_source` is the `source_class` of the record's best citation ranked by ladder rung, matching `list --json`'s derivation. `evidence` is an array where each element carries `source_class`, `title`, `locator`, `date`, `quote`, `confidence_without`, in that order -- the full ladder with the retraction counterfactual per citation, so a machine consumer reads the same derivation the markdown brief's per-citation line publishes. `check` is `null` when the record declares no check, else an object with `id`, `detectability`, `rules`, in that order; `detectability` is the same derived value (`automated`, `manual`) that `prd`'s `sourceGap.check.detectability` carries, and `rules` lists each declared rule slot as an object with `slot`, `kind`, in the fixed slot order `applies_when`, `present_when`, `mitigated_when` -- the same slots the markdown brief's `- Rules declared:` line names, so a non-empty `rules` never implies `automated`. Without `--json` the document is byte-identical to what it has always been |
| `radar report [<repo>] [--floor N] [--layer L] [--match TEXT]` | the whole register as a human brief. `--layer` narrows the record DOMAIN to one layer of the closed taxonomy before the ranking is computed, so a below-floor record in that layer is still displayed and still flagged, and one document per layer concatenates to exactly the unfiltered report -- the filter partitions the register, it does not sample it. `--layer` takes ONE value here: two distinct values are exit 2 with an empty stdout (`Error: --layer takes one value for radar report; only radar list accepts it repeated (got: <the distinct values in argv order>)`), refused before the register is read, while a repeated SAME value is byte-identical to giving it once. A value outside the vocabulary `radar taxonomy` publishes is exit 2 and an `Error: ` line naming every accepted value, never an empty document. The By-layer section lists every layer in the closed taxonomy including zeros, so under `--layer` the filtered layer shows its count and all others show zero. `--match TEXT` narrows the record DOMAIN with the same rule `radar list --match` applies, after `--layer` and before the ranking, so every section is computed over exactly the records `radar list` shows under the same flags and a matching below-floor record still appears under `## Below confidence floor`; a blank TEXT is exit 2 and an `Error: ` line, and a TEXT no record contains is an exit-0 document reading `Records: 0` |
| `radar prd [<repo>] [--gap <ID>] [--floor N] [--project NAME] [--with-fixtures] [--layer L] [--match TEXT] [--after FILE] [--from-scan DOC] [--near TEXT]` | a build-loop `prd.json` whose FIRST story reproduces the gap as a failing test. `--after FILE` reads back a prd document the consuming loop finished: when every story reads `passes: true` (a JSON boolean), its `sourceGap.id` is left out of the ranked citable selection -- after `--layer`/`--match` and the citable filter, before the floor -- the next gap is emitted, and one `Note: skipped <ID> -- FILE reports N/N stories pass; the register still records it as <status>` line goes to stderr; a hand-off with any story still pending is refused (exit 2, `Error: hand-off not finished: P/N stories pass (pending: <ids>)`), as is a FILE that is not a prd document -- one the OS will not hand over, including a missing path or a non-regular file (`Error: --after FILE: cannot read the file (<reason>)`), content that is not valid JSON (`Error: --after FILE: not valid JSON (<detail>)`), a top level that is not an object (`Error: --after FILE: the top level is not a JSON object`), or a malformed `sourceGap` or `stories` -- or whose `sourceGap.id` is not in the register, and `--after` beside `--gap` is exit 2. `--after` may be repeated, once per finished hand-off: each finished FILE's gap is skipped, with one `Note:` line per FILE in argv order, and any pending FILE refuses the whole invocation (as does any FILE that is not a prd document or names an id outside the register), so the selection never honours only some of the hand-offs. It changes SELECTION only: no record and no status is changed, and `list`, `report` and `show` still display the gap as it is recorded. `--layer` takes ONE value here: two distinct values are exit 2 with an empty stdout (`Error: --layer takes one value for radar prd; only radar list accepts it repeated (got: <the distinct values in argv order>)`), refused before the register is read, while a repeated SAME value is byte-identical to giving it once. `--layer` and `--match` narrow the record DOMAIN with the same rules `radar list` applies, before the citable filter and the floor, so the selected record is the first ranked citable row `radar list` shows under the same flags; a narrowed domain holding zero records is exit 2 (`Error: no gap record matches <flags>`), and either flag beside `--gap` is exit 2, because a hand-picked id and a filter contradict each other. `--with-fixtures` is OPT-IN and APPENDS the reproduction sample's file CONTENTS to the `reproductionSample` object the default arm already carries -- one `{relative path: content}` object per side, name-sorted, bytes verbatim -- so a consumer that cannot read this register's own record files receives the sample rather than a pointer to it. Without the flag the document is byte-identical to what it has always been, including the US-001 criterion, which names the record glob on the default arm and the inlined key path on the flagged one: the instruction is derived from the payload, so a loop is never sent to another repo for bytes it was handed. `radar scan --prd` deliberately has no such flag; it emits the default arm, and the two documents stay byte-comparable on the five prd keys -- `scan --prd` then appends a sixth top-level key, `finding`, last, documented in the `radar scan` section below. `--from-scan DOC` builds that same hand-off from a committed `scan --json` document instead of a second scan: stdout is byte-identical to what `scan --prd` prints, against the same register, for the tree DOC describes, with the same `--exclude` and `--name` DOC was written with (they carry through as the `finding`'s `exclude` and the `project`), and its `Note: skipped ...` stderr lines and refusals follow the same selection. DOC supplies only the target's evidence -- each finding's `gap_id`, `verdict` and `locations`, plus `target_name` and the `exclude` globs -- read by the reader `scan --baseline` and `diff` use, so a missing path, a directory, non-JSON, an object without the scan-document keys or a repeated `gap_id` is exit 2 with their sentences (`Error: not a file: DOC`, `Error: not a scan document: DOC`); `confidence`, `below_floor`, priority and status are re-derived from the register at the `--floor` in force (default 2), and the floor DOC was written under is never read, so an edited `confidence` in DOC cannot select a below-floor gap. The target is never read. A finding whose `gap_id` the register does not hold is exit 2 naming the id (`Error: --from-scan DOC: the scan document has a finding for <ID>, which the register does not hold; ...`), a DOC with no selectable PRESENT finding is exit 2 exactly where `scan --prd` refuses, and `--from-scan` beside `--gap`, `--layer`, `--match`, `--after`, `--project`, `--with-fixtures` or `--near` is exit 2 (`Error: --from-scan cannot be combined with <flag>: ...`). `--near TEXT` selects the FIRST row of `radar list --near TEXT --json` under the same `--floor`, `--layer` and `--match` whose `below_floor` is false, whose status is not terminal and that no `--after` FILE finished, and emits exactly the `radar prd --gap <that ID>` document; a TEXT with no matchable word is exit 2 (`Error: --near needs TEXT with at least one word to match ...; omit the flag to select from every record`), a TEXT sharing no word with any above-floor selectable gap is exit 2 (`Error: no gap that clears the confidence floor N shares a word with --near`) rather than a fallback to the top gap, and `--near` beside `--gap` is exit 2 |
| `radar scan <target> [--gaps R] [--layer L] [--gap <ID>] [--match TEXT] [--json] [--floor N] [--prd] [--exit-code] [--baseline BASELINE] [--name NAME] [--exclude GLOB] [--closes FILE]` | applies every register check to a concrete repo: PRESENT / ABSENT / NOT_APPLICABLE / MANUAL / UNKNOWN per gap, with file:line locators. `--layer` narrows the record DOMAIN to one layer of the closed taxonomy before the checks run, so only records in that layer are applied to the target and a below-floor record in that layer is still displayed; a value outside the vocabulary `radar taxonomy` publishes is exit 2 and an `Error: ` line naming every accepted value; `--layer` composes with `--gap`: if the named gap is not in the named layer the domain is empty and the scan applies zero records. `--layer` takes ONE value here: two distinct values are exit 2 with an empty stdout (`Error: --layer takes one value for radar scan; only radar list accepts it repeated (got: <the distinct values in argv order>)`), refused before the register or the target is read, while a repeated SAME value is byte-identical to giving it once. `--match TEXT` narrows the record DOMAIN with exactly the rule `radar list --match` applies (a case-folded literal substring over the same prose fields), composing as an AND after `--gap` and `--layer`, so `Register records applied:` counts only matching records and a matching below-floor record is still displayed; a blank TEXT is exit 2 (`Error: --match needs non-blank TEXT; omit the flag to scan every record`), and `--json` gains a `"match"` key directly after `"layer"` ONLY when the flag is given, so every document without it is byte-identical. `--json`'s payload gains a `"layer"` top-level key echoing the argument as a string or `null` when absent; `--prd` emits a prd.json for the worst PRESENT finding whose confidence clears the register floor, names each skipped below-floor finding on stderr, and exits 2 if none clears; it also skips, at selection, every finding whose gap carries a terminal status (one `Note: skipped <ID> (priority P, status S) -- a terminal status; the work is already done.` line each on stderr, in rank order with the below-floor lines), and when every PRESENT finding is terminal it exits 2 with an `Error: ` line naming each one and suggests no `radar prd --gap`, because that verb refuses a terminal record too -- while `--exit-code` still counts terminal findings, so a register edit never makes a target that exhibits the pattern read as healthy; `--exit-code` leaves the document byte-identical whenever it verdicts and moves the ANSWER into the exit status instead -- 1 when this target has at least one PRESENT finding that clears the floor, 0 when it has none, 2 when the scan applied zero records and so verdicted nothing. The two flags are mutually exclusive: both are floor-gated verdict surfaces, and they answer the same question with opposite codes. `--floor N` sets the floor all three floor-reading surfaces apply -- `--prd`'s selection and the floor its `Note:` and refusal lines name, `--exit-code`'s verdict, and the `confidence_floor` / `below_floor` fields `--json` publishes -- defaulting to the register floor, so every documented invocation without it is byte-identical to what it was. It gates VERDICTS only: the markdown document and the `findings` array are the same records in the same order at every floor, because a below-floor record is DISPLAYED and never dropped. `--gap` narrows the record DOMAIN to the single named record BEFORE the checks run, so `Register records applied:` reads `1` and the one finding is byte-for-byte the finding the unnarrowed scan reports for that id -- the flag changes what was ASKED, never a verdict, a confidence or the floor. Note the one-character distinction from `--gaps`, which is the register LOCATION: `--gap` is a record id, an unknown one is exit 2, and it is never a shorthand for the other. Over that one-record domain `--exit-code` refuses (exit 2) where an unnarrowed scan would answer `0`, whenever the selected record reached no automated verdict -- `MANUAL`, `UNKNOWN`, or no check at all -- because a domain of one applies 1 record even when nothing was decided, and `0` is published as an ANSWER. `--baseline BASELINE` names a prior `scan --json` document of the SAME target and is accepted only beside `--exit-code` (exit 2 otherwise, because a baseline only changes the verdict): the verdict is then `1` only when a PRESENT finding that clears the floor is not PRESENT in the baseline -- at ANY confidence the baseline recorded, so raising the floor between two scans cannot make an old finding new -- and `0` when every such finding was carried or has since been fixed. The markdown document gains EXACTLY one line, directly after `Gaps with no check yet: N`: `Baseline: <path as typed> -- carried PRESENT: K; new above-floor PRESENT: M (<ids ascending, or none>); scanned by the baseline: R (<ids ascending, or none>); unscanned by the baseline: U (<ids ascending, or none>); no longer PRESENT: F (<id VERDICT pairs ascending, or none>)`, where R + U = M partitions the new ids by what the baseline knew of them: `scanned` means the baseline holds a finding for the id at a verdict other than PRESENT, so the target (or the record's check) moved and the remedy is to fix the target; `unscanned` means the baseline holds NO finding for the id -- a baseline written before the record joined the register, or with `--gap` -- so the remedy is to re-baseline, not to hunt a regression in the target. The last clause names each id the baseline recorded PRESENT whose finding in THIS scan is not PRESENT, paired with its current verdict (`GAP-X ABSENT`, `GAP-Y NOT_APPLICABLE`, joined by `, `): only `ABSENT` means a mitigation was positively found, while `NOT_APPLICABLE`, `MANUAL` or `UNKNOWN` means the gap is no longer reported, not that it was fixed; a baseline id with no finding in this scan (narrowed by `--gap`, `--layer` or `--match`, or a record that left the register) is not listed, because a gap that was not scanned was not closed, and the clause never moves the exit code. Both kinds exit 1, because a narrowed baseline must never pass a full scan; the `--json` payload differs from the same invocation without the flag ONLY in its `baseline` key, which carries the same partition as that line. A baseline that is not a file -- missing, a directory, a FIFO or a symlink loop (`Error: not a file: <path>`) -- a regular file the OS refuses to open or name, such as permission denied or an over-long name (`Error: cannot read the file (<reason>): <path>`), readable content that is ONLY not a scan document -- not JSON, not an object, no `target_name` or `findings`, or a repeated key (`Error: not a scan document: <path>`) -- or one whose `target_name` is not this target's (`Error: baseline target mismatch: ...`), or one whose `exclude` globs -- none when the document has no `exclude` key -- are not, as a set, this scan's `--exclude` globs (`Error: baseline exclude mismatch: ...`), because a scan that stopped reading the code a gap lives in would otherwise read that gap as no longer PRESENT, is exit 2 with an empty stdout, and the zero-records refusal still fires before the baseline is read. Over the whole register `--exit-code` exits `2` instead of `0` when any finding that clears the floor is `UNKNOWN`, because a scan that could not read or reach the files a check needed has no verdict to report; `MANUAL` and no-check records do not trigger it, `1` still wins over it, and it is decided after the baseline step, so a baseline can never certify an `UNKNOWN` as clean. `--exit-code` with a `--floor` above `5`, the highest confidence the evidence ladder can derive, is exit 2 with an empty stdout (`Error: --floor N exceeds the highest confidence the evidence ladder can derive (5), ...`), refused before any directory is read, because no finding can clear such a floor and the gate could never fail; every other surface still accepts any floor, and a floor of 5 or less is unchanged. `--name NAME` sets the name the scan reports for its target -- the markdown heading, `--json`'s `target_name`, `--prd`'s `project`, and the name the `--baseline` mismatch check compares -- and never the `target` echo or the `Target:` line, which still carry the caller's spelling; without it that name is the target directory's base name, byte-for-byte as before. Pass the same `--name` when writing the baseline and when gating, so a CI checkout whose directory the runner named differently still gates against it; it only renames and never waives the check, so two different effective names are still refused as a mismatch. A NAME that is empty, has leading or trailing whitespace, or is not printable is exit 2 with an empty stdout (`Error: --name needs a non-blank printable NAME with no leading or trailing whitespace; omit the flag to use the target's directory name`). `--exclude GLOB` (repeatable) leaves every target file whose target-relative path matches one of the globs -- the register's own full-match glob dialect, so `vendor/**` covers everything below `vendor/` -- out of every check rule, so a committed vendored copy can neither mitigate nor exhibit a gap; without the flag every document is byte-identical. The exclusion is DISPLAYED, never silent: `--json` gains an `"exclude"` key directly before `"records_applied"` holding `globs` (sorted, deduplicated) and `files` (how many enumerated target files they removed), and the markdown gains one ``Excluded: `<glob>`, ... -- N target file(s) not scanned`` line directly after `Target:`; a glob that matches nothing is displayed with `0`, not refused. A blank GLOB is exit 2 with an empty stdout (`Error: --exclude needs a non-blank GLOB; omit the flag to scan every file`), refused before any directory is read, and globs that match every file of a non-empty target are exit 2 on every surface (`Error: --exclude matched every file in the target (all N file(s)); nothing is left to scan`), because a scan of nothing would verdict every gap NOT_APPLICABLE. A target file that is radar's OWN scan output -- recognised by SHAPE, never by name: text that starts with `# Gap scan: `, whose second line is empty and whose third line starts with ``Target: ` ``, or a JSON object holding all of `target`, `target_name`, `confidence_floor`, `records_applied`, `counts`, `findings` and `baseline`; or the prd hand-off `radar prd` or `scan --prd` writes, which a build loop commits into the target it builds: a JSON object holding all of `project`, `branchName`, `description`, `sourceGap` and `stories` whose `sourceGap.id` is a gap id (`GAP-` and three digits), because the hand-off quotes the gap's own check -- is read by NO rule (`applies_when`, `present_when` or `mitigated_when`), because a committed baseline quotes the register's own vocabulary and is prose that never runs, so it can neither mitigate nor exhibit a gap; files `--exclude` removed are not judged and are counted under `exclude` only. The skip is DISPLAYED, never silent: `--json` gains a `"radar_documents"` key (the target-relative paths, ascending) after `"layer"` and any `"exclude"` and directly before `"records_applied"`, and the markdown gains one ``Radar documents: `<path>`, ... -- N target file(s) not scanned (radar's own output: scan documents and prd hand-offs)`` line after `Target:` and any `Excluded:` line; both are ABSENT when no such file exists, so the document of a target holding none is byte-identical, and a `--baseline` document carrying the key is still accepted. `--closes FILE` is the closure gate for a build loop that started from `radar prd` or `scan --prd`: it reads FILE as a prd document (the same reader `prd --after` uses) and narrows the record DOMAIN to its `sourceGap.id` exactly as `--gap` does, so stdout is byte-identical to `scan <target> --gap <sourceGap.id>` with the same `--json`, `--layer`, `--match`, `--name` and `--exclude`, and stderr is empty when it answers. The prd's `finding.exclude` globs -- which `scan --prd` writes only when that scan ran with `--exclude` -- are re-applied, unioned with any typed `--exclude`, so the gate never re-reads a file the scan that wrote the prd left out and the `Excluded:` line names them; a prd with no `finding.exclude` applies only the typed globs. `--closes` exits `0` ONLY when that gap scans `ABSENT`, the verdict the prd's `sourceGap.check.closure.verdict` names, because ABSENT is the only verdict that means a mitigation was positively found; it exits `1` while the gap still scans PRESENT, at any confidence, so `--floor` never moves its answer; and it exits `2` with an empty stdout for every other verdict -- `NOT_APPLICABLE` (the exhibiting code was deleted or renamed, which is not a fix), `MANUAL` or `UNKNOWN` -- with an `Error: --closes FILE: <ID> scans <VERDICT>, not ABSENT, ...` line, and when `--layer` or `--match` leaves the gap out of the domain. It also exits `2`, before the register or the target is read, for a FILE that is not a prd document (`Error: --closes FILE: <reason>`, the reasons `--after` publishes), for a prd whose `finding.exclude` is not a JSON list of non-blank strings (`Error: --closes FILE: finding.exclude is not a JSON list of non-blank glob strings, ...`), for a prd whose closure verdict is `null` or missing because its record declares no `mitigated_when` (`Error: --closes FILE: the prd's gap <ID> has no closure verdict a scan can decide ...`), and for a `sourceGap.id` the register does not carry (`Error: no such gap: <ID>`); and, before anything is read, beside `--prd`, `--exit-code`, `--gap` or `--baseline` (`Error: --closes cannot be combined with <flag>: ...`). Story `passes` flags are never read for the answer and the prd's `project` is never compared with the target's name, so a hand-off from `radar prd` (whose `project` defaults to `agent-gap-radar`) gates any target; nothing is written to the register |
| `radar diff <old> <new> [--json] [--exit-code]` | what changed between two register states: records added, records removed, and per-record changes across a CLOSED set of ten fields (`status`, `layer`, `gap_type`, `severity`, `frequency`, `tractability`, `priority`, `confidence`, citation count, `sources`). `sources` is the record's distinct source documents, normalised as `confidence` counts them (`#fragment` and trailing `/` dropped, case-folded), sorted and joined by `, `, so a swapped evidence basis is a change while a respelling of the same document or a reordering of citations is not. Free prose -- including a citation's `title`, `quote` and `date` text -- is never compared, so a rewording is not a change; both domain sizes are stated, so an emptied, moved or one-level-too-high side cannot read as "everything was added"; both paths are REQUIRED, so neither side can silently default to the caller's working directory; `priority` and `confidence` are reported as two separate lines and never blended. `--json` emits that same comparison as a stable object instead of the report, so the non-regression half of the gate rule below is ASSERTABLE rather than scraped: `counts.old` and `counts.new`, `added` and `removed` as `gap_id`/`title` entries in the order the report lists them, and per changed record only the fields that DIFFER, in that same closed order, carrying both sides exactly as they were compared. A last `ranking` key names the PRD target of each side -- the record bare `radar prd` builds from, derived as the rank-1 citable record at the default confidence floor -- and the report states it on the line after the domain sizes as `Top gap at the default floor (2): OLD -> NEW (changed).` or `Top gap at the default floor (2): TOP (unchanged).`, with `none` for a side bare `prd` would refuse. Its value carries `old_top` and `new_top` (a gap id or null) and `changed`, true exactly when the two differ; a moved top alone is not a regression for `--exit-code`. `priority` and `confidence` stay two distinct `field` entries there too, and no object at any depth carries a blended `score` key. `--exit-code` moves the NON-REGRESSION half of the gate rule below into the exit status, so a consumer no longer has to invent its own regression predicate over that object: **`1`** when the new state LOST ground -- a record the old side carried is gone, or a record's `status` moved OUT of `taxonomy.terminal_statuses()`, meaning a gap that was called done is open again -- **`0`** when neither happened, and **`2`** when the OLD side holds zero records, because an empty baseline makes every record read as ADDED and nothing as removed, which is a clean gate no pair earned. A record ADDED and a FALLING `confidence` or `priority` are deliberately NOT regressions: the register growing, and its evidence ladder being honestly re-scored after a source was voided, must never red a build. OPT-IN, and the document is byte-identical to the same invocation without the flag on BOTH surfaces -- stdout carries the report or the object exactly as before, stderr stays empty, and only the process's exit status changes. When BOTH arguments are regular files they are read as two `scan --json` documents of one target (by the same reader `scan --baseline` uses) and the report lists verdict transitions only, in three always-present sections sorted by gap id: `Verdict changed` (`GAP-ID: OLD -> NEW`), `Only in old` and `Only in new` (`GAP-ID: VERDICT`); `--json` emits `target_name`, `old` and `new` (each `path` as typed and its `findings` count), `changed` (`gap_id`/`old`/`new`), `only_in_old` and `only_in_new` (`gap_id`/`verdict`). No confidence floor is applied, so a below-floor finding is compared exactly as any other and never dropped. One regular file beside a non-file is refused (`not one of each`), as are two documents whose `target_name` differs (`scan target mismatch`), two whose `exclude` globs differ as a set (`scan exclude mismatch`, because a scan that stopped reading the code a gap lives in would otherwise show that gap's verdict as changed), a repeated gap id, and `--exit-code`, whose regression gate for a target stays `scan --exit-code --baseline` |
| `radar taxonomy [--json]` | the closed vocabularies -- layers, gap types, the evidence ladder with its weights, and record statuses. Sizes are deliberately not restated in this cell: a hand-maintained count of a machine-published vocabulary decays silently and then misleads with authority. `--json` publishes the same vocabularies as one stable object with six top-level keys, in order `layers`, `gap_types`, `source_classes`, `statuses`, `citable`, `terminal` -- name-to-gloss maps, ladder-ordered `name`/`weight` objects, and the two partition arrays -- read from the same `taxonomy` names the markdown reads, so the two surfaces cannot disagree |

In every invocation above, `[x]` means the CLI accepts the run WITHOUT `x` and
`<x>` means it refuses without it. The brackets are that argument's ARITY as
`build_parser()` reports it -- `action.required` for an option, `nargs` for a
positional -- and never advice: a cell that wants to discourage omitting an
optional argument says so in its Promise instead, because the bracketing is
asserted against the parser and a nudge spelled as arity reads to a machine
consumer as a demand the tool does not make.

A single-valued option typed twice with two distinct values is refused with exit 2 before anything is read; the same value typed twice is accepted and is byte-identical to typing it once.

Guarantees a consumer may build on: offline always (no network at runtime or in
tests); deterministic, byte-stable output; stdout carries only the document,
errors go to stderr prefixed `Error: ` with exit 2; the taxonomy is closed, so a
consumer may switch on a layer or gap-type string. That `Error: ` promise covers
a refusal the tool can explain in words, which is not the only way a run ends
non-zero -- the complete set is published under `## Exit codes` immediately below,
and a test asserts that table lists exactly the codes the CLI can return.

## Exit codes

| Code | When | What a consumer should do |
|---|---|---|
| `0` | the verb produced its document. Usage text reaches stdout only when a caller asks for it with `--help`; no verb answers `0` with a usage block in place of a document, and bare `radar` (no verb at all) refuses with `2` rather than printing help, so a `0` with usage on stdout can only ever be the `--help` the caller requested | read stdout |
| `1` | OPT-IN, and returned ONLY by a verb asked a verdict question: today `scan --exit-code` and `diff --exit-code`, the two halves of the one gate rule published under `## What a consumer must never do`, and `scan --closes`, the closure gate. From `scan`: the tool answered, and this target exhibits at least one PRESENT gap whose evidence clears the confidence floor; with `--baseline`, 1 means a PRESENT gap that clears the floor is not PRESENT in the baseline; with `--closes`, 1 means the prd's source gap still scans PRESENT at any confidence, and `--closes` answers `0` only for ABSENT. From `diff`: the new register state lost ground -- a record the old side carried is gone, or a gap that had reached a terminal status is open again. Neither is a failure: the tool answered, and the answer is bad news about the thing under test. On both, stdout carries the same document as the same invocation without the flag (for `--closes`, the `--gap <sourceGap.id>` document), and stderr is empty | fail the gate, then read stdout: for `scan`, the `## Actionable now` section (or `--json`'s `findings`) for which gaps and where; for `diff`, the `## Removed` section and the `status` lines under `## Changed` (or `--json`'s `removed` and `changed`) for what was lost |
| `2` | the tool refuses and says why: stderr's LAST non-empty line begins `Error: `, and stdout stays empty rather than half a document. `scan --gap <ID>` refuses here twice: for an id no register record carries (`Error: no such gap: <ID>`, the same sentence `prd --gap` produces for the same input), and -- with `--exit-code` -- when the ONE selected record reached no automated verdict, because over a one-record domain the zero-records refusal cannot fire and `0` would publish a clean gate the scan never earned; and `scan --exit-code` over the whole register refuses when no PRESENT finding clears the floor but some `UNKNOWN` finding does (`Error: N finding(s) at or above the confidence floor F reached no verdict (UNKNOWN): <ids>; ...`); and `scan --exit-code` refuses a `--floor` above 5, the ladder's ceiling (`Error: --floor N exceeds the highest confidence the evidence ladder can derive (5), ...`), because a gate no finding can fail is an off switch, not a threshold. Deliberately not promised as a SINGLE line: a structural refusal -- a missing verb (bare `radar` with no verb at all), a missing positional, an unknown verb, an unparseable flag value, an unrecognized option -- prints the `usage:` block ABOVE that line, because usage is the only place a caller learns the arity it got wrong. A strict prefix of a long flag (`--flo` for `--floor`, `--exit` for `--exit-code`) is a structural refusal of that last kind (`Error: unrecognized arguments: ...`, exit 2) on every verb; only the exact spellings in the table above are published, so a flag added later can never silently rebind a prefix a script already spells. The prefixed line is always the last one, and argparse's own `<prog>: error: ...` spelling never reaches stderr, so one deterministic line answers every exit-2 door | read stderr's LAST non-empty line -- it names the register, the path, the record or the argument at fault |
| `141` | the READER went away: stdout's pipe was closed, or the reader exited before the document finished. stderr is EMPTY and stdout is truncated, because nothing was wrong with the register | treat it as the consumer's own early exit, never as a defect here. It is the shell's 128+SIGPIPE, so head, grep -q and less see the code they already expect |

Every code `radar` can return is above, and nothing else. That table is the
contract and not a summary of one: a test reads it and asserts its backticked
integers EQUAL `cli.EXIT_CODES`, in BOTH directions, so a code the CLI gained but
the document omits fails, and so does a row for a code the CLI cannot produce. It
sits immediately under its heading on purpose -- the reader that checks it fails
closed on a table it cannot find, and prose between the two is enough to hide it.

Exit 1 was held unused and unlisted for one named purpose, and that purpose has
now arrived: it is the VERDICT code, which is why the row above describes a gate
result rather than a failure. It is shared by the two surfaces that answer the
two halves of the gate rule this document binds a consumer to -- `scan
--exit-code` for honesty (roadmap row 25) and `diff --exit-code` for
non-regression (row 131) -- and deliberately not split into a code per verb, so a
consumer running both writes one comparison against 1 rather than a table. The
non-regression half has a TARGET side as well as a register side: `diff
--exit-code` compares two register states and refuses a scan payload, so `scan
--exit-code --baseline <prior scan --json>` (row 139) is the half a consumer runs
against its own repository -- 1 only for an above-floor PRESENT gap the baseline
did not carry, so a backlog can be paid down under a green gate rather than
blocking adoption of it.

One property is shared and worth stating plainly, because a gate is built on it:
the code is OPT-IN on both, so no invocation that works today can start returning
it -- `scan` and `diff` without the flag still exit 0 whatever they find.

Each half then carries its own guard against reddening a build over honest work,
and neither guard is the other's. `scan --exit-code` is FLOOR-GATED, so a record
whose only evidence is model output can never turn a build red: below-floor
PRESENT findings still appear in the document, and they report 0. That floor rule
has one implementation, shared with `--prd`, so the two cannot disagree about one
target. `diff --exit-code` instead counts exactly two shapes as lost ground -- a
record REMOVED, and a `status` leaving `taxonomy.terminal_statuses()` -- so the
register growing a record, or re-scoring one DOWN after a source was voided,
reports 0. A falling `confidence` is the evidence ladder being honest, and a tool
that failed a build for it would teach a loop to stop re-scoring.

**A departing reader is never reported as this tool's error.** On 141 stderr
carries no `Error: ` line, no `BrokenPipeError` and no traceback. Getting that
right needed the guard to FLUSH stdout itself: a document smaller than the pipe
buffer sits in the text layer until interpreter shutdown, where a broken pipe is
past every handler and CPython answers with 120 plus an `Exception ignored on
flushing sys.stdout` line -- on the stderr this document promises carries only
`Error: `. The 141 path also points the process's stdout descriptor at the null
device, so that shutdown flush cannot re-raise.

## Defaults

| Verb | Argument | Default |
|---|---|---|
| `list` | `--floor` | `2` |
| `list` | `path` | `.` |
| `prd` | `--floor` | `2` |
| `prd` | `--project` | `agent-gap-radar` |
| `prd` | `path` | `.` |
| `report` | `--floor` | `2` |
| `report` | `path` | `.` |
| `scan` | `--floor` | `2` |
| `scan` | `--gaps` | `.` |
| `show` | `path` | `.` |
| `validate` | `path` | `.` |

Every value-bearing argument every VERB defaults is above, and nothing else.
Like `## Exit codes`, this table is the contract and not a summary of one: a
test reads it and asserts these triples EQUAL what `build_parser()` reports,
in BOTH directions, so a default the CLI gained but the document omits fails,
and so does a row for an argument the parser does not carry or a value it does
not use. It sits immediately under its heading for the same reason `## Exit
codes` does -- the reader fails closed on a table it cannot find, and prose
between the two is enough to hide it. Rows are sorted by verb then argument,
so a new default has exactly one correct place and arrives as a one-line diff.

The value published is the PARSER's, which is what an invocation WITHOUT the flag
actually meets: not a constant some module names, and not a count taken once and
remembered. Roadmap row 52 remembered six defaults from the iteration that
measured them; there are ten.

`--floor 2` is the row a gate should read first. The value is derived from the
evidence ladder: the ladder awards one point per independent citation (strongest
source weight as ceiling, plus one for a corroborating pair differing in both
class and source document), so floor 2 is the minimum that rules out a
single-source claim -- any two citations differing in class or source document
reach at least 2. Since `scan --floor` arrived it
decides three answers a consumer CONSUMES rather than displays: `--exit-code`'s
verdict, `--prd`'s selection, and the `confidence_floor` / `below_floor` fields
`--json` publishes. Until this table a consumer adopting that gate inherited the
threshold from nothing it could read, so it could not tell a floor this project
chose from one it had never been told about. The same `2` is `list` and `report`'s
ranking floor, where it only orders a document.

An argument is named the way the PARSER names it, because that is the only name
both sides of the assertion can join on. An option is its longest spelling
(`--floor`, never a short alias); a positional is its `dest` (`path`), which is
why this table says `path` where the stable surface says `<repo>`. That
consumer-facing spelling is prose inside a cell -- the surface table above is
where it belongs, and it is why requiredness there is matched by position rather
than by name.

Boolean flags are deliberately absent. Every one of them defaults to off, which
`[--json]` in the surface table already says, and rows of `False` would bury the
three values that actually vary. What a flag DOES when it is passed is its
Promise cell's job, not this table's.

## The record file surface

The register is files in git, and that is the feature -- so reading a record file
directly is a supported use of this project, not a bypass of the verbs above. It
is also what the one declared consumer actually does: `agent-foundry` reads
`<register>/gaps/*.json` as plain local JSON, with no subprocess, no `uv` on the
PATH and no import of this package, and it consumes none of the verbs, none of the
JSON payloads and no exit code. Until this section existed, every byte-stability
promise this document made was made about surfaces nothing consumed, and nothing
at all covered the surface that IS consumed.

**The guarantee, bounded exactly.** One record is one JSON object, stored at
`<register>/gaps/<ID>-<slug>.json`; the id is the file name's PREFIX, so a
consumer discovers records by globbing `gaps/*.json` -- which is what the declared
consumer does -- rather than by constructing a path from an id. A `GAP-*` entry
that contains `.json` but does not end in exactly `.json` (`.JSON`, `.json.bak`,
`.jsonc`) is refused by every verb with an `Error:` naming it, never skipped, so
that glob and `radar validate` always see the same record set. The key NAMES
listed below are not renamed and not removed without a Done-ledger row in
`PRODUCT.md`. New fields MAY be added at any time, and that is safe for a consumer
reading by key -- so what is frozen here is the documented subset's NAMES, not the
schema's growth. The two derived scores are deliberately NOT stored: `priority`
and `confidence` are computed from the stored integers and from the evidence
ladder, so a consumer that wants them either computes them the same way or reads
them from a verb, and the unblended invariant below binds the file exactly as it
binds the CLI.

**The shape is closed.** Both models are declared `extra="forbid"`, so a record
carrying a key this section does not list fails `radar validate` instead of
reaching a reader. A consumer may therefore treat an unrecognised key as a defect
in the register rather than as data it has to tolerate.

### Gap record keys

| Key | Required | Type | What it holds |
|---|---|---|---|
| `id` | yes | string | `GAP-000`-shaped identity, unique in the register, and the PREFIX of the record's file name |
| `title` | yes | string | one line, the gap named as a reader would refer to it |
| `layer` | yes | string | where in an agent stack the gap lives; a closed vocabulary, so a consumer may switch on it |
| `gap_type` | yes | string | what kind of gap it is; a closed vocabulary, so a consumer may switch on it |
| `status` | no | string | a closed vocabulary, published in full by `radar taxonomy`; absent means `open` |
| `problem` | yes | string | one sentence, in the voice of the person hurt by it |
| `symptom` | yes | string | what an operator actually observes |
| `why_now` | yes | string | why this is a gap today rather than a solved problem |
| `existing` | no | list of strings | partial solutions and why each falls short; absent means none recorded |
| `severity` | yes | integer | 1 to 5, the damage when the gap bites |
| `frequency` | yes | integer | 1 to 5, how often it bites a real team |
| `tractability` | yes | integer | 1 to 5, whether a small team can move it |
| `evidence` | yes | list of objects | at least one citation, each shaped by the next table |
| `build_hypothesis` | no | string | the one thing worth building against this gap; absent means none proposed |
| `tags` | no | list of strings | free labels, NOT a closed vocabulary; never switch on one |
| `check` | no | object | how to detect the gap in a target repository; absent means the gap is not checkable today |

`severity`, `frequency` and `tractability` are the whole input to `priority`, and
`priority` itself is not stored anywhere in the file.

### Evidence item keys

| Key | Required | Type | What it holds |
|---|---|---|---|
| `source_class` | yes | string | the evidence-ladder rung; a closed vocabulary, and the ceiling input to `confidence` |
| `title` | yes | string | the source as a reader would cite it |
| `locator` | yes | string | a URL, a DOI, or a stable local artifact path, with no leading or trailing whitespace (`radar validate` refuses one, because a padded copy of a locator would otherwise count as a second source document); a URL locator is resolvable only when it is `http(s)://` followed by non-whitespace to the very end of the string, so a trailing newline is not resolvable |
| `date` | yes | string | ISO `YYYY-MM-DD`, when the source was published |
| `quote` | yes | string | a verbatim excerpt, never a paraphrase |
| `note` | no | string | why this source supports the gap; absent means no gloss |

A consumer deriving `confidence` for itself reads `source_class` for the ceiling
AND `locator` for independence: the corroboration point requires two citations
differing in BOTH class and source document, so two labels on one URL earn
nothing. A record whose only rung is `model-output` carries confidence 0 by
construction, which is the rule the next section binds machine consumers to.

### Keys the declared consumer reads

| Key | Model | How the declared consumer reads it |
|---|---|---|
| `id` | Gap | required; a record missing it is skipped and counted as unreadable |
| `status` | Gap | required; the consumer selects on it |
| `layer` | Gap | required |
| `severity` | Gap | required |
| `frequency` | Gap | required |
| `tractability` | Gap | required |
| `title` | Gap | read with a default, so a rename arrives as an EMPTY STRING rather than an error |
| `gap_type` | Gap | read with a default, so a rename arrives as an EMPTY STRING rather than an error |
| `evidence` | Gap | read with a default, then iterated to reach each item's rung |
| `source_class` | Evidence | read with a default per evidence item, and it fails the same silent way |

**Frozen text: this table must not be edited to make a rename go green.** It
mirrors code in another repository, which no test here can read, so it is the one
part of this section not derived from our own schema. That is exactly its job: a
rename that updates the two tables above in step still reds HERE, because a key
named here that no longer exists in the schema is a cross-repo break, and the
notice arrives before the consumer starts rendering blanks. The reverse direction
-- asserting that our tables cover every key the consumer reads -- cannot be
checked from this repository at all, and stating that limit is more honest than
implying coverage: that half is a review obligation on whoever renames a
documented key.

### Deriving the scores without installing pydantic

A consumer reading `gaps/*.json` directly, as the declared consumer does, has the
stored integers and the evidence ladder but not `priority` and `confidence` --
which are deliberately not stored. It does not have to reinvent them. Five
modules of this package import with **pydantic absent**, so a reader with nothing
installed can `import agent_gap_radar.scoring` and call the same functions the
CLI calls, rather than writing a third ordering rule for the same register that
no test on either side of the repo boundary can see drift.

Three of those five are that library path. A fourth, `lookalike`, is the word
rule `list --near` and `tools/promote.py`'s lookalike advisory share, and it reads
only strings. The fifth, `cli`, is in the set for a
DIFFERENT reason and buys a score reader nothing: no verb pays for a module it
does not use, so the entry point loads the document stack only after argparse has
decided a document will be produced. What that row promises is that a refusal
(exit 2, one `Error: ` line, zero document bytes) and `--version` construct no
pydantic model class at all -- not that a consumer should import `cli` to score.

| Module | Imports with pydantic absent | Why |
|---|---|---|
| `agent_gap_radar.taxonomy` | yes | the closed vocabularies and their weights are plain tuples and mappings |
| `agent_gap_radar.checks` | yes | rules are DATA; the matcher is stdlib `re` over text |
| `agent_gap_radar.scoring` | yes | the two derived scores, and the below-floor prescription |
| `agent_gap_radar.models` | no | the schema IS pydantic -- validating a record is what the dependency is FOR |
| `agent_gap_radar.registry` | no | it validates every record through `models` before returning it |
| `agent_gap_radar.render` | no | downstream of a validated record |
| `agent_gap_radar.prd` | no | downstream of a validated record |
| `agent_gap_radar.scan` | no | downstream of a validated record |
| `agent_gap_radar.diff` | no | downstream of a validated record |
| `agent_gap_radar.lookalike` | yes | the word rule is a stdlib `re` pattern and a stop-word set; `Gap` is a type annotation only |
| `agent_gap_radar.cli` | yes | argparse decides first: every sibling import except `taxonomy` is taken inside `_dispatch`, after a document is certain |

**This table is DERIVED, not hand-maintained.** A test installs an import blocker
for `pydantic` in-process -- with a positive control asserting `import pydantic`
really does raise first, because an absence measured by an unproven matcher is not
evidence -- imports all eleven modules behind it, and asserts the set that succeeds
EQUALS the set this table marks `yes`, in both directions. So a module that later
grows a runtime pydantic import reds the suite instead of leaving this document
quietly wrong, and a module that becomes pydantic-free without being published
here reds it too.

**The record shape `scoring` requires.** It is duck-typed, and that is the
guarantee: it reads attributes, never a class. An object is scoreable when it
carries

| Attribute | On | Read by |
|---|---|---|
| `id` | the record | the tie-break in `rank` and the sort in `below_floor` |
| `severity`, `frequency`, `tractability` | the record | `priority` |
| `evidence` | the record | `confidence`, `distinct_sources`, `strongest_source`, `promotion_options` |
| `source_class` | each evidence item | the ceiling and the corroboration pair |
| `locator` | each evidence item, OPTIONALLY | source identity for the corroboration pair |

`locator` is the only optional one, and omitting it is not free: an item without
it reads as the EMPTY source key, which is a DISTINCT key rather than a neutral
one, so a record that omits one locator while another citation carries one EARNS
the corroboration point that the truth -- both citations naming the same
document -- withholds. Measured on synthetic records, strongest class weight 4:
two citations of different classes on ONE document score 4 with
`distinct_sources` 1; the same pair with the second `locator` omitted scores 5
with `distinct_sources` 2. Omitting it is safe only when EVERY item omits it,
which makes the keys coincide again. So supply the locator whenever the record
has one -- `Evidence` rejects a blank one, so every citation in `gaps/` carries
it, and this can only bite a hand-built object. A `types.SimpleNamespace` per
record and per citation is enough -- measured over the live register, the five
functions and both views answer identically to the pydantic-backed `Gap`
objects. Nothing here is a second public record shape: it is the shape the file
surface above already documents, read one attribute at a time.

## The invariant a consumer must not launder

`priority` and `confidence` are deliberately UNBLENDED. `priority` is a
weighted sum of severity x3, frequency x2 and tractability x1, normalised to
0.0-10.0 - how much it would matter to fix.
`confidence` is derived ONLY from the evidence ladder - how much we should
believe the gap is real. A single composite number would hide exactly the
distinction the register exists to preserve, so no consumer should compute one.

Two consequences that bind machine consumers specifically:

- **A record whose only evidence class is `model-output` carries confidence 0
  by construction.** It may inform a discussion. It may never justify shipping
  anything, and it may never block anything.
- **Below-floor records are shown, not dropped.** A consumer that filters them
  out silently reproduces the failure the ladder was built to prevent. Render
  them with their floor status attached (GAP-010 exists in the seed register
  specifically to keep this path exercised).

## `radar scan` - the verb a gate consumes (SHIPPED), and what it still owes

`scan` is what turns the register from a reading list into an instrument, and it
is what a release gate should consume. It is already implemented: nearly every
record carries a check, and each returns PRESENT, ABSENT, NOT_APPLICABLE,
MANUAL or UNKNOWN rather than a bare pass/fail. The exact count is
deliberately not restated here -- `radar scan` prints `Register records
applied` and `Gaps with no check yet` on every run, and a hand-maintained
restatement of a number the research pipeline changes decays silently and then
misleads with authority. MANUAL is a first-class verdict - where static
analysis cannot honestly decide, the tool asks a question instead of guessing,
which is the behaviour a consumer should trust it for.

**The search cap and the one verdict it can change.** A content rule reads at
most 4000 files per evaluation (`MAX_SCAN_FILES`), and that bound is per rule on
one record, not per scan and not per target: a rule whose domain is larger
answers over the head of it. Exactly one verdict transition can follow from that
cut: ABSENT -> UNKNOWN, and it is the only place the cut is WEIGHED. It fires
where the gap signature was not found over a domain the cap cut AND a mitigation
was found -- the case that would otherwise read ABSENT -- because ABSENT is the
only one of the five verdicts that claims safety, and a claim is only as wide as
the search behind it. PRESENT, MANUAL and NOT_APPLICABLE are decided WITHOUT
consulting the cut, so where a rule's own positive is an ABSENCE
(`content_absent`, `not`) a cut head can read PRESENT where a full read would
not: the cap can over-report a gap silently, and only ABSENT is protected. The
mitigation's locators are dropped along with that verdict, on purpose: printed
beside a verdict that no longer claims safety they read as evidence of safety.
An UNKNOWN reached this way says the search was incomplete over this target;
it never says "no gap here". A gate must treat it as un-answered -- the same
as an UNKNOWN whose check never executed -- and never as a pass; the finding's
`reason` is where the cut is named, since no payload key separates the two
causes yet. A second cut exists and it is COUNTED, not WEIGHED: files the
evaluator skips (oversized, not decodable as text, or unreadable) are left out
of the content rule and tallied in the finding's `skipped_files` key, and the
verdict never consults that tally. An `ABSENT` whose `skipped_files` is non-zero
was therefore decided over fewer files than the domain held -- the gap signature
may sit in a file that was never read -- so a gate that requires a full read
must check that key itself. Decode skips are deliberately not downgraded to
UNKNOWN: a target that vendors large or binary blobs would otherwise turn every
gate over it noisy, so the verdict stays and the count discloses the narrower
read.

**An unreadable file is weighed under applies_when.** A NOT_APPLICABLE says the
gap cannot arise in this target, and that claim is only as wide as the bytes
behind it. So where `applies_when` found no match over a domain in which a file
could not be read at all (an operating-system read error such as permission
denied), the finding is reported as UNKNOWN instead, its `reason` opens with
`applies_when unreadable:` and names how many files went unread, and
`skipped_files` carries that unreadable count. A gate must treat it as
un-answered, exactly like any other UNKNOWN, and never as a pass. Off git, a
directory the scan cannot list is weighed the same way, since every file beneath
it went unread: the reason then counts the directories that could not be listed,
they add to the skipped count, and a directory the scan was told to exclude is
not counted. A positive `applies_when` match is still decided as before
whatever went unread. Oversized and non-UTF-8 skips under `applies_when` still
leave NOT_APPLICABLE, for the noise reason given above.

**The target's git configuration is not trusted.** Deciding what a target
SHIPS means asking `git ls-files` what it tracks, and git honours the
configuration of the tree it is pointed at -- which here is the artifact under
inspection. A setting there naming a command git RUNS is therefore a command the
SCANNED repository chooses for us, and that was measured rather than theorised: a
scratch repo whose config named a script had that script EXECUTED by a scan which
then exited 0, wrote zero bytes to stderr and printed a normal-looking document,
so no verdict, byte count or exit code betrayed it; pointed at a downloader, the
same setting buys the network access this contract says a run does not have. The
invocation is now pinned with an empty override per setting, BUILT from one
published list (`checks.UNTRUSTED_GIT_SETTINGS`) instead of typed twice, so what
executes and what is documented here cannot drift.
The settings neutralised are exactly these: `core.fsmonitor`.
Only the settings named there are neutralised and the list is NOT claimed to be
complete -- git has further settings, includes and environment variables that can
name a command or redirect a lookup, they are unaddressed today, and a consumer
scanning a repository it does not trust should assume that reading that
repository can still run code from it. Safety is not bought with correctness
either: the pinned call still resolves the tracked set, never falling back to the
hand-maintained skip list, so the scanned domain does not widen and an honest
target's document is byte-identical before and after.

Nor is the caller's git environment trusted to choose the target. A scan is
most often launched from a git hook or a CI step, and both can export git's
repo-local environment variables, which override `git -C` naming the target:
inherited, they made the listing answer with the CALLER's repository, none of
whose files exist in the target, so every check read NOT_APPLICABLE and
`--exit-code` passed. That was measured from a real pre-commit hook run by
`git commit -a`, and from an exported `GIT_DIR`. The listing therefore runs with
the caller's environment minus the list `git rev-parse --local-env-vars` prints
-- the list git itself clears when it steps into a submodule -- published as
`checks.GIT_LOCAL_ENV_VARS`, so a scan launched from a git hook or CI step lists
the target's own tracked files, not the caller's repository.
The environment variables stripped are exactly these: `GIT_ALTERNATE_OBJECT_DIRECTORIES`, `GIT_CONFIG`, `GIT_CONFIG_PARAMETERS`, `GIT_CONFIG_COUNT`, `GIT_OBJECT_DIRECTORY`, `GIT_DIR`, `GIT_WORK_TREE`, `GIT_IMPLICIT_WORK_TREE`, `GIT_GRAFT_FILE`, `GIT_INDEX_FILE`, `GIT_NO_REPLACE_OBJECTS`, `GIT_REPLACE_REF_BASE`, `GIT_PREFIX`, `GIT_SHALLOW_FILE`, `GIT_COMMON_DIR`.
They are stripped by name, and every other variable (`PATH`, `HOME` and
`GIT_CEILING_DIRECTORIES` among them) is passed through unchanged, so a caller
whose environment holds none of them gets byte-identical output.

**A git target whose listing fails is refused, never walked.** A target holding
a `.git` entry -- a directory or a gitfile, even a dangling one -- promises a
tracked set, and the whole-tree walk that replaces it off git reads untracked and
gitignored files, so a gitignored scratch file could mitigate a gap and turn the
gate green. When `git ls-files` cannot answer for such a target, every scan
surface (markdown, `--json`, `--prd`, `--exit-code`, `--closes`) exits 2 with an
empty stdout and one
`Error: cannot list the tracked files of git target (<reason>); ...` line,
where the reason is exactly one of `git not found`,
`git exited <N>: <first stderr line>` or `timed out`. Argv-shape refusals still
come first. A target with no `.git` entry keeps the walk, whether or not git is
installed, and so does an empty repository, whose listing succeeds with no files.

**First real target, 2026-08-16: `agent-foundry`** (a 200+-iteration autonomous
loop whose defects are independently documented, so its ground truth was known
before the scan ran). Result: 2 PRESENT, 1 ABSENT, 1 NOT_APPLICABLE, 5 MANUAL,
0 UNKNOWN. GAP-006 PRESENT was a true positive on that repo's single worst known
live defect - a missing verdict token parsed as a revert, which had already
destroyed a fully-verified iteration.

Two defects that same run exposed, both of which must be fixed before any
consumer lets a check BLOCK a release. **Both were fixed the same day; the
diagnosis below is kept verbatim because the reasoning is the durable part.**

1. **CHK-009 fail-open (a proven false negative).** GAP-009 was reported ABSENT
   with a "positively identified mitigation" citing a TEST file. The target
   exhibits GAP-009 continuously and ships a dedicated verb to measure it. The
   `mitigated_when` pattern (`importlib.reload|self_restart|--restart|os.execv`)
   matched test text that merely mentions reloading. **Fix: exclude test globs
   from every `mitigated_when`.** A mitigation must be found in code that runs,
   never in a test that names it - otherwise thorough test suites read as
   healthier than untested code, which inverts the signal.
   A dependency lockfile (`package-lock.json`, `uv.lock` and the like) reached by
   a wildcard glob is likewise never mitigation evidence and is never read by a
   `content_absent` rule, unless the glob names the file literally.
   Prose (`.md`, `.markdown`, `.rst`, `.adoc`, any case) reached by a glob that
   does not name that suffix is likewise never mitigation evidence and is never
   read by a `content_absent` rule, because a README that names a missing
   control is what a project without it writes; `**/*.md` still admits it.
   **FIXED structurally, not per-check:** `mitigated_when` is now always
   evaluated with test paths excluded, and the flag propagates through every
   nested combinator, so a future research candidate cannot reintroduce it. The
   real target re-scanned from 2 PRESENT / 1 ABSENT to 3 PRESENT / 0 ABSENT.
   Regression test: a tree whose only mention of the mitigation is in a test
   must not report ABSENT, plus a positive control so the exclusion did not
   simply break detection, plus word-boundary cases (`latest`, `protest`,
   `manifest` are not test paths).
2. **Locator noise on lexical checks.** CHK-006's verdict was right while 12 of
   its 13 locators were test files that merely spell `PUSHED|REVERTED|verdict`.
   Report the locators as evidence-of-signature, not as a fix list, until a
   check can rank them.
   **FIXED:** locators are now ranked code-first at the point the cap is applied
   (ranking after the cap would have been cosmetic), the heading reads
   "Signature seen at (evidence, ranked code first)", and the suppressed
   remainder is named rather than silently cut. On the real target GAP-003 now
   leads with `dispatcher.py` and `watchdog.py` instead of eighteen test files.

**`scan --json` SHIPPED.** A gate gets a stable object: `target`, `target_name`,
`confidence_floor`, `layer`, `match` (only on a --match scan), `exclude` (only on an
--exclude scan), `radar_documents` (only when the target holds radar's own output -- its
scan output or a prd hand-off), `records_applied`, `counts` keyed by verdict, `uncheckable`,
`findings`, `baseline`, and per finding `gap_id`, `title`, `layer`, `gap_type`, `verdict`,
`priority`, `confidence`, `below_floor`, `reason`, `question`, `locations`,
`build_hypothesis`, `status`, `location_notes`, `skipped_files`. `skipped_files`
counts files the tool could not decode (oversized, non-UTF-8, or unreadable) during
the content rule evaluation; a consumer can use it to assess the completeness of an
`ABSENT` verdict. The integer is always present on every finding (0 when no files
were skipped), not conditionally omitted. `status` is the record's own
stored value, passed through unchanged, so the traceability clause's
citable-status test is answerable payload instead of requiring a second read of
the register; publishing it selects nothing, and a below-floor or non-`open`
record is still DISPLAYED, never dropped. Every element of `locations` is a
`path:line` locator -- it is the one array a gate turns into file annotations,
so nothing in it needs parsing before it is used that way. The prose the checks
write beside those locators -- the `(+N more matches)` remainder the per-rule
cap suppressed (spelled `(+1 more match)` when exactly one line was cut), and the `(no match) searched ... for /PATTERN/` or
`(no files) searched ...` witness an absence rule leaves where it has no matched
line -- is published in `location_notes`, in the order the check wrote it, and
is MOVED there, never dropped: a cut remainder and the scope of an absence
search are evidence, and a finding whose only witness is such a note has an
empty `locations` and a non-empty `location_notes` rather than a fabricated
line. The markdown brief still renders locators and notes as one list, byte for
byte as before; only the machine payload separates them.
`priority` and `confidence` stay separate fields and no
blended `score` key exists, so the invariant survives serialisation; a test
asserts that. `confidence_floor` is the floor the scan APPLIED and `below_floor`
is derived from the `confidence` printed beside it, so a gate asserts the
never-drop rule from the payload instead of hard-coding the threshold on its own
side of the boundary. `layer` echoes the `--layer` argument as a string or `null`
when no layer filter is active, matching the `list --json` payload's key of the
same name. `records_applied` is how many register records the scan
reached -- `findings` plus `uncheckable` -- so a gate can tell an all-zero
`counts` over a real register from one over a register that never loaded, which
are otherwise the same payload and the wrong reading is the reassuring one.
`target` ECHOES the target the caller named, verbatim -- no expansion, no
resolution, no trailing-slash normalisation -- so `radar scan .` publishes `.`
and not the scanning machine's resolved root: the artifact a gate commits and
diffs is reproducible off the machine that produced it, and carries no account
name. `target_name` is the portable identity to key on -- the resolved
directory's base name, unaffected by how the invocation spelled the path -- so
the payload still says WHAT was scanned. `baseline` is `null` unless the scan
ran with `--exit-code --baseline B`; then it is an object carrying the gate's own
partition -- `path` (B as typed), `carried` (every id B recorded PRESENT, at any
confidence), and `new`, `scanned`, `unscanned` (the same ids, in the same ascending
order, as the markdown `Baseline:` line's clauses), and last `no_longer_present` (a
list of `gap_id`/`verdict` objects, in the `no longer PRESENT` clause's order, `[]` for
`none`) -- so a gate reads WHICH gaps are new, and which were closed, from the walk
that decided the exit code, instead of scraping the line.
Every key the tool emits must appear in this list: the drift this paragraph
already suffered was omission, so the list is the contract and not a summary of
it. The converse binds too, and is now held: this list names no key the tool
does not emit. A committed test compares the documented set with the emitted set
for EQUALITY, scoped to the enumeration sentence above, so a name that outlives
its key reds this repo's own suite here rather than reaching a gate as a lookup
failure on the consumer's side of the boundary -- where the failure reads as the
consumer's bug and not as ours. That scope ends at the enumeration sentence's
period, which is why the prose around it may backtick a word like `score`
without joining the list. Output is byte-stable across runs of one INVOCATION;
two spellings of one directory agree key-for-key except in `target`.

A `NOT_APPLICABLE` finding NAMES THE RULE THAT FAILED. Its `reason` is
`applies_when did not match: ` followed by a render of that record's own
`applies_when` rule as AUTHORED, so the largest claim a scan publishes -- the
most common verdict on this repo's own self-scan by a wide margin, as
`radar scan . --json` shows -- is checkable by hand instead of resting on one identical eight-word
sentence repeated once per record. The form is the rule, never a result: a leaf
reads `content_matches /PATTERN/ in GLOB, GLOB`, `content_absent /PATTERN/ in
<scope>`, `file_exists <scope>` or `file_absent <scope>`; a combinator reads
`any_of(...)`, `all_of(...)` or `not(...)` over its sub-rules in authored order,
joined `, `. A scope names the first four globs in authored order and then
`, +N more` for the count it suppressed, the same cap the absent-witness
rendering uses. No per-arm outcome is asserted, because an `all_of` fails as a
whole while some of its arms matched, and a render claiming otherwise would
publish a verdict the tool never measured. This adds NO key and moves no other
verdict's `reason`; `locations` stays empty and `question` stays empty, because a
rule that did not match has no matched line to cite and inventing one beside a
non-match is the opposite of the point.

**`scan --prd` carries the finding it built against.** The prd document that
`--prd` emits is the five-key `radar prd` document for the selected gap, and then ONE
more top-level key, appended last: `finding`, an object of four keys in this
order -- `verdict`, `confidence`, `below_floor`, `locations` -- each copied verbatim
from the same-named field of the `--json` finding whose `gap_id` is the document's
`sourceGap` id, at the same floor. A scan run with `--exclude` appends ONE more key
after them, `exclude`: its globs, sorted and deduplicated, equal to the `--json`
`exclude.globs` of the same scan, which `scan --closes` re-applies so the closure gate
asks the question this scan asked; a scan without `--exclude` writes no such key. `locations` is the pure `path:line` array and
nothing else: `location_notes` is NOT carried, so no prose entry appears anywhere
under `finding`, and a build loop can hand every element straight to an editor.
`gap_id` and `priority` are not repeated there, because `sourceGap` already publishes
both. Before this key existed, `scan --prd` was byte-identical to `radar prd --gap <id>`
and none of the locators the same scan had just found reached the loop; now the first
five keys are still byte-identical to that verb's document, and `radar prd` itself is
unchanged, byte for byte, on every documented invocation.

## The prd payload -- the five top-level keys, published

The prd verb emits ONE JSON object, and these are the complete top-level keys it
carries, in emitted order:
`project`, `branchName`, `description`, `sourceGap`, `stories`.

`scan --prd` emits those same five keys first -- byte-comparable with the verb's
document once its addition is set aside -- and then appends ONE more top-level key,
last, whose name is the word finding and whose value is the scan's own finding for
the selected gap. It is documented under `radar scan`, with its own key list, because
it is the scan's data and not the prd verb's; the enumeration above stays the prd
verb's complete key set.

`stories` carries the ordered story array a build loop iterates and writes back to as
each story's pass flag flips. It is spelled that way because the one declared consumer's
reader accepts a bare array or an object whose `stories` value is a list, and that
ecosystem's own prd producer emits the same shape. Measured against live emitted bytes,
the earlier wrapper name made that reader answer zero stories and made the consuming
dispatcher render a present file as unparseable -- so the hand-off this product exists
to complete failed on the name of one key and nothing else.

The payload carries exactly ONE copy of the story list, under exactly one name, and no
compatibility alias is emitted. A prd document is a file the consuming loop WRITES BACK
to as each pass flag flips, so two copies of one list can diverge in the consumer's own
hand and a reader may then count the stale one: a silent wrong answer of exactly the
class this register exists to name, which is worse than a rename a consumer can see.

This list is the contract and not a summary of it. A test DERIVES the expected set from
the emitter's own bytes and compares it to the key names backticked in this section, in
both directions, so a key added to the payload reds the suite until this document names
it, and a key named here that the tool does not emit reds it too. That same comparison
runs against both prd surfaces: the scan surface is asserted to carry exactly these
five keys plus its one appended key, so a later rename cannot fix one surface and
leave the other behind.

### The sourceGap object -- the eight inner keys, published

`sourceGap` carries, in emitted order, `id`, `layer`, `gapType`, `priority`,
`confidence`, `evidence`, `check`, `status`. `status` is read from the register
record and published verbatim: the prd is the document that enters a build
loop's prompt, so a `partially-addressed` record must not arrive there looking
fresh.

It is published verbatim AND acted on, at the SELECTION doors only -- `radar prd`
and `radar scan --prd` -- and never by `scan --exit-code`'s verdict. The default
pick considers only the CITABLE statuses -- the partition `radar taxonomy`
publishes, derived from the closed status vocabulary and never re-spelled by the
verb -- so when a register's top-ranked record has been marked as finished, that
record is not the one selected and the top-ranked citable record is. An explicit
`--gap` naming a record whose status is terminal is REFUSED rather than silently
re-pointed at some other record: no document, exit 2, and one `Error: ` line
naming that id and the status it carries. A register that holds records and
offers no citable one is refused the same way, and its line names the citable
vocabulary rather than the confidence floor, because a floor sentence there
would be false. This is a SELECTION rule and not a display filter: `list`,
`list --json`, `report` and `show` keep showing every terminal record, and the
value published here is passed through unchanged whatever it says.

### The sourceGap.check object -- keys published

The `sourceGap.check` object carries, in emitted order, `id`, `detectability`,
`declaration`, `reproductionSample`, `manualQuestion`, `closure`. When `reproductionSample` is an
object it carries `recordGlob`, `badFiles`, `goodFiles`, and, only under
`--with-fixtures`, `badFixtures` and `goodFixtures` as well. `closure` carries
`verdict`, `rule` and its own `declaration`, and `rule`, when it is an object,
carries `recordGlob` and `field`.

`detectability` is one of `automated`, `manual` or `none`. `manualQuestion` is
present if and only if `detectability` is `manual`: the key is omitted, not set
to `null`, on every other record, so a reader must test for the key rather than
for its value. A `manual` or `none` record has no automated check to reproduce
or close, so its `reproductionSample`, `closure.verdict` and `closure.rule` are
`null`, and a `none` record's `id` is `null` too. On an `automated` record
`closure.verdict` is the verdict a scan reads for the mitigation signature, and
`radar scan --closes` reads that value out of a prd document.

`badFixtures` and `goodFixtures` appear only when the document is built with
`--with-fixtures`. Their values are maps keyed by file path, so their keys are
data, not contract, and a reader must not treat them as key names.

Both prd doors emit the same object: the `check` inside `scan --prd`'s
`sourceGap` is equal to the one `radar prd --gap <id>` emits for the same gap. A
test derives the key set above from the emitter's bytes over every register
record, with and without `--with-fixtures`, and compares it in both directions
with the first paragraph of this section, so an emitted key this document does
not name reds the suite, and so does a named key the tool does not emit.

## `radar ingest` - the reverse direction (NOT PLANNED)

**Decided in iteration 16: not planned, and not built.** When that decision was
taken there was no parser entry, no roadmap row and no code, and this document
was the only tracked file that named the verb - so a consumer could plan against
a verb that was never going to arrive. The roadmap row added alongside this
edit records the decision; it does not re-promise the verb. The design note below is KEPT rather than deleted, because its
argument is the invariant `VISION.md` names as the one this register exists to
protect.

The idea. A running agent loop is the best available source of
`first-party-field` evidence: its own stage kills, reverts and role lessons are
primary records of gaps in the very stack this register describes, so a verb
could read such a corpus and propose DRAFT records.

The discipline that would have to come with it: a drafted record enters BELOW
the confidence floor and stays displayed-but-not-ranked until a human promotes
it with a citation. The ladder is the product. A record appended without a
citation would make every score in the register unbelievable, which costs more
than the record adds.

Why no verb is needed. That job is already done, OUTSIDE the byte-stable CLI, by
`tools/promote.py` reading candidates written against
`research/CANDIDATE_CONTRACT.md`. That gate enforces this section's own value
more strictly than the section proposed: it REFUSES a candidate whose evidence
is entirely zero-weight source classes, whose locator is not a fetchable URL,
whose quote runs under six words, or whose check was never proven to fire on its
own bad fixture and stay silent on its good one - instead of admitting an
unciteable record below the floor and trusting that a human comes back for it.
It stays out of `radar` deliberately: promotion WRITES to the register and runs
a candidate's fixtures in a temporary directory, and neither belongs behind a
verb sold to consumers as read-only and byte-stable.

## What a consumer must never do

- **Never gate on "gaps closed" throughput, and never score a team on it.** A
  loop optimising against that metric will farm whatever the register makes
  cheapest to claim, and the register decays into a scoreboard. Gate on honesty
  (a cited gap really exists, carries a citable status, and is above the floor)
  and on non-regression (the diff did not reintroduce a known gap).
- **Never gate a citation on `status` being `open` alone.** The citable set is
  `taxonomy.citable_statuses()`, published by `radar taxonomy` under its
  `## Citation gate` heading; today it is `open` and `partially-addressed`. It is
  DERIVED from `taxonomy.STATUSES` by removing `taxonomy.TERMINAL_STATUSES`, the
  statuses that assert the work is already finished, so a status the register grows
  later stays citable until someone decides otherwise instead of dropping out of the
  build pipeline unannounced. Gating on `open` alone refuses a TRUTHFUL citation of a
  `partially-addressed` record, and one of the register's top three records by
  priority is exactly that. Read the partition from the vocabulary, never from the
  statuses that happen to be present in `gaps/` -- a rule has to hold for a status no
  record carries yet.
- **Never treat a missing gap citation as a defect.** "No register gap fits
  this work" is a legitimate, common answer; forcing a citation manufactures
  false ones.
