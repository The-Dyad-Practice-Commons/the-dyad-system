#!/usr/bin/env python3
"""The checks as records: each guard, its functions, and where a function came from (steward d-work #56). Kernel: Python 3.12+, git.
A guard is read as text (`ast`), never imported and never run, so another clone's code is safe to show. `guards` and `functions` are the
readers of the schemas `guard` and `function` (`native_records.READERS`); `trail` is what a function's page needs beyond its fields.
**What is claimed.** That a piece of code names a Rule, and how: its `OWNER` line names it, its opening text does, or a function does. None
of these shows that the Rule is kept.
**Whose number it is.** `steward #<n>` is a row of the steward's ledger. A bare `#<n>` in this code is of an earlier ledger, which no clone
of the reference carries; it is never read as a row of the clone at hand, whose ledger has numbers of its own.
**Where history ends.** A craft a system installed has no commits of its own there: the clone's commits say who installed it, not who
wrote it. Its file on GitHub is linked only where the clone holds that version's tag and the tag holds the same text."""
import ast, datetime, io, re, subprocess, sys, tokenize, warnings
from functools import lru_cache
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dyadlib
import native_records as native

STEWARD = "the-dyad-system-steward"                              # the repository whose ledger decides every change of the reference (README)
REFERENCE = "https://github.com/The-Dyad-Practice-Commons/the-dyad-system"
WHOSE = {"steward": ("steward ", "of the steward's ledger, which this clone is not"), "earlier": ("", "of an earlier ledger, which this clone does not hold")}   # (before the number, after it)
NUMBER = r"#(\d+)(?![\w-])"
STEWARDS = re.compile(rf"\bsteward(?:'s)?(?: (?:d-work|ledger|provenance|row))? {NUMBER}")
OTHER = re.compile(rf"\b(?:PR|pull request|dyad-system|attack|finding) {NUMBER}", re.I)   # a number of something else
BARE = re.compile(rf"(?<![\w&]){NUMBER}")
RULE = re.compile(r"\bRules?[- ](\d+)\b")
RULE_FILE = re.compile(r"(?:(crafts/[a-z0-9-]+|dyad)/|(?<![\w/-]))rules/(?:RULE-(\d+)-)?([\w-]+)\.md")
CODE_FILE = re.compile(r"\b((?:dyad|crafts/[a-z0-9-]+)/(?:guards|scripts)/[\w/]+\.py)\b")
DEFS = (ast.FunctionDef, ast.AsyncFunctionDef)
BLOCKS = ("body", "handlers", "orelse", "finalbody", "cases")     # where a statement can hold others
INVARIANTS = [   # crafts/syseng/rules/invariants.md
    ("a-stewards-number-is-no-bare-one", lambda: numbers("steward d-work #4, and #5; PR #6") == [("steward", 4), ("earlier", 5)]),
    ("a-rule-is-named-by-number-or-by-file", lambda: rules_in("Rule-3, `rules/a.md`, dyad/rules/RULE-4-b.md", "garden") == ["Rule-3", "garden/a", "Rule-4"] and not rules_in("falsification/rules/rule-1-a.md", ""))]


def numbers(text: str) -> list[tuple[str, int]]:
    """(whose ledger, the number) of every row a text names: "steward", or "earlier" for a bare number."""
    got = [(m.start(1), "steward", int(m[1])) for m in STEWARDS.finditer(text)]
    taken = {at for at, _, _ in got} | {m.start(1) for m in OTHER.finditer(text)}
    got += [(m.start(1), "earlier", int(m[1])) for m in BARE.finditer(text) if m.start(1) not in taken]
    return list(dict.fromkeys((who, n) for _, who, n in sorted(got)))


