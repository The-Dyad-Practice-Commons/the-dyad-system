"""typed_records.py, the record library (Rule-16 Store, steward d-work #53), over two invented types.

- A type is data: a third invented type, one file and no code, gets its checks, its commands and its listing.
- A type file that names a core field, holds another key or form of line, or hides a credential is refused.
- Front matter: what form editors write is read (quotes, any order, CRLF, folds, lists, null, a date kept as midnight);
  what a small reader could misread is refused by its line; what `render` writes, a YAML reader reads as the same text.
- Every core rule is broken once; a field of a wrong kind is pydantic's; without pydantic the rules run and writes refuse.
- `new` and `set`: each lands one records-only commit; ids past every branch's, moves, bodies kept, untrusted values never
  shown, nothing landed on a refusal.
- `reconcile`: what the operator changed by other commits is accepted and stamped, landed once, and nothing the second time;
  a failure, a deletion, a changed id or type stays as written and waits; the mark moves only when nothing is left; a
  missing mark, a rewritten history and a shallow clone are said."""
import contextlib, io, os, shutil, subprocess, sys, tempfile, unittest, unittest.mock
from pathlib import Path
PKG = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PKG / "scripts"))
import dyadlib
lib = dyadlib.load_module(PKG / "scripts" / "typed_records.py", "typed_records_test")
INST = "agent-corpus"
TODAY = "2027-01-02"
PLOT = (PKG / "templates" / "record-type.md").read_text()
BOOK = """---
title: Library book
statuses: ["shelved -> lent", 'lent -> shelved']
fields:
- shelf | text | required, edit | Shelf
- lent-to | text | edit | Lent to
rules:
  - lent needs lent-to
---
"""
NEEDS = unittest.skipUnless(lib.has_pydantic(), "pydantic is not installed")


def git(d, *a):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=d, check=True, capture_output=True, text=True, env=dyadlib.git_env()).stdout.strip()


class Base(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()).resolve(); self.addCleanup(shutil.rmtree, self.root, True)
        patch = unittest.mock.patch.dict(os.environ, {"DYAD_INSTANCE": INST}); patch.start(); self.addCleanup(patch.stop)
        git(self.root, "init", "-q", "-b", "main"); git(self.root, "config", "user.name", "t"); git(self.root, "config", "user.email", "t@t")
        self.put("types/garden-plot.md", PLOT); self.put("types/library-book.md", BOOK)
        rows = self.root / INST / "d-work" / "rows"; rows.mkdir(parents=True)
        (rows / "3.md").write_text("id: 3\ntitle: garden\nopened: 2027-01-01\nstate: open\ndisposed: \nrefs: \n")
        git(self.root, "add", "-A"); git(self.root, "commit", "-qm", "start")
    def put(self, rel, text):
        p = self.root / INST / "records" / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(text.encode()); return p
    def commit(self, words="an edit"):
        git(self.root, "add", "-A"); git(self.root, "commit", "-qm", words); return self.head()
    def head(self):
        return git(self.root, "rev-parse", "HEAD")
    def file(self, n=1):
        return self.root / INST / "records" / "garden-plot" / f"garden-plot-{n}.md"
    def plot(self, n=1, body="", **over):
        f = {"id": f"garden-plot-{n}", "type": "garden-plot", "title": "Bed one", "status": "empty", "area": "garden", "created": TODAY,
             "updated": TODAY, "by": "agent", "source": "'prompt #3'", "soil": "clay", **{k.replace("_", "-"): v for k, v in over.items()}}
        return self.put(f"garden-plot/garden-plot-{n}.md", "---\n" + "".join(f"{k}: {v}\n" for k, v in f.items() if v is not None) + "---\n" + body)
    def bad(self):
        return "\n".join(": ".join(x) for x in lib.check_store(self.root))
    def run_cli(self, *a):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), unittest.mock.patch.object(dyadlib, "utc_date", lambda: TODAY):
            rc = lib.main(list(a), self.root)
        return rc, out.getvalue(), err.getvalue()


