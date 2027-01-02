"""native_records.py and the shipped schemas (`dyad/schemas/`, steward d-work #53).

- Coverage: every kind of thing a guard checks and every store of `dyad/surface.md` S2 has a schema, or stands in `NOT_A_RECORD`
  with its reason or in `DUE`, the groups not yet written. One in none of them, or in two, fails; so does a name here that is gone.
- `record-type` and `record-view` are read by the rules `record-type` states; every shipped schema is such a record.
- No drift: where a guard or a script names its fields, the schema names the same; a row's states and moves are the ledger's.
- Each reader gives records whose fields and kinds are the schema's, over an invented system, and nothing over an empty one."""
import dataclasses, os, subprocess, sys, tempfile, unittest, unittest.mock
from pathlib import Path
PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG / "scripts"))
import dyadlib
import native_records as nr
import project_units as pu
import typed_records as lib
tu = dyadlib.load_module(Path(__file__).with_name("test_project_units.py"), "native_units_fixture")
OPTIONAL = {"presence": ("writer", "host", "holder")}
NOT_A_RECORD = {
    "pr": "on the hosting, shown as a link", "merge": "a commit, shown as a link", "reference": "a link between records", "test": "about code", "invariant": "about code", "name": "about code",
    "frame": "the list of files a session loads", "typed_record": "each has its own type's schema", "typed record": "each has its own type's schema",
    "record mark": "one commit's name, the library's own", "provenance legacy": "a list the provenance guard reads", "trace preview legacy": "a list the trace guard reads",
    "public remotes": "a list a fence reads", "private repos": "a list of hashes a fence reads", "evidence block": "printed, never a record of the system",
    "attention entry": "in the operator's own repository, outside this one", "operator attention store": "in the operator's own repository, outside this one"}
DUE = {"how it is built": ("component", "zone", "projector"),
       "with their craft": ("post", "specification")}


def shipped():
    return lib.shipped_types(PKG)[0]


class CoverageTests(unittest.TestCase):
    def test_every_guard_and_store_has_a_schema_or_a_reason(self):
        guards = {dyadlib.load_guard_file(py).ENTITY for py in dyadlib.guard_files()}
        surface = (PKG / "surface.md").read_text().split("## S2 Store formats")[1].split("\n## S3")[0]
        stores = {c[0] for c in map(dyadlib.split_cells, surface.splitlines()) if len(c) == 5 and c[0] not in ("store", "---")}
        self.assertIn("row", guards & stores)
        types = shipped(); covered = {t.stored.get("entity") for t in types.values()} | {s for t in types.values() for s in t.stored.get("stores", ())} | {t.name.replace("-", " ") for t in types.values() if t.name in lib.SCHEMAS}
        due = [x for xs in DUE.values() for x in xs]; listed = [*NOT_A_RECORD, *due]
        self.assertEqual(sorted((guards | stores) - covered - {*listed}), [], "write a schema in dyad/schemas/ or its craft's, or say here why it is no record")
        self.assertEqual(sorted(x for x in set(listed) if listed.count(x) > 1 or x in covered - {"provenance legacy", "trace preview legacy"}), [], "named twice, or written and still listed")
        crafts = {"post", "specification", "projector", "invariant", "name", "test"}      # a craft's guard: absent where the craft is
        self.assertEqual(sorted({*listed} - guards - stores - crafts), [], "listed, and no guard or store of that name is left")
    def test_each_schema_kept_in_its_own_form_has_a_reader(self):
        self.assertEqual({p.stem for p in (PKG / "schemas").glob("*.toml") if "stored" in lib.parse_record(p.read_text())}, set(nr.READERS))
    def test_a_crafts_schema_is_seen_where_the_craft_is(self):
        mine = {"change-log-row", "event", "ops-script"}; self.assertEqual({n for n, t in shipped().items() if t.home != dyadlib.CORE_CRAFT and t.stored.get("craft")}, mine if (PKG.parent / "crafts" / "sysadmin").is_dir() else set())
        with unittest.mock.patch.object(dyadlib, "craft_dirs", lambda *a: []):
            types, bad = lib.shipped_types.__wrapped__(PKG); self.assertEqual(bad, {}); self.assertFalse(mine & set(types)); self.assertIn("run-book", types)


