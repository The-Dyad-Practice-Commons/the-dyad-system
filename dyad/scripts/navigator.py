#!/usr/bin/env python3
"""Dyad System Navigator: every record of a clone as one live page. Kernel: Python 3.12+ and git; to save, the record library's packages.
It reads the files of a clone as they are at each load. A record has its own address, so links, the
browser's back button and bookmarks work, with no script on the page too.
  /                         the work not finished, what waits on the operator first; `?q=&state=&area=&type=&project=` narrows it
  /tab/<key>                a surface: the Operation Dashboard's views, live, the system's own among them (project_operation.py)
  /stores, /<kind>          what the repository holds, a kind for each schema of the record library, and the records of one kind
  /unit/<name>              the home, an area or a unit, put together from its several files, each field with where it comes from
  /schema, /schema/<name>   every schema, the shipped ones and the system's own: its fields, links, records and views
  /rule/<key>               a Rule beside the code that names it, and /function/<key> a function beside where it came from (code_records.py)
  /record/<id>              a typed record, and /<kind>/<key> any other record, whole, with what it points to and what points to it (the reference register, Rule-20)
  /default/...              the same pages by the shipped surfaces alone
  /edit/<id>?view=<view>    a typed record as a form; /new and /new/<type> a new one; /send what is saved here and not yet sent
**What is written.** Typed records alone, and by the record library alone: `typed_records.save` and `make`, each one commit in the clone by the
operator. A surface draws under `readonly.drawing`, which refuses it every write. The system's own records are read only. A schema in use becomes a branch for a pull request. Nothing is deleted. `/send` pushes with the
operator's own git sign-in, shows git's words and never forces. Another clone's records (`--repo`) are read only.
**How old it is.** The top of every page says when the clone last looked at its other end and how far behind it was then. `/fresh` looks again,
and moves the clone forward where it has nothing of its own: a fast-forward with no hook run, never a merge.
**What a surface may do.** It returns any HTML and style. A script runs only when it stands word for word in the surface's own file, so no
text of a record can become one; what it needs of the records goes in the page's elements. Nothing is loaded from another
site. Every value from a record is escaped here, and links to a row, a record or a unit are the shared `link`.
**Who may ask.** This computer alone, by its own name in the request. With `--phone` the home network too, on the address the
command prints. That page is not encrypted, so a network others share is refused where it can be told. The printed address holds a key, new
at each start and then kept in a cookie: the home network sees nothing without it, and nobody writes without it, this computer's own
browser too. A write is a POST that also carries the page's own mark, comes from this page and no other site, and is small.
  navigator.py [--port <N>] [--repo <path>] [--phone]      serve; another clone's own surfaces are never run
  navigator.py --once --out <file> [--repo <path>]         write the first page to a file
"""
import sys
if sys.version_info < (3, 12):
    sys.exit("navigator.py: Python 3.12+ required")
import base64, datetime, hashlib, hmac, html, ipaddress, json, os, re, secrets, socket, subprocess, threading
from dataclasses import dataclass, field
from functools import cached_property
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlencode, urlsplit
sys.path.insert(0, str(Path(__file__).resolve().parent))
import code_records as code
import customize
import dyadlib
import native_records as native
import project_operation as page
import project_records
import record_forms as forms
import typed_records as lib

NAME = "Dyad System Navigator"
PORT = 8017
CLI_FLAGS = dyadlib.cli_forms("navigator")
SHIPPED = lib.shipped_types()[0]
JOINED = "put together"                                          # the form of a kind read from several files
UNITS = ("home", "area", "unit")                                  # one thing in three schemas: the address is always /unit/<name>
GATHERED = {n for n, t in SHIPPED.items() if t.read_only and n not in (*UNITS, "project") and (t.form == JOINED or not t.store.startswith(("d-work/", "audits/", "preferences-corpus/MANDATES")))}
#   the kinds read through the library alone: what the system follows and how it is built. Their links are their fields' own.
LOGS = {"change-log-row", "event", "release"}                     # the gathered kinds that grow at the end: the newest is shown first
GOALS = {"rule": ("rule", "Rule-"), "craft": ("craft", ""), "dmc": ("decision-record", "")}   # the register's target -> the kind and its key's opening
OF = {"incident": "incident", "typed_record": "record",          # the register's source of a link -> the kind of record it is
      **{t.stored["entity"]: n for n, t in SHIPPED.items() if t.stored.get("entity") and n not in GATHERED and t.form != JOINED and not t.extends}}
ADDRESS = re.compile(r"[a-z][a-z-]*")
FILTERS = ("q", "state", "area", "type", "project")
STATES = (("you", "Waiting on you"), ("unfinished", "Not finished"), ("finished", "Finished"))
BODY_MAX = 256_000                                               # bytes of a form
OLD = 30 * 60                                                    # seconds since the last look after which a page says so loudly
SEND_TIMEOUT = 900                                               # seconds: a push runs the clone's own checks first
MANY = 300                                                       # how many records a list shows before it asks
SNIPPET = 70                                                     # characters shown on each side of what was found
KEY_LETTERS, KEY_LENGTH = "abcdefghjkmnpqrstuvwxyz23456789", 12  # no letter that reads as another: a phone's owner may type it
WORDS = {   # the register's kinds, in the reader's words: (what it points to, what points to it); any other reads by its field and store
    "row.refs->row": ("Builds on or cites", "Built on or cited by"), "row.project->row": ("In project", "Rows of this project"),
    "row.refs->rule": ("Rules cited", "Cited by rows"), "row.refs->craft": ("Crafts named", "Named by rows"), "row.disposed->pr": ("Pull requests named", "Named by rows"),
    "typed_record.refs->row": ("Rows of work", "Records about this row"), "typed_record.link->typed_record": ("Linked to", "Linked from"),
    "incident.dwork->row": ("For row", "Incidents"), "record.ledger->row": ("Rows cited", "Cited in records"),
    "message.row->row": ("About row", "Messages"), "plan.base->commit": ("Written against commit", "Plans written against it"),
    "decision.record->dmc": ("Applies", "Applied by")}
NOUNS = {"plan": "Plan", "provenance": "Your words", "board-entry": "Board entry", "ruling": "Rulings", "trace": "Trace"}      # the files named by their row, in the order a row shows them
INVARIANTS = [   # crafts/syseng/rules/invariants.md
    ("nouns-are-the-files-named-by-their-row", lambda: set(NOUNS) == {n for n, t in SHIPPED.items() if re.fullmatch(r"d-work/[a-z-]+/<(?:id|row)>\.md", t.store) and n not in ("row", "project")}),
    ("no-address-names-two-things", lambda: not set(SHIPPED) & {"tab", "stores", "schema", "default", "record", "edit", "new", "send", "fresh"} and all(map(ADDRESS.fullmatch, SHIPPED))),
    ("key-is-long-enough", lambda: len(set(KEY_LETTERS)) ** KEY_LENGTH > 2 ** 56),
]
dyadlib.enforce(INVARIANTS, __name__)

e = html.escape                                                  # a record's own text, left as it was written


@dataclass(frozen=True)
class Edge:
    kind: str
    field: str
    source: tuple[str, str]           # (entity, key) of the record that points
    target: str
    token: str                        # the target's key, as the register's extractor gives it


@dataclass
class Reply:
    status: int = 200
    body: str = ""
    where: str = ""                   # a redirect's address
    scripts: list[str] = field(default_factory=list)


class Missing(Exception):
    """An address no record has."""


TEXTS: dict[Path, tuple[tuple[int, int], str]] = {}


def text_of(p: Path) -> str:
    """A file's text as it is now: read again only when its time or its size has changed."""
    s = p.stat()
    now = (s.st_mtime_ns, s.st_size)
    if p not in TEXTS or TEXTS[p][0] != now:
        TEXTS[p] = (now, p.read_text(errors="replace"))
    return TEXTS[p][1]


def clip(s: str, n: int = 110) -> str:
    s = " ".join(s.split())
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + " …"


def prose(text: str) -> str:
    """Markdown as plain HTML: headings, lists, tables, fenced text, `code` and **bold**. Every character of the source is escaped
    first, and nothing in it becomes a link."""
    def inline(s: str) -> str:
        return "".join(f"<code>{x[1:-1]}</code>" if x[:1] == "`" and len(x) > 2 else re.sub(r"\*\*(\S(?:.*?\S)?)\*\*", r"<b>\1</b>", x) for x in re.split(r"(`[^`]+`)", e(s)))
    out, lines, i = [], text.splitlines(), 0
    special = re.compile(r"\s*(?:#{1,6} |[-*+] |\d+[.)] |\||```|~~~)|\s*$")
    while i < len(lines):
        line = lines[i]
        if m := re.match(r"\s*(```+|~~~+)", line):
            end = next((j for j in range(i + 1, len(lines)) if lines[j].strip().startswith(m[1])), len(lines))
            out.append(f'<pre>{e(chr(10).join(lines[i + 1:end]))}</pre>'); i = end + 1
        elif m := re.match(r"(#{1,6}) (.*)", line):
            n = min(len(m[1]) + 1, 6)
            out.append(f"<h{n}>{inline(m[2])}</h{n}>"); i += 1
        elif line.lstrip().startswith("|"):
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                rows.append(lines[i].strip()); i += 1
            head = len(rows) > 1 and re.fullmatch(r"\|?[\s:|-]+\|?", rows[1]) is not None
            cells = [[inline(c) for c in dyadlib.split_cells(r)] for n, r in enumerate(rows) if not (head and n == 1)]
            out.append('<div class="wide" tabindex="0"><table>' + "".join("<tr>" + "".join(f"<{t}>{c}</{t}>" for c in r) + "</tr>"
                       for n, r in enumerate(cells) for t in ["th" if head and n == 0 else "td"]) + "</table></div>")
        elif not line.strip():
            i += 1
        else:
            item = re.match(r"(\s*)(?:[-*+]|(\d+[.)])) (.*)", line)
            said = [item[3] if item else line.strip()]; i += 1
            while i < len(lines) and not special.match(lines[i]) and not (item and lines[i][:1].strip()) and not re.match(r"[A-Za-z][\w -]{0,30}: ", lines[i]):
                said.append(lines[i].strip()); i += 1
            out.append(f'<p class="li l{min(len(item[1]) // 2, 4)}"><span>{item[2] or "•"}</span> {inline(" ".join(said))}</p>' if item else f"<p>{inline(' '.join(said))}</p>")
    return "".join(out)


