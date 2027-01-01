#!/usr/bin/env python3
"""Row staging under the preference `plan-mandate` (dyad/playbooks/staging.md; steward d-work #43). Kernel: Python 3.12+.

Under `plan-mandate: on` an accepted intent stands for the plan question of a row whose plan the **fence** admits. The
row waits, `staged` on the board and `open` in the ledger, until its batch starts; only then is it planned. This module
holds the fence, the deadlines and the batches, read by the verb (`dyad dwork state <id> planned --mandate-preference
plan-mandate`), the board (`board advance … stage`, `board stage`, the closing line), the push gate (`guards/agent/prs.py`)
and the dashboard's Staging tab (`project_staging.py`).

The fence fails closed: a plan it cannot read whole is refused, and the plan question is asked. Paths are read by the
presence guard's reader (`sessions.files_read`), which also says what it dropped. The plan must state `acts: none`; that
line is the agent's statement, never a proof, and the word list is only a second net. What a plan left out, the push gate
catches by reading the commit itself. The same fence is read again over every commit that writes the mandate's entry
(`entry_problems`, called by the row guard), so the entry cannot be written around the verb.

It authorizes nothing and writes nothing.
"""
import sys
if sys.version_info < (3, 12):
    sys.exit("staging.py: Python 3.12+ required")
import datetime, re, subprocess
from pathlib import Path
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import dyadlib

MANDATE = "plan-mandate"
BATCH_MIN = "batch-min"                                                  # the tunable, declared by dmc:batch-share
ENTRY = f"Y plan (mandate preference {MANDATE})"                         # the `disposed` entry, without its date
TIERS = {"now": 64, "asap": 256, "convenience": 1024, "optimal": 4096, "not-urgent": None}   # dmc:urgency-tier, minutes
GOVERNING = re.compile(                                                  # text that decides what the agent may do
    r"(?:^|/)(?:rules|vocabulary|dmc|playbooks|preferences-corpus)/"
    r"|(?:^|/)(?:CLAUDE|MANDATES|PREFERENCES|RULE-[^/]*)\.md$", re.I)
ACTS = re.compile(r"(?im)^[ \t>*_`-]*acts\b[*_`]*:[*_`]*[ \t]*(.*?)[ \t]*$")
RECORDS = re.compile(r"^(?:dyad|crafts/[^/]+)/falsification/")            # records about a Rule, which decide nothing
OLDER = ("hardening-mandate", "attention-mandate")                       # mandates over a class of row, never judged here
NEVER_CARRIED = re.compile(r"\b(?:destructive|release (?:v|[a-z][a-z0-9-]*-v)\d|releases? (?:a |the )?tag|intake|publish\w*|"
                           r"preference value)\b", re.I)                 # Rule-2 Binding's list, as words: a second net only
MUTATION = re.compile(r"^(?:mutation|plan)\b|\brevision\b", re.I)        # the sections the word list reads, by heading
INTENT = re.compile(r"\d{4}-\d{2}-\d{2} ([YN]) intent\b")
PLAN_N = re.compile(r"\d{4}-\d{2}-\d{2} N plan\b")

INVARIANTS = [   # crafts/syseng/rules/invariants.md
    ("tiers-rise", lambda: (m := [v for v in TIERS.values() if v]) == sorted(set(m)) and TIERS["not-urgent"] is None),
    ("governing-text-is-protected", lambda: all(protected(p) for p in (
        "dyad/rules/RULE-3-d-work.md", "crafts/x/rules/a.md", "workstation-corpus/rules/a.md", "dyad/vocabulary/VOCABULARY.md",
        "crafts/x/vocabulary/CRAFT.md", "dyad/dmc/urgency-tier.jsonld", "crafts/x/dmc/a.jsonld", "dyad/playbooks/staging.md",
        "CLAUDE.md", "dyad/CLAUDE.md", "preferences-corpus/MANDATES.md", "preferences-corpus/PREFERENCES.md",
        "dyad/templates/PREFERENCES.md", "crafts/x/templates/mandates.md"))),
    ("other-text-is-not", lambda: not any(protected(p) for p in (
        "dyad/scripts/a.py", "dyad/falsification/rules/rule-3-d-work.md", "dyad/tests/guards/agent/test_rules.py", "README.md"))),
]


