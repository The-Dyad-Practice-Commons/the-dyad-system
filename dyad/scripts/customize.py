#!/usr/bin/env python3
"""Copies of what the core ships, for an operator to change (dyad/templates/surface.md). Kernel: Python 3.12+ and git.
  customize.py <name>      a shipped surface, by its key, to `<instance>/surfaces/<key>.py`; the example type or view, as a draft,
                           to the record store, by the record library
A copy is used in the place of the shipped one. An upgrade never touches it. Its first lines say what it was copied from and that
file's sha256, so `notices` can say when the shipped one has changed since. Nothing is committed: a surface is code and reaches
`main` by a pull request; a draft is used by nothing until it is made active.
"""
import sys
if sys.version_info < (3, 12):
    sys.exit("customize.py: Python 3.12+ required")
import hashlib, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dyadlib
import project_operation as page
import typed_records as lib

STAMP = re.compile(r"(?m)^# Copied from (\S+) of ([\w.+-]+) ([\w.+-]+), sha256 ([0-9a-f]{64})\.")
EXAMPLES = dyadlib.PKG / "templates"
CALLS = {   # what a surface may call and what will not change without notice: dyad/surface.md S9, explained in dyad/templates/surface.md
    "project_operation": ("esc", "link", "facts", "drawer", "parts", "rows_data", "row_drawer"),
    "typed_records": ("load", "load_views", "select", "view_fields", "text_of"),
    "native_records": ("read",)}
INVARIANTS = [("no-call-named-twice", lambda: all(len(set(v)) == len(v) for v in CALLS.values()))]   # crafts/syseng/rules/invariants.md
dyadlib.enforce(INVARIANTS, __name__)


def sources() -> dict[str, Path]:
    """{name: its file} of everything shipped that can be copied: each surface by its key, the example surface, type and view."""
    got = {m.VIEW[0]: Path(m.__file__) for m in page.view_modules()}
    got |= {p.stem: p for p in sorted((EXAMPLES / "surfaces").glob("[a-z]*.py"))}
    return got | {p.stem: p for s in lib.SCHEMAS for p in sorted((EXAMPLES / "records" / s).glob("*.toml"))}


def digest(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def copy(root: Path, name: str) -> Path:
    """The copy written, or RuntimeError. A file that is there is never written over."""
    have = sources()
    if name not in have:
        raise RuntimeError(f"nothing shipped has the name {page.esc_line(name)!r}; there is {', '.join(sorted(have))}")
    src, text = have[name], have[name].read_text()
    stamp = (f"# Copied from {src.relative_to(dyadlib.PKG.parent).as_posix()} of {dyadlib.CORE_CRAFT} {page.version(dyadlib.PKG) or '0'}, sha256 {digest(src)}.\n"
             "# It is yours to change. An upgrade never touches it, and says when the shipped one has changed since.\n")
    if src.suffix == ".toml":
        try:
            return lib.take(root, stamp + text, dyadlib.utc_date())
        except lib.Refused as e:
            raise RuntimeError(str(e)) from None
    p = dyadlib.instance(root) / "surfaces" / f"{name}.py"
    if p.exists() or p.is_symlink():
        raise RuntimeError(f"{p.relative_to(root)} is there already, and is never written over")
    first, _, rest = text.partition("\n")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(f"{first}\n{stamp}{rest}" if first.startswith("#!") else stamp + text)
    return p


def notices(root: Path, pkg: Path = dyadlib.PKG) -> dict[str, str]:
    """{a copy's path: what there is to say}, for each copy whose shipped one has changed since, or is gone."""
    out, inst = {}, dyadlib.instance(root)
    for p in sorted([*(inst / "surfaces").glob("*.py"), *(q for s in lib.SCHEMAS for q in (inst / lib.STORE / s).glob("*.toml"))]):
        m = STAMP.search(p.read_text(errors="replace")[:2000])
        if not m or p.is_symlink():
            continue
        src = pkg.parent / m[1]
        if not src.resolve().is_relative_to(pkg.parent.resolve()) or not src.is_file():
            out[p.relative_to(root).as_posix()] = f"{m[1]}, which it was copied from, is no longer shipped"
        elif digest(src) != m[4]:
            out[p.relative_to(root).as_posix()] = f"{m[1]} has changed since {m[2]} {m[3]}, which this was copied from"
    return out


def main(a: list[str], root: Path) -> int:
    name = next(iter(dyadlib.cli_parse(dyadlib.CLI[("navigator", "customize")], a).pos), "")
    try:
        p = copy(root, name)
    except (RuntimeError, OSError) as e:
        print(f"refused: {e}", file=sys.stderr)
        return 1
    print(f"ok   [navigator] {name} -> {p.relative_to(root)}")
    print("It is used in the shipped one's place from the next load. It is code: it reaches main by a pull request." if p.suffix == ".py" else
          "It is a draft, used by nothing. Correct it, commit it, and make it active when it holds.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:], dyadlib.repo_root()))
