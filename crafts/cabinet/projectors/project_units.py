#!/usr/bin/env python3
"""Units view of the Operation Dashboard (crafts/sysarch/rules/projection.md; steward d-work #42). Kernel: Python 3.12+.
One node per current unit: its status (`dmc:unit-status`), how it is reached, and, opened, its charter, rows and mail.
Parsers consumed, never restated: presence, board and inbox (core guards), rows (`dyadlib`), names and charters
(`guards/seats.py`). A unit is one holder: a renamed unit's names share its `<hp>` and make one node under the name
seen last. Shown: a holder in a cabinet's unit table, or seen within `attendance-window`; the rest are a count.
  project_units.py            write this view alone to <instance>/projections/units.html
"""
import sys
if sys.version_info < (3, 12):
    sys.exit("project_units.py: Python 3.12+ required")
import datetime, re
from dataclasses import dataclass, field
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "dyad" / "scripts"))
import dyadlib
import project_operation as page

VIEW = ("units", "Units", 10)
STATUSES = ("silent", "starved", "idle", "working")          # the order a reader needs them in; dmc:unit-status decides
MARK = {"silent": "!", "starved": "◐", "idle": "○", "working": "●"}
SAYS = {"silent": "a row or late mail waits on it, and it has made no ledger entry for more than 6 hours",
        "starved": "it has rows, and every one waits on someone else; late mail it holds is counted beside it",
        "idle": "it has no row in flight and no late mail",
        "working": "a row waits on it, or late mail alone does, and it made a ledger entry within 6 hours"}
ACTIONABLE = ("relay", "report")                             # the inbox kinds a receiver must read (Rule-16 Store)
UNREAD = "inflight-unread-hours"                             # the tunable a late message is measured by
NAME = re.compile(r"(?<![\w-])[a-z]+(?:-[a-z0-9]+)*-[0-9a-f]{8}(?![\w-])")
INVARIANTS = [("every-status-has-a-mark-and-a-meaning", lambda: set(STATUSES) == set(MARK) == set(SAYS)),   # crafts/syseng/rules/invariants.md
              ("statuses-distinct", lambda: len(set(STATUSES)) == len(STATUSES))]
dyadlib.enforce(INVARIANTS, __name__)


@dataclass
class Unit:
    name: str
    names: list[str]                 # every name its holder has used, this one included
    function: str
    topic: str
    seen: str = ""
    host: str = ""
    home: bool = False
    paired: bool = False
    charter: dict[str, str] | None = None
    rows: list[tuple[int, str]] = field(default_factory=list)      # (row id, what it waits on: "me" for this unit, "operator", "unit <name>", or as recorded)
    unread: int = 0
    late: int = 0
    oldest: str = ""                 # when its oldest late message was sent
    read: str = ""                   # when it last read its inbox
    quiet: bool = True               # no ledger entry within the presence store's window
    status: str = ""


def status(own: list[str], late: int, quiet: bool) -> str:
    """`dmc:unit-status`, first match wins. `own`: what each row in flight waits on, "me" for the unit itself."""
    if "me" in own or (late and not own) or (late and quiet):
        return "silent" if quiet else "working"
    return "starved" if own else "idle"


def seats():
    return dyadlib.load_guard_file(Path(__file__).resolve().parents[1] / "guards" / "seats.py")


def late(messages, now: datetime.datetime, hours: float) -> list[str]:
    """The `sent` time of each unread relay or report older than `hours`."""
    parse = page.board().parse_since
    return [m["sent"] for _, m, read in messages if not read and m.get("kind") in ACTIONABLE
            and (t := parse(m.get("sent", ""))) and now - t > datetime.timedelta(hours=hours)]


def stranded(root: Path, now: datetime.datetime, units: list[Unit]) -> list[tuple[str, int, str]]:
    """(box, late relays and reports, newest sent) for each inbox no current unit reads, most first."""
    mail = dyadlib.load_guard("agent", "inbox")
    d, mine, hours = mail.store(root), {n for u in units for n in u.names}, dyadlib.tunable(UNREAD, root)
    boxes = [(p.name, late(mail.messages(root, p.name), now, hours)) for p in sorted(d.iterdir()) if p.is_dir() and p.name not in mine] if d.is_dir() else []
    return sorted(((n, len(x), max(x)) for n, x in boxes if x), key=lambda r: (-r[1], r[0]))


