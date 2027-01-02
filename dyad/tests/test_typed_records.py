"""typed_records.py, the record library (Rule-16 Store, steward d-work #53), over the example store of
`dyad/templates/records/` and one more invented type.

- The example store: every kind of field once, its type, view, record and document without a problem; one core example.
- A type is data: a new type, one file and no code, gets its checks, its commands and its listing. One that names a core
  field, holds another key, or a wrong value of one, or hides a credential is refused.
- A view narrows: it may hide and close, and one that opens what a type closes, or names what is not there, is refused.
- Reading and every core rule with no package installed; a wrong kind, a table, an unknown key and no TOML are refused, with the
  line where Python gives one. Lengths and choices are pydantic's. With a package missing a write is refused in one line.
- A change writes the changed lines alone: comments, order, spacing and line ends stay, byte for byte.
- `new` and `set`: ids past every branch's, moves, values read by their kind, untrusted values never shown, nothing written on
  a refusal.
Every test that writes is skipped, with the install line as its reason, where pydantic or tomlkit is not installed."""
import contextlib, datetime, io, os, shutil, subprocess, sys, tempfile, unittest, unittest.mock
from pathlib import Path
PKG = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PKG / "scripts"))
import dyadlib
lib = dyadlib.load_module(PKG / "scripts" / "typed_records.py", "typed_records_test")
INST = "agent-corpus"
EXAMPLE = PKG / "templates" / "records"
TODAY = "2027-01-02"
PLOT = (EXAMPLE / "record-type" / "garden-plot.toml").read_text()
VIEW = (EXAMPLE / "record-view" / "weekly-check.toml").read_text()
VIEW = VIEW.replace("weekly-check", "v")
def schema(name, title, more, status="active", kind="record-type"):
    return f'id = "{name}"\ntype = "{kind}"\ntitle = "{title}"\nstatus = "{status}"\narea = "shelf"\ncreated = 2027-01-02\nupdated = 2027-01-02\nby = "operator"\nsource = "prompt #3"\n{more}'
BOOK = schema("library-book", "Library book", 'start = "shelved"\nstatuses = { shelved = ["lent"], lent = ["shelved"] }\nneeds.lent = ["lent-to"]\n[fields]\nshelf = { kind = "text", required = true, edit = true }\nlent-to.kind = "text"\n')
NEEDS = unittest.skipUnless(not lib.lacking(), f"a write needs: pip install {' '.join(lib.lacking())}")
LIMITS = unittest.skipUnless(lib.has_pydantic(), "pydantic is not installed")


def git(d, *a):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=d, check=True, capture_output=True, text=True, env=dyadlib.git_env()).stdout.strip()


class Base(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()).resolve(); self.addCleanup(shutil.rmtree, self.root, True)
        patch = unittest.mock.patch.dict(os.environ, {"DYAD_INSTANCE": INST}); patch.start(); self.addCleanup(patch.stop)
        git(self.root, "init", "-q", "-b", "main"); git(self.root, "config", "user.name", "t"); git(self.root, "config", "user.email", "t@t")
        self.put("record-type/garden-plot.toml", PLOT); self.put("record-type/library-book.toml", BOOK)
        rows = self.root / INST / "d-work" / "rows"; rows.mkdir(parents=True)
        (rows / "3.md").write_text("id: 3\ntitle: garden\nopened: 2027-01-01\nstate: open\ndisposed: \nrefs: \n")
        self.commit("start")
    def put(self, rel, text):
        p = self.root / INST / "records" / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(text if isinstance(text, bytes) else text.encode()); return p
    def commit(self, words="an edit"):
        git(self.root, "add", "-A"); git(self.root, "commit", "-qm", words); return self.head()
    def head(self):
        return git(self.root, "rev-parse", "HEAD")
    def file(self, n=1):
        return self.root / INST / "records" / "garden-plot" / f"garden-plot-{n}.toml"
    def plot(self, n=1, **over):
        """A record file; each value of `over` is TOML text, None leaves the line out."""
        f = {"id": f'"garden-plot-{n}"', "type": '"garden-plot"', "title": '"Bed one"', "status": '"empty"', "area": '"garden"', "created": TODAY, "updated": TODAY,
             "by": '"agent"', "source": '"prompt #3"', "soil": '"clay"', **{k.replace("_", "-"): v for k, v in over.items()}}
        return self.put(f"garden-plot/garden-plot-{n}.toml", "".join(f"{k} = {v}\n" for k, v in f.items() if v is not None))
    def bad(self):
        return "\n".join(": ".join(x) for x in lib.check_store(self.root) if "pydantic is not installed" not in x[1])
    def run_cli(self, *a):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), unittest.mock.patch.object(dyadlib, "utc_date", lambda: TODAY):
            rc = lib.main(list(a), self.root)
        return rc, out.getvalue(), err.getvalue()