class Clone:
    """One reading of a clone, made anew for each request; what a page does not need is not read."""
    def __init__(self, root: Path, own: bool, base: str = "", mark: str = ""):
        self.root, self.own, self.base, self.wrong, self.mark = root, own, base, [], mark      # `mark`: what a form of this page carries, "" where nothing may be written
        self.rows, self.entries = self._rows()
        self.on = dyadlib.slugs_on(root)
        try:
            self.now = page.as_of(root)
        except RuntimeError:                                     # a new system with no commit yet
            self.now = datetime.datetime.now(datetime.timezone.utc)

    def _rows(self) -> tuple[dict, dict]:
        try:
            return page.rows_data(self.root)
        except (ValueError, KeyError):                           # one row file that cannot be read never hides the others
            b, rows = page.board(), {}
            for p in self.files("row").values():
                try:
                    r = dyadlib.parse_row_file(p.read_text(errors="replace")); rows[r.id] = r
                except (ValueError, KeyError) as x:
                    self.wrong.append((p.name, str(x)))
            return rows, {int(n): f for n, f in b.load(self.root) if n.isdigit()}

    # ---- what there is, each kind by its schema
    def files(self, kind: str) -> dict[str, Path]:
        """{key: file} of one kind kept in files of its own, by its schema's path; a link is never followed."""
        if kind not in self._files:
            t = SHIPPED[kind]
            at = self.root if t.store.startswith("preferences-corpus/") else dyadlib.instance(self.root)
            by_row = kind == "row" or kind in NOUNS
            got = sorted((p for p in at.glob(re.sub(r"<[^>]*>", "*", t.store)) if (not by_row or p.stem.isdigit()) and not p.is_symlink() and p.is_file()),
                         key=lambda p: (len(p.stem) if by_row else 0, p.as_posix())) if t.read_only and t.form != JOINED and kind not in GATHERED else []
            self._files[kind] = {f"{p.parent.name}/{p.stem}" if kind == "message" else p.stem: p for p in got}
        return self._files[kind]

    @cached_property
    def _files(self) -> dict:
        return {}

    @cached_property
    def typed(self) -> tuple[dict, dict, list, dict]:
        """(types, records by id, what could not be read, {id: why one is not yet reconciled}), all by the record library."""
        types, records, bad = lib.load(self.root)
        try:
            waiting = lib.pending(self.root).waiting
        except (OSError, RuntimeError, ValueError, KeyError, subprocess.SubprocessError):
            waiting = {}
        return types, records, bad, {Path(k).stem: v for k, v in waiting.items()}

    @property
    def types(self) -> dict:
        """Every schema, the shipped ones and the system's own."""
        return self.typed[0]

    @cached_property
    def views(self) -> dict:
        return lib.views_of(self.typed[1], self.types)[0]

    @cached_property
    def positions(self) -> dict[str, dict[str, dict]]:
        """{"unit", "area" and "home": {unit name: its fields}}, put together by the library's reader."""
        try:
            got = native.positions(self.root)
        except RuntimeError:                                     # no commit yet, so no record's time
            got = ({}, {}, {})
        return {k: {n: native.fitted(SHIPPED[k], f) for n, f in x.items()} for k, x in zip(("unit", "area", "home"), got)}

    @cached_property
    def aliases(self) -> dict[str, str]:
        """{every name a current unit's holder has used: the name it has now}."""
        return {x: n for n, f in self.positions["unit"].items() for x in f.get("names", [n])}

    def position(self, name: str) -> str:
        return next(k for k in UNITS if name in self.positions[k])

    def table(self, kind: str) -> dict[str, dict]:
        """{key: fields} of a kind kept as one table, or gathered by the library."""
        if kind not in self._tables:
            try:
                self._tables[kind] = native.read(self.root, kind)
            except Exception as x:                               # one kind in a form this core does not read never hides the rest
                if kind not in GATHERED:
                    raise
                self.wrong.append((kind, f"{type(x).__name__}: {x}")); self._tables[kind] = {}
        return self._tables[kind]

    @staticmethod
    def tabled(kind: str) -> bool:
        return kind in GATHERED or SHIPPED[kind].form == "table"

    def pointers(self, me: tuple[str, str]) -> dict[tuple[str, str], list[tuple[str, str]]]:
        """{(the kind, the field) that points to a record: the records that do}, by the links the gathered kinds' schemas name. A kind
        that cannot point to one of its kind is not read."""
        out = {}
        for kind in sorted(GATHERED):
            for f in SHIPPED[kind].fields:
                if f.kind in ("link", "list") and f.options and f.options[0] == me[0]:
                    for key, got in self.table(kind).items():
                        v = got.get(f.name, [])
                        if ("#" * (me[0] == "row") + me[1]) in (v if isinstance(v, list) else [v]):
                            out.setdefault((kind, f.label), []).append((kind, key))
        return out

    @cached_property
    def _tables(self) -> dict:
        return {}

    def keys(self, kind: str) -> list[str]:
        """Every record's key of one kind, in the order its files hold them."""
        if kind == "record":
            return list(self.typed[1])
        if kind in UNITS:
            return list(self.positions[kind])
        if kind == "project":
            return [str(i) for i in sorted(dyadlib.project_rows(self.rows) & set(self.rows))]
        if kind not in SHIPPED or not SHIPPED[kind].read_only:
            return [r.id for r in self.typed[1].values() if r.type == kind]
        return [str(i) for i in self.rows] if kind == "row" else list(self.table(kind) if self.tabled(kind) else self.files(kind))

    # ---- what points to what (Rule-20: the register's own extractors)
    @cached_property
    def corpus(self):
        return dyadlib.load_guard("agent", "references").InstanceCorpus(self.root, self.rows)

    @cached_property
    def edges(self) -> list[Edge]:
        refs, out = dyadlib.load_guard("agent", "references"), []
        at = {self.corpus.rel(p): (x, k) for x in OF.values() if x != "record" for k, p in self.files(x).items()}
        for kind, source, name, extract, target, _ in refs.REFERENCES:
            if extract is None or source not in OF:
                continue
            try:
                found = extract(self.corpus)
            except Exception as x:                               # one store in a form this core does not read never hides the rest
                self.wrong.append((kind, f"{type(x).__name__}: {x}")); continue
            for where, token in found:
                path, _, rest = where.partition(" ")
                if source == "typed_record":
                    src = ("record", path.rpartition("/")[2])
                elif path not in at:
                    continue
                else:
                    src = at[path]
                    if SHIPPED[src[0]].form == "table":          # a table's record is its row, which the extractor numbers
                        src = (src[0], m[1] if (m := re.search(r"row (\d+)", rest)) else "")
                out.append(Edge(kind, name, src, "record" if target == "typed_record" else target, token))
        return out

    def there(self, x: Edge) -> bool | None:
        """Whether the target exists, by the register's own resolver; None when the register says it cannot be told here."""
        resolve = next(r[5] for r in dyadlib.load_guard("agent", "references").REFERENCES if r[0] == x.kind)
        if callable(resolve):
            return None if self.corpus.store_empty(x.target) else bool(resolve(self.corpus, x.token))
        if x.target == "row":
            return int(x.token) in self.rows
        if x.target == "record":
            return x.token in self.typed[1] or x.token in self.types
        if x.target == "dmc":
            return any((d / f"{x.token}.jsonld").is_file() for d in (self.root / "dyad" / "dmc", dyadlib.instance(self.root) / "dmc")) or None
        return None

    # ---- names and links
    def url(self, kind: str, key: str = "") -> str:
        """One address for each record: a unit's whatever its kind, a project's its row's, a schema's its own name."""
        if key:
            kind = "unit" if kind in UNITS else "row" if kind == "project" else kind
            if kind == "record" and (key in self.types or key in self.views):
                kind = "schema"
        return f"{self.base}/{kind}" + (f"/{quote(key, safe='/')}" if key else "")

    def label(self, i: int) -> str:
        return dyadlib.row_label(i, self.rows, self.on)

    def named(self, kind: str, key: str) -> tuple[str, str]:
        """(a record's name, a few words on it), as text."""
        if kind in ("row", "project"):
            r = self.rows[int(key)]
            return f"{self.label(r.id)} {r.title}", r.state
        if kind in NOUNS:
            i = int(key)
            return f"{NOUNS[kind]} of {self.label(i) if i in self.rows else '#' + key}", self.rows[i].title if i in self.rows else "no such row"
        if kind == "record":
            r = self.typed[1][key]
            return lib.text_of(r.fields.get("title", key)), f"{key} · {self.types[r.type].title} · {lib.text_of(r.fields.get('status', ''))}"
        if kind in UNITS:
            f = self.positions["unit"][self.aliases[key]]
            return str(f.get("label", key)), " · ".join(x for x in (self.position(self.aliases[key]), f.get("status", ""), f.get("purpose", "")) if x)
        if kind == "message":
            unit, _, name = key.partition("/")
            return name, f"to {unit}"
        if kind in GATHERED:
            f = self.table(kind)[key]
            if kind == "function":
                return key, " · ".join(x for x in (clip(f.get("what", "").split("\n")[0]), "helps others of its check" if f.get("helper") else "") if x)
            about = next((clip(lib.text_of(f[k]), 110) for k in ("title", "name", "definition", "value", "theme", "action", "cmd", "class", "source") if f.get(k) and f[k] != key), "")
            return (f"{f.get('date', '')} {about}".strip() if key.isdigit() else key), " · ".join(str(x) for x in ("" if key.isdigit() else about, f.get("state", ""), f"{f.get('from', '')} {f.get('version', '')}".strip()) if x)
        if kind in SHIPPED and SHIPPED[kind].form == "table":
            cells = [clip(lib.text_of(v), 80) for v in self.table(kind)[key].values()]
            return " · ".join(cells[:2] if kind != "charter" else cells[:1]) or key, " · ".join(cells[2:4] if kind != "charter" else cells[1:3])
        return key, ""

    def to(self, kind: str, key: str, words: str = "") -> str:
        """A link to one record, or its words alone where there is none."""
        there = self.has(kind, key)
        name = e(words or (self.named(kind, key)[0] if there else key))
        return f'<a href="{e(self.url(kind, key))}">{name}</a>' if there else name

    def has(self, kind: str, key: str) -> bool:
        if kind in ("row", "project"):
            return key.isdigit() and int(key) in self.rows
        if kind == "record":
            return key in self.typed[1]
        if kind in UNITS:
            return key in self.aliases
        if kind not in SHIPPED or not SHIPPED[kind].read_only:
            return False
        return key in (self.table(kind) if self.tabled(kind) else self.files(kind))

    def wired(self, text: str) -> str:
        """A surface's HTML with its links made addresses: a row, a record or a unit opens its own page, a target drawn here stays a
        link down the page, and one that is nowhere becomes its words. Each row's and record's drawer gains a link to it whole."""
        ids = set(re.findall(r' id="([^"]+)"', text))

        def one(m: re.Match) -> str:
            kind, _, key = html.unescape(m[1]).partition("-")
            if kind in ("row", "record"):
                return f'<a class="x" href="{e(self.url(kind, key))}">{m[2]}</a>' if self.has(kind, key) else m[2]
            if kind == "edit":
                return self.edit_link(key, words=m[2]) or m[2]
            return m[0] if m[1] in ids else f'<a class="x" href="{e(self.url("unit", key))}">{m[2]}</a>' if kind == "unit" else m[2]
        text = re.sub(r'<a class="x" href="#([^"]*)">(.*?)</a>', one, text)
        text = re.sub(r'<details class="d unit[^>]*><summary><b>(?:<i id="unit-([^"]+)"></i>)+.*?<div class="in">',
                      lambda m: f'{m[0]}<p class="kin"><a href="{e(self.url("unit", html.unescape(m[1])))}">Whole, with where each part comes from</a></p>', text, flags=re.S)
        text = re.sub(r'(<details class="d r(\d+)"[^>]*><summary><b>)(.*?)(</b>.*?</dl>)', lambda m: f"{m[1]}{self.whole('row', m[2], m[3])}{m[4]}{self.kin(int(m[2]))}", text, flags=re.S)
        return re.sub(r'(<details class="d t-([a-z0-9-]+)(?: v-([a-z0-9-]+))?"[^>]*><summary><b>)(.*?)(</b>.*?<div class="in">)',
                      lambda m: f"{m[1]}{self.whole('record', m[2], m[4])}{m[5]}" + (f'<p class="kin">{x}</p>' if (x := self.edit_link(m[2], m[3] or "")) else ""), text, flags=re.S)

    def edit_link(self, key: str, view: str = "", words: str = "Edit") -> str:
        """A link to a record's form, in words that are HTML already; "" where this page may not write it."""
        r = self.typed[1].get(key)
        if not self.mark or r is None or r.fields.get("status") == lib.ARCHIVED:
            return ""
        return f'<a href="{e(f"{self.base}/edit/{quote(key)}" + (f"?view={quote(view)}" if view in self.views else ""))}">{words}</a>'

    def whole(self, entity: str, key: str, words: str) -> str:
        return f'<a href="{e(self.url(entity, key))}">{words}</a>' if self.has(entity, key) else words

    def kin(self, i: int) -> str:
        """Links to the files that belong to row `i`."""
        got = [self.to(k, str(i), word) for k, word in NOUNS.items() if str(i) in self.files(k)]
        return f'<p class="kin">{" · ".join(got)}</p>' if got else ""

    # ---- lists
    def item(self, entity: str, key: str, more: str = "", first: str = "") -> str:
        name, hint = self.named(entity, key)
        return f'<li>{self.to(entity, key, name)} <small>{" · ".join(x for x in (first, e(hint), more) if x)}</small></li>'

    def area_of(self, i: int) -> str:
        """The area of the unit that holds row `i`, in its plain word; "" for a row with no board entry."""
        b, seats = page.board(), dyadlib.load_guard("agent", "seats")
        for o in b.owners(self.entries.get(i, {})):
            if got := seats.presence().parse_seat(o, seats.rules(root=self.root)[0]):
                return seats.label(got["function"], "", self.nouns)
        return ""

    @cached_property
    def nouns(self) -> dict:
        return dyadlib.load_guard("agent", "seats").domains(root=self.root)

    def found(self, q: dict[str, str]) -> list[str]:
        """The rows and records that fit every filter, as list items: what waits on the operator first, then what is not finished,
        each newest first. The words of `q` are looked for in the number, the title, the plan, the operator's words and a record's fields."""
        words, out = q["q"].casefold().split(), []
        want = lambda state, you, done: q["state"] in ("", state) or q["state"] == "you" and you or q["state"] == ("finished" if done else "unfinished")

        def seen(texts: list[tuple[str, str]]) -> str | None:
            """Where the first word was found, "" for a name; None when a word is nowhere."""
            low = [(n, t, t.casefold()) for n, t in texts]
            if not all(any(w in t for _, _, t in low) for w in words):
                return None
            n, t, c = next((x for x in low if words and words[0] in x[2]), ("", "", ""))
            if not n:
                return ""
            k = c.index(words[0])
            return f"{e(n)}: … {e(' '.join(t[max(0, k - SNIPPET):k + SNIPPET].split()))} …"
        if q["type"] in ("", "row"):
            for i, r in self.rows.items():
                done, lane = r.state in dyadlib.TERMINAL_STATES, page.lane(r.state, self.entries.get(i, {}))
                you, pid = lane == "you" and not done, dyadlib.project_of(r)
                if not want(r.state, you, done) or q["project"] and q["project"] not in (f"#{pid}", f"#{i}") or q["area"] and self.area_of(i) != q["area"]:
                    continue
                own = [(NOUNS[x], text_of(self.files(x)[str(i)])) for x in ("plan", "provenance") if words and str(i) in self.files(x)]
                where = seen([("", f"#{i} {self.label(i)} {r.title}"), *own, ("Board entry", " ".join(self.entries.get(i, {}).values()))])
                if where is not None:
                    exact = q["q"].strip().lstrip("#") == str(i)
                    tell = "" if done else "waits " + page.LANE_SAYS[lane] if lane in ("you", "unit", "outside") else ""
                    of = f"in {self.to('row', str(pid), self.label(pid))}" if pid in self.rows else ""
                    out.append(((not exact, not you, done, -i), self.item("row", str(i), " · ".join(x for x in (tell, of, where) if x))))
        if q["type"] != "row":
            types, records, _, _ = self.typed
            for n, r in enumerate(sorted(records.values(), key=lambda r: str(r.fields.get("updated", "")), reverse=True)):
                if r.type in lib.SCHEMAS:                        # found with the shipped ones, below
                    continue
                f = {k: lib.text_of(v) for k, v in r.fields.items()}
                done = f.get("status") == lib.ARCHIVED
                if q["type"] and r.type != q["type"] or not want(f.get("status", ""), False, done) or q["area"] and f.get("area") != q["area"] \
                        or q["project"] and q["project"] != f.get("project", ""):
                    continue
                where = seen([("", f"{r.id} {f.get('title', '')}"), ("Fields", " · ".join(f.values())), *r.documents.items()])
                if where is not None:
                    out.append(((q["q"].strip() != r.id, True, done, n), self.item("record", r.id, " · ".join(x for x in (e(f.get("area", "")), where) if x))))
        if words and q["type"] in ("", "schema") and not (q["state"] or q["area"] or q["project"]):
            for n, t in enumerate([*self.types.values(), *self.views.values()]):
                labels = " · ".join(f.label for f in t.fields) if isinstance(t, lib.Type) else ""
                if (where := seen([("", f"{t.name} {t.title}"), ("Fields", labels)])) is not None:
                    out.append(((True, True, True, n), f'<li><a href="{e(self.url("schema", t.name))}">{e(t.title)}</a> <small>{" · ".join(x for x in ("schema" if labels else "view", where) if x)}</small></li>'))
        return [x for _, x in sorted(out, key=lambda x: x[0])]

    # ---- one record
    def whole_text(self, kind: str, key: str) -> str:
        """The record as HTML by its schema's form; the file's own text where it is not in the form this core reads."""
        t, p = SHIPPED[kind], self.files(kind).get(key)
        try:
            if kind == "provenance":
                got = dyadlib.load_guard("agent", "provenance").parse(text_of(p))
                return "".join(f'<h3>{e(x["n"])} · {e(x["kind"])} · {e(x["date"])} <small>{e(x["note"])}</small></h3><blockquote>{e(x["text"])}</blockquote>' for x in got) or prose(text_of(p))
            if kind == "ruling":
                return "".join(f'<h3>{e(str(x.get("record", "")))} <small>{e(str(x.get("case", "")))}</small></h3>{self.fields(t, native.fitted(t, x))}' for x in dyadlib.load_guard("agent", "decision_log").parse(text_of(p)))
            if self.tabled(kind):
                return self.fields(t, self.table(kind)[key])
            if t.form == "key-value":
                got = page.board().parse(text_of(p))[0]
                return self.fields(t, native.fitted(t, got | ({"row": key} if kind in NOUNS else {})))
        except Exception as x:                                   # an older or broken form is still readable as it is
            return f'<p class="failed">Shown as it is written: {e(type(x).__name__)}.</p><pre>{e(text_of(p)) if p else ""}</pre>'
        return prose(text_of(p))

    def fields(self, t, got: dict, told: dict[str, str] | None = None) -> str:
        """A record's fields in its schema's order and words, each link a link. `told`: (field: where it comes from), which shows
        the empty fields too."""
        out = ""
        for f in t.fields:
            if f.name in got or told is not None:
                out += f"<dt>{e(f.label)}</dt><dd>{self.value(f, got[f.name]) if f.name in got else page.MISSING}{f' <small class=from>from {told[f.name]}</small>' if told and told.get(f.name) else ''}</dd>"
        return f"<dl>{out}</dl>" if out else '<p class="lead">It holds nothing.</p>'

    def value(self, f, v) -> str:
        """One field's value as HTML, by the kind its schema gives it."""
        to = f.options[0] if f.options and f.kind in ("link", "list") else ""
        if to or f.kind == "link" or f.name in ("project", "refs"):
            links = [self.link(to, str(x)) for x in (v if isinstance(v, list) else [v])]
            return f'<ul class="list">{"".join(f"<li>{x}</li>" for x in links)}</ul>' if len(links) > 1 else "".join(links)
        if isinstance(v, dict):
            return page.facts([(k, self.value(lib.Field(k, "note"), x)) for k, x in v.items()])
        if f.kind == "note":
            return prose(lib.text_of(v))
        return re.sub(r"(?<![\w/-])[a-z]+(?:-[a-z0-9]+)*-[0-9a-f]{8}(?![\w-])", lambda m: f'<a href="{e(self.url("unit", m[0]))}">{m[0]}</a>' if m[0] in self.files("presence") else m[0], e(lib.text_of(v)))

    def link(self, to: str, x: str) -> str:
        """What a link names: `#<n>` a row, a schema or a record by its id, or a record of the kind `to`."""
        if x.startswith("#"):
            return self.to("row", x[1:]) if self.has("row", x[1:]) else f'{e(x)} <span class="gone">missing</span>'
        kind = to if to and to in SHIPPED and SHIPPED[to].read_only else "record"
        if kind == "record" and x in self.types:
            return f'<a href="{e(self.url("schema", x))}">{e(self.types[x].title)}</a>'
        return self.to(kind, x) if self.has(kind, x) else e(x) if kind == "charter" else f'{e(x)} <span class="gone">missing</span>'

    def relations(self, entity: str, key: str, shown: tuple[str, ...] = ()) -> str:
        """What a record points to and what points to it, by kind; a target that is not there is marked. `shown`: the kinds the page
        has already shown."""
        me, forward, back = (entity, key), {}, {}
        goal = lambda x: (GOALS[x.target][0], GOALS[x.target][1] + x.token) if x.target in GOALS else (x.target, x.token)
        for x in self.edges:
            if x.source == me:
                forward.setdefault(x.kind, {})[x.token] = x
            elif goal(x) == me:
                back.setdefault(x.kind, {})[x.source] = x
        if entity == "row":                                      # its own files and messages have their places above
            back = {k: v for k, v in back.items() if next(iter(v))[0] not in NOUNS}

        def target(x: Edge) -> str:
            gone = ' <span class="gone">missing</span>' if self.there(x) is False else ""
            if x.target in GOALS and self.has(*goal(x)):
                return self.item(*goal(x))
            if x.target in ("row", "record"):
                if x.target == "record" and x.token in self.types:
                    return f"<li>{self.link('', x.token)}</li>"
                return self.item(x.target, x.token) if self.has(x.target, x.token) else f"<li>{'#' * (x.target == 'row')}{e(x.token)}{gone}</li>"
            return f"<li>{e({'rule': 'Rule-', 'pr': '#'}.get(x.target, '') + x.token)}{gone}</li>"

        def group(words: str, items: list[str], more: str = "") -> str:
            return f'<h3>{e(words)} <small>{len(items)}</small></h3><ul class="list">{"".join(items[:MANY])}</ul>{more}'
        plain = lambda k: next((r[2].strip("<>"), self.types[OF[r[1]]].title if OF[r[1]] in self.types else "Records") for r in dyadlib.load_guard("agent", "references").REFERENCES if r[0] == k)
        ahead = [group(WORDS.get(k, plain(k))[0], [target(x) for x in v.values()]) for k, v in forward.items()]
        behind = []
        for k, v in back.items():
            if k == "message.row->row":
                behind.append(f'<h3>Messages <small>{len(v)}</small></h3><p><a href="{e(self.url("message"))}?row={e(key)}">Show the messages about this row</a></p>')
            else:
                behind.append(group(WORDS.get(k, plain(k))[1], [self.item(*s) for s in sorted(v, key=lambda s: (len(s[1]), s[1]), reverse=True)]))
        for (kind, field), items in self.pointers(me).items():
            if kind in shown:
                continue
            behind.append(group(f"{SHIPPED[kind].title}: {field.lower()}", [self.item(*s) for s in dict.fromkeys(items)]))
        if entity in GATHERED:                                   # its own links stand in its fields
            ahead = ['<p class="lead">The links among its fields, above.</p>']
        return (f'<section class="rel"><h2>Points to</h2>{"".join(ahead) or "<p class=lead>Nothing recorded.</p>"}</section>'
                f'<section class="rel"><h2>Pointed to by</h2>{"".join(behind) or "<p class=lead>Nothing recorded.</p>"}</section>')


