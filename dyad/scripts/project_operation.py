#!/usr/bin/env python3
"""Dyad System Operation Dashboard (crafts/sysarch/rules/projection.md; steward d-work #42). Kernel: Python 3.12+.
One self-contained HTML page over every view an installed craft offers, so units and rows are read in one place while
each craft keeps its own records. The core owns the page and the Rows view (rows and board are its stores); a craft's
view is its own projector's.

A projector offers a view by two names, discovered with no list here:
  VIEW = (<key>, <tab title>, <rank>)      a one-line literal; tabs are ordered by rank, then key
  view(root, now) -> str                   the tab's HTML, every record value escaped (`esc`); "" shows no tab
  view(root, now, only=None) -> str        a view that can be cut to one unit: `only`, the unit names it then shows (#46)
Such a file is a **surface**, and a system may hold its own, `<instance>/surfaces/<key>.py`: one of a shipped key is drawn in its
place, and a surface of the system's own that fails shows its error and then the shipped one. It is code, so it reaches
`main` by a pull request, and one of another system's repository is never run.
Every view is built of one piece, `drawer`: a line that says what is inside, and the inside. `parts` cuts a view into sub-tabs (#48). Anchors are shared: `unit-<name>` and `row-<id>` (`link`); a link whose target no view drew becomes plain text.

`now` is the newest commit's time, never the clock, so one corpus state gives one page byte for byte; the browser alone
says how old the records are. A view that raises is a tab naming the failure, and the command exits 1. Read-only: it
writes <instance>/projections/operation.html, generated and never tracked, and holds no `Y`.

Another dyad system's page (steward d-work #47): `--repo` copies that repository to a temporary place, without its
`CLAUDE.md` files and `.claude`, reads the copy with this core's code and deletes it, on an error too (a killed process,
SIGKILL, is the one exception). Nothing of the target runs: not its scripts, its hooks or its git settings. What the
session's own git access cannot read is not read. Every page names its repository under the title, from `origin`.
  project_operation.py                     write this system's page and print one line per view
  project_operation.py --repo <target>     another system's: owner/name on GitHub, an https or ssh address, or a path
                                           (a relative path starts with `./` or `../`); default file
                                           <instance>/projections/operation-<owner>__<name>.html
  project_operation.py … --unit <name>     the same views cut to one unit, the units under it and their rows, in operation-<unit>.html, or
                                           operation-<owner>__<name>@<unit>.html with `--repo`; the home's is the whole page;
                                           a view that cannot be cut is left out (steward d-work #46)
  project_operation.py … --out <file>      write there; refused inside any git repository but that folder
"""
import sys
if sys.version_info < (3, 12):
    sys.exit("project_operation.py: Python 3.12+ required")
import ast, contextlib, datetime, hashlib, html, inspect, os, re, signal, subprocess, tempfile
from dataclasses import dataclass, replace
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dyadlib
import readonly

TITLE = "Dyad System Operation Dashboard"
ABOUT = ("A read-only status page for one dyad system: a tree of drawers over its units and its open rows of work, read from its "
         "records by code. It shows which units are silent, starved, idle or working, and how each is reached.")   # an Artifact's search text
VIEW = ("rows", "Rows", 20)
VIEW_LINE = re.compile(r'^VIEW = \("[a-z]+", "[^"]+", \d+\)$', re.M)
MISSING = '<span class="missing">not recorded</span>'
LANES = (("you", "Waiting on you"), ("unit", "Waiting on a unit"), ("outside", "Waiting on something else"),
         ("none", "No wait recorded"), ("backlog", "Backlog, not started"))
