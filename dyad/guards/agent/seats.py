#!/usr/bin/env python3
"""Seat guard (entity `seat`, corpus `agent`; the cabinet craft's until steward #50). Rule-16's Presence owns the unit-name
form and `dyad/playbooks/organization.md` holds its reading (§7), the unit types (§9, §10) and the charters (§3); placed per
`crafts/sysarch/rules/guards.md`; d-work #383, #369 C9. Kernel: Python 3.12+.
A name is read by the presence guard alone (`sessions.parse_seat`, `sessions.seat_kind`); a charter row by this guard alone
(`charter_rows`), for every reader.
Advisory, never failing — Rule-16 Presence: a presence file is a claim, not a lock, and a seat name from
before the form (`cab-2`, `cos-1`, `unnamed-<hex>`) is history the store keeps. Two reads:
- every presence file `<instance>/d-work/sessions/<seat>.md` against the seat-name form of
  `seats_rules.txt` (`form:`, one regex with the groups `function`, `topic`, `hp`; `function:` lines, the
  standing functions); one summary line names how many are outside the form, with the first three;
- the `domain:` lines of `seats_rules.txt` (the scope the home's or an area's session title shows, `organization.md` §9) against
  the functions and the topics in use: a function with no domain, a domain not `[a-z]+`, two functions with one
  scope, `home` on a function other than `program`, a topic equal to a scope — each a warning (steward #29);
- the unit types (`organization.md` §10; steward #46): the shipped lines and the operator's own, `<preferences>/unit_types.txt`,
  in one list, or the operator's alone under `types: own`; a type with no `purpose:`, a line that names no type or that no reader knows — each a warning;
- every *live* presence file (within the core's stale window, `agent/presence`) whose name reads as a home: two live
  `program` seats of one Operator — the same operator token, or none — are one line, because a home belongs to an
  Operator, never to a machine, and a second is a re-seating in progress or a mistake (`organization.md` §1,
  Workstations; d-work #531);
- the mandates table, `<preferences>/MANDATES.md` (seeded from `dyad/templates/mandates.md`; absent: one
  `warning: skip` line, the bundle guard's convention), against the template's columns and the function list: one line per row whose columns differ
  or whose function is unknown.
What a seat may do under its charter is the Operator's reading of the charter, never this guard's.
  seats.py [repo-root]
"""
import sys
if sys.version_info < (3, 12):
    sys.exit("seats.py: Python 3.12+ required")
import re, subprocess
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))   # guards/agent/ -> scripts
import dyadlib

ENTITY, CORPUS, TRANSACTION = "seat", "agent", False
NAME, OWNER = "seat (presence file name)", "Rule-16"
FIELDS = ("seat", "function", "topic", "hp")                    # one presence-file name and what `sessions.parse_seat` yields from it
DATA = Path(__file__).resolve().with_name("seats_rules.txt")
OWN = "unit_types.txt"                                          # under the preferences corpus, optional: the operator's own types and words (#46)
SOURCES = f"{DATA.name}, {OWN}"                                 # how a warning names the two together
KEYS = ("function", "domain", "purpose", "duty", "read")        # the line keys of a unit type; `form:` is the shipped data's alone
WHOLE = ("types", "own")                                        # the operator's line that makes its own file the whole list (steward #50)
EVERY = "*"                                                     # in a duty or read line: the home and every area
TEMPLATE = Path(__file__).resolve().parents[2] / "templates" / "mandates.md"     # the charters offered as examples, never one a unit holds
MANDATES = "MANDATES.md"                                        # under the preferences corpus; the template's seed
MANDATE_COLUMNS = ("seat", "function", "domain", "fence", "ceiling", "escalations", "revocation")
LEADER = "program"                                              # the function whose bare name is the home's (plan #369 revision 10)
LEADER_SCOPE = "home"                                           # the home's scope in a session title, never another function's (organization.md §9, S5)
DOMAIN_WORD = re.compile(r"[a-z]+")                             # a scope is one lower-case word (S5)
INVARIANTS = [("type-keys-distinct", lambda: len(set(KEYS)) == len(KEYS) and "form" not in KEYS),
              ("fields-distinct", lambda: len(set(FIELDS)) == len(FIELDS) and FIELDS[0] == "seat"),   # crafts/syseng/rules/invariants.md
              ("mandate-columns-distinct", lambda: len(set(MANDATE_COLUMNS)) == len(MANDATE_COLUMNS) and MANDATE_COLUMNS[:2] == ("seat", "function")),
              ("leader-is-a-function", lambda: LEADER.isalpha() and LEADER.islower()),
              ("leader-scope-is-a-domain-word", lambda: bool(DOMAIN_WORD.fullmatch(LEADER_SCOPE)) and not DOMAIN_WORD.fullmatch("two-words"))]
