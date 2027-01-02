#!/usr/bin/env python3
"""The system's own records read as their schemas say (Rule-16 Store; steward d-work #53). Kernel: Python 3.12+.
A schema of `dyad/schemas/` with a `[stored]` table names records kept in a form of their own: rows, plans, messages, units and
the rest. Each has one reader here (`READERS`), which calls the parser of the guard or script that owns the form and restates
none of it. `read` gives each record as `{field: value}`, the fields and kinds the schema names. Read only: nothing here writes.
A schema with no reader here, and every guard and store with no schema, is named with its reason in
dyad/tests/test_native_records.py, which fails on one that is in neither place.
"""
import sys
if sys.version_info < (3, 12):
    sys.exit("native_records.py: Python 3.12+ required")
import datetime, json, re, subprocess
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dyadlib
import typed_records as lib

HEADING = re.compile(r"(?m)^## (.+?)\s*$")


def guard(entity: str):
    return dyadlib.load_guard("agent", entity)


def fitted(t: lib.Type, got: dict) -> dict:
    """One record's parsed fields as the kinds its schema names, the empty ones left out. A text its kind cannot hold stays a text."""
    out, ids = {}, guard("references").hash_ids
    for f in t.fields:
        v = got.get(f.name)
        to_row = bool(f.options) and f.options[0] in ("row", "project")
        if f.kind == "list" and isinstance(v, str):
            v = [f"#{i}" for i in ids(v)] or [f"#{i}" for i in v.split() if i.isdigit()] if to_row else v.split()
        elif f.kind == "link" and to_row and str(v or "").strip().lstrip("#").isdigit():
            v = f"#{str(v).strip().lstrip('#')}"
        elif f.kind == "number" and str(v or "").isdigit():
            v = int(v)
        elif f.kind == "date" and isinstance(v, str):
            try:
                v = datetime.date.fromisoformat(v)
            except ValueError:
                pass
        elif f.kind in ("text", "note") and v is not None and not isinstance(v, str):
            v = str(v)
        if lib.filled(v):
            out[f.name] = v
    return out


def rows(root: Path) -> dict[str, dict]:
    return {str(r.id): {k: getattr(r, k) for k in (*dyadlib.FIELDS, *dyadlib.OPTIONAL_FIELDS)} for r in dyadlib.read_rows(root)} if dyadlib.rows_dir(root).is_dir() else {}


def projects(root: Path) -> dict[str, dict]:
    got = {r.id: r for r in dyadlib.read_rows(root)} if dyadlib.rows_dir(root).is_dir() else {}
    of = {i: [f"#{r.id}" for r in got.values() if dyadlib.project_of(r) == i] for i in dyadlib.project_rows(got)}
    return {n: {**f, "rows": of[int(n)]} for n, f in rows(root).items() if int(n) in of}


def plans(root: Path) -> dict[str, dict]:
    g = guard("plans")
    out = {}
    for p in g.plans(root):
        text = p.read_text(errors="replace")
        out[p.stem] = {k.replace(" ", "-"): v for k, v in g.parse(text).items()} | {"id": p.stem, "files": guard("sessions").files_touched(text)}
    return out


def provenance(root: Path) -> dict[str, dict]:
    g = guard("provenance")
    return {f"{p.stem}/{e['n']}": {**e, "row": p.stem} for p in g.records(root) for e in g.parse(p.read_text(errors="replace"))}


def board(root: Path) -> dict[str, dict]:
    g = guard("board")
    return {n: {**f, "row": n} for n, f in g.load(root) if not g.is_cos(n)}


def messages(root: Path) -> dict[str, dict]:
    g, parse, out = guard("inbox"), guard("board").parse, {}
    for box in sorted(p.name for p in g.store(root).iterdir() if p.is_dir()) if g.store(root).is_dir() else []:
        for p, f, read in g.messages(root, box):
            mark = parse(p.with_suffix(".read").read_text(errors="replace"))[0] if read else {}
            out[f"{box}/{p.stem}"] = {**f, **{k: mark[k] for k in ("read", "reader") if k in mark}}
    return out