LANE_SAYS = {"you": "on you", "unit": "on a unit", "outside": "on something else", "none": "with no wait recorded", "backlog": "in backlog"}
SAFE = re.A
HTTPS = re.compile(r"https://([a-z0-9][\w.-]*(?::\d+)?)/([\w.~/-]+)", SAFE | re.I)
SSH = (re.compile(r"ssh://(?:[\w.-]+@)?([a-z0-9][\w.-]*)(?::\d+)?/([\w.~/-]+)", SAFE | re.I), re.compile(r"[\w.-]+@([a-z0-9][\w.-]*):([\w.~/-]+)", SAFE | re.I))
OWNER_NAME = re.compile(r"([a-z0-9][\w-]*)/([\w.-]+)", SAFE | re.I)
NOT_COPIED = ("CLAUDE.md", ".claude", "channels.local.txt")       # at any depth; the last names a place on another machine
GIT_TIMEOUT = 300                                                # seconds for the copy's fetch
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


def is_desk_of(unit: tuple[str, str | None], head: tuple[str, str | None]) -> bool:
    """Whether the unit of this (function, topic) is under that one, an area: a topic of the same function, whose head has none.
    The one rule for who is under whom, a unit's own page and the Units view's sub-tabs alike."""
    return unit[0] == head[0] and bool(unit[1]) and not head[1]


def unit_names(root: Path, unit: str) -> tuple[str, str, frozenset[str] | None]:
    """(title scope, `<function>[-<topic>]` or "" for the home, the names the page of `unit` is cut to): the unit under every name its holder has used,
    and, for an area, the units under it. `unit` is a unit name, or one without its `-<hp>` for every holder. The
    home's names are None, which cuts nothing. RuntimeError when `unit` is no unit name or the records name no such unit."""
    b, s = board(), dyadlib.load_guard("agent", "sessions")
    form = s.seat_form()[0]
    read = lambda n: s.parse_seat(n, form)
    bare = read(unit) is None
    u = read(unit + "-" + "0" * s.HP_LEN if bare else unit)
    if u is None:
        raise RuntimeError(f"{unit!r} is not a unit name, <function>[-<topic>]-<hp>, the -<hp> left out or not")
    key = "-".join(x for x in (u["function"], u["topic"]) if x)
    scope = s.title_scope(u, s.seat_domains(), root)[0]
    if s.seat_kind(u, None, root) == "leader":
        return scope, "", None
    known = {p.stem for p in s.sessions_dir(root).glob("*.md")}
    for n, f in b.load(root):
        known |= set(b.owners({"owner": f.get("seats", "").replace("\n", ";")} if b.is_cos(n) else f))
    def mine(n: str) -> bool:
        got = read(n)
        if got is None:
            return False
        same = got["function"] == u["function"] and got["topic"] == u["topic"] if bare else got["hp"] == u["hp"]
        return same or is_desk_of((got["function"], got["topic"]), (u["function"], u["topic"]))
    names = frozenset(filter(mine, known))
    if not (any((g := read(n))["function"] == u["function"] and g["topic"] == u["topic"] for n in names) if bare else unit in names):
        raise RuntimeError(f"no record names a unit {unit!r}")
    return scope, key, names


def claimed(root: Path, names) -> set[int]:
    """The rows the presence files of `names` claim."""
    s = dyadlib.load_guard("agent", "sessions")
    files = [p for n in names if (p := s.sessions_dir(root) / f"{n}.md").is_file()]
    return {int(x) for p in files for x in s.parse(p.read_text(errors="ignore")).get("rows", "").split() if x.isdigit()}


def refs_html(refs: str, rows: dict) -> str:
    """The row's `refs`, each id that names a row linked to it."""
    return re.sub(r"(?<![\w&#])(#?)(\d+)\b", lambda m: link(f"row-{m[2]}", m[1] + m[2]) if int(m[2]) in rows else m[0], esc(refs))


def drawer(title: str, hint: str, body: str, open: bool = False, cls: str = "", id: str = "") -> str:
    """One drawer of the tree, from HTML parts: its closed line is `title` and `hint`, which says what the inside holds."""
    return (f'<details class="d{" " + cls if cls else ""}"{f' id="{id}"' if id else ""}{" open" if open else ""}>'
            f'<summary><b>{title}</b> <em>{hint}</em></summary><div class="in">{body}</div></details>')


