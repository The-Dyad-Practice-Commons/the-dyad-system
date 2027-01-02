"""Unit type sheet tests (dyad/scripts/unit_type.py; steward d-work #46): the command writes nothing; a charter is
held only as a row on `origin/main`, so a proposal, a local edit, a commit on a branch and another holder's row are not;
the kit reaches the home, areas and other units as its lines say; an operator's own type gets the narrowest proposal."""
import contextlib, hashlib, io, os, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG / "scripts"))
import dyadlib
import unit_type as ut

seats = ut.seats()
HEAD = "| " + " | ".join(seats.MANDATE_COLUMNS) + " |\n" + "|---" * len(seats.MANDATE_COLUMNS) + "|\n"
ROW = "| {0} | engineer | the looms | the shed | 2 | a new loom | x |\n"


class UnitTypeTests(unittest.TestCase):
    def setUp(self):
        p = mock.patch.dict(os.environ); p.start(); self.addCleanup(p.stop)
        for k in ("DYAD_SESSION", "DYAD_INSTANCE", "CLAUDE_CODE_SESSION_ID"):
            os.environ.pop(k, None)
        tmp = tempfile.TemporaryDirectory(prefix="dyad-type-"); self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "weaving-shed"; (self.root / "preferences-corpus").mkdir(parents=True)
        self.git("init", "-q", "-b", "main"); self.table(""); self.publish()

    def git(self, *a):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.org", *a], cwd=self.root, check=True, capture_output=True,
                              text=True, env=dyadlib.git_env()).stdout

    def table(self, rows: str):
        (self.root / ut.TABLE).write_text(HEAD + rows)

    def commit(self):
        self.git("add", "-A"); self.git("commit", "-qm", "x", "--allow-empty")

    def publish(self):
        self.commit(); self.git("update-ref", "refs/remotes/origin/main", "HEAD")

    def run_it(self, *a, want=0) -> str:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(ut.main(list(a), self.root), want, err.getvalue())
        return out.getvalue() + err.getvalue()

    def assertNotHeld(self, text):
        self.assertIn(f"CHARTER, proposed: {ut.NO_CHARTER}", text); self.assertNotIn("CHARTER, held", text); self.assertNotIn("the looms", text)

    def test_it_writes_nothing(self):
        def state():
            return {str(p.relative_to(self.root)): (p.stat().st_mtime_ns, hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else "")
                    for p in sorted(self.root.rglob("*"))}                                     # the work tree, the index, every ref and object
        before = state()
        for a in ((), ("engineer",), ("program",), ("engineer", "--topic", "looms")):
            self.run_it(*a)
        self.run_it("nobody", want=1); self.run_it("engineer", "looms", want=2)
        self.assertEqual(state(), before)

    def test_a_row_on_origin_main_is_held(self):
        self.table(ROW.format("engineer-<hp>")); self.publish()
        text = self.run_it("engineer")
        self.assertIn(f"CHARTER, held ({ut.REF} at {self.git('rev-parse', 'HEAD')[:12]})", text); self.assertIn("domain: the looms", text); self.assertNotIn(ut.NO_CHARTER, text)
        self.assertNotHeld(self.run_it("engineer", "--topic", "looms")); self.assertNotHeld(self.run_it("audit"))      # one row is one unit's

    def test_a_proposal_is_never_held(self):
        text = self.run_it("engineer")
        self.assertNotHeld(text)
        row = next(r for r in seats.template_rows(seats.TEMPLATE) if r["function"] == "engineer")
        self.assertIn("| " + " | ".join(row.values()) + " |", text); self.assertIn("With none, read and propose, and change nothing.", text)
        self.assertEqual(ut.held(self.root, "engineer")[0], None)

    def test_a_local_edit_a_staged_edit_and_a_branch_are_not_held(self):
        self.table(ROW.format("engineer-<hp>")); self.assertNotHeld(self.run_it("engineer"))
        self.git("add", "-A"); self.assertNotHeld(self.run_it("engineer"))
        self.git("checkout", "-q", "-b", "mine"); self.commit(); self.assertNotHeld(self.run_it("engineer"))
        self.git("checkout", "-q", "main"); self.git("merge", "-q", "mine"); self.assertNotHeld(self.run_it("engineer"))    # local main, not origin's
        self.git("update-ref", "refs/remotes/origin/main", "main"); self.assertIn("CHARTER, held", self.run_it("engineer"))

    def test_a_held_row_survives_a_local_removal(self):
        self.table(ROW.format("engineer-<hp>")); self.publish(); self.table("")
        self.assertIn("CHARTER, held", self.run_it("engineer"))

    def test_without_origin_main_nothing_is_held(self):
        self.table(ROW.format("engineer-<hp>")); self.commit(); self.git("update-ref", "-d", "refs/remotes/origin/main")
        text = self.run_it("engineer"); self.assertNotHeld(text); self.assertIn("no origin/main in this checkout", text)

    def test_another_holders_row_is_not_this_units(self):
        self.table(ROW.format("engineer-0000000a")); self.publish()
        self.assertIn("seat: engineer-0000000a", self.run_it("engineer"))                         # asked before a session exists: who holds it
        os.environ["DYAD_SESSION"] = "engineer-0000000b"
        text = self.run_it("engineer"); self.assertNotHeld(text); self.assertIn("holds the charter of engineer-0000000a, another holder", text)
        os.environ["DYAD_SESSION"] = "engineer-0000000a"; self.assertIn("CHARTER, held", self.run_it("engineer"))

    def test_the_kit_by_kind(self):
        sec, desk, home = self.run_it("audit"), self.run_it("audit", "--topic", "looms"), self.run_it("program")
        everyone = seats.kit_lines("duty", "none", root=PKG); self.assertEqual(len(everyone), 2)
        for d in everyone:
            self.assertIn(d, sec); self.assertIn(d, home); self.assertNotIn(d, desk)
        own = seats.kit_lines("duty", "audit", False, root=PKG); self.assertTrue(own); self.assertIn(own[0], sec); self.assertIn(own[0], desk)
        self.assertIn(", an area\n", sec); self.assertIn(", a unit under Assurance\n", desk); self.assertIn(", the home\n", home)
        self.assertIn("project operation --unit audit-<hp>", sec); self.assertIn('"ws/assurance Operation Dashboard", private', sec); self.assertNotIn("dashboard", desk)
        self.assertIn("  navigator  ./dyad/bin/dyad navigator\n", home); self.assertNotIn("dyad navigator", sec + desk)   # steward #54
        self.assertLess(home.index("  navigator  "), home.index("  dashboard  ")); self.assertIn("the copy for a phone", home)
        self.assertIn('"ws/home Operation Dashboard"', home); self.assertIn("dyad/playbooks/incident-hardening.md", sec)

    def test_an_operators_own_type(self):
        (self.root / "preferences-corpus" / seats.OWN).write_text("function: garden\ndomain: garden garden\npurpose: garden plans the beds\n"
                                                                   "duty: garden ask before anything is bought\nduty: * say the weather\n")
        text = self.run_it("garden")
        self.assertTrue(text.startswith("Garden: plans the beds")); self.assertIn("| garden-<hp> | garden | plans the beds | its own rows", text); self.assertIn("| 0 | everything else |", text)
        self.assertIn("ask before anything is bought", text); self.assertIn("say the weather", text); self.assertIn("keep its board true", text)     # duties add
        self.assertRegex(self.run_it(), r"(?m)^garden +Garden +plans the beds  \(yours\)$")
        self.assertIn("say the weather", self.run_it("audit"))

    def test_every_proposal_fits_the_table(self):
        for f in seats.rules(root=PKG)[1]:
            for topic in ("", "looms"):
                if topic and f == seats.LEADER:
                    continue
                row = ut.proposed(f, topic, "x")
                self.assertEqual(tuple(row), seats.MANDATE_COLUMNS); self.assertNotIn("<type>", str(row)); self.assertEqual("one private page of its own" in row["fence"], not topic, (f, topic))
                self.assertEqual(seats.check_mandates(HEAD + "| " + " | ".join(row.values()) + " |\n", [f]), [])

    def test_bad_words_are_refused(self):
        self.assertIn("unit_types", self.run_it("nobody", want=1)); self.run_it("engineer", "--topic", "Big Looms", want=1); self.run_it("program", "--topic", "Big Looms", want=1)
        self.run_it("--help", want=2); self.run_it("engineer", "--topic", want=2)

    def test_a_unit_the_home_tracks_and_a_recorded_second_home(self):   # steward d-work #50
        text = self.run_it("program", "--topic", "jars")
        self.assertIn("unit:    program-jars-<hp>, a unit the home tracks", text); self.assertNotIn("dashboard  ", text); self.assertNotHeld(text)
        d = self.root / "agent-corpus" / "d-work" / "board"; d.mkdir(parents=True); (d / "_cos-jars.md").write_text("holder: x\n")
        self.assertIn("unit:    program-jars-<hp>, the home", self.run_it("program", "--topic", "jars"))

    def test_live_run(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(ut.main(["engineer"]), 0)


if __name__ == "__main__":
    unittest.main()
