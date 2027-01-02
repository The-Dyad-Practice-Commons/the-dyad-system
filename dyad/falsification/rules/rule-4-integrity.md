# Falsification record — Rule-4 (rule integrity)

**Claim (operator, 2026-09-12):** each Rule satisfies integrity criteria: clarity of intent,
target, boundaries, conditions; and constraints intent[1] imperative, target[1],
boundaries[1+], conditions[1+].

| # | Attack | Result | Survivor |
|---|--------|--------|----------|
| 1 | Rule-4 must satisfy itself or it is void. | Passed | Rule-4 carries the block; the script checks it like any other. |
| 2 | "Clarity" (criteria 1–4) is not decidable by a script. | Survives, scoped | Counts (5a, 5c, 5d, 5e) are mechanical; clarity and imperative mood (5b) are inference at falsification. Stated in the rule. |
| 3 | Target[1] fails on Rule-1, which governs commits *and* PRs. | Refuted | Target is "a repo transaction"; commit and PR are its two kinds. Rule-2: "a ratification event"; Rule-3: "a d-work". |
| 4 | Rule-1's text is in the infra zone; the retrofit and the mechanism cannot be one PR with the agent-zone retrofits. | Survives | Two PRs, agent first (no CI yet), then infra (Rule-1 block + script + workflow) so the check is never red on `main`. |
| 5 | The Rule-1 stub in `rules/` will fail the check as a Rule without a block. | Refuted | The script skips the stub by name; the stub says so. The Rule is the `## Rule-1` section of root `CLAUDE.md`, which the script parses. |
| 6 | A block is boilerplate that drifts from the prose below it. | Survives, scoped | The block is the *normative summary*; on divergence the block wins and the prose is a bug. Rule-5's coherence trigger fires on every rule edit. |
| 7 | Overlap with Rule-5: both trigger on a rule change. | Survives | Same trigger, disjoint concern: Rule-4 = shape of one Rule; Rule-5 = relations among Rules. Each names the other as out of scope. |

Disposition: see ledger #49.

## Amendment — d-work #151 (2026-09-14, Rule-21 guard containment)
guard path: `dyad/scripts/rule_integrity.py` → `dyad/guards/agent/rules.py` (Rule-21). Pairwise: see `rule-21-guard-containment.md`; the Rule's own concern is unchanged.

## Amendment — d-work #154 (2026-09-14, craft reframe)
Boundaries, Tended-Rules bullet: Tended Rules live in `workstation-corpus/rules/` or in a Tended
craft's `rules/`; the guard names the core craft. No block change (counts unchanged).
| # | attack | result | survivor |
|---|---|---|---|
| 8 | Rule-4's target says "a file in `dyad/rules/`"; the Homes sentence (Rule-5) says Architecture Rules become Tended in `crafts/sysarch/` — Rule-4's classification and Rule-5's target disagree once #160 lands. | Survives, scoped | Today nothing moves and both stay true. The sentence states the future home with the d-work (#160) that edits both targets, with their records. #154 does not pre-edit them: that would describe a tree that does not exist. |

Pairwise: Rule-4 still classifies (Agent vs Tended); Rule-11 names that classification in its
Boundaries as not its own; Rule-5's Homes paragraph scopes the sweep, not the classification.
Coherent, orthogonal.

Disposition: see ledger #154.
## Amendment — d-work #156 (2026-09-14, the craft guard)
Boundaries, Tended-Rules bullet: the craft guard warns on Agent-process tokens in a Tended craft's rules; the
scan is Rule-4's (`rules.py check_tended`, README exempt, tokens data in `crafts_rules.txt`); the classification
stays inference (plan #156 attack A12: a fail would force editing a Tended Rule to satisfy a guard, which Rule-8
forbids). No block change. Pairwise: see `rule-11-distribution-structure.md` (11–4). Coherent, orthogonal.

## Amendment — d-work #160 (2026-09-14, sysarch extraction R-craft-3)
Rules 17 and 21 removed from `dyad/rules/` (numbers retired, never reused; the README says so); the guard counts the files
present, so a numbering gap is not a miss. Boundaries already name a Tended craft's `rules/` (#156). No block change.
Disposition: see ledger #160.

