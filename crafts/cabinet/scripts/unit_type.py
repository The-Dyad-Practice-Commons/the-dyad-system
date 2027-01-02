#!/usr/bin/env python3
"""What a unit type brings to a unit when it is opened or taken over (`../rules/naming.md` §5; steward d-work #46).
Kernel: Python 3.12+, git. Read-only: it prints one sheet and writes nothing.

The label, the purpose and the kind; the charter, *held* or *proposed*; the duties; what to read first; the commands for
the title, registration, board and dashboard; a first prompt to paste. The words come from the craft's data and the
operator's own types (`guards/seats.py`).
A charter is **held** only as a row of the mandates table on `origin/main` as this checkout last fetched it. A branch, a
local edit or a proposal is never read as held, and with no `origin/main` nothing is. A type gives no authority.
  unit_type.py [<type> [--topic <topic>]]       (no type: every type, one line each)
"""
import sys
if sys.version_info < (3, 12):
    sys.exit("unit_type.py: Python 3.12+ required")
import os, re, subprocess
from pathlib import Path
CRAFT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CRAFT.parents[1] / "dyad" / "scripts"))
import dyadlib

NARROW = CRAFT / "templates" / "mandate-row.md"
REF = "origin/main"                                          # the one place a charter is held
TABLE = "preferences-corpus/MANDATES.md"
ME = "dyad/bin/dyad-python crafts/cabinet/scripts/unit_type.py"
NO_CHARTER = "this unit has no charter yet"
INVARIANTS = [("held-is-read-from-a-remote-ref", lambda: REF.startswith("origin/"))]     # crafts/syseng/rules/invariants.md
dyadlib.enforce(INVARIANTS, __name__)


def seats():
    return dyadlib.load_guard_file(CRAFT / "guards" / "seats.py")


def git(root: Path, *a: str) -> str | None:
    r = subprocess.run(["git", *a], cwd=root, capture_output=True, text=True, env=dyadlib.git_env())
    return r.stdout if r.returncode == 0 else None


def held(root: Path, stem: str, hp: str = "") -> tuple[dict[str, str] | None, str]:
    """(the operator's charter row for the unit `stem`-<hp>, where it was read) from `origin/main` alone. A row naming a
    holder is that holder's: with this unit's `hp` known and another's in the row, the row is not held, and the note says so."""
    sha = git(root, "rev-parse", "--verify", "-q", REF + "^{commit}")
    if not sha:
        return None, f"no {REF} in this checkout, so no charter can be read as held"
    at = f"{REF} at {sha[:12]}"
    rows = {r["seat"]: r for r in reversed(seats().charter_rows(git(root, "show", f"{REF}:{TABLE}") or ""))}
    mine = {s: r for s, r in rows.items() if re.fullmatch(re.escape(stem) + r"-(<hp>|[0-9a-f]{8})", s)}
    got = mine.get(f"{stem}-{hp}") or mine.get(f"{stem}-<hp>") or (next(iter(mine.values()), None) if not hp else None)
    if got is None and mine:
        return None, f"{at} holds the charter of {', '.join(sorted(mine))}, another holder; making it this unit's is yours"
    return got, at if got else f"{at} has no row for it"


def proposed(function: str, topic: str, purpose: str) -> dict[str, str]:
    """The row the craft proposes: the type's own of `templates/mandates.md` for a program unit, else the narrowest."""
    s = seats()
    if not topic and (row := next((r for r in s.template_rows(s.TEMPLATE) if r["function"] == function), None)):
        return row
    row = next(r for r in s.template_rows(NARROW) if ("<topic>" in r["seat"]) == bool(topic))
    fill = lambda v: v.replace("<type>", function).replace("<topic>", topic).replace("<purpose>", purpose or function)
    return {k: fill(v) for k, v in row.items()}


def me(function: str, topic: str, form) -> str:
    """This process's `<hp>`, when its `DYAD_SESSION` is a unit of this type and topic; else ""."""
    got = seats().parse_seat(os.environ.get("DYAD_SESSION", ""), form)
    return got["hp"] if got and (got["function"], got["topic"]) == (function, topic) else ""


