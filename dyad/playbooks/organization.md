# Play-book: organization (core craft, `dyad-operator`; the cabinet craft's two rules and its glossary until steward #50)

How the units beside an operator are organized and named. Read by the preference `organization` (`m4` or `flat`) and, through
the Operating Guide (`operating-guide.md`), by Rule-3's Ledger; Rule-16's Presence reads §7. It is a play-book, never a Rule: what
a row is, who disposes, what a mandate binds and what may never be accreted are Rules 2, 3, 7, 15 and 16, cited here and not
restated. Terms: the core's vocabulary, and §12 for the words only several units need. Records: `dyad/falsification/organization.md`
and `dyad/falsification/unit-naming.md`, which hold the sources of every sentence here. No session loads this file.

## Intent
**M4**: a tree of operator–unit pairs in which the home and every area keep a board, authority is granted by content-scoped
charters and never by identity, and every pair reads and writes the same ledgers — so that one operator attends at most seven
dyad units, while the solos beside them scale with the host's capacity, without a second disposer anywhere.

## 1. The tree
- **One pair is the whole organization until it is not.** A system with one unit beside its operator runs M4 already: that unit
  is its home, its board is the ledger, and the Rules are its charter. Nothing here asks it to open a second unit.
- **The home** sits beside the operator and keeps the system's board: every parent row and its children across the areas. It
  relays the operator's words to a unit verbatim (Rule-7 property 4), writes no row for a unit, answers no unit's question, and
  merges no unit's PR as its own act (§5). It holds attention, not authority, and does itself only the five acts the Guide names —
  receive, route, present, relay back, board — handing every other on (`operating-guide.md` §2). It reads one roll-up line per area.
- **An area** holds one function — what the operator watches on its board — under a charter of the mandates table. It keeps its own
  board of the rows it holds and the units on it, reports by state on `main` and in its presence file, announces and never orders,
  and asks nothing of the home: every question is the operator's.
- **A unit under an area** holds one topic of that area's function under that area's charter (a narrower fence, never a wider one).
  It sits on the area's board, or on the home's where the function has no area or the topic is the home's own. The tree is as deep
  as the fences nest and never deeper.