def rulings(root: Path) -> dict[str, dict]:
    return {f"{row}/{n}": block for row, blocks in guard("decision_log").read(root).items() for n, block in enumerate(blocks, 1)}


def traces(root: Path) -> dict[str, dict]:
    g, out = guard("traces"), {}
    for p in sorted(g.store(root).glob("*.md")) if g.store(root).is_dir() else []:
        cells = HEADING.split(p.read_text(errors="replace"))
        out[p.stem] = {h.lower(): text.strip() for h, text in zip(cells[1::2], cells[2::2]) if h in g.FIELDS} | {"row": p.stem}
    return out


def incidents(root: Path) -> dict[str, dict]:
    m = dyadlib.load_module(dyadlib.PKG / "scripts" / "incidents.py", "dyad_native_incidents")
    p = m.log_path(root)
    return {str(n): f for n, f in enumerate(m.parse_text(p.read_text(errors="replace")), 1)} if p.is_file() else {}


def audits(root: Path) -> dict[str, dict]:
    m, out = dyadlib.load_module(dyadlib.PKG / "scripts" / "audits.py", "dyad_native_audits"), {}
    for p in sorted(m.audits_dir(root).glob("*.md")) if m.audits_dir(root).is_dir() else []:
        if m.DATED.match(p.name):
            text = p.read_text(errors="replace")
            out[p.stem] = {"name": p.stem, "title": text.lstrip().split("\n", 1)[0].lstrip("# "), "text": text}
    return out


def charters(root: Path) -> dict[str, dict]:
    return {c["seat"]: c for c in guard("seats").charters(root)}


def presence(root: Path) -> dict[str, dict]:
    return {f["_path"].removesuffix(".md"): f for f in guard("sessions").read_all(root)}


def positions(root: Path) -> tuple[dict[str, dict], dict[str, dict], dict[str, dict]]:
    """(the units, the areas among them, the home), put together by the Units view's own collector."""
    import project_operation as page
    import project_units as pu
    b = guard("board")
    got = pu.collect(root, page.as_of(root))[0]
    units, areas, home, tracked = {}, {}, {}, {}
    programs = pu.programs(got)
    for head, under in programs:
        tracked |= {u.name: head.name for u in under if head is not None}
    for u in got:
        ids = lambda items: [f"#{i}" for i, _ in items]
        units[u.name] = {**vars(u), "charter": (u.charter or {}).get("seat", ""), "rows": ids(u.rows), "projects": ids(u.projects), "tracked-by": tracked.get(u.name, "")}
    for head, under in programs:
        if head is None:
            continue
        names = [u.name for u in under]
        if head.home:
            cos = next((f for n, f in b.load(root) if b.is_cos(n) and head.name in f.get("holder", "")), {})
            heads = {h.name for h, _ in programs if h is not None and not h.home}
            home[head.name] = {**units[head.name], "areas": sorted(heads), "units": names, "board": cos, "question": cos.get("question", "")}
        else:
            areas[head.name] = {**units[head.name], "domain": (head.charter or {}).get("domain", ""), "units": names}
    return units, areas, home


# ---- what the system follows, and how it is built: each from the clone at `root`, never from the core that reads it
OWN = "this system"


def script(name: str):
    return dyadlib.load_module(dyadlib.PKG / "scripts" / f"{name}.py", f"dyad_native_{name}")


def code():
    """The module that reads the checks as text. It builds on this one, so it is loaded at use."""
    import code_records
    return code_records


def core_of(root: Path) -> Path | None:
    """The core's tree in the clone at `root`, None where it holds none."""
    return root / "dyad" if (root / "dyad" / "VERSION").is_file() else None


