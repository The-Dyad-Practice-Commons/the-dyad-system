#!/usr/bin/env python3
"""Dyad System Operation Dashboard (crafts/sysarch/rules/projection.md; steward d-work #42). Kernel: Python 3.12+.
One self-contained HTML page over every view an installed craft offers, so units and rows are read in one place while
each craft keeps its own records. The core owns the page and the Rows view (rows and board are its stores); a craft's
view is its own projector's.

A projector offers a view by two names, discovered with no list here:
  VIEW = (<key>, <tab title>, <rank>)      a one-line literal; tabs are ordered by rank, then key
  view(root, now) -> str                   the tab's HTML, every record value escaped (`esc`); "" shows no tab
Every view is built of one part, `drawer`: a line that says what is inside, and the inside. Anchors are shared: `unit-<name>` and `row-<id>` (`link`); a link whose target no view drew becomes plain text.

`now` is the newest commit's time, never the clock, so one corpus state gives one page byte for byte; the browser alone
says how old the records are. A view that raises is a tab naming the failure, and the command exits 1. Read-only: it
writes <instance>/projections/operation.html, generated and never tracked, and holds no `Y`.
  project_operation.py        write the page and print one line per view
"""
import sys
if sys.version_info < (3, 12):
    sys.exit("project_operation.py: Python 3.12+ required")
import datetime, html, re, subprocess
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dyadlib

TITLE = "Dyad System Operation Dashboard"
ABOUT = ("A read-only status page for one dyad system: a tree of drawers over its units and its open rows of work, read from its "
         "records by code. It shows which units are silent, starved, idle or working, and how each is reached.")   # an Artifact's search text
VIEW = ("rows", "Rows", 20)
VIEW_LINE = re.compile(r'^VIEW = \("[a-z]+", "[^"]+", \d+\)$', re.M)
MISSING = '<span class="missing">not recorded</span>'
LANES = (("you", "Waiting on you"), ("unit", "Waiting on a unit"), ("outside", "Waiting on something else"),
         ("none", "No wait recorded"), ("backlog", "Backlog, not started"))
LANE_SAYS = {"you": "on you", "unit": "on a unit", "outside": "on something else", "none": "with no wait recorded", "backlog": "in backlog"}
INVARIANTS = [("every-lane-has-its-words", lambda: list(LANE_SAYS) == [k for k, _ in LANES]),
              ("lanes-distinct", lambda: len({k for k, _ in LANES}) == len(LANES)),        # crafts/syseng/rules/invariants.md
              ("view-key-is-a-word", lambda: VIEW[0].isalpha() and VIEW[0].islower())]
dyadlib.enforce(INVARIANTS, __name__)


def esc(s) -> str:
    """Escaped, with any URL scheme broken by a zero-width space: a record's text never becomes a reference."""
    return html.escape(str(s), quote=True).replace("http://", "http\u200b://").replace("https://", "https\u200b://")


def link(anchor: str, text: str) -> str:
    return f'<a class="x" href="#{esc(anchor)}">{esc(text)}</a>'


def facts(pairs) -> str:
    """A definition list of (label, HTML value); an empty value reads as not recorded."""
    return "<dl>" + "".join(f"<dt>{esc(k)}</dt><dd>{v or MISSING}</dd>" for k, v in pairs) + "</dl>"


def as_of(root: Path) -> datetime.datetime:
    """The newest commit's time in UTC: the page's one clock. RuntimeError outside a repository with a commit."""
    r = subprocess.run(["git", "log", "-1", "--format=%cI"], cwd=root, capture_output=True, text=True, env=dyadlib.git_env())
    if r.returncode or not r.stdout.strip():
        raise RuntimeError("no commit to read the records' time from")
    return datetime.datetime.fromisoformat(r.stdout.strip()).astimezone(datetime.timezone.utc)


def board():
    return dyadlib.load_guard("agent", "board")


def is_live(state: str) -> bool:
    """Work in flight: neither finished nor still in the backlog."""
    return state not in dyadlib.TERMINAL_STATES and state != "backlog"


