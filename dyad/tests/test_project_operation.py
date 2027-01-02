"""Operation Dashboard tests (dyad/scripts/project_operation.py; steward d-work #42): an invented system renders Rows in
its lanes; a craft's view is discovered by its `VIEW` line, ordered by rank and linked to; a link to nothing becomes
text; a view that raises is a named tab and exit 1; `now` is the newest commit's time, so two renders are equal bytes;
record text is escaped; a live run over this instance."""
import datetime, os, re, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import project_operation as po
import dyadlib

ROWS = {1: ("open", "Paint the <b>shed</b>", "", "waiting-on: operator\nowner: engineer-0000000a\nquestion: Y/N: proceed with #1 as planned?"),
        2: ("planned", "Mend the gate", "refs #1 #77", "waiting-on: unit engineer-0000000a\nowner: engineer-0000000a\nphase: building\n  unit: engineer-0000000a"),
        3: ("open", "Order nails", "", "waiting-on: external the shop\nowner: operate-0000000b"),
        4: ("open", "See https://example.org", "", None), 5: ("backlog", "Plant a hedge", "", None), 6: ("done", "Buy paint", "", None)}
WHEN = "2026-02-03T04:05:06+00:00"


def fixture(tc) -> Path:
    tmp = tempfile.TemporaryDirectory(prefix="dyad-op-"); tc.addCleanup(tmp.cleanup)
    root = Path(tmp.name)
    rows, board = root / "agent-corpus/d-work/rows", root / "agent-corpus/d-work/board"
    rows.mkdir(parents=True); board.mkdir(parents=True)
    for i, (state, title, refs, entry) in ROWS.items():
        (rows / f"{i}.md").write_text(f"id: {i}\ntitle: {title}\nopened: 2026-02-01\nstate: {state}\ndisposed: \nrefs: {refs}\n")
        if entry:
            (board / f"{i}.md").write_text(f"holder: program-0000000c\n{entry}\nsince: 2026-02-02T04:05Z\n")
    env = {**dyadlib.git_env(), "GIT_COMMITTER_DATE": WHEN, "GIT_AUTHOR_DATE": WHEN}
    for a in (["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@example.org", "commit", "-qm", "x"]):
        subprocess.run(["git", *a], cwd=root, check=True, capture_output=True, env=env)
    return root


class View:
    """A craft's view, as the page sees a projector module."""
    def __init__(self, key, rank, body):
        self.VIEW, self.body = (key, key.title(), rank), body
    def view(self, root, now):
        if isinstance(self.body, Exception):
            raise self.body
        return self.body


class OperationTests(unittest.TestCase):
    def setUp(self):
        self.root = fixture(self)
        for k in ("DYAD_INSTANCE", "DYAD_SESSION"):
            p = mock.patch.dict(os.environ); p.start(); self.addCleanup(p.stop); os.environ.pop(k, None)

    def page(self, *extra):
        with mock.patch.object(po, "view_modules", lambda pkg=None: sorted([po, *extra], key=lambda m: m.VIEW[2])):
            return po.build(self.root)

    def test_now_is_the_newest_commit(self):
        self.assertEqual(po.as_of(self.root), datetime.datetime.fromisoformat(WHEN))
        with tempfile.TemporaryDirectory() as d, self.assertRaises(RuntimeError):
            po.as_of(Path(d))

    def test_each_row_stands_in_its_lane(self):
        want = {1: "you", 2: "unit", 3: "outside", 4: "none", 5: "backlog"}
        _, entries = po.rows_data(self.root)
        self.assertEqual({i: po.lane(ROWS[i][0], entries.get(i, {})) for i in want}, want)
        self.assertEqual(po.lane("blocked", {}), "outside")
        text, _, failed = self.page()
        self.assertEqual(failed, [])
        self.assertEqual(sorted(re.findall(r'id="row-(\d+)"', text)), ["1", "2", "3", "4", "5"])
        self.assertIn("5 rows not finished; 1 finished.", text)

    def test_a_row_shows_its_question_age_and_gaps(self):
        text, _, _ = self.page()
        row1 = text[text.index('id="row-1"'):].split("</details>")[0]
        self.assertIn("Y/N: proceed with #1 as planned?", row1); self.assertIn("1d0h", row1)
        row4 = text[text.index('id="row-4"'):].split("</details>")[0]
        self.assertIn(po.MISSING, row4)

    def test_one_drawer_shape_and_one_link_target(self):
        rows, entries = po.rows_data(self.root)
        now = po.as_of(self.root)
        here, copy = (po.row_drawer(1, rows, entries[1], False, now, home) for home in (True, False))
        self.assertEqual(here.replace(' id="row-1"', ""), copy); self.assertLess(copy.index("question"), copy.index("state"))
        text, _, _ = self.page()
        self.assertEqual(text.count("<details"), text.count("</details>")); self.assertEqual(text.count("<details"), text.count('<details class="d'))
        self.assertIn('<details class="d top" open><summary><b>Waiting on you</b> <em>1</em>', text)
        self.assertIn('<details class="d top"><summary><b>Backlog, not started</b>', text)

    def test_record_text_is_escaped_and_no_url_survives(self):
        text, _, _ = self.page()
        self.assertIn("&lt;b&gt;shed", text); self.assertNotIn("https://example.org", text)
        for load in ("src=", "<link", "url(", 'href="http', "@import"):
            self.assertNotIn(load, text)

    def test_links_resolve_across_views_or_become_text(self):
        bare, _, _ = self.page()
        self.assertNotIn('href="#unit-', bare)                                  # no view draws a unit: plain text
        text, _, _ = self.page(View("units", 10, '<details id="unit-engineer-0000000a"><summary>u</summary></details>'))
        self.assertIn('href="#unit-engineer-0000000a"', text); self.assertNotIn('href="#unit-operate-0000000b"', text)
        self.assertIn('href="#row-1"', text); self.assertNotIn("#row-77", text)
        ids = set(re.findall(r' id="([^"]+)"', text))
        self.assertTrue(set(re.findall(r'href="#([^"]+)"', text)) <= ids)
        self.assertLess(text.index('data-k="units"'), text.index('data-k="rows"'))

    def test_a_failed_view_is_named_and_exits_1(self):
        text, lines, failed = self.page(View("units", 10, ValueError("bad <record>")))
        self.assertEqual(failed, ["units"]); self.assertIn("ValueError: bad &lt;record&gt;", text); self.assertIn('id="row-1"', text)
        self.assertTrue(lines[0].startswith("FAIL"))
        with mock.patch.object(po, "build", lambda root: ("x", lines, failed)), mock.patch.object(dyadlib, "repo_root", lambda: self.root), \
                mock.patch("builtins.print"):
            self.assertEqual(po.main(), 1)

    def test_same_records_same_bytes(self):
        self.assertEqual(self.page()[0], self.page()[0])

    def test_discovery_reads_the_view_line(self):
        mods = po.view_modules()
        keys = [m.VIEW[0] for m in mods]
        self.assertIn("rows", keys); self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual([m.VIEW[2] for m in mods], sorted(m.VIEW[2] for m in mods))
        self.assertTrue(all(callable(m.view) for m in mods))
        self.assertIsNone(po.VIEW_LINE.search('x = 1\n    VIEW = ("a", "A", 1)\n'))

    def test_live_run(self):
        root = dyadlib.repo_root()
        text, _, failed = po.build(root)
        self.assertEqual(failed, []); self.assertIn(po.TITLE, text); self.assertTrue(text.endswith("</html>\n"))


if __name__ == "__main__":
    unittest.main()