def parts(root: Path) -> list[tuple[str, str, Path]]:
    """(name, version, directory) of the core and of each craft the clone holds."""
    pkg = core_of(root)
    return [(n, (d / "VERSION").read_text(errors="replace").strip(), d) for n, d in [(dyadlib.CORE_CRAFT, pkg), *((d.name, d) for d in dyadlib.craft_dirs(pkg))]] if pkg else []


class Shelf(dict):
    """Records by key, each told where it comes from and its version. A name is its key; where a name is taken, by the core first,
    then a craft, the key says whose it is: `<craft>/<name>`. `named` finds one as its own home would call it."""
    def __init__(self, root: Path):
        super().__init__()
        self.homes, self.at = [*parts(root), (OWN, "", root)], {}

    def put(self, home: str, name: str, got) -> None:
        """`got` gives the fields; a record its parser cannot read says so, and hides no other."""
        version = next(v for n, v, _ in self.homes if n == home)
        key = self.at[home, name] = f"{home}/{name}" if name in self else name
        try:
            fields = got() if callable(got) else got
        except (ValueError, KeyError, TypeError, AttributeError, IndexError, OSError) as x:
            fields = dict.fromkeys(("text", "description", "what"), f"It is not in the form this core reads: {type(x).__name__}.") | {"name": name}
        self[key] = {**fields, "from": home, "version": version}

    def put_file(self, p: Path, got, name: str = "") -> None:
        home = next((n for n, _, d in self.homes if p.is_relative_to(d)), OWN)
        self.put(home, name or p.stem, got)


def listed(d: Path) -> list[Path]:
    return [p for p in sorted(d.glob("*.md")) if p.stem.lower() != "readme" and not p.is_symlink()] if d.is_dir() else []


def host(root: Path) -> Path | None:
    try:
        return root / dyadlib.host_path(root)
    except ValueError:
        return None


def titled(text: str) -> tuple[str, str]:
    """(the title, the first paragraph after it)."""
    first, _, rest = text.lstrip().partition("\n")
    return first.lstrip("# ").strip(), next((x.strip() for x in rest.split("\n\n") if x.strip() and not x.lstrip().startswith("#")), "")


def part(text: str, heading: str) -> str:
    """What stands under the first `## ` heading that opens with `heading`."""
    cells = HEADING.split(text)
    return next((t.strip() for h, t in zip(cells[1::2], cells[2::2]) if h.startswith(heading)), "")


def once(items) -> list[str]:
    return list(dict.fromkeys(items))


def rule_keys(text: str) -> list[str]:
    return [f"Rule-{n}" for n in once(guard("references")._RULE.findall(text))]


CHANGED = re.compile(r"\b(?:(steward) )?(?:d-work|ledger) #(\d+)")
BOOK = re.compile(r"(?:playbooks|runbooks)/([a-z0-9-]+)\.md")
GUARD_FILE = re.compile(r"\b((?:dyad|crafts/[a-z0-9-]+)/guards/[\w/]+\.py)\b")


def rule_paths(root: Path) -> list[tuple[Path, int | None]]:
    """(a Rule's file, its number) of the core's Rules, then each craft's and this system's own, which have none."""
    core = [(p, n) for n, p in sorted(dyadlib.rule_files(core_of(root)).items())] if core_of(root) else []
    h = host(root)
    own = [d / "rules" for n, _, d in parts(root) if n != dyadlib.CORE_CRAFT] + [h / "rules"] * bool(h)
    return core + [(p, None) for d in own for p in listed(d)]


def rule_names(root: Path) -> dict[tuple[str, str], str]:
    """{(whose Rule, its name): its key}, no Rule read."""
    out = Shelf(root)
    for p, n in rule_paths(root):
        out.put_file(p, {}, f"Rule-{n}" if n else "")
    return out.at