def lane(state: str, entry: dict[str, str]) -> str:
    """Which lane of Rows a row not finished stands in, from its state and its board entry's `waiting-on`."""
    wait = entry.get("waiting-on", "")
    if state == "backlog":
        return "backlog"
    if wait == "operator":
        return "you"
    if wait.startswith("unit "):
        return "unit"
    return "outside" if wait or state == "blocked" else "none"


def wait_html(entry: dict[str, str]) -> str:
    wait = entry.get("waiting-on", "")
    if wait == "operator":
        return "you"
    return link("unit-" + wait[5:].strip(), wait[5:].strip()) if wait.startswith("unit ") else esc(wait)


def rows_data(root: Path) -> tuple[dict, dict]:
    """({id: row}, {id: board entry}) from the core's parsers."""
    b = board()
    return {r.id: r for r in dyadlib.read_rows(root)}, {int(n): f for n, f in b.load(root) if not b.is_cos(n)}


def refs_html(refs: str, rows: dict) -> str:
    """The row's `refs`, each id that names a row linked to it."""
    return re.sub(r"(?<![\w&#])(#?)(\d+)\b", lambda m: link(f"row-{m[2]}", m[1] + m[2]) if int(m[2]) in rows else m[0], esc(refs))


def drawer(title: str, hint: str, body: str, open: bool = False, cls: str = "", id: str = "") -> str:
    """One drawer of the tree, from HTML parts: its closed line is `title` and `hint`, which says what the inside holds."""
    return (f'<details class="d{" " + cls if cls else ""}"{f' id="{id}"' if id else ""}{" open" if open else ""}>'
            f'<summary><b>{title}</b> <em>{hint}</em></summary><div class="in">{body}</div></details>')


def row_drawer(i: int, rows: dict, f: dict[str, str], on: bool, now: datetime.datetime, home: bool = False, name: str = "") -> str:
    """Row `i` as a drawer, its question first. Every view shows a row through this; only Rows passes `home`, which
    makes its copy the one `row-<id>` links open. `name`: the closed line's words in place of the row's label and title."""
    b, r = board(), rows[i]
    pid = dyadlib.project_of(r)
    phase, q = b.phase_name(f) or "", f.get("question", "").splitlines()
    age = b.age(f["since"], now) if f.get("since") else ""
    body = facts([("question", esc(q[-1]) if q else "none asked" if f else ""), ("state", esc(r.state)), ("phase", esc(phase)),
                  ("owner", "; ".join(link("unit-" + o, o) for o in b.owners(f))), ("waits on", wait_html(f)),
                  ("since", esc(f"{f['since'][:10]}, {age}") if age else ""), ("next act", esc((f.get("next") or "").split("\n")[0])),
                  ("opened", esc(r.opened)), ("refs", refs_html(r.refs, rows) or "none")]
                 + ([("project", link(f"row-{pid}", dyadlib.row_label(pid, rows, on)))] if pid is not None else []))
    hint = f'{"" if name else esc(r.title) + " "}<small>{esc(" · ".join(x for x in (phase or r.state, age) if x))}</small>'
    return drawer(esc(name or dyadlib.row_label(i, rows, on)), hint, body, id=f"row-{i}" if home else "")


def projects(items: list[tuple[int, str]], rows: dict, entries: dict, on: bool, now: datetime.datetime, words: dict[str, str],
             inner, home: bool = False) -> str:
    """Rows as drawers, by project and then as `inner(groups, nested)` draws one project's groups: the level every view
    shares. `words`: group -> its words, the operator's first. A project with something on the operator comes first and
    opens; Ungrouped is last. Where no row of the system names a project there is no such level."""
    got = dyadlib.by_project(items, rows, first := next(iter(words)))
    if not dyadlib.project_rows(rows):
        return "".join(inner(groups, False) for _, _, groups in got)
    out = []
    for pid, own, groups in got:
        known = pid in rows
        name = board().UNGROUPED if pid is None else dyadlib.row_label(pid, rows, on)
        hint = (f"{esc(rows[pid].title)} · " if known else "") + esc(board().group_counts(own, groups, words))
        itself = row_drawer(pid, rows, entries.get(pid, {}), on, now, home, "The project itself") if known else ""
        out.append(drawer(esc(name), hint, itself + inner(groups, True), own == first or first in groups, "top" if home else ""))
    return "".join(out)


