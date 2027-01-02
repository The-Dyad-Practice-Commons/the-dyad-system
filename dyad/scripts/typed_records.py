#!/usr/bin/env python3
"""The record library (Rule-16 Store; steward d-work #53): every typed record of an instance read, checked, written and
listed by one module. Kernel: Python 3.12+, Git. Reading and the rules need nothing else. A write also needs pydantic, for
what a field may hold, and tomlkit, which changes the edited lines of a file and keeps its comments and order (`PINS`).

Every file of the store is TOML (example store: dyad/templates/records/), and every file is a **typed record**,
`<instance>/records/<type>/<id>.toml`: the core fields (`CORE`), then its type's own, each value a real TOML one. An id is
`<type>-<n>`, or for a schema its own name. The core fields and rules hold for every type. `archived` is a status of every
type, reached from every other.

A **schema** is a record too, and adds no code. `record-type` says what a type's records hold:
  start = "<status>", where a new record begins        extends = "<type>", one level: all of that type, and what is added here
  [statuses] <from> = ["<to>", …]                      [needs] <status> = ["<field>", …], what must be filled in that status
  [fields.<name>] kind, and optional label, required, edit (open to the operator's forms), choices, to
  [stored] only for records kept in a form of their own, which are read only: path, form, entity, stores, change, from, craft
The kinds: text, number, date, yes/no, list (of texts, or with `to` of links), choice (with `choices`), link (with `to`, a type,
or to any record), note (text of several lines), document (the name of a Markdown file beside the record, `<id>.md` or
`<id>-<word>.md`) and table (named values). A type adds to the core and cannot touch it.
`record-view` says what is seen, never what is valid: types, and optional only, show, edit, read-only, line, order, group (`View`). It may
hide a field or close one to edits, and cannot open one its type closes.
The two are themselves described by schemas the core ships, `dyad/schemas/`, beside those of the system's own records; a craft
ships its own in `crafts/<craft>/schemas/`. A schema is a draft, used by nothing, then active, then retired: read, and no new
record made. A change to one that is not a draft is refused while a record under it would fail.

The core rules run wherever the guard runs: an id is given once; a record is archived, never deleted; a status moves as its
type allows; a required field is filled; a value is of its kind; a link names something that exists; no value holds a
credential, and only a note or a document a line break. Lengths and choices are pydantic's; without it reading says so.

  dyad record types
  dyad record type-from <file> [--name <name>] [--area <area>]     a draft schema made from any TOML file, to be corrected
  dyad record list [<type>] [--area <area>] [--status <status>] [--project <ref>]
  dyad record new <type> key=value...          `source=` is required; `by` is agent unless given
  dyad record set <id> key=value...            `key=` empties an optional field
  dyad record reconcile                        accept what the operator edited in the repository
Each of the last three lands one records-only commit on `main` (Rule-3 Ledger), written in the tool's own worktree and
marked by a `Dyad-Records:` trailer. `save` is the library's call for a form: one such commit in the operator's own clone,
not pushed, and refused when the record is not the version the form was opened on.

**Reconciling.** The operator edits records in the repository itself, by any editor. Git says which: a record is not yet
reconciled while the newest commit that changed it has no such trailer, back to the mark, `<instance>/records/reconciled.toml`,
which names the last commit at which nothing was left. Each is judged against what the library last wrote or the mark
holds. In one that passes, `updated`, the day of the edit, and `by = "operator"` are written. One that fails is named
with its reason and left as it was written, and so stays not yet reconciled. A file deleted, renamed or given another id is
such a failure. Who made a commit cannot be proven: every one without the trailer is read as the operator's.
"""
import sys
if sys.version_info < (3, 12):
    sys.exit("typed_records.py: Python 3.12+ required")
import datetime, hashlib, math, re, subprocess, tempfile, tomllib, unicodedata
from dataclasses import dataclass, field, replace
from functools import lru_cache
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dyadlib

STORE, SCHEMAS, MARK_FILE = dyadlib.RECORDS, dyadlib.RECORD_SCHEMAS, dyadlib.RECORDS_MARK   # under the instance, beside d-work and never in it; the two types whose records are schemas
TRAILER = "Dyad-Records"              # on every commit the library makes: what it lacks is an edit from outside
NAME = re.compile(r"[a-z][a-z0-9-]{0,39}")
ID = re.compile(r"([a-z][a-z0-9-]{0,39})-([1-9][0-9]{0,8})")
ROW = re.compile(r"#([1-9][0-9]{0,8})")
DOCUMENT = re.compile(r"([a-z][a-z0-9-]{0,39}-[1-9][0-9]{0,8})(?:-[a-z][a-z0-9-]{0,39})?\.md")
VERSION = re.compile(r"[0-9a-f]{40}")
KINDS = ("text", "number", "date", "yes/no", "list", "choice", "link", "note", "document", "table")
FIELD_KEYS = ("kind", "label", "required", "edit", "choices", "to")
STORED_KEYS = ("path", "form", "entity", "stores", "change", "from", "craft")
SHIPPED = "schemas"                   # under the core's root and each craft's: the schemas they ship
DRAFT = "draft"
ARCHIVED = "archived"
WRITERS = ("agent", "operator")
SOURCES = ("prompt", "edit", "document")
PINS = {"pydantic": "2.13.5", "tomlkit": "0.15.3"}    # as the manifest declares them (Rule-14)
TEXT_MAX, NOTE_MAX, DOCUMENT_MAX, LIST_MAX = 4000, 20_000, 500_000, 200   # characters, and items of a list
PASSWORD = ("password", re.compile(r"(?i)\bpass(?:word|wd|phrase|code)\s*[:=]\s*[\"']?\S"))   # beside provenance.FAIL_SHAPES, which hold the tokens


@dataclass(frozen=True)
class Field:
    name: str
    kind: str
    options: tuple[str, ...] = ()     # a choice's values, or the one type a link may name
    required: bool = False
    edit: bool = False                # whether the operator's forms offer it for editing
    label: str = ""


@dataclass(frozen=True)
class Type:
    name: str
    title: str
    first: str                        # the status a new record starts in
    moves: dict[str, tuple[str, ...]]
    own: tuple[Field, ...]
    needs: dict[str, tuple[str, ...]]
    status: str = "active"            # the schema's own status
    extends: str = ""
    stored: dict = field(default_factory=dict)      # `[stored]`, for records kept in a form of their own
    home: str = ""                    # who ships it: the core's name, a craft's, or "" for this system's own

    @property
    def read_only(self) -> bool:
        return bool(self.stored)

    @property
    def fields(self) -> tuple[Field, ...]:
        return self.own if self.stored else CORE + self.own

    @property
    def links(self) -> tuple[tuple[str, str], ...]:
        """(field, the type it names, "" for any record) of each field that links."""
        return tuple((f.name, f.options[0] if f.options else "") for f in self.fields if f.kind == "link" or f.kind == "list" and f.options or f in CORE and f.name in ("project", "refs"))

    @property
    def store(self) -> str:
        """Where its records are, from the instance's directory unless it says another root."""
        return self.stored.get("path") or f"{STORE}/{self.name}/" + ("<name>.toml" if self.name in SCHEMAS else f"{self.name}-<n>.toml")

    @property
    def form(self) -> str:
        return self.stored.get("form", "toml")


@dataclass(frozen=True)
class Record:
    id: str
    type: str
    fields: dict                      # the filled fields, each a str, int, float, bool, date or list of str
    documents: dict[str, str]         # the text of each Markdown file it names, by name
    version: str                      # git's own name for the file's bytes


@dataclass(frozen=True)
class View:
    name: str
    title: str
    types: tuple[str, ...]
    only: dict[str, tuple]            # a record is in the view when each field holds one of these values
    show: tuple[str, ...]             # the fields shown, in order; none given is every field
    edit: tuple[str, ...] | None      # the fields it leaves open; None leaves all that the type opens
    line: tuple[str, ...]             # the fields of the one line that sums up a record
    order: tuple[str, ...]
    group: str


CORE = (Field("id", "text", required=True, label="Id"), Field("type", "text", required=True, label="Type"),
        Field("title", "text", required=True, edit=True, label="Title"), Field("status", "text", required=True, edit=True, label="Status"),
        Field("area", "text", required=True, edit=True, label="Area"), Field("created", "date", required=True, label="Created"),
        Field("updated", "date", required=True, label="Updated"), Field("by", "choice", WRITERS, True, label="Last changed by"),
        Field("source", "text", required=True, label="Came from"), Field("project", "text", edit=True, label="Project"),
        Field("refs", "list", edit=True, label="Related"))
FIELDS = tuple(f.name for f in CORE)
FIXED = ("id", "type", "created", "source")           # of the record's making: never changed after
DERIVED = ("id", "type", "created", "updated")        # written by the library, never given
SAYS = {"text": f"1 to {TEXT_MAX} characters of text", "number": "a number, as 12 or 1.5", "date": "a date, as 2027-01-31",
        "yes/no": "yes or no", "list": f"a list of 1 to {LIST_MAX} texts", "choice": "one of its choices", "link": "a record's id",
        "note": f"text of at most {NOTE_MAX} characters", "document": "the name of a file beside the record, `<id>.md` or `<id>-<word>.md`", "table": "a table of named values"}
