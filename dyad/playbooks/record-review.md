# Play-book: record review (core craft, `dyad-operator`; steward d-work #53)

How the operator edits typed records and how the agent takes the edits in. A typed record is a file of `<instance>/records/`
(Rule-16 Store). Its type is a record too,
`<instance>/records/record-type/<name>.toml`, made from the example in `dyad/templates/records/`.

## Trigger
- `dyad board resume` prints `records: <n> edit(s) not yet reconciled`.
- The agent is about to read or change records for its work.
- The operator says records were edited.

## The operator
Edits any number of records on `main`, in any editor of the repository: a text editor on a clone, or GitHub's own page. Each
record is one TOML file, and a long text a Markdown file beside it. A save is a commit, and costs the agent nothing. The
fields `id`, `type`, `created` and `source` stay as they are; `updated` and `by` are written by the library, which keeps your
comments and the order of your lines. A form that saves through the library (`typed_records.save`) checks before it saves, and
its saves need no reconcile.

To look at records, and at everything else the repository holds: `dyad navigator` in the clone opens one live page. Typed
records are edited there by a form, each save is checked and is one commit in the clone, and **Send** pushes them. The system's own
records are read only there. It costs the agent nothing. `git pull` first, for what others landed. To shape a page: `dyad/templates/surface.md`.

## Steps
1. **Reconcile** — `dyad record reconcile`. It fetches `main`, accepts every edit that passes, and lands them in one commit.
   Ten edits or one take the same single step. Nothing new: it says so and lands nothing.
2. **Ask** — for each `not reconciled` line, say to the operator what the edit was, why it cannot stand, and one way to mend
   it. Never mend it unasked, never put back a deleted file unasked, and do no work that rests on that record.
3. **Mend** — on the operator's answer the operator edits again, or the agent restores the last accepted text from git and
   applies the answer by `dyad record set`. Then step 1.

## What it never carries
A `Y`, a merge, a release or any other answer is given in chat (Rule-2). Rows, plans, the board and the inbox are no typed
records. A type or a view in use is changed by a pull request, which `save` prepares as a branch; a draft
is a record as any other. No credential is stored in a record.

## When it runs without the agent
The automaton's run reconciles too (`dyad automaton run`), by code alone. What fails waits for the home's next
`dyad board resume`. No clock starts it (Rule-14 property 3).

## Evidence
The `accepted` and `not reconciled` lines, the landed commit, and each failure's answer. The Records tab of the Operation
Dashboard (`dyad project operation`) shows every record by area and status, with what is not yet reconciled marked.