- **Tracking, and nothing more** (steward #49). All three are units. The home tracks the areas and every unit that has no area; an
  area tracks the units of its domain and never another area, and may have none yet. The name tells which (§7). To track is to keep
  on one's board: it gives no authority, and a unit's question goes to the operator through the home, not through its area. A unit
  that moves to another area takes a new name.
- **Span of control.** The operator's span is the dyad units, the home and every unit `paired-units` names: **at most seven**
  (Rule-16 Presence). A solo, area or not, is **never counted**: how many run is bounded by the host's capacity and each charter's
  ceiling, read when a unit is opened (`dmc:unit-lifecycle`). **Pairing past seven** is the signal to unpair a unit, proposed to the
  operator and never done by a unit. No solo is retired, merged or split to keep a span or a board short. The home reads one roll-up
  line per area, never one for a unit under it, folded to seven lines for its one reader. A longer board is **a channel matter**
  (`dmc:attention-problem`, the Guide §12), never the span's. An area opens as many units as its concurrent work needs, one session
  each, bounded only by its charter's ceiling; a unit is solo unless `paired-units` names it (§6).
- **Workstations: a home per operator, a unit per workstation.** A home belongs to an operator's attention, never to a machine. A
  workstation is a place where acts run, so it is a **topic**, never a function: a function whose acts only that host can run opens
  a unit with the host as its topic (`operate-mac-<hp>`, `engineer-mac-<hp>`), standing while the host has a stream of work and
  opened per act otherwise, on its own function's board. With several operators, each operator's home is `program-<operator>-<hp>`
  (§7), and the workstations of each are units as above. Eight layouts were scored on ten criteria and this one kept; the study is
  in the record (#531). A second live `program` unit of one operator is a re-seating in progress or a mistake, never a second home,
  and the `seat` guard warns on it. Where the home is headed, an office any unseated session can hold, is the Guide's §10.

## 2. The precondition: the same ledgers
Every pair of the tree reads and writes **the same ledgers** — one row store, one provenance store, one presence store, one
incident log (`<instance>/d-work/`, `<instance>/audits/`), on one `main` in the default case of one repository; with several
repositories, every pair's ledgers are the same set and `main` is each repository's own. So a unit's state is readable by every
other unit and every operator from the corpus alone: a row's `state`, its `disposed` column, its record and its presence file are
the report. A unit whose ledger another unit cannot read is not in the tree; it is another system, and work for it is an intake
(Rule-3 Intake).

## 3. Charters: the mandates table
Authority in M4 is a standing mandate in the operator's hand, one row per unit of the **mandates table**
(`preferences-corpus/MANDATES.md`, the operator's, by the ordinary preferences-zone PR; seeded from `dyad/templates/mandates.md`):
- **content-scoped, never identity-scoped**: the fence is over paths and kinds of act, because identity is the one thing this
  system cannot check — a unit is a presence file and a holder is what the process says;
- **mechanically checkable where it can be**: the fence names paths the zone guard and the plan gate already read; what no guard
  reads is stated as inference in the charter's own row;
- **under the ceiling**: no charter contains what the core never lets a plan accrete — a merge to `main`, a direct push to `main`, a
  destructive host action, a release, a preference value, an intake's words, a mutation no plan described (Rule-2 Binding, Rule-3
  Scope); charters narrow and never widen;
- **superseded only by the operator**: a charter ends by the revocation its row names, always a preferences-zone change; no unit
  revokes another's.

The columns: `seat` (the unit's name, or the name's form for a unit not yet opened), `function`, `domain` (what it owns, in the words
the operator watches), `fence` (the paths and act kinds its rows may touch), `ceiling` (how many rows one plan of that unit may
accrete), `escalations` (what returns to the operator as an explicit question whatever the plan says), `revocation` (the change that
ends the charter). The guard `dyad/guards/agent/seats.py` reads the table's shape and the function column, and is the one reader of
its rows; `dyad/scripts/unit_type.py` prints a charter as held from `origin/main` alone, and otherwise a proposed row that says the
unit has none. What a charter *permits* is the operator's reading, never a guard's. Whether a row may proceed under it is
`dmc:charter-fence`.

## 4. The default organization
Eight shipped types, each named by what the operator watches on its board: `program` is the home, and `counsel`, `audit`, `engineer`,
`distribute`, `operate`, `communicate` and `orchestrate` are areas. They are examples, except `program`, whose word the core's code
fixes. What each is for, its duties and what it reads first are data (`dyad/guards/agent/seats_rules.txt`); a charter to propose for each
is a row of `dyad/templates/mandates.md`. The seams between them: `program` owns no domain and accretes nothing; `counsel` holds Rule text
and craft shape, never the machine's code; `audit` is the one area whose rows are findings, never fixes; `engineer` holds the machine,
never its shipping, which is `distribute`'s; `operate` holds the host, delivered by the unit and executed by the operator;
`communicate` drafts every post for the operator's answer; `orchestrate` orchestrates and never authors.
A system adopts a type by copying its template row, drops one by leaving the row out, and adds, relabels or replaces types in its own
`preferences-corpus/unit_types.txt` (§10), never in the shipped list, which an upgrade replaces.

## 5. The standing conduct of every unit
What a unit does and never does, as the operator tends it. Where a Rule binds the act, the Rule is named and wins:
- **Relay verbatim.** The operator's words reach a unit as the operator gave them, with the row and date they were given on (Rule-7
  property 4); a unit adds its own words beside them, never inside them. A unit's question reaches the operator through the home in
  the form the preference `relay-form` names (the Guide §3), the unit's own question its last line.
- **Preferences and charters through the home.** The home presents a preference value or a charter, each as its own question, and
  never pushes it; an area never asks one itself. The area whose row needs it drafts the exact `preferences-corpus/` diff, pushes the
  branch and opens the PR for the home to present: a proposal, not the write the never-list below forbids.
- **Announce, never order.** A unit reports by state — the row on `main`, its presence file, the PR — and by one roll-up line; it asks
  the operator and never another unit; it tells another unit what it found and never what to do.
- **Report by inbox** (Rule-16 Store). A unit's report to the home, and the home's relay to a unit, is a message in the addressee's
  inbox (`dyad inbox post <unit> --row <id> --kind <kind>`), read at the start of every turn; a chat message to a session is at most a
  doorbell. A message informs and never authorizes: a disposition is read from the row and its record.
- **Hold the question.** The home relays each unit's completion evidence into the parent's own completion reply; the operator
  disposes once, over the set the evidence lists (Rule-3, the mandate form). No unit merges on another unit's reading, and no unit
  reads silence as consent.
- **Read your kit, keep your page.** A unit's first act, and that of any session that takes it over, is
  `dyad/bin/dyad-python dyad/scripts/unit_type.py <type>`: its charter as held on `origin/main`, its duties, what to read. A duty the charter does
  not allow is not done: the unit reports it. The home and every area, solo or paired, creates and manages its own Operation
  Dashboard, one private page: the home's shows the whole system, an area's the units and rows of its own domain (`dyad project
  operation --unit <its name>`). The unit uploads the generated file at the end of a turn in which it recorded a question, an answer
  or a row's change, at most once a turn, and writes none of it. That it did is conduct, which nothing checks.
- **Execute your own merge, on the record** (Rule-2). A unit merges its own PR itself, clerically, once the operator's Done disposition
  naming that PR at its head is recorded on `main` — given in the unit's own chat or in the home's — with `dyad merge <pr> --head
  <sha>`, run from `main`'s code (a fresh worktree of `origin/main` when the unit's checkout predates it), never from its own branch's.
  A unit whose harness refuses the verb stops and reports the refusal word for word, and the home executes that merge as the reported
  fallback — never a way around the refusal, and never the home's merge by default. While `DYAD_AUTOMATON` is `on`, the automaton
  executes the merge and the close instead: no unit merges a row it serves, and a refusal it posts to the home's inbox is resolved by
  the owning unit.
