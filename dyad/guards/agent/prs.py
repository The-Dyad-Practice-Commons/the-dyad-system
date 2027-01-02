#!/usr/bin/env python3
"""PR guard (entity `pr`, agent corpus; Rule-3 owns the plan gate, placed per Rule-11 property 1). Kernel: Python 3.12+.
A PR must cite at least one `d-work #N`; every cited N must be a ledger row at the base commit with
state open, planned or blocked and a `Y plan` disposition (plan gate, E3). A PR lives in The World
(hosting), so the package check has nothing to read; the transaction check (TRANSACTION) reads the
branch's commit messages as the body on any branch but `main`, and skips a range that touches only
`<instance>/d-work/` (`ledger_only`, d-work #191): Rule-2 and Rule-3 class a ledger-only commit as
clerical — it records a prompt or a disposition, it claims no d-work — so the gate never applies to
one. Before #191 it did, and a session fenced off `main` (Rule-1, #23) could push a ledger-only branch
only around the hook, which skipped every other guard too. The row and provenance guards still judge
the range. It skips, for the same reason, a range that touches only `<host>/runbooks/events/`
(`events_only`, d-work #438): monitoring's record is an observation, never a decision, and claims no
d-work either. Each class is judged whole: a range mixing ledger-only and events-only commits is
neither, and goes through the gate. The events guard (`sysadmin/events`) keeps the store append-only.
It skips a range of records-only commits (`dyadlib.records_only`, steward d-work #53), which `main` admits directly.
It skips, last, a range whose base holds no d-work store at all (`dyadlib.read_rows` yields none,
d-work #715): no citation can resolve against a ledger that is not there, so the gate would refuse
every branch — the reference distribution, which ships no instance by design, and a fresh install
before its first row. There it returns one `warning:` line and judges nothing (Rule-20 property 2,
the absent store; the runner prints a warning and never fails on it, #519). One row at the base arms
the gate in full again.
It reads, beside the citations, what each commit touches (`mandate_problems`, steward d-work #43): a row planned only under
the preference `plan-mandate` was asked no plan question because its plan said it touches no governing text, so a commit
citing it that touches any is refused, whatever the plan said.
  PR_BODY="..." BASE_SHA=<sha> prs.py
"""
import sys
if sys.version_info < (3, 12):
    sys.exit("prs.py: Python 3.12+ required")
import os, re, subprocess
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import dyadlib

ENTITY, CORPUS, TRANSACTION = "pr", "agent", True
NAME, OWNER = "pull request", "Rule-3 (plan gate); The World holds it"
FIELDS = ("body",)
CITE = re.compile(r"d-work #(\d+)")
INVARIANTS = [("cite-has-one-group", lambda: CITE.groups == 1)]   # crafts/syseng/rules/invariants.md

def cited(body: str) -> list[int]:
    return sorted({int(m) for m in CITE.findall(body or "")})

def has_plan_y(disposed: str) -> bool:
    """One parsed `disposed` entry *is* a plan-`Y` — `<date> Y plan`, bare or with its note (`(mandate #N)`,
    `(batch #a,#b)`, `(revision N…)`) — read with the row guard's own `entries()` and `PLAN_Y`. Before #250
    this was a substring test over the whole column, so an entry merely mentioning the words (`Y backlog
    (asked: Y plan later)`, `N plan (wanted Y plan)`) opened the gate on a row no plan-`Y` authorized."""
    rg = dyadlib.load_guard("agent", "rows")
    return any(rg.PLAN_Y.match(e) for e in rg.entries(disposed or ""))

def check(body: str, ledger_text: str | None = None, rows: list | None = None) -> list[str]:
    """rows: parsed Row list (Rule-16); ledger_text: a table, kept for tests."""
    ids = cited(body)
    if not ids:
        return ["FAIL [d-work]: PR body cites no 'd-work #N'"]
    if rows is None:
        rows = dyadlib.ledger_rows(ledger_text or "")
    by_id = {r.id: r for r in rows}
    fails = []
    for n in ids:
        row = by_id.get(n)
        if row is None:
            fails.append(f"FAIL [d-work]: #{n} not in ledger"); continue
        if row.state not in ("open", "planned", "blocked"):
            fails.append(f"FAIL [d-work]: #{n} is {row.state}, not open"); continue
        if not has_plan_y(row.disposed):
            fails.append(f"FAIL [d-work]: #{n} has no 'Y plan' disposition (plan gate)")
    return fails