def _guard(entity: str, corpus: str = "agent"):
    return dyadlib.load_guard(corpus, entity)


class Tree:
    """The files the fence reads: a checkout's own, or those of one commit (`sha`), so a landed entry is judged on the tree
    that carries it."""
    def __init__(self, root: Path, sha: str | None = None):
        self.root, self.sha, self.inst = root, sha, dyadlib.instance(root)
        self.rel = dyadlib.instance_rel(root) or ""

    def git(self, *a: str) -> str | None:
        r = subprocess.run(["git", *a], cwd=self.root, capture_output=True, env=dyadlib.git_env())
        return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else None

    def text(self, rel: str) -> str | None:
        if self.sha:
            return self.git("cat-file", "blob", f"{self.sha}:{rel}")
        p = self.root / rel
        return p.read_text(encoding="utf-8", errors="replace") if p.is_file() else None

    def store(self, name: str, rid: int) -> str | None:
        """Row `rid`'s file of one d-work store (`plans`, `board`, `provenance`)."""
        if self.sha:
            return self.text(f"{self.rel}/d-work/{name}/{rid}.md")
        p = self.inst / "d-work" / name / f"{rid}.md"
        return p.read_text(encoding="utf-8", errors="replace") if p.is_file() else None

    def kind(self, rel: str) -> str | None:
        """`file`, `dir` or None."""
        if self.sha:
            return {"blob": "file", "tree": "dir"}.get((self.git("cat-file", "-t", f"{self.sha}:{rel.rstrip('/').removeprefix('./')}") or "").strip())
        p = self.root / rel
        return "dir" if p.is_dir() else "file" if p.is_file() else None

    def preference(self, key: str) -> str | None:
        return _guard("rows").preference_at(self.sha, key, self.root) if self.sha else dyadlib.preference(key, self.root)


# ---- the fence
def protected(path: str) -> bool:
    """Whether `path` is governing text: a Rule, `CLAUDE.md`, a charter, preference text, or a file of a `vocabulary/`,
    `dmc/` or `playbooks/` directory, core, craft or instance. A falsification record is none."""
    return bool(GOVERNING.search(path)) and not RECORDS.match(path)


def unplain(path: str, tree: Tree) -> str | None:
    """Why `path` does not name one file, or None: a pattern, a directory, a path that climbs, or a bare name that
    could stand in any directory — each could hide governing text."""
    if "*" in path:
        return "a pattern"
    if ".." in path.split("/"):
        return "a path that is not plain"
    at = tree.kind(path)
    if path.endswith("/") or at == "dir":
        return "a directory"
    if "/" not in path and at != "file":
        return "a name with no directory"
    if not Path(path).suffix and at != "file":
        return "a name that may be a directory"
    return None


def files_problems(text: str, tree: Tree) -> list[str]:
    """Why the files a plan touches cannot be read whole, or may not be touched; [] when every one is read and free."""
    paths, dropped = _guard("sessions").files_read(text)
    if not paths:
        return ["it names no file: add a `files touched:` line listing every path"]
    out = [f"`files touched:` names {p!r}, {why}" for p in paths if (why := unplain(p, tree))]
    lost = [d for d in dropped if re.search(r"[/\\{}\s]", d) or tree.kind(d)]   # prose words alone are no path
    out += [f"`files touched:` holds {d[:80]!r}, which cannot be read as one file" for d in dict.fromkeys(lost)]
    read = len(re.findall(r"(?im)^\s*files touched(?: \([^)]*\))?:", text))
    seen = sum(1 for line in text.splitlines() if _guard("plans")._FILES.match(line))
    if seen > read:                                        # the plan guard's looser reading finds a list this one cannot
        out.append("a second `files touched` list is not in the form this check reads (`files touched: <path>, …`)")
    bad = [p for p in paths if protected(p.removeprefix("./"))]
    return out + ([f"it touches governing text ({', '.join(bad)})"] if bad else [])