class ExampleTests(Base):
    def test_the_example_store_has_every_kind_and_no_problem(self):
        shutil.rmtree(self.root / INST / "records"); shutil.copytree(EXAMPLE, self.root / INST / "records")
        self.assertEqual(self.bad(), ""); types, records, _ = lib.load(self.root); views, bad = lib.load_views(self.root); self.assertEqual(bad, [])
        t, r, v = types["garden-plot"], records["garden-plot-1"], views["weekly-check"]
        self.assertEqual({f.kind for f in t.own}, set(lib.KINDS)); self.assertEqual((t.title, t.first, t.moves["empty"], t.moves["archived"]), ("Garden plot", "empty", ("planted", "archived"), ()))
        self.assertEqual((r.fields["sown"], r.fields["size"], r.fields["watered"], r.fields["tools"]), (datetime.date(2027, 1, 5), 4.5, True, ["spade", "rake"]))
        self.assertIn("first row until noon.\nMove", r.fields["remarks"]); self.assertIn("Dug in the autumn", r.documents["garden-plot-1-history.md"])
        self.assertEqual([(f.name, f.edit) for f in lib.view_fields(v, t)], [("title", False), ("crop", False), ("watered", True), ("sown", False), ("remarks", True)])
        self.assertEqual(r.fields["yield"], {"2025": 9, "2026": 12.5}); self.assertEqual({x.type for x in records.values()}, {"garden-plot", "record-type", "record-view"}); self.assertEqual(r.version, git(self.root, "hash-object", str(self.file())))


