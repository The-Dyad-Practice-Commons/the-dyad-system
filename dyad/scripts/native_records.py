#!/usr/bin/env python3
"""The system's own records read as their schemas say (Rule-16 Store; steward d-work #53). Kernel: Python 3.12+.
A schema of `dyad/schemas/` with a `[stored]` table names records kept in a form of their own: rows, plans, messages, units and
the rest. Each has one reader here (`READERS`), which calls the parser of the guard or script that owns the form and restates
none of it. `read` gives each record as `{field: value}`, the fields and kinds the schema names. Read only: nothing here writes.
A schema with no reader here, and every guard and store with no schema, is named with its reason in
dyad/tests/test_native_records.py, which fails on one that is in neither place.
"""
import sys
if sys.version_info < (3, 12):
    sys.exit("native_records.py: Python 3.12+ required")
import datetime, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dyadlib
import typed_records as lib

HEADING = re.compile(r"(?m)^## (.+?)\s*$")


def guard(entity: str):
    return dyadlib.load_guard("agent", entity)


def fitted(t: lib.Type, got: dict) -> dict:
    """One record's parsed fields as the kinds its schema names, the empty ones left out. A text its kind cannot hold stays a text."""
    out, ids = {}, guard("references").hash_ids
    for f in t.fields:
        v = got.get(f.name)
        to_row = bool(f.options) and f.options[0] in ("row", "project")
        if f.kind == "list" and isinstance(v, str):
            v = [f"#{i}" for i in ids(v)] or [f"#{i}" for i in v.split() if i.isdigit()] if to_row else v.split()
        elif f.kind == "link" and to_row and str(v or "").strip().lstrip("#").isdigit():
            v = f"#{str(v).strip().lstrip('#')}"
        elif f.kind == "number" and str(v or "").isdigit():
            v = int(v)
        elif f.kind == "date" and isinstance(v, str):
            try:
                v = datetime.date.fromisoformat(v)
            except ValueError:
                pass
        elif f.kind in ("text", "note") and v is not None and not isinstance(v, str):
            v = str(v)
        if lib.filled(v):
            out[f.name] = v
    return out


def rows(root: Path) -> dict[str, dict]:
    return {str(r.id): {k: getattr(r, k) for k in (*dyadlib.FIELDS, *dyadlib.OPTIONAL_FIELDS)} for r in dyadlib.read_rows(root)} if dyadlib.rows_dir(root).is_dir() else {}


def projects(root: Path) -> dict[str, dict]:
    got = {r.id: r for r in dyadlib.read_rows(root)} if dyadlib.rows_dir(root).is_dir() else {}
    of = {i: [f"#{r.id}" for r in got.values() if dyadlib.project_of(r) == i] for i in dyadlib.project_rows(got)}
    return {n: {**f, "rows": of[int(n)]} for n, f in rows(root).items() if int(n) in of}


def plans(root: Path) -> dict[str, dict]:
    g = guard("plans")
    out = {}
    for p in g.plans(root):
        text = p.read_text(errors="replace")
        out[p.stem] = {k.replace(" ", "-"): v for k, v in g.parse(text).items()} | {"id": p.stem, "files": guard("sessions").files_touched(text)}
    return out


def provenance(root: Path) -> dict[str, dict]:
    g = guard("provenance")
    return {f"{p.stem}/{e['n']}": {**e, "row": p.stem} for p in g.records(root) for e in g.parse(p.read_text(errors="replace"))}


def board(root: Path) -> dict[str, dict]:
    g = guard("board")
    return {n: {**f, "row": n} for n, f in g.load(root) if not g.is_cos(n)}


def messages(root: Path) -> dict[str, dict]:
    g, parse, out = guard("inbox"), guard("board").parse, {}
    for box in sorted(p.name for p in g.store(root).iterdir() if p.is_dir()) if g.store(root).is_dir() else []:
        for p, f, read in g.messages(root, box):
            mark = parse(p.with_suffix(".read").read_text(errors="replace"))[0] if read else {}
            out[f"{box}/{p.stem}"] = {**f, **{k: mark[k] for k in ("read", "reader") if k in mark}}
    return out