def rules(root: Path) -> Shelf:
    g, refs, out = guard("rules"), guard("references"), Shelf(root)
    def fields(p: Path, number: int | None = None) -> dict:
        text = p.read_text(errors="replace")
        title = titled(text)[0]
        return {"number": number, "name": title.partition(": ")[2] or title, "intent": g._line_after(text, "**Intent:**"), "target": g._line_after(text, "**Target:**"), "boundaries": part(text, "Boundaries"),
                "conditions": part(text, "Conditions"), "set": next((l[4:].strip() for l in text.splitlines() if l.startswith("Set:")), ""), "rules": [k for k in rule_keys(text) if k != f"Rule-{number}"],
                "records": sorted(once(Path(x).stem for x in refs._PROVENANCE.findall(text)), key=lambda x: not x.startswith(f"rule-{number}-")), "play-books": once(re.findall(r"playbooks/([a-z0-9-]+)\.md", text)), "decision-records": guard("dmc").citations(text) + re.findall(r"dmc/([a-z0-9-]+)\.jsonld", text),
                "changed-by": once(f"{who + ' ' if who else ''}#{n}" for who, n in CHANGED.findall(part(text, "Provenance"))), "guards": once(code().label(x) for x in GUARD_FILE.findall(text)), "text": text}
    for p, n in rule_paths(root):
        out.put_file(p, lambda p=p, n=n: fields(p, n), f"Rule-{n}" if n else "")
    return out


def playbooks(root: Path) -> Shelf:
    prof, out = script("playbook_profile"), Shelf(root)
    for _, _, d in parts(root):
        for p in listed(d / "playbooks"):
            def fields(p=p, d=d) -> dict:
                text = p.read_text(errors="replace")
                title, purpose = titled(text)
                return {"name": p.stem, "title": title, "purpose": purpose, "steps": [f"{s['section']} {s['step']}: {s['title']}" for s in prof.steps(text) if s["step"] != "-"],
                        "run-book": f"{'' if d == core_of(root) else d.name + ':'}{p.stem}" if (d / "runbooks" / p.name).is_file() else "", "decision-records": guard("dmc").citations(text),
                        "rules": rule_keys(text), "commands": once(prof.COMMAND.findall(text)), "text": text}
            out.put_file(p, fields)
    return out


def runbooks(root: Path) -> Shelf:
    """Keyed as the runner names a run-book: `<name>`, or `<craft>:<name>`."""
    m, out = script("runbook"), Shelf(root)
    for name, p in m.all_runbooks(root).items():
        def fields(p=p, name=name) -> dict:
            text = p.read_text(errors="replace")
            return {"name": name, "title": titled(text)[0], "commands": [f"{name}/{c.name}" for c in m.parse_text(text)], "sections": m.sections(text),
                    "play-book": p.stem if (p.parent.parent / "playbooks" / p.name).is_file() else "", "decision-records": guard("dmc").citations(text), "text": text}
        out.put_file(p, fields, name)
    return out


def commands(root: Path) -> Shelf:
    m, out = script("runbook"), Shelf(root)
    for name, p in m.all_runbooks(root).items():
        for c in m.parse_text(p.read_text(errors="replace")):
            out.put_file(p, {**{("class" if k == "cls" else k): getattr(c, k) for k in ("name", "cls", "role", "undo", "postcondition", "scope", "section")}, "run-book": name, "run": c.cmd}, f"{name}/{c.name}")
    return out


DMC_FIELDS = {"identifier": "identifier", "name": "name", "description": "description", "dyad:decides": "decides", "dyad:inputs": "inputs", "hasDefinedTerm": "outcomes", "dyad:precedence": "precedence",
              "dyad:default": "default", "dyad:tunables": "preferences", "dyad:judgedBy": "judged", "dyad:home": "home", "dyad:alsoIn": "home", "dyad:owner": "rules"}   # the guard's key -> the schema's field