dyadlib.enforce(INVARIANTS, __name__)

def read_lines(path: Path) -> list[tuple[str, str]]:
    """Every `key: value` line of a data file, in order; `#` comments and blank lines ignored."""
    out = []
    for line in path.read_text(errors="replace").splitlines():
        if s := line.split("#", 1)[0].strip():
            key, _, val = s.partition(":")
            out.append((key.strip(), val.strip()))
    return out

def own_path(root: Path | None = None) -> Path | None:
    """The operator's own types file, or None when there is none to read. `root` absent: the repository of this package."""
    try:
        p = (root or dyadlib.repo_root()) / "preferences-corpus" / OWN
    except (OSError, subprocess.CalledProcessError):
        return None                                             # an archive unpacked outside a repository has no preferences
    return p if p.is_file() else None

def own_lines(root: Path | None = None) -> list[tuple[str, str]]:
    p = own_path(root)
    return read_lines(p) if p else []

def whole(root: Path | None = None) -> bool:
    """Whether the operator's own file is the whole list of unit types: it holds the line `types: own`."""
    return WHOLE in own_lines(root)

def rules(data: Path = DATA, root: Path | None = None) -> tuple[re.Pattern, list[str]]:
    """(the unit-name form, the unit types): one `form:` line of the shipped data (a regex with the named groups function,
    topic, hp); its `function:` lines, then those of the operator's own file. Under `types: own` the home's word and the
    operator's alone."""
    form = None
    for key, val in read_lines(data):
        if key == "form":
            form = re.compile(val)
    if form is None or {"function", "topic", "hp"} - set(form.groupindex):
        raise ValueError(f"{data.name}: one `form:` regex with the groups function, topic, hp is required")
    own = [v for k, v in own_lines(root) if k == "function" and DOMAIN_WORD.fullmatch(v)]       # a word no unit could be named by is no type
    shipped = [LEADER] if whole(root) else [v for k, v in read_lines(data) if k == "function"]
    return form, list(dict.fromkeys(shipped + own))

def type_lines(key: str, data: Path = DATA, root: Path | None = None) -> list[tuple[str, str]]:
    """Every `<key>: <function> <text>` line as (function, text), the text "" when absent. The operator's own line for a
    function stands in place of the shipped one; under `types: own` a shipped line of a type not in the list is not read."""
    split = lambda lines: [(f, text.strip()) for k, v in lines if k == key for f, _, text in [v.partition(" ")]]
    own = split(own_lines(root))
    shipped = [x for x in split(read_lines(data)) if x[0] not in {f for f, _ in own}]
    if whole(root):
        listed = rules(data, root)[1]
        shipped = [x for x in shipped if x[0] in listed]
    return shipped + own

def domain_lines(data: Path = DATA, root: Path | None = None) -> list[tuple[str, str]]:
    """Every `domain: <function> <noun>` line, as `type_lines` reads them (the check names a noun that is no one word)."""
    return type_lines("domain", data, root)

def first(lines: list[tuple[str, str]]) -> dict[str, str]:
    """{function: text}: the first line of a function wins, the check reports the rest."""
    return {f: text for f, text in reversed(lines)}

def domains(data: Path = DATA, root: Path | None = None) -> dict[str, str]:
    """{function: domain noun} — the scope the home's or an area's session title shows (`organization.md` §9), read by the
    core's `dyad session name`, and, with a capital, the unit's label."""
    return first(domain_lines(data, root))

def purposes(data: Path = DATA, root: Path | None = None) -> dict[str, str]:
    """{function: what the operator goes to its unit for}."""
    return first(type_lines("purpose", data, root))