class TypeTests(Base):
    def refused(self, text, name="plot"):
        with self.assertRaises(lib.Refused) as e:
            lib.parse_type(name, text)
        return str(e.exception)
    def test_the_template_is_a_type(self):
        t = lib.parse_type("garden-plot", PLOT)
        self.assertEqual((t.title, t.first, t.moves["empty"], t.moves["archived"]), ("Garden plot", "empty", ("planted", "archived"), ()))
        self.assertEqual(t.needs, {"planted": ("crop", "sown")})
        self.assertEqual([f.kind for f in t.own], ["text", "choice", "number", "date", "yes/no", "link"])
    def test_a_type_cannot_touch_the_core(self):
        head, tail = PLOT.split("fields:\n")
        for field in (*lib.FIELDS, "body"):
            self.assertIn("is a core field", self.refused(f"{head}fields:\n  - {field} | text | - | X\n{tail}"), field)
        self.assertIn("no other key", self.refused(PLOT.replace("rules:", "optional:\n  - area\nrules:")))
        self.assertIn("rule 1 is not", self.refused(PLOT.replace("planted needs crop, sown", "planted drops area")))
        self.assertIn("given twice", self.refused(PLOT.replace("title: Garden plot", "title: A\ntitle: B")))
    def test_each_wrong_line_is_named(self):
        for a, b, say in (("text | edit | What", "prose | edit | What", "field 1 is not"), ("choice(clay, loam, sand)", "choice", "only a choice lists"),
                          ("link(garden-plot)", "link(a, b)", "names one type at most"), ("crop | text | edit", "crop | text | free", "third part"),
                          ("- crop | text", "- soil | text", "named twice"), ("- crop | text", "- Crop | text", "lower-case"), ("empty -> planted", "empty", "status 1 is not"),
                          ("planted needs", "gone needs", "a status or a field"), ("title: Garden plot\n", "", "no `title`"),
                          ("It needs no code", "password: hunter2", "holds a password")):
            self.assertIn(a, PLOT); self.assertIn(say, self.refused(PLOT.replace(a, b, 1)), b)
        self.assertIn("a type's name", self.refused(PLOT, "types")); self.assertIn("a type's name", self.refused(PLOT, "../x"))
        self.assertIn("no status to start in", self.refused("---\ntitle: X\n---\n"))
        self.put("types/garden-plot.md", PLOT.replace("link(garden-plot)", "link(pond)"))
        self.assertIn("links to the type `pond`, which does not exist", self.bad())
    @NEEDS
    def test_a_new_type_is_one_file_and_no_code(self):
        self.put("types/kite.md", "---\ntitle: Kite\nstatuses:\n  - built -> flown\nfields:\n  - span | number | required, edit | Span\n  - windy | yes/no | edit | Flown in wind\nrules:\n  - flown needs windy\n---\n")
        self.commit(); self.assertIn("kite  Kite", self.run_cli("types")[1])
        given = ("title=Red one", "area=sky", "source=document kites.txt")
        self.assertIn("`span` is required and empty", self.run_cli("new", "kite", *given)[2])
        self.assertIn("`span` is not a number", self.run_cli("new", "kite", *given, "span=wide")[2])
        rc, out, _ = self.run_cli("new", "kite", *given, "span=1.5"); self.assertEqual((rc, out.splitlines()[-1]), (0, f"{INST}/records/kite/kite-1.md"))
        self.assertIn("`windy` must be filled when the status is flown", self.run_cli("set", "kite-1", "status=flown")[2])
        self.assertEqual(self.run_cli("set", "kite-1", "status=flown", "windy=yes")[0], 0)
        self.assertEqual(self.run_cli("list", "kite", "--status", "flown")[1], "kite-1 [flown] sky: Red one\n")
        self.assertEqual(self.bad(), "")