def channel_desks(root: Path) -> list[str] | None:
    """The units this system's member entry names as its senders on the channels, or None when this checkout names no
    channels store. Read through the channels craft's guard, so the store behind it can change without this page."""
    py = Path(__file__).resolve().parents[2] / "channels" / "guards" / "posts.py"
    if not py.exists():
        return None
    posts = dyadlib.load_guard_file(py)
    base = posts.store(root)
    if base is None or not base.is_dir():
        return None
    return re.findall(r"[\w-]+", posts.members(base).get(posts.local(root).get("system", ""), {}).get("units", ""))


def charters(root: Path) -> list[dict[str, str]]:
    """The mandates table's rows by column name; [] when the system has no table."""
    s = seats()
    p = s.mandates_path(root)
    if not p.exists():
        return []
    t = p.read_text()
    head = dyadlib.table_header(t)
    return [dict(zip(head, r)) for r in dyadlib.table_rows(t) if len(r) == len(head)]


def since(stamp: str, now: datetime.datetime) -> str:
    """How long ago `stamp` was; 0h when it is later than the newest commit, as an entry not yet committed is."""
    b = page.board()
    return b.age(stamp, max(now, b.parse_since(stamp) or now))


def collect(root: Path, now: datetime.datetime) -> tuple[list[Unit], list[dict[str, str]], int, int]:
    """(the current units sorted by name, the charters none of them holds, how many earlier holders are left out, how
    many presence files have a name outside the unit-name form and so no holder to read)."""
    s, b = seats(), page.board()
    pres, mail = s.presence(), dyadlib.load_guard("agent", "inbox")
    form, _ = s.rules()
    by: dict[str, list[tuple[str, dict]]] = {}                    # hp -> [(name, presence fields)]
    odd = 0
    for f in pres.read_all(root):
        n = f["_path"].removesuffix(".md")
        if got := s.parse_seat(n, form):
            by.setdefault(got["hp"], []).append((n, f))
        else:
            odd += 1
    cos = [f for n, f in b.load(root) if b.is_cos(n)]
    table = {}
    for f in cos:
        for n in NAME.findall(f.get("seats", "") + " " + f.get("holder", "")):
            if got := s.parse_seat(n, form):
                table.setdefault(got["hp"], n)
    homes = {n[-8:] for f in cos for n in NAME.findall(f.get("holder", ""))}
    window, late_h = pres.attendance_window(root), dyadlib.tunable(UNREAD, root)
    rows, entries = page.rows_data(root)
    live = {i: entries.get(i, {}) for i, r in rows.items() if page.is_live(r.state)}
    paired, units, held = pres.declared_seats(root), [], []
    table_rows = charters(root)
    for hp in sorted(set(by) | set(table)):
        files = sorted(by.get(hp, []), key=lambda nf: (nf[1].get("seen", ""), nf[0]))
        name, f = files[-1] if files else (table[hp], {})
        seen = b.parse_since(f.get("seen", ""))
        if hp not in table and (seen is None or now - seen > window):
            continue
        got = s.parse_seat(name, form)
        u = Unit(name, sorted({n for n, _ in files} | {name}), got["function"], got["topic"], f.get("seen", ""),
                 f.get("host", ""), hp in homes, hp in homes or pres.declares(paired, name))
        u.charter = next((c for c in table_rows if c["seat"] == name), None) or next(
            (c for c in table_rows if re.sub(r"-(<hp>|[0-9a-f]{8})$", "", c["seat"]) == name[:-9]), None)
        claimed = {int(x) for x in f.get("rows", "").split() if x.isdigit()}
        for i, e in sorted(live.items()):
            own, wait = set(b.owners(e)), e.get("waiting-on", "").strip()
            on_me = wait.removeprefix("unit ") in u.names
            if own & set(u.names) if own else i in claimed:                 # an entry naming no owner leaves the claim standing
                wait = wait or ("another row" if rows[i].state == "blocked" else "me")
                u.rows.append((i, "me" if on_me else wait))
        got_mail = [x for n in u.names for x in mail.messages(root, n)]
        u.unread = sum(not read for _, _, read in got_mail)
        old = late(got_mail, now, late_h)
        u.late, u.oldest = len(old), min(old, default="")
        marks = [b.parse(p.with_suffix(".read").read_text(errors="replace"))[0].get("read", "") for p, _, read in got_mail if read]
        u.read = max(marks, default="")
        u.quiet = seen is None or pres.is_stale(f["seen"], now)
        u.status = status([w for _, w in u.rows], u.late, u.quiet)
        units.append(u)
        held.append(u.charter)
    free = [c for c in table_rows if not any(c is h for h in held)]
    return sorted(units, key=lambda u: u.name), free, len(by) - sum(1 for u in units if u.name[-8:] in by), odd