class TypeTests(Base):
    def refused(self, text, name="garden-plot"):
        with self.assertRaises(lib.Refused) as e:
            lib.parse_type(name, text)
        return str(e.exception)
    def test_a_type_cannot_touch_the_core(self):
        for f in lib.FIELDS:
            self.assertIn("is a core field", self.refused(PLOT.replace("[needs]", f'[fields.{f}]\nkind = "text"\n[needs]')), f)
        self.put("record-type/garden-plot.toml", PLOT.replace("[statuses]", "optional = ['area']\n[statuses]")); self.assertIn("record-type/garden-plot.toml: it holds a field its type does not have", self.bad())
        self.assertEqual(lib.parse_type("garden-plot", PLOT.replace('empty = ["planted"]', 'empty = ["planted"]\narchived = ["empty"]')).moves["planted"], ("resting", "archived"))
    def test_each_wrong_value_is_named(self):
        for a, b, say in (('kind = "text"  ', 'kind = "prose"  ', "field `crop` is a table of"), ('kind = "text"  ', 'size = 3\nkind = "text"  ', "field `crop` is a table of"), ('choices = ["clay", "loam", "sand"]', "", "`choices`"),
                          ('choices = ["clay", "loam", "sand"]', 'choices = ["clay", "clay"]', "`choices`"), ('kind = "date"', 'choices = ["a"]\nkind = "date"', "`choices`"), ('to = "garden-plot"', 'to = ["a"]', "may name one type"), ('kind = "date"', 'to = "garden-plot"\nkind = "date"', "may name one type"),
                          ("required = true", 'required = "yes"', "true or false"), ("[fields.crop]", "[fields.Crop]", "lower-case"), ('empty = ["planted"]', 'empty = "planted"', "in `statuses`, line 1"), ('start = "empty"', 'start = "gone"', "`start`"),
                          ('start = "empty"', 'start = "archived"', "`start`"), ('planted = ["crop", "sown"]', 'planted = ["colour"]', "`needs` names"), ('planted = ["crop", "sown"]', 'gone = ["crop"]', "`needs` names"), ('start = "empty"', 'start = "empty"\nextends = "pond"', "`extends` names"),
                          ('start = "empty"', 'start = "empty"\nextends = "record-type"', "`extends` names"), ("[statuses]", "[stored]\npath = 3\n[statuses]", "`stored` is a table"), ('title = "Garden plot"', 'title = "a"\ntitle = "b"', "(at line"), ("[statuses]", "[statuses", "(at line")):
            self.assertIn(a, PLOT); self.assertIn(say, self.refused(PLOT.replace(a, b, 1)), b)
        for name in ("../x", "Plot", "plot-3"):
            self.assertIn("a schema's name", self.refused(PLOT.replace('id = "garden-plot"', f'id = "{name}"'), name))
        self.assertIn("nested too deep", self.refused("a = " + "[" * 5000))
        for a, b, say in (('to = "garden-plot"', 'to = "pond"', "links to the type `pond`, which does not exist"), ("# An example record type", "# x", ""), ('title = "Garden plot"', 'title = "password: hunter2"', "holds a password"), ('status = "active" ', 'status = "on" ', "`status` is none of"), ('by = "operator"', "", "`by` is required")):
            self.assertIn(a, PLOT); self.put("record-type/garden-plot.toml", PLOT.replace(a, b, 1)); self.assertIn(say, self.bad()); self.assertEqual(bool(say), bool(self.bad()))
        self.put("record-type/garden-plot.toml", PLOT); self.put("record-type/row.toml", schema("row", "Row", 'start = "a"\nstatuses.a = []\n')); self.assertIn("another schema has this name already", self.bad())
    def test_a_type_extends_one_other_and_only_adds(self):
        more = 'extends = "garden-plot"\nstatuses.resting = ["empty"]\nfields.glass = { kind = "yes/no" }\nfields.near = { kind = "list", to = "garden-plot" }\n'
        self.put("record-type/glass-house.toml", schema("glass-house", "Glass house", more)); self.assertEqual(self.bad(), "")
        t = lib.load(self.root)[0]["glass-house"]; base = lib.parse_type("garden-plot", PLOT)
        self.assertEqual([f.name for f in t.own], [*(f.name for f in base.own), "glass", "near"]); self.assertEqual((t.first, t.moves["resting"], t.needs), ("empty", ("planted", "archived", "empty"), base.needs)); self.assertIn(("near", "garden-plot"), t.links)
        two = self.plot(2).read_text().replace("garden-plot-2", "glass-house-1").replace("garden-plot", "glass-house"); self.plot(1, beside='"glass-house-1"'); self.put("glass-house/glass-house-1.toml", two + 'near = ["garden-plot-1", "glass-house-1"]\n'); self.assertEqual(self.bad(), "")      # one of its kind is one of the other
        for text, say in ((more + 'fields.crop = { kind = "text" }\n', "already a field of `garden-plot`"), (more.replace('"garden-plot"', '"glass-house"', 1), "`extends` names")):
            self.put("record-type/glass-house.toml", schema("glass-house", "Glass house", text)); self.assertIn(say, self.bad())
        self.put("record-type/glass-house.toml", schema("glass-house", "Glass house", more)); self.put("record-type/hot-house.toml", schema("hot-house", "Hot house", 'extends = "glass-house"\n')); self.assertIn("extends none itself", self.bad())
    def test_a_draft_is_used_by_nothing_and_a_retired_one_makes_no_new_record(self):
        self.plot(1); self.put("record-type/garden-plot.toml", PLOT.replace('status = "active" ', 'status = "draft" ')); self.assertIn("garden-plot: its type is a draft", self.bad())
        self.put("record-type/garden-plot.toml", PLOT.replace('status = "active" ', 'status = "retired" ')); self.assertEqual(self.bad(), ""); self.commit()
        if not lib.lacking():
            self.assertIn("is retired, so no new record is made", self.run_cli("new", "garden-plot", "title=x", "area=x", "source=prompt #3", "soil=clay")[2])
    def test_a_schema_may_say_its_records_are_kept_elsewhere(self):
        self.put("record-type/seed-list.toml", schema("seed-list", "Seed list", 'stored = { path = "garden/seeds.csv", form = "table", change = "by hand" }\nfields.title = { kind = "text" }\n')); self.assertEqual(self.bad(), "")
        t = lib.schemas(self.root)["seed-list"]; self.assertEqual((t.store, t.form, t.read_only, [f.name for f in t.fields]), ("garden/seeds.csv", "table", True, ["title"]))
        self.put("seed-list/seed-list-1.toml", "a = 1"); self.assertIn("seed-list: records of this type are kept in a form of their own", self.bad())
        t = lib.schemas(self.root)["garden-plot"]; self.assertEqual((t.store, t.form, t.read_only, t.home, dict(t.links)["beside"]), ("records/garden-plot/garden-plot-<n>.toml", "toml", False, "", "garden-plot")); self.assertEqual(lib.schemas(self.root)["row"].home, dyadlib.CORE_CRAFT)
    def test_a_change_to_a_type_in_use_checks_every_record_under_it(self):
        self.plot(1); self.plot(2, soil='"sand"', crop='"peas"'); self.put("record-view/v.toml", VIEW); self.commit(); types, records, _ = lib.load(self.root); before = records["garden-plot"]
        def breaks(**tables):
            return lib.breaks(types, records, lib.replace(before, fields={**before.fields, **tables}), {3})
        f = before.fields["fields"]; self.assertEqual(breaks(), []); got = breaks(fields={**f, "depth": {"kind": "number", "required": True}})
        self.assertEqual(got, ["garden-plot-1: `depth` is required and empty", "garden-plot-2: `depth` is required and empty"])
        self.assertIn("record-view/v.toml: `show` is a list", " ".join(breaks(fields={k: v for k, v in f.items() if k != "crop"}, needs={}))); self.assertIn("cannot be a draft", " ".join(breaks(status="draft")))
        if not lib.lacking():
            self.assertIn("garden-plot-2: `soil` is not one of its choices", " ".join(breaks(fields={**f, "soil": {**f["soil"], "choices": ["clay", "loam"]}})))
            got = self.run_cli("set", "garden-plot", "start=planted")
            self.assertEqual(got[0], 0, got)
    @NEEDS
    def test_a_draft_from_a_toml_file(self):
        f = self.root / "kites-2.toml"; f.write_text('title = "x"\nSpan = 3\nred = true\nflown = 2027-01-01\nnotes = "a\\nb"\nwho = ["a"]\nat = 2027-01-01T10:00:00\n[more]\na = 1\n'); self.commit()
        rc, out, err = self.run_cli("type-from", str(f), "--area", "sky"); self.assertEqual((rc, err), (0, "")); t = lib.schemas(self.root)["kites"]
        self.assertEqual({x.name: x.kind for x in t.own}, {"span": "number", "red": "yes/no", "flown": "date", "notes": "note", "who": "list", "more": "table"}); self.assertEqual((t.status, self.bad()), ("draft", ""))
        for a, say in ((("type-from", "gone.toml"), "cannot be read"), (("type-from", str(f), "--name", "row"), "a name never given before"), (("type-from", str(f), "--name", "../x"), "a name never given before")):
            rc, _, err = self.run_cli(*a); self.assertEqual(rc, 1); self.assertIn(say, err)
    @NEEDS
    def test_a_new_type_is_one_file_and_no_code(self):
        self.put("record-type/kite.toml", schema("kite", "Kite", 'start = "built"\n[statuses]\nbuilt = ["flown"]\n[fields]\nspan = {kind="number", required=true}\nwindy = {kind="yes/no"}\n[needs]\nflown = ["windy"]\n'))
        self.commit(); self.assertIn("kite  Kite", self.run_cli("types")[1])
        given = ("title=Red one", "area=sky", "source=document kites.txt")
        self.assertIn("`span` is required and empty", self.run_cli("new", "kite", *given)[2])
        self.assertIn("`span` is not a number", self.run_cli("new", "kite", *given, "span=wide")[2])
        rc, out, _ = self.run_cli("new", "kite", *given, "span=1.5"); self.assertEqual((rc, out.splitlines()[-1]), (0, f"{INST}/records/kite/kite-1.toml"))
        self.assertIn("`windy` must be filled when the status is flown", self.run_cli("set", "kite-1", "status=flown")[2])
        self.assertEqual(self.run_cli("set", "kite-1", "status=flown", "windy=no")[0], 0)                       # `false` is an answer, not an empty field
        self.assertEqual(self.run_cli("list", "kite", "--status", "flown")[1], "kite-1 [flown] sky: Red one\n"); self.assertEqual(self.bad(), "")


