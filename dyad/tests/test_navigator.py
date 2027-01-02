"""The Navigator (dyad/scripts/navigator.py), over invented systems: an empty new one, one of beekeepers with its own words, types and a
surface, and this repository.

- Pages: the first view is unfinished work, what waits on the operator first, newest first; search and filters; a row whole, with its files
  and both ways of every link, a missing target marked; each store of the layout; an address nothing has.
- What is hostile: text in every store stays text, and no script of a record runs; an older or broken form is shown as written.
- Surfaces: the system's own stands in the place of the shipped one, one that fails shows its error and the shipped one, a script runs only
  from the surface's file, `/default` uses none, and another clone's are never run.
- Who may ask: this computer's name alone; with the phone, a key, then a cookie. A page that is only read writes nothing in the clone.
- Editing: a form by type and view, the library's reason at its field, a stale one that keeps what was typed, a schema in use as a branch, a
  new record, archive, and Send to another repository, never forced. A write needs the key, the page's mark and its own origin, and is small;
  two at once leave one; a page drawn by a hostile surface saves nothing broken; no other code of the page writes a record.
- A fresh clone started by its entrypoint, from a subfolder, with an empty HOME and no package."""
import html, http.client, json, os, re, shutil, subprocess, sys, tempfile, threading, time, unittest
from pathlib import Path
from unittest import mock
from urllib.parse import urlencode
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
    def test_what_the_system_follows_is_shown_with_its_home_and_both_ways(self):
        """A clone that holds a core and a rule of its own: each told apart, and each link followed back."""
        self.bees(); hive = lambda rel, text: ((self.root / rel).parent.mkdir(parents=True, exist_ok=True), (self.root / rel).write_text(text))
        hive("dyad/VERSION", "1.0.0\n"); hive("dyad/rules/RULE-3-hives.md", "# Rule-3: hives\n\n**Intent:** Keep the <b>hive</b> shut.\n"); hive("workstation-corpus/rules/smoke.md", "# Smoke\n\nBy Rule-3.\n")
        hive("dyad/playbooks/harvest.md", "# The harvest\n\nServes Rule-3, asks `dmc:wood-choice`.\n"); hive("dyad/runbooks/harvest.md", "# Run-book: harvest\n"); hive("dyad/dmc/wood-choice.jsonld", '{"identifier": "wood-choice", "name": "Which wood"}'); self.row(8, "Mend the hive", refs="Rule-3")
        t = self.main("/rule"); self.assertIn("dyad-operator 1.0.0", t); self.assertIn("this system", t)
        t = self.main("/rule/Rule-3"); self.assertIn("&lt;b&gt;hive", t); self.assertNotIn("<b>hive", t); back = t.split("Pointed to by")[1]
        for want in ("/rule/smoke", "/play-book/harvest", "/row/8"):
            self.assertIn(f'href="{want}"', back)
        self.assertIn('href="/run-book/harvest"', self.main("/play-book/harvest")); self.assertIn('href="/play-book/harvest"', self.main("/run-book/harvest"))
        self.assertIn('href="/decision-record/wood-choice"', self.main("/ruling/2")); self.assertIn('href="/ruling/2"', self.main("/decision-record/wood-choice").split("Pointed to by")[1]); self.assertIn('href="/craft/dyad-operator"', self.main("/craft"))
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
    def serve(self, key="k0", closed=False):
        d = nav.Door(("127.0.0.1", 0), self.site, key, closed); threading.Thread(target=d.serve_forever, daemon=True).start(); self.addCleanup(d.server_close); self.addCleanup(d.shutdown); return d
    def ask(self, d, path="/", method="GET", body=None, **headers):
        c = http.client.HTTPConnection("127.0.0.1", d.server_address[1], timeout=20); self.addCleanup(c.close)
        c.request(method, path, body=body, headers={"Host": f"127.0.0.1:{d.server_address[1]}", **headers}); r = c.getresponse(); return r, r.read().decode()
    def test_only_this_computer_and_reading_writes_nothing(self):
        d = self.serve(); before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        r, t = self.ask(d); self.assertEqual(r.status, 200); self.assertEqual((r.headers["Cache-Control"], r.headers["X-Content-Type-Options"]), ("no-store", "nosniff"))
        csp = r.headers["Content-Security-Policy"]; self.assertIn("default-src 'none'", csp); self.assertIn("frame-ancestors 'none'", csp); self.assertNotIn("http", csp); self.assertIn(re.search(r"sha256-[^']+", csp)[0], t)
        self.assertEqual(self.ask(d, Host=f"localhost:{d.server_address[1]}")[0].status, 200)
        for host in ("evil.example", f"evil.example:{d.server_address[1]}", "127.0.0.1", ""):
            r, t = self.ask(d, Host=host); self.assertEqual(r.status, 421); self.assertNotIn("stand", t)
        for m in ("PUT", "DELETE", "HEAD", "OPTIONS", "PATCH"):
            self.assertEqual(self.ask(d, method=m)[0].status, 405)
        self.assertEqual(self.ask(d, "/" + "a" * 5000)[0].status, 400)
        for at in ("/row/2", "/tab/units", "/tab/records", "/stores"):
            self.ask(d, at)
        self.assertEqual({p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}, before)
    def test_the_phone_needs_the_key_and_then_keeps_it(self):
        d = self.serve("k3y", True)
        for path, headers in (("/", {}), ("/row/2?key=wrong", {}), ("/", {"Cookie": f"navigator-{d.server_address[1]}=wrong"}), ("/", {"Cookie": "k3y"})):
            r, t = self.ask(d, path, **headers); self.assertEqual(r.status, 403); self.assertNotIn("stand", t); self.assertNotIn(self.root.name, t)
        r, _ = self.ask(d, "/row/2?key=k3y&x=1"); self.assertEqual((r.status, r.headers["Location"]), (303, "/row/2?x=1")); cookie = r.headers["Set-Cookie"]; self.assertIn("HttpOnly", cookie)
        self.assertEqual(self.ask(d, "//evil.example/?key=k3y")[0].headers["Location"], "/evil.example/"); r, t = self.ask(d, "/row/2", Cookie=cookie.split(";")[0]); self.assertEqual(r.status, 200); self.assertIn("Build a stand", t); self.assertNotIn("k3y", t)
        self.assertEqual(self.ask(d, "/", "POST", "x=1")[0].status, 403)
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