def kit_lines(key: str, function: str, tracks: bool = True, data: Path = DATA, root: Path | None = None) -> list[str]:
    """The `duty` or `read` texts of a type, those of the home and every area first: the shipped, then the operator's own, which add."""
    lines = [v.partition(" ") for k, v in read_lines(data) + own_lines(root) if k == key]
    return [t.strip() for who in ([EVERY] if tracks else []) + [function] for f, _, t in lines if f == who and t.strip()]

def template_rows(path: Path) -> list[dict[str, str]]:
    """The rows of a charter template, or of any mandates table, by column name."""
    return charter_rows(path.read_text())

def charter_rows(text: str) -> list[dict[str, str]]:
    """The one reader of a charter: each row of a mandates table by column name, its unit and function bare of emphasis; []
    when the columns differ."""
    head = dyadlib.table_header(text)
    rows = [dict(zip(head, r)) for r in dyadlib.table_rows(text) if len(r) == len(head)] if tuple(head) == MANDATE_COLUMNS else []
    return [{**r, **{k: dyadlib.plain(r[k]).strip() for k in MANDATE_COLUMNS[:2]}} for r in rows]

def charters(root: Path) -> list[dict[str, str]]:
    """The charters of `root`'s own table, `preferences-corpus/MANDATES.md`, by `charter_rows`; [] without one."""
    p = mandates_path(root)
    return charter_rows(p.read_text(encoding="utf-8")) if p.is_file() else []

def charter_of(name: str, rows: list[dict[str, str]]) -> dict[str, str] | None:
    """The charter row of the unit `name`: the row naming it, else the row of the same function and topic under any holder."""
    stem = lambda seat: re.sub(r"-(<hp>|[0-9a-f]{8})$", "", seat)
    return next((r for r in rows if r["seat"] == name), None) or next((r for r in rows if stem(r["seat"]) == stem(name)), None)

def label(function: str, topic: str = "", nouns: dict[str, str] | None = None) -> str:
    """The plain label of a unit: its type's noun with a capital, the topic after it where it has one; the function word with no noun."""
    noun = (nouns or {}).get(function, "")
    return (noun[:1].upper() + noun[1:] or function) + (f" · {topic}" if topic else "")

def absent_craft(path: str) -> bool:
    """A file of a craft this system has not installed: nothing to read, and nothing to warn of."""
    parts = Path(path).parts
    return parts[:1] == ("crafts",) and len(parts) > 2 and not (dyadlib.PKG.parent / "crafts" / parts[1]).is_dir()

def check_types(functions: list[str], root: Path | None = None) -> list[str]:
    """The unit types, as warnings: a type with no purpose, a purpose that names no type, and in the operator's own file a
    type word no unit name could hold or a line no reader knows; a kit line of no type or naming no file; a shipped type
    with no charter to propose."""
    said = purposes(root=root)
    msgs = [f"warning: {SOURCES}: type {f!r} has no `purpose:` line (organization.md §10)" for f in functions if not said.get(f)]
    msgs += [f"warning: {SOURCES}: purpose line for {f!r}, which no `function:` line names" for f in said if f not in functions]
    for key, val in read_lines(DATA) + own_lines(root):
        who, _, text = val.partition(" ")
        if key in ("duty", "read") and who not in [EVERY, *functions] and not (whole(root) and (key, val) not in own_lines(root)):
            msgs.append(f"warning: {SOURCES}: {key} line for {who!r}, which no `function:` line names")
        elif key == "read" and not any((b / text.strip()).is_file() for b in (dyadlib.PKG.parent, root or dyadlib.PKG.parent)) and not absent_craft(text.strip()):
            msgs.append(f"warning: {SOURCES}: read line of {who!r}: no file {text.strip()!r}")
    shipped = {r["function"] for r in template_rows(TEMPLATE)}
    msgs += [f"warning: {TEMPLATE.name}: no charter row for the shipped type {v!r}" for k, v in read_lines(DATA) if k == "function" and v not in shipped]
    for key, val in own_lines(root):
        if key not in KEYS and (key, val) != WHOLE:
            msgs.append(f"warning: {OWN}: line `{key}: {val}` is not one of {', '.join(k + ':' for k in KEYS)} or `{': '.join(WHOLE)}`, and is not read")
        elif key == "function" and not DOMAIN_WORD.fullmatch(val):
            msgs.append(f"warning: {OWN}: type {val!r} is not one lower-case word [a-z]+, so no unit can be named by it, and is not read")
    return msgs