CLI_FLAGS = dyadlib.cli_forms("record")
INVARIANTS = [   # crafts/syseng/rules/invariants.md
    ("fixed-and-derived-are-core", lambda: set(FIXED) | set(DERIVED) <= set(FIELDS)),
    ("no-fixed-or-derived-field-is-edited", lambda: not {f.name for f in CORE if f.edit} & (set(FIXED) | set(DERIVED))),
    ("optional-core-fields-are-two", lambda: [f.name for f in CORE if not f.required] == ["project", "refs"]),
    ("core-kinds-known", lambda: {f.kind for f in CORE} <= set(KINDS)),
    ("every-kind-has-its-words", lambda: tuple(SAYS) == KINDS),
    ("a-schema-type-is-no-record-id", lambda: not any(map(ID.fullmatch, SCHEMAS))),
]


class Refused(ValueError):
    """What stops a write or a read, in words that never repeat an untrusted value."""


class Nothing(Exception):
    """A landing that has nothing to write."""


# ---- reading
def store(root: Path) -> Path:
    return dyadlib.instance(root) / STORE


def version(data: bytes) -> str:
    """Git's name for these bytes, so the text of an older version is read from the clone (`git cat-file blob`)."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest()


def toml(text: str) -> dict:
    """The top table of one file; Refused with the line where `tomllib` gives one."""
    try:
        return tomllib.loads(text)
    except tomllib.TOMLDecodeError as e:
        raise Refused(f"it is not TOML: {e}") from None
    except RecursionError:
        raise Refused("it is not TOML this library reads: nested too deep") from None


def texts(v) -> tuple[str, ...] | None:
    """`v` as a tuple when it is a list of texts, else None."""
    return tuple(v) if isinstance(v, list) and all(isinstance(x, str) for x in v) else None


def filled(v) -> bool:
    return v is not None and v != "" and v != []


def same(a, b) -> bool:
    """Whether two values, or two records' fields, are one: `1`, `1.0` and `true` are three."""
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    return repr(a) == repr(b)


def words(v) -> tuple[str, ...]:
    return texts(v) or ()


def schema_name(name: str) -> bool:
    return bool(NAME.fullmatch(name)) and not ID.fullmatch(name)


def type_of(rec: dict, others: dict[str, Type], home: str = "") -> Type:
    """The type a `record-type` record states; `others`: the types it may extend. Refused names everything that is wrong."""
    bad, own, name, stored = [], [], rec.get("id", ""), rec.get("stored", {})
    if not isinstance(name, str) or not schema_name(name):
        bad.append("a schema's name is lower-case letters, digits and hyphens, at most 40, and does not end in a number")
    tables = {k: rec.get(k, {}) for k in ("statuses", "fields", "needs")}
    bad += [f"`{k}` is not a table" for k, v in [*tables.items(), ("stored", stored)] if not isinstance(v, dict)]
    tables, stored = {k: v if isinstance(v, dict) else {} for k, v in tables.items()}, stored if isinstance(stored, dict) else {}
    if stored and (set(stored) - set(STORED_KEYS) or not all(isinstance(stored.get(k), str) and stored[k] for k in ("path", "form", "change")) or texts(stored.get("stores", [])) is None or not isinstance(stored.get("from", {}), dict)):
        bad.append(f"`stored` is a table of {', '.join(STORED_KEYS)}, with a `path`, a `form` and how they `change`")
    for k in ("statuses", "needs"):
        bad += [f"in `{k}`, line {n} is not `<status> = [\"…\"]`" for n, v in enumerate(tables[k].values(), 1) if texts(v) is None]
    moves, needs = ({s: words(v) for s, v in tables[k].items()} for k in ("statuses", "needs"))
    for n, (fname, v) in enumerate(tables["fields"].items(), 1):
        if not NAME.fullmatch(fname):
            bad.append(f"field {n}: a name is lower-case letters, digits and hyphens"); continue
        if fname in FIELDS and not stored:
            bad.append(f"field `{fname}` is a core field, which a type cannot change"); continue
        if not isinstance(v, dict) or set(v) - set(FIELD_KEYS) or v.get("kind") not in KINDS:
            bad.append(f"field `{fname}` is a table of {', '.join(FIELD_KEYS)}, its `kind` one of {', '.join(KINDS)}"); continue
        kind, choices, to = v["kind"], texts(v.get("choices", [])), v.get("to", "")
        if choices is None or bool(choices) != (kind == "choice") or len(set(choices)) != len(choices) or not all(c.strip() == c and c and one_line(c) for c in choices):
            bad.append(f"field `{fname}`: a choice, and nothing else, has `choices`, each a text given once")
        if not isinstance(to, str) or to and (kind not in ("link", "list") or not NAME.fullmatch(to)):
            bad.append(f"field `{fname}`: a link or a list, and nothing else, may name one type in `to`")
        if not all(isinstance(v.get(k, False), bool) for k in ("required", "edit")) or not isinstance(v.get("label", ""), str) or not one_line(str(v.get("label", ""))):
            bad.append(f"field `{fname}`: `required` and `edit` are true or false, and `label` is a text")
        if stored and v.get("edit"):
            bad.append(f"field `{fname}`: a record kept in a form of its own is read only, so no field has `edit`")
        own.append(Field(fname, kind, (choices or ()) if kind == "choice" else (to,) if to and isinstance(to, str) else (), v.get("required") is True, v.get("edit") is True, str(v.get("label") or fname)))
    start, above = rec.get("start", ""), rec.get("extends", "")
    if above:
        base = others.get(above) if isinstance(above, str) else None
        if base is None or base.extends or base.status == DRAFT or base.read_only != bool(stored) or above in SCHEMAS:
            bad.append("`extends` names an active type of the same form that extends none itself")
        else:
            if twice := [f.name for f in own if f.name in {b.name for b in base.own}]:
                bad.append(f"`{twice[0]}` is already a field of `{above}`, and a type only adds")
            own = [*base.own, *own]
            moves = {s: tuple(dict.fromkeys((*base.moves.get(s, ()), *moves.get(s, ())))) for s in {**base.moves, **moves}}
            needs = {s: tuple(dict.fromkeys((*base.needs.get(s, ()), *needs.get(s, ())))) for s in {**base.needs, **needs}}
            start = start or base.first
    if (moves or not stored) and (not isinstance(start, str) or start not in moves or start == ARCHIVED):
        bad.append("`start` names no status of `statuses` a record can start in")
    for s in [s for to in moves.values() for s in to]:
        moves.setdefault(s, ())
    if not stored:
        moves = {s: to if s == ARCHIVED or ARCHIVED in to else (*to, ARCHIVED) for s, to in moves.items()}
        moves.setdefault(ARCHIVED, ())
    if any(not NAME.fullmatch(s) for s in moves):
        bad.append("a status is lower-case letters, digits and hyphens")
    known = {*(() if stored else FIELDS), *(f.name for f in own)}
    if any(s not in moves or not fs or set(fs) - known for s, fs in needs.items()):
        bad.append("`needs` names a status or a field the type does not have")
    if bad:
        raise Refused("; ".join(bad))
    return Type(name, str(rec.get("title", "")), str(start), moves, tuple(own), needs, str(rec.get("status", "")), above, stored, home)


def types_of(schemas: dict[str, dict], shipped: dict[str, Type], home: str = "") -> tuple[dict[str, Type], dict[str, str]]:
    """({name: type} over `shipped` and the `record-type` records given, {name: why it states none})."""
    types, bad = dict(shipped), {}
    for name, rec in sorted(schemas.items(), key=lambda x: (bool(x[1].get("extends")), x[0])):      # what extends another is read after it
        try:
            if name in shipped:
                raise Refused("a schema of this name is shipped with the core or a craft, and no system changes it")
            types[name] = type_of(rec, types, home)
        except Refused as e:
            bad[name] = str(e)
    for name in schemas:
        if name in types and name not in shipped and (lost := [f for f, to in types[name].links if to and to not in types]):
            bad[name] = f"field `{lost[0]}` links to the type `{dict(types[name].links)[lost[0]]}`, which does not exist"
    return types, bad