def decisions(root: Path) -> Shelf:
    g, out = guard("dmc"), Shelf(root)
    said = lambda v: v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
    def fields(p: Path) -> dict:
        d = json.loads(p.read_text(errors="replace"))
        homes = [x for x in [d.get("dyad:home"), *(d.get("dyad:alsoIn") or [])] if isinstance(x, str)]
        judged = d.get("dyad:judgedBy") or {}
        named = lambda where: once(Path(x).stem for x in homes if f"{where}/" in x and x.endswith(".md"))
        return {"identifier": d.get("identifier"), "name": d.get("name"), "description": d.get("description"), "decides": d.get("dyad:decides"), "inputs": [" ".join(said(x).split()) for x in d.get("dyad:inputs") or []],
                "outcomes": {o["termCode"]: f"when {o.get('dyad:when', '')}; then {o.get('dyad:then', '')}" for o in d.get("hasDefinedTerm") or []}, "precedence": said(d.get("dyad:precedence") or ""), "default": said(d.get("dyad:default") or ""),
                "judged": judged.get("dyad:kind"), "implementation": said(judged.get("dyad:implementation") or ""), "home": ", ".join(homes), "rules": rule_keys(" ".join([str(d.get("dyad:owner", "")), *(f"Rule-{n}" for x in homes for n in re.findall(r"RULE-(\d+)-", x))])),
                "play-books": named("playbooks"), "run-books": named("runbooks"), "preferences": g.tunable_keys(d)}
    for _, p, _ in g.records(root, core_of(root) or root / "dyad"):
        out.put_file(p, lambda p=p: fields(p))
    return out


def falsified(root: Path) -> Shelf:
    g, pkg, out = guard("records"), core_of(root) or root / "dyad", Shelf(root)
    extra = [p for n, _, d in parts(root) if n != dyadlib.CORE_CRAFT for p in (*listed(d / "falsification"), *listed(d / "falsification" / "rules"))]
    for p in [*g.record_files(root, pkg), *extra]:
        def fields(p=p) -> dict:
            text = p.read_text(errors="replace")
            about = re.match(r"rules?((?:-\d+)+)-", p.stem)
            return {"name": p.stem, "title": titled(text)[0], "attacks": sum(len(rows) for _, rows in g.attack_tables(text)), "rules": [f"Rule-{n}" for n in re.findall(r"\d+", about.group(1))] if about else [], "text": text}
        if p.stem.lower() != "readme":
            out.put_file(p, fields)
    return out


def terms(root: Path) -> Shelf:
    """The core's vocabulary, then each craft's, whose terms are keyed `<craft>:<term>`, as Rule-6 writes them."""
    g, out, known = guard("vocabulary"), Shelf(root), rules(root)
    for home, _, d in parts(root):
        p = d / "vocabulary" / ("VOCABULARY.md" if home == dyadlib.CORE_CRAFT else "CRAFT.md")
        if not p.is_file():
            continue
        text = p.read_text(errors="replace")
        if home == dyadlib.CORE_CRAFT:
            for term, definition, whose, used in g.parse(text):
                out.put(home, term, {"term": term, "definition": definition, "owner": f"Rule-{whose}" if whose.isdigit() else whose, "rules": [f"Rule-{whose}"] if whose.isdigit() else [], "used-by": [f"Rule-{n}" for n in used.split()]})
        else:
            for term, definition, whose in g.parse_craft(text):
                out.put(home, f"{home}:{term}", {"term": term, "definition": definition, "owner": home, "rules": [known.at[home, r] for r in whose.split() if (home, r) in known.at]})
    return out


def preferences(root: Path) -> Shelf:
    g, out, plain = dyadlib.load_guard("preferences", "preferences"), Shelf(root), dyadlib.plain
    at = lambda p: {plain(r[0]).strip(): [plain(c).strip() for c in (*r, "", "", "", "")[:4]] for r in g.parse(p.read_text(errors="replace"))[1] if r and r[0]} if p.is_file() else {}
    pkg = core_of(root)
    shipped, here = at(pkg / "templates" / "PREFERENCES.md") if pkg else {}, at(g.preferences_path(root))
    asked = {}
    for key, d in decisions(root).items():
        for name in d.get("preferences", []):
            asked.setdefault(name, []).append(key)
    for name in {**here, **shipped}:
        _, value, allowed, read = here.get(name) or shipped[name]
        out.put(OWN if name in here else dyadlib.CORE_CRAFT, name, {"key": name, "value": value if name in here else "", "allowed": allowed, "read-by": read, "shipped": shipped.get(name, ("", "", ""))[1], "rules": rule_keys(read),
                                                                      "decision-records": asked.get(name, []) + [x for x in re.findall(r"dmc/([a-z0-9-]+)\.jsonld", read) if x not in asked.get(name, [])]})
    return out


