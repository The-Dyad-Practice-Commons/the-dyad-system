"""Records view tests (dyad/scripts/project_records.py; steward d-work #53), over the invented store of
`test_typed_records.py`: records by area, then status; what is not yet reconciled marked with its reason; every value
escaped, a hostile one too; links only to rows and records; equal bytes twice; no tab where there is no record; a live run."""
import datetime, re, sys, unittest
from pathlib import Path
PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG / "scripts"))
import dyadlib
import project_operation as page
import project_records as pr
fx = dyadlib.load_module(Path(__file__).with_name("test_typed_records.py"), "records_view_fixture")
NOW = datetime.datetime(2027, 1, 2, tzinfo=datetime.timezone.utc)


class RecordsViewTests(fx.Base):
    def text(self):
        return pr.view(self.root, NOW)
    def test_no_record_no_tab(self):
        import shutil
        shutil.rmtree(self.root / fx.INST / "records"); self.assertEqual(self.text(), "")
    def test_grouped_by_area_then_status_and_marked(self):
        yard = {"area": '"yard"', "refs": '["#3", "garden-plot-2"]', "remarks": '"one\\ntwo"', "history": '"garden-plot-1.md"', "watered": "false"}
        self.put("garden-plot/garden-plot-1.md", "# Long\n\nA text."); self.plot(1, **yard); self.plot(2, status='"archived"'); self.plot(3); self.commit("records: x\n\nDyad-Records: new")
        self.plot(3, size='"big"', title='"Bed three"'); self.plot(1, **yard, crop='"beans"'); self.commit()
        t = self.text(); self.assertEqual(t, self.text())
        self.assertLess(t.index("<b>garden</b>"), t.index("<b>yard</b>")); self.assertLess(t.index("<b>empty</b>"), t.index("<b>archived</b>"))
        self.assertIn("5 records of 2 type(s)", t); self.assertIn("`size` is not a number", t); self.assertIn("3 record(s), 1 not yet reconciled", t); self.assertIn("Library book", t)      # the types are records too
        self.assertIn('href="#row-3"', t); self.assertIn('href="#record-garden-plot-2"', t)
        self.assertIn("one<br>two", t); self.assertIn("# Long<br><br>A text.", t); self.assertIn("<dt>Watered this week</dt><dd>no</dd>", t)
        if not fx.lib.lacking():
            self.assertIn("edited: crop", t); self.assertIn("2 not yet reconciled", t)
    def test_a_view_is_a_sub_tab_that_shows_its_fields_alone(self):
        self.plot(1, status='"planted"', crop='"beans"', sown="2027-01-01"); self.plot(2); self.assertNotIn('role="tab"', self.text())
        self.put("record-view/v.toml", fx.VIEW); t = self.text()
        self.assertIn(">All records</button>", t); cut = t[t.index('id="records-view-v"'):]
        self.assertIn("<small>beans · Garden plot</small>", cut); self.assertIn("<dt>What grows here</dt>", cut); self.assertNotIn("<dt>Soil</dt>", cut); self.assertNotIn("t-garden-plot-2", cut); self.assertEqual(t.count('id="record-garden-plot-1"'), 1)
        self.put("record-view/v.toml", fx.VIEW.replace('"active"', '"draft"')); self.assertNotIn('role="tab"', self.text())
        self.put("record-view/v.toml", "title = 3"); self.assertIn("record-view/v.toml", self.text()); self.assertIn("record-garden-plot-2", self.text())
    def test_every_value_is_text(self):
        evil = "'<img src=x onerror=alert(1)>\"&'"
        self.plot(1, title=evil, area=evil, crop=evil, colour=evil, refs="['<b>', 'javascript:alert(1)']", beside=evil, status=evil, remarks=evil, tools=f"[{evil}]", size=evil, history=evil, **{"yield": "{ '<img>' = '<img>' }"})
        self.put("garden-plot/garden-plot-2.md", "<script>alert(1)</script> https://x.org\n"); self.plot(2, history='"garden-plot-2.md"', title="['<img>']")
        self.put("<b>pond/x.toml", "x"); self.put("garden-plot/<i>.toml", "x"); self.put("record-view/<i>.toml", "x"); t = self.text()
        self.assertNotRegex(t, r"<(img|script|i>|b>pond)"); self.assertNotIn("https://x.org", t); self.assertIn("&lt;script&gt;", t)
        self.assertEqual([h for h in re.findall(r'href="([^"]*)"', t) if not h.startswith("#")], [])
        full = page.render("s", NOW, [("records", "Records", t)]); self.assertNotIn("<img", full)
    def test_the_dashboard_finds_the_tab(self):
        self.assertIn("records", [m.VIEW[0] for m in page.view_modules()])
        self.plot(1); self.commit(); text, lines, failed = page.build(self.root); self.assertNotIn("records", failed); self.assertIn('id="view-records"', text)
    def test_live_run(self):
        root = dyadlib.repo_root(); self.assertIsInstance(pr.view(root, page.as_of(root)), str)


if __name__ == "__main__":
    unittest.main()