## Amendment — d-work #477 (2026-10-26, C4 of #473: the guard wrapper is a step of `dyad-package.yml`)
**Claim (plan #473, the Operator's `Y` of 2026-10-26, and the Y recorded on #477 at 3393b19):** the CI wrapper this
Rule names, `.github/workflows/dyad-rule-integrity.yml`, becomes a named step of `.github/workflows/dyad-package.yml` (job `package`),
same guard, same trigger (push to `main`, ledger-only paths ignored, and dispatch), still detecting; the Rule's
sentence names the new file and step, meaning unchanged.

| # | attack | result |
|---|---|---|
| 1 | One job couples the guards: a failure in one step hides the others. | Survives, scoped: CI here only corroborates after the merge (Rule-14 property 3); the blocking checks run before the push on the kernel-only path, every guard in one run. |
| 2 | Re-pointing before the old file is removed leaves two names for one check. | Refuted: this PR lands first and resolves on today's `main`, where both files exist; the removal PR follows, so no state names a missing file. |

**Pairwise (Rule-5).** **4–1**: the wrapper stays infra zone. **4–20**: the new path resolves on today's `main`. Others unchanged. Coherent, orthogonal.

Disposition: see ledger #477.

## Amendment — d-work #564 (2026-11-03: corroboration where the merge ran; the scheduled sweep)
This Rule names the corroboration step that runs its guard in place of the CI job's own step, which corroboration
replaced; the claim, its attacks (attack 9) and the pairwise statements are recorded once, in
`rule-14-system-infrastructure.md`, amendment #564.

Disposition: see ledger #564.

## The Provenance text of Rule-4, moved here unchanged (steward d-work #55)
Paths in it are written from `dyad/rules/`.

Operator rule, 2026-09-12. Falsified; see `../falsification/rules/rule-4-integrity.md`. Mechanisms names `.github/workflows/dyad-package.yml` and its step in place of `dyad-rule-integrity.yml` 2026-10-26 (d-work #477, C4
of #473): the four guard wrappers became steps of one CI job, same guards, same triggers, still detecting; see the same
record, amendment #477. Mechanisms names corroboration's `check` step in place of the CI job's own step 2026-11-03 (d-work #564): the job's steps became one command,
`dyad check --corroborate`, same guard, still detecting; see `../falsification/rules/rule-14-system-infrastructure.md`, amendment #564.

## Amendment — steward d-work #55 (2027-01-02: a Rule holds no history)
Criteria gains one sentence and the guard one check: a Rule's `## Provenance` section is one line naming its record, and its
`Set:` line. The text the sections held, 48,277 bytes that every session loaded, moved unchanged to the end of each Rule's record.

| # | attack | result | survivor |
|---|---|---|---|
| H1 | The history is needed to read a Rule. | Refuted | It says why a Rule changed, not what it asks. It is one link away. |
| H2 | A section stated something a session must know, and the move hides it. | Refuted | All 19 sections were read for it. Each operative sentence in them stands also in a Rule's own text, the vocabulary or a play-book; the one fact found nowhere loaded, that the tags `v0.3.1`, `v0.3.2` and `v0.4.0` are never moved, is in Rule-11's record (A25) and in the code that reads them. |
| H3 | A check read the sections. | Confirmed | Three vocabulary rows named a Rule that used the term in its history alone: `Operator` (Rule-6), `party` (Rule-8), `urgency tier` (Rule-3). The first two rows drop that Rule. Rule-3 now names the urgency tier where it speaks of staging, as the vocabulary and the staging play-book already say. |
| H4 | The heading *Provenance* is promised (`surface.md` S4). | Confirmed | The heading stays. |
| H5 | The history grows back. | Survives, scoped | The guard fails any other line in the section. History written elsewhere in a Rule is not checked. |

**Pairwise (Rule-5).** 4–6: each changed `used by` cell reads correctly, and no definition changed. 4–7: this section is not a
provenance record, whose words Rule-7 keeps. 4–9: a change to a Rule is still argued in its record. 4–20: the one line is
the reference `rule.provenance->record` resolves. No Rule asks more or less than before. Coherent, orthogonal.

Disposition: see steward ledger #55.
