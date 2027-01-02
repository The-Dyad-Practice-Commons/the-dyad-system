#!/usr/bin/env python3
"""Units view of the Operation Dashboard (crafts/sysarch/rules/projection.md; steward d-work #42). Kernel: Python 3.12+.
One node per current unit: its status (`dmc:unit-status`), how it is reached, and, opened, its charter, rows and mail.
Parsers consumed, never restated: presence, board and inbox (core guards), rows (`dyadlib`), names, labels, purposes
and charters (the `seat` guard). A unit is one holder: a renamed unit's names share its `<hp>` and make one node under the name
seen last. Shown: a holder in a cabinet's unit table, or seen within `attendance-window`; the rest are a count.
  project_units.py            write this view alone to <instance>/projections/units.html
"""
import sys
if sys.version_info < (3, 12):
    sys.exit("project_units.py: Python 3.12+ required")
import datetime, re
from dataclasses import dataclass, field
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dyadlib
import project_operation as page

VIEW = ("units", "Units", 10)
STATUSES = ("silent", "starved", "idle", "working")          # the order a reader needs them in; dmc:unit-status decides
MARK = {"silent": "!", "starved": "◐", "idle": "○", "working": "●"}
SAYS = {"silent": "a row or late mail waits on it, and it has made no ledger entry for more than 6 hours",
        "starved": "it has rows, and every one waits on someone else; late mail it holds is counted beside it",
        "idle": "it has no row in flight and no late mail",
        "working": "a row waits on it, or late mail alone does, and it made a ledger entry within 6 hours"}
CLIP = 90                                                    # how much of a charter's domain its closed line shows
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
    label: str = ""                  # its plain name, `seats.label`
    purpose: str = ""                # what the operator goes to it for; a unit with a topic shows none, its label names it
    seen: str = ""
    host: str = ""
    home: bool = False
    paired: bool = False
    charter: dict[str, str] | None = None
    rows: list[tuple[int, str]] = field(default_factory=list)      # (row id, what it waits on: "me" for this unit, "operator", "unit <name>", or as recorded)
    projects: list[tuple[int, str]] = field(default_factory=list)  # the same for the rows it holds that are projects: headings, never in its status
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
    return dyadlib.load_guard("agent", "seats")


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
    py = dyadlib.crafts_dir() / "channels" / "guards" / "posts.py"
    if not py.exists():
        return None
    posts = dyadlib.load_guard_file(py)
    base = posts.store(root)
    if base is None or not base.is_dir():
        return None
    return re.findall(r"[\w-]+", posts.members(base).get(posts.local(root).get("system", ""), {}).get("units", ""))


def since(stamp: str, now: datetime.datetime) -> str:
    """How long ago `stamp` was; 0h when it is later than the newest commit, as an entry not yet committed is."""
    b = page.board()
    return b.age(stamp, max(now, b.parse_since(stamp) or now))


def collect(root: Path, now: datetime.datetime) -> tuple[list[Unit], list[dict[str, str]], int, int]:
    """(the current units sorted by name, the charters none of them holds, how many earlier holders are left out, how
    many presence files have a name outside the unit-name form and so no holder to read)."""
    s, b = seats(), page.board()
    pres, mail = s.presence(), dyadlib.load_guard("agent", "inbox")
    form, functions = s.rules(root=root)
    nouns, said = s.domains(root=root), s.purposes(root=root)
    by: dict[str, list[tuple[str, dict]]] = {}                    # hp -> [(name, presence fields)]
    odd = 0
    for f in pres.read_all(root):
        n = f["_path"].removesuffix(".md")
        if got := pres.parse_seat(n, form):
            by.setdefault(got["hp"], []).append((n, f))
        else:
            odd += 1
    cos = [f for n, f in b.load(root) if b.is_cos(n)]
    table = {}
    for f in cos:
        for n in NAME.findall(f.get("seats", "") + " " + f.get("holder", "")):
            if got := pres.parse_seat(n, form):
                table.setdefault(got["hp"], n)
    homes = {n[-8:] for f in cos for n in NAME.findall(f.get("holder", ""))}
    window, late_h = pres.attendance_window(root), dyadlib.tunable(UNREAD, root)
    rows, entries = page.rows_data(root)
    heads = dyadlib.project_rows(rows)
    paired, units, held = pres.declared_seats(root), [], []
    table_rows = s.charters(root)
    for hp in sorted(set(by) | set(table)):
        files = sorted(by.get(hp, []), key=lambda nf: (nf[1].get("seen", ""), nf[0]))
        name, f = files[-1] if files else (table[hp], {})
        seen = b.parse_since(f.get("seen", ""))
        if hp not in table and (seen is None or now - seen > window):
            continue
        got = pres.parse_seat(name, form)
        u = Unit(name, sorted({n for n, _ in files} | {name}), got["function"], got["topic"] or "", s.label(got["function"], got["topic"] or "", nouns),
                 "" if pres.seat_kind(got, functions, root) == "desk" else said.get(got["function"], ""), f.get("seen", ""),
                 f.get("host", ""), hp in homes, hp in homes or pres.declares(paired, name))
        u.charter = s.charter_of(name, table_rows)
        claimed = {int(x) for x in f.get("rows", "").split() if x.isdigit()}
        mine = b.unit_rows(u.names, claimed, rows, entries)
        u.rows, u.projects = [x for x in mine if x[0] not in heads], [x for x in mine if x[0] in heads]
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
    """How this unit reaches a unit of another system: only by a unit that posts on the channels, never itself unless it is one."""
    if desks is None:
        return ""
    if set(u.names) & set(desks):
        return "it speaks for this system on the channels"
    return "through " + ", ".join(page.link("unit-" + d, d) for d in desks) if desks else "no unit of this system posts there"


