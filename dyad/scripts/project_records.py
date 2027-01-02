#!/usr/bin/env python3
"""Records view of the Operation Dashboard (crafts/sysarch/rules/projection.md; steward d-work #53). Kernel: Python 3.12+.
Every typed record the library reads (`typed_records.py`), by area, type, then status, and in a sub-tab for each view, each one
not yet reconciled marked with its reason. Read-only, and made from the schemas: a new type changes nothing here. The records are typed by hand in an
outside editor, so every value is escaped and none becomes a link but to a row or a record of this page.
  project_records.py          write this view alone to <instance>/projections/records.html
"""
import sys
if sys.version_info < (3, 12):
    sys.exit("project_records.py: Python 3.12+ required")
import datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dyadlib
import project_operation as page
import typed_records as lib

VIEW = ("records", "Records", 30)
SHOWN = tuple(f for f in lib.CORE if f.name not in ("title", "status", "area"))   # those three are the drawers' own words
INVARIANTS = [("a-record-shows-each-core-field-once", lambda: len(SHOWN) == len(lib.CORE) - 3)]   # crafts/syseng/rules/invariants.md
dyadlib.enforce(INVARIANTS, __name__)


def value(f: lib.Field, v) -> str:
    """One value as HTML: a reference links to its row or record where this page holds it, and the rest is escaped text."""
    if f.name in ("project", "refs") or f.kind == "link":
        return " ".join(page.link(f"row-{x[1:]}" if x.startswith("#") else f"record-{x}", x) for x in map(str, v if isinstance(v, list) else [v]))
    return page.esc(lib.text_of(v)).replace("\n", "<br>")


def record_facts(t: lib.Type, r: lib.Record, late: lib.Verdict | None, shown=()) -> str:
    """One record's fields, all of them or the ones a view `shown`, what is wrong with it first."""
    said = [] if late is None else [("not reconciled", page.esc(late.said if late.write is None else f"edited: {late.said}"))]
    return page.facts(said + [(f.label, value(f, r.fields[f.name])) for f in shown or (*t.own, *SHOWN) if f.name in r.fields])


def drawer(t: lib.Type, r: lib.Record, late: lib.Verdict | None, v: lib.View | None = None) -> str:
    """One record; in a view, by the view's line and fields, and never the copy a link opens. Its class `t-<id>` names it in every copy."""
    shown = lib.view_fields(v, t) if v else ()
    body = record_facts(t, r, late, shown) + "".join(page.drawer(page.esc(name), "document", f"<p>{page.esc(text.strip()).replace(chr(10), '<br>')}</p>")
                                                     for name, text in r.documents.items() if not v or name in {r.fields.get(f.name) for f in shown})
    title, *more = [lib.text_of(r.fields[f]) for f in (v.line if v else ("title",)) if f in r.fields] or [r.id]
    hint = " · ".join(["not yet reconciled"] * (late is not None) + more + [t.title])
    return page.drawer(page.esc(title), f"<small>{page.esc(hint)}</small>", body, cls=f"t-{r.id}" + (f" v-{v.name}" if v else ""), id="" if v else f"record-{r.id}")


def shaped(v: lib.View, types: dict, records: dict, waiting) -> str:
    """One view's list: its records in its order, in drawers by its group."""
    groups: dict[str, list[str]] = {}
    for r in lib.select(v, records.values()):
        groups.setdefault(lib.text_of(r.fields.get(v.group, "")) if v.group else "", []).append(drawer(types[r.type], r, waiting(r), v))
    if not v.group:
        return "".join(groups.get("", [])) or '<p class="lead">No record fits this view.</p>'
    return "".join(page.drawer(page.esc(g or "none"), str(len(x)), "".join(x), True, "top") for g, x in sorted(groups.items(), key=lambda x: (not x[0], x[0]))) or '<p class="lead">No record fits this view.</p>'


def view(root: Path, now: datetime.datetime) -> str:
    types, records, bad = lib.load(root)
    if not records and not bad:
        return ""
    p, areas = lib.pending(root), {}
    for r in records.values():
        areas.setdefault(str(r.fields.get("area", "")), {}).setdefault(r.type, {}).setdefault(str(r.fields.get("status", "")), []).append(r)
    waiting = lambda r: p.waiting.get(f"{r.type}/{r.id}.toml")
    out = [f'<p class="lead">{len(records)} records of {len({r.type for r in records.values()})} type(s), {len(p.waiting)} not yet reconciled. '
           f"{page.esc(p.note[:1].upper() + p.note[1:] + '.') if p.note and p.waiting else ''}</p>"]
    views, wrong = lib.views_of(records, types)
    bad += wrong
    lost = [(where, page.esc(why)) for where, why in bad] + [(x, page.esc(v.said)) for x, v in p.waiting.items()
                                                            if v.write is None and Path(x).stem not in records and x not in dict(bad)]
    if lost:
        out.append(page.drawer("Not readable", str(len(lost)), page.facts(lost), True, "top"))
    def statuses(t: lib.Type, by: dict[str, list]) -> str:
        order = {s: n for n, s in enumerate(t.moves)}
        return "".join(page.drawer(page.esc(s or "no status"), str(len(rs)), "".join(drawer(t, r, waiting(r)) for r in rs), s != lib.ARCHIVED)
                       for s, rs in sorted(by.items(), key=lambda x: (x[0] == lib.ARCHIVED, order.get(x[0], 99), x[0])))
    for area, kinds in sorted(areas.items()):
        here = [r for by in kinds.values() for rs in by.values() for r in rs]
        late = sum(waiting(r) is not None for r in here)
        inner = "".join(page.drawer(page.esc(types[k].title), str(sum(map(len, by.values()))), statuses(types[k], by), True) for k, by in sorted(kinds.items(), key=lambda x: types[x[0]].title))
        out.append(page.drawer(page.esc(area or "no area"), f"{len(here)} record(s)" + (f", {late} not yet reconciled" if late else ""), inner, len(areas) == 1, "top"))
    return page.parts("records", [("all", "All records", "".join(out))] + [(f"view-{v.name}", page.esc(v.title), shaped(v, types, records, waiting)) for v in views.values() if records[v.name].fields.get("status") != lib.DRAFT])


def main() -> int:
    root = dyadlib.repo_root()
    now = page.as_of(root)
    out = dyadlib.instance(root) / "projections" / "records.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    text = page.render(dyadlib.load_guard("agent", "sessions").system_handle(root), now, [(VIEW[0], VIEW[1], view(root, now) or "<p>No typed record yet.</p>")])
    out.write_text(text)
    print(f"ok   [project] records: {len(text.encode())} bytes -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