@lru_cache(maxsize=None)
def shipped_types(pkg: Path = dyadlib.PKG) -> tuple[dict[str, Type], dict[str, str]]:
    """(the schemas the core and the installed crafts ship, by name; {file: why it cannot be read})."""
    types, bad = {}, {}
    for home, where in [(dyadlib.CORE_CRAFT, pkg / SHIPPED), *((d.name, d / SHIPPED) for d in dyadlib.craft_dirs(pkg))]:
        found = {}
        for p in sorted(where.glob("*.toml")) if where.is_dir() else []:
            try:
                found[p.stem] = parse_record(p.read_text())
                if found[p.stem].get("id") != p.stem:
                    raise Refused("its name and its `id` differ")
            except Refused as e:
                found.pop(p.stem, None); bad[str(p.relative_to(pkg.parent))] = str(e)
        have = {d.name for d in dyadlib.craft_dirs(pkg)}                  # a craft's schema the core carries for it is seen where the craft is
        found = {n: r for n, r in found.items() if not isinstance(r.get("stored"), dict) or r["stored"].get("craft", home) in have | {home}}
        types, wrong = types_of(found, types, home)
        types |= {n: replace(types[n], home=types[n].stored["craft"]) for n in found if n in types and types[n].stored.get("craft")}
        bad |= {str((where / f"{n}.toml").relative_to(pkg.parent)): why for n, why in wrong.items()}
    return types, bad


def parse_type(name: str, text: str) -> Type:
    """The type a file's text states, over the shipped ones."""
    rec = parse_record(text)
    if rec.get("id") != name:
        raise Refused("its name and its `id` differ")
    return type_of(rec, shipped_types()[0])


def view_of(rec: dict, types: dict[str, Type]) -> View:
    """The view a `record-view` record states over `types`; Refused names everything that is wrong, a widening too."""
    bad, of = [], words(rec.get("types"))
    if not schema_name(str(rec.get("id", ""))):
        bad.append("a schema's name is lower-case letters, digits and hyphens, at most 40, and does not end in a number")
    if not of or any(t not in types or types[t].status == DRAFT for t in of):
        raise Refused("; ".join([*bad, "`types` is a list of record types that exist and are no drafts"]))
    fields = {}                                                       # name -> that field in each type of the view that has it
    for t in of:
        for f in types[t].fields:
            fields.setdefault(f.name, []).append(f)
    lists = {k: texts(rec[k]) if k in rec else () for k in ("show", "edit", "line", "order")}
    for k, v in lists.items():
        if v is None or len(set(v)) != len(v) or {x.removeprefix("-") if k == "order" else x for x in v} - set(fields):
            bad.append(f"`{k}` is a list of fields its types have, each once"); lists[k] = ()
    if rec.get("read-only") and lists["edit"]:
        bad.append("a `read-only` view opens nothing in `edit`")
    if closed := [x for x in lists["edit"] if not all(f.edit for f in fields[x])]:
        bad.append(f"`edit` opens {', '.join(closed)}, which a type of this view keeps closed")
    if lists["show"] and set(lists["edit"]) - set(lists["show"]):
        bad.append("`edit` names a field that `show` leaves out")
    group, only = rec.get("group", ""), rec.get("only", {})
    if not isinstance(group, str) or group and group not in fields:
        bad.append("`group` is one field its types have")
    if not isinstance(only, dict) or set(only) - set(fields):
        bad.append("`only` is a table of fields its types have"); only = {}
    wanted = {k: tuple(v) if isinstance(v, list) else (v,) for k, v in only.items()}
    bad += [f"`only.{k}` holds a value that field cannot have" for k, vs in wanted.items()
            if not vs or not all(any(not shape_problem(Field(k, "text") if f.kind == "list" else f, v) for f in fields[k]) for v in vs)]
    if bad:
        raise Refused("; ".join(bad))
    return View(rec["id"], str(rec.get("title", "")), of, wanted, lists["show"], () if rec.get("read-only") else lists["edit"] if "edit" in rec else None, lists["line"] or ("title",), lists["order"], group)


def parse_view(name: str, text: str, types: dict[str, Type]) -> View:
    """The view a file's text states over `types`."""
    rec = parse_record(text)
    if rec.get("id") != name:
        raise Refused("its name and its `id` differ")
    return view_of(rec, types)


def view_fields(view: View, t: Type) -> tuple[Field, ...]:
    """The fields of `t` the view shows, in its order, each open to edits only when the type and the view both open it."""
    by = {f.name: f for f in t.fields}
    return tuple(replace(f, edit=f.edit and (view.edit is None or f.name in view.edit)) for n in (view.show or by) if (f := by.get(n)))


def select(view: View, records) -> list[Record]:
    """The records the view holds, in its order."""
    def holds(r: Record, k: str, vs: tuple) -> bool:
        v = r.fields.get(k)
        return any(same(x, want) for x in (v if isinstance(v, list) else [v]) for want in vs)
    got = [r for r in records if r.type in view.types and all(holds(r, k, vs) for k, vs in view.only.items())]
    for k in reversed(view.order):
        name = k.removeprefix("-")
        key = lambda r: r.fields[name] if isinstance(r.fields[name], (int, float)) else text_of(r.fields[name]).casefold()
        have = sorted((r for r in got if name in r.fields), key=lambda r: (str(type(key(r)) is str), key(r)), reverse=k.startswith("-"))
        got = have + [r for r in got if name not in r.fields]         # a record without the field comes last either way
    return got


def parse_record(text: str) -> dict:
    """The filled fields of one record, as stored."""
    return {k: v for k, v in toml(text).items() if filled(v)}


def owner(path: str) -> str:
    """The record a path in the store belongs to: a document's record, and any other path itself."""
    kind, _, name = path.partition("/")
    m = DOCUMENT.fullmatch(name)
    return f"{kind}/{m.group(1)}.toml" if m and m.group(1).rpartition("-")[0] == kind else path


def about(where: str, path: str) -> bool:
    """Whether a problem named at `where` concerns the record at `path`: its file, its document or the directory over it."""
    return where == path or path.startswith(f"{where}/") or owner(where) == path


def files(where: Path, d: Path, bad: list, ends: tuple[str, ...] = (".toml",)):
    """(path, its name in the store, its bytes, its text) of each file in one directory; what is no such file goes to `bad`."""
    for p in sorted(where.iterdir(), key=lambda p: (len(p.name), p.name)):
        rel = p.relative_to(d).as_posix()
        if p.is_symlink() or not p.is_file() or p.suffix not in ends:
            bad.append((rel, f"not a file of the store (`<name>{'` or `<name>'.join(ends)}`, never a link)")); continue
        try:
            data = p.read_bytes()
            text = data.decode()
        except (OSError, UnicodeDecodeError):
            bad.append((rel, "not readable as UTF-8 text")); continue
        yield p, rel, data, text


def load(root: Path) -> tuple[dict[str, Type], dict[str, Record], list[tuple[str, str]]]:
    """(types by name, the shipped ones too; records by id, the system's own schemas among them; what could not be read: its path
    in the store and why). What a problem concerns is left out. One path reads a record, a type and a view."""
    d, records, bad = store(root), {}, []
    shipped, _ = shipped_types()
    dirs = []
    for sub in sorted(d.iterdir()) if d.is_dir() else []:
        if sub.name == MARK_FILE and sub.is_file() and not sub.is_symlink():
            continue
        if sub.is_symlink() or not sub.is_dir():
            bad.append((sub.name, "not a directory of records")); continue
        dirs.append((sub, *read_dir(sub, d, bad)))
    for sub, got, _, _ in dirs:
        for r in got if sub.name in SCHEMAS else ():
            if r.id in records or r.id in shipped:
                bad.append((f"{sub.name}/{r.id}.toml", "another schema has this name already")); continue
            records[r.id] = r
    types, wrong = types_of({r.id: r.fields for r in records.values() if r.type == SCHEMAS[0]}, shipped)
    bad += [(f"{SCHEMAS[0]}/{n}.toml", why) for n, why in wrong.items()]
    for sub, got, documents, broken in dirs:
        t = types.get(sub.name)
        if sub.name not in SCHEMAS:
            if t is None or t.read_only or t.status == DRAFT:
                bad.append((sub.name, "no record type of that name can be read" if t is None else "records of this type are kept in a form of their own" if t.read_only else "its type is a draft, which nothing may use yet")); continue
            named = set()
            for r in got:
                own = [v for f in t.own if f.kind == "document" and isinstance(v := r.fields.get(f.name), str)]
                named |= {*own}
                records[r.id] = replace(r, documents={v: documents[v] for v in own if v in documents})
            documents = {n: x for n, x in documents.items() if n not in named}
        bad += [(f"{sub.name}/{n}", "no record names this file as its document") for n in documents if owner(f"{sub.name}/{n}") not in broken]
    return types, records, bad


def read_dir(sub: Path, d: Path, bad: list) -> tuple[list[Record], dict[str, str], set[str]]:
    """(the records of one directory, the texts of its Markdown files, the paths that are no record), by what every type shares."""
    got, documents, broken = [], {}, set()
    for p, rel, data, text in files(sub, d, bad, (".toml", ".md")):
        if p.suffix == ".md":
            documents[p.name] = text; continue
        try:
            fields, m = parse_record(text), ID.fullmatch(p.stem)
            if fields.get("id") != p.stem or fields.get("type") != sub.name or not (schema_name(p.stem) if sub.name in SCHEMAS else m and m.group(1) == sub.name):
                raise Refused("its name, `id` and `type` differ (`<type>/<type>-<n>.toml`; a schema's is its own name, not ending in a number)")
            got.append(Record(p.stem, sub.name, fields, {}, version(data)))
        except Refused as e:
            bad.append((rel, str(e))); broken.add(rel)
    return got, documents, broken


