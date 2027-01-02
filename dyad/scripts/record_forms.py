#!/usr/bin/env python3
"""Forms for typed records (dyad/templates/surface.md names who may save): a record's type, and the view in use, as HTML controls, and
what a form sent back as the changes the record library is given. Kernel: Python 3.12+. It writes nothing and checks nothing of a
record: `typed_records.save` and `make` do both. A field the type or the view closes is shown as text and is no control.

A form sends each open field twice, `f.<name>` as typed and `was.<name>` as it was when the form was opened, so a field the operator did not
touch is never a change, and never undoes another's. A list is one item on each line, since an item may hold a comma.
"""
import sys
if sys.version_info < (3, 12):
    sys.exit("record_forms.py: Python 3.12+ required")
import html, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dyadlib
import typed_records as lib

TYPED, WAS = "f.", "was."
NO_CONTROL = ("table",)                 # a kind no form edits: its file does
AT_MAKING = {"id", "type", "created", "updated", "by"}      # what a new record is never asked
INVARIANTS = [("kinds-with-no-control-are-kinds", lambda: set(NO_CONTROL) <= set(lib.KINDS)),   # crafts/syseng/rules/invariants.md
              ("what-is-never-asked-is-core", lambda: AT_MAKING <= set(lib.FIELDS))]
dyadlib.enforce(INVARIANTS, __name__)
e = html.escape


def words(f: lib.Field, v) -> str:
    """A value as its control shows it."""
    return "\n".join(map(str, v)) if isinstance(v, list) else lib.text_of(v)


def plain(s: str) -> str:
    """Text as a form sends it, with one kind of line end and none at its ends."""
    return s.replace("\r\n", "\n").replace("\r", "\n").strip("\n")


def given(f: lib.Field, s: str):
    """What the library is given for one field: a list as its items, any other text as it was typed."""
    return [x.strip() for x in plain(s).split("\n") if x.strip()] if f.kind == "list" else plain(s)


def shown(t: lib.Type, view: lib.View | None) -> tuple[lib.Field, ...]:
    """The fields a form shows, in its order, each open only where the type and the view both open it."""
    return lib.view_fields(view, t) if view else t.fields


def is_open(f: lib.Field) -> bool:
    return f.edit and f.kind not in NO_CONTROL


def asked(t: lib.Type) -> tuple[lib.Field, ...]:
    """The fields a new record is asked: all but what the library writes, the required ones first."""
    return tuple(sorted((f for f in t.fields if f.name not in AT_MAKING | {"status"} and f.kind not in NO_CONTROL), key=lambda f: not f.required))


def changes(fields, sent: dict[str, str], now: dict) -> tuple[dict, list[str]]:
    """({field: what the library is given} for each field typed over, the names sent that the form does not open). `now`: the record's fields."""
    by = {f.name: f for f in fields if is_open(f)}
    typed = {k.removeprefix(TYPED): v for k, v in sent.items() if k.startswith(TYPED)}
    was = lambda f: sent.get(WAS + f.name, words(f, now.get(f.name)))
    return {n: given(by[n], v) for n, v in typed.items() if n in by and plain(v) != plain(was(by[n]))}, [n for n in typed if n not in by]


def by_field(why, names) -> tuple[dict[str, list[str]], list[str]]:
    """({field: the library's reasons about it}, the reasons about no one field)."""
    at, rest = {}, []
    for w in why:
        found = [x for x in re.findall(r"`([^`]+)`", w) if x in names] or (["status"] if w.startswith("the status ") and "status" in names else [])
        at.setdefault(found[0], []).append(w) if found else rest.append(w)
    return at, rest


def control(f: lib.Field, value: str, was: str | None, why: list[str], choices: tuple[str, ...] = (), ids: str = "") -> str:
    """One field as a labelled control. `choices`: the values it is picked from. `ids`: the id of a list of what it may name."""
    name, here = f'name="{TYPED}{e(f.name)}"', f"c-{f.name}"
    more = f' id="{e(here)}"' + (" required" if f.required else "") + (f' aria-invalid="true" aria-describedby="{e(here)}-why"' if why else "")
    if choices or f.kind == "yes/no":
        options = choices or ("yes", "no")
        kept = [value] if value and value not in options else []
        box = f'<select {name}{more}>' + ("" if f.required and value else '<option value=""></option>') + "".join(f'<option{" selected" if x == value else ""}>{e(x)}</option>' for x in [*options, *kept]) + "</select>"
    elif f.kind in ("note", "list"):
        box = f'<textarea {name}{more} rows="{min(max(value.count(chr(10)) + 2, 3), 16)}">\n{e(value)}</textarea>'
    elif f.kind == "date" and (not value or re.fullmatch(r"\d{4}-\d\d-\d\d", value, re.A)):
        box = f'<input type="date" {name}{more} value="{e(value)}">'
    else:
        box = f'<input type="text" {name}{more} value="{e(value)}" autocomplete="off"{" inputmode=decimal" if f.kind == "number" else ""}{f" list={chr(34)}{e(ids)}{chr(34)}" if ids else ""}>'
    hint = {"list": "one on each line", "date": "", "number": "a number, as 12 or 1.5"}.get(f.kind, "")
    return (f'<div class="field{" bad" if why else ""}"><label for="{e(here)}">{e(f.label or f.name)}{" <b>needed</b>" if f.required else ""}{f" <small>{hint}</small>" if hint else ""}</label>{box}'
            + (f'<p class="why" id="{e(here)}-why">{"<br>".join(map(e, why))}</p>' if why else "")
            + (f'<input type="hidden" name="{WAS}{e(f.name)}" value="{e(was.replace(chr(13), ""))}">' if was is not None else "") + "</div>")


def picks(t: lib.Type, f: lib.Field, now: dict) -> tuple[str, ...]:
    """The values a field is picked from: a choice's own, and for a status the one it has and where that may go, but never the end of its life."""
    if f.name == "status":
        a = now.get("status", t.first)
        return tuple(dict.fromkeys([a, *(x for x in t.moves.get(a, ()) if x != lib.ARCHIVED)]))
    return f.options if f.kind == "choice" else ()
