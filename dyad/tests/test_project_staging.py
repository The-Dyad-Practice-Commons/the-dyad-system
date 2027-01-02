"""The Staging tab (dyad/scripts/project_staging.py; steward d-work #43) over an invented system with a board history: a
row staged, started late and done, a batch of two, a row sent back, a row still waiting. Each audit fact stands beside
its record at a commit, and one no record holds is missing. With nothing ever staged there is no tab, and the page, the
closing line and the board are the same bytes as with staging's code out of the way."""
import datetime, os, re, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import dyadlib, project_operation as po, project_staging as ps, staging as st
bd = dyadlib.load_guard("agent", "board")
ENG, HOME = "engineer-0000000a", "program-0000000c"
DAY = "2026-02-{:02}T{:02}:00:00+00:00"


class World(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="dyad-st-"); self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        p = mock.patch.dict(os.environ); p.start(); self.addCleanup(p.stop)
        for k in ("DYAD_INSTANCE", "DYAD_SESSION"):
            os.environ.pop(k, None)
        self.d = self.root / "agent-corpus" / "d-work"
        for s in ("rows", "board", "plans"):
            (self.d / s).mkdir(parents=True)
        self.git("init", "-q")

    def git(self, *a, when=DAY.format(1, 0)):
        env = {**dyadlib.git_env(), "GIT_COMMITTER_DATE": when, "GIT_AUTHOR_DATE": when}
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.org", *a], cwd=self.root, check=True,
                              capture_output=True, text=True, env=env).stdout.strip()

    def row(self, i, state="open", disposed="2026-02-01 Y intent"):
        (self.d / "rows" / f"{i}.md").write_text(f"id: {i}\ntitle: Paint shed {i}\nopened: 2026-02-01\nstate: {state}\ndisposed: {disposed}\nrefs: \n")
        (self.d / "plans" / f"{i}.md").write_text(f"# Plan #{i}\n\nfiles touched: dyad/scripts/shed{i}.py\nacts: none\n")

    def board(self, i, phase, since, note="", **sub):
        f = {"holder": HOME, "owner": ENG, "phase": bd.phase_render(phase, {"unit": [ENG], **{k: [v] for k, v in sub.items()}}), "since": since, "note": note}
        (self.d / "board" / f"{i}.md").write_text(bd.render({**f, **bd.derive(i, f)}, bd.FIELDS))

    def commit(self, day, hour=0):
        self.git("add", "-A"); self.git("commit", "-qm", "x", when=DAY.format(day, hour)); return self.git("rev-parse", "HEAD")

    def drawer(self, text, anchor):
        """One drawer's whole inside, nested drawers included."""
        at, depth = text.index(f'id="{anchor}"'), 1
        for m in re.finditer(r"<(/?)details", text[at:]):
            depth += -1 if m[1] else 1
            if not depth:
                return text[at:at + m.start()]