- **Keep the board short.** A roll-up line is children held, open questions, the oldest, the stale — and nothing a reader could get from
  the row itself.
- **Escalate at the fence.** A row whose work leaves the charter's fence, or that the charter's ceiling does not cover, returns to
  explicit mode and is asked (the escalate edge, Rule-3 Scope) — the unit's own line in its evidence, never a quiet widening.
- **Never:** merge to `main` without the operator's Done disposition, cut a release tag, write a preference value, touch another unit's
  presence file, act on the host outside an ops script or a run-book the operator runs (Rule-8), or open a unit the mandates table
  does not name.

## 6. Attendance, declared — checked against the records
Which units an operator attends is declared by the operator and checked against the record, never claimed by a unit: a unit is
**paired** when it is the home or the preference `paired-units` names it (Rule-16 Presence). Over the live units this yields the
organization's **mode** — pure M3 (only the home paired, the default), pure M4 (every unit), hybrid — and from the declared set the
**route** of every question a unit owes the operator (`dmc:question-route`). The record is the check: a disposition given in a live
unit's own chat within `attendance-window` — not a mandate's inherited one, not a relayed one — in a unit the preference does not
declare is `undeclared`, reported by the home alone, a reading of the board and never an incident, since the act is the operator's; a
declared unit holding none is a `warn`. No presence file carries an attendance line, because a line a unit writes about itself is a
claim nobody verifies. The reading is `dyad session list`'s; the Guide §8 says what the operator does with it.

## 7. The name, and how it is read
    <function>[-<topic>]-<hp>
