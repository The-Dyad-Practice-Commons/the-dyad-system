#!/usr/bin/env python3
"""The record library (Rule-16 Store; steward d-work #53): every typed record of an instance read, checked, written and
listed by one module. Kernel: Python 3.12+, Git; pydantic for the field checks and for every write.

A file of the store is front matter between two `---` lines, then an optional Markdown body, so a git-based editor can open
it as a form. `front` reads the part of YAML such editors write: one `key: value` a line, in any order, plain or quoted,
folded over several lines or not, or a list of such values. Anything else (a map in a value, an anchor, a tag, a key given
twice, an unquoted `#`) is refused by its line, never guessed at.

A **record type** is data, one file `<instance>/records/types/<type>.md`, and adds no code (form: dyad/templates/record-type.md):
  title: <words>
  statuses:  a list of `<from> -> <to>, <to>`; the first one's <from> is where a record starts
  fields:    a list of `<name> | <kind> | <required, edit or -> | <label>`; the kinds are text, number, date, yes/no,
             choice(a, b) and link or link(<type>); `edit` marks a field the operator edits in an outside editor
  rules:     a list of `<status> needs <field>, <field>`
A **typed record** is `<instance>/records/<type>/<type>-<n>.md`: the core fields (`CORE`), then the type's own. The core
fields and rules hold for every type. A type adds to them and cannot touch one: any other key or form of line, or a field
named as a core one, refuses the type. `archived` is a status of every type, reached from every other.

The core rules, which need no pydantic and run wherever the guard runs: an id is given once; a record is archived, never
deleted; a status moves as its type allows; a required field is filled; a link names something that exists; no value
holds a credential or a line break. What a field's kind demands is pydantic's. Where it is not installed, reading still
checks the rules and says what it left out, and every write is refused.

  dyad record types
  dyad record list [<type>] [--area <area>] [--status <status>] [--project <ref>]
  dyad record new <type> key=value...          `source=` is required; `by` is agent unless given
  dyad record set <id> key=value...            `key=` empties an optional field, and the body is kept
  dyad record reconcile                        accept what the operator edited in the repository
Each of the last three lands one records-only commit on `main` (Rule-3 Ledger), written in the tool's own worktree and
marked by a `Dyad-Records:` trailer.

**Reconciling.** The operator edits records in the repository itself, by any editor. Git says which: a record is not yet
reconciled while the newest commit that changed it has no such trailer, back to the mark, `<instance>/records/reconciled.md`,
which names the last commit at which nothing was left. Each is judged against what the library last wrote or the mark
holds. One that passes is written again with `updated`, the day of the edit, and `by: operator`. One that fails is named
with its reason and left as it was written, and so stays not yet reconciled. A file deleted, renamed or given another id is
such a failure. Who made a commit cannot be proven: every one without the trailer is read as the operator's.
"""
import sys
if sys.version_info < (3, 12):
    sys.exit("typed_records.py: Python 3.12+ required")
import json, re, subprocess, unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dyadlib

STORE, TYPES, MARK_FILE = dyadlib.RECORDS, dyadlib.RECORD_TYPES, dyadlib.RECORDS_MARK   # under the instance, beside d-work and never in it
TRAILER = "Dyad-Records"              # on every commit the library lands: what it lacks is an edit from outside
MARK = "---"
NAME = re.compile(r"[a-z][a-z0-9-]{0,39}")
ID = re.compile(r"([a-z][a-z0-9-]{0,39})-([1-9][0-9]{0,8})")
ROW = re.compile(r"#([1-9][0-9]{0,8})")
KEY = re.compile(r"([A-Za-z_][A-Za-z0-9_-]{0,79}):(?:[ \t]+(.*))?")
KINDS = ("text", "number", "date", "yes/no", "choice", "link")
KIND = re.compile(r"(text|number|date|yes/no|link|choice)(?:\(([^()]*)\))?")
FLAGS = ("required", "edit")
TYPE_KEYS = ("title", "statuses", "fields", "rules")
ARCHIVED = "archived"
WRITERS = ("agent", "operator")
SOURCES = ("prompt", "edit", "document")
TEXT_MAX, BODY_MAX = 4000, 200_000    # characters
YES_NO = {"true": "yes", "false": "no"}                       # how a form editor writes a tick, and how it is stored
NULLS = ("", "~", "null")
NOT_PLAIN = frozenset({"true", "false", "yes", "no", "on", "off", "y", "n", "null"})   # a plain word some YAML reader takes for another type
PLAIN = re.compile(r"[A-Za-z](?:[A-Za-z0-9 _.,/()+-]*[A-Za-z0-9_.)+-])?")              # what `scalar` leaves unquoted
DAY_TIME = re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2})[T ]00:00(?::00(?:\.0+)?)?(?:Z|[+-]00:00)?")   # a date an editor stored as midnight
ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "0": "\0", '"': '"', "\\": "\\", "/": "/", " ": " ", "N": "\x85", "_": "\xa0", "L": "\u2028", "P": "\u2029"}
PASSWORD = ("password", re.compile(r"(?i)\bpass(?:word|wd|phrase|code)\s*[:=]\s*\S"))   # beside provenance.FAIL_SHAPES, which hold the tokens