def views_of(records, types: dict[str, Type]) -> tuple[dict[str, View], list[tuple[str, str]]]:
    """(views by name, drafts too; what states none), from the records."""
    views, bad = {}, []
    for r in records.values():
        if r.type == SCHEMAS[1]:
            try:
                views[r.id] = view_of(r.fields, types)
            except Refused as e:
                bad.append((f"{r.type}/{r.id}.toml", str(e)))
    return views, bad


def load_views(root: Path, types: dict[str, Type] | None = None) -> tuple[dict[str, View], list[tuple[str, str]]]:
    """`views_of` over the store at `root`, its drafts left out."""
    got, records, _ = load(root)
    views, bad = views_of(records, types or got)
    return {n: v for n, v in views.items() if records[n].fields.get("status") != DRAFT}, bad


def schemas(root: Path) -> dict[str, Type]:
    """Every schema this system has, by name: what the core and its crafts ship, and its own. The one call a reader of records
    makes. Of each `Type`: `name`, `title`, `fields` (each a `Field`: name, kind, options, required, edit, label), `links`
    ((field, the type it names, "" for any)), `store` (the path of its records), `form`, `read_only`, `stored` (the whole
    `[stored]` table, its `entity` the key of the guard that parses them), `extends`, `status` and `home` (who ships it)."""
    return load(root)[0]


# ---- the checks
def secret(text: str) -> str | None:
    """The credential shape `text` holds, by its name alone: the provenance guard's shapes and a written password."""
    shapes = [*dyadlib.load_guard("agent", "provenance").FAIL_SHAPES, PASSWORD]
    return next((name for name, pat in shapes if pat.search(text)), None)


def one_line(v: str, more: str = "") -> bool:
    """No character that breaks a line or steers a terminal, those of `more` allowed, and none that is not text."""
    return not any(c not in more and unicodedata.category(c) in ("Cc", "Cs", "Zl", "Zp") for c in v)


def plain(v, deep: int = 0) -> bool:
    """Whether a table holds named plain values, lists and tables of them alone, at most four deep."""
    if isinstance(v, (dict, list)):
        return deep < 4 and all(plain(x, deep + 1) for x in (v.values() if isinstance(v, dict) else v)) and (isinstance(v, list) or all(map(one_line, v)))
    return one_line(v, "\n\t") if isinstance(v, str) else isinstance(v, (bool, datetime.date)) or isinstance(v, (int, float)) and math.isfinite(v)


def shape_problem(f: Field, v) -> str | None:
    """Why `v` is no value of the field's kind, by what TOML itself tells apart; None when it is one."""
    fits = {"number": lambda: isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v), "yes/no": lambda: isinstance(v, bool),
            "date": lambda: isinstance(v, datetime.date) and not isinstance(v, datetime.datetime), "list": lambda: texts(v) is not None, "table": lambda: isinstance(v, dict) and plain(v)}
    if not fits.get(f.kind, lambda: isinstance(v, str))():
        return f"`{f.name}` is not {SAYS[f.kind]}"
    lines = [v] if isinstance(v, str) else v if isinstance(v, list) else []
    return None if all(one_line(x, "\n\t" if f.kind == "note" else "") for x in lines) else f"`{f.name}` holds a line break or a control character"


def core_problems(fields: dict, known: dict[str, Field], moves, ids, rows) -> list[str]:
    """The core fields and rules over one record's fields, the same for every type. `known`: its fields by name. `moves`: the
    statuses it may have. `ids`: every id that exists (`ids_of`). `rows`: every d-work id."""
    bad = ["it holds a field its type does not have"] if set(fields) - set(known) else []
    bad += [m for k, v in fields.items() if k in known and (m := shape_problem(known[k], v))]
    if bad:
        return bad                                                    # every rule after this reads a value as its kind
    bad += [f"`{f.name}` is required and empty" for f in known.values() if f.required and not filled(fields.get(f.name))]
    if (status := fields.get("status")) and status not in moves:
        bad.append(f"`status` is none of {', '.join(moves)}")
    if fields.get("by") and fields["by"] not in WRITERS:
        bad.append(f"`by` is none of {', '.join(WRITERS)}")
    if fields.get("source") and fields["source"].split()[:1] not in [[s] for s in SOURCES]:
        bad.append("`source` starts with prompt, edit or document, then says which")
    bad += [f"`{k}` holds a {what}" for k, v in fields.items() if (what := secret("\n".join(v) if isinstance(v, list) else str(v)))]
    def exists(ref: str) -> bool:
        m = ROW.fullmatch(ref)
        return int(m.group(1)) in rows if m else ref in ids
    for k, refs in (("project", [fields["project"]] if "project" in fields else []), ("refs", fields.get("refs", []))):
        if not all(map(exists, refs)):
            bad.append(f"`{k}` names something that does not exist (a record's id, or `#<n>` for a row of work)")
    return bad


def rule_problems(t: Type, r: Record, ids, rows) -> list[str]:
    """The core rules, then the type's own, over one record."""
    fields, known = r.fields, {f.name: f for f in t.fields}
    bad = core_problems(fields, known, t.moves, ids, rows)
    if any(k not in known or shape_problem(known[k], v) for k, v in fields.items()):
        return bad
    bad += [f"`{f}` must be filled when the status is {fields['status']}" for f in t.needs.get(fields.get("status", ""), ()) if not filled(fields.get(f))]
    for f in t.own:
        v = fields.get(f.name)
        for x in [v] if f.kind == "link" and v else v or () if f.kind == "list" and f.options else ():
            to, m = f.options[0] if f.options else "", ROW.fullmatch(x)
            if not (int(m.group(1)) in rows and to in ("", "row", "project") if m else x in ids and (not to or to in ids[x])):
                bad.append(f"`{f.name}` links to no {to or 'record'} that exists"); break
        if f.kind == "document" and v:
            m, text = DOCUMENT.fullmatch(v), r.documents.get(v)
            if not m or m.group(1) != r.id:
                bad.append(f"`{f.name}` is not {SAYS['document']}")
            elif text is None:
                bad.append(f"`{f.name}` names a file that is not there")
            elif what := secret(text):
                bad.append(f"the file `{f.name}` names holds a {what}")
            elif len(text) > DOCUMENT_MAX or not one_line(text, "\n\t\r"):
                bad.append(f"the file `{f.name}` names holds a control character, or over {DOCUMENT_MAX} characters")
    return bad


def lacking() -> list[str]:
    """The packages a write needs and this Python does not have, as pip is asked for them."""
    out = []
    try:
        import pydantic   # the kernel's data-model package (Rule-14 property 2)
    except ImportError:
        out.append("pydantic")
    try:
        import tomlkit    # a library row of the manifest: changes a TOML file's edited lines alone
    except ImportError:
        out.append("tomlkit")
    return [f"{p}=={PINS[p]}" for p in out]


def has_pydantic() -> bool:
    return not any(p.startswith("pydantic") for p in lacking())


@lru_cache(maxsize=None)
def _model(name: str, fields: tuple[Field, ...]):
    """A pydantic model of one type, strict, each field known by its place, so no field's name meets one of pydantic's own."""
    from typing import Annotated, Any, Literal
    from pydantic import Field as Limit, StringConstraints, create_model
    short = lambda n: Annotated[str, StringConstraints(strict=True, min_length=1, max_length=n)]
    of = {"text": short(TEXT_MAX), "note": short(NOTE_MAX), "document": short(200), "link": short(60), "number": Annotated[float, Limit(ge=-1e15, le=1e15)],
          "date": Any, "yes/no": Any, "table": Any, "list": Annotated[list[short(TEXT_MAX)], Limit(min_length=1, max_length=LIST_MAX)]}   # the rest have no limit
    return create_model(name, **{f"f{i}": (Literal[f.options] if f.kind == "choice" else of[f.kind], None) for i, f in enumerate(fields)})


def kind_problems(t: Type, fields: dict) -> list[str]:
    """What pydantic finds: a value past the limits of its field, or none of its choices. An empty required one is a core rule's."""
    from pydantic import ValidationError
    try:
        _model(t.name, t.fields).model_validate({f"f{i}": fields[f.name] for i, f in enumerate(t.fields) if f.name in fields})
    except ValidationError as e:
        wrong = sorted({int(err["loc"][0][1:]) for err in e.errors(include_input=False, include_url=False)})
        return [f"`{f.name}` is not {SAYS[f.kind]}" + (f" ({', '.join(f.options)})" if f.kind == "choice" else "") for f in map(t.fields.__getitem__, wrong)]
    return []


def row_ids(root: Path) -> set[int]:
    return {r.id for r in dyadlib.read_rows(root)} if dyadlib.rows_dir(root).is_dir() else set()


def record_problems(t: Type, r: Record, ids, rows) -> list[str]:
    """Everything wrong with one record; the limits and choices only where pydantic is installed."""
    return rule_problems(t, r, ids, rows) or (kind_problems(t, r.fields) if has_pydantic() else [])