class ViewTests(Base):
    def setUp(self):
        super().setUp(); self.types = lib.load(self.root)[0]
    def refused(self, a, b, name="v"):
        self.assertIn(a, VIEW)
        with self.assertRaises(lib.Refused) as e:
            lib.parse_view(name, VIEW.replace(a, b, 1), self.types)
        return str(e.exception)
    def test_a_view_that_widens_or_names_nothing_is_refused(self):
        show, edit = 'show = ["title", "crop", "watered", "sown", "remarks"]', 'edit = ["watered", "remarks"]'
        for a, b, say in ((edit, edit + "\nread-only = true", "opens nothing"), (edit, 'edit = ["size"]', "opens size, which a type of this view keeps closed"), (edit, 'edit = ["created"]', "opens created"), (edit, 'edit = ["area"]', "`show` leaves out"), (show, 'show = ["colour"]', "`show` is a list"),
                          (show, 'show = "title"', "`show` is a list"), ('types = ["garden-plot"]', 'types = ["pond"]', "`types` is a list"), ('types = ["garden-plot"]', "", "`types` is a list"), ('order = ["area", "-sown"]', 'order = ["-colour"]', "`order` is a list"),
                          ('group = "area"', 'group = "colour"', "`group` is one"), ('status = ["planted", "resting"]', "colour = 1", "`only` is a table"), ('status = ["planted", "resting"]', "sown = 3", "`only.sown` holds"), ('status = ["planted", "resting"]', "status = []", "`only.status` holds"),
                          ('types = ["garden-plot"]', 'types = ["pond", "garden-plot"]', "`types` is a list")):
            self.assertIn(say, self.refused(a, b), b)
        both = 'types = ["garden-plot", "library-book"]'
        self.assertEqual(lib.parse_view("v", VIEW.replace('types = ["garden-plot"]', both), self.types).types, ("garden-plot", "library-book"))
        self.put("record-view/v.toml", VIEW.replace(edit, 'edit = ["size"]')); self.assertIn("record-view/v.toml: `edit` opens size", self.bad())
        self.put("record-view/v.toml", VIEW.replace(edit, "rule = 1")); self.assertIn("a field its type does not have", self.bad())
    def test_it_selects_orders_and_closes(self):
        self.plot(1, status='"planted"', crop='"a"', sown="2027-01-01", area='"yard"'); self.plot(2, status='"planted"', crop='"a"', sown="2027-01-03"); self.plot(3); self.plot(4, status='"planted"', crop='"a"', sown="2027-01-05"); self.plot(5, status='"resting"')
        records = [r for r in lib.load(self.root)[1].values() if r.type == "garden-plot"]; v = lib.parse_view("v", VIEW, self.types)
        self.assertEqual([r.id[-1] for r in lib.select(v, records)], ["4", "2", "5", "1"])              # by area, then the newest sowing, none last
        w = lib.parse_view("v", 'id = "v"\ntypes = ["garden-plot"]\n', self.types); self.assertEqual(len(lib.select(w, records)), 5)
        self.assertEqual(lib.view_fields(w, self.types["garden-plot"]), self.types["garden-plot"].fields)   # nothing named, nothing narrowed
        none = lib.parse_view("v", 'id = "v"\ntypes = ["garden-plot"]\nread-only = true\n', self.types); self.assertFalse(any(f.edit for f in lib.view_fields(none, self.types["garden-plot"])))