@lru_cache(maxsize=8192)
def rules_in(text: str, craft: str) -> list[str]:
    """The Rules a text names: `Rule-<n>`, or `<craft>/<name>` for a craft's own, by its file; `craft` is whose text it is, "" the core's."""
    files = [f"Rule-{m[2]}" if m[2] else f"{m[1].rpartition('/')[2] if m[1] else craft}/{m[3]}" for m in RULE_FILE.finditer(text) if m[2] or (m[1] or craft) not in ("", "dyad")]
    return list(dict.fromkeys([f"Rule-{n}" for n in RULE.findall(text)] + files))


@lru_cache(maxsize=256)
def parsed(text: str) -> dict:
    """One module's parts, by its text alone: nothing in it is run. ValueError where it is not Python this kernel reads."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            tree = ast.parse(text)
        except (SyntaxError, RecursionError, MemoryError) as x:
            raise ValueError("not Python this kernel reads") from x
    lines, out, said = text.splitlines(), {}, {}
    for node in tree.body:                                       # NAME, OWNER = "…", "…"; ENTITY, … = "…", …
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            t, v = node.targets[0], node.value
            for a, b in zip(t.elts, v.elts) if isinstance(t, ast.Tuple) and isinstance(v, ast.Tuple) else [(t, v)]:
                if isinstance(a, ast.Name) and isinstance(b, ast.Constant) and isinstance(b.value, str):
                    said.setdefault(a.id, b.value)

    def walk(node, above: str) -> None:
        for x in [s for part in BLOCKS for s in getattr(node, part, ())]:   # a function stands in a block alone, never in an expression
            if isinstance(x, (*DEFS, ast.ClassDef)):
                name = above + x.name
                if isinstance(x, DEFS):
                    first = min([x.lineno, *(d.lineno for d in x.decorator_list)])
                    while first > 1 and lines[first - 2].lstrip().startswith("#") and not lines[first - 2].startswith("#!"):
                        first -= 1                               # the comment just above it is part of it
                    key, n = name, 1
                    while key in out:                            # written twice, as in the two arms of an `if`
                        n += 1; key = f"{name}.{n}"
                    out[key] = {"name": x.name, "line": first, "last": x.end_lineno, "what": (ast.get_docstring(x) or "").strip(), "text": "\n".join(lines[first - 1:x.end_lineno]),
                                "uses": {y.id if isinstance(y, ast.Name) else y.attr for y in ast.walk(x) if isinstance(y, (ast.Name, ast.Attribute))}}
                walk(x, name + ".")
            else:
                walk(x, above)
    walk(tree, "")
    for key, x in out.items():
        x["users"] = [g for g, y in out.items() if g != key and not g.startswith(key + ".") and x["name"] in y["uses"]]
        x["asks"] = list(dict.fromkeys(re.findall(r"\bdmc:([a-z0-9]+(?:-[a-z0-9]+)*)", x["text"])))
    return {"doc": (ast.get_docstring(tree) or "").strip(), "said": said, "functions": out}


def remarks(code: str) -> str:
    """The comments and plain texts of a piece of code, where a number names a row; a number in the code itself is none."""
    try:
        return "\n".join(t.string for t in tokenize.generate_tokens(io.StringIO(re.sub(r"(?m)^" + (re.match(r"[ \t]*", code)[0]), "", code)).readline)
                         if t.type in (tokenize.COMMENT, tokenize.STRING, tokenize.FSTRING_MIDDLE))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return code


def files(root: Path) -> dict[str, Path]:
    """{`<corpus>/<name>` or `<craft>/<name>`, as the runner labels a check: its file} of the clone at `root`, core first."""
    pkg = native.core_of(root)
    return {"/".join(dyadlib.guard_key(p, pkg)[1:]): p for p in dyadlib.guard_files(pkg) if not p.is_symlink()} if pkg else {}


def craft_of(root: Path, p: Path) -> str:
    """The craft a check is of, "" for the core's."""
    kind, craft, _ = dyadlib.guard_key(p, native.core_of(root))
    return craft if kind == "craft" else ""