def ids_of(types: dict[str, Type], records, paths=()) -> dict[str, tuple[str, ...]]:
    """{every id a link may name: its type and the type that one extends}: the schemas shipped, the records read, and the files of
    `paths` that are there or were, so that one broken or deleted file is that file's problem alone and not that of each naming it."""
    kinds = lambda k: (k, types[k].extends) if k in types else (k,)
    return {**{p.stem: kinds(p.parent.name) for p in map(Path, paths) if ID.fullmatch(p.stem) or p.parent.name in SCHEMAS},
            **{n: kinds(SCHEMAS[0]) for n in types}, **{r.id: kinds(r.type) for r in records.values()}}


def check_store(root: Path, waiting=()) -> list[tuple[str, str]]:
    """Every problem of the store, its path in the store and why; `warning:` leads what could not be checked. `waiting`: the
    paths not yet reconciled, whose ids still exist. A schema that ships with a problem is named by its own file."""
    types, records, bad = load(root)
    bad += views_of(records, types)[1]
    rows, ids = row_ids(root), ids_of(types, records, [*(where for where, _ in bad), *waiting])
    bad += [(f"{r.type}/{r.id}.toml", m) for r in records.values() for m in record_problems(types[r.type], r, ids, rows)]
    bad += list(shipped_types()[1].items())
    if records and not has_pydantic():
        bad.append(("", "warning: pydantic is not installed, so no length and no choice was checked; the core rules were"))
    return bad


def breaks(types: dict[str, Type], records: dict[str, Record], rec: Record, rows) -> list[str]:
    """What a new or changed schema `rec` would make wrong: itself and, unless it is a draft, each record under it and under a type
    that extends it, and each view of them. [] for a record that is no schema."""
    if rec.type not in SCHEMAS:
        return []
    now = {**records, rec.id: rec}
    shipped = shipped_types()[0]
    types, wrong = types_of({r.id: r.fields for r in now.values() if r.type == SCHEMAS[0]}, shipped)
    if rec.id in wrong:
        return [wrong[rec.id]]
    of = {rec.id, *(t.name for t in types.values() if t.extends == rec.id)}
    bad = [f"{n}: {why}" for n, why in wrong.items()] if rec.fields.get("status") != DRAFT else []
    bad += [why if where == f"{rec.type}/{rec.id}.toml" else f"{where}: {why}" for where, why in views_of(now, types)[1]
            if where == f"{rec.type}/{rec.id}.toml" or rec.type == SCHEMAS[0] and of & {*words(now[Path(where).stem].fields.get("types"))}]
    under, ids = [r for r in records.values() if r.type in of], ids_of(types, now)
    if rec.fields.get("status") == DRAFT and under:
        return [*bad, f"{len(under)} record(s) are made by it, so it cannot be a draft"]
    return bad + [f"{r.id}: {m}" for r in under if r.type in types for m in record_problems(types[r.type], r, ids, rows)]


# ---- writing
def need_packages() -> None:
    if lack := lacking():
        raise Refused(f"a record is written only with every check and every comment kept: python3 -m pip install {' '.join(lack)}")


def text_of(v) -> str:
    """A value in words, as a person reads it and as `value_of` takes it back."""
    return ("yes" if v else "no") if isinstance(v, bool) else ", ".join(map(text_of, v)) if isinstance(v, list) else "; ".join(f"{k}: {text_of(x)}" for k, x in v.items()) if isinstance(v, dict) else v.isoformat() if isinstance(v, datetime.date) else "" if v is None else str(v)


def value_of(f: Field, given):
    """What a form or a command gives for a field, as the field's own kind: a text is read, any other value kept as it is.
    "" is empty. Refused when a text says no such value."""
    if not isinstance(given, str):
        return given
    s = given.strip()
    if f.kind in ("text", "choice", "link", "note", "document") or not s:
        return given.replace("\r\n", "\n").strip("\n") if f.kind == "note" else s
    try:
        if f.kind == "number" and re.fullmatch(r"-?[0-9]{1,15}(\.[0-9]{1,9})?", s, re.A):
            return float(s) if "." in s else int(s)
        if f.kind == "date" and re.fullmatch(r"\d{4}-\d\d-\d\d", s, re.A):
            return datetime.date.fromisoformat(s)
    except ValueError:
        pass
    if f.kind == "yes/no" and s.lower() in ("yes", "no", "true", "false"):
        return s.lower() in ("yes", "true")
    if f.kind == "list":
        return s.split() if f.name == "refs" else [x.strip() for x in s.split(",") if x.strip()]
    raise Refused(f"`{f.name}` is not {SAYS[f.kind]}")


def edited(types: dict[str, Type], rec: Record, changes: dict, records, ids, rows, today: str, by: str = WRITERS[0], form: bool = False, before: dict | None = None) -> dict | None:
    """The record's fields after `changes` ("" empties one), or None when they change nothing; Refused with every reason.
    `form`: only the fields the type opens to edits. `before`: the fields last accepted, when they are not the file's."""
    t = types[rec.type]
    may, new = {f.name: f for f in t.fields}, dict(rec.fields)
    bad = ["it sets a field its type does not have"] if set(changes) - set(may) else []
    bad += [f"`{k}` is not edited after a record is made" for k in changes if k in FIXED or k in DERIVED]
    bad += [f"`{k}` is not open to edits" for k in changes if form and k in may and not may[k].edit and k not in FIXED + DERIVED]
    for k, v in changes.items() if not bad else ():
        try:
            new[k] = value_of(may[k], v)
        except Refused as e:
            bad.append(str(e))
    if bad:
        raise Refused("; ".join(bad))
    new = {k: v for k, v in new.items() if filled(v)}
    if same(new, rec.fields):
        return None
    new |= {"updated": datetime.date.fromisoformat(today), "by": new["by"] if "by" in changes and "by" in new else by}
    was, then = before or rec.fields, replace(rec, fields=new)
    bad = rule_problems(t, then, ids, rows) or kind_problems(t, new) or breaks(types, records, then, rows)
    bad += [f"`{f}` changed, which a record keeps from its making" for f in FIXED if not same(was.get(f), new.get(f))]
    a, b = was.get("status", ""), new.get("status", "")
    if a != b and a in t.moves and b in t.moves and b not in t.moves[a]:
        bad.append(f"the status cannot move from {a} to {b} (to {', '.join(t.moves[a]) or 'nothing'})")
    if bad:
        raise Refused("; ".join(bad))
    return new


def _item(v):
    import tomlkit
    if not isinstance(v, str) or "\n" not in v:
        return tomlkit.item(v)
    s = tomlkit.string(v, multiline=True).as_string()
    return tomlkit.value(s if s.startswith('"""\n') else '"""\n' + s[3:])      # its first line on a line of its own


def _change(table, was: dict, now: dict) -> None:
    """Make one table of a parsed file `now`, touching the values that differ alone, in the tables under it too."""
    for k in [k for k in was if k not in now and filled(was[k])]:
        del table[k]
    for k, v in now.items():
        if isinstance(v, dict) and isinstance(was.get(k), dict):
            _change(table[k], was[k], v)
        elif k not in was or not same(was[k], v):
            table[k] = _item(v)


def rewritten(text: str, fields: dict) -> str:
    """The file's text with its fields made `fields`: each line whose value is unchanged stays as it is, with every comment.
    Read back before it is returned, so what is written is what was checked."""
    import tomlkit
    doc = tomlkit.parse(text)
    _change(doc, toml(text), fields)
    out = tomlkit.dumps(doc)
    if "\r\n" in text and not re.search(r"(?<!\r)\n", text):
        out = re.sub(r"(?<!\r)\n", "\r\n", out)
    if not same(parse_record(out), fields):
        raise Refused("the file could not be changed without changing more than was asked")
    return out


def rendered(t: Type, fields: dict) -> str:
    """A new record's text, its fields in the type's order, tables last as TOML asks."""
    import tomlkit
    doc = tomlkit.document()
    for f in sorted(t.fields, key=lambda f: f.kind == "table"):
        if f.name in fields:
            doc[f.name] = _item(fields[f.name])
    return tomlkit.dumps(doc)


def git(root: Path, *a: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *a], cwd=root, capture_output=True, text=True, env=dyadlib.git_env(), timeout=300)


def next_id(root: Path, t: Type, records, name: str = "") -> str:
    """One past every id of the type this clone knows of: in this checkout, and ever added on any branch, `origin`'s
    fetched first. So the id of a record on an unmerged or dropped branch is not given again. A schema's is the `name` given,
    refused when it was ever given."""
    if git(root, "remote", "get-url", "origin").returncode == 0 and git(root, "fetch", "-q", "origin").returncode:
        print("warning: origin could not be fetched; the id is the next one this clone knows of", file=sys.stderr)
    where = store(root) / t.name
    seen = git(root, "log", "--all", "--format=", "--name-only", "--diff-filter=A", "--", str(where)).stdout.split("\n")
    here = [p.stem for p in where.glob("*.toml")]              # a file that cannot be read keeps its id too
    if t.name in SCHEMAS:
        if not isinstance(name, str) or not schema_name(name) or name in {*(Path(p).stem for p in seen), *here, *records, *shipped_types()[0]}:
            raise Refused("a schema needs an `id`, a name never given before: lower-case letters, digits and hyphens, not ending in a number")
        return name
    ids = [m for s in [*(Path(p).stem for p in seen), *here, *records] if (m := ID.fullmatch(s)) and m.group(1) == t.name]
    return f"{t.name}-{max((int(m.group(2)) for m in ids), default=0) + 1}"


