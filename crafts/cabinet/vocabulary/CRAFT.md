# cabinet craft vocabulary (Tended terms)

One row per term; `rule` names the craft rule (`../rules/<rule>.md`) that owns it. A craft term is referenced,
never defined, by the agent vocabulary (`dyad/vocabulary/VOCABULARY.md`, Rule-6 Boundaries), as `cabinet:<term>`;
no agent term is redefined here — `seat`, `holder`, `presence file`, `mandate`, `mandate scope`, `accreted
row`, `mode`, `escalation` and `unit name` are the core's, and since steward #49 so are `home`, `area` and `unit`, in place of
this craft's `cos`, `secretary`, `desk`, `cos-board` and `program unit` (`dyad/vocabulary/crosswalk.md`; what each does here is
`../rules/organization.md` §1) — so this table holds only what the organization adds. A bare "handle" is left undefined: the text uses it in several senses (a unit name's last
token, an operator's token, a system's short name, a hosting account), so each is a compound term below, and "handle"
alone is never a term of this craft (steward d-work #29). Checked by the craft guard (`dyad craft check cabinet`).

| term | definition | rule |
|------|------------|------|
| charter | a standing grant the operator holds, content-scoped (#253 R23–R26); a unit's is one row of the mandates table — the function it serves, its domain (what it owns), its fence (the paths and acts its rows may touch), its ceiling (how many rows it may accrete under one plan), its escalations (what returns to the operator) and its revocation (the preferences-zone change that ends it); held by the operator, read by the unit | organization |
| roll-up | the one line per unit the home reads at every reply while a program runs — children held, open questions, the oldest and the stale — folded to at most seven lines for one reader: a channel limit, never the span of control, which counts dyad units (organization §1); never the units' own evidence restated | organization |
| function | the first token of a unit name and the first column of the mandates table: what the operator watches on that unit's board — `program`, `counsel`, `audit`, `engineer`, `distribute`, `operate`, `communicate`, `orchestrate` in the default organization; a verb for a flow, a noun only for the portfolio | naming |
| topic | the optional middle token of a unit name: the one subject a unit holds when it has no whole domain (`engineer-ledgerd-<hp>`), or, for `program`, the operator handle in a multi-operator tree | naming |
| holder handle | the last token of a unit name, written `<hp>`: the first eight hex characters of the harness session id the unit's holder runs under (`CLAUDE_CODE_SESSION_ID`), telling two holders of one function or topic apart and pairing a presence file with its harness session; a handle, never a proof of identity — the core's `holder` line says what the process says (#295) | naming |
| operator handle | the middle token of `program-<operator>-<hp>`: the token naming whose home it is in a tree of several operators, and the `<operator>` of that cabinet's cross-row file `_cos-<operator>.md`; absent in a one-operator tree, whose home is `program-<hp>` | naming |
| system handle | the system's short name that leads a session title, `<system handle>/<scope>`: the core's preference `system-handle` when the system sets one, else the initials of the checkout directory's hyphenated name (`ds` for `dyad-system`); `dyad session name --system` overrides both | naming |
| title scope | the part of a session title after the system handle (`scope` in `<system>/<scope>`; sysadmin's `scope` is another term): a function's scope for the home and an area — `home` for the home, an area's domain noun — one `domain:` line per function, chosen by `dmc:function-scope` (the function word when none); any other unit's topic; what a session list clipped at about twenty characters still shows | naming |
| unit type | a function word and what goes with it as data: its label (its title scope's noun with a capital) and its purpose, one plain line; the craft's in `guards/seats_rules.txt`, the operator's own in `preferences-corpus/unit_types.txt`; it configures words and never authority, which is the charter's (steward #46) | naming |