@dataclass(frozen=True)
class Field:
    name: str
    kind: str
    options: tuple[str, ...] = ()     # a choice's values, or the one type a link may name
    required: bool = False
    edit: bool = False                # whether an outside editor offers it for editing
    label: str = ""


@dataclass(frozen=True)
class Type:
    name: str
    title: str
    first: str                        # the status a new record starts in
    moves: dict[str, tuple[str, ...]]
    own: tuple[Field, ...]
    needs: dict[str, tuple[str, ...]]

    @property
    def fields(self) -> tuple[Field, ...]:
        return CORE + self.own


@dataclass(frozen=True)
class Record:
    id: str
    type: str
    fields: dict[str, str]            # the filled fields; `refs` is its references, one space between
    body: str


CORE = (Field("id", "text", required=True, label="Id"), Field("type", "text", required=True, label="Type"),
        Field("title", "text", required=True, edit=True, label="Title"), Field("status", "text", required=True, edit=True, label="Status"),
        Field("area", "text", required=True, edit=True, label="Area"), Field("created", "date", required=True, label="Created"),
        Field("updated", "date", required=True, label="Updated"), Field("by", "choice", WRITERS, True, label="Last changed by"),
        Field("source", "text", required=True, label="Came from"), Field("project", "text", edit=True, label="Project"),
        Field("refs", "text", edit=True, label="Related"))
FIELDS = tuple(f.name for f in CORE)
RESERVED = (*FIELDS, "body")                          # `body`: what form editors call the text under the front matter
FIXED = ("id", "type", "created", "source")           # of the record's making: never changed after
DERIVED = ("id", "type", "created", "updated")        # written by the library, never given
CLI_FLAGS = dyadlib.cli_forms("record")
INVARIANTS = [   # crafts/syseng/rules/invariants.md
    ("fixed-and-derived-are-core", lambda: set(FIXED) | set(DERIVED) <= set(FIELDS)),
    ("no-fixed-or-derived-field-is-edited", lambda: not {f.name for f in CORE if f.edit} & (set(FIXED) | set(DERIVED))),
    ("optional-core-fields-are-two", lambda: [f.name for f in CORE if not f.required] == ["project", "refs"]),
    ("core-kinds-known", lambda: {f.kind for f in CORE} <= set(KINDS)),
    ("types-is-no-type-id", lambda: not ID.fullmatch(TYPES)),
]


class Refused(ValueError):
    """What stops a write or a read, in words that never repeat an untrusted value."""


class Nothing(Exception):
    """A landing that has nothing to write."""


# ---- the file's form
def _quoted(s: str, n: int) -> str:
    """The value of a whole quoted scalar."""
    if s[0] == "'":
        if not re.fullmatch(r"'(?:[^']|'')*'", s):
            raise Refused(f"line {n}: a quote is not closed, or text follows it")
        return s[1:-1].replace("''", "'")
    if not re.fullmatch(r'"(?:[^"\\]|\\.)*"', s):
        raise Refused(f"line {n}: a quote is not closed, or text follows it")
    def one(m: re.Match) -> str:
        if m.group(1):
            code = int(m.group(1)[1:], 16)
            if code > 0x10FFFF:
                raise Refused(f"line {n}: no such character")
            return chr(code)
        if m.group(2) not in ESCAPES:
            raise Refused(f"line {n}: an escape this reader does not know")
        return ESCAPES[m.group(2)]
    got = re.sub(r"\\(?:(x[0-9A-Fa-f]{2}|u[0-9A-Fa-f]{4}|U[0-9A-Fa-f]{8})|(.))", one, s[1:-1])
    return got.encode("utf-16", "surrogatepass").decode("utf-16", "replace")     # a pair JSON writes as two escapes is one character


def _value(s: str, n: int) -> str:
    """One scalar as its text. A plain one that YAML reads as something else than its own text is refused."""
    s = s.strip()
    if s[:1] in ("'", '"'):
        return _quoted(s, n)
    if s in NULLS:
        return ""
    if s[0] in "#&*!%@`{}[]|>,?" or s in ("-", MARK) or s.startswith(("- ", "? ")) or " #" in s or "\t#" in s or ": " in s or s.endswith(":"):
        raise Refused(f"line {n}: quote this value, or write it as one plain value or one list")
    return s