def path_of(root: Path, rec: Record) -> Path:
    return store(root) / rec.type / f"{rec.id}.toml"


def new(root: Path, kind: str, given: dict, today: str) -> tuple[Path, str]:
    """(the file written under `root`, what was done). A schema is given its `id`, its name; any other record's is allocated."""
    need_packages()
    types, records, _ = load(root)
    t, day = types.get(kind), datetime.date.fromisoformat(today)
    if t is None or t.read_only:
        raise Refused(f"no record type {shown(kind)} can be written here; `dyad record types` lists them")
    if t.status != "active":
        raise Refused(f"the type {kind} is {t.status}, so no new record is made")
    by, derived = {f.name: f for f in t.fields}, set(DERIVED) - ({"id"} if kind in SCHEMAS else set())
    if set(given) & derived or set(given) - set(by):
        raise Refused(f"a new {kind} takes {', '.join(f.name for f in t.fields if f.name not in derived)}")
    got = {k: v for k, x in given.items() if filled(v := value_of(by[k], x))}
    fields = {"status": t.first, "by": WRITERS[0], **got, "type": kind, "created": day, "updated": day}
    rid = next_id(root, t, records, got.get("id", ""))
    rec, rows = Record(rid, kind, {**fields, "id": rid}, {}, ""), row_ids(root)
    if kind in SCHEMAS and rec.fields["status"] != DRAFT:
        raise Refused(f"a schema starts as a {DRAFT}")
    if bad := rule_problems(t, rec, ids_of(types, records), rows) or kind_problems(t, rec.fields) or breaks(types, records, rec, rows):
        raise Refused("; ".join(bad))
    p = path_of(root, rec)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(rendered(t, rec.fields).encode())
    return p, f"new {rid}"


def kind_of(v) -> str | None:
    """The kind of field a TOML value reads as, None for what no field holds."""
    return ("yes/no" if isinstance(v, bool) else "number" if isinstance(v, (int, float)) else "date" if isinstance(v, datetime.date) and not isinstance(v, datetime.datetime)
            else ("note" if "\n" in v else "text") if isinstance(v, str) else "list" if texts(v) is not None else "table" if isinstance(v, dict) and plain(v) else None)


def type_from(root: Path, file: Path, today: str, name: str = "", area: str = "") -> tuple[Path, str]:
    """A draft schema made from any TOML file: its field names and their kinds. What is required, which moves are allowed and what
    links where cannot be read from one file, so the draft says one status and the operator corrects it."""
    try:
        got = toml(file.read_bytes().decode())
    except (OSError, UnicodeDecodeError):
        raise Refused("the file cannot be read as UTF-8 text") from None
    name = name or re.sub(r"-[0-9]+$", "", re.sub(r"[^a-z0-9]+", "-", file.stem.lower()).strip("-"))
    slug = lambda k: re.sub(r"[^a-z0-9]+", "-", k.lower()).strip("-")
    fields = {slug(k): {"kind": kind, "label": k if one_line(k) else slug(k), "edit": kind != "table"} for k, v in got.items() if slug(k) not in FIELDS and NAME.fullmatch(slug(k)) and (kind := kind_of(v))}
    if not fields:
        raise Refused("the file holds no value a field could be made from")
    left = [shown(k) for k in got if slug(k) not in fields and slug(k) not in FIELDS]
    p, said = new(root, SCHEMAS[0], {"id": name, "title": name.replace("-", " ").capitalize(), "area": area or "schemas", "source": f"document {file.name}" if one_line(file.name) else "document",
                                     "start": "open", "statuses": {"open": []}, "fields": fields}, today)
    return p, said + (f", without {', '.join(left)}" if left else "")


def put(root: Path, rid: str, changes: dict, today: str) -> tuple[Path | None, str]:
    need_packages()
    types, records, _ = load(root)
    if rid not in records:
        raise Refused(f"no record {shown(rid)} can be read")
    rec = records[rid]
    if f"{rec.type}/{rid}.toml" in pending(root).waiting:
        raise Refused(f"{rid} holds an edit not yet reconciled; run `dyad record reconcile` first")
    fields = edited(types, rec, changes, records, ids_of(types, records), row_ids(root), today)
    if fields is None:
        raise Nothing(f"{rid}: nothing changed")
    if by_pull_request(rec, fields):
        raise Refused(f"{rid} is a schema in use, and its change reaches main by a pull request: change its file on a branch")
    p = path_of(root, rec)
    p.write_bytes(rewritten(p.read_bytes().decode(), fields).encode())
    return p, f"set {rid}: {', '.join(changes)}"


def lander():
    return dyadlib.load_module(dyadlib.PKG / "scripts" / "land.py", "dyad_records_land")


def land(repo: Path, build, check=need_packages) -> None:
    """Land what `build(worktree)` writes, its words the commit's subject, as one records-only commit on `main`. Refused or
    Nothing leaves `main` as it was."""
    check()
    inst, lands = dyadlib.instance_rel(repo), lander()
    if inst is None:
        raise Refused("the instance lies outside this work tree")
    def one(wt: Path):
        words = build(wt)
        return lands.written(wt), f"records: {words}\n\n{TRAILER}: {words.split()[0]}", ""
    try:
        lands.land(repo, inst, None, one, "dyad record", prefix=f"{inst}/{STORE}/", kind="records-only")
    except lands.Refused as e:
        raise Refused(str(e)) from None


def by_pull_request(rec: Record, fields: dict) -> bool:
    """Whether a change to `rec` decides what other records may hold, so the operator answers a pull request for it: a schema
    that is, or becomes, more than a draft."""
    return rec.type in SCHEMAS and any(f.get("status") not in (DRAFT, ARCHIVED) for f in (rec.fields, fields))


# ---- one save from a form
@dataclass(frozen=True)
class Saved:
    """What became of one save. `how`: `saved`; `proposed`, a schema in use, its commit on `branch` for a pull request and the clone
    as it was; `same`, nothing to change; `stale`, the record is newer than the version given; or `refused`. `values` is always what
    the caller gave, so a form loses nothing."""
    how: str
    version: str                                      # the record's newest version, "" when there is no such record
    values: dict
    why: tuple[str, ...] = ()
    changed: dict[str, tuple] = field(default_factory=dict)      # when stale: each field that changed since, (then, now), None for empty
    branch: str = ""


def save(root: Path, rid: str, changes: dict, version_seen: str) -> Saved:
    """Save a form's `changes` to one record as one commit in the clone at `root`, by the operator, not pushed. Each value is a
    text, as a form gives it, or of the field's kind; "" empties an optional field. `version_seen` is the `Record.version`
    the form was opened on. Every input is untrusted: an id is looked up and never becomes a path, and only the fields the
    type opens are set. The same checks as every write; no reason repeats a value. Raises nothing for what it was given."""
    values, lands = dict(changes) if isinstance(changes, dict) else {}, lander()
    newest = ""
    try:
        need_packages()
        if not isinstance(changes, dict) or not changes or not isinstance(rid, str):
            raise Refused("a save names a record and at least one field")
        common = Path(git(root, "rev-parse", "--path-format=absolute", "--git-common-dir").stdout.strip())
        with lands.locked(common):                    # one save at a time: the version is read and the commit made as one act
            types, records, bad = load(root)
            if rid not in records:
                raise Refused("no such record can be read")
            rec = records[rid]
            newest, p = rec.version, path_of(root, rec)
            if version_seen != newest:
                old = git(root, "cat-file", "blob", version_seen) if isinstance(version_seen, str) and VERSION.fullmatch(version_seen) else None
                try:
                    then = parse_record(old.stdout) if old is not None and old.returncode == 0 else {}
                except Refused:
                    then = {}
                since = {k: (then.get(k), rec.fields.get(k)) for k in {**then, **rec.fields} if not same(then.get(k), rec.fields.get(k))}
                return Saved("stale", newest, values, ("the record has changed since it was opened",), since)
            if git(root, "symbolic-ref", "-q", "--short", "HEAD").stdout.strip() != "main":
                raise Refused("this clone is not on main")
            if git(root, "status", "--porcelain", "--", str(p)).stdout.strip():
                raise Refused("the record has a change in this clone that is not committed; commit or drop it first")
            waits = pending(root).waiting.get(f"{rec.type}/{rid}.toml")
            fields = edited(types, rec, changes, records, ids_of(types, records, [where for where, _ in bad]), row_ids(root), dyadlib.utc_date(), WRITERS[1], True, waits.before if waits else None)
            if fields is None:
                return Saved("same", newest, values)
            was = p.read_bytes()
            data, said = rewritten(was.decode(), fields).encode(), f"records: save {rid}: {', '.join(changes)}\n\n{TRAILER}: save"
            if by_pull_request(rec, fields):
                return Saved("proposed", newest, values, branch=proposed(root, p, data, said))
            p.write_bytes(data)
            r = git(root, "commit", "-q", "-m", said, "--", str(p))
            if r.returncode:
                p.write_bytes(was)
                git(root, "reset", "-q", "--", str(p))
                raise Refused("git did not take the commit: " + (r.stderr.strip().splitlines() or ["no reason given"])[-1][:200])
            return Saved("saved", version(data), values)
    except (Refused, lands.Refused) as e:
        return Saved("refused", newest, values, tuple(str(e).split("; ")))


