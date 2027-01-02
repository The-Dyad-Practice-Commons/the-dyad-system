"""The Navigator (dyad/scripts/navigator.py), over invented systems: an empty new one, one of beekeepers with its own words, types and a
surface, and this repository.

- Pages: the first view is unfinished work, what waits on the operator first, newest first; search and filters; a row whole, with its files
  and both ways of every link, a missing target marked; each store of the layout; an address nothing has.
- What is hostile: text in every store stays text, and no script of a record runs; an older or broken form is shown as written.
- Surfaces: the system's own stands in the place of the shipped one, one that fails shows its error and the shipped one, a script runs only
  from the surface's file, `/default` uses none, and another clone's are never run.
- Who may ask: GET alone, this computer's name alone; with the phone, a key, then a cookie. The clone is not written.
- A fresh clone started by its entrypoint, from a subfolder, with an empty HOME and no package."""
import html, http.client, json, os, re, shutil, subprocess, sys, tempfile, threading, unittest
from pathlib import Path
from unittest import mock
PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG / "scripts"))
import dyadlib
import navigator as nav
import project_operation as page
fx = dyadlib.load_module(Path(__file__).with_name("test_typed_records.py"), "navigator_fixture")
EVIL = '<img src=x onerror=alert(1)>"\'&</script><script>alert(2)</script> https://evil.example/x'
OWN = '''VIEW = ("hives", "Hives", 12)
SCRIPT = "document.title='hives'"
def view(root, now):
    return "<style>.h{color:red}</style><p class=h>Nine hives</p><script>" + SCRIPT + "</script><script>" + "al" + "ert(3)</script>"
'''
HOME, AREA = "program-0000000a", "honey-0000000b"


class Base(fx.Base):
    """The beekeepers, whose type is the record library's fixture."""
    def setUp(self):
        super().setUp()
        for k in ("DYAD_SESSION", "DYAD_HOST", "DYAD_RUNBOOKS"):
            os.environ.pop(k, None)
        self.site = nav.Site(self.root)
    def work(self, rel, text):
        p = self.root / fx.INST / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text); return p
    def row(self, i, title, state="open", refs="", **more):
        self.work(f"d-work/rows/{i}.md", f"id: {i}\ntitle: {title}\nopened: 2027-01-01\nstate: {state}\ndisposed: 2027-01-01 Y plan\nrefs: {refs}\n" + "".join(f"{k}: {v}\n" for k, v in more.items()))
    def bees(self):
        self.row(1, "Name the queen", "done"); self.row(2, "Build a stand", "planned", "refs #1 #77", project=9); self.row(4, "Paint the lid"); self.row(5, "Count frames", refs="#2"); self.row(9, "The yard")
        for i, wait in ((2, "operator"), (4, f"unit {AREA}"), (5, "operator")):
            self.work(f"d-work/board/{i}.md", f"holder: {HOME}\nowner: {AREA}\nwaiting-on: {wait}\nsince: 2027-01-01T10:00Z\nquestion: Y/N: proceed with #{i} as planned?\n")
        self.work("d-work/board/_cos.md", f"holder: {HOME}\nseats: {AREA}\n")
        for u in (HOME, AREA):
            self.work(f"d-work/sessions/{u}.md", f"session: {u}\nseen: 2027-01-01T10:00:00+00:00\nroot: /x\nrows: \nfiles: \n")
        self.work("d-work/plans/2.md", "# Plan #2\n\nbase commit: abcdef1\n\n## The stand\n- **oak**, `planed`\n  and oiled\n\n| a | b |\n|---|---|\n| x | nectar y |\n")
        self.work("d-work/provenance/2.md", "# Provenance #2\n\n## 1 prompt 2027-01-01\n\n```\nbuild me a   stand of oak\n```\n")
        self.work("d-work/decisions/2.md", "## wood-2-1\nrecord: wood-choice\noutcome: oak\nrow: 2\nstatus: candidate\nsource: done\ndate: 2027-01-01\ninputs: Pine rots.\n")
        self.work("d-work/traces/2.md", "# Trace\n\n## Timeline\n- begun\n"); self.work("audits/INCIDENTS.md", "| date | d-work | what | cause | consequence |\n|---|---|---|---|---|\n| 2027-01-01 | #2 | a board split | dry wood | a new board |\n")
        self.work(f"d-work/inbox/{AREA}/20270101T100000Z-{HOME}-1.md", f"from: {HOME}\nto: {AREA}\nrow: 2\nkind: relay\nsent: 2027-01-01T10:00:00Z\nbody: see #2\n")
        (self.root / "preferences-corpus").mkdir(); (self.root / "preferences-corpus/unit_types.txt").write_text("function: honey\ndomain: honey nectar\npurpose: honey the harvest\n")
        self.plot(1, title='"Clover"', area='"meadow"', refs='["#2"]', beside='"garden-plot-2"'); self.plot(2, title='"Heather"', area='"moor"', refs='["#1"]', project='"#9"', history='"garden-plot-2.md"'); self.put("garden-plot/garden-plot-2.md", "# Of the moor\n\nA **long** tale of brambles.\n"); self.commit("all")
    def get(self, at, status=200):
        r = self.site.answer(at); self.assertEqual(r.status, status, (at, r.body[:3000])); return r.body
    def main(self, at):
        text = self.get(at); return text[text.index("<main>"):text.index("</main>")]