def _items(s: str, n: int) -> list[str]:
    """A list written on one line, `[a, "b"]`."""
    if not s.endswith("]"):
        raise Refused(f"line {n}: a list is not closed")
    inner = s[1:-1].strip()
    part = r"""(?:'(?:[^']|'')*'|"(?:[^"\\]|\\.)*"|[^,'"\[\]{}]+)"""
    if inner and not re.fullmatch(rf"{part}(?:\s*,\s*{part})*\s*,?", inner):
        raise Refused(f"line {n}: a list holds plain or quoted values only")
    return [_value(x, n) for x in re.findall(part, inner) if x.strip()]


def front(text: str) -> tuple[dict[str, str | list[str]], str]:
    """(front matter, body) of one file; Refused by line for what is not the form. Lines are split on the newline alone:
    `splitlines` also breaks at characters a value must not hold, which is how one value could pass for a second field."""
    lines = text.removeprefix("\ufeff").replace("\r\n", "\n").split("\n")
    end = next((i for i, l in enumerate(lines[1:], 1) if l.rstrip() == MARK), None)
    if lines[0].rstrip() != MARK or end is None:
        raise Refused(f"it does not open with front matter between two `{MARK}` lines")
    out, i = {}, 1
    while i < end:
        line, n = lines[i], i + 1
        i += 1
        if not line.strip() or line.startswith("#"):
            continue
        m = KEY.fullmatch(line.rstrip())
        if not m:
            raise Refused(f"line {n} is no `key: value` line")
        key, v, more = m.group(1), (m.group(2) or "").strip(), []
        if key in out:
            raise Refused(f"line {n}: `{key}` is given twice")
        listed = lambda l: re.fullmatch(r"\s*-(?:\s.*)?", l)
        while i < end and (lines[i][:1] in (" ", "\t") or not lines[i].strip() or not v and listed(lines[i])):
            more.append(lines[i]); i += 1
        while more and not more[-1].strip():
            more.pop()
        if re.fullmatch(r"[>|][+-]?", v):                                 # a folded or kept block; a kept break is refused with the value
            out[key] = (" " if v[0] == ">" else "\n").join(l.strip() for l in more)
        elif not v and more and listed(more[0]):
            if not all(map(listed, more)):
                raise Refused(f"line {n}: a list holds plain or quoted values only, one on each line")
            out[key] = [_value(l.strip()[1:], n + 1 + k) for k, l in enumerate(more)]
        else:
            if any(not l.strip() or re.match(r"\s*#", l) for l in more) or v.endswith("\\"):
                raise Refused(f"line {n}: a value goes on over a line this reader does not fold")
            if more and (not v or v[0] not in "'\""):                     # an indented `key: value` is a map, not a folded text
                for k, l in enumerate(more):
                    _value(l, n + 1 + k)
            whole = " ".join([v, *(l.strip() for l in more)]).strip()
            out[key] = _items(whole, n) if whole.startswith("[") else _value(whole, n)
    return out, "\n".join(lines[end + 1:])


def scalar(v: str, kind: str = "text") -> str:
    """A value as YAML that reads back as the same text under any reader, and as the type a form editor expects."""
    if kind == "yes/no":
        return "true" if v == "yes" else "false"
    if kind in ("number", "date") or PLAIN.fullmatch(v) and v.lower() not in NOT_PLAIN and "  " not in v:
        return v
    return json.dumps(v, ensure_ascii=False)


def render(t: Type, fields: dict[str, str], body: str = "") -> str:
    out = [MARK]
    for f in t.fields:
        if not (v := fields.get(f.name)):
            continue
        out += [f"{f.name}:", *(f"  - {scalar(x)}" for x in v.split())] if f.name == "refs" else [f"{f.name}: {scalar(v, f.kind)}"]
    return "\n".join([*out, MARK, ""]) + body


# ---- reading
def store(root: Path) -> Path:
    return dyadlib.instance(root) / STORE