def parts(name: str, got: list[tuple[str, str, str]]) -> str:
    """One view cut into sub-tabs, (key, button HTML, body HTML) each, the first shown; a single part is its body alone. A
    link opens the part its target is in. With no script every part shows, one after the other. Ids are `<name>-<key>`."""
    if len(got) < 2:
        return "".join(body for _, _, body in got)
    at = lambda k: esc(f"{name}-{k}")
    buttons = "".join(f'<button type="button" role="tab" id="tab-{at(k)}" aria-controls="{at(k)}">{b}</button>' for k, b, _ in got)
    return (f'<div><div class="parts" role="tablist">{buttons}</div>'
            + "".join(f'<div class="part" id="{at(k)}" role="tabpanel" aria-labelledby="tab-{at(k)}">{body}</div>' for k, _, body in got) + "</div>")


def row_facts(i: int, rows: dict, f: dict[str, str], on: bool, now: datetime.datetime) -> tuple[str, str]:
    """(row `i`'s facts, its question first; its phase or state and its age in a few words)."""
    b, r = board(), rows[i]
    pid = dyadlib.project_of(r)
    phase, q = b.phase_name(f) or "", f.get("question", "").splitlines()
    age = b.age(f["since"], now) if f.get("since") else ""
    return facts([("question", esc(q[-1]) if q else "none asked" if f else ""), ("state", esc(r.state)), ("phase", esc(phase)),
                  ("owner", "; ".join(link("unit-" + o, o) for o in b.owners(f))), ("waits on", wait_html(f)),
                  ("since", esc(f"{f['since'][:10]}, {age}") if age else ""), ("next act", esc((f.get("next") or "").split("\n")[0])),
                  ("opened", esc(r.opened)), ("refs", refs_html(r.refs, rows) or "none")]
                 + ([("project", link(f"row-{pid}", dyadlib.row_label(pid, rows, on)))] if pid is not None else [])), " · ".join(x for x in (phase or r.state, age) if x)


def row_drawer(i: int, rows: dict, f: dict[str, str], on: bool, now: datetime.datetime, home: bool = False, name: str = "") -> str:
    """Row `i` as a drawer, its question first. Every view shows a row through this; only Rows passes `home`, which
    makes its copy the one `row-<id>` links open. `name`: the closed line's words in place of the row's label and title. Its
    class `r<id>` names the row in every copy, which the Navigator reads (`navigator.Clone.wired`)."""
    body, short = row_facts(i, rows, f, on, now)
    hint = f'{"" if name else esc(rows[i].title) + " "}<small>{esc(short)}</small>'
    return drawer(esc(name or dyadlib.row_label(i, rows, on)), hint, body, cls=f"r{i}", id=f"row-{i}" if home else "")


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


def view(root: Path, now: datetime.datetime, only: frozenset[str] | None = None) -> str:
    """Rows: every row not finished, by project and then in lanes by what it waits on; the finished are one count. Cut to
    the units `only`: their rows in flight, as the board guard reads a unit's own."""
    rows, entries = rows_data(root)
    on = dyadlib.slugs_on(root)
    own = None if only is None else {i for i, _ in board().unit_rows(only, claimed(root, only), rows, entries)}
    items = [(i, lane(r.state, entries.get(i, {}))) for i, r in sorted(rows.items(), reverse=True)
             if r.state not in dyadlib.TERMINAL_STATES and (own is None or i in own)]

    def lanes(groups: dict[str, list[int]], nested: bool) -> str:
        return "".join(drawer(esc(title), str(len(groups[k])), "".join(row_drawer(i, rows, entries.get(i, {}), on, now, True) for i in groups[k]),
                              k == "you" if nested else k != "backlog", "" if nested else "top") for k, title in LANES if k in groups)
    said = f"{len(items)} rows not finished; {len(rows) - len(items)} finished." if own is None else f"{len(items)} rows in flight in this unit's program."
    return (f'<p class="lead">{said}</p>'
            + projects(items, rows, entries, on, now, LANE_SAYS, lanes, True))