def events(root: Path) -> dict[str, dict]:
    m, out = script("runbook"), {}
    known = {m.event_instance(n): n for n in m.all_runbooks(root)}
    d = m.events_dir(root)
    for p in sorted(d.glob("*.jsonl")) if d.is_dir() else []:
        try:
            got = m.read_events(p)
        except ValueError:
            continue                                                  # the events guard names the line; the others are read
        for x in got:
            if not isinstance(x, dict):
                continue
            name = known.get(str(x.get("instance", "")), "")
            out[str(x.get("id", f"{p.stem}-{len(out)}"))] = {**{k.replace("_", "-"): v for k, v in x.items()}, "run-book": name, "command": f"{name}/{x.get('name', '')}" if name else ""}
    return out


def ops_scripts(root: Path) -> dict[str, dict]:
    g, out = dyadlib.find_guard(dyadlib.HOST_CORPUS, "ops_scripts"), {}
    d = g.ops_dir(root) if g and host(root) else None
    for p in sorted(d.glob("*.sh")) if d and d.is_dir() else []:
        text = p.read_text(errors="replace")
        out[p.stem] = {"name": p.stem, **{h[2:].rstrip(":"): g._line_after(text, h) for h in g.HEADERS}}
    return out


def changelog(root: Path) -> dict[str, dict]:
    g, out = dyadlib.find_guard(dyadlib.HOST_CORPUS, "changelog"), {}
    p = g.changelog_path(root) if g and host(root) else None
    if p is None or not p.is_file():
        return out
    header, rows_ = g.parse(p.read_text(errors="replace"))
    scripts = ops_scripts(root)
    for n, r in enumerate(rows_, 1):
        got = dict(zip([h.strip().lower() for h in header], r))
        out[str(n)] = {**{k: got.get(k, "") for k in g.FIELDS}, "ops-scripts": [x for x in once(re.findall(r"([\w.-]+)\.sh\b", got.get("action", ""))) if x in scripts], "events": once(g._EVENT.findall(got.get("outcome", "")))}
    return out


# ---- releases: put together from the plan, the tree, the rows' entries and the tags
def _git(root: Path, *a: str) -> str:
    r = subprocess.run(["git", *a], cwd=root, capture_output=True, text=True, errors="replace", env=dyadlib.git_env(), timeout=120)
    return r.stdout if r.returncode == 0 else ""


def tag_of(component: str, number: str) -> str:
    """The tag of a part's number, the bundle's for no part."""
    return dyadlib.load_guard("infra", "bundle").tag_name(component, number) if component else f"v{number}"


def plan_text(root: Path) -> tuple[str, str]:
    """(the home's `release-plan` line, when its board was written)."""
    g = guard("board")
    got = [(f["release-plan"], f.get("since", "")) for n, f in g.load(root) if g.is_cos(n) and f.get("release-plan")]
    return got[0] if got else ("", "")


def bundle_of(root: Path) -> tuple[str, list[tuple[str, str]], str]:
    g = dyadlib.load_guard("infra", "bundle")
    p = g.bundle_path(root)
    text = p.read_text(errors="replace") if p.is_file() else ""
    return (*g.parse(text), text) if text else ("", [], "")