def parse_type(name: str, text: str) -> Type:
    """The type a file's text states; Refused names everything that is wrong."""
    got, _ = front(text)
    bad, moves, own, needs = [], {}, [], {}
    words = lambda s: tuple(w.strip() for w in s.split(",") if w.strip())
    if not NAME.fullmatch(name) or name == TYPES:
        bad.append(f"a type's name is lower-case letters, digits and hyphens, at most 40, and not `{TYPES}`")
    if set(got) - set(TYPE_KEYS):
        bad.append(f"a type file holds {', '.join(TYPE_KEYS)} and no other key (it adds fields and rules, and drops none)")
    title = got.get("title", "")
    if not title or not isinstance(title, str):
        bad.append("it has no `title`")
    lists = {k: got.get(k) or [] for k in TYPE_KEYS[1:]}
    bad += [f"`{k}` is not a list" for k, v in lists.items() if not isinstance(v, list)]
    lists = {k: v if isinstance(v, list) else [] for k, v in lists.items()}
    for n, v in enumerate(lists["statuses"], 1):
        if (m := re.fullmatch(r"(\S+)\s*->\s*(.*)", v)) and m.group(1) not in moves:
            moves[m.group(1)] = words(m.group(2))
        else:
            bad.append(f"status {n} is not `<from> -> <to>, <to>`, or its <from> is given twice")
    for n, v in enumerate(lists["fields"], 1):
        cells = [c.strip() for c in v.split("|")]
        m = KIND.fullmatch(cells[1]) if len(cells) == 4 else None
        if not m:
            bad.append(f"field {n} is not `<name> | <kind> | <required, edit or -> | <label>` with a kind this library has"); continue
        fname, flags, label = cells[0], () if cells[2] == "-" else words(cells[2]), cells[3]
        kind, opts = m.group(1), words(m.group(2) or "")
        if not NAME.fullmatch(fname):
            bad.append(f"field {n}: a name is lower-case letters, digits and hyphens")
        elif fname in RESERVED:
            bad.append(f"field {n}: `{fname}` is a core field, which a type cannot change")
        elif fname in {f.name for f in own}:
            bad.append(f"field {n}: `{fname}` is named twice")
        if bool(opts) != (kind == "choice") and kind != "link" or len(opts) > 1 and kind != "choice":
            bad.append(f"field {n}: only a choice lists values, and a link names one type at most")
        if set(flags) - set(FLAGS):
            bad.append(f"field {n}: its third part is `required`, `edit`, both or `-`")
        own.append(Field(fname, kind, opts, "required" in flags, "edit" in flags, label or fname))
    for n, v in enumerate(lists["rules"], 1):
        if m := re.fullmatch(r"(\S+) needs (.+)", v):
            needs[m.group(1)] = needs.get(m.group(1), ()) + words(m.group(2))
        else:
            bad.append(f"rule {n} is not `<status> needs <field>, <field>`")
    first = next(iter(moves), "")
    if first in ("", ARCHIVED):
        bad.append("it names no status to start in")
    for s in [s for to in moves.values() for s in to]:
        moves.setdefault(s, ())
    moves = {s: to if s == ARCHIVED or ARCHIVED in to else (*to, ARCHIVED) for s, to in moves.items()}
    moves.setdefault(ARCHIVED, ())
    if any(not NAME.fullmatch(s) for s in moves):
        bad.append("a status is lower-case letters, digits and hyphens")
    known = {*FIELDS, *(f.name for f in own)}
    if any(s not in moves or not fs or set(fs) - known for s, fs in needs.items()):
        bad.append("a rule names a status or a field the type does not have")
    if what := secret(text):
        bad.append(f"it holds a {what}")
    if bad:
        raise Refused("; ".join(bad))
    return Type(name, title, first, moves, tuple(own), needs)


def parse_record(text: str) -> tuple[dict[str, str | list[str]], str]:
    """(filled fields as stored, body). `refs` may be a list, and is one string here; `settle` reads the other kinds."""
    got, body = front(text)
    refs = got.get("refs")
    if isinstance(refs, list):
        got["refs"] = " ".join(x for r in refs for x in r.split())
    if several := [k for k, v in got.items() if isinstance(v, list)]:
        raise Refused(f"`{several[0]}` holds a list; only `refs` does")
    return {k: v.strip() for k, v in got.items() if v.strip()}, body


def settle(t: Type, fields: dict[str, str]) -> dict[str, str]:
    """The fields with the spellings of a form editor read as the library's own: a tick, and a date kept as midnight."""
    kind = {f.name: f.kind for f in t.fields}
    read = {"yes/no": lambda v: YES_NO.get(v, v), "date": lambda v: m.group(1) if (m := DAY_TIME.fullmatch(v)) else v}
    return {k: read.get(kind.get(k), str)(v) for k, v in fields.items()}


def load(root: Path) -> tuple[dict[str, Type], dict[str, Record], list[tuple[str, str]]]:
    """(types by name, records by id, what could not be read: its path in the store and why). What a problem concerns is
    left out."""
    d, types, records, bad = store(root), {}, {}, []
    if not d.is_dir():
        return types, records, bad
    def files(where: Path):
        for p in sorted(where.iterdir(), key=lambda p: (len(p.name), p.name)):
            rel = p.relative_to(d).as_posix()
            if p.is_symlink() or not p.is_file() or p.suffix != ".md":
                bad.append((rel, "not a record file (`<name>.md`, never a link)")); continue
            try:
                text = p.read_bytes().decode()
            except (OSError, UnicodeDecodeError):
                bad.append((rel, "not readable as UTF-8 text")); continue
            yield p, rel, text
    if (d / TYPES).is_dir() and not (d / TYPES).is_symlink():
        for p, rel, text in files(d / TYPES):
            try:
                types[p.stem] = parse_type(p.stem, text)
            except Refused as e:
                bad.append((rel, str(e)))
    for t in types.values():
        bad += [(f"{TYPES}/{t.name}.md", f"field `{f.name}` links to the type `{f.options[0]}`, which does not exist")
                for f in t.own if f.kind == "link" and f.options and f.options[0] not in types]
    for sub in sorted(d.iterdir()):
        if sub.name == TYPES and not sub.is_symlink() or sub.name == MARK_FILE and sub.is_file() and not sub.is_symlink():
            continue
        if sub.is_symlink() or not sub.is_dir() or sub.name not in types:
            bad.append((sub.name, "no record type of that name can be read")); continue
        for p, rel, text in files(sub):
            try:
                fields, body = parse_record(text)
            except Refused as e:
                bad.append((rel, str(e))); continue
            m = ID.fullmatch(p.stem)
            if not m or m.group(1) != sub.name or fields.get("id") != p.stem or fields.get("type") != sub.name:
                bad.append((rel, "its name, `id` and `type` differ (`<type>/<type>-<n>.md`)")); continue
            records[p.stem] = Record(p.stem, sub.name, settle(types[sub.name], fields), body)
    return types, records, bad