def view_modules(pkg: Path = dyadlib.PKG) -> list:
    """Every projector that offers a view, loaded, by rank then key. Only a file holding the `VIEW` line is loaded."""
    mods = [dyadlib.load_module(p, f"dyad_view_{dyadlib.projector_craft(p, pkg).replace('-', '_')}_{p.stem}")
            for p in dyadlib.projector_files(pkg) if VIEW_LINE.search(p.read_text())]
    return sorted(mods, key=lambda m: (m.VIEW[2], m.VIEW[0]))


@dataclass(frozen=True)
class Surface:
    key: str
    title: str
    rank: int
    view: object                     # its function, None when the file could not be loaded
    own: bool = False                # the system's own, not shipped
    wrong: str = ""                  # why it could not be loaded
    source: str = ""                 # the text of the file it is in
    shipped: "Surface | None" = None  # the one it stands in the place of


def own_surface(p: Path) -> Surface:
    """A system's own surface, loaded from the text that is on disk now: a changed file is read again without a restart."""
    text = p.read_text(errors="replace")
    m = VIEW_LINE.search(text)
    key, title, rank = ast.literal_eval(m[0].removeprefix("VIEW = ")) if m else (p.stem, p.stem, 95)
    name = f"dyad_surface_{p.stem}_{hashlib.sha256((str(p) + text).encode()).hexdigest()[:16]}"
    try:
        if not m:
            raise RuntimeError('it has no line `VIEW = ("<key>", "<tab title>", <rank>)`')
        if key != p.stem:
            raise RuntimeError(f"its key is {key!r} and its file is {p.name}; the two are one name")
        with readonly.drawing():
            view = dyadlib.load_module(p, name).view
        return Surface(key, title, rank, view, True, source=text)
    except (Exception, SystemExit) as e:
        return Surface(p.stem, title, rank, None, True, f"{type(e).__name__}: {e}", text)


def surfaces(root: Path, own: bool = True, pkg: Path = dyadlib.PKG) -> list[Surface]:
    """Every surface by rank then key: the shipped ones, the core's and each craft's, and with `own` the system's in
    `<instance>/surfaces/`, each in the place of the shipped one of its key."""
    got = {}
    for m in view_modules(pkg):
        src = Path(getattr(m, "__file__", None) or os.devnull).read_text()
        got[m.VIEW[0]] = Surface(*m.VIEW, m.view, source=src)
    d = dyadlib.instance(root) / "surfaces"
    for p in sorted(d.glob("[a-z]*.py")) if own and d.is_dir() else []:
        s = own_surface(p)
        got[s.key] = replace(s, shipped=got.get(s.key))
    return sorted(got.values(), key=lambda s: (s.rank, s.key))


def draw(s: Surface, root: Path, now: datetime.datetime, **more) -> tuple[str, str]:
    """(one surface's HTML, why it failed or ""). One that fails is named in its own place, with the shipped one under it: it
    never takes the page, and never fails unseen."""
    wrong = s.wrong
    if not wrong:
        try:
            with readonly.drawing():                 # a surface draws, and the record library alone saves
                body = s.view(root, now, **more)
            if not isinstance(body, str):
                raise TypeError("view() returned no text")
            return body, ""
        except (Exception, SystemExit) as e:
            wrong = f"{type(e).__name__}: {e}"
    under = draw(s.shipped, root, now)[0] if s.shipped and not more else ""
    return f'<p class="failed"><b>This view could not be read.</b> {esc(wrong)}{" The shipped one is shown below." if under else ""}</p>{under}', wrong


