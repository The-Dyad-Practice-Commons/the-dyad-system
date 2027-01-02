#!/usr/bin/env python3
"""Typed-record guard (entity `typed_record`, agent corpus; Rule-16 Store, steward d-work #53; placed per Rule-11 property 1). Kernel: Python 3.12+.
The store `<instance>/records/` against the record library's own checks (`dyad/scripts/typed_records.py`): each schema
is a record as the rest, weakens no core field or rule and widens nothing, and each record holds to the core rules and its type's. The transaction
check reads each commit being pushed: no record is deleted or renamed, the fields of a record's making never change, a
status moves as the type of that commit allows, and an id already on the base is not given again. A merge is judged
against each parent for the first two. An absent store passes. Not checked: whether a record is true.
  typed_records.py [repo-root]
"""
import sys
if sys.version_info < (3, 12):
    sys.exit("typed_records.py: Python 3.12+ required")
import subprocess
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import dyadlib
lib = dyadlib.load_module(dyadlib.PKG / "scripts" / "typed_records.py", "dyad_typed_records")   # by path: this file has the library's name

ENTITY, CORPUS, TRANSACTION = "typed_record", "agent", True
NAME, OWNER = "typed record", "Rule-16"
TRANSACTION_MODE = "commits"
FIELDS = lib.FIELDS
INVARIANTS = [("fields-are-the-library-core", lambda: FIELDS == tuple(f.name for f in lib.CORE)),
              ("transaction-mode-is-commits", lambda: TRANSACTION_MODE == "commits")]   # crafts/syseng/rules/invariants.md


def check_package(root: Path | None = None, pkg: Path = dyadlib.PKG) -> list[str]:
    return [f"{where}: {why}" if where else why for where, why in lib.check_store(Path(root or dyadlib.repo_root()))]


def _git(root: Path, *a: str) -> str:
    r = subprocess.run(["git", *a], cwd=root, capture_output=True, env=dyadlib.git_env(), timeout=120)
    if r.returncode:
        raise RuntimeError(f"git {a[0]} failed: {r.stderr.decode(errors='replace').strip()[:200]}")
    return r.stdout.decode(errors="replace")


def check_transaction(root: Path, base: str, head: str) -> list[str]:
    inst = dyadlib.instance_rel(root)
    if not inst:
        return []
    prefix, out = f"{inst}/{lib.STORE}/", []
    def at(rev: str, path: str) -> dict | None:
        """A record's fields at a commit; None when it is not there or cannot be read, which the package check names."""
        try:
            return lib.parse_record(_git(root, "show", f"{rev}:{path}"))
        except (RuntimeError, lib.Refused):
            return None
    def type_at(rev: str, name: str) -> lib.Type:
        shipped = lib.shipped_types()[0]
        if name in shipped:
            return shipped[name]
        rec = lib.parse_record(_git(root, "show", f"{rev}:{prefix}{lib.SCHEMAS[0]}/{name}.toml"))
        above = rec.get("extends")
        return lib.type_of(rec, {**shipped, **({above: type_at(rev, above)} if isinstance(above, str) and above != name else {})})
    def judge(c: str, parent: str | None, merge: bool) -> None:
        pair = [parent, c] if parent else ["--root", "--no-commit-id", c]
        cells = _git(root, "diff-tree", "-r", "-z", "--no-renames", "--name-status", *pair, "--", prefix).split("\0")
        for how, path in zip(cells[::2], cells[1::2]):
            kind, _, name = path.removeprefix(prefix).partition("/")
            if not name.endswith(".toml"):      # a document is its record's: the package check reads whether it is there
                continue
            where = f"{c[:12]}: {path}"
            if how == "D":
                out.append(f"{where} is deleted; a record is archived, never deleted"); continue
            now, was = at(c, path), at(parent, path) if parent and how != "A" else None
            if how == "A" and not merge and (on := at(base, path)) and now and any(not lib.same(on.get(f), now.get(f)) for f in lib.FIXED):
                out.append(f"{where} gives an id that is already another record's on the base; make it again with the next id")
            if not (now and was):
                continue
            try:
                t = type_at(c, kind)
            except (RuntimeError, lib.Refused):
                continue                                         # the package check names the type
            if moved := [f for f in lib.FIXED if not lib.same(was.get(f), now.get(f))]:
                out.append(f"{where} changes {', '.join(moved)}, which a record keeps from its making")
            a, b = was.get("status", ""), now.get("status", "")
            if not merge and a != b and a in t.moves and b in t.moves and b not in t.moves[a]:
                out.append(f"{where} moves the status from {a} to {b}, which its type does not allow")
    for merges in (False, True):
        for c in dyadlib.range_commits(root, base, head, merges=merges) or []:
            for p in _git(root, "rev-list", "--parents", "-n", "1", c).split()[1:] or [None]:
                judge(c, p, merges)
    return list(dict.fromkeys(out))


def summary(root: Path | None = None, pkg: Path = dyadlib.PKG) -> str:
    _, records, _ = lib.load(Path(root or dyadlib.repo_root()))
    return f"{len(records)} typed record(s) of {len({r.type for r in records.values()})} type(s)"


def describe(root: Path, pkg: Path = dyadlib.PKG) -> dict:
    d = lib.store(root)
    return {"store": f"{d.relative_to(root) if d.is_relative_to(root) else d}/<type>/<type>-<n>.toml",
            "parser": "`typed_records.load` (TOML; a type and a view are records too, and the core ships the schemas of both)",
            "observed": len(lib.load(root)[1]),
            "note": "one file per record, archived and never deleted; a type adds its own fields to these, and no code",
            "fields": [(f.name, f.kind, ", ".join(f.options), f.required, "", "typed_records.CORE") for f in lib.CORE]}


def main(argv=None) -> int:
    a = argv if argv is not None else sys.argv[1:]
    root = Path(a[0]).resolve() if a else dyadlib.repo_root()
    msgs = check_package(root)
    for m in msgs:
        print(f"warn [rule-16] {m.removeprefix('warning: ')}" if m.startswith("warning:") else f"FAIL [rule-16] {m}", file=sys.stderr)
    fails = [m for m in msgs if not m.startswith("warning:")]
    if not fails:
        print(f"ok   [rule-16] {summary(root)}")
    return 1 if fails else 0


dyadlib.enforce(INVARIANTS, __name__)   # Rule-12 p1: the fail-loud check, at import

if __name__ == "__main__":
    sys.exit(main())