def channels_line(u: Unit, desks: list[str] | None) -> str:
    """How this unit reaches a unit of another system: only by a channels desk, never itself unless it is one."""
    if desks is None:
        return ""
    if set(u.names) & set(desks):
        return "it speaks for this system on the channels"
    return "through " + ", ".join(page.link("unit-" + d, d) for d in desks) if desks else "no desk of this system posts there"


def reach(u: Unit) -> tuple[str, str]:
    """(how the operator reaches it — `dmc:question-route`; whether a direct message can — the core's `dmc:message-route`)."""
    you = "its own chat" if u.paired else "through the home"
    if u.host.startswith("cloud"):
        return you, "possible: a cloud session. It only wakes the unit, and whether one arrived is not recorded"
    return you, "not possible: a terminal session" if u.host else ""


def node(u: Unit, rows: dict, on: bool, now: datetime.datetime, desks: list[str] | None) -> str:
    you, direct = reach(u)
    waits = {"me": "this unit", "operator": "you"}
    listed = "<br>".join(page.link(f"row-{i}", dyadlib.row_label(i, rows, on)) + f" {page.esc(rows[i].title)} <em>waits on "
                         f"{page.link('unit-' + w[5:], w[5:]) if w.startswith('unit ') else page.esc(waits.get(w, w))}</em>"
                         for i, w in u.rows)
    mine = sum(w == "me" for _, w in u.rows)
    on_whom = sorted({waits.get(w, w.removeprefix("unit ")) for _, w in u.rows})
    short = {"silent": f"no ledger entry for {since(u.seen, now)}" if u.seen else "no presence file",
             "starved": "waits on " + ", ".join(on_whom), "idle": f"last ledger entry {since(u.seen, now)} ago" if u.seen else "no presence file",
             "working": f"{mine} row(s) in hand" if mine else "mail to read"}[u.status]
    c = u.charter or {}
    body = page.facts([
        ("status", f"{u.status}: {page.esc(SAYS[u.status])}"), ("last entry", page.esc(f"{u.seen[:16].replace('T', ' ')} UTC, {since(u.seen, now)} ago") if u.seen else ""),
        ("rows in flight", listed or "none in the ledger"), ("you reach it", you),
        ("direct message", direct),
        ("inbox", f"{u.unread} unread, {u.late} of them late relays or reports" + (f"; the oldest has waited {since(u.oldest, now)}" if u.oldest else "")
         + (f". Last read {since(u.read, now)} ago" if u.read else ". Never read")),
        ("channels", channels_line(u, desks)),
        ("charter", page.esc(c.get("domain", "")) or '<span class="missing">no charter row</span>'), ("may touch", page.esc(c.get("fence", ""))),
        ("returns to you", page.esc(c.get("escalations", ""))), ("row ceiling", page.esc(c.get("ceiling", ""))),
        ("unit name", page.esc(u.name)), ("earlier names", page.esc(", ".join(n for n in u.names if n != u.name)) or "none")])
    marks = "".join(f'<i id="unit-{page.esc(n)}"></i>' for n in u.names)
    return (f'<details class="node s-{u.status}"><summary>{marks}<span class="st">{MARK[u.status]} {u.status}</span> <b>{page.esc(u.name[:-9])}</b> '
            f'<span class="tag">{"home" if u.home else "paired" if u.paired else "solo"}</span><em>{page.esc(short)}'
            f'{f" · {u.late} late message(s)" if u.late else ""}</em><em>{"chat" if u.paired else "via home"} · '
            f'{"direct + inbox" if u.host.startswith("cloud") else "inbox only" if u.host else "inbox; direct not recorded"}'
            f'{" + channels" if desks and set(u.names) & set(desks) else ""}</em></summary>{body}</details>')