CSS = """
:root{color-scheme:light dark;--bg:light-dark(#f6f7f8,#14181b);--card:light-dark(#fff,#1d2327);--ink:light-dark(#1a1f24,#e6eaed);
--dim:light-dark(#5b6670,#9aa6af);--line:light-dark(#d5dade,#353e45);--link:light-dark(#0b5cad,#7ab8f5);--silent:light-dark(#b3261e,#ff8a80);
--starved:light-dark(#9a5b00,#f2b35c);--idle:light-dark(#5b6670,#9aa6af);--working:light-dark(#1b7040,#6fd19a)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box}body{margin:0 auto;max-width:1100px;padding:16px;background:var(--bg);color:var(--ink);font:15px/1.45 system-ui,sans-serif}
h1{font-size:1.35rem;margin:0}.repo{font-size:1.1rem;font-weight:600;overflow-wrap:anywhere}.repo small{font-weight:400}h2{font-size:1.02rem;margin:0;display:inline}h2 small{color:var(--dim);font-weight:400}p{margin:6px 0}
.lead,.asof,small,em{color:var(--dim)}em{font-style:normal;font-size:.85rem}a{color:var(--link)}
nav{display:flex;gap:6px;margin:14px 0;border-bottom:1px solid var(--line)}
nav button{font:inherit;color:var(--dim);background:none;border:0;border-bottom:3px solid transparent;padding:10px 14px;cursor:pointer}
nav button[aria-selected=true]{color:var(--ink);border-color:var(--link);font-weight:600}
.parts{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 14px}.parts button{font:inherit;color:var(--ink);background:var(--card);border:1px solid var(--line);border-radius:18px;padding:8px 14px;cursor:pointer}
.parts button[aria-selected=true]{border-color:var(--link);box-shadow:inset 0 0 0 1px var(--link);font-weight:600}.parts small{font-weight:400}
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
function part(p){if(!p)return;const g=p.parentElement;g.querySelectorAll(':scope>.part').forEach(x=>x.hidden=x!==p);
g.querySelectorAll(':scope>.parts button').forEach(b=>b.setAttribute('aria-selected',b.getAttribute('aria-controls')===p.id))}
document.querySelectorAll('.parts').forEach(n=>{n.querySelectorAll('button').forEach(b=>b.onclick=()=>part(document.getElementById(b.getAttribute('aria-controls'))));part(n.parentElement.querySelector(':scope>.part'))});
document.addEventListener('click',e=>{const a=e.target.closest('a.x');if(!a)return;e.preventDefault();
let t=document.getElementById(decodeURIComponent(a.getAttribute('href').slice(1)));if(!t)return;
t=t.closest('details')||t;show(t.closest('section.view').id.slice(5));part(t.closest('.part'));for(let d=t;d;d=d.parentElement&&d.parentElement.closest('details'))d.open=true;
document.querySelectorAll('.hit').forEach(x=>x.classList.remove('hit'));t.classList.add('hit');t.scrollIntoView({block:'center'});t.querySelector('summary')?.focus({preventScroll:true})});
const s=document.querySelector('time'),h=(Date.now()-Date.parse(s.dateTime))/36e5;
document.getElementById('old').textContent=h<1?' (under an hour old)':h<48?' ('+Math.round(h)+' hours old)':' ('+Math.round(h/24)+' days old)';
"""


def settle(body: str) -> str:
    """Each in-page link whose target no view drew, as its plain text."""
    ids = set(re.findall(r' id="([^"]+)"', body))
    return re.sub(r'<a class="x" href="#([^"]*)">(.*?)</a>', lambda m: m[0] if m[1] in ids else m[2], body)


def hosted(url: str) -> tuple[str, str] | None:
    """(name, https address) of a hosted repository's git address, None for any other: `owner/name` on GitHub, with the
    host before it elsewhere. A user name or token in the address is dropped, never shown."""
    url = re.sub(r"^(https://)[^/@]*@", r"\1", url.strip())
    m = HTTPS.fullmatch(url) or SSH[0].fullmatch(url) or SSH[1].fullmatch(url)
    if not m:
        return None
    host, path = m[1].lower(), m[2].strip("/").removesuffix(".git").strip("/")
    if len(parts := path.split("/")) < 2 or any(p in ("", ".", "..") for p in parts):
        return None
    return (path if host == "github.com" else f"{host}/{path}"), f"https://{host}/{path}"