class PageTests(Base):
    def test_a_new_system_with_nothing_in_it(self):
        for made in (False, True):
            with tempfile.TemporaryDirectory() as d:
                root = Path(d); fx.git(root, "init", "-q", "-b", "main")
                if made:
                    (root / "a").write_text("a"); fx.git(root, "add", "-A"); fx.git(root, "commit", "-qm", "x")
                self.site = nav.Site(root)
                for at in ("/", "/stores", "/default/", "/row", "/message", "/?q=x", "/unit", "/home", "/schema", "/schema/unit", "/project", "/incident", *(f"/tab/{s.key}" for s in page.surfaces(root))):
                    self.assertNotIn('class="failed"', self.main(at), (made, at))
                self.assertIn("No row of work yet", self.main("/")); self.assertEqual([p.name for p in root.iterdir() if p.name not in (".git", "a")], [])
    def test_first_what_waits_on_the_operator_newest_first(self):
        self.bees(); t = self.main("/")
        self.assertLess(t.index("The yard"), t.index("Ungrouped")); self.assertLess(t.index('href="/row/5"'), t.index('href="/row/4"')); self.assertNotIn("Name the queen", t)
        self.assertIn('href="/?state=finished&amp;type=row">1 finished', t); self.assertIn("2 waiting on you", t); self.assertIn("2 records", t)
        found = lambda q: re.findall(r'<li><a href="/(?:row|record)/([^"]+)"', self.main("/?" + q))
        self.assertEqual(found("state=you"), ["5", "2"]); self.assertEqual(found("state=finished"), ["1"]); self.assertEqual(found("type=row"), ["5", "2", "9", "4", "3", "1"])
        self.assertEqual(found("project=%239"), ["2", "9", "garden-plot-2"]); self.assertEqual(found("q=nectar"), ["2"]); self.assertIn("Plan: …", self.main("/?q=NECTAR")); self.assertEqual(found("q=oak+stand"), ["2"])
        self.assertEqual(found("q=1")[0], "1"); self.assertEqual(found("area=meadow"), ["garden-plot-1"]); self.assertEqual(found("area=Nectar"), ["5", "2", "4"]); self.assertEqual(found("q=zzz"), [])
        self.assertEqual(found("type=garden-plot&state=empty"), ["garden-plot-1", "garden-plot-2"])
    def test_a_row_whole_with_both_ways_of_its_links(self):
        self.bees(); t = self.main("/row/2")
        for want in ('href="/plan/2"', 'href="/provenance/2"', 'href="/ruling/2"', 'href="/trace/2"', 'href="/board-entry/2"', "build me a   stand of oak", "<b>oak</b>, <code>planed</code> and oiled", "<td>nectar y</td>",
                     '#77 <span class="gone">missing</span>', 'href="/message?row=2"', 'href="/unit/' + AREA, "a board split", "Pine rots."):
            self.assertIn(want, t)
        ahead, behind = t.split("Pointed to by")
        self.assertIn('<a href="/row/1">', ahead[ahead.index("Points to"):]); self.assertIn('<a href="/row/5">', behind); self.assertIn('href="/record/garden-plot-1"', behind); self.assertIn('href="/incident/1"', behind)
        self.assertIn('<a href="/row/9">', t[:t.index("</h2>")]); self.assertIn("The yard", self.main("/row/9")); self.assertIn('<a href="/row/2">', self.main("/row/9").split("Pointed to by")[1])
        t = self.main("/record/garden-plot-2"); self.assertIn("Linked from", t); self.assertIn('href="/record/garden-plot-1"', t); self.assertIn('href="/row/1"', t)
        self.assertIn("A <b>long</b> tale", t); self.assertIn("garden-plot-2", self.main("/?q=brambles")); self.assertIn('href="/schema/garden-plot"', t)
        self.assertIn("see #2", self.main("/message?row=2")); self.assertEqual(self.main("/message?row=4").count("<li>"), 0)
    def test_every_store_and_address(self):
        self.bees(); t = self.main("/stores"); self.assertNotIn(">Audit<", t); self.assertIn(">Garden plot</a> <small>2", t)
        for entity in re.findall(r'<li><a href="/([a-z-]+)"', t):
            keys = re.findall(r'<li><a href="(/[^"]+)"', self.main(f"/{entity}")); self.assertTrue(keys, entity)
            self.assertNotIn('class="failed"', self.main(html.unescape(keys[0])), entity)
        for at in ("/nope", "/row/8", "/row/x", "/plan/../rows/1", "/..%2f..%2fetc%2fpasswd", "/message/x", "/tab/nope", "/unit/nobody-00000000", "/row/2/3", "/default/nope", "/default/default"):
            self.get(at, 404)
        for at, to in ((f"/area/{AREA}", f"/unit/{AREA}"), ("/project/9", "/row/9")):
            r = self.site.answer(at); self.assertEqual((r.status, r.where), (303, to))
        self.assertIn("The shipped pages alone", self.main("/default/row/2")); self.assertIn('href="/default/row/1"', self.main("/default/row/2")); self.assertNotIn('href="/row/', self.main("/default/row/2"))
    def test_the_home_an_area_and_a_unit_are_one_page_each(self):
        self.bees(); desk = "honey-jars-0000000c"; self.work(f"d-work/sessions/{desk}.md", f"session: {desk}\nseen: 2027-01-01T10:00:00+00:00\nroot: /x\nrows: 4\nfiles: \n")
        (self.root / "preferences-corpus/MANDATES.md").write_text("| seat | function | domain | fence | ceiling | escalations | revocation |\n|---|---|---|---|---|---|---|\n| honey-<hp> | honey | the jars | the shed | 2 | a new hive | x |\n")
        for name, kind, above in ((HOME, "home", None), (AREA, "area", HOME), (desk, "unit", AREA)):
            t = self.main(f"/unit/{name}"); labels = re.findall(r"<dt>([^<]*)</dt>", t)
            want = [html.escape(f.label) for f in nav.SHIPPED[kind].fields]; self.assertEqual(labels[:len(want)], want); self.assertEqual(t.count("class=from"), len(want))      # every field, each with where it comes from
            self.assertIn(f'href="/schema/{kind}"', t); self.assertIn(f'href="/presence/{name}">its presence file', t); self.assertEqual(f'href="/unit/{above}"' in t, above is not None)
        t = self.main(f"/unit/{AREA}"); self.assertIn("<p>the jars</p>", t); self.assertIn('href="/charter/honey-%3Chp%3E"', t); self.assertIn(f'href="/unit/{desk}"', t); self.assertIn('href="/row/5"', t); self.assertIn("harvest", t)
        t = self.main(f"/unit/{HOME}"); self.assertIn(f'href="/unit/{AREA}"', t); self.assertIn("Whole, with where each part comes from", self.main("/tab/units")); self.assertIn("relay to", self.main(f"/message?unit={AREA}"))
        self.assertEqual(re.findall(r'<li><a href="/unit/([^"]+)"', self.main("/area")), [AREA]); self.assertEqual(len(re.findall(r'<li><a href="/unit/', self.main("/unit"))), 3)
        self.work("d-work/sessions/honey-old-0000000d.md", "session: x\nseen: 2020-01-01T10:00:00+00:00\nroot: /x\nrows: \nfiles: \n"); self.assertEqual(self.site.answer("/unit/honey-old-0000000d").where, "/presence/honey-old-0000000d")
    def test_a_schema_is_a_record_with_its_links(self):
        self.bees(); self.put("record-view/v.toml", fx.VIEW); t = self.main("/schema")
        for name in (*nav.SHIPPED, "garden-plot", "library-book", "v"):
            self.assertIn(f'href="/schema/{name}"', t); self.assertNotIn('class="failed"', self.main(f"/schema/{name}"))
        t = self.main("/schema/row"); self.assertIn("d-work/rows/&lt;id&gt;.md", t); self.assertIn('<a href="/row">6</a>', t); self.assertIn('href="/schema/plan"', t.split("Pointed to by")[1]); self.assertIn('href="/schema/project"', t)
        t = self.main("/schema/area"); self.assertIn('From <a href="/schema/unit">', t); self.assertIn("Plain name", t); self.get("/schema/nope", 404)
        t = self.main("/schema/garden-plot"); self.assertIn("What grows here", t); self.assertIn('href="/?type=garden-plot">2<', t); self.assertIn('href="/schema/v"', t); self.assertIn("needs crop, sown", t); self.assertIn("<dt>Last changed by</dt>", t); self.assertIn("This system&#x27;s own", t)
        t = self.main("/schema/v"); self.assertIn('href="/schema/garden-plot"', t); self.assertIn("#records-view-v", t); self.assertEqual(self.site.answer("/record/v").status, 200)
        self.assertIn('href="/schema/charter"', self.main("/?q=charter")); self.assertIn('href="/schema/garden-plot"', self.main("/?type=schema&q=soil")); self.assertNotIn("/schema/", self.main("/"))
    def test_it_reads_the_clone_as_it_is_now(self):
        self.bees(); self.assertNotIn("Smoke the hive", self.get("/")); self.row(6, "Smoke the hive"); self.assertIn("Smoke the hive", self.get("/"))
        self.assertEqual(len(re.findall("zinnia", self.main("/?q=zinnia"))), 1); self.work("d-work/plans/4.md", "zinnia"); self.assertIn("Plan: …", self.main("/?q=zinnia"))
    def test_what_cannot_be_read_hides_nothing_else(self):
        self.bees(); self.work("d-work/rows/7.md", "no row\n"); self.work("d-work/decisions/2.md", "older form\n"); self.work("d-work/decisions/4.md", "x")
        t = self.main("/"); self.assertIn("7.md: row file missing", t); self.assertIn("Shown as it is written", self.main("/ruling/2")); self.assertIn("older form", self.main("/ruling/2"))
    def test_record_text_stays_text(self):
        self.bees(); self.row(8, EVIL, slug="a-b"); self.work("d-work/plans/8.md", f"# {EVIL}\n\n{EVIL}\n\n| {EVIL} |\n|---|\n\n- {EVIL}\n\n`{EVIL}` **{EVIL}**\n\n```\n{EVIL}\n```\n")
        self.work("d-work/provenance/8.md", f"# Provenance #8\n\n## 1 prompt 2027-01-01 {EVIL}\n\n```\n{EVIL}\n```\n"); self.work("d-work/board/8.md", f"holder: {HOME}\nwaiting-on: operator\nquestion: {EVIL}\nowner: {EVIL}\nnext: {EVIL}\n")
        self.work("d-work/decisions/8.md", f"## c-1\nrecord: {EVIL}\noutcome: {EVIL}\nrow: 8\ninputs: {EVIL}\n"); self.work("d-work/inbox/x/y.md", f"from: {EVIL}\nrow: 8\nbody: {EVIL}\n")
        self.work("audits/INCIDENTS.md", f"| date | d-work | what | cause | consequence |\n|---|---|---|---|---|\n| {EVIL} | #8 | {EVIL} | x | y |\n"); self.plot(3, title=json.dumps(EVIL), area=json.dumps(EVIL), refs='["#8"]', remarks=json.dumps(EVIL))
        for at in ("/", "/row/8", "/plan/8", "/provenance/8", "/board-entry/8", "/ruling/8", "/message", "/message?row=8", "/incident", "/incident/1", "/record/garden-plot-3", "/tab/records", "/tab/rows", "/tab/units", f"/unit/{HOME}", "/schema/garden-plot", "/?q=alert", "/?q=%3Cscript%3E", "/%3Cscript%3E", "/?area=%22%3E%3Cscript%3E"):
            t = self.site.answer(at).body
            self.assertNotRegex(t, r"<img|<script>alert"); self.assertEqual(t.count("<script>"), 1, at); self.assertEqual(re.findall(r'(?:href|src)="(?:https?|//|javascript)[^"]*"', t), [], at)
    def test_a_surface_of_the_systems_own(self):
        self.bees(); d = self.root / fx.INST / "surfaces"; d.mkdir()
        (d / "hives.py").write_text(OWN); (d / "units.py").write_text('VIEW = ("units", "Our people", 10)\ndef view(root, now):\n    return "<p>ours alone</p>"\n'); (d / "broken.py").write_text("VIEW = (\"broken\", \"Broken\", 50)\nimport nothing_such\n")
        (d / "rows.py").write_text('VIEW = ("rows", "Rows", 20)\ndef view(root, now):\n    raise ValueError("<b>no</b>")\n')
        t = self.get("/tab/units"); self.assertIn("ours alone", t); self.assertIn(">Our people</a>", t); self.assertIn(">Hives</a>", t)
        t = self.main("/"); self.assertIn("ValueError: &lt;b&gt;no", t); self.assertIn("The shipped one is shown below", t); self.assertIn('href="/row/5"', t); self.assertIn("ModuleNotFoundError", self.main("/tab/broken"))
        r = self.site.answer("/tab/hives"); self.assertEqual(r.scripts, [nav.JS, "document.title='hives'"]); self.assertNotIn(nav.policy(["alert(3)"]).split("'")[3], r.body)
        (d / "hives.py").write_text(OWN.replace("Nine", "Ten")); self.assertIn("Ten hives", self.main("/tab/hives"))
        self.assertNotIn("ours alone", self.get("/default/tab/units")); self.assertNotIn("Hives", self.get("/default/")); self.get("/default/tab/hives", 404)
        self.assertEqual(nav.clone_at(str(self.root / fx.INST), PKG.parent), (self.root, False)); self.site = nav.Site(self.root, False); self.assertNotIn("Hives", self.get("/")); self.get("/tab/hives", 404)
        text, lines, failed = page.build(self.root); self.assertEqual(sorted(failed), ["broken", "rows"]); self.assertIn("ours alone", text)
        other = page.build(self.root, of=page.Target(str(self.root), "file", "x", None)); self.assertNotIn("ours alone", other[0]); self.assertEqual(other[2], [])
    def test_no_system_is_named_in_what_ships(self):
        for p in (PKG / "scripts/navigator.py",):
            self.assertNotRegex(p.read_text().casefold(), r"steward|(?<!\")cabinet|commons|d-work #\d")