def view(root: Path, now: datetime.datetime) -> str:
    """Rows: every row not finished, by project and then in lanes by what it waits on; the finished are one count."""
    rows, entries = rows_data(root)
    on = dyadlib.slugs_on(root)
    items = [(i, lane(r.state, entries.get(i, {}))) for i, r in sorted(rows.items(), reverse=True) if r.state not in dyadlib.TERMINAL_STATES]

    def lanes(groups: dict[str, list[int]], nested: bool) -> str:
        return "".join(drawer(esc(title), str(len(groups[k])), "".join(row_drawer(i, rows, entries.get(i, {}), on, now, True) for i in groups[k]),
                              k == "you" if nested else k != "backlog", "" if nested else "top") for k, title in LANES if k in groups)
    return (f'<p class="lead">{len(items)} rows not finished; {len(rows) - len(items)} finished.</p>'
            + projects(items, rows, entries, on, now, LANE_SAYS, lanes, True))


def view_modules(pkg: Path = dyadlib.PKG) -> list:
    """Every projector that offers a view, loaded, by rank then key. Only a file holding the `VIEW` line is loaded."""
    mods = [dyadlib.load_module(p, f"dyad_view_{dyadlib.projector_craft(p, pkg).replace('-', '_')}_{p.stem}")
            for p in dyadlib.projector_files(pkg) if VIEW_LINE.search(p.read_text())]
    return sorted(mods, key=lambda m: (m.VIEW[2], m.VIEW[0]))


CSS = """
:root{color-scheme:light dark;--bg:light-dark(#f6f7f8,#14181b);--card:light-dark(#fff,#1d2327);--ink:light-dark(#1a1f24,#e6eaed);
--dim:light-dark(#5b6670,#9aa6af);--line:light-dark(#d5dade,#353e45);--link:light-dark(#0b5cad,#7ab8f5);--silent:light-dark(#b3261e,#ff8a80);
--starved:light-dark(#9a5b00,#f2b35c);--idle:light-dark(#5b6670,#9aa6af);--working:light-dark(#1b7040,#6fd19a)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box}body{margin:0 auto;max-width:1100px;padding:16px;background:var(--bg);color:var(--ink);font:15px/1.45 system-ui,sans-serif}
h1{font-size:1.35rem;margin:0}h2{font-size:1.02rem;margin:0;display:inline}h2 small{color:var(--dim);font-weight:400}p{margin:6px 0}
.lead,.asof,small,em{color:var(--dim)}em{font-style:normal;font-size:.85rem}a{color:var(--link)}
nav{display:flex;gap:6px;margin:14px 0;border-bottom:1px solid var(--line)}
nav button{font:inherit;color:var(--dim);background:none;border:0;border-bottom:3px solid transparent;padding:10px 14px;cursor:pointer}
nav button[aria-selected=true]{color:var(--ink);border-color:var(--link);font-weight:600}
summary{cursor:pointer}:focus-visible{outline:2px solid var(--link);outline-offset:2px}
.group{margin:18px 0}.d{border-top:1px solid var(--line)}.d>summary{padding:9px 0;overflow-wrap:anywhere}.in{margin-left:18px}
.top{border:0;margin:20px 0}.top>.in{margin:0}.top>summary{font-size:1.05rem}
dl{display:grid;grid-template-columns:minmax(5.5rem,10rem) 1fr;gap:5px 12px;margin:0;padding:2px 0 12px}
dt{color:var(--dim)}dd{margin:0;overflow-wrap:anywhere}.missing{color:var(--dim);font-style:italic}.hit{outline:2px solid var(--link)}
@media(max-width:520px){.in{margin-left:12px}dl{grid-template-columns:5.5rem 1fr;gap:5px 8px}}
.failed{border:1px solid var(--silent);border-radius:8px;padding:12px}
"""
JS = """
const T=[...document.querySelectorAll('nav button')],P=[...document.querySelectorAll('section.view')];
function show(k){T.forEach(b=>b.setAttribute('aria-selected',b.dataset.k===k));P.forEach(p=>p.hidden=p.id!=='view-'+k)}
T.forEach(b=>b.onclick=()=>show(b.dataset.k));if(T.length)show(T[0].dataset.k);
document.addEventListener('click',e=>{const a=e.target.closest('a.x');if(!a)return;e.preventDefault();
let t=document.getElementById(decodeURIComponent(a.getAttribute('href').slice(1)));if(!t)return;
t=t.closest('details')||t;show(t.closest('section.view').id.slice(5));for(let d=t;d;d=d.parentElement&&d.parentElement.closest('details'))d.open=true;
document.querySelectorAll('.hit').forEach(x=>x.classList.remove('hit'));t.classList.add('hit');t.scrollIntoView({block:'center'});t.querySelector('summary')?.focus({preventScroll:true})});
const s=document.querySelector('time'),h=(Date.now()-Date.parse(s.dateTime))/36e5;
document.getElementById('old').textContent=h<1?' (under an hour old)':h<48?' ('+Math.round(h)+' hours old)':' ('+Math.round(h/24)+' days old)';
"""