def release_tags(root: Path) -> dict[str, dict]:
    """{tag: its commit, its day and its message} of every tag that is a release's, in the order they were made."""
    form, out = script("release").TAG_RE, {}
    for entry in _git(root, "for-each-ref", "refs/tags", "--sort=creatordate", "--format=%(refname:short)%1f%(objectname)%1f%(*objectname)%1f%(creatordate:short)%1f%(objecttype)%1f%(contents)%1e").split("\x1e"):
        cells = entry.strip("\n").split("\x1f")
        if len(cells) == 6 and form.fullmatch(cells[0]):
            out[cells[0]] = {"commit": cells[2] or cells[1], "date": cells[3], "notes": cells[5].strip() if cells[4] == "tag" else ""}
    return out


def releases(root: Path) -> dict[str, dict]:
    """Every release this clone can name, its state read from what the clone holds: `published`, its tag is here; `cut`, a row's
    release entry names its commit; `ready`, the tree holds its number; `warned`, a major in the plan that a published release's
    notes name; `planned`, the plan names it. A clone without the tags, or of a system that only installs, sees less."""
    rel, number = script("release"), lambda tag: rel.TAG_RE.fullmatch(tag)["ver"]
    got, tags, live = {}, release_tags(root), {n: v for n, v, _ in parts(root)}
    version, components, text = bundle_of(root)
    notes = {m.group(1): body.strip() for m, body in ((re.match(r"Release notes \((\d+\.\d+\.\d+)\)", h), t) for h, t in zip(*(lambda c: (c[1::2], c[2::2]))(HEADING.split(text)))) if m}
    def one(tag: str) -> dict:
        m = rel.TAG_RE.fullmatch(tag)
        return got.setdefault(tag, {"tag": tag, "component": m["craft"] or "bundle", "number": m["ver"], "rows": [], "answered": [], "state": "planned"})
    for tag, t in tags.items():
        one(tag).update(t, state="published")
    for r in rows(root).values():
        for e in (x.strip() for x in r["disposed"].split(";")):
            for gate in rel.GATES:
                if (x := rel.parse_entry(e, gate)) and rel.TAG_RE.fullmatch(x[0]):
                    f = one(x[0]); f["rows"].append(f"#{r['id']}"); f["answered"].append(e)
                    f |= {"commit": f.get("commit") or x[1], "archive": f.get("archive") or x[2], "state": f["state"] if f["state"] == "published" else "cut"}
    installed = installed_here(root)                              # a part this system only runs is not this system's to release
    for name, v in [*((n, v) for n, v in live.items() if n not in installed), *([("", version)] if version else [])]:
        if re.fullmatch(r"\d+\.\d+\.\d+", v) and (f := one(tag_of(name, v)))["state"] == "planned":
            f["state"] = "ready"
    planned, _ = plan_text(root)
    for tag in once(m.group(0) for m in rel.TAG_RE.finditer(planned)):
        f = one(tag); f["plan"] = "release-plan"
        if f["state"] == "planned" and number(tag).endswith(".0.0") and any(re.search(rf"\b{re.escape(number(tag))}\b", t["notes"] + notes.get(number(n), "")) for n, t in tags.items()):
            f["state"] = "warned"
    before, mine = {}, set(rows(root))
    for tag in tags:
        f, name = got[tag], got[tag]["component"]
        path = {dyadlib.CORE_CRAFT: "dyad", "bundle": "."}.get(name, f"crafts/{name}")
        if prev := before.get(name):                                 # the work since the tag before it, cited in its commits
            cited = guard("prs").cited(_git(root, "log", "--format=%B", f"{prev}..{f['commit']}", "--", path))
            f["rows"] += [f"#{i}" for i in cited if str(i) in mine]
        before[name] = f["commit"]
    for tag, f in got.items():
        name = f["component"]
        f |= {"rows": once(f["rows"]), "notes": "\n\n".join(x for x in (f.get("notes", ""), notes.get(f["number"], "") if name == "bundle" else "") if x), "craft": name if name in live else "",
              "bundle": "bundle" if (version == f["number"] if name == "bundle" else (name, f["number"]) in components) else ""}
        f["theme"] = f["notes"].split("\n", 1)[0].lstrip("# ")[:200]
    return dict(sorted(got.items(), key=lambda x: (x[1]["component"], dyadlib.semver_tuple(x[1]["number"]))))