def listing_of(f: dict) -> str:
    """A function's code as text, whole, by the lines of its file."""
    return f'<pre class="code" tabindex="0">{e(f["code"])}</pre>'


def head(crumbs: list[str], title: str, hint: str = "") -> str:
    return f'<p class="crumbs">{" › ".join(crumbs)}</p><h2 class="name">{title}</h2>' + (f'<p class="lead">{hint}</p>' if hint else "")


class Site:
    """The pages of one clone: an address in, a page out. It holds no record between two requests."""
    def __init__(self, root: Path, own: bool = True):
        self.root, self.own = root, own

    def answer(self, target: str, mark: str = "", sent: dict[str, str] | None = None) -> Reply:
        """`mark`: what a form of this page carries, given only to who brought the key. `sent`: a form's fields, for a POST that brought the mark."""
        at = urlsplit(target)
        steps = [unquote(x) for x in at.path.split("/") if x]
        got = {k: v[0].strip() for k, v in parse_qs(at.query, max_num_fields=20).items()}
        base = "/default" if steps[:1] == ["default"] else ""
        c: Clone | None = None
        try:
            c = Clone(self.root, self.own and not base, base, mark if self.own else "")
            c.look, c.at = mark, target if sent is None else ""
            steps = steps[1:] if base else steps
            return self.route(c, steps, got) if sent is None else self.write(c, steps, sent)
        except Missing:
            return self.shell(c, "Not here", "", head([f'<a href="{base}/">Work</a>'], "Nothing has this address", "A record may have moved, or this clone may be older than the link."), status=404)
        except Exception as x:
            say = f'<p class="failed"><b>This page could not be made.</b> {e(type(x).__name__)}: {e(str(x))}</p>'
            return self.shell(c, "Not readable", "", say, status=500)

    def route(self, c: Clone, steps: list[str], got: dict[str, str]) -> Reply:
        if not steps:
            return self.work(c, got)
        if steps == ["stores"]:
            return self.stores(c)
        if steps[0] in ("edit", "new") and len(steps) < 3 or steps == ["send"]:
            if not c.mark:
                return self.shell(c, "Not open to edits", "", head([f'<a href="{c.base}/">Work</a>'], "This page is read only", "It reads another system's clone. Start the Navigator in that clone to edit there." if not self.own
                                                                   else "To edit, open the whole address the computer printed when it was started. Its key is new at each start."), status=403)
            return self.sending(c) if steps == ["send"] else self.making(c, steps[1:]) if steps[0] == "new" else self.editing(c, steps[1:], got.get("view", ""))
        if steps[0] == "tab" and len(steps) == 2:
            return self.tab(c, steps[1])
        if steps[0] in UNITS and len(steps) == 2:
            if c.has("unit", steps[1]):
                name = c.aliases[steps[1]]
                return self.unit(c, name) if steps == ["unit", name] else Reply(303, where=c.url("unit", name))
            if c.has("presence", steps[1]):                      # an earlier holder: its presence file is all there is
                return Reply(303, where=c.url("presence", steps[1]))
            raise Missing
        if steps[0] == "project" and len(steps) == 2:
            return Reply(303, where=c.url("row", steps[1]))
        if steps[0] == "schema" and len(steps) < 3:
            return self.schemas(c) if len(steps) == 1 else self.schema(c, steps[1], got.get("done", ""))
        if steps[0] == "record" and len(steps) == 2 and steps[1] not in c.types and c.has("record", steps[1]) or steps[0] in SHIPPED and SHIPPED[steps[0]].read_only:
            return self.listing(c, steps[0], got) if len(steps) == 1 else self.record(c, steps[0], "/".join(steps[1:]), got.get("done", ""))
        raise Missing

    # ---- the pages
    def work(self, c: Clone, got: dict[str, str]) -> Reply:
        q = {k: got.get(k, "")[:200] for k in FILTERS}
        types, records, _, late = c.typed
        states = list(dict.fromkeys([r.state for r in c.rows.values()] + [str(r.fields.get("status", "")) for r in records.values()]))
        areas = {c.area_of(i) for i in c.entries if i in c.rows} | {str(r.fields.get("area", "")) for r in records.values()}
        heads = sorted(dyadlib.project_rows(c.rows) & set(c.rows), reverse=True)

        def pick(name: str, words: str, options) -> str:
            return (f'<label>{words} <select name="{name}"><option value="">any</option>'
                    + "".join(f'<option value="{e(v)}"{" selected" if q[name] == v else ""}>{e(w)}</option>' for v, w in options if v) + "</select></label>")
        form = (f'<form id="find" action="{c.base}/" method="get" role="search"><label class="q">Search <input type="search" name="q" value="{e(q["q"])}" autocomplete="off" '
                f'placeholder="a number, a word of a title, a plan or your words"></label>'
                + pick("state", "State", [*STATES, *((s, s) for s in sorted(states))]) + pick("area", "Area", ((a, a) for a in sorted(areas)))
                + pick("type", "Type", [("row", "row of work"), *((t.name, t.title) for t in types.values() if not t.read_only and t.name not in lib.SCHEMAS), ("schema", "schema")])
                + pick("project", "Project", ((f"#{i}", f"{c.label(i)} {clip(c.rows[i].title, 50)}") for i in heads)) + '<button>Show</button></form>')
        if any(q.values()):
            items = c.found(q)
            shown = items if "all" in got else items[:MANY]
            more = f'<p><a href="?{e(urlencode({**{k: v for k, v in q.items() if v}, "all": "1"}))}">Show all {len(items)}</a></p>' if len(shown) < len(items) else ""
            body = f'<p class="lead">{len(items)} found. <a href="{c.base}/">Clear</a></p><ul class="list">{"".join(shown)}</ul>{more}'
        else:
            lanes = [page.lane(r.state, c.entries.get(i, {})) for i, r in c.rows.items() if r.state not in dyadlib.TERMINAL_STATES]
            live = sum(r.fields.get("status") != lib.ARCHIVED and r.type not in lib.SCHEMAS for r in records.values())
            chips = [(f"{lanes.count('you')} waiting on you", "?state=you"), (f"{len(c.rows) - len(lanes)} finished", "?state=finished&type=row")] + [(f"{live} records", "tab/records")] * bool(live)
            row_view = next((s for s in page.surfaces(c.root, c.own) if s.key == "rows"), None)
            tree = c.wired(page.draw(row_view, c.root, c.now)[0]) if row_view and c.rows else '<p class="lead">No row of work yet. The first prompt to the agent opens one.</p>'
            body = ('<p class="chips">' + "".join(f'<a href="{c.base}/{e(x)}">{e(w)}</a>' for w, x in chips) + "</p>"
                    + "".join(f'<p class="failed">Not read: {e(n)}: {e(w)}</p>' for n, w in c.wrong) + tree)
            return self.shell(c, "Work", "", form + f'<div id="found" aria-live="polite">{body}</div>', own=row_view)
        return self.shell(c, "Work", "", form + f'<div id="found" aria-live="polite">{body}</div>')

    def tab(self, c: Clone, key: str) -> Reply:
        s = next((s for s in page.surfaces(c.root, c.own) if s.key == key), None)
        if s is None:
            raise Missing
        top = f'<p class="chips"><a href="{c.base}/new">New record</a></p>' if key == "records" and c.mark else ""
        top += f'<p class="asof">This is your own copy, and {e(x)}.</p>' if s.own and (x := customize.notices(c.root).get(f"{dyadlib.instance_rel(c.root)}/surfaces/{key}.py")) else ""
        return self.shell(c, s.title, key, top + (c.wired(page.draw(s, c.root, c.now)[0]) or '<p class="lead">Nothing to show here yet.</p>'), own=s)

    def stores(self, c: Clone) -> Reply:
        mine = [t for t in c.types.values() if not t.read_only and t.name not in lib.SCHEMAS]
        body = ""
        for words, types in (("The system's own records", [t for t in c.types.values() if t.read_only]), ("Your types", mine)):
            got = [(t, n) for t in types if (n := len(c.keys(t.name)))]
            body += f'<h3>{words}</h3><ul class="list">' + ("".join(f'<li><a href="{e(c.url(t.name) if t.read_only else f"{c.base}/?type={t.name}")}">{e(t.title)}</a> <small>{n} · <a href="{e(c.url("schema", t.name))}">its schema</a></small></li>' for t, n in got)
                                                                    or "<li>none yet</li>") + "</ul>"
        return self.shell(c, "All records", "stores", f'<h2 class="name">All records</h2><p class="lead">What this clone holds; a kind it does not have is left out. <a href="{e(c.url("schema"))}">Every schema</a></p>{body}')

    def schemas(self, c: Clone) -> Reply:
        """Every schema, a record like any other: the system's own first, then the shipped ones."""
        line = lambda x, hint: f'<li><a href="{e(c.url("schema", x.name))}">{e(x.title)}</a> <small>{e(hint)}</small></li>'
        fields = lambda t: clip(", ".join(f.label for f in t.own), 200)
        group = lambda words, items: f'<h3>{words} <small>{len(items)}</small></h3><ul class="list">{"".join(items) or "<li>none yet</li>"}</ul>'
        body = (group("Your types", [line(t, fields(t)) for t in c.types.values() if not t.home]) + group("Your views", [line(v, ", ".join(v.types)) for v in c.views.values()])
                + group("The system's own records", [line(t, fields(t)) for t in c.types.values() if t.home and t.read_only]) + group("Schemas themselves", [line(c.types[n], fields(c.types[n])) for n in lib.SCHEMAS]))
        return self.shell(c, "Schemas", "stores", head([f'<a href="{c.base}/stores">All records</a>'], "Schemas", "What each kind of record holds, where it is kept and what it links to. The shipped ones are the same in every dyad system; a type or a view of your own is a file.") + body)

    def schema(self, c: Clone, name: str, done: str = "") -> Reply:
        """One schema as a record: its parts, and links to its records, its views, and the schemas it points to and is pointed to by."""
        crumbs, part = [f'<a href="{c.base}/stores">All records</a>', f'<a href="{e(c.url("schema"))}">Schemas</a>'], lambda words, items: f'<h3>{words} <small>{len(items)}</small></h3><ul class="list">{"".join(f"<li>{x}</li>" for x in items)}</ul>' if items else ""
        to = lambda x: f'<a href="{e(c.url("schema", x))}">{e((c.types.get(x) or c.views[x]).title)}</a>' if x in c.types or x in c.views else e(x)
        rec = c.typed[1].get(name)
        own = self.done(c, done) + (f'<p class="kin">{c.edit_link(name)}</p>' if c.edit_link(name) else "") + self.own_fields(c, rec) if rec else ""
        if name in c.views:
            v = c.views[name]
            body = part("The types it covers", [to(t) for t in v.types]) + f'<p><a href="{e(c.url("tab", "records"))}#records-view-{e(name)}">See its records</a></p>'
            return self.shell(c, v.title, "stores", head(crumbs, e(v.title), f"View · {to(lib.SCHEMAS[1])}") + own + body)
        if name not in c.types:
            raise Missing
        t, n = c.types[name], len(c.keys(name))
        over, told = c.types.get(t.extends), t.stored.get("from", {})
        where = c.url(name) if t.read_only else f"{c.base}/?type={name}" if name not in lib.SCHEMAS else c.url("schema")
        flags = lambda f: " · ".join(x for x in (e(f.kind), f"to {to(f.options[0])}" if f.kind != "choice" and f.options else e(", ".join(f.options)), "required" if f.required else "", "open to edits" if f.edit else "", f"from {e(told[f.name])}" if f.name in told else "") if x)
        mine = [f for f in t.own if over is None or f.name not in {x.name for x in over.own}]
        body = page.facts([("its records", f'<a href="{e(where)}">{n}</a>' if n else "none here"), ("kept in", f"<code>{e(t.store)}</code>"), ("form", e(t.form)), ("changed by", e(t.stored.get("change", "you, in any editor of the repository, or the agent by `dyad record`"))),
                           ("adds to", to(t.extends) if over else "nothing"), ("added to by", ", ".join(to(x.name) for x in c.types.values() if x.extends == name) or "nothing")])
        body += own + part("Its fields", [f"{e(f.label)} <small>{flags(f)}</small>" for f in mine]) + (part(f"From {to(t.extends)}", [f"{e(f.label)} <small>{flags(f)}</small>" for f in over.own]) if over else "")
        body += "" if t.read_only else f"<p>Every typed record also has: {e(', '.join(f.label for f in lib.CORE))}.</p>"
        body += part("Statuses", [f"{e(a)} <small>to {e(', '.join(b) or 'nothing')}{e('; needs ' + ', '.join(t.needs[a])) if a in t.needs else ''}</small>" for a, b in t.moves.items()])
        body += part("Its views", [to(v.name) for v in c.views.values() if name in v.types])
        back = [f"{to(x.name)} <small>by {e(next(f.label for f in x.fields if f.name == k))}</small>" for x in c.types.values() for k, target in x.links if target == name and not (x.extends and k in {f.name for f in c.types[x.extends].fields})]
        ahead = [f"{to(target) if target else 'any record or row'} <small>by {e(next(f.label for f in t.fields if f.name == k))}</small>" for k, target in t.links]
        none = '<p class="lead">Nothing.</p>'
        body += f'<section class="rel"><h2>Points to</h2>{part("Kinds", ahead) or none}</section><section class="rel"><h2>Pointed to by</h2>{part("Kinds", back) or none}</section>'
        ships = f"Shipped by {t.home}; the same in every system that has it." if t.home else "This system's own."
        return self.shell(c, f"Schema: {t.title}", "stores", head(crumbs, e(t.title), f"Record type · {e(t.status)} · {to(lib.SCHEMAS[0])}") + body + f'<p class="asof">{e(ships)}</p>')

    def done(self, c: Clone, how: str) -> str:
        """One line after a save, by a word of this list alone."""
        say = {"saved": "Saved in this clone.", "new": "Made, and saved in this clone.", "same": "Nothing was changed, so nothing was saved."}.get(how, "")
        return f'<p class="done">{say}{f" <a href={chr(34)}{c.base}/send{chr(34)}>Send it</a> when you are ready." if how in ("saved", "new") and c.mark else ""}</p>' if say else ""

    def own_fields(self, c: Clone, rec) -> str:
        """What a system's own schema has as a record: who changed it, when and why, and what it is linked to."""
        late = c.typed[3].get(rec.id)
        core = tuple(f for f in lib.CORE if f.name not in ("id", "type", "title"))
        rest = tuple(f for f in c.types[rec.type].own if rec.type == lib.SCHEMAS[1] and f.name != "types")
        return c.wired(project_records.record_facts(c.types[rec.type], rec, late, (*rest, *core)))

    def unit(self, c: Clone, name: str) -> Reply:
        """The home, an area or a unit as one page: its schema's fields, each with where it is read from."""
        kind = c.position(name)
        t, got = SHIPPED[kind], c.positions[kind][name]
        mail = f'<a href="{e(c.url("message"))}?unit={e(quote(name))}">its inbox</a>'
        linked = lambda x: (e(x).replace("its presence file", c.to("presence", name, "its presence file")).replace(e("its charter's row"), c.to("charter", got.get("charter", ""), "its charter's row")).replace("its inbox", mail))
        told = {k: linked(v) for x in (SHIPPED[t.extends] if t.extends else t, t) for k, v in x.stored.get("from", {}).items()}
        above = got.get("tracked-by", "")
        home = next(iter(c.positions["home"]), "")
        crumbs = [f'<a href="{e(c.url("tab", "units"))}">Units</a>'] + [c.to("unit", x) for x in dict.fromkeys([above or home]) if x and x != name]
        return self.shell(c, c.named("unit", name)[0], "units", head(crumbs, e(c.named("unit", name)[0]), f'{e(t.title)} · <a href="{e(c.url("schema", kind))}">its schema</a> · changed by {e(t.stored["change"])}') + c.fields(t, got, told))

    def listing(self, c: Clone, kind: str, got: dict[str, str]) -> Reply:
        t, keys, said = SHIPPED[kind], c.keys(kind), ""
        if kind == "message":
            if got.get("row"):
                mine = {x.source[1] for x in c.edges if x.kind == "message.row->row" and x.token == got["row"]}
                keys, said = [k for k in keys if k in mine], f"About {c.to('row', got['row'])}. "
            if got.get("unit"):
                mine = {n for n, now in c.aliases.items() if now == c.aliases.get(got["unit"])} or {got["unit"]}
                keys, said = [k for k in keys if k.partition("/")[0] in mine], f"To {c.to('unit', got['unit'])}. "
            keys = sorted(keys, key=lambda k: k.partition("/")[2])
        if kind in ("row", "project", *NOUNS):
            keys = sorted(keys, key=int)
        if kind not in ("charter", *UNITS, *(GATHERED - LOGS)):
            keys = keys[::-1]                                    # the newest first: numbers, stamps and logs all grow
        shown = keys if "all" in got else keys[:MANY]

        def item(k: str) -> str:
            if kind != "message":
                return c.item(kind, k)
            f = page.board().parse(text_of(c.files(kind)[k]))[0]
            return f'<li>{c.to(kind, k, f"{f.get("sent", k)[:16].replace("T", " ")} {f.get("from", "")}")} <small>{e(f.get("kind", ""))} to {e(f.get("to", ""))} · #{e(f.get("row", ""))} · {e(clip(f.get("body", "")))}</small></li>'
        more = f'<p><a href="?{e(urlencode({**got, "all": "1"}))}">Show all {len(keys)}</a></p>' if len(shown) < len(keys) else ""
        return self.shell(c, t.title, "stores", head([f'<a href="{c.base}/stores">All records</a>'], e(t.title), f'{said}{len(keys)} here. Changed by {e(t.stored["change"])}. <a href="{e(c.url("schema", kind))}">Its schema</a>') + (self.missing(c) if kind in ("rule", "guard") and keys else "") + f'<ul class="list">{"".join(map(item, shown))}</ul>{more}')

    def record(self, c: Clone, kind: str, key: str, done: str = "") -> Reply:
        if not c.has(kind, key):
            raise Missing
        (name, hint), body = c.named(kind, key), ""
        crumbs, t = [f'<a href="{c.base}/">Work</a>'], SHIPPED.get(kind)
        if kind in NOUNS and c.has("row", key):
            crumbs.append(c.to("row", key, c.label(int(key))))
        elif kind not in ("row", *NOUNS):
            crumbs = [f'<a href="{c.base}/stores">All records</a>'] + ([f'<a href="{e(c.url(kind))}">{e(t.title)}</a>'] if t else [])
        if kind == "presence" and c.has("unit", key):
            crumbs.append(c.to("unit", key))
        if kind == "row":
            r, f = c.rows[int(key)], c.entries.get(int(key), {})
            if (pid := dyadlib.project_of(r)) in c.rows:
                crumbs.append(c.to("row", str(pid), c.label(pid)))
            name, hint = f"{c.label(r.id)} {r.title}", ""
            body = c.wired(page.row_facts(r.id, c.rows, f, c.on, c.now)[0])
            if r.disposed:
                body += "<h3>What was answered</h3><ul class=list>" + "".join(f"<li>{e(x.strip())}</li>" for x in r.disposed.split(";") if x.strip()) + "</ul>"
            for x, word in NOUNS.items():
                if key in c.files(x):
                    inner = c.whole_text(x, key)
                    n = {"provenance": ("entries", "<blockquote>"), "ruling": ("rulings", "<h3>")}.get(x)
                    tell = f"{inner.count(n[1])} {n[0]}" if n else f"{len(text_of(c.files(x)[key]).splitlines())} lines"
                    body += page.drawer(c.to(x, key, word), tell, f'<div class="text">{inner}</div>', x == "provenance" and r.state not in dyadlib.TERMINAL_STATES)
        elif kind == "record":
            r = c.typed[1][key]
            t = c.types[r.type]
            crumbs.append(f'<a href="{e(c.url("schema", t.name))}">{e(t.title)}</a>')
            by = [c.edit_link(key), *(c.edit_link(key, v.name, f"Edit by {e(v.title)}") for v in c.views.values() if r.type in v.types)]
            body = self.done(c, done) + (f'<p class="kin">{" · ".join(filter(None, by))}</p>' if any(by) else "") + c.wired(project_records.record_facts(t, r, c.typed[3].get(key))) + "".join(f'<h3>{e(n)}</h3><div class="text">{prose(x)}</div>' for n, x in r.documents.items())
        elif kind == "rule":
            body = self.beside_code(c, key)
        elif kind == "function":
            body = self.came_from(c, key)
        else:
            body = f'<div class="text">{c.whole_text(kind, key)}</div>'
        p = lib.path_of(self.root, c.typed[1][key]) if kind == "record" else c.files(kind).get(key) or next(iter(c.files(kind).values()), None)
        foot = f'<p class="asof">{f"{e(c.corpus.rel(p))}. " if p else f"Kept in {e(t.store)}. " if kind in GATHERED else ""}Changed by {e(t.stored.get("change", "you, in any editor of the repository, or the agent by `dyad record`"))}. <a href="{e(c.url("schema", t.name))}">Its schema</a></p>'
        return self.shell(c, clip(name, 60), "stores" if kind not in ("row", *NOUNS) else "", head(crumbs, e(name), e(hint)) + body + c.relations(kind, key, ("guard", "function") if kind == "rule" else ()) + foot)

    # ---- a Rule and the code that names it, a function and where it came from
    def missing(self, c: Clone, key: str = "") -> str:
        """What no link joins, first: the Rules no code is named for, the checks no Rule is named for. `key`: the Rule the page is of."""
        got = code.unnamed(c.table("rule"), c.table("guard"), c.table("function"))
        if not c.table("guard"):
            return '<section class="miss"><p>This clone holds no check to read.</p></section>'
        many = lambda n, one, more: f"{n} {one if n == 1 else more}"
        names = lambda kind, keys: ", ".join(c.to(kind, k) for k in keys)
        lines = [(got["judgement"], lambda x: f"<b>{many(len(x), 'Rule names', 'Rules name')} no code, and no check names {'it' if len(x) == 1 else 'them'}: kept by judgement.</b> {names('rule', x)}"),
                 (got["silent"], lambda x: f"{many(len(x), 'more Rule names', 'more Rules name')} no code; only a check names {'it' if len(x) == 1 else 'them'}. {names('rule', x)}"),
                 (got["ownerless"], lambda x: f"<b>{many(len(x), 'check', 'checks')} with an owner line that names no Rule.</b> {names('guard', x)}")]
        none, of = got["functions"]
        mine = ("<p><b>This Rule names no code, and no check names it. It is kept by judgement.</b></p>" if key in got["judgement"] else "<p><b>This Rule names no code itself.</b> What is shown beside it is code that names the Rule.</p>" if key in got["silent"] else "")
        return (f'<section class="miss"><h3>What is missing</h3>{mine}<ul>{"".join(f"<li>{say(x)}</li>" for x, say in lines if x)}<li>{none} of {of} functions of the checks name no Rule.</li></ul>'
                '<p class="lead">A link here says that code names a Rule. It does not show that the Rule is kept.</p></section>')

    def beside_code(self, c: Clone, key: str) -> str:
        """A Rule's text, and the checks and functions that name it."""
        rule, checks, funcs = c.table("rule")[key], c.table("guard"), c.table("function")
        naming = {}
        for k, f in funcs.items():
            if key in f.get("rules", ()):
                naming.setdefault(f["guard"], []).append(k)

        def function(k: str) -> str:
            f = funcs[k]
            return page.drawer(e(k.rpartition("/")[2]), e(clip(f.get("what", "").split("\n")[0], 90)), f'<p class="kin"><a href="{e(c.url("function", k))}">Where it came from, and its tests</a></p>{listing_of(f)}')

        def check(k: str, how: str, whole: bool) -> str:
            f, mine = checks[k], naming.get(k, [])
            rest = [x for x in f.get("functions", ()) if x not in mine] if whole else []
            body = "".join(map(function, mine)) or '<p class="lead">No function of it names this Rule itself.</p>'
            if rest:
                body += page.drawer(f"{len(rest)} more functions", "they do not name this Rule", f'<ul class="list">{"".join(c.item("function", x) for x in rest)}</ul>')
            tests = f'its tests: <code>{e(f["tests"])}</code>' if f.get("tests") else "it has no test file"
            return page.drawer(c.to("guard", k), e(f"{f.get('name', '')} · {how} · {len(mine)} of its functions name{'s' * (len(mine) == 1)} it"), f'<p class="lead"><code>{e(f.get("path", ""))}</code>, {tests}</p>{body}', whole)
        own = [k for k, f in checks.items() if key in f.get("rules", ())]
        also = [k for k, f in checks.items() if k not in own and (key in f.get("also", ()) or k in naming)]
        other = [x for x in dict.fromkeys(code.CODE_FILE.findall(rule.get("text", ""))) if code.label(x) not in checks]
        right = "".join(check(k, "its owner line names this Rule", True) for k in own)
        if also:
            right += f"<h3>Checks of another owner that name it <small>{len(also)}</small></h3>" + "".join(check(k, "its opening text names this Rule" if key in checks[k].get("also", ()) else "named inside it", False) for k in also)
        if other:
            right += f'<h3>Other code its text names <small>{len(other)}</small></h3><ul class="list">{"".join(f"<li><code>{e(x)}</code>{"" if (self.root / x).is_file() else " <span class=gone>missing</span>"}</li>" for x in other)}</ul>'
        t = SHIPPED["rule"]
        return (self.missing(c, key) + f'<div class="side"><section><h2>The Rule</h2><div class="text">{prose(rule.get("text", ""))}</div></section>'
                f'<section><h2>Code that names this Rule</h2>{right or "<p>None. This Rule is kept by judgement.</p>"}</section></div>'
                + page.drawer("Its parts and links", "what was read from its text", f'<div class="text">{c.fields(t, {k: v for k, v in rule.items() if k != "text"})}</div>'))

    def came_from(self, c: Clone, key: str) -> str:
        """A function's code, and where it came from: requirement, specification, decisions, commits, tests. Where the trail ends it says so."""
        f = c.table("function")[key]
        check = c.table("guard")[f["guard"]]
        got = code.trail(self.root, f, check, c.table("falsification-record"))
        ends = '<b class="ends">the trail ends here</b>'
        asked, planned, decided = [], [], []
        for who, n, opens, entries in got["rows"]:
            i = str(n)
            if opens and c.has("row", i):
                row = c.to("row", i, c.label(n))
                asked.append(page.drawer(row, e(c.rows[n].title), f'<div class="text">{c.whole_text("provenance", i)}</div>' if c.has("provenance", i) else f"<p>No words are recorded for it: {ends}.</p>"))
                planned.append(page.drawer(c.to("plan", i, f"Plan #{i}"), "", f'<div class="text">{c.whole_text("plan", i)}</div>') if c.has("plan", i) else f"<p>{row} has no plan file: {ends}.</p>")
                if c.has("ruling", i):
                    decided.append(page.drawer(c.to("ruling", i, f"Rulings of #{i}"), "", f'<div class="text">{c.whole_text("ruling", i)}</div>'))
            else:
                where = "which this ledger does not hold" if opens else code.WHOSE[who][1]
                asked.append(f"<p><b>{code.WHOSE[who][0]}#{i}</b>, {e(where)}. " + ("Its entry in the shipped record is under Decisions.</p>" if entries else f"No shipped record speaks of it: {ends}.</p>"))
            for rec, title, text in entries:
                decided.append(page.drawer(e(title) if title else f"#{i} is spoken of", c.to("falsification-record", rec), f'<div class="text">{prose(text)}</div>'))
        shut = [f"#{n}" for who, n, opens, _ in got["rows"] if not opens]
        if shut:
            planned.append(f"<p>{e(', '.join(shut))}: the plan is in that ledger: {ends}.</p>")
        if not got["rows"]:
            asked.append(f"<p>Neither this function nor the opening text of its check names a row: {ends}.</p>")
        elif got["head"]:
            asked.insert(0, '<p class="lead">This function names no row itself. These are named by the opening text of its check.</p>')
        decided += [f'<p>Decision record {c.link("decision-record", x)}</p>' for x in f.get("decision-records", ())]
        if got["installed"]:
            wrote = f'<p>{e(f["from"])} was installed here. This clone\'s commits say who installed it and not who wrote it.</p>'
        elif got["commits"]:
            wrote = f'<ul class="list">{"".join(f"<li>{e(x["subject"])} <small>{e(x["day"])} · {e(x["sha"][:8])}{" · the first commit this clone holds of it: what came before is not here" if x["begins"] else ""}</small></li>" for x in got["commits"])}</ul>'
        else:
            wrote = "<p>This clone holds no commit of these lines.</p>"
        if got["github"]:
            wrote += f'<p><a href="{e(got["github"])}">The same lines on GitHub at version {e(f["version"])}</a></p>'
        elif f["from"] != native.OWN:
            wrote += f'<p class="lead">No link to GitHub: this clone holds no tag of {e(f["from"])} {e(f["version"])} with this same text.</p>'
        tests = f'<p><code>{e(check.get("tests", ""))}</code></p><ul class="list">{"".join(f"<li>{e(x)} <small>line {n}</small></li>" for x, n in got["tests"])}</ul>' if got["tests"] else f'<p>No test in <code>{e(check["tests"])}</code> uses its name.</p>' if check.get("tests") else "<p>Its check has no test file here.</p>"
        part = lambda words, items: f'<h3>{words}</h3>{"".join(items) or "<p>None named.</p>"}'
        names = ", ".join(c.link("rule", x) for x in f.get("rules", ()))
        about = [("Rules it names", names or "none"), ("Its check", c.to("guard", f["guard"]) + f" <small>{e(check.get('name', ''))}</small>"), ("Its lines", f"<code>{e(check['path'])}</code> {f['line']} to {f['line'] + f['lines'] - 1}")]
        if f.get("used-by"):
            about.append(("Used by", ", ".join(c.to("function", x, x.rpartition("/")[2]) for x in f["used-by"])))
        return (page.facts(about) + f'<div class="side"><section><h2>The code</h2>{listing_of(f)}</section><section><h2>Where it came from</h2>'
                + part("Requirement: the operator's words", asked) + part("Specification: the plan", planned) + part("Decisions", decided) + f"<h3>Commits</h3>{wrote}<h3>Tests that use its name</h3>{tests}</section></div>")

    # ---- forms, and what becomes of them
    def write(self, c: Clone, steps: list[str], sent: dict[str, str]) -> Reply:
        """One POST: `/edit/<id>` a save, `/new/<type>` a new record, `/send` a push."""
        if not c.mark:
            raise Missing
        if steps[:1] == ["edit"] and len(steps) == 2:
            return self.save(c, steps[1], sent)
        if steps[:1] == ["new"] and len(steps) == 2:
            return self.make(c, steps[1], sent)
        raise Missing

    def lists(self, c: Clone, fields) -> tuple[str, dict[str, str]]:
        """(the lists of what links may name, {field: the id of its list})."""
        out, at = {}, {}
        for f in fields:
            to = f.options[0] if f.options and f.kind in ("link", "list") else ""
            if f.name == "area":
                out["ids-area"] = sorted({str(r.fields.get("area", "")) for r in c.typed[1].values()}); at[f.name] = "ids-area"
            elif f.kind == "link" or f.name == "project":
                native = to in SHIPPED and SHIPPED[to].read_only
                keys = [f"#{k}" for k in c.keys("row")] if to in ("row", "project") else c.keys(to) if native else [r.id for r in c.typed[1].values() if not to or r.type == to or c.types[r.type].extends == to]
                at[f.name] = f"ids-{to or 'any'}"; out[at[f.name]] = keys[:MANY]
        return "".join(f'<datalist id="{e(k)}">' + "".join(f'<option value="{e(str(x))}">' for x in v) + "</datalist>" for k, v in out.items()), at

    def editing(self, c: Clone, steps: list[str], view: str, typed: dict | None = None, said: lib.Saved | None = None) -> Reply:
        """A record's form. After a save that did not take, `typed` holds what the operator typed over, kept, and `said` why."""
        if len(steps) != 1 or (r := c.typed[1].get(steps[0])) is None or view and (view not in c.views or r.type not in c.views[view].types):
            raise Missing
        t, now, typed = c.types[r.type], r.fields, typed or {}
        v = c.views.get(view)
        fields = forms.shown(t, v)
        names = {f.name for f in fields if forms.is_open(f)}
        at, rest = forms.by_field(said.why if said else (), names)
        lists, ids = self.lists(c, fields)
        body = closed = ""
        for f in fields:
            was = forms.words(f, now.get(f.name))
            if f.name in names:
                body += forms.control(f, typed.get(f.name, was), was, at.get(f.name, []), forms.picks(t, f, now), ids.get(f.name, ""))
            else:
                closed += f'<div class="field"><span class="label">{e(f.label or f.name)} <small>{"closed by this view" if v and any(x.name == f.name and x.edit for x in t.fields) else "not open to edits"}</small></span><div>{c.value(f, now[f.name]) if f.name in now else page.MISSING}</div></div>'
        top = self.told(c, t, said, rest)
        where = f"{c.base}/edit/{quote(r.id)}"
        keep = self.hidden(c, version=r.version, view=view)
        end = "" if r.fields.get("status") == lib.ARCHIVED else page.drawer("Archive this record", "it stays readable, and cannot be brought back",
              f'<form class="edit" method="post" action="{e(where)}">{self.hidden(c, version=r.version, view="")}<input type="hidden" name="{forms.TYPED}status" value="{lib.ARCHIVED}"><p>It leaves the lists of live records. Nothing is deleted, and what links to it still finds it.</p><button>Archive it</button></form>')
        crumbs = [f'<a href="{e(c.url("schema", t.name))}">{e(t.title)}</a>', f'<a href="{e(c.url("record", r.id))}">{e(c.named("record", r.id)[0])}</a>']
        others = [f'<a href="{e(where)}?view={e(quote(x.name))}">{e(x.title)}</a>' for x in c.views.values() if r.type in x.types and x.name != view] + ([f'<a href="{e(where)}">every field</a>'] if v else [])
        hint = (f"{e(r.id)} · by the view {e(v.title)}" if v else e(r.id)) + (f" · also by {', '.join(others)}" if others else "")
        return self.shell(c, f"Edit {c.named('record', r.id)[0]}", "records", head(crumbs, "Edit", hint) + top
                          + f'<form class="edit" method="post" action="{e(where)}">{keep}{lists}{body or '<p class="lead">This view opens no field.</p>'}<p><button>Save</button> <a href="{e(c.url("record", r.id))}">Leave it as it was</a></p></form>' + (page.drawer("Not open to edits here", "", closed, bool(v)) if closed else "") + end,
                          status=200 if said is None else 409 if said.how == "stale" else 422)

    def hidden(self, c: Clone, **more: str) -> str:
        return "".join(f'<input type="hidden" name="{k}" value="{e(v)}">' for k, v in {"mark": c.mark, **more}.items())

    def told(self, c: Clone, t, said: lib.Saved | None, rest: list[str]) -> str:
        """Why a save did not take, above the form that still holds what was typed."""
        lack = lib.lacking()
        out = f'<p class="failed"><b>Nothing can be saved yet.</b> Saving needs: <code>python3 -m pip install {e(" ".join(lack))}</code></p>' if lack and not said else ""
        if said and said.how == "stale":
            label = {f.name: f.label for f in t.fields}
            out += ('<div class="failed"><b>Someone changed this record after you opened it.</b> Nothing of yours was saved, and what you typed is still below. The other fields now show the newest text. Look, then save again.'
                    + page.facts([(label.get(k, k), f"{e(lib.text_of(a)) or '<i>empty</i>'} → {e(lib.text_of(b)) or '<i>empty</i>'}") for k, (a, b) in said.changed.items() if k not in lib.DERIVED]) + "</div>")
        elif said:
            out += f'<div class="failed"><b>Not saved.</b> {"<br>".join(map(e, rest)) if rest else "See the field marked below."} What you typed is kept.</div>'
        return out

    def save(self, c: Clone, rid: str, sent: dict[str, str]) -> Reply:
        r, view = c.typed[1].get(rid), sent.get("view", "")
        if r is None or view and (view not in c.views or r.type not in c.views[view].types):
            raise Missing
        fields = forms.shown(c.types[r.type], c.views.get(view))
        if sent.get(f"{forms.TYPED}status") == lib.ARCHIVED and not view:
            changes, closed = {"status": lib.ARCHIVED}, [k for k in sent if k.startswith(forms.TYPED) and k != f"{forms.TYPED}status"]
        else:
            changes, closed = forms.changes(fields, sent, r.fields)
        typed = {k.removeprefix(forms.TYPED): forms.plain(v) for k, v in sent.items() if k.startswith(forms.TYPED) and k.removeprefix(forms.TYPED) in changes}
        if closed:
            return self.editing(c, [rid], view, typed, lib.Saved("refused", r.version, {}, ("the form sent a field that is not open to edits here",)))
        if not changes:
            return Reply(303, where=f"{c.url('record', rid)}?done=same")
        got = lib.save(self.root, rid, changes, sent.get("version", ""))
        if got.how == "proposed":
            return Reply(303, where=f"{c.base}/send?branch={quote(got.branch, safe='')}")
        if got.how in ("saved", "same"):
            return Reply(303, where=f"{c.url('record', rid)}?done={got.how}")
        return self.editing(Clone(self.root, c.own, c.base, c.mark), [rid], view, typed, got)

    def making(self, c: Clone, steps: list[str], sent: dict[str, str] | None = None, said: lib.Saved | None = None) -> Reply:
        """The form of a new record, or with no type named the types one can be made of."""
        mine = [t for t in c.types.values() if not t.read_only and t.name not in lib.SCHEMAS and t.status == "active"]
        if not steps:
            body = '<ul class="list">' + "".join(f'<li><a href="{c.base}/new/{e(quote(t.name))}">{e(t.title)}</a> <small>{e(", ".join(f.label for f in t.own))}</small></li>' for t in mine) + "</ul>"
            body += '<p class="lead">A new type or view is a file: <code>dyad navigator customize garden-plot</code> copies an example to start from.</p>'
            return self.shell(c, "New record", "records", head([f'<a href="{c.base}/stores">All records</a>'], "New record", "Of which type?" if mine else "This system has no record type of its own in use yet.") + body)
        t = next((t for t in mine if t.name == steps[0]), None)
        if t is None:
            raise Missing
        fields, sent = forms.asked(t), sent or {f"{forms.TYPED}source": "edit in the Navigator"}
        at, rest = forms.by_field(said.why if said else (), {f.name for f in fields})
        lists, ids = self.lists(c, fields)
        body = "".join(forms.control(f, forms.plain(sent.get(forms.TYPED + f.name, "")), None, at.get(f.name, []), forms.picks(t, f, {}), ids.get(f.name, "")) for f in fields)
        return self.shell(c, f"New {t.title}", "records", head([f'<a href="{c.base}/new">New record</a>'], f"New: {e(t.title)}", f"It starts as {e(t.first)}.") + self.told(c, t, said, rest)
                          + f'<form class="edit" method="post" action="{c.base}/new/{e(quote(t.name))}">{self.hidden(c)}{lists}{body}<p><button>Make it</button></p></form>', status=200 if said is None else 422)

    def make(self, c: Clone, kind: str, sent: dict[str, str]) -> Reply:
        t = c.types.get(kind)
        if t is None or t.read_only or kind in lib.SCHEMAS:
            raise Missing
        by = {f.name: f for f in forms.asked(t)}
        typed = {k.removeprefix(forms.TYPED): v for k, v in sent.items() if k.startswith(forms.TYPED)}
        if set(typed) - set(by):
            return self.making(c, [kind], sent, lib.Saved("refused", "", {}, ("the form sent a field that a new record is not asked",)))
        got = lib.make(self.root, kind, {k: x for k, v in typed.items() if lib.filled(x := forms.given(by[k], v))})
        return Reply(303, where=f"{c.base}/record/{quote(got.version)}?done=new") if got.how == "saved" else self.making(c, [kind], sent, got)

    def sending(self, c: Clone, said: str = "", branch: str = "", ok: bool = False) -> Reply:
        """What is saved in this clone and not at the other end, each with the button that sends it, and git's own words after a try."""
        left, branches = unsent(self.root), proposals(self.root)
        button = lambda words, name="": f'<form class="edit" method="post" action="{c.base}/send">{self.hidden(c, branch=name)}<button>{words}</button></form>'
        body = ""
        if said:
            body += f'<div class="{"done" if ok else "failed"}"><b>{"Sent." if ok else "Not sent. Nothing was forced, and everything saved here is still here."}</b><pre>{e(said)}</pre>' + ("" if ok else '<p>If others sent work first, run <code>git pull --rebase</code> in the clone and send again.</p>') + "</div>"
        if left is None:
            body += '<p class="lead">This clone has no other end to send to, or none that was ever fetched.</p>'
        else:
            body += (f'<h3>Saved here, not yet sent <small>{len(left)}</small></h3><ul class="list">' + "".join(f"<li>{e(x)} <small>{e(d)}</small></li>" for x, d in left) + "</ul>" + button(f"Send {len(left)}") if left
                     else '<p class="lead">Everything saved here is sent.</p>')
        if branches:
            to = page.origin(self.root)
            body += '<h3>Changes of a schema in use</h3><p>A schema decides what other records may hold, so a change to one is a branch, and reaches <code>main</code> by a pull request you answer.</p><ul class="list">'
            for b, sent_ in branches:
                opens = f'<a href="{e(f"{to[1]}/compare/main...{quote(b)}?expand=1")}" target="_blank" rel="noopener noreferrer">Open its pull request</a>' if sent_ and to and to[1].startswith("https://github.com/") else "It is sent; open its pull request where the repository is hosted." if sent_ else button("Send this branch", b)
                body += f'<li{" class=hit" if b == branch else ""}>{e(b)} <div>{opens}</div></li>'
            body += "</ul>"
        return self.shell(c, "Send", "", head([f'<a href="{c.base}/">Work</a>'], "Send", "With your own git sign-in. It runs the clone's checks first, so it can take a while.") + body, status=200 if ok or not said else 502)

    def send(self, mark: str, sent: dict[str, str]) -> Reply:
        """Push, outside the turn of the other pages: `main`, or one branch of a schema's change that this clone holds."""
        branch = sent.get("branch", "")
        if not self.own or branch and branch not in [b for b, _ in proposals(self.root)]:
            return self.answer("/send/none", mark)
        ok, said = push(self.root, branch or "main")
        return self.sending(Clone(self.root, self.own, "", mark), said, branch, ok)

    def fresh(self, mark: str, sent: dict[str, str], turn) -> Reply:
        """Look at the other end, then move this clone forward where it has nothing of its own. Only the move takes the pages' `turn`."""
        back = sent.get("back", "")
        back = back if back.startswith("/") and not back.startswith("//") and "\\" not in back and back.isprintable() else "/"
        ok, said = run_git(self.root, "fetch", "origin")
        moved = []
        if ok:
            with turn:
                ok, said, moved = forward(self.root)
        if ok and not (self.own and any(x.startswith(("dyad/", "crafts/")) for x in moved)):
            return Reply(303, where=back)
        c = Clone(self.root, self.own, "", mark if self.own else "")
        c.look, c.at = mark, back
        body = ('<div class="done"><b>The clone is up to date, and the Navigator itself is newer now.</b> Stop it and start it again to use the new one.</div>' if ok else
                f'<div class="failed"><b>This clone was not moved.</b> Nothing was merged, and nothing here was changed.<pre>{e(said)}</pre></div>')
        return self.shell(c, "Newer work", "", head([f'<a href="{e(back)}">Back</a>'], "Newer work") + body, status=200 if ok else 502)

    def age(self, c: Clone | None) -> str:
        """One line at the top: when this clone last looked at its other end, and how far behind it was then."""
        if c is None or (got := looked(self.root)) is None:
            return ""
        when, n = got
        past = max(0, int(datetime.datetime.now().timestamp() - when))
        ago = "just now" if past < 90 else f"{past // 60} minutes ago" if past < 5400 else f"{round(past / 3600)} hours ago" if past < 172800 else f"{past // 86400} days ago"
        words = f"This clone is <b>{n} commit{'s' * (n != 1)} behind</b> its remote, as last checked {ago}" if n else f"This clone was last checked for newer work {ago}" + (", so newer work may be missing" if past > OLD else "")
        look = getattr(c, "look", "")
        button = (f'<form method="post" action="/fresh"><input type="hidden" name="mark" value="{e(look)}"><input type="hidden" name="back" value="{e(getattr(c, "at", "") or "/")}"><button>Get newer work</button></form>' if look
                  else " To get it here, open the whole address the computer printed." if n or past > OLD else "")
        return f'<div class="age{" old" if n or past > OLD else ""}"><span>{words}.</span>{button}</div>'

    def shell(self, c: Clone | None, title: str, here: str, body: str, status: int = 200, own=None) -> Reply:
        """The page around `body`. `own`: the surface drawn in it, whose own scripts may run."""
        base = c.base if c else ""
        tabs = [("", "Work", f"{base}/")] + [(s.key, s.title, f"{base}/tab/{s.key}") for s in page.surfaces(self.root, self.own and not base) if s.key != "rows"] + [("stores", "All records", f"{base}/stores")]
        left = len(unsent(self.root) or []) if self.own else 0
        waits = f'<a class="send" href="{base}/send">{left} saved, not sent</a>' if left and c and c.mark else f'<span class="send">{left} saved, not sent</span>' if left else ""
        nav = "".join(f'<a href="{e(u)}"{" aria-current=page" if k == here else ""}>{e(t)}</a>' for k, t, u in tabs)
        try:
            system = dyadlib.load_guard("agent", "sessions").system_handle(self.root)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
            system = self.root.name
        mine = base and f'<p class="asof">The shipped pages alone. <a href="/">Back to this system\'s own</a></p>'
        about = page.header(self.root, self.root.name, page.origin(self.root)) if c else ""
        scripts = [JS] + [x for x in re.findall(r"<script>(.*?)</script>", body, re.S) if own is not None and x in own.source]
        text = (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="icon" href="data:,">'
                f'<meta http-equiv="Content-Security-Policy" content="{policy(scripts)}">'
                f'<title>{e(title)} · {e(system)}</title><style>{page.CSS}{CSS}</style></head><body><header><h1><a href="{base}/">{NAME}</a></h1><nav aria-label="Pages">{nav}</nav>{waits}</header>{self.age(c)}'
                f'<main>{mine}{body}</main><footer>{about}<p class="asof">{e(system)}: {e(reads(self.root))}. Each load reads the files as they are now; `git pull` brings in newer work. '
                f'{"Your own typed records are edited here; the system\'s" if c and c.mark else "This page is read only, and the system\'s own"} records change as each page says, and a Y is given in chat. <a href="/default/">The shipped pages alone</a></p></footer><script>{JS}</script></body></html>\n')
        return Reply(status, text, scripts=scripts)


