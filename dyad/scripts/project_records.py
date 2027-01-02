#!/usr/bin/env python3
"""Records view of the Operation Dashboard (crafts/sysarch/rules/projection.md; steward d-work #53). Kernel: Python 3.12+.
Every typed record the library reads (`typed_records.py`), by area, then status, each one not yet reconciled marked with its
reason. Read-only, and made from the schemas: a new type changes nothing here. The records are typed by hand in an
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


def drawer(t: lib.Type, r: lib.Record, late: lib.Verdict | None) -> str:
    said = [] if late is None else [("not reconciled", page.esc(late.said if late.write is None else f"edited: {late.said}"))]
    body = page.facts(said + [(f.label, value(f, r.fields[f.name])) for f in (*t.own, *SHOWN) if f.name in r.fields])
    body += "".join(page.drawer(page.esc(name), "document", f"<p>{page.esc(text.strip()).replace(chr(10), '<br>')}</p>") for name, text in r.documents.items())
    mark = "" if late is None else "not yet reconciled · "
    return page.drawer(page.esc(r.fields.get("title", r.id)), f"<small>{page.esc(mark + t.title)}</small>", body, id=f"record-{r.id}")


def view(root: Path, now: datetime.datetime) -> str:
    types, records, bad = lib.load(root)
    if not records and not bad:
        return ""
    p, areas = lib.pending(root), {}
    for r in records.values():
        areas.setdefault(str(r.fields.get("area", "")), {}).setdefault(str(r.fields.get("status", "")), []).append(r)
    order = {s: n for t in reversed(types.values()) for n, s in enumerate(t.moves)}
    out = [f'<p class="lead">{len(records)} records of {len({r.type for r in records.values()})} type(s), {len(p.waiting)} not yet reconciled. '
           f"{page.esc(p.note[:1].upper() + p.note[1:] + '.') if p.note and p.waiting else ''}</p>"]
    bad += lib.views_of(records, types)[1]
    lost = [(where, page.esc(why)) for where, why in bad] + [(x, page.esc(v.said)) for x, v in p.waiting.items()
                                                            if v.write is None and Path(x).stem not in records and x not in dict(bad)]
    if lost:
        out.append(page.drawer("Not readable", str(len(lost)), page.facts(lost), True, "top"))
    for area, by in sorted(areas.items()):
        inner = "".join(page.drawer(page.esc(s or "no status"), str(len(rs)), "".join(drawer(types[r.type], r, p.waiting.get(f"{r.type}/{r.id}.toml")) for r in rs), s != lib.ARCHIVED)
                        for s, rs in sorted(by.items(), key=lambda x: (x[0] == lib.ARCHIVED, order.get(x[0], 99), x[0])))
        late = sum(f"{r.type}/{r.id}.toml" in p.waiting for rs in by.values() for r in rs)
        out.append(page.drawer(page.esc(area or "no area"), f"{sum(map(len, by.values()))} record(s)" + (f", {late} not yet reconciled" if late else ""), inner, len(areas) == 1, "top"))
    return "".join(out)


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
