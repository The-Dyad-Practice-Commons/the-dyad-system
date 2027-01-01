# Play-book: staging (core craft, `dyad-operator`; steward d-work #43)

How rows run under the preference `plan-mandate: on` (Rule-3 Scope). The `Y` to a row's intent stands for its plan question.
Its plan is still written. The row waits in staging, then runs in a batch with rows that share its work, or alone at its
deadline. Its Done is always asked. The template ships the preference `off`, and under `intent-reading: off` it does nothing.
Records: `dmc:urgency-tier` (how soon a row starts) and `dmc:batch-share` (which rows run together).

## Who runs it
The home, unless a charter gives this play-book to a unit. Such a unit holds the board entries of the rows it stages, and
asks the operator nothing: a question goes back through the home. Its name must not begin with the home's function, since a
name of that form reads as a further operator's home (the cabinet craft's naming rule, §2).

## What the plan must hold
Two lines, each alone on its line:
- `files touched:` then every path, each a file with its directory. No pattern, directory, brace group or prose.
- `acts: none`. It says the plan names no destructive host action, release, intake, publication, post, preference value or
  other act Rule-2 never lets a `Y` carry. It is the agent's own statement and no code can prove it.

A plan is asked as before, and is not staged, when the check cannot read its files whole; when it touches governing text (a
Rule, `CLAUDE.md`, a charter, preference text, a vocabulary, a decision record or a play-book); when it states any act; when it
leaves the definition of done the operator accepted; or when its plan was asked and refused.

## Steps
1. **Stage** — judge the tier with its ground, shown in the intent question, where the operator may correct it. Write the
   plan, then `dyad board advance <id> stage --expect plan-ready tier=<tier> note=<ground>`. Tell the operator in one line:
   the plan, its tier and when it is due. The row stays `open` and holds no plan `Y`.
2. **Group** — `dyad board stage` prints the batches: the rows, what they share, the deadline, and whether each runs now.
   Record a dependency between two rows as `gates` before relying on the grouping.
3. **Start** — when a batch runs, read each plan against `main` again. For each row run `dyad dwork state <id> planned
   --mandate-preference plan-mandate`, which reads the whole check again; then `dyad board advance <ids> run --expect staged`
   for the batch in one command. The row guard reads the same check on the commit that lands the entry, so an entry written
   another way is refused. Nothing starts by itself: a deadline is shown, late rows at the home's next read, and a unit
   that must act on time keeps its own reminder.
4. **Send back** — a row whose plan changed or no longer passes: `dyad board advance <id> escalate --expect staged
   note=<why>`, before it is planned. It holds no authority, and its plan question is asked. A row already planned has
   started: a departure from its plan is a new plan (Rule-3 Plan).
5. **Run** — one unit for each batch. Each row keeps its own commits, each citing its own d-work, because the push check
   reads every commit against the row it cites.
6. **Ask** — the Dones of a batch may be one batch question, with full evidence for each row (Rule-3, Batch disposition).

## Evidence
Each row's tier and ground, its batch and why the rows share, its start against its deadline, and every row sent back with the
reason. The Staging tab of the Operation Dashboard (`dyad project operation`) shows these from the records and holds no `Y`.

## Whether it helps
Read from the rows alone, on the Staging tab: merged PRs for each done row, staged against not staged, over rows whose plan
works in one zone; beside it, refused Dones and plans asked again. Only the operator turns the preference on or off.