def acts_problems(text: str) -> list[str]:
    """Why a plan's acts are not carried: no `acts:` line, one that is not `none`, or a listed word in its mutation part
    (the whole text when no section is one)."""
    lines = ACTS.findall(text)
    if not lines:
        return ["it has no `acts: none` line"]
    if (other := [v for v in lines if v.strip("`*_. ").lower() != "none"]):
        return [f"it states acts: {'; '.join(v or '(empty)' for v in other)}"]
    parts = re.split(r"(?m)^## +(.*)$", text)
    mut = "\n".join(body for head, body in zip(parts[1::2], parts[2::2]) if MUTATION.search(head.strip())) or text
    words = sorted({m.group(0).lower() for m in NEVER_CARRIED.finditer(mut)})
    return [f"its mutation names an act no mandate carries ({', '.join(words)}; Rule-2 Binding)"] if words else []


def admission_problems(row, root: Path, sha: str | None = None) -> list[str]:
    """Why `row`'s plan question is still asked, [] when the mandate stands for it: the preference is not `on`; the row
    is not open, holds no accepted intent, holds a plan `Y` already, or was refused a plan since; or the fence refuses.
    `sha`: read the tree of that commit in place of the checkout."""
    tree = Tree(root, sha)
    value = (tree.preference(MANDATE) or "off").strip()
    if value != "on":
        return [f"preference {MANDATE} is {value!r}; the mandate stands only while it is `on`"]
    if row.state != "open":
        return [f"the row is {row.state}, not open"]
    rg = _guard("rows")
    es = rg.entries(row.disposed)
    intents = [(i, m[1]) for i, e in enumerate(es) if (m := INTENT.match(e))]
    if not intents or intents[-1][1] != "Y":
        return ["it holds no accepted intent (`Y intent`)"]
    if any(rg.PLAN_Y.match(e) for e in es):
        return ["it already holds a plan `Y`"]
    if any(PLAN_N.match(e) for e in es[intents[-1][0]:]):
        return ["its plan was asked and refused (`N plan`)"]
    if (text := tree.store("plans", row.id)) is None:
        return ["it has no plan file"]
    return files_problems(text, tree) + acts_problems(text)


def start_problems(row, root: Path, sha: str | None = None) -> list[str]:
    """Why `row` may not be planned under the mandate now: `admission_problems`, or it is not staged on the board."""
    if (why := admission_problems(row, root, sha)):
        return why
    b = _guard("board")
    phase = b.phase_name(b.parse(Tree(root, sha).store("board", row.id) or "")[0])
    return [] if phase == "staged" else [f"it is at {phase or 'no phase'} on the board, not staged"]


def grant(root: Path, sha: str | None = None) -> tuple[str, str] | None:
    """(words, date) of the entry the preference's description names as its grant (`granted: d-work #<id> entry <n>`), or
    None when it names none or the record does not hold it."""
    tree = Tree(root, sha)
    block = re.search(rf"^- `{MANDATE}`.*?(?=^- `|\Z)", tree.text(dyadlib.PREFERENCES_REL) or "", re.M | re.S)
    m = re.search(r"granted: d-work #(\d+) entry (\d+)", block.group(0)) if block else None
    got = [e for e in _guard("provenance").parse(tree.store("provenance", int(m[1])) or "") if e["n"] == m[2]] if m else []
    return (got[0]["text"], got[0]["date"]) if got and got[0]["kind"] in ("prompt", "disposition") and got[0]["text"].strip() else None