def git(root: Path, *a: str) -> list[str]:
    """The lines git gives, [] when it fails."""
    r = subprocess.run(["git", *a], cwd=root, capture_output=True, text=True, env=dyadlib.git_env())
    return r.stdout.splitlines() if r.returncode == 0 else []


def unsent(root: Path) -> list[tuple[str, str]] | None:
    """(subject, day) of each commit on this clone's `main` that its other end was not seen to have, newest first; None with no other end."""
    if not git(root, "rev-parse", "-q", "--verify", "refs/remotes/origin/main"):
        return None
    return [tuple(x.split("\x1f", 1)) for x in git(root, "log", "--format=%s%x1f%cs", "refs/remotes/origin/main..refs/heads/main", "--")]


def proposals(root: Path) -> list[tuple[str, bool]]:
    """(branch, whether it was sent) for each branch a schema's change made and `main` does not hold."""
    at = dict(x.split(" ", 1) for x in git(root, "for-each-ref", "--no-merged=refs/heads/main", "--format=%(refname:lstrip=2) %(objectname)", "refs/heads/records/"))
    return [(b, git(root, "rev-parse", "-q", "--verify", f"refs/remotes/origin/{b}") == [sha]) for b, sha in at.items()]


def push(root: Path, branch: str) -> tuple[bool, str]:
    """(whether git took it, git's own words with no credential in them). Never forced, and nothing is asked: git has the
    operator's sign-in already, or says that it does not."""
    return run_git(root, "-c", "remote.origin.mirror=false", "push", "--no-force", "--no-force-with-lease", "origin", f"refs/heads/{branch}:refs/heads/{branch}")