def label(path: str) -> str:
    """The key of the check at a repository path; the path itself for other code."""
    m = re.fullmatch(r"(?:dyad/guards/([\w-]+)|crafts/([\w-]+)/guards)/(\w+)\.py", path)
    return f"{m[1] or m[2]}/{m[3]}" if m else path


def named(got: list[str], known: dict) -> list[str]:
    """Rules as the clone's own records key them: a craft's own rule by its name where no other has it."""
    return list(dict.fromkeys(x if x.startswith("Rule-") else known.get(tuple(x.split("/", 1)), x) for x in got))


def test_of(root: Path, p: Path) -> str:
    """The repository path of a check's tests, by the syseng guard's own mapping; "" where there is none."""
    mapping = dyadlib.find_guard("craft", "tests")
    t = mapping.test_for(p, native.core_of(root)) if mapping else None
    return t.relative_to(root).as_posix() if t and t.is_file() and not t.is_symlink() else ""


def guards(root: Path) -> native.Shelf:
    out, known = native.Shelf(root), native.rule_names(root)
    for key, p in files(root).items():
        def fields(p=p, key=key) -> dict:
            got, craft = parsed(p.read_text(errors="replace")), craft_of(root, p)
            owner = got["said"].get("OWNER", "")
            own = named(rules_in(owner, craft), known)
            return {"name": got["said"].get("NAME", key), "entity": got["said"].get("ENTITY", ""), "owner": owner, "rules": own, "also": [r for r in named(rules_in(got["doc"], craft), known) if r not in own],
                    "what": got["doc"], "functions": [f"{key}/{f}" for f in got["functions"]], "path": p.relative_to(root).as_posix(), "tests": test_of(root, p)}
        out.put_file(p, fields, key)
    return out


def functions(root: Path) -> native.Shelf:
    out, known = native.Shelf(root), native.rule_names(root)
    for key, p in files(root).items():
        try:
            got = parsed(p.read_text(errors="replace"))["functions"]
        except (ValueError, OSError):
            continue                                             # its guard's record says so
        craft = craft_of(root, p)
        for f, x in got.items():
            names = named(rules_in(x["text"], craft), known)
            out.put_file(p, {"name": x["name"], "guard": key, "what": x["what"], "rules": names, "used-by": [f"{key}/{g}" for g in x["users"]], "decision-records": x["asks"],
                             "helper": bool(x["users"]) and not names, "line": x["line"], "lines": x["last"] - x["line"] + 1, "code": x["text"]}, f"{key}/{f}")
    return out


def read_ahead(root: Path) -> None:
    """Parse the checks before the first page asks for them; what cannot be read is the page's to say."""
    for p in files(root).values():
        try:
            parsed(p.read_text(errors="replace"))
        except (ValueError, OSError):
            continue


# ---- what is missing, and where a function came from
def unnamed(rules: dict, checks: dict, funcs: dict) -> dict:
    """What no link joins: {"judgement": the Rules that name no code and that no check names, "silent": the Rules that name no code though a
    check names them, "ownerless": the checks whose owner line names no Rule, "functions": (how many name no Rule, of how many)}."""
    by = {r for f in (*checks.values(), *funcs.values()) for r in (*f.get("rules", ()), *f.get("also", ()))}
    none = [k for k, f in rules.items() if not CODE_FILE.search(f.get("text", ""))]
    return {"judgement": [k for k in none if k not in by], "silent": [k for k in none if k in by], "ownerless": [k for k, f in checks.items() if not f.get("rules")],
            "functions": (sum(not f.get("rules") for f in funcs.values()), len(funcs))}


def is_steward(root: Path) -> bool:
    """Whether the clone at `root` is the steward's, by the name of the repository it came from."""
    return native._git(root, "config", "--get", "remote.origin.url").strip().rstrip("/").removesuffix(".git").rpartition("/")[2].rpartition(":")[2] == STEWARD