def names_mandate(entry: str) -> bool:
    """Whether a plan-`Y` entry claims this mandate, in any spelling: it names it, or names a mandate preference that is
    neither of the older two. One that claims it must be exactly `ENTRY`."""
    if not _guard("rows").PLAN_Y.match(entry):
        return False
    e = re.sub(r"[\s_-]+", "-", entry.lower())
    return MANDATE in e or ("mandate-preference" in e and not any(f"mandate-preference-{k})" in e for k in OLDER))


def entry_problems(before, after, root: Path, sha: str) -> list[str]:
    """Why an entry claiming the mandate, which commit `sha` adds to row `after` (`before` its parent's row, None for a new
    one), was not written as the verb writes it: the whole fence over the parent's row and the commit's own tree, the move
    open -> planned, and the grant's words as the entry of the row's record. [] when every one holds."""
    rg = _guard("rows")
    added = [e for e in rg.added_entries(before.disposed if before else "", after.disposed) if names_mandate(e)]
    if not added:
        return []
    if before is None:
        return ["a new row cannot carry it: it is staged first"]
    if len(added) > 1 or added[0].split(" ", 1)[-1] != ENTRY:
        return [f"it is not the one entry `<date> {ENTRY}`"]
    if (before.state, after.state) != ("open", "planned"):
        return [f"the row goes {before.state} -> {after.state}, not open -> planned"]
    why = start_problems(before, root, sha)
    got = grant(root, sha)
    if got is None:
        return why + [f"the preference {MANDATE} names no grant its record holds"]
    dispositions = [e for e in _guard("provenance").parse(Tree(root, sha).store("provenance", after.id) or "") if e["kind"] == "disposition"]
    want = (got[0], f"mandate preference {MANDATE}, {got[1]}")
    if not dispositions or (dispositions[-1]["text"], dispositions[-1]["note"]) != want:
        why.append("the row's record does not hold the grant's words, noted as the grant's")
    return why


def mandated_only(disposed: str) -> bool:
    """Whether the mandate alone authorized the row: it holds that entry and no other plan `Y`."""
    rg = _guard("rows")
    ys = [e for e in rg.entries(disposed or "") if rg.PLAN_Y.match(e)]
    return bool(ys) and all(map(names_mandate, ys))


# ---- staged rows, deadlines and batches
def minute(d: datetime.datetime) -> str:
    return d.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def due_of(tier: str, start: str) -> str | None:
    """The start deadline of a row staged at `start` under `tier`, None for a tier with none."""
    at, mins = _guard("board").parse_since(start), TIERS[tier]
    return minute(at + datetime.timedelta(minutes=mins)) if at and mins else None


def staged(entries, cabinet: str | None = None) -> list[dict]:
    """[{id, unit, tier, due, since, note}] of every `staged` board entry, by id; `due` is the recorded deadline."""
    b, out = _guard("board"), []
    for n, f in entries:
        if not str(n).isdigit() or b.phase_name(f) != "staged" or (cabinet is not None and b.entry_cabinet(f) != cabinet):
            continue
        try:
            sub = b.phase_of(f["phase"])[1]
        except ValueError:                                 # the board guard names a malformed one
            continue
        out.append({"id": int(n), "unit": b.first(sub, "unit"), "tier": b.first(sub, "tier"), "note": f.get("note", ""),
                    "due": b.parse_since(b.first(sub, "due") or ""), "since": b.parse_since(f.get("since", ""))})
    return sorted(out, key=lambda e: e["id"])


def roots(root: Path, rid: int) -> set[str]:
    """Where row `rid`'s plan works: each zone it touches, a craft by its own root. Empty when the plan names no file."""
    cont, out = _guard("containment", "infra"), set()
    for p in _guard("sessions").plan_files(root, str(rid)):
        parts = p.split("/")
        z = f"craft {parts[1]}" if parts[0] == "crafts" and len(parts) > 2 else cont.classify(p, root)
        if z != "unclassified":
            out.add(z)
    return out


