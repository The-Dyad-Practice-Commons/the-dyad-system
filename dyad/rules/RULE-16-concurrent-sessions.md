# Rule-16: concurrent sessions

**Intent:** Store d-work state so that concurrent sessions on one instance touch disjoint
files and almost never merge.
**Target:** the d-work store

## Boundaries (out of scope)
- The d-work lifecycle, forms and fence semantics — Rule-3; the plan file — Rule-15.
- Zones — Rule-1 (the store stays in the agent zone). Who ratifies — Rule-2.
- Merging branches of code: git's, not this Rule's.
- The phase split itself (what each phase writes) — Rule-15.
- The store pattern — one file per instance, a rendered view untracked, ids allocated
  `max(origin, local)+1`, no hand edits, the append-only fence, phase-ordered edits: the sysarch
  craft's `crafts/sysarch/rules/stores.md` (#159, #160). Rule-16 keeps the canonical path and the
  transition table, which Rule-3's states and the fence rely on.

## Conditions (triggers)
- A d-work is opened, planned, disposed or completed: one row file changes.
- Two sessions push to `main`: the push rejects only a true collision on one id.
- A session starts: the ledger view is rendered, never read from the tracked tree.
- A row file changes state: the transition is in the table (Store, below).
- A session starts, records a plan-`Y` or opens a row for a row it owns, or reads the relay or notice that hands it
  a row: its presence file is touched (Presence, below).
- The agent is about to write a new plan file: every other session's presence file is read first.

## Store
- Canonical: `<instance>/d-work/rows/<id>.md`, one file per d-work, `key: value` lines
  (id, title, opened, state, disposed, refs). `LEDGER.md` is a rendered view
  (`package.py ledger`), untracked. The pattern this instantiates: `crafts/sysarch/rules/stores.md`.