class DoorTests(Base):
    def setUp(self):
        super().setUp(); self.bees()
    def serve(self, key=""):
        d = nav.Door(("127.0.0.1", 0), self.site, key); threading.Thread(target=d.serve_forever, daemon=True).start(); self.addCleanup(d.server_close); self.addCleanup(d.shutdown); return d
    def ask(self, d, path="/", method="GET", **headers):
        c = http.client.HTTPConnection("127.0.0.1", d.server_address[1], timeout=20); self.addCleanup(c.close)
        c.request(method, path, headers={"Host": f"127.0.0.1:{d.server_address[1]}", **headers}); r = c.getresponse(); return r, r.read().decode()
    def test_only_this_computer_and_only_get(self):
        d = self.serve(); before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        r, t = self.ask(d); self.assertEqual(r.status, 200); self.assertEqual((r.headers["Cache-Control"], r.headers["X-Content-Type-Options"]), ("no-store", "nosniff"))
        csp = r.headers["Content-Security-Policy"]; self.assertIn("default-src 'none'", csp); self.assertIn("frame-ancestors 'none'", csp); self.assertNotIn("http", csp); self.assertIn(re.search(r"sha256-[^']+", csp)[0], t)
        self.assertEqual(self.ask(d, Host=f"localhost:{d.server_address[1]}")[0].status, 200)
        for host in ("evil.example", f"evil.example:{d.server_address[1]}", "127.0.0.1", ""):
            r, t = self.ask(d, Host=host); self.assertEqual(r.status, 421); self.assertNotIn("stand", t)
        for m in ("POST", "PUT", "DELETE", "HEAD", "OPTIONS", "PATCH"):
            self.assertEqual(self.ask(d, method=m)[0].status, 405)
        self.assertEqual(self.ask(d, "/" + "a" * 5000)[0].status, 400)
        for at in ("/row/2", "/tab/units", "/tab/records", "/stores"):
            self.ask(d, at)
        self.assertEqual({p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}, before)
    def test_the_phone_needs_the_key_and_then_keeps_it(self):
        d = self.serve("k3y")
        for path, headers in (("/", {}), ("/row/2?key=wrong", {}), ("/", {"Cookie": f"navigator-{d.server_address[1]}=wrong"}), ("/", {"Cookie": "k3y"})):
            r, t = self.ask(d, path, **headers); self.assertEqual(r.status, 403); self.assertNotIn("stand", t); self.assertNotIn(self.root.name, t)
        r, _ = self.ask(d, "/row/2?key=k3y&x=1"); self.assertEqual((r.status, r.headers["Location"]), (303, "/row/2?x=1")); cookie = r.headers["Set-Cookie"]; self.assertIn("HttpOnly", cookie)
        self.assertEqual(self.ask(d, "//evil.example/?key=k3y")[0].headers["Location"], "/evil.example/"); r, t = self.ask(d, "/row/2", Cookie=cookie.split(";")[0]); self.assertEqual(r.status, 200); self.assertIn("Build a stand", t); self.assertNotIn("k3y", t)
        self.assertEqual(self.ask(d, "/?key=k3y", "POST")[0].status, 303)
    def test_what_the_phone_refuses(self):
        with mock.patch.object(nav, "home_address", lambda: "127.0.0.1"), self.assertRaises(RuntimeError):
            nav.doors(self.site, 0, True)                         # the address is taken: nothing is left open
        sock = mock.MagicMock(); sock.__enter__.return_value = sock
        for at, good in ((".".join(("192", "168", "1", "5")), True), ("10.0.0.9", True), ("8.8.8.8", False), ("127.0.0.1", False)):
            sock.getsockname.return_value = (at, 1)
            with mock.patch.object(nav.socket, "socket", lambda *a: sock):
                if good:
                    self.assertEqual(nav.home_address(), at)
                else:
                    self.assertRaises(RuntimeError, nav.home_address)
    def test_the_commands(self):
        out = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, out, True)
        run = lambda *a: subprocess.run([sys.executable, str(PKG / "scripts/navigator.py"), *a], capture_output=True, text=True, timeout=60, env=dyadlib.git_env())
        r = run("--once", "--out", str(out / "p.html"), "--repo", str(self.root / fx.INST)); self.assertEqual(r.returncode, 0, r.stderr); self.assertIn(f"reads {self.root} at commit", r.stdout); self.assertIn("Build a stand", (out / "p.html").read_text())
        for a, say in ((("--once",), "--once goes with"), (("--out", "x"), "--once goes with"), (("--repo", "/nowhere"), "no folder of a git clone"), (("--port", "x"), "takes a number"), (("--once", "--out", str(self.root / "x.html")), "lies in the git")):
            r = run(*a); self.assertEqual(r.returncode, 1, a); self.assertIn(say, r.stderr)
        fx.git(out, "init", "-q"); self.assertIn("is no dyad system", run("--repo", str(out)).stderr)