# ---- the checks
def secret(text: str) -> str | None:
    """The credential shape `text` holds, by its name alone: the provenance guard's shapes and a written password."""
    shapes = [*dyadlib.load_guard("agent", "provenance").FAIL_SHAPES, PASSWORD]
    return next((name for name, pat in shapes if pat.search(text)), None)


def one_line(v: str) -> bool:
    """No character that breaks a line or steers a terminal, and none that is not text."""
    return not any(unicodedata.category(c) in ("Cc", "Cs", "Zl", "Zp") for c in v)


def rule_problems(t: Type, fields: dict[str, str], records, rows, body: str = "") -> list[str]:
    """The core rules and the type's own over one record. `records`: every id that exists. `rows`: every d-work id."""
    bad, known = [], {f.name: f for f in t.fields}
    bad += ["it holds a field its type does not have"] if set(fields) - set(known) else []
    bad += [f"`{f.name}` is required and empty" for f in t.fields if f.required and not fields.get(f.name)]
    status = fields.get("status", "")
    if status and status not in t.moves:
        bad.append(f"`status` is none of {', '.join(t.moves)}")
    bad += [f"`{f}` must be filled when the status is {status}" for f in t.needs.get(status, ()) if not fields.get(f)]
    if fields.get("by") and fields["by"] not in WRITERS:
        bad.append(f"`by` is none of {', '.join(WRITERS)}")
    if fields.get("source") and fields["source"].split()[0] not in SOURCES:
        bad.append("`source` starts with prompt, edit or document, then says which")
    for name, v in fields.items():
        if name in known and not one_line(v):
            bad.append(f"`{name}` holds a line break or a control character")
        if name in known and (what := secret(v)):
            bad.append(f"`{name}` holds a {what}")
    if what := secret(body):
        bad.append(f"its text holds a {what}")
    if len(body) > BODY_MAX or not one_line(body.translate({9: " ", 10: " "})):
        bad.append(f"its text holds a control character, or over {BODY_MAX} characters")
    def exists(ref: str) -> bool:
        m = ROW.fullmatch(ref)
        return int(m.group(1)) in rows if m else ref in records
    bad += [f"`{k}` names something that does not exist (a record's id, or `#<n>` for a row of work)"
            for k in ("project", "refs") if fields.get(k) and not all(map(exists, fields[k].split()))]
    if len(fields.get("project", "").split()) > 1:
        bad.append("`project` names one thing")
    for f in t.own:
        if f.kind == "link" and (v := fields.get(f.name)):
            if v not in records or f.options and ID.fullmatch(v).group(1) != f.options[0]:
                bad.append(f"`{f.name}` links to no {f.options[0] if f.options else 'record'} that exists")
    return bad


def has_pydantic() -> bool:
    try:
        import pydantic   # the kernel's data-model package (Rule-14 property 2)
    except ImportError:
        return False
    return bool(pydantic.VERSION)