class SchemaTests(unittest.TestCase):
    def test_every_shipped_schema_is_a_record_of_its_own_rules(self):
        types, bad = lib.shipped_types(PKG); self.assertEqual(bad, {}); ids = lib.ids_of(types, {})
        for p in sorted((PKG / "schemas").glob("*.toml")):
            rec = lib.Record(p.stem, "record-type", lib.parse_record(p.read_text()), {}, "")
            self.assertEqual(lib.record_problems(types["record-type"], rec, ids, set()), [], p.name); self.assertEqual(types[p.stem].status, "active")
    def test_home_and_area_are_units(self):
        types = shipped(); unit = {f.name for f in types["unit"].fields}
        for n, more in (("area", {"domain", "units"}), ("home", {"areas", "units", "question", "board"})):
            self.assertEqual({f.name for f in types[n].fields}, unit | more); self.assertEqual(types[n].extends, "unit")
    def test_the_fields_are_the_guards(self):
        g = lambda n: dyadlib.load_guard("agent", n)
        incidents = dyadlib.load_module(PKG / "scripts" / "incidents.py", "native_incidents")
        want = {"row": (*dyadlib.FIELDS, *dyadlib.OPTIONAL_FIELDS), "board-entry": (*g("board").FIELDS, "row"), "message": (*g("inbox").FIELDS, "read", "reader"), "presence": (*g("sessions").FIELDS, *OPTIONAL["presence"]),
                "charter": g("seats").MANDATE_COLUMNS, "ruling": g("decision_log").FIELDS, "provenance": (*g("provenance").FIELDS, "row"), "plan": (*(f.replace(" ", "-") for f in g("plans").FIELDS), "files"),
                "trace": (*(f.lower() for f in g("traces").FIELDS), "row"), "incident": incidents.FIELDS, "unit": (*(f.name for f in dataclasses.fields(pu.Unit)), "tracked-by")}
        infra, home = lambda n: dyadlib.load_guard("infra", n), ("from", "version"); word = lambda *xs: [x.strip().lower().replace(" ", "-").replace("_", "-") for x in xs]
        runbook, craft = nr.script("runbook"), nr.script("craft")
        want |= {"decision-record": ({nr.DMC_FIELDS[k] for k in g("dmc").FIELDS if k in nr.DMC_FIELDS} | {"implementation", "play-books", "run-books"}, *()), "craft": (*(f for f in word(*dyadlib.load_guard("craft", "crafts").FIELDS) if f not in dyadlib.load_guard("craft", "crafts").DIRS), "holds", "release", "installed"),
                 "installation": (*("craft" if f == "craft" else f for f in craft.REGISTRY_FIELDS), "system", "since", "commit", "release"), "event": (*word(*runbook.EVENT_FIELDS), "run-book", "command"),
                 "command": ("name", "run-book", "section", "run", *(f for f in word(*runbook.FIELDS) if f not in ("name", "cmd", "section")), *home)}
        want["decision-record"] = want["decision-record"][0] | set(home)
        if log := dyadlib.find_guard(dyadlib.HOST_CORPUS, "changelog"):
            want |= {"change-log-row": (*log.FIELDS, "ops-scripts", "events"), "ops-script": ("name", *(h[2:].rstrip(":") for h in dyadlib.find_guard(dyadlib.HOST_CORPUS, "ops_scripts").HEADERS))}
        else:
            want.pop("event")
        self.assertEqual({k for k in g("dmc").FIELDS if k not in nr.DMC_FIELDS}, {"@context", "@id", "@type", "isPartOf", "dyad:precedents"})
        for name, fields in want.items():
            self.assertEqual({f.name for f in shipped()[name].fields}, set(fields), name)
        row = shipped()["row"]; self.assertEqual({s: set(to) for s, to in row.moves.items()}, {s: set(to) for s, to in dyadlib.TRANSITIONS.items()})
        self.assertIn(row.first, dyadlib.NEW_STATES)
    def test_no_shipped_schema_is_changed_by_a_system(self):
        rec = lib.parse_record((PKG / "schemas" / "row.toml").read_text()); types, bad = lib.types_of({"row": rec}, shipped())
        self.assertIn("is shipped with the core", bad["row"]); self.assertEqual(types["row"].home, dyadlib.CORE_CRAFT)