class StagingTabTests(World):
    def setUp(self):
        super().setUp()
        for i in (*range(1, 6), 8):
            self.row(i)
        with (self.d / "rows" / "5.md").open("a") as f:
            f.write("project: 8\n")
        self.board(1, "staged", "2026-02-01T00:00Z", "the fair is on Monday", tier="asap", due="2026-02-01T04:16Z")
        for i in (2, 3):
            self.board(i, "staged", "2026-02-01T00:00Z", tier="optimal", due="2026-02-03T20:16Z")
        self.board(4, "staged", "2026-02-01T00:00Z", tier="not-urgent")
        self.first = self.commit(1)
        self.board(1, "building", "2026-02-01T09:00Z"); self.commit(1, 9)
        for i in (2, 3):
            self.board(i, "building", "2026-02-02T00:00Z")
        self.start = self.commit(2)
        self.board(4, "plan-ready", "2026-02-02T05:00Z", "it needs a Rule"); self.commit(2, 5)
        self.board(4, "building", "2026-02-02T06:00Z"); self.board(5, "staged", "2026-02-02T06:00Z", "asked for", tier="convenience", due="2026-02-02T23:04Z")
        m = "2026-02-01 Y intent; 2026-02-02 Y plan (mandate preference plan-mandate)"
        for i in (2, 3):
            self.row(i, "done", f"{m}; 2026-02-03 Y done (batch #2,#3, merges PR #9 at {'a' * 40})"); (self.d / "board" / f"{i}.md").unlink()
        self.row(6, "done", f"2026-02-01 Y plan; 2026-02-02 N done; 2026-02-02 Y plan (revision 2); 2026-02-03 Y done (merges PR #7 at {'b' * 40}, PR #8 at {'c' * 40})")
        self.row(7, "done", "2026-02-01 Y plan; 2026-02-03 Y done")
        self.commit(3)
        self.text = ps.view(self.root, po.as_of(self.root))

    def test_the_audit_reads_each_fact_beside_its_record(self):
        one = self.drawer(self.text, "audit-1")
        for want in ("asap", "the fair is on Monday", "2026-02-01T04:16Z", "2026-02-01T09:00Z, late", f"board/1.md @ {self.first[:12]}", "alone", "not yet", "2026-02-01 Y intent"):
            self.assertIn(want, one)
        two = self.drawer(self.text, "audit-2")
        for want in ("2026-02-02T00:00Z, on time", f"@ {self.start[:12]}", 'href="#row-3"', "Y done", po.MISSING):   # its ground was never written
            self.assertIn(want, two)
        four = self.drawer(self.text, "audit-4")
        self.assertIn("it needs a Rule", four); self.assertIn("not started", four); self.assertIn("no deadline", four)

    def test_lanes_batches_and_the_measure(self):
        self.assertIn("1 staged, 1 past the deadline; 5 ever staged. Preference plan-mandate: off.", self.text)
        five = self.drawer(self.text, "staged-5")
        for want in ("due 2026-02-02T23:04Z, passed", "<dd>2026-02-02T23:04Z, passed</dd>", "asked for", ENG, "no other row", "The row itself", 'href="#row-8"'):   # its project
            self.assertIn(want, five)
        self.assertIn("Runs now", self.text); self.assertIn("its deadline has passed", self.text)
        self.assertIn("staged: 2 done rows, 1 merged PRs (0.50 a row), 0 refused Dones, 0 plans asked again", self.text)
        self.assertIn("not staged: 1 done rows, 2 merged PRs (2.00 a row), 1 refused Dones, 1 plans asked again", self.text)   # #7 merged none

    def test_the_page_holds_the_tab_and_every_link_resolves(self):
        text, lines, failed = po.build(self.root)
        self.assertEqual(failed, []); self.assertIn('data-k="staging"', text)
        ids = set(re.findall(r' id="([^"]+)"', text))
        self.assertTrue(set(re.findall(r'href="#([^"]+)"', text)) <= ids)
        self.assertEqual(text, po.build(self.root)[0])

    def test_record_text_is_escaped(self):
        self.board(5, "staged", "2026-02-02T06:00Z", "<b>now</b>", tier="convenience", due="2026-02-02T23:04Z"); self.commit(3, 1)
        self.assertNotIn("<b>now</b>", ps.view(self.root, po.as_of(self.root)))


class OffTests(World):
    def test_nothing_staged_changes_no_byte(self):
        self.row(1); self.row(2, "planned", "2026-02-01 Y plan"); self.board(2, "building", "2026-02-01T00:00Z"); self.commit(1)
        now = datetime.datetime(2026, 2, 2, tzinfo=datetime.timezone.utc)
        self.assertEqual(ps.view(self.root, now), "")
        faces = lambda: (po.build(self.root), bd.closing_line(self.root), bd.board_lines(self.root, now))
        got = faces()
        mods = [m for m in po.view_modules() if m.VIEW[0] != "staging"]
        with mock.patch.object(po, "view_modules", lambda pkg=None: mods), mock.patch.object(st, "coming_part", lambda *a, **k: None):
            self.assertEqual(faces(), got)
        self.assertNotIn("taging", got[0][0])


if __name__ == "__main__":
    unittest.main()