class RuleTests(Base):
    """Every test here reads alone, so it runs, and passes, with no package installed."""
    def setUp(self):
        super().setUp(); patch = unittest.mock.patch.object(lib, "lacking", lambda: ["pydantic==2.13.5", "tomlkit==0.15.3"]); patch.start(); self.addCleanup(patch.stop)
    def test_a_good_store_passes_and_an_absent_one_too(self):
        self.plot(1, crop='"beans"', beside='"garden-plot-2"', refs='["#3", "garden-plot-2"]', project='"#3"', watered="false", history='"garden-plot-1.md"'); self.plot(2, size="2", remarks='"""\na\tb\nc"""', tools="[]", crop='""')
        self.put("garden-plot/garden-plot-1.md", "# Long\n\nText.\n"); self.assertEqual(self.bad(), "")
        self.assertEqual(lib.check_store(self.root), [("", "warning: pydantic is not installed, so no length and no choice was checked; the core rules were")])
        r = lib.load(self.root)[1]["garden-plot-2"].fields; self.assertNotIn("tools", r); self.assertNotIn("crop", r)          # an empty one is no value
        shutil.rmtree(self.root / INST / "records"); self.assertEqual(lib.check_store(self.root), [])
    def test_each_core_rule(self):
        for over, say in (({"area": None}, "`area` is required and empty"), ({"title": '""'}, "`title` is required"), ({"status": '"gone"'}, "`status` is none of"), ({"status": '"planted"'}, "`crop` must be filled"),
                          ({"by": '"robot"'}, "`by` is none of"), ({"source": '"a friend"'}, "`source` starts with"), ({"source": '" "'}, "`source` starts with"), ({"beside": '"garden-plot-9"'}, "links to no garden-plot"), ({"refs": '["#9"]'}, "`refs` names something"),
                          ({"project": '"garden-plot-1 garden-plot-1"'}, "`project` names something"), ({"colour": '"red"'}, "a field its type does not have"), ({"crop": '"a\\nb"'}, "a line break"), ({"crop": '"a\\u2028b"'}, "a line break"), ({"tools": '["a\\nb"]'}, "a line break"),
                          ({"remarks": '"a\\u001bb"'}, "a control character"), ({"crop": f'"ghp_{"a" * 36}"'}, "holds a GitHub token"), ({"remarks": '"x\\npassword = hunter2"'}, "holds a password"), ({"tools": '["abc@group.calendar.google.com"]'}, "holds a calendar id"),
                          ({"id": '"garden-plot-2"'}, "differ"), ({"type": '"library-book"'}, "differ"), ({"history": '"../x.md"'}, "the name of a file beside"), ({"history": '"garden-plot-2.md"'}, "the name of a file beside"), ({"history": '"garden-plot-1-a.md"'}, "a file that is not there")):
            self.plot(1, **over); self.assertIn(say, self.bad(), str(over)); self.assertNotIn("hunter2", self.bad())
        self.plot(1, history='"garden-plot-1.md"'); self.put("garden-plot/garden-plot-1.md", "password: hunter2"); self.assertIn("the file `history` names holds a password", self.bad())
    def test_a_wrong_kind_and_no_toml_are_refused(self):
        for over, say in (({"size": '"12"'}, "`size` is not a number"), ({"size": "true"}, "`size` is not a number"), ({"size": "nan"}, "`size` is not a number"), ({"sown": '"2027-01-01"'}, "`sown` is not a date"), ({"sown": "2027-01-01T00:00:00Z"}, "`sown` is not a date"),
                          ({"created": "12"}, "`created` is not a date"), ({"watered": '"yes"'}, "`watered` is not yes or no"), ({"tools": '"spade"'}, "`tools` is not a list"), ({"tools": "[1]"}, "`tools` is not a list"), ({"crop": "3"}, "`crop` is not 1 to 4000"), ({"crop": "{a = 1}"}, "`crop` is not"),
                          ({"title": "3"}, "`title` is not"), ({"status": "[]\n[more]\na = 1"}, "a field its type does not have"), ({"sown": "2027-02-30"}, "it is not TOML"), ({"crop": '"a"\ncrop = "b"'}, "it is not TOML: Cannot overwrite a value (at line"), ({"crop": "beans"}, "(at line 11, column")):
            self.plot(1, **over); self.assertIn(say, self.bad(), str(over))
    def test_what_is_no_file_of_the_store_is_named(self):
        self.plot(1); self.put("garden-plot/notes.txt", "x"); self.put("garden-plot/stray.md", "x"); self.put("pond/pond-1.toml", "a = 1"); self.put("garden-plot/garden-plot-02.toml", 'id = "garden-plot-02"\ntype = "garden-plot"\n'); self.put("garden-plot/garden-plot-8.toml", b"\xff\xfe")
        self.file(7).symlink_to(self.file(1)); got = self.bad()
        for say in ("garden-plot/notes.txt: not a file of the store", "garden-plot/stray.md: no record names this file", "pond: no record type", "garden-plot-02.toml: its name", "garden-plot-7.toml: not a file of the store", "garden-plot-8.toml: not readable"):
            self.assertIn(say, got)
    def test_without_the_packages_a_write_is_refused_in_one_line(self):
        self.plot(1); self.commit(); before = self.file().read_bytes()
        for a in (("set", "garden-plot-1", "crop=x"), ("new", "garden-plot", "title=x")):
            rc, _, err = self.run_cli(*a); self.assertEqual(rc, 1); self.assertEqual(err.count("\n"), 1); self.assertIn("python3 -m pip install pydantic==2.13.5 tomlkit==0.15.3", err)
        self.assertEqual(self.file().read_bytes(), before)
    def test_the_pins_are_the_manifests(self):
        cells = {c[0]: c[2] for c in map(dyadlib.split_cells, (PKG / "infrastructure" / "INFRASTRUCTURE.md").read_text().splitlines()) if len(c) > 2}
        for name, pin in lib.PINS.items():
            self.assertTrue(cells[name].startswith(f"{pin} pinned"), name)