class ReaderTests(unittest.TestCase):
    def fits(self, root):
        out = {}
        for name in sorted(set(nr.READERS) & set(shipped())):
            got, t = nr.read(root, name), shipped()[name]; out[name] = got; known = {f.name: f for f in t.fields}
            for key, fields in got.items():
                self.assertLessEqual(set(fields), set(known)); self.assertEqual([m for k, v in fields.items() if (m := lib.shape_problem(known[k], v))], [], f"{name} {key}")
        return out
    def test_an_invented_system(self):
        root = tu.fixture(self); inst = dyadlib.instance(root)
        for rel, text in {"d-work/provenance/1.md": "# Provenance #1\n\n## 1 prompt 2026-01-02\n```\nplant the garden\n```\n", "d-work/plans/1.md": "# Plan #1 — The garden\n\nbase commit: abcdef1\nfiles touched: a/b.md\n\n## Intent as read\nA garden.\n",
                          "d-work/traces/1.md": "# Trace #1\n\n## Timeline\nsoon\n\n## Limits\nnone\n", "audits/INCIDENTS.md": "| date | d-work | what | cause | consequence |\n|---|---|---|---|---|\n| 2026-01-02 | #1 | frost | cold | none |\n",
                          "audits/2026-01-02-garden.md": "# The garden\n\nText.\n", "d-work/decisions/1.md": "## c1\nrecord: replan\noutcome: replan\nrow: 1\nstatus: candidate\nsource: done\ndate: 2026-01-02\nfield.a: b\ninputs: x\n"}.items():
            p = inst / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text)
        got = self.fits(root)
        self.assertEqual(got["provenance"]["1/1"]["text"], "plant the garden"); self.assertEqual(got["plan"]["1"]["files"], ["a/b.md"]); self.assertEqual(got["trace"]["1"]["timeline"], "soon"); self.assertEqual(got["incident"]["1"]["d-work"], ["#1"])
        self.assertEqual(got["audit"]["2026-01-02-garden"]["title"], "The garden"); self.assertEqual(got["ruling"]["1/1"]["fields"], {"a": "b"})
        self.assertTrue(got["unit"] and got["row"] and got["message"] and got["board-entry"] and got["presence"]); (home,) = got["home"].values()
        self.assertTrue(home["home"]); self.assertEqual({*home["areas"]}, {*got["area"]}); self.assertLessEqual({*home.get("units", [])} | {*home["areas"]}, {*got["unit"]})
        for name, a in got["area"].items():
            self.assertTrue(all(got["unit"][u]["tracked-by"] == name for u in a.get("units", [])))
    def test_an_empty_system(self):
        with tempfile.TemporaryDirectory() as d:
            for a in (["init", "-q"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "x"]):
                subprocess.run(["git", *a], cwd=d, check=True, env=dyadlib.git_env())
            with unittest.mock.patch.dict(os.environ, {"DYAD_INSTANCE": "agent-corpus"}):
                self.assertEqual({n for n, got in self.fits(Path(d)).items() if got}, set())
    def test_live(self):
        got = self.fits(dyadlib.repo_root()); self.assertIn("Rule-1", got["rule"]); rule, book = got["rule"]["Rule-3"], got["run-book"]["craft"]
        self.assertEqual((rule["from"], rule["version"]), (dyadlib.CORE_CRAFT, (PKG / "VERSION").read_text().strip())); self.assertEqual(rule["records"][0], "rule-3-d-work"); self.assertIn("rule-3-d-work", got["falsification-record"])
        self.assertTrue(all(got["command"][c]["run-book"] == "craft" for c in book["commands"]))
        for name, field, to in (("play-book", "run-book", "run-book"), ("run-book", "play-book", "play-book"), ("decision-record", "preferences", "preference"), ("preference", "rules", "rule"), ("term", "rules", "rule"), ("term", "used-by", "rule")):
            named = {x for f in got[name].values() for x in ([f[field]] if isinstance(f.get(field), str) else f.get(field, []))}
            self.assertTrue(named, (name, field)); self.assertEqual(sorted(named - set(got[to])), [], (name, field))