class FrontTests(unittest.TestCase):
    def read(self, body):
        return lib.front(f"---\n{body}\n---\n")[0]
    def test_what_an_editor_writes_is_read(self):
        for text, want in {"a: plain words, and (more)": "plain words, and (more)", "a: 'it''s'": "it's", 'a: "q \\"x\\" \\u00e9 \\uD83C\\uDF31"': 'q "x" \u00e9 \U0001f331',
                           "a:": "", "a: null": "", "a: ~": "", "a: ''": "", "a: \"#3\"": "#3", "a: 12": "12", "a: true": "true", "a: http://x.org/y": "http://x.org/y",
                           "a: >-\n  one\n  two": "one two", "a: one\n  two": "one two", "a: \"one\n  two\"": "one two", "a: one   ": "one", "a: x#y": "x#y",
                           "a:\n  - x\n  - \"#3\"": ["x", "#3"], "a:\n- x\n- y": ["x", "y"], "a: [x, \"y, z\", 'w']": ["x", "y, z", "w"], "a: []": [],
                           "a: [x,\n  y]": ["x", "y"], "# note\n\na: b": "b", "a: a -> b": "a -> b", "a: x | y": "x | y"}.items():
            self.assertEqual(self.read(text), {"a": want}, text)
        self.assertEqual(lib.front("\ufeff---\r\nb: 1\r\na: 2\r\n---\r\nOne\r\n\r\nTwo\r\n"), ({"b": "1", "a": "2"}, "One\n\nTwo\n"))
        self.assertEqual(lib.front("---\na: 1\n---"), ({"a": "1"}, ""))
        self.assertEqual(lib.front("---\na: 1\n---\n\n---\nx: y\n")[1], "\n---\nx: y\n")
    def test_what_could_be_misread_is_refused(self):
        for text in ("a: #3", "a: x #3", "a: b: c", "a: b:", "a: &x b", "a: *x", "a: !!str b", "a: {b: c}", "a:\n  b: c", "a:\n  - b: c", "a: 'open", "a: \"x\" y",
                     "a: 1\na: 2", "just words", "  a: 1", "a: [x, [y]]", "a: [x", "a: one\n\n  two", "a: %x", "a: @x", "a: `x`", "a: \"\\q\"", "a:\n  - x\n  y", "a: one\n  b: c",
                     "a: \"\\U00110000\"", "? a", "a: - x", "- a"):
            with self.assertRaises(lib.Refused, msg=text):
                self.read(text)
        for text in ("", "a: 1\n", "---\na: 1\n", "x\n---\na: 1\n---\n"):
            with self.assertRaises(lib.Refused, msg=text):
                lib.front(text)
    def test_what_is_written_reads_back_as_the_same_text(self):
        for v in ("plain", "no", "True", "12", "1.5", "2027-01-02", "#3", "a: b", "a #b", "- x", "it's \"q\" \\ x", "null", "~", "*x", "x:", "a  b", "\u00e9 \U0001f331", "=1+1", "0x1F", "1e3",
                  "!x", "{a}", "[a]", "a,b", "<b>&", "y", "%", "@me", "`x`", "-", "---", "|", ">", "a/b (c)", "12:30", "+1", ".5", "\xa0x"):
            self.assertEqual(lib.front(f"---\na: {lib.scalar(v)}\n---\n")[0], {"a": v}, v)
            self.assertTrue(lib.scalar(v) == v and v in ("plain", "a/b (c)", "a,b") or lib.scalar(v).startswith('"'), v)   # a doubtful value is quoted, so no YAML reader retypes it