def release_plans(root: Path) -> dict[str, dict]:
    text, when = plan_text(root)
    if not text:
        return {}
    tags = once(m.group(0) for m in script("release").TAG_RE.finditer(text))
    return {"release-plan": {"name": "Coming releases", "text": text, "releases": tags, "rows": [f"#{i}" for i in once(guard("references").hash_ids(text))], "updated": when}}


def bundles(root: Path) -> dict[str, dict]:
    version, components, text = bundle_of(root)
    live = {n for n, _, _ in parts(root)}
    return {"bundle": {"name": "The bundle", "version": version, "components": dict(components), "crafts": [n for n, _ in components if n in live], "releases": [tag_of(n, v) for n, v in components], "text": text}} if text else {}


def crafts(root: Path) -> dict[str, dict]:
    g, out = dyadlib.load_guard("craft", "crafts"), {}
    have, got = installed_here(root), set(releases(root))
    for name, version, d in parts(root):
        p = g.parse(d)
        out[name] = {"name": name, "version": version, "requires": p["requires"].split(), "seeds": p["seeds"].split(), "holds": [x for x in g.DIRS if p[x]],
                     "release": t if (t := tag_of(name, version)) in got else "", "installed": name if name in have else ""}
    return out


def installed_here(root: Path) -> set[str]:
    """The parts this system installed and did not write, by its craft registry."""
    try:
        return set(script("craft").registry_rows(root))
    except (OSError, ValueError, KeyError):
        return set()


def installations(root: Path) -> dict[str, dict]:
    m, out = script("craft"), {}
    try:
        got = m.registry_rows(root)
    except (OSError, ValueError, KeyError):
        return out
    live, tags = {n for n, _, _ in parts(root)}, release_tags(root)
    for name, r in got.items():
        commit, _, day = _git(root, "log", "-1", "--format=%H%x1f%cs", f"-G^\\| *{re.escape(name)} *\\|", "--", "crafts/REGISTRY.md").strip().partition("\x1f")
        out[name] = {"system": guard("sessions").system_handle(root), "craft": name if name in live else "", **{k: r.get(k, "") for k in ("version", "source", "sha256", "d-work")}, "since": day, "commit": commit, "release": t if (t := tag_of(name, r.get("version", ""))) in tags else ""}
    return out


READERS = {"unit": lambda root: positions(root)[0], "area": lambda root: positions(root)[1], "home": lambda root: positions(root)[2], "charter": charters, "presence": presence,
           "row": rows, "project": projects, "plan": plans, "provenance": provenance, "board-entry": board, "message": messages, "ruling": rulings, "trace": traces,
           "incident": incidents, "audit": audits,
           "rule": rules, "play-book": playbooks, "run-book": runbooks, "command": commands, "decision-record": decisions, "falsification-record": falsified, "term": terms, "preference": preferences,
           "change-log-row": changelog, "event": events, "ops-script": ops_scripts,
           "guard": lambda root: code().guards(root), "function": lambda root: code().functions(root),
           "release": releases, "release-plan": release_plans, "bundle": bundles, "craft": crafts, "installation": installations}
INVARIANTS = [("reader-names-are-schema-names", lambda: all(map(lib.schema_name, READERS)))]   # crafts/syseng/rules/invariants.md


def read(root: Path, name: str) -> dict[str, dict]:
    """Every record of one schema kept in a form of its own: {its key: {field: value}}. KeyError for a schema with no reader. The clone
    at `root` may hold an older core or none: what it lacks gives no record, and one record no parser takes hides no other."""
    t = lib.shipped_types()[0][name]
    return {key: fitted(t, got) for key, got in READERS[name](root).items()}


dyadlib.enforce(INVARIANTS, __name__)