@lru_cache(maxsize=None)
def _model(name: str, fields: tuple[Field, ...]):
    """A pydantic model of one type, each field checked by its kind and known by its place, so no field's name meets one
    of pydantic's own."""
    import datetime
    from typing import Annotated, Literal
    from pydantic import AfterValidator, StringConstraints, create_model
    day = lambda v: datetime.date.fromisoformat(v).isoformat()
    of = {"text": Annotated[str, StringConstraints(min_length=1, max_length=TEXT_MAX)],
          "number": Annotated[str, StringConstraints(pattern=r"^-?[0-9]{1,15}(\.[0-9]{1,9})?$")],
          "date": Annotated[str, StringConstraints(pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$"), AfterValidator(day)],
          "yes/no": Literal["yes", "no"], "link": Annotated[str, StringConstraints(pattern=f"^{ID.pattern}$")]}
    return create_model(name, **{f"f{i}": (Literal[f.options] if f.kind == "choice" else of[f.kind], None) for i, f in enumerate(fields)})


SAYS = {"text": f"1 to {TEXT_MAX} characters", "number": "a number, as 12 or 1.5", "date": "a date, as 2027-01-31",
        "yes/no": "yes or no", "link": "a record's id", "choice": "one of its choices"}


def kind_problems(t: Type, fields: dict[str, str]) -> list[str]:
    """What pydantic finds: a filled field whose value is not of its kind. An empty required one is a core rule's."""
    from pydantic import ValidationError
    try:
        _model(t.name, t.fields).model_validate({f"f{i}": fields[f.name] for i, f in enumerate(t.fields) if fields.get(f.name)})
    except ValidationError as e:
        wrong = sorted({int(err["loc"][0][1:]) for err in e.errors(include_input=False, include_url=False)})
        return [f"`{f.name}` is not {SAYS[f.kind]}" + (f" ({', '.join(f.options)})" if f.kind == "choice" else "") for f in map(t.fields.__getitem__, wrong)]
    return []


def row_ids(root: Path) -> set[int]:
    return {r.id for r in dyadlib.read_rows(root)} if dyadlib.rows_dir(root).is_dir() else set()


def record_problems(t: Type, r: Record, records, rows) -> list[str]:
    """Everything wrong with one record; its fields against their kinds only where pydantic is installed."""
    return rule_problems(t, r.fields, records, rows, r.body) + (kind_problems(t, r.fields) if has_pydantic() else [])


def ids_of(records, paths) -> set[str]:
    """Every id a link may name: the records read, and the files of `paths` that are there or were, so that one broken or
    deleted file is that file's problem alone and not that of each record naming it."""
    return {*records, *(s for s in (Path(p).stem for p in paths) if ID.fullmatch(s))}


def check_store(root: Path, waiting=()) -> list[tuple[str, str]]:
    """Every problem of the store, its path in the store and why; `warning:` leads what could not be checked. `waiting`: the
    paths not yet reconciled, whose ids still exist."""
    types, records, bad = load(root)
    rows, ids = row_ids(root), ids_of(records, [*(where for where, _ in bad), *waiting])
    bad += [(f"{r.type}/{r.id}.md", m) for r in records.values() for m in record_problems(types[r.type], r, ids, rows)]
    if records and not has_pydantic():
        bad.append(("", "warning: pydantic is not installed, so no field was checked against its kind; the core rules were"))
    return bad


# ---- writing
def need_pydantic() -> None:
    if not has_pydantic():
        raise Refused("pydantic is not installed, and no record is written unchecked (Rule-14 property 2, the kernel)")


def edited(t: Type, rec: Record, changes: dict[str, str], records, rows, today: str) -> dict[str, str] | None:
    """The record's fields after `changes` ("" empties one), or None when they change nothing; Refused with every reason."""
    may = {f.name for f in t.fields}
    bad = ["it sets a field its type does not have"] if set(changes) - may else []
    bad += [f"`{k}` is not edited after a record is made" for k in changes if k in FIXED or k in DERIVED]
    if bad:
        raise Refused("; ".join(bad))
    new = {**rec.fields, **settle(t, {k: " ".join(v.split()) if k == "refs" else v.strip() for k, v in changes.items()})}
    new = {k: v for k, v in new.items() if v}
    if new == rec.fields:
        return None
    was, now = rec.fields.get("status", ""), new.get("status", "")
    if now != was and was in t.moves and now in t.moves and now not in t.moves[was]:
        bad.append(f"the status cannot move from {was} to {now} (to {', '.join(t.moves[was]) or 'nothing'})")
    new |= {"updated": today, "by": changes.get("by") or WRITERS[0]}
    bad += rule_problems(t, new, records, rows, rec.body) + kind_problems(t, new)
    if bad:
        raise Refused("; ".join(bad))
    return new


def write(root: Path, t: Type, fields: dict[str, str], body: str = "") -> Path:
    p = store(root) / t.name / f"{fields['id']}.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(render(t, fields, body).encode())
    return p


def git(root: Path, *a: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *a], cwd=root, capture_output=True, text=True, env=dyadlib.git_env(), timeout=300)


def next_id(root: Path, t: Type, records) -> str:
    """One past every id of the type this clone knows of: in this checkout, and ever added on any branch, `origin`'s
    fetched first. So the id of a record on an unmerged or dropped branch is not given again."""
    if git(root, "remote", "get-url", "origin").returncode == 0 and git(root, "fetch", "-q", "origin").returncode:
        print("warning: origin could not be fetched; the id is the next one this clone knows of", file=sys.stderr)
    where = store(root) / t.name
    seen = git(root, "log", "--all", "--format=", "--name-only", "--diff-filter=A", "--", str(where)).stdout.split("\n")
    here = [p.stem for p in where.glob("*.md")]                # a file that cannot be read keeps its id too
    ids = [m for s in [*(Path(p).stem for p in seen), *here, *records] if (m := ID.fullmatch(s)) and m.group(1) == t.name]
    return f"{t.name}-{max((int(m.group(2)) for m in ids), default=0) + 1}"


def new(root: Path, kind: str, given: dict[str, str], today: str) -> tuple[Path, str]:
    """(the file written under `root`, what was done)."""
    types, records, _ = load(root)
    if kind not in types:
        raise Refused(f"no record type {shown(kind)} can be read; `dyad record types` lists them")
    t = types[kind]
    if set(given) & set(DERIVED) or set(given) - {f.name for f in t.fields}:
        raise Refused(f"a new {kind} takes {', '.join(f.name for f in t.fields if f.name not in DERIVED)}")
    fields = {"status": t.first, "by": WRITERS[0], **{k: " ".join(v.split()) if k == "refs" else v.strip() for k, v in given.items() if v.strip()},
              "type": kind, "created": today, "updated": today}
    fields = settle(t, fields)
    if bad := rule_problems(t, {**fields, "id": "-"}, records, row_ids(root)) + kind_problems(t, fields):
        raise Refused("; ".join(bad))
    rid = next_id(root, t, records)
    return write(root, t, {**fields, "id": rid}), f"new {rid}"


def put(root: Path, rid: str, changes: dict[str, str], today: str) -> tuple[Path, str]:
    types, records, _ = load(root)
    if rid not in records:
        raise Refused(f"no record {shown(rid)} can be read")
    rec = records[rid]
    if f"{rec.type}/{rid}.md" in pending(root).waiting:
        raise Refused(f"{rid} holds an edit not yet reconciled; run `dyad record reconcile` first")
    fields = edited(types[rec.type], rec, changes, records, row_ids(root), today)
    if fields is None:
        raise Nothing(f"{rid}: nothing changed")
    return write(root, types[rec.type], fields, rec.body), f"set {rid}: {', '.join(k for k in changes)}"


def land(repo: Path, build) -> None:
    """Land what `build(worktree)` writes, its words the commit's subject, as one records-only commit on `main`. Refused or
    Nothing leaves `main` as it was."""
    need_pydantic()
    lander = dyadlib.load_module(dyadlib.PKG / "scripts" / "land.py", "dyad_records_land")
    inst = dyadlib.instance_rel(repo)
    if inst is None:
        raise Refused("the instance lies outside this work tree")
    def one(wt: Path):
        words = build(wt)
        return lander.written(wt), f"records: {words}\n\n{TRAILER}: {words.split()[0]}", ""
    try:
        lander.land(repo, inst, None, one, "dyad record", prefix=f"{inst}/{STORE}/", kind="records-only")
    except lander.Refused as e:
        raise Refused(str(e)) from None


# ---- reconciling
@dataclass(frozen=True)
class Verdict:
    """One record not yet reconciled: the bytes it is accepted as, or why it is not."""
    write: bytes | None
    said: str


@dataclass(frozen=True)
class Pending:
    waiting: dict[str, Verdict]       # by path in the store
    note: str = ""                    # why the whole store was read, when it was
    blind: bool = False               # this clone's history does not reach back to what was last reconciled


def mark_of(root: Path, rev: str) -> str:
    """The commit the store's mark names at `rev`, or "" when there is none that can be read."""
    r = git(root, "show", f"{rev}:{dyadlib.instance_rel(root)}/{STORE}/{MARK_FILE}")
    try:
        sha = front(r.stdout)[0].get("commit", "") if r.returncode == 0 else ""
    except Refused:
        return ""
    return sha if isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{40}", sha) else ""


def outside_edits(root: Path, span: str) -> dict[str, tuple[list[tuple[str, str]], str]]:
    """{path in the store: ([(commit, its UTC day), newest first], the library's commit before them or "")} over a span of
    history, for each path whose newest commit there is not the library's. A merge counts where it differs from every
    parent. The types and the mark are left out."""
    import datetime
    prefix, out = f"{dyadlib.instance_rel(root)}/{STORE}/", {}
    r = git(root, "log", "--topo-order", "-c", "--no-renames", "--name-status", "-z", f"--format=%x1e%H%x1f%cI%x1f%(trailers:key={TRAILER},valueonly)%x1f", span, "--", prefix)
    if r.returncode:
        raise RuntimeError("git could not read the records' history")
    for entry in r.stdout.split("\x1e")[1:]:
        sha, when, ours, rest = entry.split("\x1f", 3)
        day = datetime.datetime.fromisoformat(when).astimezone(datetime.timezone.utc).date().isoformat()
        cells = [c.strip("\n") for c in rest.split("\0") if c.strip("\n")]
        for path in cells[1::2]:
            path = path.removeprefix(prefix)
            if path.startswith(f"{TYPES}/") or path == MARK_FILE:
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
    rows, ids, out = row_ids(root), ids_of(records, [*(where for where, _ in bad), *edits]), {}
    def at(rev: str, path: str, t: Type) -> dict[str, str] | None:
        r = git(root, "show", f"{rev}:{rel}/{path}")
        try:
            fields, body = parse_record(r.stdout) if r.returncode == 0 else ({}, "")
        except Refused:
            return None
        return settle(t, fields) | {"": body} if fields else None      # "" holds the body, which is no field
    for path, (steps, before) in sorted(edits.items(), key=lambda x: (x[0].rpartition("/")[0], len(x[0]), x[0])):
        why = [m for where, m in bad if path == where or path.startswith(f"{where}/")]
        kind, _, name = path.partition("/")
        rec, t = records.get(name.removesuffix(".md")) if not why else None, types.get(kind)
        was = at(before or mark, path, t) if t and (before or mark) else None
        if rec is None and not why:
            if was or before or mark and git(root, "cat-file", "-e", f"{mark}:{rel}/{path}").returncode == 0:
                out[path] = Verdict(None, "it was deleted or renamed; a record is archived, never deleted")
            continue                                                    # made and removed since: nothing is left to judge
        if why or t is None:
            out[path] = Verdict(None, "; ".join(why) or "its type cannot be read"); continue
        now = rec.fields | {"": rec.body}
        if was == now:
            continue
        why = record_problems(t, rec, ids, rows)
        if was:
            why += [f"`{f}` changed, which a record keeps from its making" for f in FIXED if was.get(f) != now.get(f)]
            a, b = was.get("status", ""), now.get("status", "")
            if a != b and a in t.moves and b in t.moves and b not in t.moves[a]:
                path_of = [a, *(got.get("status", "") for sha, _ in reversed(steps) if (got := at(sha, path, t)))]
                if any(x != y and y not in t.moves.get(x, ()) for x, y in zip(path_of, path_of[1:])):   # two lawful saves are two moves
                    why.append(f"the status cannot move from {a} to {b} (to {', '.join(t.moves[a]) or 'nothing'})")
        if why:
            out[path] = Verdict(None, "; ".join(why)); continue
        data = render(t, rec.fields | {"updated": steps[0][1], "by": WRITERS[1]}, rec.body).encode()
        keys = [k or "text" for k in {**(was or {}), **now} if (was or {}).get(k, "") != now.get(k, "")]
        out[path] = Verdict(data, ", ".join(keys) if was else "new")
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
        need_pydantic()
        for path, v in good.items():
            (store(wt) / path).write_bytes(v.write)
        if not left:
            (store(wt) / MARK_FILE).write_text(f"{MARK}\ncommit: {git(wt, 'rev-parse', 'HEAD').stdout.strip()}\n{MARK}\n"
                                               "The last commit at which no record was left to reconcile. Written by `dyad record reconcile`.\n")
        lines[:0] = [f"accepted: {path}: {v.said}" for path, v in good.items()]
        return f"reconcile {len(good)} edit(s) by the operator"
    import contextlib, io
    said = io.StringIO()
    try:
        with contextlib.redirect_stdout(said):
            land(repo, build)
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
    flags = lambda f: ", ".join(x for x, on in (("required", f.required), ("edit", f.edit)) if on) or "-"
    kind = lambda f: f.kind + (f"({', '.join(f.options)})" if f.options else "")
    return "\n".join([f"{t.name}  {t.title}", *(f"  {s} -> {', '.join(to) or 'nothing'}" for s, to in t.moves.items()),
                      *(f"  {f.name} | {kind(f)} | {flags(f)} | {f.label}" for f in t.own), *(f"  {s} needs {', '.join(fs)}" for s, fs in t.needs.items())])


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
        if verb in ("new", "set"):
            if len(got.pos) < 2:
                raise Refused(dyadlib.cli_usage(("record", verb)))
            given, where = pairs(got.pos[1:]), []
            def build(wt: Path) -> str:
                p, words = (new if verb == "new" else put)(wt, got.pos[0], given, dyadlib.utc_date())
                where[:] = [p.relative_to(wt)]
                return words
            try:
                land(root, build)
            except Nothing as e:
                print(e); return 0
            print(where[0])
            return 0
        types, records, bad = load(root)
        if verb == "types":
            print("\n".join(describe_type(t) for t in types.values()) or f"no record type: add one in {store(root) / TYPES} (form: dyad/templates/record-type.md)")
        else:
            late = pending(root).waiting
            want = {"type": got.pos[0] if got.pos else None, **{k: got.one(f"--{k}") for k in ("area", "status", "project")}}
            for r in records.values():
                if all(v is None or r.fields.get(k) == v for k, v in want.items()):
                    print(f"{r.id} [{r.fields.get('status', '')}] {r.fields.get('area', '')}: {r.fields.get('title', '')}"
                          + (" (not yet reconciled)" if f"{r.type}/{r.id}.md" in late else ""))
        for where, why in bad:
            print(f"warning: {where}: {why}", file=sys.stderr)
        return 0
    except Refused as e:
        print(f"refused: {e}", file=sys.stderr)
        return 1


dyadlib.enforce(INVARIANTS, __name__)

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:], dyadlib.repo_root()))