class RuleTests(Base):
    def test_a_good_store_passes_and_an_absent_one_too(self):
        self.plot(1, crop="beans", beside="garden-plot-2", refs='\n  - "#3"\n  - garden-plot-2', project='"#3"', watered="true", body="Notes: a\n\nb\n"); self.plot(2, size="2.5", sown="2027-01-02T00:00:00.000Z")
        self.assertEqual(self.bad().replace(": warning: pydantic is not installed, so no field was checked against its kind; the core rules were", ""), "")
        r = lib.load(self.root)[1]
        self.assertEqual((r["garden-plot-1"].fields["refs"], r["garden-plot-1"].fields["watered"], r["garden-plot-2"].fields["sown"]), ("#3 garden-plot-2", "yes", TODAY))
        shutil.rmtree(self.root / INST / "records"); self.assertEqual(self.bad(), "")
    def test_each_core_rule_is_checked_without_pydantic(self):
        with unittest.mock.patch.object(lib, "has_pydantic", lambda: False):
            for over, say in (({"area": None}, "`area` is required and empty"), ({"title": "''"}, "`title` is required"), ({"status": "gone"}, "`status` is none of"),
                              ({"status": "planted"}, "`crop` must be filled"), ({"by": "robot"}, "`by` is none of"), ({"source": "a friend"}, "`source` starts with"),
                              ({"beside": "garden-plot-9"}, "links to no garden-plot"), ({"refs": '"#9"'}, "`refs` names something"), ({"project": "garden-plot-1 garden-plot-1"}, "names one thing"),
                              ({"colour": "red"}, "a field its type does not have"), ({"crop": '"a\\nb"'}, "a line break"), ({"crop": '"a\\u2028b"'}, "a line break"),
                              ({"crop": "ghp_" + "a" * 36}, "holds a GitHub token"), ({"crop": '"password: hunter2"'}, "holds a password"),
                              ({"crop": "abc@group.calendar.google.com"}, "holds a calendar id"), ({"id": "garden-plot-2"}, "differ"), ({"type": "library-book"}, "differ"), ({"crop": "[a]"}, "only `refs` does")):
                self.plot(1, **over); self.assertIn(say, self.bad(), str(over)); self.assertNotIn("hunter2", self.bad())
            self.plot(1, body="ok\npassword: hunter2\n"); self.assertIn("its text holds a password", self.bad())
            self.plot(1); self.assertEqual(self.bad(), ": warning: pydantic is not installed, so no field was checked against its kind; the core rules were")
            self.assertIn("pydantic is not installed", self.run_cli("set", "garden-plot-1", "crop=x")[2])
    @NEEDS
    def test_each_kind_is_pydantics(self):
        for over, say in (({"size": "big"}, "`size` is not a number"), ({"size": "1e3"}, "a number"), ({"sown": "2027-02-30"}, "`sown` is not a date"), ({"created": "soon"}, "`created` is not a date"),
                          ({"watered": "maybe"}, "yes or no"), ({"soil": "mud"}, "one of its choices (clay, loam, sand)"), ({"crop": "x" * 4001}, "1 to 4000")):
            self.plot(1, **over); self.assertIn(say, self.bad(), str(over))
    def test_what_is_no_record_file_is_named(self):
        self.plot(1)
        self.put("garden-plot/notes.txt", "x"); self.put("pond/pond-1.md", "---\n---\n"); self.put("garden-plot/garden-plot-02.md", "---\nid: garden-plot-02\ntype: garden-plot\n---\n")
        (self.root / INST / "records" / "garden-plot" / "garden-plot-7.md").symlink_to(self.root / INST / "records" / "garden-plot" / "garden-plot-1.md")
        self.put("garden-plot/garden-plot-8.md", "").write_bytes(b"\xff\xfe")
        got = self.bad()
        for say in ("garden-plot/notes.txt: not a record file", "pond: no record type", "garden-plot-02.md: its name", "garden-plot-7.md: not a record file", "garden-plot-8.md: not readable"):
            self.assertIn(say, got)


