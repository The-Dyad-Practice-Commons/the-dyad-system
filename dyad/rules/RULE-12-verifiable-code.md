# Rule-12: verifiable code

**Intent:** Choose, among the implementation paths that satisfy a plan, the one that leaves
behind reusable code carrying a mechanical check.
**Target:** an implementation path

## Boundaries (out of scope)
- The package's structure and its tested install — Rule-11.
- What any guard checks — the System Requirements Rule that owns it.
- Importing versus authoring code — Rule-13. Kernel versus library — Rule-14.
- Scope: the plan's (Rule-3). Rule-12 chooses among realizations of the plan; it never widens it.
- The design of a check — mechanical wherever it can be, inference stated where it cannot — and
  where a guard or a projector lives: the sysarch craft's `crafts/sysarch/rules/guards.md` and
  `crafts/sysarch/rules/projection.md`. Rule-12 keeps the sentence Rule-2's Binding relies on:
  code carries a check that runs (#160).
- How the code is written so it stays verifiable — code over inference, the chosen path and its
  reuse yield, the test mapping, the invariant protocol's form and the `assert` ban: the syseng
  craft's `crafts/syseng/rules/verifiable-code.md` and `crafts/syseng/rules/invariants.md` (#162).
- Which checks the whole system is read against, and in what order — the audit play-book
  (`dyad/playbooks/audit.md`), whose self-diagnostic runs two kinds of check at two scopes: a **coded
  check** (a test, a guard or an invariant — what property 1 requires every module to carry) and a
  **prose claim**, read against a written attack — the inference this Rule says is stated where code
  cannot run. Rule-12 keeps the two names; the play-book keeps the levels, the gate and the budget (#381). The
  self-diagnostic reads its coded checks from the automaton sweep's report (Rule-14 property 3) and runs only the
  prose claims; no step runs a coded check a second time (#619).

## Conditions (triggers)
- A plan admits more than one realization.
- Code is added to the package.
- A check runs by inference where code could run it.

## Properties
1. Code entering the package carries its mechanical check, run in CI; code without a check
   is not verifiable and does not enter. The check a module carries for its own data model is
   its invariants (vocabulary), in two lists. The pure ones, listed in `INVARIANTS`, are a
   fail-loud check (vocabulary): the module enforces them at import
   (`dyadlib.enforce(INVARIANTS, __name__)`), so a false one fails every import of the module, and
   nothing switches it off. The ones that read the package tree or load modules, listed in
   `TREE_INVARIANTS`, never run at import. The runner's pass runs both lists before any check and
   reports each module as `[invariant]`; a false invariant is an incident (Rule-3). A fail-loud
   check at a strategic point is that code's mechanical check, and a test that only exercises its
   condition is redundant with it. The lists' form, the placement criterion and the test mapping
   are the syseng craft's (`crafts/syseng/rules/invariants.md`,
   `crafts/syseng/rules/verifiable-code.md`); the runner runs both.
2. The suite is run by the runner, not by hand. Rule-14 property 3's pre-push path runs it on every
   push whose range touches anything outside `<instance>/d-work/` and is neither records-only nor events-only (Rule-3,
   Ledger: every commit touching nothing outside `<runbooks>/events/`, #438), so by the time the agent asks for
   a done-`Y` the gate has already run what a hand-run would have run. That path alone may skip the
   suite when a suite memo on this checkout proves the same tree already passed every root in the
   same environment; `check --evidence` never reads one, so the merge evidence always observes
   (Rule-2, Binding; Rule-14 property 3). The memo also records the tree's **code** — the tree with `<instance>/d-work/`
   and `<runbooks>/events/` pruned — so a pushed tree that differs from a memoized one only there, as a re-merge after a
   ledger-only drift does, skips with one line naming both trees; and that path skips too when the pushed tree's code
   equals the code of a head an operative `Y done` on the base names, the head whose evidence the operator ratified the
   merge on, with one line naming the row and the head. That skip trusts evidence run in another unit's environment for
   identical code: the operator's decision on plan #562, given with its plan-`Y`. Any path outside those two stores
   changes the code, so code the evidence did not pass is never skipped, and the guards judge every pushed tree. The
   pre-push path runs every transaction guard and the state checks of the records the push touches; the whole-store
   state guards run in the automaton sweep after each ledger push, and the suite in the hosting's environment after each
   landed merge (Rule-14 property 3, #564, #617), which is also where the suite corroborates the skip above. That path also skips a test root whose installed tree is
   byte-identical to its craft registry row (Rule-11 property 2) — a Tended craft's root only while
   the core's tree is too — unless the pushed range changes the registry; `check --evidence` runs
   every root. One target — a module, a
   class, a method — is run while fixing it, through `dyad check --tests <target>`, which is the
   same child the runner spawns; a target that resolves to no test root or module is refused, never run as an empty
   suite (#592). A hand-typed `unittest` over a whole test root is not an error and
   nothing refuses it; it is the expensive path, because it does not set the environment the runner
   sets for itself and so pays about three times (120 s against 40 s on the core root, measured in
   `agent-corpus/audits/2026-09-24-performance-bottlenecks.md`), and it re-runs what the gate will
   run again. Which environment and which child: `check_rule_12` and `cmd_tests` in
   `dyad/scripts/package.py`.

## Enforcement
Rule-12 owns its check — package code carries a mechanical check — implemented as a function that
Rule-11's runner (`package.py check`) invokes, `check_rule_12`: the tests pass, one `unittest`
suite per test root (`dyad/tests/`, whose `guards/<corpus>/` subdirectories are packages, and each
Tended craft's `crafts/<craft>/tests/`, discovered by the runner, #155). Which module maps to which test file is the syseng craft's guard
(`crafts/syseng/guards/tests.py`, registry label `syseng/tests`); which module must declare an
invariant and that none uses `assert` is its guard `crafts/syseng/guards/invariants.py`
(`syseng/invariants`); whether every invariant holds is each module's own import for `INVARIANTS`
(`dyad/scripts/dyadlib.py` `enforce`) and the runner's pass for both lists (`dyadlib.check_invariants`,
`dyad/scripts/package.py` `invariant_modules`, where a module whose import fails is one red line). The
runner owns no check semantics (S4).

## Provenance
Its history is in its falsification record: `../falsification/rules/rule-12-verifiable-code.md`.

Set: System Requirements (kernel; content: crafts/sysarch/rules/guards.md, crafts/syseng/rules/verifiable-code.md, crafts/syseng/rules/invariants.md).