class FollowedTests(unittest.TestCase):
    """What a system follows and how it is built, over an invented clone with a core of its own, smaller than the one that reads it."""
    def git(self, *a):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", *a], cwd=self.root, check=True, capture_output=True, env=dyadlib.git_env())
    def write(self, rel, text):
        p = self.root / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text)
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); self.root = Path(d.name)
        for env in ({"DYAD_INSTANCE": "agent-corpus"},):
            p = unittest.mock.patch.dict(os.environ, env); p.start(); self.addCleanup(p.stop)
        for k in ("DYAD_RUNBOOKS", "DYAD_OPS"):
            os.environ.pop(k, None)
        self.git("init", "-q")
        self.write("dyad/VERSION", "1.0.0\n"); self.write("crafts/garden/VERSION", "0.2.0\n")
        self.write("dyad/rules/RULE-1-plots.md", "# Rule-1: plots\n\n**Intent:** Keep each plot apart.\n**Target:** a plot\n\n## Conditions (triggers)\n- A seed is sown.\n\n## Provenance\nSown by d-work #4; see `../falsification/rules/rule-1-plots.md`.\n")
        self.write("dyad/falsification/rules/rule-1-plots.md", "# Plots\n\n| # | Attack | Result | Survivor |\n|---|---|---|---|\n| 1 | Mint spreads | confirmed | a pot |\n")
        self.write("dyad/playbooks/sow.md", "# Sowing\n\nSow by Rule-1 and `dmc:when-to-sow`.\n"); self.write("dyad/runbooks/sow.md", "# Run-book: sow\n")
        self.write("dyad/dmc/when-to-sow.jsonld", '{"identifier": "when-to-sow", "name": "When to sow", "dyad:home": "playbooks/sow.md", "dyad:owner": "Rule-1"}'); self.write("dyad/dmc/torn.jsonld", '{"identifier": ')
        self.write("crafts/garden/rules/plots.md", "# Plots\n\nSee Rule-1.\n"); self.write("workstation-corpus/rules/plots.md", "# Plots of this house\n")
        self.git("add", "."); self.git("commit", "-qm", "one (d-work #1)")
    def test_what_it_follows(self):
        got = lambda n: nr.read(self.root, n)
        rules = got("rule"); self.assertEqual({k: f["from"] for k, f in rules.items()}, {"Rule-1": dyadlib.CORE_CRAFT, "plots": "garden", f"{nr.OWN}/plots": nr.OWN}); self.assertEqual((rules["Rule-1"]["version"], rules["plots"]["version"]), ("1.0.0", "0.2.0"))
        self.assertEqual((rules["Rule-1"]["intent"], rules["Rule-1"]["changed-by"], rules["Rule-1"]["records"], rules["plots"]["rules"]), ("Keep each plot apart.", ["#4"], ["rule-1-plots"], ["Rule-1"]))
        self.assertEqual((got("play-book")["sow"]["run-book"], got("play-book")["sow"]["decision-records"], got("run-book")["sow"]["play-book"]), ("sow", ["when-to-sow"], "sow"))
        asked = got("decision-record"); self.assertEqual((asked["when-to-sow"]["play-books"], asked["when-to-sow"]["rules"]), (["sow"], ["Rule-1"])); self.assertIn("not in the form", str(asked["torn"]))
        self.assertEqual((got("falsification-record")["rule-1-plots"]["attacks"], got("falsification-record")["rule-1-plots"]["rules"]), (1, ["Rule-1"]))
    def test_a_releases_state_is_read(self):
        if not dyadlib.find_guard("infra", "bundle"):
            self.skipTest("no bundle guard")
        state = lambda: {t: f["state"] for t, f in nr.read(self.root, "release").items()}; core = "dyad-operator-v"
        self.assertEqual(state(), {f"{core}1.0.0": "ready", "garden-v0.2.0": "ready"})
        sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.root, capture_output=True, text=True, env=dyadlib.git_env()).stdout.strip()
        row = f"id: 1\ntitle: The first bed\nopened: 2026-01-02\nstate: open\ndisposed: 2026-01-02 Y plan; 2026-01-03 release-ready {core}1.0.0 at {sha} (archive {'a' * 64})\nrefs: \n"
        self.write("agent-corpus/d-work/rows/1.md", row); self.write("agent-corpus/d-work/board/_cos.md", f"holder: program\nrelease-plan: {core}1.1.0 (#1, a fence), then {core}2.0.0\nsince: 2026-01-03\n")
        got = nr.read(self.root, "release"); self.assertEqual({t: f["state"] for t, f in got.items()}, {f"{core}1.0.0": "cut", f"{core}1.1.0": "planned", f"{core}2.0.0": "planned", "garden-v0.2.0": "ready"}); self.assertEqual((got[f"{core}1.0.0"]["commit"], got[f"{core}1.0.0"]["archive"]), (sha, "a" * 64))
        plan = nr.read(self.root, "release-plan")["release-plan"]; self.assertEqual((plan["releases"], plan["rows"]), ([f"{core}1.1.0", f"{core}2.0.0"], ["#1"]))
        self.git("tag", "-a", f"{core}1.0.0", "-m", "The first beds. 2.0.0 will move the paths.")
        got = nr.read(self.root, "release"); self.assertEqual((got[f"{core}1.0.0"]["state"], got[f"{core}2.0.0"]["state"], got[f"{core}1.1.0"]["state"], got[f"{core}1.0.0"]["rows"]), ("published", "warned", "planned", ["#1"]))
        self.assertEqual(nr.read(self.root, "craft")["dyad-operator"]["release"], f"{core}1.0.0")


if __name__ == "__main__":
    unittest.main()