- State never regresses. Transitions are exactly: open → planned, blocked, done, archived;
  planned → open, blocked, done, archived; blocked → open; backlog → open, archived; done → archived;
  archived → none (`dyadlib.TRANSITIONS`; a new row starts `open` or `backlog`,
  `dyadlib.NEW_STATES`). The fence refuses any other transition on `main`,
  `package.py dwork state` locally; a done d-work is never reopened — a new row refs it;
  `archived` (Rule-3) is its one further step, itself terminal (#37). `backlog → archived` is the
  board's other exit: a row the operator never asked for is retired by the disposition that
  names it — the retirement form, or the done-`Y` of a delivered row whose Done question names it under `retires`
  (Rule-3, #585) — instead of being worked to `done` first (#290). `open → archived` is the intent question's: the fence
  admits it only on a row whose last `disposed` entry is a bare `N intent` and that holds no `Y plan`, so a row the
  operator declined before any plan leaves the board (Rule-3 Answer grammar, #615). `open → archived` and
  `planned → archived` are otherwise the grooming's, for stale open work: the fence admits either only on a row whose
  last `disposed` entry is `Y archive (sweep #a,#b,…)` naming it, the operator's `Y` to the grooming's retirement form,
  which listed the row with its ground (`dmc:backlog-staleness`), so no other `open` or `planned` row can leave the
  board. `dwork retire` writes that entry and the state together, and refuses a row whose board entry records a PR not
  yet landed until the home has closed that PR, as clerical execution of the same `Y`; `dwork state` refuses
  `planned → archived` and names `dwork retire` (Rule-3 Ledger, #697).
- A row may carry two optional fields beside those six. `mode`, `explicit` or `implicit` (Rule-3,
  Scope): optional means absent is `explicit`, so every row written before the field existed reads
  correctly and nothing is migrated; a row that carries it never loses it. `slug`, the row slug (Rule-3): 2 to 4
  pieces joined by `-`, each of letters, digits or dots, the first opening with a letter, at most 32 characters
  (`dyadlib.SLUG`); written when the row is born, or once on a row that holds none, and never changed or removed
  after (`rows.slug_problems`); absent, the row has none. `project`, the number of the row that is this row's project:
  optional, set or changed while the row is not terminal, one level, carrying no authority (`rows.project_problems`).
- Beside the rows, the **board store**: `<instance>/d-work/board/<id>.md`, one file per row not terminal that has
  orchestration in flight, and one cross-row file per **cabinet** — `board/_cos.md` for `program`,
  `board/_cos-<operator>.md` for `program-<operator>` — for what crosses its rows (the pending queue's counts, the unit
  table with each unit's session id, the last question asked). `key: value` lines: `holder`, `owner`, `waiting-on`
  (`operator`, `unit <name>` or `external <ref>`; a stored `seat <name>`, the form before #553, fails the guard and
  `board set` refuses it, each naming `unit <name>`, #604), `next`, `since`, `question` (verbatim), `promised`, and `writer`,
  written by `dyad board set` as presence's is (#350), never typed; and an optional `cabinet`, absent meaning
  `program`, so no entry stored before it migrates — written once, when the entry is created, and never typed or
  changed. A cabinet's home writes only its own cabinet's entries and cross-row file, a unit's first entry is filed
  under the cabinet whose cross-row file names that unit (refused when that is ambiguous), `--drop` of a terminal
  row stays open to any unit, `dyad board resume` shows the resumer's cabinet alone, every notice the automaton or the sweep tells about a row
  goes to the home of that row's cabinet, and each cabinet's unit table is read from its own cross-row file (#594). Unlike a row it is **overwritten**, never
  append-only: it holds what is in flight now, and its history is git's. It is written by `dyad board set` as a
  ledger-only commit (Rule-3: it sits under `<instance>/d-work/`), read by `dyad board` and, after a **hop** — the
  session holding the board replaced by another — by `dyad board resume`, which prints what the new holder resumes.
  Its guard, `dyad/guards/agent/board.py`, checks only that each file is well-formed, names a row that is not
  terminal and carries `holder`; the warning that the last `writer` is not this session is the verbs', since a guard
  runs where "this session" means nothing. It is written write-ahead (Rule-3, Batch disposition) (#535). An entry
  may carry a `phase` — an **orchestration phase**, the entry's own machine beside the row's and never moving the row:
  `intent-asked` (under `intent-reading: on`, #615), `planning`, `plan-ready`, `staged`, `plan-asked`, `building`, `verifying`,
  `done-ready`, `done-asked`, `landing`, or `held` —
  and a free-text `note`; the phases, the events that move between them, who fires each and the fields it must carry
  are data, `dyadlib.ORCH_EVENTS`, printed by `dyad board phases`. On a phased entry `phase`, `waiting-on`, `next`,
  `since` and `question` are derived from that table, and `dyad board advance <id>… <event> --expect <phase>` is their
  only writer: it refuses an event the table does not allow from the entry's phase, or a phase moved since `--expect`
  was read, and writes the derived fields, the templated relay to the next unit and, for an answer, the ledger entry and
  its provenance from `--said-file` (Rule-7), in one ledger-only commit, so a retry recomputes from `main` and never
  replays. The guard fails a phased entry whose derived fields differ from the table's; an entry with no `phase` reads
  as before. The automaton fires, from `main` alone, every event the table names it an actor of: `closed` once the
  merges have landed; `head-moved` when a PR's live head differs from the one a watched phase recorded, which takes back
  any question asked on it (Rule-2, Binding), and `withdrawn` for every other row a batch question named;
  `evidence-verified` or `evidence-failed` from `verifying`, from its own evidence run on the merge; and the catch-up
  `answered-Y` for a `Y` already recorded on `main` by hand. A recorded `Y` answers only the question it was given to:
  the catch-up, and any flip a `Y plan` implies, is skipped when the entry was written after the commit that recorded
  that `Y` (S11, `automaton.board_after_plan_y`) (#587).
- Beside the board, the **inbox**: `<instance>/d-work/inbox/<unit>/<stamp>-<from-unit>-<n>.md` (stamp
  `YYYYMMDDTHHMMSSZ`, UTC; `n` counting from 1 within one stamp and sender), one file per message, addressed by unit
  name and never by session id, so a hop changes nothing for the sender and concurrent senders never collide.
  `key: value` lines: `from`, `to`, `row`, `kind` (`report`, `relay`, `ack` or `notice`), `sent`, a verbatim `body`,
  and `writer`, written by `dyad inbox post` as presence's is (#350). Unlike the board it is **append-only**: a
  message is never edited or deleted, and reading it writes a marker beside it, the same name ending `.read`
  (`read`, `reader` — the box's own unit — and `writer`), so what was read and when is git's. It carries
  information, never authority: a body shaped like a disposition — a line opening `Y/N:`, a dated ledger entry
  (`<date> Y|N plan|done|release|backlog`), or a `Y plan (`, `Y done (` or `Y release (` entry — is refused at post
  and by the guard, because authority is read from the rows and the provenance store alone; a report therefore names
  the row whose entry it means and never quotes the entry. It is written by `dyad inbox post` (the sender is
  `DYAD_SESSION`) as a ledger-only commit — the same message to each `--cc` unit's box in that one commit (#572),
  and a post from the board's holder to a unit its entry does not yet name adds that unit to `owner` in the same commit,
  so the relay fence's write-ahead holds without a second write (#586) — read by `dyad inbox read` (its markers one ledger-only commit) and
  `dyad inbox list`, and its unread count is printed by `dyad board resume` and `dyad session touch`. Its guard,
  `dyad/guards/agent/inbox.py` (entity `message`), checks shape — `to` the box, `from` the sender in the name, `row`
  an existing row, no marker without its message — the refusal, and, on each commit pushed, append-only (#536).
- Beside the inbox, the **decision log**: `<instance>/d-work/decisions/<row>.md`, one file per row in the store
  pattern of the rows, the board and the inbox, one block per ruling the row's completion evidence names: a
  `## <case id>` heading, then `key: value` lines — `record`, `outcome`, `row`, `status` (`candidate` or `precedent`),
  `source` (`done`, `structured` or `two-readers`), `date` (the UTC date of the write), `precedent-entry` on a
  precedent block and, when a precedent set gave the outcome, `precedent-set` (that set's sha256, which admission refuses
  as self-derived); then one `field.<name>: <value>` per structured input and one `inputs: <prose>`. It is **append-only**: a block is never edited or deleted, and a status moves only
  from `candidate` to `precedent`, by a later block `## <case id> precedent` naming the `Y precedent` entry. It is
  written by `dyad dwork state … --decisions <file>` in the clerical commit that records the `Y` it rests on — a
  `Y done` writes `candidate` blocks, a `Y precedent` the blocks it admits (Rule-3, What a `Y` binds) — so it sits
  under `<instance>/d-work/` and is a ledger-only commit, and no `*.jsonl` is tracked there (Rule-7 property 2). Its
  guard, `dyad/guards/agent/decision_log.py`, checks shape, append-only, that each record is an existing decision
  record and each outcome one of its names, and that a `precedent` block names an existing `Y precedent` entry of its
  row (#644).
- Outside the d-work store, and in the same pattern, the **record store**: `<instance>/records/<type>/<type>-<n>.toml`, one
  file per **typed record**, its type a **record type**. Each is TOML; a long text is a Markdown file beside its record, which
  names it. A type is itself a typed record, `<instance>/records/record-type/<name>.toml`, and holds no code: its statuses and
  their moves, its fields, and the fields a status needs. It adds to the core and can drop or weaken none of it, and may extend
  one other type, adding alone. A **record view**, `<instance>/records/record-view/<name>.toml`, is one too: it says which
  records and fields a page shows, and narrows a type and never widens it. The id of these **schemas** is their name; a schema
  is `draft`, used by nothing, then `active`, then `retired`, and a change to one not a draft is refused while a record under it
  would fail. The core ships the schemas of both, and those of the system's own records (`dyad/schemas/`), which say where such
  a record is stored and that it is read only; a craft ships its own.
  The core fields are `id`, `type`, `title`, `status`, `area`, `created`, `updated`, `by` (who changed it last: `agent` or `operator`)
  and `source`, and optional `project` and `refs`. The core rules hold for every record: an id is given once; a record is
  archived, never deleted; a status moves only as its type allows; a required field is filled; a link names something that
  exists; no credential is stored. `dyad record new|set` lands one record, its id allocated one past every id of its type
  this clone knows of, as a records-only commit (Rule-3 Ledger); a schema that is not a draft reaches `main` by a pull request. The operator
  edits records in the repository itself, by any editor, and such an edit is checked after it lands: it is **not yet
  reconciled** while the newest commit that changed the record is not the library's, back to the mark
  `<instance>/records/reconciled.toml`, the last commit at which nothing was left. `dyad record reconcile` accepts each that
  passes, writing its `updated` and `by: operator`, and leaves one that fails as it was written, named with its reason; it
  never undoes a deletion. Every commit the library did not write is read as the operator's. A form saves through the library
  too, in the operator's own clone, and only on the version it was opened on. One library, `dyad/scripts/typed_records.py`,
  holds the checks, and the guard `dyad/guards/agent/typed_records.py` runs them at each push, where a problem not yet
  reconciled warns and is the home's to read (`dyad board resume`). Rows, plans, the board, the inbox and the other d-work
  records keep their own forms and are never typed records (steward d-work #53).

## Presence
- A session announces what it is working so another reads it *before* opening related work,
  never as a lock: `<instance>/d-work/sessions/<id>.md`, one file per session, only that
  session ever writes it — zero cross-session write conflict by construction, since no row
  file's append-only fence is needed here. `key: value` lines: `session`, `seen` (an
  ISO-8601 UTC timestamp), `root` (the resolved filesystem path of the working tree this
  session runs `dyad` from), `rows` (the space-list of d-work ids this session has open or
  planned), `files` (the deduplicated union of every `files touched:` line from those rows'
  stored plan files, Rule-15 — one signal that matters: two sessions on *different* rows about
  the *same file*, the near-miss this store was built to catch, d-work #185).
  An optional `writer` line, written by `touch()`, is the holder's harness session id when the harness
  reports one and a per-process id otherwise, so a session's own later `dyad` process matches it and
  only a different holder under the same `DYAD_SESSION` — the one way two sessions share a file, which
  nothing prevents — makes `touch()` warn and record only its own rows and files instead of unioning
  the other's: a warning, never a refusal (F1, d-work #32, #350).
  Two optional lines follow, written by `touch()` from the environment and checked only when
  present (never failing an absent one, as `writer` is handled): `host` (`<kernel> <os> <arch>`,
  the kernel token what the harness reports — `cloud` when it reports `CLAUDE_CODE_REMOTE=true`,
  `terminal` when it reports nothing — and the OS and arch from Python) and `holder` (the harness
  session id, `CLAUDE_CODE_SESSION_ID`, absent when unset): who holds the unit now, where the file's
  name is the **unit** (written seat before #553, `dyad/vocabulary/crosswalk.md`; `agent-corpus/falsification/seat-vs-harness-session.md`, #294, #295).
  That name is the **unit name**, and under `organization: m4` (`preferences-corpus/PREFERENCES.md`; `flat`
  is one pair and reads no form) it has a form, `<function>[-<topic>]-<hp>`: the
  `seat` guard's data (`dyad/guards/agent/seats_rules.txt`), read by `sessions.py` alone, the board's record
  telling a further operator's home from a unit named `program-<topic>`; `touch()` prints one advisory line when a name is outside
  it, names a function that is no unit type, or carries an `<hp>` that is not the holder's, and
  `dyad session name` prints the name and the harness session title from the environment, setting
  nothing (#369 C7). What the names describe — the **home**, which tracks every **area** and every unit that has no area, and the board an area
  keeps over its charter's domain and the units under it — is the Operating Guide's
  (`dyad/playbooks/operating-guide.md`), never this Rule's: this Rule keeps the form's existence and its
  advisory reading, as Rule-19 keeps a run-book's existence (#369 revision 4, attack 2).
  Which units an operator sits at is declared by the preference, checked against the records. The operator
  **pairs** a unit by naming it in the `paired-units` preference (`preferences-corpus/PREFERENCES.md`; default `none`;
  a table still holding the key's name before #553, `attended-seats`, fails the presence guard, naming `paired-units`, #604) and **unpairs** it by removing the name, by its
  unit name or by that name without its `-<hp>`. A unit is then of one kind: a **dyad unit** — the home always, and
  every unit paired — where the operator and the agent are both present and a live disposition is possible, said
  "dyad unit" whenever the system is also in view; a **solo** otherwise, where the agent works alone on authority
  carried verbatim from the ledger and its questions reach the operator through the home; or `auto`, an
  **automaton**'s unit — a non-inferring party running a released definition, the countersign model's executor —
  reserved, since no automaton keeps a presence file yet. Pairing changes a unit's
  kind and keeps its name and holder; a question already asked keeps the route the board recorded for it. Read over
  the live units this is a mode — every unit dyad, only the home, or some — which `dyad session list` prints with the
  paired set and each unit's kind and route, since a counter-prompt is asked in a dyad unit's own chat and relayed
  through the home otherwise (#253 R29; #388; #553). The check is the records': a unit holds an own disposition when a
  provenance record whose `session:` line names it holds a disposition given there — its note holding none of
  `mandate #<id>`, `mandate preference` or `relayed via`, anywhere (a mandate preference's entry copies a grant given
  elsewhere, Rule-7 property 4, #692) — within the `attendance-window` preference (default 7 days); a live
  unit holding one that is neither the home nor paired prints `undeclared`, a paired unit holding none prints `warn` —
  a reading of the board, not a Rule-3 incident: the act is the operator's, and the home alone reports it. The
  constraint the preference bounds is the operator's span — how many units the operator pairs — never how many units
  run (#412). No presence line is written for either: the preference is the declaration and the record the proof
  (#295).
- **Same root is the sharper signal.** Two sessions whose `root` is identical share one mutable
  checkout: a raw git command from either can clobber the other's uncommitted state regardless
  of which files either is editing — verified live during #185's own execution, when a peer
  session's direct `git merge`/`git reset --hard` in the shared checkout landed on top of this
  session's uncommitted commits (recovered without loss, but not by any mechanism here). Two
  sessions in separate worktrees of the same repo cannot collide this way even with identical
  `files`. `dyad session touch` reports a same-root session found; `dyad session list` flags one.
  Stated as the working discipline, not enforced: a session that finds this true moves its own
  work into a worktree rather than continuing to write in a checkout another session is using.
- Touched by `dyad session touch` at session start and at every plan-`Y` (piggybacked on the
  ledger commit already made then); read by `dyad session list` or directly. Advisory only: a
  session past the stale window, or one that ended without a clean write, is never a guard
  failure — a reader judges freshness from `seen`, and may cross-check the harness's own live
  session directory for whether the name is still active. `dyad session reconcile` makes that
  cross-check: it compares the live presence files with the harness's own session list, read through
  `hostadapter.harness_sessions()` (`dyad/scripts/hostadapter.py`), and prints one line per mismatch
  (`no harness session`, `no presence`, `title differs`, `stale while titled`) — advisory, a run-book's
  health command (the unit whose charter holds the host), never a guard failure; the remedy is the writer's (#434).
- **A plan-less row is invisible to the `files` union.** `sessions.touch_owned`
  (`dyad/guards/agent/sessions.py`) builds `files` from the stored plan files of the rows this unit
  owns — those it already claimed and those whose board entry names it an owner (#567); an accreted row (Rule-3, Scope) has no plan file of its own (Rule-15
  phase 2), so it appears in `rows` and contributes nothing to `files`. That is a reduction in
  exactly the coverage this store was built for — two sessions on *different* rows about the *same
  file* — and it is stated, not fixed here: those files are named in the mandate's own plan file,
  and reading a child's files through its `refs: parent #N` is the follow-on #290's plan names,
  not a mechanism this Rule yet has.
- Before writing a *new* plan file, the agent reads every other session's presence file and, if
  its `files` set overlaps the new plan's own touched files, states the overlap in the plan's
  falsification section as a finding — never a guard FAIL; the judgment of whether it matters
  stays inference, as Rule-5 coherence and Rule-9 falsification already work.

## Enforcement
The row guard (`dyad/guards/agent/rows.py`, the fence) for row files: append-only, ids and titles
immutable, transitions in the table, and new ids contiguous — on `main` and on a branch alike, the row ids a range
adds run from the base's highest id + 1 with none skipped, as the allocator writes them, so a skipped or hand-typed
id fails (`rows.contiguity_problems`, #560), and a row slug written at most once (`rows.slug_problems`, #622); the PR guard (`prs.py`) reads rows at the base commit; the
presence guard (`dyad/guards/agent/sessions.py`) checks only that a presence file is well-formed
(every field present, `seen` parses) — never overlap, never staleness (Presence, above); inference
for phase ownership and for whether an overlap the agent found actually matters.

## Provenance
Its history is in its falsification record: `../falsification/rules/rule-16-concurrent-sessions.md`.

Set: System Requirements.