@NEEDS
class WriteTests(Base):
    GIVEN = ("title=Bed: one #1", "area=garden", "source=prompt #3", "soil=clay")
    def test_new_then_set(self):
        self.assertEqual(self.run_cli("new", "garden-plot", *self.GIVEN, "refs=#3", "watered=no")[0], 0)
        p = self.root / INST / "records" / "garden-plot" / "garden-plot-1.md"
        self.assertEqual(p.read_text(), '---\nid: garden-plot-1\ntype: garden-plot\ntitle: "Bed: one #1"\nstatus: empty\narea: garden\ncreated: 2027-01-02\nupdated: 2027-01-02\n'
                                        'by: agent\nsource: "prompt #3"\nrefs:\n  - "#3"\nsoil: clay\nwatered: false\n---\n')
        self.assertTrue(dyadlib.records_commit(self.root, "HEAD")); self.assertIn("Dyad-Records: new", git(self.root, "log", "-1", "--format=%B"))
        p.write_text(p.read_text() + "A note.\n"); self.commit("records: by hand\n\nDyad-Records: set")
        self.assertEqual(self.run_cli("set", "garden-plot-1", "status=planted", "crop=beans", "sown=2027-01-01", "refs=")[0], 0)
        t = p.read_text(); self.assertIn("status: planted", t); self.assertNotIn("refs", t); self.assertTrue(t.endswith("---\nA note.\n"))
        self.assertIn("nothing changed", self.run_cli("set", "garden-plot-1", "crop=beans")[1]); self.assertEqual(self.bad(), "")
        before, head = p.read_bytes(), self.head()
        for say, *a in (("cannot move from planted to empty", "status=empty"), ("`created` is not edited", "created=2020-01-01"), ("a field its type", "colour=red"), ("required and empty", "area="),
                        ("is given twice", "crop=a", "crop=b"), ("a line break", "crop=a\nid: x"), ("holds a password", "crop=password: hunter2")):
            rc, _, err = self.run_cli("set", "garden-plot-1", *a)
            self.assertEqual(rc, 1); self.assertIn(say, err); self.assertNotIn("hunter2", err); self.assertEqual((p.read_bytes(), self.head()), (before, head))
        self.assertIn("no record '../x' can be read", self.run_cli("set", "../x", "crop=a")[2])
        self.assertIn("no record type", self.run_cli("new", "../x", "title=a")[2])
        self.assertIn("takes title", self.run_cli("new", "garden-plot", "id=garden-plot-9")[2])
    def test_an_id_is_never_given_again(self):
        self.run_cli("new", "garden-plot", *self.GIVEN)
        git(self.root, "checkout", "-qb", "side"); self.plot(4); git(self.root, "add", "-A"); git(self.root, "commit", "-qm", "four")
        git(self.root, "checkout", "-q", "main"); self.assertFalse((self.root / INST / "records/garden-plot/garden-plot-4.md").exists())
        self.assertIn("garden-plot-5.md", self.run_cli("new", "garden-plot", *self.GIVEN)[1])
        self.put("garden-plot/garden-plot-8.md", "broken"); self.commit()
        self.assertIn("garden-plot-9.md", self.run_cli("new", "garden-plot", *self.GIVEN)[1])
    def test_the_commands_answer_a_wrong_call(self):
        for a, say in (((), "usage: dyad record types"), (("bogus",), "usage:"), (("new", "garden-plot"), "usage: dyad record new"), (("list", "--area"), "--area takes a value"), (("set", "garden-plot-1", "crop"), "no `key=value`")):
            rc, _, err = self.run_cli(*a); self.assertEqual(rc, 1); self.assertIn(say, err)