def rulings(root: Path) -> dict[str, dict]:
    return {f"{row}/{n}": block for row, blocks in guard("decision_log").read(root).items() for n, block in enumerate(blocks, 1)}


def traces(root: Path) -> dict[str, dict]:
    g, out = guard("traces"), {}
    for p in sorted(g.store(root).glob("*.md")) if g.store(root).is_dir() else []:
        cells = HEADING.split(p.read_text(errors="replace"))
        out[p.stem] = {h.lower(): text.strip() for h, text in zip(cells[1::2], cells[2::2]) if h in g.FIELDS} | {"row": p.stem}
    return out


def incidents(root: Path) -> dict[str, dict]:
    m = dyadlib.load_module(dyadlib.PKG / "scripts" / "incidents.py", "dyad_native_incidents")
    p = m.log_path(root)
    return {str(n): f for n, f in enumerate(m.parse_text(p.read_text(errors="replace")), 1)} if p.is_file() else {}


def audits(root: Path) -> dict[str, dict]:
    m, out = dyadlib.load_module(dyadlib.PKG / "scripts" / "audits.py", "dyad_native_audits"), {}
    for p in sorted(m.audits_dir(root).glob("*.md")) if m.audits_dir(root).is_dir() else []:
        if m.DATED.match(p.name):
            text = p.read_text(errors="replace")
            out[p.stem] = {"name": p.stem, "title": text.lstrip().split("\n", 1)[0].lstrip("# "), "text": text}
    return out


def charters(root: Path) -> dict[str, dict]:
    return {c["seat"]: c for c in guard("seats").charters(root)}


def presence(root: Path) -> dict[str, dict]:
    return {f["_path"].removesuffix(".md"): f for f in guard("sessions").read_all(root)}


def positions(root: Path) -> tuple[dict[str, dict], dict[str, dict], dict[str, dict]]:
    """(the units, the areas among them, the home), put together by the Units view's own collector."""
    import project_operation as page
    import project_units as pu
    b = guard("board")
    got = pu.collect(root, page.as_of(root))[0]
    units, areas, home, tracked = {}, {}, {}, {}
    programs = pu.programs(got)
    for head, under in programs:
        tracked |= {u.name: head.name for u in under if head is not None}
    for u in got:
        ids = lambda items: [f"#{i}" for i, _ in items]
        units[u.name] = {**vars(u), "charter": (u.charter or {}).get("seat", ""), "rows": ids(u.rows), "projects": ids(u.projects), "tracked-by": tracked.get(u.name, "")}
    for head, under in programs:
        if head is None:
            continue
        names = [u.name for u in under]
        if head.home:
            cos = next((f for n, f in b.load(root) if b.is_cos(n) and head.name in f.get("holder", "")), {})
            heads = {h.name for h, _ in programs if h is not None and not h.home}
            home[head.name] = {**units[head.name], "areas": sorted(heads), "units": names, "board": cos, "question": cos.get("question", "")}
        else:
            areas[head.name] = {**units[head.name], "domain": (head.charter or {}).get("domain", ""), "units": names}
    return units, areas, home


READERS = {"unit": lambda root: positions(root)[0], "area": lambda root: positions(root)[1], "home": lambda root: positions(root)[2], "charter": charters, "presence": presence,
           "row": rows, "project": projects, "plan": plans, "provenance": provenance, "board-entry": board, "message": messages, "ruling": rulings, "trace": traces,
           "incident": incidents, "audit": audits}
INVARIANTS = [("reader-names-are-schema-names", lambda: all(map(lib.schema_name, READERS)))]   # crafts/syseng/rules/invariants.md


def read(root: Path, name: str) -> dict[str, dict]:
    """Every record of one schema kept in a form of its own: {its key: {field: value}}. KeyError for a schema with no reader."""
    t = lib.shipped_types()[0][name]
    return {key: fitted(t, got) for key, got in READERS[name](root).items()}


dyadlib.enforce(INVARIANTS, __name__)