STYLE = """<style>.nodes{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:8px;align-items:start}
.node{margin:0;border-left:5px solid var(--s)}.node[open]{grid-column:1/-1}.node em{display:block}.st{color:var(--s);font-weight:600}
.s-silent{--s:var(--silent)}.s-starved{--s:var(--starved)}.s-idle{--s:var(--idle)}.s-working{--s:var(--working)}
.tag{font-size:.78rem;border:1px solid var(--line);border-radius:9px;padding:0 7px;color:var(--dim)}
.glance{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px 14px}.glance p{margin:5px 0}.group h2{display:block;margin:0 0 8px}</style>"""


def view(root: Path, now: datetime.datetime) -> str:
    units, free, past, odd = collect(root, now)
    rows, _ = page.rows_data(root)
    on = dyadlib.slugs_on(root)
    order = {x: n for n, x in enumerate(STATUSES)}
    glance = []
    for st in STATUSES[:3]:
        solo = [u for u in units if u.status == st and not u.paired]
        names = ", ".join(page.link("unit-" + u.name, u.name[:-9]) for u in solo) or "none"
        glance.append(f'<p class="s-{st}"><span class="st">{MARK[st]} {len(solo)} {st}</span> {names}</p>')
    count = ", ".join(f"{sum(u.status == x for u in units)} {x}" for x in STATUSES)
    out = [STYLE, f'<div class="glance"><b>Solo units to look at</b>{"".join(glance)}</div>'
                  f'<p class="lead">{len(units)} units: {count}. {sum(u.paired for u in units)} are paired with you, the home included.</p>',
           "<details><summary>What the statuses mean</summary><dl>" + "".join(f"<dt>{x}</dt><dd>{page.esc(SAYS[x])}</dd>" for x in STATUSES)
           + "</dl><p class=\"lead\">These read the ledger alone. A unit deep in a long branch can read silent, and work done only in chat reads idle.</p></details>"]
    lost, slow = stranded(root, now, units), sorted((u for u in units if u.late), key=lambda u: -u.late)
    desks = channel_desks(root)
    talk = [("direct message", f"{sum(u.host.startswith('cloud') for u in units)} of {len(units)} units are recorded on a host that can take one. No message is recorded, so a lost one cannot be seen here"),
            ("inbox", "late at " + ", ".join(f"{page.link('unit-' + u.name, u.name[:-9])} ({u.late})" for u in slow) if slow else "no late relay or report"),
            ("boxes nobody reads", "<br>".join(f"{page.esc(n)}: {k} late, the newest sent {page.esc(w[:10])}" for n, k, w in lost) or "none"),
            ("channels", "" if desks is None else ", ".join(page.link("unit-" + d, d) for d in desks) + " speaks for this system" if desks else "no desk of this system posts there")]
    out.append(f'<div class="group"><h2>How units are reaching each other</h2>{page.facts(talk)}</div>')
    groups: dict[str, list[Unit]] = {}
    for u in units:
        groups.setdefault("" if u.home else u.function, []).append(u)
    domain = getattr(seats(), "domains", dict)()       # absent in a cabinet older than its domain lines
    for fn in sorted(groups):
        title = "Home" if not fn else fn + (f" ({domain[fn]})" if domain.get(fn) and domain[fn] != "home" else "")
        kids = sorted(groups[fn], key=lambda u: (bool(u.topic), u.paired, order[u.status], u.name))
        out.append(f'<div class="group"><h2>{page.esc(title)} <small>{len(kids)}</small></h2><div class="nodes">'
                   + "".join(node(u, rows, on, now, desks) for u in kids) + "</div></div>")
    if free:
        out.append(f'<details class="lane"><summary><h2>Charters no current unit holds <small>{len(free)}</small></h2></summary>'
                   + page.facts([(c["seat"], page.esc(c.get("domain", ""))) for c in free]) + "</details>")
    out.append(f'<p class="lead">{past} earlier holder(s) not shown: not in a unit table and not seen within the attendance window.'
               + (f" {odd} presence file(s) not shown: the name is outside the unit-name form." if odd else "") + "</p>")
    return "".join(out)


def main() -> int:
    root = dyadlib.repo_root()
    now = page.as_of(root)
    out = dyadlib.instance(root) / "projections" / "units.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    text = page.render(seats().presence().system_handle(root), now, [(VIEW[0], VIEW[1], view(root, now))])
    out.write_text(text)
    print(f"ok   [project] units: {len(text.encode())} bytes -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