@NEEDS
class ReconcileTests(Base):
    def setUp(self):
        super().setUp()
        for n in (1, 2, 3):
            self.run_cli("new", "garden-plot", f"title=Bed {n}", "area=garden", "source=prompt #3", "soil=clay")
    def edit(self, n, *pairs, words="Update garden-plot (via an editor)"):
        t = self.file(n).read_text()
        for a, b in pairs:
            self.assertIn(a, t); t = t.replace(a, b)
        self.file(n).write_text(t); return self.commit(words)
    def waiting(self):
        return {Path(p).stem: v.said for p, v in lib.pending(self.root).waiting.items()}
    def test_what_the_library_wrote_waits_for_nothing(self):
        self.assertEqual(self.waiting(), {}); head = self.head()
        self.assertEqual(self.run_cli("reconcile")[:2], (0, "nothing to reconcile\n")); self.assertEqual(self.head(), head); self.assertIsNone(lib.resume_line(self.root))
    def test_a_batch_lands_once_and_a_failure_stays(self):
        self.edit(1, ("title: Bed 1", "title: 'Bed one'"), ("soil: clay", "soil: loam\nwatered: true")); self.edit(2, ("soil: clay", "soil: mud")); self.edit(3, ("---\nid", "---\n# a note\nid"), ("area: garden", "area: yard"))
        self.assertEqual(set(self.waiting()), {"garden-plot-1", "garden-plot-2", "garden-plot-3"})
        self.assertIn("3 edit(s) not yet reconciled, 1 of them not acceptable as written (garden-plot/garden-plot-2.md)", lib.resume_line(self.root))
        self.assertIn("garden-plot-2 [empty] garden: Bed 2 (not yet reconciled)", self.run_cli("list")[1])
        bad, head = self.file(2).read_bytes(), self.head()
        rc, out, _ = self.run_cli("reconcile")
        self.assertEqual(rc, 1); self.assertIn("accepted: garden-plot/garden-plot-1.md: title, soil, watered", out); self.assertIn("accepted: garden-plot/garden-plot-3.md: area", out)
        self.assertIn("not reconciled: garden-plot/garden-plot-2.md: `soil` is not one of its choices (clay, loam, sand)", out)
        self.assertEqual(git(self.root, "rev-list", "--count", f"{head}..HEAD"), "1"); self.assertTrue(dyadlib.records_commit(self.root, "HEAD")); self.assertEqual(self.file(2).read_bytes(), bad)
        day = git(self.root, "log", "-1", "--format=%cd", "--date=format-local:%Y-%m-%d", head)
        r = lib.load(self.root)[1]["garden-plot-1"].fields; self.assertEqual((r["by"], r["updated"], r["title"]), ("operator", day, "Bed one"))
        self.assertFalse((self.root / INST / "records" / dyadlib.RECORDS_MARK).exists())              # something is left: no mark
        head = self.head(); self.assertEqual(self.run_cli("reconcile")[0], 1); self.assertEqual((self.head(), set(self.waiting())), (head, {"garden-plot-2"}))
        self.assertIn("run `dyad record reconcile` first", self.run_cli("set", "garden-plot-2", "soil=clay")[2])
        fixed = self.edit(2, ("mud", "sand")); self.assertEqual(self.run_cli("reconcile")[0], 0)
        self.assertEqual(lib.mark_of(self.root, "HEAD"), fixed); self.assertEqual(self.waiting(), {}); self.assertEqual(self.bad(), "")
        self.edit(1, ("area: garden", "area: shed")); self.assertEqual(list(self.waiting()), ["garden-plot-1"]); self.assertEqual(lib.pending(self.root).note, "")
    def test_a_deletion_or_a_changed_making_is_told_and_never_undone(self):
        self.file(1).unlink(); self.commit(); self.edit(2, ("garden-plot-2", "garden-plot-9")); self.edit(3, ("created: 2027-01-02", "created: 2020-01-01"))
        head, got = self.head(), self.waiting()
        self.assertIn("was deleted or renamed", got["garden-plot-1"]); self.assertIn("`id` and `type` differ", got["garden-plot-2"]); self.assertIn("`created` changed", got["garden-plot-3"])
        self.assertEqual(self.run_cli("reconcile")[0], 1); self.assertEqual(self.head(), head); self.assertFalse(self.file(1).exists())
        git(self.root, "mv", str(self.file(3)), str(self.file(3).with_name("bed.md"))); self.commit(); got = self.waiting()
        self.assertIn("deleted or renamed", got["garden-plot-3"]); self.assertIn("differ", got["bed"])
        git(self.root, "checkout", "-q", f"{head}~3", "--", str(self.file(1))); self.commit() ; self.assertNotIn("garden-plot-1", self.waiting())   # put back as it was: nothing waits
    def test_a_status_move_is_read_through_the_saves(self):
        self.edit(1, ("status: empty", "status: resting")); self.assertIn("cannot move from empty to resting", self.waiting()["garden-plot-1"])
        self.edit(2, ("status: empty", "status: planted"), ("soil: clay", "soil: clay\ncrop: beans\nsown: 2027-01-01")); self.edit(2, ("status: planted", "status: resting"))
        self.assertEqual(self.waiting()["garden-plot-2"], "status, crop, sown")
    def test_an_untrusted_edit_is_refused_and_not_repeated(self):
        self.edit(1, ("title: Bed 1", 'title: "password: hunter2"')); self.edit(2, ("title: Bed 2", "title: {a: b}")); self.edit(3, ("title: Bed 3", 'title: "a\\nid: garden-plot-1"'))
        out = self.run_cli("reconcile")[1]; self.assertNotIn("hunter2", out); self.assertNotIn("accepted", out)
        for say in ("holds a password", "quote this value", "a line break"):
            self.assertIn(say, out)
    def test_one_broken_file_is_not_its_neighbours_problem(self):
        self.run_cli("set", "garden-plot-2", "beside=garden-plot-1"); self.file(1).write_text("broken"); self.commit()
        bad = lib.check_store(self.root, lib.pending(self.root).waiting); self.assertEqual([w for w, _ in bad], ["garden-plot/garden-plot-1.md"])
        self.file(1).unlink(); self.commit(); self.assertEqual(lib.check_store(self.root, lib.pending(self.root).waiting), [])
    def test_no_mark_a_lost_mark_and_a_shallow_clone_are_said(self):
        self.edit(1, ("area: garden", "area: shed")); self.assertIn("no mark yet", lib.pending(self.root).note)
        self.run_cli("reconcile"); mark = self.root / INST / "records" / dyadlib.RECORDS_MARK
        mark.write_text(f"---\ncommit: {'0' * 40}\n---\n"); self.commit(); self.edit(2, ("area: garden", "area: shed"))
        p = lib.pending(self.root); self.assertIn("does not hold", p.note); self.assertEqual(list(p.waiting), ["garden-plot/garden-plot-2.md"])
        d = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, d, True); git(d, "clone", "-q", "--depth", "1", f"file://{self.root}", "c")
        p = lib.pending(d / "c"); self.assertTrue(p.blind); self.assertIn("shallow", p.note)
        git(d / "c", "config", "user.name", "t"); git(d / "c", "config", "user.email", "t@t"); before = self.head()
        self.assertEqual(lib.reconcile(d / "c")[0], 1); self.assertEqual(self.head(), before)
    def test_the_homes_read_says_it_and_the_automaton_lands_it(self):
        board, automaton = dyadlib.load_guard("agent", "board"), dyadlib.load_module(PKG / "scripts" / "automaton.py", "records_automaton")
        said = lambda: [l for l in board.resume_lines(self.root) if l.startswith("records: ")]
        self.assertEqual(said(), []); self.edit(1, ("area: garden", "area: shed")); head = self.head()
        self.assertEqual(said(), ["records: 1 edit(s) not yet reconciled; `dyad record reconcile`"]); self.assertEqual(self.head(), head)     # a report, no write
        self.assertIn("accepted: garden-plot/garden-plot-1.md: area", automaton.records_lines(self.root)); self.assertEqual(said(), []); self.assertEqual(automaton.records_lines(self.root), [])
    def test_an_edit_on_origin_is_fetched_and_landed_there(self):
        d = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, d, True); git(d, "clone", "-q", "--bare", str(self.root), "o.git"); git(d, "clone", "-q", "o.git", "here")
        here = d / "here"; git(here, "config", "user.name", "t"); git(here, "config", "user.email", "t@t")
        self.edit(1, ("area: garden", "area: shed")); git(self.root, "push", "-q", str(d / "o.git"), "main")
        rc, lines = lib.reconcile(here); self.assertEqual(rc, 0, lines); self.assertIn("reconcile 1 edit", git(d / "o.git", "log", "-1", "--format=%s", "main"))


if __name__ == "__main__":
    unittest.main()
