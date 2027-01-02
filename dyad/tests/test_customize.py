"""customize.py: every shipped surface, and the example type and view, copies into the system's own folder and works there unchanged; nothing is
written over; a copy says what it was made from, and is named when the shipped one has changed or is gone; the example surface draws the example store."""
import contextlib, io, shutil, sys, unittest
from pathlib import Path
PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG / "scripts"))
import customize as cz
import dyadlib
import project_operation as page
fx = dyadlib.load_module(Path(__file__).with_name("test_typed_records.py"), "customize_fixture")


class CopyTests(fx.Base):
    def test_every_surface_copies_and_draws_as_the_shipped_one(self):
        self.plot(1); self.commit(); now = page.as_of(self.root); before = {s.key: page.draw(s, self.root, now) for s in page.surfaces(self.root)}
        for name, src in cz.sources().items():
            if src.suffix == ".py":
                p = cz.copy(self.root, name); self.assertEqual(p, self.root / fx.INST / "surfaces" / f"{name}.py"); self.assertRaises(RuntimeError, cz.copy, self.root, name)
        got = {s.key: s for s in page.surfaces(self.root)}; self.assertEqual(set(got), set(before) | {"garden"})
        for key, s in got.items():
            self.assertTrue(s.own); self.assertEqual(s.wrong, ""); body, wrong = page.draw(s, self.root, now); self.assertEqual(wrong, "")
            if key in before:
                self.assertEqual(body, before[key][0], key)
        self.assertIn("needs water", page.draw(got["garden"], self.root, now)[0]); self.assertEqual(cz.notices(self.root), {})
    @fx.NEEDS
    def test_the_example_type_and_view(self):
        shutil.rmtree(self.root / fx.INST / "records"); fx.git(self.root, "checkout", "-q", "--orphan", "new"); fx.git(self.root, "add", "-A"); fx.git(self.root, "commit", "-qm", "x"); fx.git(self.root, "branch", "-qD", "main"); fx.git(self.root, "branch", "-qm", "main")
        p = cz.copy(self.root, "garden-plot"); self.assertEqual(p.relative_to(self.root).as_posix(), f"{fx.INST}/records/record-type/garden-plot.toml"); self.assertEqual(cz.notices(self.root), {}); self.assertEqual(self.bad(), ""); self.assertRaises(RuntimeError, cz.copy, self.root, "garden-plot")
        p.write_text(p.read_text().replace('status = "draft"', 'status = "active"')); cz.copy(self.root, "weekly-check"); self.assertEqual(self.bad(), "")
    def test_a_changed_or_gone_source_is_said(self):
        p = cz.copy(self.root, "garden"); rel = p.relative_to(self.root).as_posix(); other = self.root / "up" / "dyad"; src = other / "templates" / "surfaces" / "garden.py"; src.parent.mkdir(parents=True)
        src.write_bytes(cz.sources()["garden"].read_bytes()); self.assertEqual(cz.notices(self.root, other), {}); src.write_text("new"); self.assertIn("has changed since", cz.notices(self.root, other)[rel]); src.unlink(); self.assertIn("no longer shipped", cz.notices(self.root, other)[rel])
        p.write_text(p.read_text().replace("dyad/templates/surfaces/garden.py of", "../../../etc/hostname of")); self.assertIn("no longer shipped", cz.notices(self.root)[rel]); p.write_text("# mine\n"); self.assertEqual(cz.notices(self.root), {})
    def test_the_command(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(cz.main(["garden"], self.root), 0); self.assertEqual(cz.main(["garden"], self.root), 1); self.assertEqual(cz.main(["../x"], self.root), 1); self.assertEqual(cz.main([], self.root), 1)
        self.assertIn("surfaces/garden.py", out.getvalue()); self.assertIn("never written over", err.getvalue()); self.assertIn("garden, garden-plot, notice, records, rows", err.getvalue())


if __name__ == "__main__":
    unittest.main()