def make(root: Path, kind: str, given: dict) -> Saved:
    """Make one record from a form as one commit in the clone at `root`, by the operator, not pushed: `save`'s twin, with its
    checks, its lock and its promise to raise nothing. `version` of a `saved` one is the new record's id. A schema is never made here."""
    values, lands = dict(given) if isinstance(given, dict) else {}, lander()
    try:
        need_packages()
        if not isinstance(given, dict) or not isinstance(kind, str) or kind in SCHEMAS or "by" in values or not all(isinstance(k, str) for k in values):
            raise Refused("a new record names its type and its fields, and a schema is copied from an example")
        with lands.locked(Path(git(root, "rev-parse", "--path-format=absolute", "--git-common-dir").stdout.strip())):
            if git(root, "symbolic-ref", "-q", "--short", "HEAD").stdout.strip() != "main":
                raise Refused("this clone is not on main")
            p, said = new(root, kind, {**values, "by": WRITERS[1]}, dyadlib.utc_date())
            r = git(root, "add", "--", str(p))
            r = r if r.returncode else git(root, "commit", "-q", "-m", f"records: {said}\n\n{TRAILER}: new", "--", str(p))
            if r.returncode:
                git(root, "reset", "-q", "--", str(p))
                p.unlink(missing_ok=True)
                raise Refused("git did not take the commit: " + (r.stderr.strip().splitlines() or ["no reason given"])[-1][:200])
            return Saved("saved", p.stem, values)
    except (Refused, lands.Refused) as e:
        return Saved("refused", "", values, tuple(str(e).split("; ")))


def take(root: Path, text: str, today: str) -> Path:
    """Write a shipped example of a type or a view into this checkout as a draft of the system's own, its comments kept; Refused
    when its name was ever given here or it does not hold. Nothing is committed: a draft is used by nothing."""
    need_packages()
    rec, day, (types, records, _) = parse_record(text), datetime.date.fromisoformat(today), load(root)
    kind = rec.get("type")
    if kind not in SCHEMAS:
        raise Refused("the example is no schema")
    name = next_id(root, types[kind], records, rec.get("id", ""))
    fields = rec | {"status": DRAFT, "created": day, "updated": day, "by": WRITERS[1]}
    if bad := rule_problems(types[kind], Record(name, kind, fields, {}, ""), ids_of(types, records), row_ids(root)) + (
            breaks(types, records, Record(name, kind, fields, {}, ""), row_ids(root)) if kind == SCHEMAS[0] else []):
        raise Refused("; ".join(bad))
    p = store(root) / kind / f"{name}.toml"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(rewritten(text, fields).encode())
    return p


def proposed(root: Path, p: Path, data: bytes, said: str) -> str:
    """One commit on a new branch from HEAD that makes the file at `p` hold `data`; the branch's name. The checkout, its index and
    `main` stay as they are."""
    branch, rel = f"records/{p.stem}-{version(data)[:8]}", p.relative_to(root).as_posix()
    with tempfile.TemporaryDirectory(prefix="dyad-records-") as d:
        env = {**dyadlib.git_env(), "GIT_INDEX_FILE": str(Path(d) / "index")}
        def run(*a: str, given: bytes | None = None) -> str:
            r = subprocess.run(["git", *a], cwd=root, input=given, capture_output=True, env=env, timeout=300)
            if r.returncode:
                raise Refused(f"git did not make the branch {branch}: " + (r.stderr.decode(errors="replace").strip().splitlines() or ["no reason given"])[-1][:200])
            return r.stdout.decode().strip()
        run("read-tree", "HEAD")
        run("update-index", "--add", "--cacheinfo", f"100644,{run('hash-object', '-w', '--stdin', given=data)},{rel}")
        commit = run("commit-tree", run("write-tree"), "-p", "HEAD", "-F", "-", given=said.encode())
        run("update-ref", f"refs/heads/{branch}", commit)
    return branch


# ---- reconciling
@dataclass(frozen=True)
class Verdict:
    """One record not yet reconciled: the bytes it is accepted as, or why it is not."""
    write: bytes | None
    said: str
    before: dict | None = None        # its fields as last accepted, None for a record made since


@dataclass(frozen=True)
class Pending:
    waiting: dict[str, Verdict]       # by path in the store
    note: str = ""                    # why the whole store was read, when it was
    blind: bool = False               # this clone's history does not reach back to what was last reconciled


def mark_of(root: Path, rev: str) -> str:
    """The commit the store's mark names at `rev`, or "" when there is none that can be read."""
    r = git(root, "show", f"{rev}:{dyadlib.instance_rel(root)}/{STORE}/{MARK_FILE}")
    try:
        sha = toml(r.stdout).get("commit", "") if r.returncode == 0 else ""
    except Refused:
        return ""
    return sha if isinstance(sha, str) and VERSION.fullmatch(sha) else ""


def outside_edits(root: Path, span: str) -> dict[str, tuple[list[tuple[str, str]], str]]:
    """{a record's path in the store: ([(commit, its UTC day), newest first], the library's commit before them or "")} over a span
    of history, for each record whose newest commit there is not the library's; its documents count as it. A merge counts where
    it differs from every parent. The mark is left out."""
    prefix, out = f"{dyadlib.instance_rel(root)}/{STORE}/", {}
    r = git(root, "log", "--topo-order", "-c", "--no-renames", "--name-status", "-z", f"--format=%x1e%H%x1f%cI%x1f%(trailers:key={TRAILER},valueonly)%x1f", span, "--", prefix)
    if r.returncode:
        raise RuntimeError("git could not read the records' history")
    for entry in r.stdout.split("\x1e")[1:]:
        sha, when, ours, rest = entry.split("\x1f", 3)
        day = datetime.datetime.fromisoformat(when).astimezone(datetime.timezone.utc).date().isoformat()
        cells = [c.strip("\n") for c in rest.split("\0") if c.strip("\n")]
        for path in dict.fromkeys(owner(p.removeprefix(prefix)) for p in cells[1::2]):
            if path == MARK_FILE:
                continue
            steps, before = out.setdefault(path, ([], ""))
            if not before:
                if ours.strip():
                    out[path] = (steps, sha)
                else:
                    steps.append((sha, day))
    return {p: v for p, v in out.items() if v[0]}