def settle(body: str) -> str:
    """Each in-page link whose target no view drew, as its plain text."""
    ids = set(re.findall(r' id="([^"]+)"', body))
    return re.sub(r'<a class="x" href="#([^"]*)">(.*?)</a>', lambda m: m[0] if m[1] in ids else m[2], body)


def render(name: str, now: datetime.datetime, views: list[tuple[str, str, str]]) -> str:
    """The page from (key, title, HTML) per view: the same views and time give the same bytes."""
    tabs = "".join(f'<button type="button" role="tab" data-k="{k}" aria-controls="view-{k}">{esc(t)}</button>' for k, t, _ in views)
    body = settle("".join(f'<section class="view" id="view-{k}" role="tabpanel">{h}</section>' for k, _, h in views))
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{TITLE}</title><meta name="claude:search" content="{ABOUT}"><style>{CSS}</style></head><body><h1>{TITLE}</h1><p class="asof">{esc(name)} · records as of '
            f'<time datetime="{now.isoformat()}">{now:%Y-%m-%d %H:%M} UTC</time><span id="old"></span>. Read from the records by code; '
            f'answers are given in chat, not here.</p><nav role="tablist">{tabs}</nav>{body}<script>{JS}</script></body></html>\n')


def build(root: Path, pkg: Path = dyadlib.PKG) -> tuple[str, list[str], list[str]]:
    """(page, one line per view, the keys that failed)."""
    now, views, lines, failed = as_of(root), [], [], []
    for m in view_modules(pkg):
        key, title, _ = m.VIEW
        try:
            body = m.view(root, now)
        except Exception as e:                       # one craft's view never takes the page, and never fails unseen
            failed.append(key)
            body = f'<p class="failed"><b>This view could not be read.</b> {esc(type(e).__name__)}: {esc(e)}</p>'
        if not body:
            continue                                 # a view with nothing to show has no tab (steward #43)
        views.append((key, title, body))
        lines.append(f"{'FAIL' if key in failed else 'ok  '} [project] operation view {key}: {len(body.encode())} bytes")
    return render(dyadlib.load_guard("agent", "sessions").system_handle(root), now, views), lines, failed


def main() -> int:
    root = dyadlib.repo_root()
    try:
        text, lines, failed = build(root)
    except RuntimeError as e:
        print(f"FAIL [project] operation: {e}", file=sys.stderr)
        return 1
    out = dyadlib.instance(root) / "projections" / "operation.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text)
    print("\n".join(lines))
    print(f"ok   [project] operation: {len(text.encode())} bytes -> {out}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