def entries(records: dict[str, dict], who: str, n: int) -> list[tuple[str, str, str]]:
    """(the falsification record, the heading, its text) of each entry a row has in the shipped records; where it has none of its own,
    the paragraphs that speak of it, under no heading."""
    out, spoken = [], []
    for key, f in records.items():
        text = f.get("text", "")
        if f"#{n}" not in text:
            continue
        cells = re.split(r"^(##? .*)$", text, flags=re.M)
        for h, body in zip(cells[1::2], cells[2::2]):
            if (who, n) in numbers(h.partition("(")[0]):
                out.append((key, h.lstrip("# ").strip(), body.strip()))
        spoken += [(key, "", x.strip()) for x in re.split(r"\n\s*\n|\n(?=\|)", text) if f"#{n}" in x and (who, n) in numbers(x)][:1]
    return out or spoken


def commits(root: Path, path: str, first: int, last: int) -> list[dict]:
    """The commits that last wrote these lines, the newest first: {sha, day, subject, begins: nothing older is in this clone}."""
    out, at = {}, None
    for line in native._git(root, "blame", "--no-textconv", "--porcelain", "-L", f"{first},{last}", "--", path).split("\n"):
        if m := re.match(r"([0-9a-f]{40}) \d+ \d+", line):
            at = out.setdefault(m[1], {"sha": m[1], "day": "", "when": 0, "subject": "", "begins": False})
        elif at and line.startswith("summary "):
            at["subject"] = line[8:]
        elif at and line.startswith("committer-time "):
            at["when"] = int(line[15:])
            at["day"] = datetime.datetime.fromtimestamp(at["when"], datetime.UTC).date().isoformat()
        elif at and line == "boundary":
            at["begins"] = True
    return sorted((x | {"subject": x["subject"] if x["sha"].strip("0") else "changed here and not yet committed"} for x in out.values()), key=lambda x: -x["when"])


def at_github(root: Path, home: str, version: str, path: str, first: int, last: int) -> str:
    """The file's address on GitHub at its version's tag, "" unless this clone holds that tag and the tag holds the same text."""
    tag = native.tag_of(home, version)
    there, here = native._git(root, "rev-parse", "--verify", "--quiet", f"refs/tags/{tag}:{path}").strip(), native._git(root, "hash-object", "--no-filters", "--", path).strip()
    return f"{REFERENCE}/blob/{tag}/{path}#L{first}-L{last}" if there and there == here else ""


def tests_naming(root: Path, path: str, name: str) -> list[tuple[str, int]]:
    """(a test, its line) of each test in the check's test file whose text has the function's name."""
    p = root / path
    if not path or not p.is_file():
        return []
    try:
        got = parsed(p.read_text(errors="replace"))["functions"]
    except ValueError:
        return []
    return [(k, x["line"]) for k, x in got.items() if x["name"].startswith("test") and name in x["uses"]]


def trail(root: Path, f: dict, guard: dict, records: dict[str, dict]) -> dict:
    """Where a function came from: {"rows": [(whose ledger, number, whether it may be opened in this clone, its entries)], "head": whether
    they are its check's and not its own, "installed", "commits", "github", "tests"}."""
    rows = numbers(remarks(f["code"]))
    head = not rows
    rows = rows or numbers(guard.get("what", ""))
    steward, first, last = is_steward(root), f["line"], f["line"] + f["lines"] - 1
    home, path = f.get("from", ""), guard["path"]
    installed = home in native.installed_here(root)
    return {"rows": [(who, n, who == "steward" and steward, entries(records, who, n)) for who, n in rows], "head": head, "installed": installed,
            "commits": [] if installed else commits(root, path, first, last), "github": at_github(root, home, f.get("version", ""), path, first, last) if home != native.OWN else "",
            "tests": tests_naming(root, guard.get("tests", ""), f["name"])}


dyadlib.enforce(INVARIANTS, __name__)