def sheet(root: Path, function: str, topic: str = "") -> list[str]:
    s = seats()
    form, functions = s.rules(root=root)
    nouns, purpose = s.domains(root=root), s.purposes(root=root).get(function, "")
    leader = function == s.LEADER
    stem = function + (f"-{topic}" if topic else "")
    kind = s.kind({"function": function, "topic": topic}, functions)
    program_unit = kind != "desk"
    hp = me(function, topic, form)
    name = f"{stem}-{hp or '<hp>'}"
    row, where = held(root, stem, hp)
    pres = s.presence()
    scope = pres.title_scope({"function": function, "topic": topic}, nouns)[0]
    says = {"leader": "the home, a program unit", "secretary": "a secretary, a program unit", "desk": f"a desk of {s.label(function, nouns=nouns)}, not a program unit"}[kind]
    out = [f"{s.label(function, topic, nouns)}: {purpose or 'no purpose line'}", f"unit:    {name}, {says}", ""]
    if row:
        out += [f"CHARTER, held ({where})"] + [f"  {k}: {row[k]}" for k in s.MANDATE_COLUMNS]
    else:
        out += [f"CHARTER, proposed: {NO_CHARTER} ({where})",
                f"  Only the operator gives one, by adding this row to {TABLE} in a preferences PR:",
                "  | " + " | ".join(proposed(function, topic, purpose).values()) + " |"]
    out += ["", "DUTIES (one the charter does not allow is not done: the unit reports it)"]
    out += [f"  - {d}" for d in s.kit_lines("duty", function, program_unit, root=root)] or ["  none"]
    out += ["", "READ FIRST"] + ([f"  - {p}" for p in s.kit_lines("read", function, program_unit, root=root) if not s.absent_craft(p)] or ["  nothing named"])
    flags = f" --function {function}" + (f" --topic {topic}" if topic else "")
    out += ["", "FIRST COMMANDS", f"  title      dyad/bin/dyad session name{flags}", f"  register   DYAD_SESSION={name} dyad/bin/dyad session touch -r <row>",
            f"  board      DYAD_SESSION={name} dyad/bin/dyad board projects"]
    if program_unit:
        out += [f"  dashboard  dyad/bin/dyad project operation --unit {name}",
                f"             then upload the file it names, unchanged, to the page titled "
                f'"{pres.system_handle(root)}/{scope} Operation Dashboard", private; with no such tool the file stays on disk']
    again = f"{ME} {function}" + (f" --topic {topic}" if topic else "")
    out += ["", "FIRST PROMPT, to paste", f"  You are the unit {name}. Run `{again}` first, and again whenever you take this unit over, and follow it.",
            "  Your charter is the row it prints as held. With none, read and propose, and change nothing."]
    return out


def listing(root: Path) -> list[str]:
    s = seats()
    nouns, said = s.domains(root=root), s.purposes(root=root)
    own = {v for k, v in s.own_lines(root) if k == "function"}
    return [f"{f:<14} {s.label(f, nouns=nouns):<16} {said.get(f, 'no purpose line')}{'  (yours)' if f in own else ''}" for f in s.rules(root=root)[1]]


def main(a: list[str], root: Path | None = None) -> int:
    root = root or dyadlib.repo_root()
    if not a:
        print("\n".join(listing(root))); return 0
    topic = a[2] if len(a) == 3 and a[1] == "--topic" else ""
    if a[0].startswith("-") or len(a) != (3 if topic else 1):
        print("usage: unit_type.py [<type> [--topic <topic>]]", file=sys.stderr); return 2
    s = seats()
    form, functions = s.rules(root=root)
    if a[0] not in functions:
        print(f"no type {a[0]!r}: {', '.join(functions)}. Add your own in preferences-corpus/{s.OWN} (crafts/cabinet/rules/naming.md §5)", file=sys.stderr); return 1
    if topic and (a[0] == s.LEADER or not s.parse_seat(f"{a[0]}-{topic}-00000000", form)):
        print(f"refused: {topic!r} is no desk topic of {a[0]!r} (naming.md §1: lower-case letters and digits, hyphenated; the home keeps no desk)", file=sys.stderr); return 1
    print("\n".join(sheet(root, a[0], topic)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