@LIMITS
class LimitTests(Base):
    def test_lengths_and_choices_are_pydantics(self):
        for over, say in (({"soil": '"mud"'}, "one of its choices (clay, loam, sand)"), ({"crop": f'"{"x" * 4001}"'}, "`crop` is not 1 to 4000"), ({"size": "1e16"}, "`size` is not a number"), ({"tools": str(["a"] * 201)}, "`tools` is not a list of 1 to 200"), ({"tools": '[""]'}, "`tools` is not")):
            self.plot(1, **over); self.assertIn(say, self.bad(), str(over)[:60])


@NEEDS
class WriteTests(Base):
    GIVEN = ("title=Bed: one #1", "area=garden", "source=prompt #3", "soil=clay")
    def test_a_change_writes_the_changed_lines_alone(self):
        text = (EXAMPLE / "garden-plot" / "garden-plot-1.toml").read_text(); fields = lib.parse_record(text)
        out = lib.rewritten(text, {**{k: v for k, v in fields.items() if k != "tools"}, "crop": 'peas "early" #2', "size": 5, "watered": False, "remarks": "one\ntwo \\ three\n", "refs": ["#3"]})
        gone = [l for l in text.splitlines() if l not in out.splitlines()]
        self.assertEqual([l.split(" =")[0] for l in gone if "=" in l], ["crop", "size", "watered", "tools"]); self.assertIn('by = "operator"                       # who changed it last', out)
        self.assertEqual([l for l in text.splitlines() if l.startswith("#")], [l for l in out.splitlines() if l.startswith("#")])
        self.assertEqual(lib.rewritten(text, fields), text)
        odd = '# top\r\nsize   =  2.50   # square metres\r\ncrop="a" # c\r\ntools = [\r\n  "b", # one\r\n]\r\n# last'
        self.assertEqual(lib.rewritten(odd, {"size": 2.5, "crop": "z", "tools": ["b"]}), odd.replace('crop="a"', 'crop="z"'))
        self.assertEqual(lib.parse_record(lib.rewritten(odd, {"size": 3, "crop": "a", "tools": ["b"], "sown": datetime.date(2027, 1, 1)}))["sown"], datetime.date(2027, 1, 1))
        for v in ('a"""b', "\n\nx", "x\\", 'end"', "\ttab\n", "\u00e9 \U0001f331\n'''", " lead\ntrail "):
            self.assertEqual(lib.parse_record(lib.rewritten(text, {**fields, "remarks": v}))["remarks"], v, repr(v))
    def test_new_then_set(self):
        rc, _, err = self.run_cli("new", "garden-plot", *self.GIVEN, "refs=#3", "watered=no", "tools=spade, rake"); self.assertEqual((rc, err), (0, ""))
        p = self.file(); self.assertEqual(p.read_text(), 'id = "garden-plot-1"\ntype = "garden-plot"\ntitle = "Bed: one #1"\nstatus = "empty"\narea = "garden"\ncreated = 2027-01-02\nupdated = 2027-01-02\nby = "agent"\n'
                                                         'source = "prompt #3"\nrefs = ["#3"]\nsoil = "clay"\nwatered = false\ntools = ["spade", "rake"]\n')
        p.write_text("# my note\n" + p.read_text()); self.commit("records: by hand\n\nDyad-Records: set")
        self.assertEqual(self.run_cli("set", "garden-plot-1", "status=planted", "crop=beans", "sown=2027-01-01", "refs=", "size=3")[0], 0)
        t = p.read_text(); self.assertTrue(t.startswith("# my note\n")); self.assertIn('status = "planted"', t); self.assertIn("sown = 2027-01-01\n", t); self.assertNotIn("refs", t)
        self.assertIn("nothing changed", self.run_cli("set", "garden-plot-1", "crop=beans")[1]); self.assertEqual(self.bad(), "")
        before, head = p.read_bytes(), self.head()
        for say, *a in (("cannot move from planted to empty", "status=empty"), ("`created` is not edited", "created=2020-01-01"), ("a field its type", "colour=red"), ("required and empty", "area="), ("`sown` is not a date", "sown=2027-02-30"), ("`size` is not a number", "size=1e3"),
                        ("is given twice", "crop=a", "crop=b"), ("a line break", "crop=a\nid = 1"), ("holds a password", "crop=password: hunter2")):
            rc, _, err = self.run_cli("set", "garden-plot-1", *a)
            self.assertEqual(rc, 1); self.assertIn(say, err); self.assertNotIn("hunter2", err); self.assertEqual((p.read_bytes(), self.head()), (before, head))
        self.assertIn("no record '../x' can be read", self.run_cli("set", "../x", "crop=a")[2]); self.assertIn("no record type", self.run_cli("new", "../x", "title=a")[2])
        self.assertIn("takes title", self.run_cli("new", "garden-plot", "id=garden-plot-9")[2])
    def test_an_id_is_never_given_again(self):
        self.run_cli("new", "garden-plot", *self.GIVEN); self.commit() if git(self.root, "status", "--porcelain") else None
        git(self.root, "checkout", "-qb", "side"); self.plot(4); self.commit("four")
        git(self.root, "checkout", "-q", "main"); self.assertFalse(self.file(4).exists())
        self.assertIn("garden-plot-5.toml", self.run_cli("new", "garden-plot", *self.GIVEN)[1])
        self.put("garden-plot/garden-plot-8.toml", "broken"); self.commit()
        self.assertIn("garden-plot-9.toml", self.run_cli("new", "garden-plot", *self.GIVEN)[1])
    def test_the_commands_answer_a_wrong_call(self):
        for a, say in (((), "usage: dyad record types"), (("bogus",), "usage:"), (("new", "garden-plot"), "usage: dyad record new"), (("list", "--area"), "--area takes a value"), (("set", "garden-plot-1", "crop"), "no `key=value`")):
            rc, _, err = self.run_cli(*a); self.assertEqual(rc, 1); self.assertIn(say, err)


if __name__ == "__main__":
    unittest.main()