def origin(root: Path) -> tuple[str, str] | None:
    """`hosted` of the `origin` a checkout records; reading a setting runs nothing of the repository."""
    r = subprocess.run(["git", "config", "--get", "remote.origin.url"], cwd=root, capture_output=True, text=True, env=dyadlib.git_env())
    return hosted(r.stdout) if r.returncode == 0 else None


@dataclass(frozen=True)
class Target:
    """A repository `--repo` names: what git is given, how git may reach it, its folder's name, its hosted name."""
    url: str
    how: str                                                     # the one transport git is allowed: https, ssh or file
    folder: str
    repo: tuple[str, str] | None

    @property
    def file(self) -> str:
        """The page's default file name, one per repository."""
        name = self.repo[0].replace("/", "__") if self.repo else f"{self.folder}-{hashlib.sha256(self.url.encode()).hexdigest()[:8]}"
        return "operation-" + re.sub(r"[^\w.-]", "-", name) + ".html"


def target(arg: str) -> Target:
    """The repository `arg` names, or RuntimeError: a flag, a credential and any transport but https, ssh and a local path
    are refused before git is called."""
    shown = esc_line(re.sub(r"//[^/@]*@", "//…@", arg))
    if not arg or arg.startswith("-"):
        raise RuntimeError(f"--repo takes owner/name, an https or ssh address, or a path, not {shown!r}")
    url = f"https://github.com/{arg}" if OWNER_NAME.fullmatch(arg) else arg
    if "://" in url or "::" in url or SSH[1].fullmatch(url):
        how = "https" if HTTPS.fullmatch(url) else "ssh" if SSH[0].fullmatch(url) or SSH[1].fullmatch(url) else None
        if how is None:
            raise RuntimeError(f"--repo {shown!r}: only a plain https or ssh address with no credential in it, or a local path, is read")
        if (repo := hosted(url)) is None:
            raise RuntimeError(f"--repo {shown!r} names no repository on its host")
        return Target(url, how, repo[0].split("/")[-1], repo)
    path = Path(arg).expanduser().resolve()
    if not path.is_dir():
        raise RuntimeError(f"--repo {shown!r}: no such folder (a GitHub repository is owner/name)")
    return Target(str(path), "file", path.name or "repository", origin(path))


def esc_line(s: str) -> str:
    """One printable line of at most 200 characters, for a message."""
    return re.sub(r"[^ -~…]", "?", s)[:200]


def git_copy(args: list[str], what: str, **env: str) -> None:
    """One git call of the copy, or RuntimeError with git's last line; `env` beside the session's own."""
    try:
        r = subprocess.run(["git", *args], capture_output=True, text=True, timeout=GIT_TIMEOUT, stdin=subprocess.DEVNULL,
                           env={**dyadlib.git_env(), "GIT_TERMINAL_PROMPT": "0", "GIT_LFS_SKIP_SMUDGE": "1", **env})
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"{what}: git gave no answer in {GIT_TIMEOUT} s") from None
    if r.returncode:
        raise RuntimeError(f"{what}: {esc_line((r.stderr.strip().splitlines() or ['git failed'])[-1])}")


