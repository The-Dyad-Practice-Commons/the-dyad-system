"""Notice view tests (crafts/cabinet/projectors/project_notice.py; steward d-work #44), over the invented system of
`test_project_units.py`: the solos to look at and no paired unit among them, late mail and the boxes nobody reads, the
charter no unit holds, what Units leaves out; its links open drawers of Units; equal bytes twice; a live run."""
import re, sys, unittest
from pathlib import Path
from unittest import mock
CRAFT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(CRAFT.parents[1] / "dyad" / "scripts"), str(CRAFT / "projectors")]
import dyadlib
import project_operation as page
import project_notice as pn
tu = dyadlib.load_module(Path(__file__).with_name("test_project_units.py"), "units_view_fixture")


class NoticeTests(unittest.TestCase):
    def setUp(self):
        self.root = tu.fixture(self)
        self.text = pn.view(self.root, tu.NOW)

    def test_solos_to_look_at(self):
        got = pn.solos(pn.pu.collect(self.root, tu.NOW)[0])
        for part in ("2 silent", "1 starved", "2 idle"):
            self.assertIn(part, got)
        self.assertNotIn("counsel", got); self.assertNotIn("working", got); self.assertIn(got, self.text)        # paired, and busy: neither is listed

    def test_mail_charters_and_what_is_left_out(self):
        self.assertIn(f"{tu.GONE}: 2 late, the newest sent 2026-01-26", self.text)
        self.assertIn("communicate-fair-&lt;hp&gt;", self.text)
        self.assertIn("1 earlier holder(s) not shown", self.text); self.assertIn("1 presence file(s) not shown", self.text)

    def test_links_open_units_and_the_tab_is_last(self):
        mods = [pn.pu, page, pn]
        with mock.patch.object(page, "view_modules", lambda pkg=None: mods):
            text, _, failed = page.build(self.root)
            self.assertEqual(text, page.build(self.root)[0])
        self.assertEqual(failed, [])
        notice = text[text.index('id="view-notice"'):]
        self.assertIn(f'href="#unit-{tu.OPS}"', notice)
        self.assertTrue(set(re.findall(r'href="#([^"]+)"', notice)) <= set(re.findall(r' id="([^"]+)"', text)))
        self.assertEqual([m.VIEW[0] for m in page.view_modules()][-1], "notice")

    def test_live_run(self):
        root = dyadlib.repo_root()
        self.assertIn("Solos to look at", pn.view(root, page.as_of(root)))


if __name__ == "__main__":
    unittest.main()