def batches(root: Path, entries, now: datetime.datetime, cabinet: str | None = None) -> list[dict]:
    """dmc:batch-share over the staged rows: [{ids, unit, roots, due, runs, why, tiers}], the earliest deadline first.
    Two rows share when they name one unit and a common zone or craft; a batch is a chain of sharing rows. It runs at
    `batch-min` rows or at its earliest deadline. A row with an unmet gating edge stands alone and does not run."""
    b, entries = _guard("board"), list(entries)
    rows = {r.id: r for r in dyadlib.read_rows(root)}
    ents = {int(n): f for n, f in entries if str(n).isdigit()}
    plans = dyadlib.instance(root) / "d-work" / "plans"
    got = {e["id"]: e for e in staged(entries, cabinet)}
    at = {i: roots(root, i) for i in got}
    held = {i: [p for p, k in b.gate_edges(i, ents[i], rows, plans) if not b.answered(p, k, rows, ents)] for i in got}
    groups: list[list[int]] = []
    for i, e in got.items():
        joined = [g for g in groups if not held[i] and any(not held[j] and got[j]["unit"] == e["unit"] and at[i] & at[j] for j in g)]
        groups = [g for g in groups if g not in joined] + [sorted([i, *(j for g in joined for j in g)])]
    need, out = dyadlib.tunable(BATCH_MIN, root), []
    for g in groups:
        dues = [got[i]["due"] for i in g if got[i]["due"]]
        due, waits = min(dues) if dues else None, sorted({p for i in g for p in held[i]})
        if waits:
            runs, why = False, "waits on " + ", ".join(f"#{p}" for p in waits)
        elif due and due <= now:
            runs, why = True, "its deadline has passed"
        elif len(g) >= need:
            runs, why = True, f"{len(g)} rows share the work ({BATCH_MIN} {need})"
        else:
            runs, why = False, "waits for a row to share with" + (", or its deadline" if due else "")
        out.append({"ids": g, "unit": got[g[0]]["unit"], "roots": sorted(set().union(*(at[i] for i in g))), "due": due,
                    "runs": runs, "why": why, "tiers": {i: got[i]["tier"] for i in g}})
    last = datetime.datetime.max.replace(tzinfo=datetime.timezone.utc)
    return sorted(out, key=lambda x: (x["due"] or last, x["ids"]))


def coming_part(entries, cabinet: str | None = None, now: datetime.datetime | None = None) -> str | None:
    """The closing line's `staged <n>…`, None with nothing staged: how many are overdue, else when the next is due, and
    the age of the oldest row with no deadline, so a waiting row is never out of view."""
    es = staged(entries, cabinet)
    if not es:
        return None
    now = now or datetime.datetime.now(datetime.timezone.utc)
    dues = [e["due"] for e in es if e["due"]]
    late = sum(d <= now for d in dues)
    part = f"staged {len(es)}" + (f", {late} overdue" if late else f", next due {minute(min(dues))}" if dues else "")
    idle = [e["since"] for e in es if not e["due"] and e["since"]]
    return part + (f" (oldest not urgent {_guard('board').age(minute(min(idle)), now)})" if idle else "")


def stage_lines(root: Path, now: datetime.datetime | None = None) -> list[str]:
    """`dyad board stage`: one line per batch of the reader's cabinet, read-only."""
    b = _guard("board")
    now = now or datetime.datetime.now(datetime.timezone.utc)
    bs = batches(root, b.load(root), now, b.viewer_cabinet(root))
    return [f"{'runs ' if x['runs'] else 'waits'} {' '.join(f'#{i} ({x['tiers'][i]})' for i in x['ids'])} | unit {x['unit']} | "
            f"{', '.join(x['roots']) or 'no zone read'} | due {minute(x['due']) if x['due'] else 'none'} | {x['why']}"
            for x in bs] or ["stage: nothing staged"]


dyadlib.enforce(INVARIANTS, __name__)   # Rule-12 p1: the fail-loud check, at import