def reach(u: Unit) -> tuple[str, str]:
    """(how the operator reaches it — `dmc:question-route`; whether a direct message can — the core's `dmc:message-route`)."""
    you = "its own chat" if u.paired else "through the home"
    if u.host.startswith("cloud"):
        return you, "possible: a cloud session. It only wakes the unit, and whether one arrived is not recorded"
    return you, "not possible: a terminal session" if u.host else ""


def work(u: Unit, rows: dict, entries: dict, on: bool, now: datetime.datetime) -> tuple[str, str]:
    """(the unit's open work as drawers, by project and then by whose move each row is, the counts in words)."""
    b = page.board()
    items = sorted((i, b.move(w)) for i, w in u.rows + u.projects)

    def moves(groups: dict[str, list[int]], nested: bool) -> str:
        return "".join(page.drawer(k[0].upper() + k[1:], str(len(groups[k])), "".join(page.row_drawer(i, rows, entries.get(i, {}), on, now) for i in groups[k]),
                                   k == b.MOVES[0]) for k in b.MOVES if k in groups)
    asked = sum(w == "operator" for _, w in u.projects)
    counts = [f"{asked} project(s) themselves on you"] * bool(asked) + [f"{n} {k}" for k in b.MOVES if (n := sum(b.move(w) == k for _, w in u.rows))]
    return page.projects(items, rows, entries, on, now, {k: k for k in b.MOVES}, moves), " · ".join(counts) or (f"{len(u.projects)} project(s), no open row" if u.projects else "")


def node(u: Unit, rows: dict, entries: dict, on: bool, now: datetime.datetime, desks: list[str] | None, open: bool = False, kin: str = "") -> str:
    """One unit as a drawer: its closed line says its status, its plain label and purpose, why and what it holds; inside, four drawers
    and `kin`, the links to the unit that tracks it or the units it tracks."""
    you, direct = reach(u)
    inner, counts = work(u, rows, entries, on, now)
    short = {"silent": f"no ledger entry for {since(u.seen, now)}" if u.seen else "no presence file",
             "starved": "every row waits on someone else", "idle": f"last ledger entry {since(u.seen, now)} ago" if u.seen else "no presence file",
             "working": "has work in hand" if any(w == "me" for _, w in u.rows) else "has mail to read"}[u.status]
    c, e = u.charter or {}, page.esc
    domain = c.get("domain", "")
    mail = f"{u.unread} unread, {u.late} of them late relays or reports" + (f"; the oldest has waited {since(u.oldest, now)}" if u.oldest else "")
    body = (page.drawer("Charter", e(domain[:CLIP].rsplit(" ", 1)[0] + " …" if len(domain) > CLIP else domain or "no charter row"),
                        page.facts([("domain", e(domain) or '<span class="missing">no charter row</span>'), ("may touch", e(c.get("fence", ""))),
                                    ("returns to you", e(c.get("escalations", ""))), ("row ceiling", e(c.get("ceiling", "")))]))
            + page.drawer("Status", f"{u.status}, {e(short)}", page.facts([
                ("meaning", e(SAYS[u.status])), ("last entry", e(f"{u.seen[:16].replace('T', ' ')} UTC, {since(u.seen, now)} ago") if u.seen else ""),
                ("unit name", e(u.name)), ("earlier names", e(", ".join(n for n in u.names if n != u.name)) or "none")]))
            + page.drawer("How to reach it", you + (f" · {u.late} late message(s)" if u.late else ""), page.facts([
                ("you reach it", you), ("direct message", direct),
                ("inbox", mail + (f". Last read {since(u.read, now)} ago" if u.read else ". Never read")), ("channels", channels_line(u, desks))]))
            + (page.drawer("Open work", counts, inner, True) if u.rows or u.projects else '<p class="lead">No open work in the ledger.</p>') + kin)
    marks = "".join(f'<i id="unit-{e(n)}"></i>' for n in u.names)
    hint = " · ".join(x for x in (you, e(short), counts, f"{u.late} late message(s)" if u.late else "") if x)
    plain = f'{e(u.purpose)}{" " if u.purpose else ""}<small>{e(u.name[:-9])}</small> · '        # the address after the plain words
    return page.drawer(f'{marks}<span class="st">{MARK[u.status]} {u.status}</span> {e(u.label)}', plain + hint, body, open, "unit s-" + u.status)