def mandate_problems(root: Path, base: str, head: str, rows: list) -> list[str]:
    """Each commit of base..head judged by the rows it cites (every cited row of the range, for a commit citing none): one
    that touches governing text (`staging.protected`) under a row the mandate alone planned fails. A path in the range's
    whole diff that no commit of its own holds came by a merge, and is judged as an uncited commit's."""
    st = dyadlib.load_module(dyadlib.PKG / "scripts" / "staging.py", "staging")
    only = {r.id for r in rows if st.mandated_only(r.disposed)}
    if not only:
        return []
    commits = dyadlib.range_commits(root, base, head)
    whole = dyadlib.range_paths(root, base, head)
    if commits is None or whole is None:
        return ["FAIL [d-work]: the range could not be read, so no row planned under plan-mandate can be judged"]
    said = {c: cited(subprocess.check_output(["git", "log", "-1", "--format=%B", c], cwd=root, text=True)) for c in commits}
    every = {i for ids in said.values() for i in ids}
    paths = {c: dyadlib.commit_paths(root, c) or [] for c in commits}
    left = sorted(set(whole) - {p for ps in paths.values() for p in ps})
    fails = []
    for name, ids, ps in [(c[:12], said[c], paths[c]) for c in commits] + [("a merge", [], left)]:
        bad = [p for p in ps if st.protected(p)]
        under = sorted(only & (set(ids) or every))
        if bad and under:
            fails.append(f"FAIL [d-work]: {name} touches governing text ({', '.join(bad)}) under {', '.join(f'#{i}' for i in under)}, "
                         f"planned only under plan-mandate{'' if ids else ' (it cites no row of its own)'}: ask the plan question (Rule-3 Scope)")
    return fails

def check_package(root: Path | None = None, pkg: Path = dyadlib.PKG) -> list[str]:
    """Nothing in a store: a PR is in The World (Rule-14)."""
    return []

def ledger_only(root: Path, base: str, head: str) -> bool:
    """The range's own commits (three-dot) touch only `<instance>/d-work/` — `dyadlib.ledger_only`,
    rename detection off, so a move of code into the ledger is never read as ledger-only (#191)."""
    return dyadlib.ledger_only(root, base, head)

def events_only(root: Path, base: str, head: str) -> bool:
    """The range's own commits (three-dot) touch only `<host>/runbooks/events/` — `dyadlib.events_only`,
    read as `ledger_only` is (#438)."""
    return dyadlib.events_only(root, base, head)

def check_transaction(root: Path, base: str, head: str) -> list[str]:
    """On a branch: the commit messages of base..head are the body; rows read at the base. A
    ledger-only range (`ledger_only`, #191) or an events-only one (`events_only`, #438) is clerical and
    cites nothing; a range mixing the two is neither. A base holding no row store at all is a repository
    with no ledger to cite — the reference distribution, a fresh install before its first row — where
    the gate warns and judges nothing (Rule-20 property 2, absent store; d-work #5)."""
    if subprocess.check_output(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=root, text=True).strip() == "main":
        return []
    if ledger_only(root, base, head) or events_only(root, base, head) or dyadlib.records_only(root, base, head):
        return []
    if not subprocess.check_output(["git", "rev-list", f"{base}..{head}"], cwd=root, text=True).strip():
        return []   # an empty range claims nothing: a detached HEAD at the base, as `automaton sweep --stores` runs (#617)
    rows = dyadlib.read_rows(root, at=base)
    if not rows:
        return [f"warning: no d-work store at {base}: the plan gate judges nothing here (Rule-20 p2, absent store)"]
    body = subprocess.check_output(["git", "log", "--format=%B", f"{base}..{head}"], cwd=root, text=True)
    return check(body, rows=rows) + mandate_problems(root, base, head, rows)

def describe(root: Path, pkg: Path = dyadlib.PKG) -> dict:
    return {"store": "The World (hosting): a PR against `main`", "parser": "`prs.cited` over the PR body (or a branch's commit messages)",
            "observed": 0, "note": "cites `d-work #<id>`; the gate reads the row at the base commit (state open, planned or blocked; `Y plan`)",
            "fields": [("body", "text", "at least one `d-work #<id>` citation", True, "", "prs.FIELDS")]}

def main():
    root = dyadlib.repo_root()
    base = os.environ.get("BASE_SHA", "HEAD")
    try:
        rows = dyadlib.read_rows(root, at=base)
    except (subprocess.CalledProcessError, ValueError) as e:
        print(f"FAIL [d-work]: no ledger rows at base ({e})", file=sys.stderr); return 1
    fails = check(os.environ.get("PR_BODY", ""), rows=rows)
    for f in fails:
        print(f, file=sys.stderr)
    if not fails:
        print("d-work link OK:", " ".join(str(i) for i in cited(os.environ.get("PR_BODY", ""))))
    return 1 if fails else 0

dyadlib.enforce(INVARIANTS, __name__)   # Rule-12 p1: the fail-loud check, at import (crafts/syseng/rules/invariants.md p1, #203)

if __name__ == "__main__":
    sys.exit(main())