def looked(root: Path) -> tuple[float, int] | None:
    """(when this clone last fetched or was made, how many commits its `main` is behind what it saw then); None with no other end."""
    if unsent(root) is None:
        return None
    at = [Path(root, x) for a in ("FETCH_HEAD", "logs/refs/remotes/origin/HEAD", "logs/refs/remotes/origin/main", "refs/remotes/origin/main", "packed-refs") for x in git(root, "rev-parse", "--git-path", a)]
    times = [p.stat().st_mtime for p in at[:1] if p.is_file()] or [p.stat().st_mtime for p in at[1:] if p.is_file()]
    return max(times, default=0.0), int(next(iter(git(root, "rev-list", "--count", "refs/heads/main..refs/remotes/origin/main")), "0"))


def forward(root: Path) -> tuple[bool, str, list[str]]:
    """(whether this clone now holds all its other end has, why not, the paths that changed): a fast-forward of `main`, or nothing."""
    if not (git(root, "rev-list", "-n1", "refs/heads/main..refs/remotes/origin/main")):
        return True, "", []
    on = next(iter(git(root, "symbolic-ref", "-q", "--short", "HEAD")), "")
    if on != "main":
        return False, f"This clone is on {on or 'no branch'}, not on main. The newer work was fetched, and waits in origin/main.", []
    if changed := git(root, "status", "--porcelain", "--untracked-files=no"):
        return False, "This clone has changes of its own that are not committed:\n" + "\n".join(changed[:20]), []
    was = git(root, "rev-parse", "HEAD")
    ok, said = run_git(root, "merge", "--ff-only", "--no-stat", "refs/remotes/origin/main")
    return ok, said, git(root, "diff", "--name-only", *was, "HEAD") if ok else []