STYLE = """<style>.st{color:var(--s)}.s-silent{--s:var(--silent)}.s-starved{--s:var(--starved)}.s-idle{--s:var(--idle)}.s-working{--s:var(--working)}.leaf{margin:0;padding:9px 0;border-top:1px solid var(--line);overflow-wrap:anywhere}.leaf em,.leaf small{color:var(--dim);font-style:normal}</style>"""


def programs(units: list[Unit]) -> list[tuple[Unit | None, list[Unit]]]:
    """(unit, the units it tracks) for the home and each area, the home first and the others by label: every unit in one
    place. A unit with a topic is under its function's area, the first by name where there are two; with none it is under
    the home, which works that charter until one opens (the Guide §3). With no home either, those left are under None, last."""
    heads = sorted((u for u in units if u.home or not u.topic), key=lambda u: (not u.home, u.label, u.name))
    lead = heads[0] if heads and heads[0].home else None
    got: dict[str, list[Unit]] = {u.name: [] for u in heads}
    lost: list[Unit] = []
    for u in units:
        if u.name in got:
            continue
        mine = (h for h in heads if (h.home and h.function == u.function) or page.is_desk_of((u.function, u.topic), (h.function, h.topic)))
        head = next(mine, lead)
        (got[head.name] if head else lost).append(u)
    return [(u, got[u.name]) for u in heads] + ([(None, lost)] if lost else [])


def sign(u: Unit) -> str:
    """A unit's status as its mark alone, its word for a reader who does not see it."""
    return f'<span class="st s-{u.status}" role="img" aria-label="{u.status}" title="{u.status}">{MARK[u.status]}</span>'


def branch(u: Unit, kids: list[Unit], name: str) -> str:
    """One line of the home's tree: the unit's mark and a link that opens its own drawer, and, opened, the same for the units it tracks."""
    title = f"{sign(u)} {page.link('unit-' + u.name, name)}"
    hint = page.esc(" · ".join(x for x in (u.purpose, u.status, f"{u.late} late message(s)" if u.late else "") if x))
    if not kids:
        return f'<p class="leaf"><b>{title}</b> <em>{hint}</em></p>'
    return page.drawer(title, f"{hint} · {len(kids)} unit(s)", "".join(branch(k, [], k.label) for k in kids))


def view(root: Path, now: datetime.datetime, only: frozenset[str] | None = None) -> str:
    """Units: three sub-tabs. Home holds the home, closed, and a tree of every area and unit under it, each line a link to its drawer;
    Areas holds each area's drawer; Units every other unit's, by the unit that tracks it. So a unit has one drawer, wherever it
    is linked from. Cut to the units `only` (#46), one area's page has no sub-tabs: that area open, its units under it."""
    units = [u for u in collect(root, now)[0] if only is None or only & set(u.names)]
    rows, entries = page.rows_data(root)
    on, desks = dyadlib.slugs_on(root), channel_desks(root)
    draw = lambda u, open=False, kin="": node(u, rows, entries, on, now, desks, open, kin)
    cut = [(head, sorted(kids, key=lambda u: (STATUSES.index(u.status), u.label, u.name))) for head, kids in programs(units)]
    labels = [head.label for head, _ in cut if head]
    name = lambda u: u.label + (f" {u.name[-8:]}" if labels.count(u.label) > 1 else "")          # two of one label are told apart by their holder
    homes, areas = [x for x in cut if x[0] and x[0].home], [x for x in cut if x[0] and not x[0].home]
    notes = page.drawer("What the statuses mean", "", page.facts([(x, page.esc(SAYS[x])) for x in STATUSES])
                        + '<p class="lead">These read the ledger alone. A unit deep in a long branch can read silent, and work done only in chat reads idle.</p>')
    if only is not None and not homes:
        return STYLE + "".join((draw(head, True) if head else "") + (page.drawer("Units", str(len(kids)), "".join(map(draw, kids)), True, "top") if kids
                                                                     else '<p class="lead">No unit yet.</p>') for head, kids in cut) + notes
    got = []
    if homes:
        tree = page.drawer("Areas", str(len(areas)), "".join(branch(a, kids, name(a)) for a, kids in areas) or '<p class="lead">No area yet.</p>', True, "top")
        under = [k for _, kids in homes for k in kids]
        tree += page.drawer("Units under the home", str(len(under)), "".join(branch(k, [], k.label) for k in under) or '<p class="lead">No unit yet.</p>', True, "top")
        got.append(("home", f"{sign(homes[0][0])} Home", "".join(draw(h) for h, _ in homes) + tree))
    if areas:
        got.append(("areas", f"Areas <small>{len(areas)}</small>", "".join(
            draw(a, kin=page.drawer("Its units", str(len(kids)), "".join(branch(k, [], k.label) for k in kids), True) if kids else '<p class="lead">No unit yet.</p>')
            for a, kids in areas)))
    if n := sum(len(kids) for _, kids in cut):
        got.append(("units", f"Units <small>{n}</small>", "".join(
            page.drawer("Under " + (page.link("unit-" + head.name, name(head)) if head else "no area"), str(len(kids)),
                        "".join(map(draw, kids)), True, "top") for head, kids in cut if kids)))
    return STYLE + page.parts("units", got) + notes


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