def check_domains(lines: list[tuple[str, str]], functions: list[str], topics: list[str] = ()) -> list[str]:
    """S5 of `dmc:function-scope`, as warnings, never failures: a function with no `domain:` line, a domain not
    `[a-z]+`, a function given two, two functions with one scope, `home` on a function other than `program`, and a live
    topic in use equal to a scope. S1–S4 and the ranks are inference (the record)."""
    msgs, seen, by_scope = [], {}, {}
    for function, noun in lines:
        if function in seen:
            msgs.append(f"warning: {SOURCES}: function {function!r} has a second domain line ({noun!r}); the first, {seen[function]!r}, is read")
            continue
        seen[function] = noun
        if function not in functions:
            msgs.append(f"warning: {SOURCES}: domain line for {function!r}, which no `function:` line names")
        if not DOMAIN_WORD.fullmatch(noun):
            msgs.append(f"warning: {SOURCES}: domain {noun!r} of {function!r} is not one lower-case word [a-z]+ (organization.md §9, S5)")
        if noun == LEADER_SCOPE and function != LEADER:
            msgs.append(f"warning: {SOURCES}: domain {LEADER_SCOPE!r} on {function!r}: it is the home's scope ({LEADER}) alone (organization.md §9, S5)")
        by_scope.setdefault(noun, []).append(function)
    for f in functions:
        if f not in seen:
            msgs.append(f"warning: {SOURCES}: function {f!r} has no `domain:` line; its area's title reads the function word (organization.md §9)")
    for noun, fs in sorted(by_scope.items()):
        if len(fs) > 1:
            msgs.append(f"warning: {SOURCES}: functions {', '.join(fs)} share the scope {noun!r} (organization.md §9, S5)")
    for t in sorted(set(topics) & set(by_scope)):
        msgs.append(f"warning: the topic {t!r} equals the scope of {', '.join(by_scope[t])}: its title reads as that area's (organization.md §9, S5)")
    return msgs

def desk_topics(names: list[str], form: re.Pattern, functions: list[str], root: Path | None = None) -> list[str]:
    """The topics of the presence names that are neither a home nor an area."""
    pres = presence()
    return sorted({s["topic"] for n in names if (s := pres.parse_seat(n, form)) and pres.seat_kind(s, functions, root) == "desk"})

def presence_names(root: Path) -> list[str]:
    d = dyadlib.instance(root) / "d-work" / "sessions"
    return sorted(p.stem for p in d.glob("*.md")) if d.is_dir() else []

def check_names(names: list[str], form: re.Pattern, functions: list[str]) -> list[str]:
    """One summary line when any name is outside the form, one per unknown function; never a failure."""
    read = {n: presence().parse_seat(n, form) for n in names}
    outside = [n for n in names if read[n] is None]
    msgs = []
    if outside:
        msgs.append(f"warning: {len(outside)} of {len(names)} presence file(s) are outside the unit-name form `<function>[-<topic>]-<hp>` "
                    f"(history the store keeps, Rule-16; first: {', '.join(outside[:3])})")
    unknown = [n for n in names if read[n] and read[n]["function"] not in functions]
    if unknown:
        msgs.append(f"warning: {len(unknown)} presence file(s) name a function outside the unit types ({', '.join(functions)}); "
                    f"first: {', '.join(unknown[:3])}")
    return msgs

def presence():
    """The core's presence guard (`dyad/guards/agent/sessions.py`): its parser and stale window, never restated here."""
    return dyadlib.load_guard_file(dyadlib.PKG / "guards" / "agent" / "sessions.py")