def run_git(root: Path, *a: str) -> tuple[bool, str]:
    """(whether git did it, git's own words with no credential in them). It asks nothing. Only a push runs the clone's hooks."""
    env = {**dyadlib.git_env(), "GIT_TERMINAL_PROMPT": "0", "LC_ALL": "C"}
    quiet = [] if "push" in a else ["-c", f"core.hooksPath={os.devnull}"]
    try:
        r = subprocess.run(["git", *quiet, *a], cwd=root, capture_output=True, text=True, errors="replace", stdin=subprocess.DEVNULL, start_new_session=True, timeout=SEND_TIMEOUT, env=env)
    except subprocess.TimeoutExpired:
        return False, f"git gave no answer in {SEND_TIMEOUT // 60} minutes"
    said = re.sub(r"(//)[^/@\s]+@", r"\1", (r.stderr + r.stdout).strip())
    return r.returncode == 0, said[-4000:] or f"git ended with {r.returncode} and no words"


def policy(scripts: list[str]) -> str:
    """What the page may run and load: these scripts, by their sha256, and this server's own answers; nothing of another site."""
    hashes = " ".join(f"'sha256-{base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()}'" for s in dict.fromkeys(scripts))
    return f"default-src 'none'; script-src {hashes or chr(39) + 'none' + chr(39)}; style-src 'unsafe-inline'; img-src data:; connect-src 'self'; form-action 'self'; base-uri 'none'"


