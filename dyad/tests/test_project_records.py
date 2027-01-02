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
        self.assertEqual(self.text(), "")
    def test_grouped_by_area_then_status_and_marked(self):
        self.plot(1, area="yard", refs='["#3", garden-plot-2]'); self.plot(2, status="archived"); self.plot(3); self.commit("records: x\n\nDyad-Records: new")
        self.plot(3, soil="mud", title="Bed three"); self.plot(1, area="yard", refs='["#3", garden-plot-2]', crop="beans"); self.commit()
        t = self.text(); self.assertEqual(t, self.text())
        self.assertLess(t.index("<b>garden</b>"), t.index("<b>yard</b>")); self.assertLess(t.index("<b>empty</b>"), t.index("<b>archived</b>"))
        self.assertIn(f"3 records of 1 type(s), {2 if fx.lib.has_pydantic() else 2} not yet reconciled", t); self.assertIn("edited: crop", t)
        self.assertIn('href="#row-3"', t); self.assertIn('href="#record-garden-plot-2"', t); self.assertIn("2 record(s), 1 not yet reconciled", t)
        if fx.lib.has_pydantic():
            self.assertIn("`soil` is not one of its choices", t)
    def test_every_value_is_text(self):
        evil = "'<img src=x onerror=alert(1)>\"&'"
        self.plot(1, title=evil, area=evil, crop=evil, colour=evil, refs="['<b>', 'javascript:alert(1)']", beside=evil, status=evil, body="<script>alert(1)</script> https://x.org\n")
        self.put("<b>pond/x.md", "x"); self.put("garden-plot/<i>.md", "x"); t = self.text()
        self.assertNotRegex(t, r"<(img|script|i>|b>pond)"); self.assertNotIn("https://x.org", t)
        self.assertEqual([h for h in re.findall(r'href="([^"]*)"', t) if not h.startswith("#")], [])
        full = page.render("s", NOW, [("records", "Records", t)]); self.assertNotIn("<img", full)
    def test_the_dashboard_finds_the_tab(self):
        self.assertIn("records", [m.VIEW[0] for m in page.view_modules()])
        self.plot(1); self.commit(); text, lines, failed = page.build(self.root); self.assertNotIn("records", failed); self.assertIn('id="view-records"', text)
    def test_live_run(self):
        root = dyadlib.repo_root(); self.assertIsInstance(pr.view(root, page.as_of(root)), str)


if __name__ == "__main__":
    unittest.main()
