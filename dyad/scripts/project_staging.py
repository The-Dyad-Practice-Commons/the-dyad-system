#!/usr/bin/env python3
"""The Staging tab of the Operation Dashboard (dyad/playbooks/staging.md; steward d-work #43). Kernel: Python 3.12+, git.

`VIEW` and `view(root, now)` as `project_operation.py` reads them: the staged rows in lanes by tier, their batches in the
order they will run, then the audit — for every row ever staged, each fact beside the record that holds it, a path at a
commit. A past phase is read from git, since the board store is overwritten. A fact no record holds is shown as missing.
Built of the page's own `drawer` and `row_drawer`, so a row reads here as it does in every tab, its project included.
With nothing ever staged the view is empty and the page shows no tab. Read-only, and no `Y` is given here.
  project_staging.py        print the batches, as `dyad board stage`, and how many rows the audit holds
"""
import sys
if sys.version_info < (3, 12):
    sys.exit("project_staging.py: Python 3.12+ required")
import datetime, re, subprocess
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dyadlib, staging
from project_operation import drawer, esc, facts, link, row_drawer

VIEW = ("staging", "Staging", 30)
LANES = (("now", "Now"), ("asap", "As soon as possible"), ("convenience", "Within a day"), ("optimal", "Within three days"),
         ("not-urgent", "Not urgent, no deadline"))
STAGED_ENTRY = "^phase: staged"
INVARIANTS = [("a-lane-for-every-tier", lambda: [k for k, _ in LANES] == list(staging.TIERS))]   # crafts/syseng/rules/invariants.md
dyadlib.enforce(INVARIANTS, __name__)


def git(root: Path, *a: str) -> str:
    r = subprocess.run(["git", *a], cwd=root, capture_output=True, text=True, env=dyadlib.git_env())
    return r.stdout if r.returncode == 0 else ""


def ever_staged(root: Path) -> list[int]:
    """The rows whose board entry was `staged` at some commit."""
    rel = dyadlib.instance_rel(root)
    names = git(root, "log", "--format=", "--name-only", f"-G{STAGED_ENTRY}", "--", f"{rel}/d-work/board") if rel else ""
    return sorted({int(m) for m in re.findall(r"/board/(\d+)\.md$", names, re.M)})


def versions(root: Path, rid: int) -> list[dict]:
    """[{sha, phase, tier, due, since, note}] of every committed version of the row's board entry, oldest first; a commit
    that dropped the entry has phase None."""
    b, rel = dyadlib.load_guard("agent", "board"), f"{dyadlib.instance_rel(root)}/d-work/board/{rid}.md"
    out = []
    for sha in git(root, "log", "--reverse", "--format=%H", "--", rel).split():
        f = b.parse(git(root, "show", f"{sha}:{rel}"))[0]
        try:
            sub = b.phase_of(f["phase"])[1] if f.get("phase") else {}
        except ValueError:
            sub = {}
        out.append({"sha": sha, "phase": b.phase_name(f), "tier": b.first(sub, "tier"), "due": b.first(sub, "due"),
                    "since": f.get("since", ""), "note": f.get("note", "")})
    return out


def story(vs: list[dict]) -> dict:
    """{staged: [version], started: version | None, back: [version]} read from one row's versions: each staging, the start
    after the last one, and each time the row was sent back to be asked."""
    staged_, back, started, prev = [], [], None, None
    for v in vs:
        if v["phase"] == "staged" and (prev is None or prev["phase"] not in ("staged", "held")):
            staged_.append(v); started = None
        elif prev and prev["phase"] == "staged" and v["phase"] == "building":
            started = v
        elif prev and prev["phase"] == "staged" and v["phase"] == "plan-ready":
            back.append(v)
        prev = v
    return {"staged": staged_, "started": started, "back": back}


def at(rel: str, sha: str) -> str:
    return f' <small>{esc(rel)} @ {esc(sha[:12])}</small>'


def last(disposed: str, word: str) -> str:
    es = [e for e in dyadlib.load_guard("agent", "rows").entries(disposed or "") if re.search(rf"\bY {word}\b", e)]
    return es[-1] if es else ""


def audit_rows(root: Path, ids: list[int], rows: dict, label) -> list[str]:
    """One drawer per row ever staged, each fact with its record."""
    b, rel, head = dyadlib.load_guard("agent", "board"), dyadlib.instance_rel(root), git(root, "rev-parse", "HEAD").strip()
    told = {i: story(versions(root, i)) for i in ids}
    out = []
    for i in reversed(ids):
        s, r = told[i], rows.get(i)
        board, row = f"{rel}/d-work/board/{i}.md", f"{rel}/d-work/rows/{i}.md"
        v, go = s["staged"][-1] if s["staged"] else None, s["started"]
        due, went = b.parse_since(v["due"]) if v and v["due"] else None, b.parse_since(go["since"]) if go else None
        mates = [j for j in ids if j != i and go and told[j]["started"] and told[j]["started"]["sha"] == go["sha"]]
        entry = lambda w: esc(e) + at(row, head) if r and (e := last(r.disposed, w)) else ""
        pairs = [("intent", entry("intent")),
                 ("tier", esc(v["tier"]) + at(board, v["sha"]) if v else ""),
                 ("ground", esc(v["note"]) + at(board, v["sha"]) if v and v["note"] else ""),
                 ("staged", esc(v["since"]) + at(board, v["sha"]) if v and v["since"] else ""),
                 ("due", "no deadline" if v and v["tier"] == "not-urgent" else esc(v["due"]) + at(board, v["sha"]) if due else ""),
                 ("started", esc(go["since"]) + (f", {'on time' if went <= due else 'late'}" if due and went else "") + at(board, go["sha"])
                  if go else "not started" if r and r.state not in dyadlib.TERMINAL_STATES else ""),
                 ("batch", "with " + " ".join(link(f"row-{j}", label(j)) for j in mates) if mates else "alone" if go else "not started"),
                 ("sent back", "; ".join(esc(x["note"] or x["since"]) + at(board, x["sha"]) for x in s["back"]) or "no"),
                 ("staged before", "; ".join(f"{esc(x['tier'])}, {esc(x['since'])}" + at(board, x["sha"]) for x in s["staged"][:-1]) or "no"),
                 ("done", entry("done") or ("not yet" if r and r.state not in dyadlib.TERMINAL_STATES else ""))]
        says = "sent back" if s["back"] and not go else "started" if go else "staged"
        out.append(drawer(esc(label(i)), f'{esc(r.title if r else "")} <small>{says}</small>', facts(pairs), id=f"audit-{i}"))
    return out