class FreshCloneTests(unittest.TestCase):
    def test_from_a_subfolder_of_a_fresh_clone(self):
        """`git clone X; cd X/sub; ../dyad/bin/dyad navigator`: no argument, an empty HOME, no site packages."""
        d = Path(tempfile.mkdtemp()).resolve(); self.addCleanup(shutil.rmtree, d, True); root = dyadlib.repo_root(); (d / "home").mkdir()
        subprocess.run(["git", "clone", "-q", "--no-checkout", "--shared", str(root), str(d / "x")], check=True, capture_output=True, env=dyadlib.git_env())
        files = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=root, capture_output=True, text=True, env=dyadlib.git_env()).stdout.split("\0")
        for f in filter(None, files):                            # the work tree as it stands, so the code under test is what runs
            if (root / f).is_file():
                (d / "x" / f).parent.mkdir(parents=True, exist_ok=True); shutil.copy(root / f, d / "x" / f)
        env = {"PATH": os.environ["PATH"], "HOME": str(d / "home"), "PYTHONNOUSERSITE": "1"}
        p = subprocess.Popen(["../dyad/bin/dyad", "navigator"], cwd=d / "x" / "dyad", stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env); self.addCleanup(p.stderr.close); self.addCleanup(p.stdout.close); self.addCleanup(p.wait); self.addCleanup(p.terminate)
        first, second = p.stdout.readline(), p.stdout.readline(); self.assertTrue(first, p.poll() is not None and p.stderr.read())
        self.assertIn(f"reads {d / 'x'} at commit ", second); host = re.search(r"http://([\d.:]+)/", first)[1]
        c = http.client.HTTPConnection(host, timeout=30); self.addCleanup(c.close); c.request("GET", "/"); r = c.getresponse(); self.assertEqual(r.status, 200); self.assertIn(nav.NAME, r.read().decode()); self.assertEqual(list((d / "home").iterdir()), [])


if __name__ == "__main__":
    unittest.main()