def reads(root: Path) -> str:
    """Which clone and commit are read, in words."""
    r = subprocess.run(["git", "log", "-1", "--format=%h%x1f%cs"], cwd=root, capture_output=True, text=True, env=dyadlib.git_env())
    b = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=root, capture_output=True, text=True, env=dyadlib.git_env())
    sha, _, day = r.stdout.strip().partition("\x1f")
    return f"reads {root}" + (f" at commit {sha} of {day}, branch {b.stdout.strip()}" if r.returncode == 0 and sha else ", which has no commit yet")


CSS = """
body{padding:0 16px 24px}header{display:flex;flex-wrap:wrap;gap:4px 18px;align-items:baseline;padding-top:12px;border-bottom:1px solid var(--line);margin-bottom:12px}
h1{font-size:1.05rem}h1 a{color:inherit;text-decoration:none}nav{margin:0;border:0;gap:2px;overflow-x:auto;max-width:100%}
nav a{padding:10px 11px;color:var(--dim);text-decoration:none;white-space:nowrap;border-bottom:3px solid transparent}nav a[aria-current]{color:var(--ink);border-color:var(--link);font-weight:600}
form{display:flex;flex-wrap:wrap;gap:8px;align-items:end;margin:0 0 10px}form label{color:var(--dim);font-size:.85rem;display:grid;gap:2px;min-width:0}form .q{flex:1 1 100%}
input:not([type=checkbox],[type=radio]),select,form button{font:inherit;font-size:16px;color:var(--ink);background:var(--card);border:1px solid var(--line);border-radius:6px;padding:8px;min-height:40px;max-width:100%;width:100%}form button{width:auto;cursor:pointer}form label:not(.q){flex:0 1 170px}
.chips{display:flex;flex-wrap:wrap;gap:6px}.chips a{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:8px 14px;text-decoration:none}
.crumbs,.crumbs a{color:var(--dim)}.name{display:block;font-size:1.25rem;margin:2px 0 8px;overflow-wrap:anywhere}h3{font-size:1rem;margin:14px 0 4px}h3 small{font-weight:400}
.age{display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center;color:var(--dim);font-size:.9rem;margin:-4px 0 12px}.age form{margin:0}.age form button{min-height:34px;padding:4px 12px;font-size:.9rem}
.old{color:var(--ink);border:1px solid var(--starved);border-radius:8px;padding:8px 10px;font-size:1rem}.send{align-self:center;border:1px solid var(--starved);border-radius:18px;padding:6px 12px;text-decoration:none}.done{border:1px solid var(--working);border-radius:8px;padding:10px}
.edit{display:block;max-width:760px}.field{margin:0 0 14px;display:block}.field label,.field .label{display:block;color:var(--dim);font-size:.9rem;margin:0 0 3px}.field label b{color:var(--silent);font-weight:400}
textarea{font:inherit;font-size:16px;width:100%;color:var(--ink);background:var(--card);border:1px solid var(--line);border-radius:6px;padding:8px;resize:vertical}
.bad input,.bad select,.bad textarea{border-color:var(--silent);border-width:2px}.why{color:var(--silent);margin:4px 0 0}
.list{list-style:none;margin:0;padding:0}.list li{padding:9px 0;border-top:1px solid var(--line);overflow-wrap:anywhere}.list small{display:block}
.kin{margin:0 0 10px}.from{display:block}.rel{margin-top:22px}.rel>h2{display:block;border-bottom:2px solid var(--line);padding-bottom:4px}.gone{color:var(--silent);font-weight:600}
.text{overflow-wrap:anywhere}.text p,.text blockquote{max-width:75ch}.text h2,.text h4,.text h5,.text h6{display:block;margin:16px 0 6px;font-size:1.05rem}
pre,blockquote{white-space:pre-wrap;overflow-wrap:anywhere;background:var(--card);border:1px solid var(--line);border-radius:6px;padding:10px;margin:6px 0}pre{font:13px/1.45 ui-monospace,monospace}blockquote{border-left:4px solid var(--link)}
code{font:.92em ui-monospace,monospace;background:var(--card);border-radius:3px;padding:0 3px}.wide{overflow-x:auto;margin:8px 0}.wide table{border-collapse:collapse;min-width:min(100%,560px)}.wide td,.wide th{border:1px solid var(--line);padding:5px 8px;text-align:left;vertical-align:top;overflow-wrap:normal;min-width:5rem}
.li{padding-left:1.5em;text-indent:-1.5em}.li>span{display:inline-block;min-width:1.5em;text-indent:0;color:var(--dim)}.l1{margin-left:16px}.l2{margin-left:32px}.l3,.l4{margin-left:48px}footer{margin-top:30px;border-top:1px solid var(--line);font-size:.85rem}footer .repo{font-size:.95rem}
.miss{border:1px solid var(--starved);border-radius:8px;padding:8px 12px;margin:0 0 16px}.miss h3{margin:0 0 4px}.miss ul{margin:4px 0;padding-left:1.2em}.miss li{margin:5px 0;overflow-wrap:anywhere}.ends{color:var(--silent)}
.side{display:grid;grid-template-columns:minmax(0,1fr);gap:20px}.side>section>h2{display:block;border-bottom:2px solid var(--line);padding-bottom:4px;margin-bottom:8px}.side .in{margin-left:10px}.code{white-space:pre;overflow:auto;max-height:80vh;overflow-wrap:normal}
@media(min-width:900px){body:has(.side){max-width:1500px}.side{grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:28px}}
"""
JS = """
function part(p){if(!p)return;const g=p.parentElement;g.querySelectorAll(':scope>.part').forEach(x=>x.hidden=x!==p);
g.querySelectorAll(':scope>.parts button').forEach(b=>b.setAttribute('aria-selected',b.getAttribute('aria-controls')===p.id))}
document.querySelectorAll('.parts').forEach(n=>{n.querySelectorAll('button').forEach(b=>b.onclick=()=>{location.hash=b.getAttribute('aria-controls')});part(n.parentElement.querySelector(':scope>.part'))});
function open(){let t;try{t=document.getElementById(decodeURIComponent(location.hash.slice(1)))}catch{return}if(!t)return;if(t.classList.contains('part'))return part(t);
t=t.closest('details')||t;for(let p=t.closest('.part');p;p=p.parentElement.closest('.part'))part(p);for(let d=t;d;d=d.parentElement&&d.parentElement.closest('details'))d.open=true;
document.querySelectorAll('.hit').forEach(x=>x.classList.remove('hit'));t.classList.add('hit');t.scrollIntoView({block:'center'});t.querySelector('summary')?.focus({preventScroll:true})}
addEventListener('hashchange',open);open();document.addEventListener('click',e=>{const a=e.target.closest('a[href^="#"]');if(a&&a.hash===location.hash)open()});
const f=document.getElementById('find');if(f){let n=0,w;const go=async()=>{const k=++n,u=f.getAttribute('action')+'?'+new URLSearchParams([...new FormData(f)].filter(x=>x[1]));
try{const r=await fetch(u),h=await r.text();if(k!==n)return;const g=new DOMParser().parseFromString(h,'text/html').getElementById('found');if(!g)return location.assign(u);
document.getElementById('found').replaceWith(document.importNode(g,true));history.replaceState(null,'',u.replace(/[?]$/,''))}catch{f.submit()}};
f.addEventListener('input',()=>{clearTimeout(w);w=setTimeout(go,250)});f.querySelector('button').hidden=true;f.addEventListener('submit',e=>{e.preventDefault();clearTimeout(w);go()})}
"""