@contextlib.contextmanager
def copied(t: Target):
    """A checkout of `t` in a temporary folder, deleted on every way out, a termination signal included. A hosted
    repository is copied without its history. Hooks are off and links are written as plain files; after the fetch no
    setting but the copy's own is read, and this system's DYAD_INSTANCE does not reach the target."""
    def stop(num, _):
        sys.exit(128 + num)
    was = {}
    with contextlib.suppress(ValueError):                         # off the main thread no handler can be set
        for s in (signal.SIGTERM, signal.SIGHUP):
            was[s] = signal.signal(s, stop)
    env = dict(os.environ)
    try:
        with tempfile.TemporaryDirectory(prefix="dyad-operation-") as d:
            root = Path(d) / t.folder
            off = ["-c", "core.hooksPath=/dev/null", "-c", "core.symlinks=false"]
            git_copy([*off, "clone", "-q", *off, "--template=", "--no-checkout", "--no-recurse-submodules", "--no-tags",
                      *([] if t.how == "file" else ["--depth", "1"]), "--", t.url, str(root)],
                     f"cannot read {t.repo[0] if t.repo else t.folder}", GIT_ALLOW_PROTOCOL=t.how)
            os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
            os.environ.pop("DYAD_INSTANCE", None)
            at = ["-C", str(root)]
            git_copy([*at, "sparse-checkout", "set", "--no-cone", "/*", *(f"!{x}" for x in NOT_COPIED)], "cannot prepare the copy")
            git_copy([*at, "checkout", "-q"], "cannot write the copy")
            yield root
    finally:
        os.environ.clear(); os.environ.update(env)
        for s, h in was.items():
            signal.signal(s, h)


def need_rows(root: Path, t: Target) -> None:
    """RuntimeError when the copy holds no row store: it is no dyad system, and an empty page would read as a quiet one."""
    d = dyadlib.rows_dir(root)
    if not any(p.stem.isdigit() for p in d.glob("*.md")):
        raise RuntimeError(f"{t.repo[0] if t.repo else t.folder} is no dyad system this command can read: it holds no row in {d.relative_to(root)}")


def out_file(arg: str, root: Path) -> Path:
    """Where `--out` writes, or RuntimeError when that is a folder or lies in a git repository, this checkout's
    untracked projections folder excepted: a page holds a system's private records."""
    if not arg:
        raise RuntimeError("--out takes a file")
    p, own = Path(arg).expanduser().resolve(), (dyadlib.instance(root) / "projections").resolve()
    if p.is_dir():
        raise RuntimeError(f"--out {esc_line(arg)!r} is a folder; name a file")
    if own in p.parents:
        r = subprocess.run(["git", "ls-files", "--error-unmatch", "--", str(p)], cwd=root, capture_output=True, env=dyadlib.git_env())
        if r.returncode:
            return p
    for d in p.parents:
        if os.path.lexists(d / ".git") or ((d / "HEAD").is_file() and (d / "objects").is_dir()):
            raise RuntimeError(f"--out {esc_line(arg)!r} lies in the git repository {esc_line(str(d))}, where a system's records could be committed")
    return p


def version(tree: Path) -> str | None:
    """The core version in `tree`'s VERSION file, None when there is none to read."""
    with contextlib.suppress(OSError, UnicodeDecodeError):
        v = (tree / "VERSION").read_text().strip()
        return v if re.fullmatch(r"[\w.+-]{1,40}", v, SAFE) else None
    return None


def header(root: Path, folder: str, repo: tuple[str, str] | None) -> str:
    """Which repository the page shows, its address the one link out of the page, and what read it."""
    name = (f'<a href="{html.escape(repo[1], quote=True)}" target="_blank" rel="noopener noreferrer">{esc(repo[0])}</a>' if repo
            else f"{esc(folder)} <small>a folder; no hosted repository is recorded</small>")
    here, there = version(dyadlib.PKG), version(root / "dyad")
    read = f"Read by dyad-operator {esc(here or 'of no recorded version')}"
    if there != here:
        read += f"; this system has {esc(there)}, so a record whose form differs could be misread" if there else "; this system records no core version"
    r = subprocess.run(["git", "rev-parse", "--is-shallow-repository"], cwd=root, capture_output=True, text=True, env=dyadlib.git_env())
    if r.stdout.strip() == "true":
        read += ". Copied without its history, which the Staging audit reads: a staging, start or return before the newest commit is not shown"
    return f'<p class="repo">{name}</p><p class="asof">{read}.</p>'


