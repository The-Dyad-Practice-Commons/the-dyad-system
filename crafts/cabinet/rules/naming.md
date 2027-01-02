# Naming (cabinet craft, Tended rule)

Read by Rule-16's Presence clause — the unit-name form exists; the installed organization craft checks it; absent
the craft, the core's `touch()` prints one advisory line (#369 C7) — by `../guards/seats.py` (the check, advisory)
and by the core's `dyad session name`, which prints a unit's name and session title from the environment and
reads the form from `../guards/seats_rules.txt` when this craft is installed. A Tended rule: any form, no Rule-4
block, no sweep. Terms: `../vocabulary/CRAFT.md` (`function`, `topic`, `holder handle`, `operator handle`, `system handle`,
`title scope`); the core's `seat`, `holder`, `presence
file`, `unit name`. Record: `../falsification/rules/naming.md`. Source: #365 (when a name carries no row id and
when ordinals earn their place), #366 (a name carries the operator's mental model), #369 revisions 6, 8, 9 and 10
(the form, falsified four times), steward #29 (the scoped session title and a function's scope).

## Intent
Name every unit so that a reader with the name alone knows what the operator watches there, which board it
sits on, and which harness session holds it — and never by an ordinal, a row id, or a role token that tells a
reader nothing (plan #369 revision 10, attack 3).

## 1. The form
    <function>[-<topic>]-<hp>
- `function` — one of the standing functions of the mandates table (`../guards/seats_rules.txt`: `program`,
  `counsel`, `audit`, `engineer`, `distribute`, `operate`, `communicate`, `orchestrate` by default); lower-case
  letters.
- `topic` — optional: the one subject a desk holds under its function (`engineer-ledgerd-1537d8fb`,
  `operate-host-23d654aa`); lower-case letters and digits, hyphenated. For `program` the middle token is not a
  topic but the **operator handle**, naming a member pair's leader in a multi-operator tree (`program-alice-<hp>`);
  the solo default is bare.
- `hp` — the **holder handle**: the first eight hex characters of the harness session id the holder runs under
  (`CLAUDE_CODE_SESSION_ID`; the core's `holder` line carries the whole id). A handle, never a proof of identity
  (#295): the presence file's `holder` says what the process says.
The regex is the one line `form:` of `seats_rules.txt`; a system that changes the form changes that line and this
rule together. The form is **not** a row of the syseng craft's naming table: a path kind there is conjunctive with
the native kind for presence files and would reject every name from before the form (the record, attack 2), so
the form lives in this craft's data, where its reading stays advisory.

## 2. The reading rule
A name is read from its tokens alone:
- one function and a holder handle, `program-<hp>` — **the cos**, and `program-<operator>-<hp>` (an operator
  handle between them) a member pair's
  leader in a multi-operator tree (the home keeps no desk, so `program` never carries a topic); a unit list
  sorts the leaders first by construction;
- one function and a holder handle, any other function — **a secretary**, keeping the board of that function;
- a function, a topic and a holder handle — **a desk** on that function's board;
- `cos` is the vocabulary's word for a unit that keeps a board, never a name token (revision 10, attack 3).

## 3. The session title
The operator sets the harness session's title on creation; the unit writes the presence file. The title form is

    <system>/<scope>: <role> (<unit name>)

- `steward/home: cos (program-93412f97)` — the cos: scope `home`, `program`'s (§4), role `cos`;
- `steward/engineering: secretary (engineer-1a2b3c4d)` — a secretary: scope its function's domain noun (§4), role
  `secretary`;
- `steward/channels: communicate desk (communicate-channels-f286a31d)` — a desk: scope its topic, role
  `<function> desk`.

The system handle comes first because the harness's session list mixes systems; the scope next because the list clips
each title at about twenty characters and the scope is what the operator reads the tree by; the role tells a
secretary's scope from a desk's topic where the two words could meet; and the unit name, with its holder handle,
comes last, where the clip hides it harmlessly and the core's `dyad session reconcile` still reads it. `dyad session
name` prints the title from the environment, for the operator to paste or compare; a trailing ` - <text>` is free.
The form before steward #29, `<unit>: cloud (ds) - <topic>`, is still read by the core as history, never printed.

## 4. A function's scope
The scope a function's unit shows in its title — the cos's and every secretary's — is one noun per function: one
`domain:` line in `../guards/seats_rules.txt` (`program home`, `counsel governance`, `audit assurance`, `engineer
engineering`, `distribute distribution`, `operate operations`, `communicate communications`, `orchestrate
orchestration` by default). A desk's scope is its topic and stays outside this section. The noun is chosen by the
decision record `../dmc/function-scope.jsonld` (`dmc:function-scope`), which excludes and ranks and never sets: the
noun is the operator's, written by a craft-zone change. A candidate failing one filter is excluded:
- **S1 one area, or the position** — for a secretary, a noun naming the whole area of its charter, as in "Secretary
  of <scope>"; for the cos, a noun naming its position, the unit every question reaches the operator through; never a
  verb, a stance or a posture (`overwatch`);
- **S2 no other function's area** — it names nothing another function's charter holds (`interior` reads as
  operations; `coordination` for the cos reads as orchestration);
- **S3 stands alone** — it needs no qualifier to name an area (`affairs`);
- **S4 neutral or positive** — no reading of fault, threat or control over people;
- **S5 distinct** — one lower-case word `[a-z]+`, not another function's scope (so `home`, `program`'s, is
  reserved), and not a desk topic in use.

Among the candidates left, in order: **R1** the core's own term first (`home`, the dyad unit the operator always
returns to), then the plain or trade word a newcomer reads at once (`assurance`, the audit trade's); **R2** the
shorter, so `<system handle>/<scope>` fits before the clip; **R3** one differing from the function token. The
first is recommended, each other an alternative, and an excluded candidate is named with the filter it fails. S5 is the
guard's, as warnings (`../guards/seats.py`): a function with no `domain:` line, a noun not `[a-z]+`, two functions
sharing one scope, `home` on a function other than `program`, a desk topic equal to a scope. S1–S4 and the ranks are
inference, stated in the record.

## 5. A unit's type: its label and its purpose
A function word is a **unit type**: with it go the plain words the operator reads. Its **label** is its scope noun (§4)
with a capital, `Engineering`, and a desk's is that and its topic, `Communications · channels`. Its **purpose** is one
plain line, a `purpose:` line in `../guards/seats_rules.txt`, saying what the operator goes to that unit for. The
Operation Dashboard shows the two before the unit name, which stays: messages, charters and commands use it.
- **The operator's own types and words** are in `preferences-corpus/UNIT_TYPES.txt`, optional, the operator's by a
  preferences-zone PR, in the same lines: `function: garden`, `domain: garden garden`, `purpose: garden plans the beds and
  keeps the planting dates`. Code reads the two lists as one. An own `domain:` or `purpose:` line stands in place of the
  craft's, so a shipped type is relabelled without editing an installed craft. The form (§1) is never read from it.
- **The kit.** `duty:` lines say what a unit of that type keeps doing and `read:` lines what it reads first; `*` in place of
  the type means every program unit. An own line adds to the craft's. `../scripts/unit_type.py <type>` prints them with the
  charter, when a unit is opened and each time a session takes it over, and writes nothing.
- **A type gives no authority.** It is words and a name. What a unit may do is its charter alone (`organization.md` §3).
- The guard warns on a type with no purpose, a line that names no type, a `read:` path that is no file, a type of this craft
  with no charter to propose, and an own type that is not one word `[a-z]+`.

## 6. The names history keeps
A presence file is never deleted or renamed (Rule-16): `cos.md`, `cos-1.md`, `cos-59cec502.md`, `cab-2-8c27a6fd.md`,
`unnamed-<hex>.md` and the rest stay as the record of who sat where. `seats.py` counts them as outside the form,
in one line, and fails nothing; a holder that takes a new unit writes a new file and leaves the old one. An
`unnamed-<hex>` file is what a bare `dyad session touch` once wrote under no `DYAD_SESSION`. The touch now refuses
before it writes anything (#561), so no new one appears, and those already written stay as history: one of the costs
this form exists to make visible, not an error of the store.

## When
- A system adds a function: its `function:`, `domain:` (chosen by §4) and `purpose:` lines go in the operator's own
  `UNIT_TYPES.txt` (§5), and its charter, when a unit is to open, in the mandates table. The craft adds one to every
  system: the same lines in `seats_rules.txt`, by a craft-zone change.
- The form changes: `seats_rules.txt`, this rule, the guard's test and the craft's `VERSION` change together.