- `function` — one unit type (§10); lower-case letters.
- `topic` — optional: the one subject a unit holds (`engineer-tools-1a2b3c4d`, `operate-host-5e6f7a8b`); lower-case letters and digits,
  hyphenated. After `program` the middle token may also be an **operator handle** (below).
- `hp` — the **holder handle**: the first eight hex characters of the harness session id the holder runs under
  (`CLAUDE_CODE_SESSION_ID`; the presence file's `holder` line carries the whole id). A handle, never a proof of identity.

The regex is the one line `form:` of `seats_rules.txt`; a system that changes the form changes that line and this section together. The
form is not a row of the syseng craft's naming table, which would reject every name from before it, so its reading stays advisory.

Every name is a unit's, read by one function (`sessions.seat_kind`; `dmc:seat-name-reading`):
- `program-<hp>` — **the home**;
- `program-<word>-<hp>` — **the record decides** (steward #50). Another operator's home when the board store holds `_cos-<word>.md` or an
  entry filed under `cabinet: program-<word>`; otherwise a unit this system's home tracks, holding the topic `<word>`. A further
  operator's home therefore writes its `_cos-<operator>.md` before its first row, and `dyad session touch` says so;
- any other function and a holder handle — **an area**, tracking the units of that function's domain;
- any other function, a topic and a holder handle — **a unit under that function's area**, or under the home where it has none.

`home` and `area` are the vocabulary's words, never name tokens.

## 8. The session title
The operator sets the harness session's title on creation; the unit writes the presence file. The title form is

    <system>/<scope>: <role> (<unit name>)

- `acme/home: home (program-0123abcd)` — the home: scope and role `home`;
- `acme/engineering: area (engineer-1a2b3c4d)` — an area: scope its function's domain noun (§9), role `area`;
- `acme/orders: communicate unit (communicate-orders-5e6f7a8b)` — any other unit: scope its topic, role `<function> unit`.

The system handle comes first because the harness's session list mixes systems; the scope next because the list clips each title at
about twenty characters and the scope is what the operator reads the tree by; the role tells an area's scope from another unit's topic
where the two words could meet; and the unit name comes last, where the clip hides it harmlessly and `dyad session reconcile` still
reads it. `dyad session name` prints the title from the environment, for the operator to paste or compare; a trailing ` - <text>` is
free. Titles in the earlier words, and in the form before steward #29 (`<unit>: cloud (ds) - <topic>`), are still read, never printed.

## 9. A function's scope
The scope the home's and every area's title shows is one noun per function: one `domain:` line in `seats_rules.txt`, or in the
operator's own file (§10). Any other unit's scope is its topic. The noun is chosen by `dmc:function-scope`, which excludes and ranks
and never sets: the noun is the operator's. A candidate failing one filter is excluded:
- **S1 one domain, or the position** — for an area, a noun naming the whole domain of its charter, as in "Secretary of <scope>"; for the
  home, a noun naming its position; never a verb, a stance or a posture (`overwatch`);
- **S2 no other function's domain** — it names nothing another function's charter holds (`interior` reads as operations);
- **S3 stands alone** — it needs no qualifier to name a domain (`affairs`);
- **S4 neutral or positive** — no reading of fault, threat or control over people;
- **S5 distinct** — one lower-case word `[a-z]+`, not another function's scope (so `home`, `program`'s, is reserved), and not a topic in use.

Among the candidates left, in order: **R1** the core's own term first (`home`), then the plain or trade word a newcomer reads at once
(`assurance`, the audit trade's); **R2** the shorter, so `<system handle>/<scope>` fits before the clip; **R3** one differing from the
function token. The first is proposed, each other an alternative, and an excluded candidate is named with the filter it fails. S5 is the
guard's, as warnings; S1–S4 and the ranks are inference, stated in the record.

## 10. A unit's type: its label, its purpose and its kit
A function word is a **unit type**: with it go the plain words the operator reads. Its **label** is its scope noun (§9) with a capital,
`Engineering`, and a unit's with a topic is that and the topic, `Communications · orders`. Its **purpose** is one plain line, a `purpose:`
line, saying what the operator goes to that unit for. The Operation Dashboard shows the two before the unit name, which stays:
messages, charters and commands use it.
- **The operator's own types and words** are in `preferences-corpus/unit_types.txt`, optional, by a preferences-zone PR, in the same lines:
  `function: garden`, `domain: garden garden`, `purpose: garden plans the beds and keeps the planting dates`. Code reads the two lists as one. An
  own `domain:` or `purpose:` line stands in place of the shipped one, so a shipped type is relabelled without editing the core. With
  the line `types: own` the file is the whole list: a shipped type it does not name is no type here, `program` aside. The form (§7) is
  never read from it.
- **The kit.** `duty:` lines say what a unit of that type keeps doing and `read:` lines what it reads first; `*` in place of the type
  means the home and every area. An own line adds to the shipped ones. `unit_type.py <type>` prints them with the charter, when a unit is
  opened and each time a session takes it over, and writes nothing.
- **A type gives no authority.** It is words and a name. What a unit may do is its charter alone (§3).
- The guard warns on a type with no purpose, a line that names no type, a `read:` path that is no file, a shipped type with no charter
  to propose, and an own type that is not one word `[a-z]+`.

## 11. The names history keeps
A presence file is never deleted or renamed (Rule-16): names from before the form (`cos-1.md`, `cab-2.md`, `unnamed-<hex>.md` and the rest)
stay as the record of who sat where. The guard counts them in one line and fails nothing; a holder that takes a new unit writes a new
file and leaves the old one.

## 12. Glossary: the words only several units need
Not the vocabulary's (`dmc:term-home`): no Rule uses them as its own terms. A bare "handle" is never a term here.
| term | definition |
|---|---|
| charter | a standing grant the operator holds, content-scoped; a unit's is one row of the mandates table (§3); held by the operator, read by the unit |
| roll-up | the one line per area the home reads at every reply while a program runs, folded to at most seven lines for one reader: a channel limit, never the span of control; never the units' own evidence restated |
| function | the first token of a unit name and the second column of the mandates table: what the operator watches on that unit's board; a verb for a flow, a noun only for the portfolio |
| topic | the optional middle token of a unit name: the one subject a unit holds when it has no whole domain |
| holder handle | the last token of a unit name, `<hp>` (§7), telling two holders of one function or topic apart and pairing a presence file with its harness session |
| operator handle | the middle token of a further operator's home, `program-<operator>-<hp>`, and the `<operator>` of its cross-row file `_cos-<operator>.md`; absent in a one-operator tree |
| system handle | the system's short name that leads a session title: the preference `system-handle` when set, else the initials of the checkout directory's hyphenated name; `dyad session name --system` overrides both |
| title scope | the part of a session title after the system handle (§8, §9); sysadmin's `scope` is another term |
| unit type | a function word and what goes with it as data (§10); it configures words and never authority |

## When
- A unit is opened, renamed, re-homed or retired: a row of its own, under the operator's disposition; the mandates table changes by the
  operator's preferences-zone PR, before the unit acts under the new row. Which of these a moment calls for is `dmc:unit-lifecycle` for
  opening and keeping, read after `dmc:scale-out`; a unit's ending is the session-tidy play-book's (`session-tidy.md`, `dmc:session-tidy`).
- A function is added or a charter widened: the operator's table change first; a unit never acts on a charter that is not yet on `main`. Its
  `function:`, `domain:` and `purpose:` lines go in the operator's own file (§10). The core adds one to every system by the same lines in
  `seats_rules.txt`.
- The tree gains a second operator: its home writes its `_cos-<operator>.md` first (§7); its ledgers are the tree's (§2), its charters rows of
  the same table.

## Inference, stated
Whether a unit stayed within its charter is read from its PRs' paths; whether a roll-up line was honest is read against the rows it
summarizes; whether a holder is the unit it claims is never verifiable. The guard counts names and columns and nothing more.