def render(name: str, now: datetime.datetime, views: list[tuple[str, str, str]], about: str = "") -> str:
    """The page from (key, title, HTML) per view: the same views, time and `about` (`header`) give the same bytes."""
    tabs = "".join(f'<button type="button" role="tab" data-k="{k}" aria-controls="view-{k}">{esc(t)}</button>' for k, t, _ in views)
    body = settle("".join(f'<section class="view" id="view-{k}" role="tabpanel">{h}</section>' for k, _, h in views))
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{TITLE}</title><meta name="claude:search" content="{ABOUT}"><style>{CSS}</style></head><body><h1>{TITLE}</h1>{about}<p class="asof">{esc(name)} · records as of '
            f'<time datetime="{now.isoformat()}">{now:%Y-%m-%d %H:%M} UTC</time><span id="old"></span>. Read from the records by code; '
            f'answers are given in chat, not here.</p><nav role="tablist">{tabs}</nav>{body}<script>{JS}</script></body></html>\n')


def build(root: Path, pkg: Path = dyadlib.PKG, of: Target | None = None, scope: str = "", only: frozenset[str] | None = None) -> tuple[str, list[str], list[str]]:
    """(page, one line per view, the keys that failed). `of`: what `root` is a copy of, else `root` names itself. `scope`
    and `only`, of `unit_names`, cut the page to one unit."""
    now, views, lines, failed = as_of(root), [], [], []
    for s in surfaces(root, of is None, pkg):        # never a surface of another system's repository
        key, title = s.key, s.title
        if only is not None and s.view and "only" not in inspect.signature(s.view).parameters:
            lines.append(f"skip [project] operation view {key}: it cannot be cut to one unit")
            continue
        body, wrong = draw(s, root, now, **({} if only is None else {"only": only}))
        if wrong:
            failed.append(key)
        if not body:
            continue                                 # a view with nothing to show has no tab (steward #43)
        views.append((key, title, body))
        lines.append(f"{'FAIL' if key in failed else 'ok  '} [project] operation view {key}: {len(body.encode())} bytes")
    name = dyadlib.load_guard("agent", "sessions").system_handle(root)
    return render(name if only is None else f"{name}/{scope}", now, views,
                  header(root, *((of.folder, of.repo) if of else (root.name, origin(root))))), lines, failed


def main() -> int:
    root = dyadlib.repo_root()
    given = dyadlib.cli_parse(dyadlib.CLI[("project", None)], sys.argv[1:]).values
    flag = lambda name: next(iter(given[name]), "") if name in given else None      # "" when it was given no value
    repo, to, unit, folder = flag("--repo"), flag("--out"), flag("--unit"), dyadlib.instance(root) / "projections"

    def cut(at: Path) -> tuple[str, dict]:
        """(the file name's suffix, what `build` takes more) for `--unit`, its records read in `at`."""
        scope, key, only = ("", "", None) if unit is None else unit_names(at, unit)
        return key, {} if only is None else {"scope": scope, "only": only}
    try:
        out = None if to is None else out_file(to, root)
        if repo is None:
            key, more = cut(root)
            text, lines, failed = build(root, **more)
            page = f"operation{'-' if key else ''}{key}.html"
        else:
            t = target(repo)
            with copied(t) as copy:
                need_rows(copy, t)
                key, more = cut(copy)
                text, lines, failed = build(copy, of=t, **more)
            page = t.file.removesuffix(".html") + (f"@{key}" if key else "") + ".html"     # no repository's file name holds an @
        out = out or folder / page
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text)
    except (RuntimeError, OSError) as e:
        print(f"FAIL [project] operation: {e}", file=sys.stderr)
        return 1
    print("\n".join(lines))
    print(f"ok   [project] operation: {len(text.encode())} bytes -> {out}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