# ---- who may ask
class Door(ThreadingHTTPServer):
    """One listening address. `key`: what a request must bring to write, and on the home network (`closed`) to read."""
    daemon_threads = True

    def __init__(self, at: tuple[str, int], site: Site, key: str, closed: bool = False, turn=None):
        super().__init__(at, Handler)
        self.site, self.key, self.closed, self.turn = site, key, closed, turn or threading.Lock()
        self.mark = hmac.new(key.encode(), b"a form of this page", hashlib.sha256).hexdigest()
        port = self.server_address[1]
        self.names = {f"{at[0]}:{port}"} | ({f"localhost:{port}"} if at[0] == "127.0.0.1" else set())


class Handler(BaseHTTPRequestHandler):
    server_version, sys_version, timeout = "Navigator", "", 30

    def log_message(self, *a):
        pass

    def send(self, status: int, body: str, scripts: list[str] = (), **more: str) -> None:
        data = body.encode(errors="replace")
        self.send_response(status)
        for k, v in {"Content-Type": "text/html; charset=utf-8", "Content-Length": str(len(data)), "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
                     "Referrer-Policy": "same-origin", "Cross-Origin-Resource-Policy": "same-origin", "Content-Security-Policy": policy(list(scripts)) + "; frame-ancestors 'none'",
                     **{k.replace("_", "-"): v for k, v in more.items()}}.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def refused(self) -> bool:
        """Whether this request was turned away, or sent on with its key in a cookie. `self.may` is whether it brought the key."""
        self.may = False
        if self.headers.get("Host", "") not in self.server.names:
            self.send(421, "This address is not the Navigator's.\n"); return True
        key = self.server.key
        cookie, at = f"navigator-{self.server.server_address[1]}", urlsplit(self.path)
        given = parse_qs(at.query).get("key", [""])[0]
        if given and hmac.compare_digest(given.encode(), key.encode()):
            left = urlencode([(k, v) for k, vs in parse_qs(at.query).items() if k != "key" for v in vs])
            self.send(303, "", Location=quote("/" + at.path.lstrip("/"), safe="/%") + (f"?{left}" if left else ""), Set_Cookie=f"{cookie}={key}; Path=/; HttpOnly; SameSite=Lax"); return True
        held = dict(x.strip().partition("=")[::2] for x in self.headers.get("Cookie", "").split(";"))
        self.may = hmac.compare_digest(held.get(cookie, "").encode(), key.encode())
        if self.may or not self.server.closed:
            return False
        self.send(403, '<!doctype html><meta name="viewport" content="width=device-width"><p>Open the whole address the computer printed when it was started. Its key is new at each start.</p>\n'); return True

    def do_GET(self):
        if self.refused():
            return
        if len(self.path) > 4000 or not self.path.startswith("/"):
            return self.send(400, "Not an address of this page.\n")
        with self.server.turn:                                   # one reading at a time: a phone and a computer never double the work
            r = self.server.site.answer(self.path, self.server.mark if self.may else "")
        self.send(r.status, r.body, r.scripts, **({"Location": r.where} if r.where else {}))

    def do_POST(self):
        if self.refused():
            return
        size, kind = self.headers.get("Content-Length", ""), self.headers.get("Content-Type", "").partition(";")[0].strip()
        if not size.isascii() or not size.isdigit() or self.headers.get("Transfer-Encoding"):
            return self.stop(411, "A form says how long it is.")
        if int(size) > BODY_MAX:
            return self.stop(413, f"A form holds at most {BODY_MAX // 1000} kB.")
        if not self.may or self.headers.get("Origin") != f"http://{self.headers['Host']}" or self.headers.get("Sec-Fetch-Site", "same-origin") != "same-origin":
            return self.stop(403, "Nothing was saved: this did not come from a page of this Navigator, opened by the address it printed at this start.")
        if kind != "application/x-www-form-urlencoded" or len(self.path) > 4000 or not self.path.startswith("/"):
            return self.stop(400, "Not a form of this page.")
        try:
            got = parse_qs(self.rfile.read(int(size)).decode(), keep_blank_values=True, max_num_fields=500, errors="strict")
        except (ValueError, UnicodeDecodeError):
            return self.stop(400, "Not a form this page reads.")
        if any(len(v) > 1 for v in got.values()) or not hmac.compare_digest(got.get("mark", [""])[0].encode(), self.server.mark.encode()):
            return self.stop(403, "Nothing was saved: the form is not of this start of the Navigator. Open the page again.")
        sent = {k: v[0] for k, v in got.items()}
        if urlsplit(self.path).path == "/fresh":
            r = self.server.site.fresh(self.server.mark, sent, self.server.turn)
        elif urlsplit(self.path).path in ("/send", "/default/send"):
            r = self.server.site.send(self.server.mark, sent)    # no turn is held: a push runs the clone's checks, and the pages go on
        else:
            with self.server.turn:
                r = self.server.site.answer(self.path, self.server.mark, sent)
        self.send(r.status, r.body, r.scripts, **({"Location": r.where} if r.where else {}))

    def stop(self, status: int, words: str) -> None:
        """A write turned away before its body was read, so the connection ends with it."""
        self.close_connection = True
        self.send(status, f'<!doctype html><meta name="viewport" content="width=device-width"><p>{e(words)}</p>\n')

    def no(self):
        if not self.refused():
            self.send(405, "This page answers GET and its own forms.\n", Allow="GET, POST")
    do_PUT = do_PATCH = do_DELETE = do_HEAD = do_OPTIONS = no


def home_address() -> str:
    """This computer's address on its own network, or RuntimeError. No packet is sent: the system is only asked which address it would use."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("192.0.2.1", 9))
            at = s.getsockname()[0]
        except OSError:
            raise RuntimeError("--phone: this computer is on no network") from None
    ip = ipaddress.ip_address(at)
    if ip.is_loopback or not ip.is_private:
        raise RuntimeError(f"--phone: {at} is no address of a home network, and the records would be open to others")
    return at


def doors(site: Site, port: int | None, phone: bool) -> list[Door]:
    """The listening addresses: this computer's own, and with `phone` its home network's on the same port."""
    key = "".join(secrets.choice(KEY_LETTERS) for _ in range(KEY_LENGTH))
    try:
        own = Door(("127.0.0.1", PORT if port is None else port), site, key)
    except OSError as x:
        if port is not None:
            raise RuntimeError(f"port {port} cannot be used: {x.strerror}") from None
        own = Door(("127.0.0.1", 0), site, key)                  # the usual port is taken: any free one, which the printed line names
    if not phone:
        return [own]
    try:
        return [own, Door((home_address(), own.server_address[1]), site, key, True, own.turn)]
    except (OSError, RuntimeError) as x:
        own.server_close()
        raise RuntimeError(str(x)) from None


def clone_at(arg: str | None, here: Path) -> tuple[Path, bool]:
    """(the clone to read, whether its own surfaces may run): the one this code is in, or the one `--repo` names, by any folder in it."""
    if arg is None:
        return here, True
    at = Path(arg).expanduser()
    try:
        root = dyadlib.repo_root(at.resolve(strict=True))
    except (OSError, subprocess.SubprocessError):
        raise RuntimeError(f"--repo {page.esc_line(arg)!r} is no folder of a git clone") from None
    if root.resolve() == here.resolve():
        return here, True
    for k in ("DYAD_INSTANCE", "DYAD_HOST", "DYAD_RUNBOOKS", "DYAD_SESSION"):      # this system's settings never reach another's
        os.environ.pop(k, None)
    if not (dyadlib.instance(root).is_dir() or (root / "dyad").is_dir()):
        raise RuntimeError(f"{page.esc_line(str(root))} is no dyad system: it holds neither {dyadlib.instance(root).name}/ nor dyad/")
    return root, False


def main(a: list[str], here: Path) -> int:
    got = dyadlib.cli_parse(CLI_FLAGS[None], a)
    flag = lambda name: got.values[name][0] if name in got.values else None
    try:
        root, own = clone_at(flag("--repo"), here)
        site, port = Site(root, own), flag("--port")
        if "--once" in got.bare or "--out" in got.values:
            if "--once" not in got.bare or not flag("--out") or "--phone" in got.bare or port is not None:
                raise RuntimeError("--once goes with --out <file>, and with --repo alone")
            r, out = site.answer("/"), page.out_file(flag("--out"), root)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(r.body)
            print(f"ok   [navigator] {reads(root)}: {len(r.body.encode())} bytes -> {out}")
            return 0 if r.status == 200 else 1
        if port is not None and not (port.isdigit() and int(port) < 65536):
            raise RuntimeError("--port takes a number below 65536")
        open_doors = doors(site, None if port is None else int(port), "--phone" in got.bare)
    except (RuntimeError, OSError) as x:
        print(f"refused: {x}", file=sys.stderr)
        return 1
    at = open_doors[0].server_address[1]
    print(f"{NAME}: http://127.0.0.1:{at}/" + f"?key={open_doors[0].key}\n  {reads(root)}"
          + ("\n  The key is new at each start, and is what lets that browser edit." if own else "\n  Another system's clone: its records are read only. The key, new at each start, lets that browser get newer work."), flush=True)
    os.environ["GIT_TERMINAL_PROMPT"] = "0"                      # a save looks at the other end for ids already given, and must never wait for words typed here
    for path, words in (customize.notices(root) if own else {}).items():
        print(f"  {path}: {words}.", flush=True)
    for d in open_doors[1:]:
        print(f"  on your phone: http://{d.server_address[0]}:{at}/?key={d.key}\n"
              f"  The phone must be on the same network. That page is not encrypted: use it on your own network, never a public one.\n"
              f"  If the phone cannot reach it, this computer's firewall may be closing port {at}.", flush=True)
        threading.Thread(target=d.serve_forever, daemon=True).start()
    threading.Thread(target=code.read_ahead, args=(root,), daemon=True).start()
    print("  Ctrl+C stops it.", flush=True)
    try:
        open_doors[0].serve_forever()
    except KeyboardInterrupt:
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:], dyadlib.repo_root()))