def pending(root: Path) -> Pending:
    """What the operator changed since the last reconcile and the library has not accepted, judged on the files of `root` and the
    history of its HEAD. Reads only."""
    d, rel = store(root), f"{dyadlib.instance_rel(root)}/{STORE}"
    if not d.is_dir() or git(root, "rev-parse", "-q", "--verify", "HEAD").returncode:
        return Pending({})
    mark, note, blind = mark_of(root, "HEAD"), "", False
    if mark and git(root, "merge-base", "--is-ancestor", mark, "HEAD").returncode:
        mark, note = "", "the mark names a commit this history does not hold, so every record was read"
    elif not mark:
        note = "no mark yet, so every record was read"
    if not mark and git(root, "rev-parse", "--is-shallow-repository").stdout.strip() == "true":
        note, blind = f"{note}; this clone is shallow, and what was last reconciled lies before its history (`git fetch --unshallow`)", True
    edits = outside_edits(root, f"{mark}..HEAD" if mark else "HEAD")
    if not edits:
        return Pending({}, note, blind)
    types, records, bad = load(root)
    rows, ids, out = row_ids(root), ids_of(types, records, [*(where for where, _ in bad), *edits]), {}
    def at(rev: str, path: str, t: Type) -> tuple[dict, dict] | None:
        """(the fields, the documents' texts) of a record at a commit."""
        r = git(root, "show", f"{rev}:{rel}/{path}")
        try:
            fields = parse_record(r.stdout) if r.returncode == 0 else {}
        except Refused:
            return None
        names = [v for f in t.own if f.kind == "document" and isinstance(v := fields.get(f.name), str) and DOCUMENT.fullmatch(v)]
        texts_of = {v: git(root, "show", f"{rev}:{rel}/{t.name}/{v}") for v in names}
        return (fields, {v: x.stdout for v, x in texts_of.items() if x.returncode == 0}) if fields else None
    for path, (steps, before) in sorted(edits.items(), key=lambda x: (x[0].rpartition("/")[0], len(x[0]), x[0])):
        why = [m if where == path else f"{where}: {m}" for where, m in bad if about(where, path)]
        kind, _, name = path.partition("/")
        rec, t = records.get(name.removesuffix(".toml")) if not why else None, types.get(kind)
        was = at(before or mark, path, t) if t and (before or mark) else None
        then = was[0] if was else None
        if kind in SCHEMAS and any(f and f.get("status") not in (DRAFT, ARCHIVED) for f in (then, rec.fields if rec else None)):
            continue                                                    # a schema in use came by a pull request, and the guard judges it whole
        if rec is None and not why:
            if was or before or mark and git(root, "cat-file", "-e", f"{mark}:{rel}/{path}").returncode == 0:
                out[path] = Verdict(None, "it was deleted or renamed; a record is archived, never deleted", then)
            continue                                                    # made and removed since: nothing is left to judge
        if why or t is None:
            out[path] = Verdict(None, "; ".join(why) or "its type cannot be read", then); continue
        if was and same(then, rec.fields) and {k: v.replace("\r\n", "\n") for k, v in rec.documents.items()} == was[1]:
            continue
        why = record_problems(t, rec, ids, rows) or breaks(types, records, rec, rows)
        if was:
            why += [f"`{f}` changed, which a record keeps from its making" for f in FIXED if not same(then.get(f), rec.fields.get(f))]
            a, b = then.get("status", ""), rec.fields.get("status", "")
            if not why and a != b and a in t.moves and b in t.moves and b not in t.moves[a]:
                saves = [a, *(got[0].get("status", "") for sha, _ in reversed(steps) if (got := at(sha, path, t)))]
                if any(x != y and y not in t.moves.get(x, ()) for x, y in zip(saves, saves[1:])):   # two lawful saves are two moves
                    why.append(f"the status cannot move from {a} to {b} (to {', '.join(t.moves[a]) or 'nothing'})")
        if why:
            out[path] = Verdict(None, "; ".join(why), then); continue
        stamped = rec.fields | {"updated": datetime.date.fromisoformat(steps[0][1]), "by": WRITERS[1]}
        data = (d / path).read_bytes()
        if not same(stamped, rec.fields) and "tomlkit==" + PINS["tomlkit"] not in lacking():
            data = rewritten(data.decode(), stamped).encode()
        keys = [k for k in {**(then or {}), **rec.fields} if not same((then or {}).get(k), rec.fields.get(k))]
        out[path] = Verdict(data, ", ".join([*keys, *(n for n, x in rec.documents.items() if was and was[1].get(n) != x)]) if was else "new", then)
    if any(v.write is None for v in out.values()):                      # the mark stays, so an edit that needs no byte written has nothing to wait for
        out = {path: v for path, v in out.items() if v.write is None or v.write != (d / path).read_bytes()}
    return Pending(out, note, blind)


def reconcile(repo: Path) -> tuple[int, list[str]]:
    """Land what passes of what is pending on `main`, and say what does not: (1 when some is left, the lines)."""
    lines = []
    def build(wt: Path) -> str:
        lines.clear()
        p = pending(wt)
        good = {path: v for path, v in p.waiting.items() if v.write is not None}
        left = {path: v for path, v in p.waiting.items() if v.write is None}
        lines.extend([f"not reconciled: {path}: {v.said}" for path, v in left.items()])
        if p.note and p.waiting:
            lines.append(f"note: {p.note}")
        if not good or p.blind:
            raise Nothing(f"{len(good)} would be accepted, and nothing was landed from here" if good else "")
        need_packages()
        for path, v in good.items():
            (store(wt) / path).write_bytes(v.write)
        if not left:
            (store(wt) / MARK_FILE).write_text("# The last commit at which no record was left to reconcile. Written by `dyad record reconcile`.\n"
                                               f'commit = "{git(wt, "rev-parse", "HEAD").stdout.strip()}"\n')
        lines[:0] = [f"accepted: {path}: {v.said}" for path, v in good.items()]
        return f"reconcile {len(good)} edit(s) by the operator"
    import contextlib, io
    said = io.StringIO()
    try:
        with contextlib.redirect_stdout(said):
            land(repo, build, check=lambda: None)   # `build` asks for the packages once there is something to write
    except Nothing as e:
        return (1 if lines else 0), lines + ([str(e)] if str(e) else [])
    except Refused as e:
        return 1, lines + [f"not reconciled: {e}"]
    return (1 if any(l.startswith("not reconciled") for l in lines) else 0), lines + said.getvalue().strip().splitlines()


def resume_line(root: Path) -> str | None:
    """One line for the home's read when records wait to be reconciled, None otherwise; read from this checkout, nothing written."""
    try:
        p = pending(root)
    except (RuntimeError, OSError) as e:
        return f"records: not read ({type(e).__name__})"
    left = [path for path, v in p.waiting.items() if v.write is None]
    if not p.waiting:
        return None
    return (f"records: {len(p.waiting)} edit(s) not yet reconciled"
            + (f", {len(left)} of them not acceptable as written ({', '.join(left[:3])}{', …' if len(left) > 3 else ''})" if left else "")
            + "; `dyad record reconcile`")


def shown(s) -> str:
    """An untrusted word as one short printable token."""
    return ascii(s)[:60] if isinstance(s, str) else f"a {type(s).__name__}"


# ---- the commands
def pairs(words: list[str]) -> dict[str, str]:
    out = {}
    for w in words:
        k, sep, v = w.partition("=")
        if not sep or not k or k in out:
            raise Refused(f"{shown(k)} is given twice, or is no `key=value`")
        out[k] = v
    return out


def describe_type(t: Type) -> str:
    flags = lambda f: "".join(f", {x}" for x, on in (("required", f.required), ("edit", f.edit)) if on)
    kind = lambda f: f.kind + (f" ({', '.join(f.options)})" if f.options else "")
    return "\n".join([f"{t.name}  {t.title}" + (f", extends {t.extends}" if t.extends else "") + ("" if t.status == "active" else f" ({t.status})"), *(f"  {s} -> {', '.join(to) or 'nothing'}" for s, to in t.moves.items()),
                      *(f"  {f.name}: {kind(f)}{flags(f)}; {f.label}" for f in t.own), *(f"  {s} needs {', '.join(fs)}" for s, fs in t.needs.items())])


def main(a: list[str], root: Path) -> int:
    verb = a[0] if a else ""
    if verb not in CLI_FLAGS:
        print("\n".join(dyadlib.cli_usage(("record", v)) for v in CLI_FLAGS), file=sys.stderr); return 1
    got = dyadlib.cli_parse(CLI_FLAGS[verb], a[1:])
    try:
        if empty := [f for f, v in got.values.items() if not v]:
            raise Refused(f"{empty[0]} takes a value")
        if verb == "reconcile":
            rc, lines = reconcile(root)
            print("\n".join(lines) or "nothing to reconcile")
            return rc
        if verb in ("new", "set", "type-from"):
            if len(got.pos) < (1 if verb == "type-from" else 2):
                raise Refused(dyadlib.cli_usage(("record", verb)))
            file = Path(got.pos[0]).absolute()
            given = {} if verb == "type-from" else pairs(got.pos[1:])
            def write(at: Path) -> tuple[Path | None, str]:
                if verb == "type-from":
                    return type_from(at, file, dyadlib.utc_date(), got.one("--name") or "", got.one("--area") or "")
                return (new if verb == "new" else put)(at, got.pos[0], given, dyadlib.utc_date())
            where = []
            def build(wt: Path) -> str:
                p, said = write(wt)
                where[:] = [p.relative_to(wt)]
                return said
            try:
                land(root, build)
            except Nothing as e:
                print(e); return 0
            print(where[0])
            return 0
        types, records, bad = load(root)
        bad += views_of(records, types)[1]
        if verb == "types":
            mine = [t for t in types.values() if not t.home]
            print("\n".join(map(describe_type, mine)) or f"no record type of this system's own: add one in {store(root) / SCHEMAS[0]} (example: dyad/templates/records/{SCHEMAS[0]}/)")
            for home in dict.fromkeys(t.home for t in types.values() if t.home):
                print(f"shipped by {home}: {', '.join(t.name for t in types.values() if t.home == home)}")
        else:
            late = pending(root).waiting
            want = {"type": got.pos[0] if got.pos else None, **{k: got.one(f"--{k}") for k in ("area", "status", "project")}}
            for r in records.values():
                if all(v is None or r.fields.get(k) == v for k, v in want.items()):
                    print(f"{r.id} [{r.fields.get('status', '')}] {r.fields.get('area', '')}: {r.fields.get('title', '')}"
                          + (" (not yet reconciled)" if f"{r.type}/{r.id}.toml" in late else ""))
        for where, why in bad:
            print(f"warning: {where}: {why}", file=sys.stderr)
        return 0
    except Refused as e:
        print(f"refused: {e}", file=sys.stderr)
        return 1


dyadlib.enforce(INVARIANTS, __name__)

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:], dyadlib.repo_root()))
