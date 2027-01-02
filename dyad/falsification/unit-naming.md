# Falsification record — "a seat name carries the Operator's mental model from its tokens alone" (`../../rules/naming.md`; dyad-system #383, #369 C9)

**Claim (Operator's, provenance #366 entry 1, #369 entries 8–12):** the session name serves more than
identification — it assists the Operator's mental model; the seats are `program, counsel, audit, engineer,
distribute, operate`. The form `<function>[-<topic>]-<hp>` is plan #369 revision 10's survivor after revisions
6, 8 and 9; the attacks below are on the rule as written and on where the form lives.

| # | Attack | Result | Survivor |
|---|--------|--------|----------|
| 1 | **The form admits a name that reads two ways**: `program-alice-59cec502` is a desk by the reading rule and a member pair's leader by §1. | **Refuted by construction** | For `program` the middle token is the Operator's handle, never a topic (§1), because the leader keeps no desk (it accretes nothing, `organization.md` §4), so no `program-<topic>` seat exists to collide with; `seats.py` reads every `program-…` name as a leader (its test says so) and the mandates table names which Operator's. |
| 2 | **The form belongs in the syseng craft's naming table** (plan #369 revision 4, attack 4: "the pattern's row goes in `naming_rules.txt`, one line, checkable by `naming.py`"). | **Confirmed as the plan's text; refuted as a mechanism** | A `kind:` row there selects a path by glob and every selecting native kind must accept it (`crafts/syseng/rules/naming.md`, Contributed kind widening): a row for `<instance>/d-work/sessions/<seat>.md` would reject the 70-odd presence files from before the form (`cab-2.md`, `cos-1.md`, `unnamed-*.md`, `ds-cabinet-term-1.md`, read at `main` ed5e10c), which Rule-16 keeps as history, or need an `allow:` line per file; a contributed `naming_contrib.txt` kind can only *widen* a native kind and so cannot express the form at all. Survivor: the form is this craft's own data (`guards/seats_rules.txt`), read by its advisory guard and by the core's `dyad session name`; the syseng table gains no line. A departure from revision 4's one-line sentence — less mutation, not more — stated for the Operator in the completion evidence. |
| 3 | **Eight hex of a session id collide across holders.** | **Survives as accepted** | 2³² handles per function; a collision would be two presence files of one name, which the store would show as one holder rewriting the other's (`writer` line, Rule-16's own warning). The handle is a handle (#295), never identity. |
| 4 | **`unnamed-<hex>` names are a defect of the form.** | **Refuted** | They are what a bare `dyad session touch` writes under no `DYAD_SESSION` — the store's default, which the form makes visible in one summary line (§4) and which this seat produced once itself, at its registration, from a `--help` the verb does not take (#372's evidence). The fix is the touch's (#311–#313), not the form's. |
| 5 | **The session title duplicates the name.** | **Refuted** | The title adds the kernel, the system's handle and the current topic, which the name must not carry (a name is stable, a topic moves); `dyad session name` prints both so they never drift apart (§3). |
| 6 | Easy agreement: the form was falsified four times already. | **Pushed to 2** | 2 moved the form out of the syseng table the plan named. |

**Verdict:** the claim **survives** — the tokens carry function, board and holder (§2) — with the form living in
this craft's data rather than the syseng table (2) and every `program-…` name a leader by construction (1).

**Survivor:** `../../rules/naming.md` as written; `../../guards/seats_rules.txt` as the one place the form is a regex.

**Limits.** No multi-Operator tree exists yet to read `program-<operator>-<hp>` in; the collision bound (3) is
arithmetic, not observation.

Disposition: see ledger #383 (accreted under #369; its Done rides that mandate's Done disposition).

## Amendment — d-work #525: §4 no longer describes the `unnamed-` fallback as current

**Claim (plan #525):** §4 says a bare `dyad session touch` *writes* an `unnamed-<hex>` file. Since #561, `touch()`
refuses before any write when `DYAD_SESSION` is unset or not path-safe (#480 P2). The rule should say so.

| # | Attack | Result | Survivor |
|---|--------|--------|----------|
| 5 | The old `unnamed-*` files lose their reading once none is written. | **Refuted** | Rule-16 never deletes a presence file. §4 still lists `unnamed-<hex>.md` among the names history keeps, and `seats.py` still counts them as outside the form. Only the present tense changes: such a file *was* written, and none is written now. |
| 6 | Attack 4's survivor ("the fix is the touch's") is now wrong. | **Confirmed as delivered, not wrong** | The touch's fix landed (#561, d-work #480). Attack 4 stands as the record of that decision. |

`VERSION` 0.3.0 → 0.3.1, because `cabinet-v0.3.0` is released.
Disposition: see ledger #525.

## Amendment — steward d-work #29: the handle terms, the scoped session title and a function's scope

**Claim (steward plan #29, revisions 1–7):** a bare "handle" carries four senses, so the craft defines three compound
terms in its vocabulary — `holder handle` (`<hp>`), `operator handle`, `system handle` — and `title scope`; the session
title becomes `<system>/<scope>: <role> (<unit name>)` (§3), so a session list clipped at about twenty characters reads
the system and the scope first; the scope of a function's unit (the cos's and every secretary's) is one noun per function, chosen by the new record
`../../dmc/function-scope.jsonld` and stated in §4 (the names history keeps moves to §5); the `domain:` lines and their
S5 warnings enter `seats_rules.txt` and `seats.py`. The core's `dyad session name` prints the title and reads the
nouns (its own PR; `dyad/falsification/rules/rule-16-concurrent-sessions.md`, amendment steward #29).

| # | Attack | Result | Survivor |
|---|--------|--------|----------|
| F1–F3 | "human handle" names the operator's; one bare "handle" suffices; the terms belong in the core. | **Refuted** | `operator` is the core's term for the human party, so `operator handle`; four senses are not one definition, so three compound terms and a bare "handle" left undefined; the unit-name form is this craft's data, so its vocabulary, rule `naming`. |
| G1–G8 | Drop `<hp>`; rename the unit-name form; the topic alone is what matters; the title is this craft's alone; the system handle is stable; the new form breaks existing titles; the function belongs in the scope; the prefix groups the list. | **Survives, scoped** | `<hp>` stays in the unit name, last in the title; the unit name is unchanged (every key the machine uses); system, then scope; the core parses and prints the title, so a core change too; a preference `system-handle` replaces the initials' guess; the core reads both forms; the role word carries the function; the prefix makes a line readable, never grouped. |
| H1–H5 | The noun always differs from the function word; a topic can never read as a scope; the noun fits the clip; the noun belongs in the core; every function has a noun. | **Survives, scoped** | The role word tells a secretary from a desk; the guard warns on a desk topic equal to a scope; the scope fits, the role may clip; the nouns are this craft's data, the core reads them when installed; a function with no `domain:` line reads its function word and is warned. |
| J1–J4 | `affairs` (counsel) and `interior` (audit). | **Refuted** | `affairs` needs a qualifier and `interior` names operations' area: `governance` for counsel; audit's noun settled under L. |
| L1–L5 | Every noun is neutral or positive; `operations` reads covert; `governance` reads bureaucratic; the token `audit` should go; `assurance` fits the clip. | **Survives, scoped** | Each noun read for connotation; `assurance` for audit (the operator's choice); renaming a function token is G2's move, out of scope; 17 characters. |
| N1–N4 | The rule leaves the home out; the cos is ruled as a secretary is; one record covers both; `home` survives its own rule. | **Confirmed (N1), then survives, scoped** | Revision 6 reserved `home` without saying why, so the record becomes `dmc:function-scope`, covering the cos and every secretary; the cos's S1 is a noun naming its position, not an area ("Secretary of Program" reads as nothing, `coordination` names orchestration's work); S5's "not `home`" folds into "not another function's scope"; R1 ranks the core's own term first, so `home` (Rule-16's dyad unit the operator always returns to) ranks first, and the operator may still choose another. |
| M1–M3 | A rule is overkill; the record should set the noun; S1–S4 can be coded. | **Refuted** | Functions are added and every installing operator names theirs; the noun is the operator's, so the record ranks; meaning and connotation are inference, only S5 is mechanical. |

**Survivor:** §1–§5 as written, `../../vocabulary/CRAFT.md`'s four rows, `../../dmc/function-scope.jsonld`, the eight
`domain:` lines and their warnings. `seat-name-reading.jsonld` changes its `dyad:when` prose only; no outcome moves.

`VERSION` 0.9.1 → 0.9.2.
Disposition: see the steward ledger, d-work #29.

## Amendment — steward d-work #46 (2027-01-02: a unit's type, its label and its purpose)
**Claim (the steward operator's prompt, ""communicate", "counsel", "distribute", "engineer" aren't very useful label. all
units can be instantiated of any type"):** a noun already chosen for the title, shown with a capital and one plain line,
tells a reader what a unit is for, and a system can change either or add a type with no edit to the craft.

| # | Attack | Result | Survivor |
|---|--------|--------|----------|
| V1 | The label replaces the unit name. | **Refuted** | Messages, charters and commands address the name, and two holders of one type share a label. It is shown first, the name after it. |
| V2 | The nouns are no plainer: "Governance" is vague too. | **Survives, scoped** | Hence the purpose beside it, and the operator's own line in place of either. |
| V3 | Labels need a list of their own. | **Refuted** | The `domain:` noun is one already, chosen by `dmc:function-scope`. |
| V4 | A system adds a function by editing its own table. | **Confirmed against the text** | The guard then warned that the craft lists no such function, and an installed craft that is edited is refused at its next upgrade unless forced. The operator's own file closes both. |
| V5 | The core must learn of that file. | **Refuted** | It reads types through this guard's `rules()` and `domains()`, which read both lists. |
| V6 | An own line could change what a name is. | **Refuted** | `form:` is read from the craft's data alone, and a type word no name could hold is not read. |
| V7 | A type gives authority. | **Refuted** | No reader takes a permission from it. The charter is the operator's row. |

**Survivor:** §5 and its data, `seats.py` (`type_lines`, `purposes`, `label`, `check_types`), their tests. `VERSION` 0.12.0 → 0.13.0.
Disposition: see the steward ledger, d-work #46.

## Amendment — steward d-work #49 (2027-01-02: the title says home and area)
**Claim:** a session title may change its role word and stay readable, since a title is read by its unit name.

| # | Attack | Result | Survivor |
|---|--------|--------|----------|
| X1 | Titles already set read `title differs`. | **Refuted** | The core's title form takes any role words. Its test reads the old ones and the new. |
| X2 | `steward/home: home (…)` says one word twice. | **Survives, scoped** | The role is kept so that every title has one form. |
| X3 | The home can track a unit named by its own function word. | **Confirmed against it** | `program-<word>-<hp>` is another operator's home. Such a unit takes a function that has no area, and the core's touch warns on the other form. |

**Survivor:** §1 to §5's wording. Disposition: see the steward ledger, d-work #49.