def check_leaders(records: list[dict[str, str]], form: re.Pattern, functions: list[str], stale, root: Path | None = None) -> list[str]:
    """One line per Operator holding more than one live home: `program-<hp>` seats share the empty operator token, those of a
    further operator the board of `root` records the named one; a unit the home tracks (`program-<topic>-<hp>`) is no home. `records` as `sessions.read_all` yields them (`_path` the
    file name), `stale` its `is_stale`; a seat past the stale window is off the board and never counted."""
    pres, by_operator = presence(), {}
    for r in records:
        name = Path(r.get("_path", "")).stem
        s = pres.parse_seat(name, form)
        if s and pres.seat_kind(s, functions, root) == "leader" and not stale(r.get("seen", "")):
            by_operator.setdefault(s["topic"] or "", []).append(name)
    return [f"warning: {len(seats)} live homes for {'Operator ' + repr(op) if op else 'one Operator'} "
            f"({', '.join(sorted(seats))}): a home per Operator, never per machine — a re-seating in progress or a "
            f"mistake (organization.md §1, Workstations)"
            for op, seats in sorted(by_operator.items()) if len(seats) > 1]

def mandates_path(root: Path) -> Path:
    return root / "preferences-corpus" / MANDATES

def check_mandates(text: str, functions: list[str], where: str = MANDATES) -> list[str]:
    """The table's header equals MANDATE_COLUMNS; every row has that many cells and a standing function."""
    header, rows = dyadlib.table_header(text), dyadlib.table_rows(text)
    if tuple(header) != MANDATE_COLUMNS:
        return [f"warning: {where}: columns {header} are not {list(MANDATE_COLUMNS)} (templates/mandates.md)"]
    msgs = []
    for r in rows:
        if len(r) != len(MANDATE_COLUMNS):
            msgs.append(f"warning: {where}: row {r[0] if r else '?'!r} has {len(r)} cells, not {len(MANDATE_COLUMNS)}")
        elif r[1] not in functions:
            msgs.append(f"warning: {where}: row {r[0]!r} names function {r[1]!r}, no unit type here ({', '.join(functions)})")
    return msgs

def check_package(root: Path | None = None, pkg: Path = dyadlib.PKG) -> list[str]:
    root = root or dyadlib.repo_root()
    form, functions = rules(root=root)
    names = presence_names(root)
    msgs = check_names(names, form, functions)
    msgs += check_domains(domain_lines(root=root), functions, desk_topics(names, form, functions, root)) + check_types(functions, root)
    sessions = presence()
    msgs += check_leaders(sessions.read_all(root), form, functions, sessions.is_stale, root)
    mp = mandates_path(root)
    if mp.exists():
        msgs += check_mandates(mp.read_text(), functions, str(mp.relative_to(root)))
    else:
        msgs.append(f"warning: skip mandates: no preferences-corpus/{MANDATES} here (the Operator's; seeded from dyad/templates/mandates.md)")
    return msgs

def summary(root: Path | None = None, pkg: Path = dyadlib.PKG) -> str:
    root = root or dyadlib.repo_root()
    form, functions = rules(root=root)
    names = presence_names(root)
    inside = [n for n in names if presence().parse_seat(n, form)]
    return f"{len(inside)} unit(s) in the form of {len(names)} presence file(s), {len(functions)} unit types"

def describe(root: Path, pkg: Path = dyadlib.PKG) -> dict:
    form, functions = rules(root=root)
    names = presence_names(root)
    seats = [{"seat": n, **s, "topic": s["topic"] or ""} for n in names if (s := presence().parse_seat(n, form))]
    ex = seats[0] if seats else None
    allowed = {"seat": "the presence file's stem", "function": "one of " + ", ".join(functions), "topic": "the topic of a unit that is no area, or empty", "hp": "8 hex: the holder's harness session id prefix"}
    return {"store": "<instance>/d-work/sessions/<seat>.md (names only; the file's fields are agent/sessions')",
            "parser": "`sessions.parse_seat` over `seats_rules.txt` `form:`", "observed": len(seats),
            "note": "advisory: names outside the form are counted, never failed (Rule-16 Presence)",
            "fields": [(f, "text", allowed[f], f != "topic", ex[f] if ex else "", "seats.FIELDS") for f in FIELDS]}

def main(a: list[str]) -> int:
    root = Path(a[0]).resolve() if a else dyadlib.repo_root()
    msgs = check_package(root)
    for m in msgs:
        print(m)
    print(f"ok   [agent/seats] {summary(root)}")
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
