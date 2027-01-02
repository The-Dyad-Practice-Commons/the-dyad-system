"""typed_records.py, the guard of the record store (entity `typed_record`; Rule-16 Store, steward d-work #53): the store's
problems fail and a missing pydantic warns; each commit pushed deletes no record, keeps the fields of a record's making,
moves a status as its type allows and takes no id the base holds; a merge is judged for the first two. A problem of a record
not yet reconciled warns, and fails a push that touches that record."""
import os, shutil, subprocess, sys, tempfile, unittest, unittest.mock
from pathlib import Path
PKG = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PKG / "scripts"))
import dyadlib
g = dyadlib.load_guard("agent", "typed_records")
INST = "agent-corpus"
TYPE = (PKG / "templates" / "records" / "record-type" / "garden-plot.toml").read_text()
REC = 'id = "garden-plot-{n}"\ntype = "garden-plot"\ntitle = "{title}"\nstatus = "{status}"\narea = "garden"\ncreated = 2027-01-02\nupdated = 2027-01-02\nby = "agent"\nsource = "{source}"\nsoil = "clay"\ncrop = "beans"\nsown = 2027-01-01\n'


def git(d, *a):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=d, check=True, capture_output=True, text=True, env=dyadlib.git_env()).stdout.strip()


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()).resolve(); self.addCleanup(shutil.rmtree, self.root, True)
        patch = unittest.mock.patch.dict(os.environ, {"DYAD_INSTANCE": INST}); patch.start(); self.addCleanup(patch.stop)
        git(self.root, "init", "-q", "-b", "main")
        (self.store / "record-type").mkdir(parents=True); (self.store / "record-type" / "garden-plot.toml").write_text(TYPE)
        self.rec(1); self.base = self.commit("base")
    store = property(lambda s: s.root / INST / "records")
    def rec(self, n, title="Bed", status="empty", source="prompt one"):
        p = self.store / "garden-plot" / f"garden-plot-{n}.toml"; p.parent.mkdir(exist_ok=True); p.write_text(REC.format(n=n, title=title, status=status, source=source)); return p
    def commit(self, m):
        git(self.root, "add", "-A"); git(self.root, "commit", "-qm", m); return git(self.root, "rev-parse", "HEAD")
    def moved(self):
        return "\n".join(g.check_transaction(self.root, self.base, "HEAD"))
    def test_the_contract_and_the_package_check(self):
        self.assertIsNone(dyadlib.contract_problem(g))
        self.assertEqual([m for m in g.check_package(self.root) if not m.startswith("warning: pydantic")], [])
        self.assertEqual(g.summary(self.root), "2 typed record(s) of 2 type(s)"); self.assertEqual(g.main([str(self.root)]), 0)
        self.rec(1, status="gone"); self.commit("records: x\n\nDyad-Records: set"); (bad,) = [m for m in g.check_package(self.root) if "pydantic" not in m]
        self.assertTrue(bad.startswith("garden-plot/garden-plot-1.toml: `status` is none of")); self.assertEqual(g.main([str(self.root)]), 1)
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(g.check_package(Path(d)), [])
        self.assertEqual([f[0] for f in g.describe(self.root)["fields"]], list(g.FIELDS))
    def test_a_problem_not_yet_reconciled_warns_and_fails_its_own_push(self):
        self.rec(1, status="gone"); self.commit("by hand"); (bad,) = [m for m in g.check_package(self.root) if "pydantic" not in m]
        self.assertTrue(bad.startswith("warning: garden-plot/garden-plot-1.toml: `status` is none of")); self.assertIn("not yet reconciled", bad); self.assertEqual(g.main([str(self.root)]), 0)
        self.assertIn("`status` is none of", self.moved()); self.base = git(self.root, "rev-parse", "HEAD"); self.rec(2); self.commit("another"); self.assertEqual(self.moved(), "")
    def test_a_lawful_range_passes(self):
        self.rec(1, status="planted"); self.commit("plant"); self.rec(1, status="resting", title="Bed two"); self.rec(2); self.commit("rest"); self.assertEqual(self.moved(), "")
    def test_each_breach_is_named(self):
        self.rec(1, status="resting"); self.commit("skip"); self.assertIn("moves the status from empty to resting", self.moved())
        self.rec(1, source="prompt two"); self.commit("source"); self.assertIn("changes source", self.moved())
        self.rec(1).unlink(); self.commit("gone"); self.assertIn("is deleted; a record is archived", self.moved())
    def test_a_wrong_view_fails(self):
        (self.store / "record-view").mkdir(); (self.store / "record-view" / "v.toml").write_text('id = "v"\ntype = "record-view"\ntypes = ["garden-plot"]\nedit = ["size"]\n'); self.assertIn("record-view/v.toml: `edit` opens size", "".join(g.check_package(self.root)))
    def test_a_rename_is_a_deletion(self):
        git(self.root, "mv", f"{INST}/records/garden-plot/garden-plot-1.toml", "elsewhere.md"); self.commit("out"); self.assertIn("is deleted", self.moved())
    def test_an_id_the_base_holds_is_not_given_again(self):
        git(self.root, "checkout", "-q", "--orphan", "other"); git(self.root, "rm", "-qrf", "--cached", "."); self.rec(1, source="prompt three"); self.commit("mine")
        self.assertIn("already another record's on the base", self.moved())
    def test_a_merge_that_drops_a_record_is_named(self):
        git(self.root, "checkout", "-qb", "side"); self.rec(2); self.commit("two"); git(self.root, "checkout", "-q", "main"); self.rec(3); self.commit("three")
        git(self.root, "merge", "-q", "--no-commit", "--no-ff", "side"); (self.store / "garden-plot" / "garden-plot-2.toml").unlink(); self.commit("merge")
        self.assertIn("garden-plot-2.toml is deleted", self.moved())


if __name__ == "__main__":
    unittest.main()