def measure(root: Path, staged_ids: set[int], rows: dict) -> dict[str, tuple[int, int, int, int]]:
    """{staged | not staged: (rows, merged PRs, refused Dones, plans asked again)} over the done rows that merged a PR and
    whose plan works in one zone; a PR that serves two rows counts once."""
    rg, got = dyadlib.load_guard("agent", "rows"), {True: [], False: []}
    for i, r in rows.items():
        prs = {n for n, _ in rg.PR_AT.findall(rg.operative_done(r.disposed) or "") if n} if r.state in dyadlib.TERMINAL_STATES else set()
        if prs and len(staging.roots(root, i)) == 1:
            es = rg.entries(r.disposed)
            got[i in staged_ids].append((prs, sum(" N done" in e for e in es), max(0, sum(bool(rg.PLAN_Y.match(e)) for e in es) - 1)))
    return {name: (len(g), len(set().union(*(p for p, _, _ in g))), sum(n for _, n, _ in g), sum(a for _, _, a in g))
            for name, g in (("staged", got[True]), ("not staged", got[False]))}


def view(root: Path, now: datetime.datetime) -> str:
    """The tab, or "" when no row was ever staged."""
    b = dyadlib.load_guard("agent", "board")
    entries = b.load(root)
    es, ever = staging.staged(entries), ever_staged(root)
    if not es and not ever:
        return ""
    rows, on = {r.id: r for r in dyadlib.read_rows(root)}, dyadlib.slugs_on(root)
    board = {int(n): f for n, f in entries if n.isdigit()}
    label = lambda i: dyadlib.row_label(i, rows, on)
    itself = lambda i, name="": row_drawer(i, rows, board.get(i, {}), on, now, name=name) if i in rows else ""
    bs = staging.batches(root, entries, now)
    mates = {i: [j for j in x["ids"] if j != i] for x in bs for i in x["ids"]}
    due = lambda d: f"due {staging.minute(d)}, {'passed' if d <= now else b.age(staging.minute(now), d) + ' left'}" if d else "no deadline"
    late = sum(1 for e in es if e["due"] and e["due"] <= now)

    def waiting(e: dict) -> str:
        i = e["id"]
        pairs = [("due", esc(due(e["due"]).removeprefix("due "))), ("ground", esc(e["note"])), ("staged", esc(staging.minute(e["since"])) if e["since"] else ""),
                 ("unit", link(f"unit-{e['unit']}", e["unit"])), ("with", " ".join(link(f"row-{j}", label(j)) for j in mates.get(i, [])) or "no other row")]
        return drawer(esc(label(i)), f'{esc(rows[i].title if i in rows else "")} <small>{esc(due(e["due"]))}</small>',
                      facts(pairs) + itself(i, "The row itself"), id=f"staged-{i}")

    def batch(x: dict) -> str:
        pairs = [("unit", link(f"unit-{x['unit']}", x["unit"])), ("shares", esc(", ".join(x["roots"]))), ("why", esc(x["why"]))]
        return drawer("Runs now" if x["runs"] else "Waits", f'{esc(" ".join(map(label, x["ids"])))} <small>{esc(due(x["due"]))}</small>',
                      facts(pairs) + "".join(map(itself, x["ids"])), x["runs"])

    out = [f'<p class="lead">{len(es)} staged, {late} past the deadline; {len(ever)} ever staged. Preference plan-mandate: '
           f'{esc((dyadlib.preference(staging.MANDATE, root) or "off").strip())}.</p>']
    for tier, title in LANES:
        if (here := [e for e in es if e["tier"] == tier]):
            out.append(drawer(title, str(len(here)), "".join(map(waiting, here)), True, "top"))
    if bs:
        out.append(drawer("Batches, in running order", f"{sum(x['runs'] for x in bs)} of {len(bs)} run now", "".join(map(batch, bs)), cls="top"))
    if ever:
        out.append(drawer("Audit", f"{len(ever)} ever staged, each fact beside its record", "".join(audit_rows(root, ever, rows, label)), cls="top"))
    lines = [f"{name}: {n} done rows, {p} merged PRs ({p / n:.2f} a row), {nd} refused Dones, {again} plans asked again" if n else f"{name}: no done row yet"
             for name, (n, p, nd, again) in measure(root, set(ever), rows).items()]
    return "".join(out) + drawer("Whether it helps", "done rows that merged a PR and whose plan works in one zone",
                                 "".join(f"<p>{esc(x)}</p>" for x in lines), cls="top")


def main() -> int:
    root = dyadlib.repo_root()
    print("\n".join(staging.stage_lines(root)))
    print(f"ok   [project] staging: {len(ever_staged(root))} row(s) ever staged")
    return 0


if __name__ == "__main__":
    sys.exit(main())