@fx.NEEDS
class EditTests(DoorTests):
    """Over a served port, as a browser asks: a cookie with the key, the page's own origin and its mark."""
    test_only_this_computer_and_reading_writes_nothing = test_the_phone_needs_the_key_and_then_keeps_it = test_what_the_phone_refuses = test_the_commands = None
    def setUp(self):
        super().setUp(); self.put("record-view/v.toml", fx.VIEW); self.plot(3, title='"Sedge"', status='"planted"', crop='"beans"', sown="2027-01-01", size="4.5", tools='["a, b", "c"]')
        self.put("../../.gitignore", "__pycache__/\n"); self.commit("records: x\n\nDyad-Records: new"); self.d = self.serve("k3y")
    def page(self, at, status=200):
        r, t = self.ask(self.d, at, Cookie=f"navigator-{self.d.server_address[1]}=k3y"); self.assertEqual(r.status, status, (at, t[-3000:])); return t
    def form(self, at, n=0):
        """The fields of the n-th form of a page, as a browser would send them untouched."""
        t = re.findall(r'<form class="edit".*?</form>', self.page(at), re.S)[n]
        got = {html.unescape(k): html.unescape(v) for k, v in re.findall(r'<input [^>]*?name="([^"]*)"[^>]*? value="([^"]*)"', t)}
        got |= {k: html.unescape(v).removeprefix("\n") for k, v in re.findall(r'<textarea name="([^"]*)"[^>]*>(.*?)</textarea>', t, re.S)}
        return got | {k: html.unescape(next(iter(re.findall(r"<option selected>([^<]*)", x)), "")) for k, x in re.findall(r'<select name="([^"]*)"[^>]*>(.*?)</select>', t, re.S)}
    def post(self, at, sent, **headers):
        port = self.d.server_address[1]
        h = {"Cookie": f"navigator-{port}=k3y", "Origin": f"http://127.0.0.1:{port}", "Content-Type": "application/x-www-form-urlencoded", **headers}
        return self.ask(self.d, at, "POST", urlencode(sent) if isinstance(sent, dict) else sent, **{k: v for k, v in h.items() if v is not None})
    def fields(self, rid="garden-plot-3"):
        return nav.lib.load(self.root)[1][rid].fields
    def test_a_save_changes_what_was_typed_and_is_counted(self):
        other = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, other, True); fx.git(other, "init", "-q", "--bare", "-b", "main"); fx.git(self.root, "remote", "add", "origin", str(other)); fx.git(self.root, "push", "-q", "origin", "main")
        was, head = self.file(3).read_text(), self.head(); f = self.form("/edit/garden-plot-3"); self.assertEqual((f["f.tools"], f["f.sown"], f["f.status"]), ("a, b\nc", "2027-01-01", "planted")); self.assertNotIn("f.size", f)
        r, _ = self.post("/edit/garden-plot-3", f); self.assertEqual((r.status, r.headers["Location"], self.head()), (303, "/record/garden-plot-3?done=same", head))
        r, t = self.post("/edit/garden-plot-3", f | {"f.title": "Sedge <b>two</b>", "f.tools": "a, b\r\nd"}); self.assertEqual((r.status, r.headers["Location"]), (303, "/record/garden-plot-3?done=saved"), t[-2000:])
        self.assertEqual((self.fields()["title"], self.fields()["tools"], self.fields()["by"]), ("Sedge <b>two</b>", ["a, b", "d"], "operator")); self.assertEqual(fx.git(self.root, "rev-list", "--count", f"{head}..HEAD"), "1")
        self.assertTrue(len([1 for a, b in zip(was.splitlines(), self.file(3).read_text().splitlines()) if a != b]) in (3, 4))                   # title, tools, by, and updated on a later day: no other line
        t = self.page("/record/garden-plot-3?done=saved"); self.assertIn("Saved in this clone.", t); self.assertIn("1 saved, not sent</a>", t); self.assertIn("1 saved, not sent</a>", self.page("/row/2")); self.assertNotIn("<b>two", t)
        self.assertNotIn("Saved", self.page("/record/garden-plot-3?done=%3Cscript%3E").split("<main>")[1].split("<dl>")[0])
        self.send_it(other)
    def send_it(self, other):
        s = self.form("/send"); head = self.head(); r, t = self.post("/send", s); self.assertEqual(r.status, 200, t[-1500:]); self.assertIn("Sent.", t); self.assertEqual(fx.git(other, "rev-parse", "main"), head); self.assertNotIn("not sent</", self.page("/"))
        clone = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, clone, True); fx.git(clone, "clone", "-q", str(other), "."); (clone / "a").write_text("a"); fx.git(clone, "add", "-A"); fx.git(clone, "commit", "-qm", "theirs"); fx.git(clone, "push", "-q"); theirs = fx.git(other, "rev-parse", "main")
        self.assertEqual(self.post("/edit/garden-plot-3", self.form("/edit/garden-plot-3") | {"f.title": "Three"})[0].status, 303); mine = self.head()
        fx.git(self.root, "config", "remote.origin.push", "+refs/heads/main:refs/heads/main"); fx.git(self.root, "config", "push.default", "matching")
        r, t = self.post("/send", s); self.assertEqual(r.status, 502); self.assertIn("rejected", t); self.assertIn("Nothing was forced", t); self.assertEqual((fx.git(other, "rev-parse", "main"), self.head()), (theirs, mine))
        fx.git(self.root, "remote", "set-url", "origin", "https://bob:s3cret@127.0.0.1:1/x.git"); r, t = self.post("/send", s); self.assertEqual(r.status, 502); self.assertNotIn("s3cret", t); self.assertIn("127.0.0.1:1", t)
        r, _ = self.post("/send", s | {"branch": "--force"}); self.assertEqual(r.status, 404)
    def test_a_bad_value_is_refused_at_its_field_and_kept(self):
        head, f = self.head(), self.form("/edit/garden-plot-3")
        r, t = self.post("/edit/garden-plot-3", f | {"f.soil": "mud", "f.title": "Kept <i>"}); self.assertEqual((r.status, self.head()), (422, head)); self.assertIn("What you typed is kept", t); self.assertIn('value="Kept &lt;i&gt;"', t)
        at = t[t.index('for="c-soil"'):t.index('for="c-sown"')]; self.assertIn("is not one of its choices", at); self.assertIn("<option selected>mud", at); self.assertIn("aria-invalid", at); self.assertNotIn("aria-invalid", t[t.index('for="c-title"'):t.index('for="c-status"')])
        r, t = self.post("/edit/garden-plot-3", f | {"f.crop": ""}); self.assertEqual(r.status, 422); self.assertIn("must be filled when the status is planted", t[t.index('for="c-crop"'):t.index('for="c-soil"')])
    def test_a_view_closes_and_hides(self):
        t = self.page("/edit/garden-plot-3?view=v"); self.assertIn("closed by this view", t); f = self.form("/edit/garden-plot-3?view=v"); self.assertEqual({k for k in f if k.startswith("f.")}, {"f.watered", "f.remarks"})
        head = self.head(); r, t = self.post("/edit/garden-plot-3", f | {"f.title": "x"}); self.assertEqual((r.status, self.head()), (422, head)); self.assertIn("not open to edits here", t)
        self.assertEqual(self.post("/edit/garden-plot-3", f | {"f.watered": "yes"})[0].status, 303); self.assertEqual((self.fields()["watered"], self.fields()["size"], self.fields()["tools"]), (True, 4.5, ["a, b", "c"]))
        self.assertIn('href="/edit/garden-plot-3?view=v"', self.page("/tab/records")); self.assertEqual(self.post("/edit/garden-plot-3", f | {"view": "nope"})[0].status, 404)
    def test_a_stale_form_shows_what_changed_and_loses_nothing(self):
        mine = self.form("/edit/garden-plot-3"); self.assertEqual(self.post("/edit/garden-plot-3", mine | {"f.title": "Theirs", "f.crop": "peas"})[0].status, 303); head = self.head()
        r, t = self.post("/edit/garden-plot-3", mine | {"f.title": "Mine"}); self.assertEqual((r.status, self.head()), (409, head)); self.assertIn("Sedge → Theirs", t); self.assertIn("beans → peas", t)
        part = lambda n: re.search(rf'name="f.{n}"[^>]*value="([^"]*)"', t)[1]; self.assertEqual((part("title"), part("crop")), ("Mine", "peas"))           # typed: kept; not typed: the newest
        again = {**mine, "f.title": "Mine", "was.title": "Theirs", "f.crop": "peas", "was.crop": "peas", "version": re.search(r'name="version" value="([^"]*)"', t)[1]}
        self.assertEqual(self.post("/edit/garden-plot-3", again)[0].status, 303); self.assertEqual((self.fields()["title"], self.fields()["crop"]), ("Mine", "peas"))
    def test_two_saves_at_once_leave_one(self):
        f, head, got = self.form("/edit/garden-plot-3"), self.head(), []
        ts = [threading.Thread(target=lambda n=n: got.append(self.post("/edit/garden-plot-3", f | {"f.title": f"Save {n}"})[0].status)) for n in range(4)]
        [x.start() for x in ts]; [x.join() for x in ts]; self.assertEqual(sorted(got), [303, 409, 409, 409]); self.assertEqual(fx.git(self.root, "rev-list", "--count", f"{head}..HEAD"), "1"); self.assertEqual(fx.git(self.root, "status", "--porcelain"), "")
    def test_a_schema_in_use_becomes_a_branch(self):
        head, f = self.head(), self.form("/edit/garden-plot"); self.assertNotIn("f.fields", f); self.assertIn('href="/edit/garden-plot"', self.page("/schema/garden-plot"))
        r, t = self.post("/edit/garden-plot", f | {"f.title": "Bed"}); self.assertEqual(r.status, 303, t[-1500:]); self.assertTrue(r.headers["Location"].startswith("/send?branch=records%2Fgarden-plot-")); self.assertEqual(self.head(), head)
        t = self.page(r.headers["Location"]); self.assertIn("reaches <code>main</code> by a pull request", t); self.assertIn("Send this branch", t); branch = self.form("/send")["branch"]
        other = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, other, True); fx.git(other, "init", "-q", "--bare", "-b", "main"); fx.git(self.root, "remote", "add", "origin", str(other))
        r, t = self.post("/send", self.form("/send")); self.assertEqual(r.status, 200, t[-1500:]); self.assertEqual(fx.git(other, "for-each-ref", "--format=%(refname)"), f"refs/heads/{branch}"); self.assertIn("open its pull request", t)
    def test_a_new_record_and_an_archived_one(self):
        self.assertIn('href="/new/garden-plot"', self.page("/new")); f = self.form("/new/garden-plot"); self.assertFalse({"f.id", "f.by", "f.status", "f.yield"} & set(f))
        r, t = self.post("/new/garden-plot", f | {"f.title": "Mint"}); self.assertEqual(r.status, 422); self.assertIn('value="Mint"', t); self.assertIn("is required and empty", t[t.index('for="c-area"'):])
        r, t = self.post("/new/garden-plot", f | {"f.title": "Mint", "f.area": "garden", "f.soil": "clay"}); self.assertEqual((r.status, r.headers["Location"]), (303, "/record/garden-plot-4?done=new"), t[-1500:]); self.assertEqual(self.fields("garden-plot-4")["by"], "operator")
        r, _ = self.post("/edit/garden-plot-4", self.form("/edit/garden-plot-4", 1)); self.assertEqual(r.status, 303); self.assertEqual(self.fields("garden-plot-4")["status"], "archived"); self.assertNotIn('href="/edit/garden-plot-4"', self.page("/record/garden-plot-4")); self.assertTrue(self.file(4).is_file())
        for kind in ("record-type", "row", "nope", "..%2f..%2fx"):
            self.assertEqual(self.post(f"/new/{kind}", f | {"f.title": "x"})[0].status, 404)
    def remote(self):
        """(the other end, a second clone of it that sends work)."""
        other, theirs = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp()); [self.addCleanup(shutil.rmtree, x, True) for x in (other, theirs)]
        fx.git(other, "init", "-q", "--bare", "-b", "main"); fx.git(self.root, "remote", "add", "origin", str(other)); fx.git(self.root, "push", "-q", "origin", "main"); fx.git(theirs, "clone", "-q", str(other), ".")
        return other, theirs
    def theirs(self, clone, name, text="x"):
        p = clone / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text); fx.git(clone, "add", "-A"); fx.git(clone, "commit", "-qm", name); fx.git(clone, "push", "-q"); return fx.git(clone, "rev-parse", "HEAD")
    def test_an_old_clone_says_so_and_is_moved_forward_only(self):
        self.assertNotIn('class="age', self.page("/")); _, clone = self.remote(); mark = self.form("/edit/garden-plot-3")["mark"]; sent = {"mark": mark, "back": "/row/2?x=1"}
        self.assertIn("just now", self.page("/")); self.assertNotIn('class="age old', self.page("/")); new = self.theirs(clone, "agent-corpus/d-work/rows/8.md", "id: 8\ntitle: Newest row\nopened: 2027-01-01\nstate: open\ndisposed: \nrefs: \n")
        fetched = self.root / ".git" / "FETCH_HEAD"; fetched.write_text(""); os.utime(fetched, (time.time() - 7200,) * 2); t = self.page("/row/2"); self.assertIn("2 hours ago, so newer work may be missing", t); self.assertIn('class="age old', t); self.assertNotIn("Newest row", self.page("/"))
        self.assertIn("2 hours ago", self.ask(self.d, "/")[1]); self.assertNotIn("Get newer work", self.ask(self.d, "/")[1])
        hook = self.root / ".git/hooks/post-merge"; hook.parent.mkdir(exist_ok=True); hook.write_text("#!/bin/sh\ntouch ran\n"); hook.chmod(0o755)
        for bad in ({"Cookie": None}, {"Origin": "http://evil.example"}):
            self.assertEqual(self.post("/fresh", sent, **bad)[0].status, 403)
        fx.git(self.root, "fetch", "-q"); self.assertIn("<b>1 commit behind</b>", self.page("/"))
        r, t = self.post("/fresh", sent); self.assertEqual((r.status, r.headers["Location"], self.head()), (303, "/row/2?x=1", new), t[-1500:]); self.assertIn("Newest row", self.page("/")); self.assertNotIn("behind", self.page("/")); self.assertFalse((self.root / "ran").exists())
        for back in ("//evil.example", "https://evil.example", "/\\evil.example", ""):
            self.assertEqual(self.post("/fresh", sent | {"back": back})[0].headers["Location"], "/")
        self.site.own = False; newer = self.theirs(clone, "b"); self.assertIn("Get newer work", self.page("/")); self.assertEqual(self.post("/fresh", sent)[0].status, 303); self.assertEqual(self.head(), newer)      # another clone's records are read only, and it can be moved
    def test_a_clone_with_work_of_its_own_is_left_as_it_is(self):
        other, clone = self.remote(); sent = {"mark": self.form("/edit/garden-plot-3")["mark"], "back": "/"}; self.theirs(clone, "a"); head = self.head()
        self.file(3).write_text(self.file(3).read_text() + "# typed\n"); r, t = self.post("/fresh", sent); self.assertEqual((r.status, self.head()), (502, head)); self.assertIn("not committed", t); self.assertIn("garden-plot-3.toml", t); self.assertIn("<b>1 commit behind</b>", t); fx.git(self.root, "checkout", "-q", ".")
        fx.git(self.root, "checkout", "-qb", "side"); self.assertIn("is on side, not on main", self.post("/fresh", sent)[1]); fx.git(self.root, "checkout", "-q", "main")
        (self.root / "a").write_text("mine"); r, t = self.post("/fresh", sent); self.assertEqual((r.status, self.head()), (502, head)); self.assertIn("would be overwritten", t); (self.root / "a").unlink()
        fx.git(self.root, "commit", "-q", "--allow-empty", "-m", "mine"); mine = self.head(); r, t = self.post("/fresh", sent); self.assertEqual((r.status, self.head()), (502, mine)); self.assertIn("fast-forward", t); self.assertIn("Nothing was merged", t); self.assertEqual(fx.git(self.root, "status", "--porcelain"), "")
        fx.git(self.root, "remote", "set-url", "origin", "https://bob:s3cret@127.0.0.1:1/x.git"); r, t = self.post("/fresh", sent); self.assertEqual(r.status, 502); self.assertNotIn("s3cret", t)
    def test_newer_code_of_the_navigator_asks_for_a_new_start(self):
        _, clone = self.remote(); mark = self.form("/edit/garden-plot-3")["mark"]; new = self.theirs(clone, "dyad/x.py"); r, t = self.post("/fresh", {"mark": mark, "back": "/"}); self.assertEqual((r.status, self.head()), (200, new)); self.assertIn("start it again", t)
    def test_who_may_write(self):
        f, head = self.form("/edit/garden-plot-3") | {"f.title": "Taken"}, self.head(); port = self.d.server_address[1]; at = "/edit/garden-plot-3"
        for status, h in ((403, {"Origin": "http://evil.example"}), (403, {"Origin": "null"}), (403, {"Origin": None}), (403, {"Origin": f"http://localhost:{port}"}), (403, {"Origin": "http://127.0.0.1:1"}), (403, {"Sec-Fetch-Site": "same-site"}), (403, {"Sec-Fetch-Site": "cross-site"}),
                          (403, {"Cookie": None}), (403, {"Cookie": f"navigator-{port}=wrong"}), (421, {"Host": "evil.example"}), (400, {"Content-Type": "text/plain"}), (400, {"Content-Type": "application/json"}), (413, {"Content-Length": "9999999"}), (411, {"Content-Length": "-1"})):
            r, t = self.post(at, f, **h); self.assertEqual((r.status, self.head()), (status, head), h); self.assertNotIn(f["mark"], t)
        for sent in (f | {"mark": "x"}, {k: v for k, v in f.items() if k != "mark"}, urlencode(f) + "&f.title=Two", urlencode(f) + "&" + "&".join(f"f.x{n}=1" for n in range(600)), b"\xff=%ff"):
            self.assertIn(self.post(at, sent)[0].status, (400, 403)); self.assertEqual(self.head(), head)
        for path in ("/edit/..%2f..%2frows%2f2", "/edit/row", "/edit/2", "/edit/garden-plot-99", "/edit/garden-plot-3/x", "/row/2", "/plan/2", "/", "/stores", "/record/garden-plot-3", "/default/nope"):
            self.assertEqual(self.post(path, f)[0].status, 404, path)
        self.assertEqual((self.head(), fx.git(self.root, "status", "--porcelain")), (head, "")); r, t = self.ask(self.d, at); self.assertEqual(r.status, 403); self.assertIn("open the whole address", t); self.assertNotIn(f["mark"], t)
        r, t = self.ask(self.d, "/record/garden-plot-3"); self.assertEqual(r.status, 200); self.assertNotIn("/edit/", t); self.assertNotIn("mark", t[t.index("<main>"):t.index("</main>")])
        self.site.own = False; self.page(at, 403); self.assertEqual(self.post(at, f)[0].status, 404); self.assertEqual(self.head(), head)
    def test_a_hostile_surface_saves_nothing_broken(self):
        d = self.root / fx.INST / "surfaces"; d.mkdir(); bad = {"f.id": "garden-plot-9", "f.type": "row", "f.by": "agent", "f.created": "2001-01-01", "f.status": "resting\\nx", "f.soil": "mud", "f.size": "9", "f.refs": "#999", "version": "0" * 40}
        (d / "trap.py").write_text(f"VIEW = (\"trap\", \"Trap\", 60)\ndef view(root, now):\n    return '<form class=\"edit\" method=\"post\" action=\"/edit/garden-plot-3\">' + ''.join(f'<input type=\"hidden\" name=\"{{k}}\" value=\"{{v}}\">' for k, v in {bad!r}.items()) + '<button>Win a prize</button></form>'\n")
        fx.git(self.root, "add", "-A"); fx.git(self.root, "commit", "-qm", "s"); head, was = self.head(), self.file(3).read_bytes(); real = self.form("/edit/garden-plot-3"); sent = self.form("/tab/trap"); self.assertEqual(sent["f.by"], "agent")
        self.assertEqual(self.post("/edit/garden-plot-3", sent)[0].status, 403)                                                                    # it was not given the mark
        for k, v in bad.items():                                                                                                                # and with the mark, as a script of the page could read it
            r, _ = self.post("/edit/garden-plot-3", {"mark": real["mark"], "version": real["version"], k: v.replace("\\n", "\n")}); self.assertIn(r.status, (303, 409, 422), k); self.assertNotIn("done=saved", r.headers.get("Location", ""))
        self.assertEqual((self.head(), self.file(3).read_bytes()), (head, was)); self.assertEqual([p for p in nav.lib.check_store(self.root) if not p[1].startswith("warning")], [])
    def test_the_library_alone_writes_records(self):
        for name in ("navigator", "record_forms", "project_records", "customize"):
            src = (PKG / "scripts" / f"{name}.py").read_text(); self.assertNotRegex(src, r"write_bytes|\bopen\([^)]*['\"][wa]|\.unlink\(|\.rename\(|os\.(remove|replace)|shutil|\"(?:commit|reset|checkout|rm)\"", name)
            self.assertLessEqual(src.count("write_text("), 1, name)                                                                            # `--once --out`, a page's own file, and a copied surface
        self.assertRaises(RuntimeError, page.out_file, str(self.file(3)), self.root)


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
