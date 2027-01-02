import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
import dyadlib
d = dyadlib.load_guard("agent", "prs")

LEDGER = """| id | title | opened | state | disposed | refs |
|----|-------|--------|-------|----------|------|
| 1 | done one | 2026-09-12 | done | 2026-09-12 Y plan; 2026-09-12 Y done | |
| 2 | open planned | 2026-09-12 | open | 2026-09-12 Y plan | |
| 3 | open unplanned | 2026-09-12 | open | | |
| 4 | blocked planned | 2026-09-12 | blocked | 2026-09-12 Y plan; 2026-09-12 N | |
| 5 | backlog | 2026-09-12 | backlog | | |
| 6 | planned | 2026-09-13 | planned | 2026-09-13 Y plan | |
"""

class DworkLinkTests(unittest.TestCase):
    def test_passes_open_and_blocked_with_plan(self):
        self.assertEqual(d.check("fix. d-work #2, d-work #4, d-work #6.", LEDGER), [])
    def test_no_citation(self):
        self.assertIn("cites no", d.check("no ref here; d-work#2 malformed", LEDGER)[0])
    def test_not_in_ledger(self):
        self.assertIn("#99 not in ledger", d.check("d-work #99", LEDGER)[0])
    def test_done_and_backlog_refused(self):
        self.assertIn("is done", d.check("d-work #1", LEDGER)[0])
        self.assertIn("is backlog", d.check("d-work #5", LEDGER)[0])
    def test_plan_gate(self):
        self.assertIn("no 'Y plan'", d.check("d-work #3", LEDGER)[0])
    def test_plan_gate_parses_entries(self):
        """#250: the gate reads one parsed entry that *is* a plan-`Y`, never the words anywhere in the column."""
        def gate(disposed):
            ledger = ("| id | title | opened | state | disposed | refs |\n|----|-------|--------|-------|----------|------|\n"
                      f"| 9 | t | 2026-10-01 | open | {disposed} | |\n")
            return d.check("d-work #9", ledger)
        for refused in ("2026-10-01 Y backlog (asked: Y plan later)", "2026-10-01 N plan (wanted Y plan)",
                        "2026-10-01 Y intake (Y plan pending)", "2026-10-01 Y planning deferred", "2026-10-01 Y plan-shape",
                        "2026-10-01 N Y plan", "Y plan"):
            self.assertIn("no 'Y plan'", gate(refused)[0], refused)
        for accepted in ("2026-10-01 Y plan", "2026-10-01 Y plan (mandate #524)",
                         "2026-10-01 Y plan (batch #1,#2,#3)", "2026-10-01 Y plan (revision 3, batch #4,#5)",
                         "2026-10-01 Y backlog; 2026-10-02 N plan; 2026-10-03 Y plan (revision 2)",
                         "2026-10-01 Y plan, relayed via program-59cec502"):
            self.assertEqual(gate(accepted), [], accepted)
        self.assertTrue(d.has_plan_y("2026-10-01 Y plan")); self.assertFalse(d.has_plan_y(""))
    def test_duplicate_citation_counted_once(self):
        self.assertEqual(d.cited("d-work #2 and again d-work #2"), [2])
    def test_contract(self):
        self.assertEqual((d.ENTITY, d.CORPUS, d.TRANSACTION, d.FIELDS), ("pr", "agent", True, ("body",)))
    def test_a_base_with_no_store_reads_as_an_empty_ledger(self):
        """A base holding no d-work store at all: the gate warns and judges nothing (d-work #5). #715 asked only that
        such a base not crash, and the gate then judged the range against an empty ledger — so on a repository that
        will never hold a ledger (the reference distribution, which ships no instance) and on a fresh install before
        its first row, every citation was unknown and every uncited branch uncited, and no contributor could push at
        all. #715 never asked whether such a repository should be gated; this test asserts the new answer and its
        boundary: one row at the base arms the gate in full again, so the skip cannot widen."""
        import os, subprocess, tempfile
        root = Path(tempfile.mkdtemp()); sh = lambda *a: subprocess.run(a, cwd=root, check=True, capture_output=True, text=True)
        sh("git", "init", "-q", "-b", "main"); sh("git", "config", "user.email", "t@t"); sh("git", "config", "user.name", "t")
        sh("git", "commit", "-q", "--allow-empty", "-m", "root"); base = sh("git", "rev-parse", "HEAD").stdout.strip()
        os.environ.pop("DYAD_INSTANCE", None)
        sh("git", "checkout", "-q", "-b", "agent/1-x"); (root / "f").write_text("f"); sh("git", "add", "-A")
        sh("git", "commit", "-qm", "work (d-work #1)")
        got = d.check_transaction(root, base, sh("git", "rev-parse", "HEAD").stdout.strip())
        self.assertEqual(len(got), 1, got)                               # one line, judging nothing
        self.assertTrue(got[0].startswith("warning: no d-work store at"), got[0])
        self.assertNotIn("not in ledger", got[0])
        (root / "g").write_text("g"); sh("git", "add", "-A"); sh("git", "commit", "-qm", "no citation")
        sh("git", "checkout", "-q", "-b", "agent/none", base); (root / "h").write_text("h"); sh("git", "add", "-A")
        sh("git", "commit", "-qm", "uncited")
        got = d.check_transaction(root, base, "HEAD")                    # an uncited branch is warned, not refused
        self.assertEqual(len(got), 1, got)
        self.assertTrue(got[0].startswith("warning: no d-work store at"), got[0])
        self.assertNotIn("cites no", got[0])
        # The boundary: one real row at the base and the gate judges in full again.
        sh("git", "checkout", "-q", "main")
        rows = root / "agent-corpus" / "d-work" / "rows"; rows.mkdir(parents=True)
        (rows / "1.md").write_text("id: 1\ntitle: one\nopened: 2026-11-21\nstate: open\ndisposed: 2026-11-21 Y plan\nrefs: \n")
        sh("git", "add", "-A"); sh("git", "commit", "-qm", "ledger: open #1")
        base = sh("git", "rev-parse", "HEAD").stdout.strip()
        sh("git", "checkout", "-q", "-b", "agent/1-y"); (root / "i").write_text("i"); sh("git", "add", "-A")
        sh("git", "commit", "-qm", "work (d-work #1)")
        self.assertEqual(d.check_transaction(root, base, sh("git", "rev-parse", "HEAD").stdout.strip()), [])
        sh("git", "checkout", "-q", "-b", "agent/none-2", base); (root / "j").write_text("j"); sh("git", "add", "-A")
        sh("git", "commit", "-qm", "uncited")
        got = d.check_transaction(root, base, sh("git", "rev-parse", "HEAD").stdout.strip())
        self.assertEqual(len(got), 1, got); self.assertIn("cites no", got[0])

    def test_transaction_check_reads_branch_messages(self):
        import os, subprocess, tempfile
        root = Path(tempfile.mkdtemp()); sh = lambda *a: subprocess.run(a, cwd=root, check=True, capture_output=True, text=True)
        sh("git", "init", "-q", "-b", "main"); sh("git", "config", "user.email", "t@t"); sh("git", "config", "user.name", "t")
        rows = root / "agent-corpus" / "d-work" / "rows"; rows.mkdir(parents=True)
        (rows / "2.md").write_text("id: 2\ntitle: two\nopened: d\nstate: planned\ndisposed: 2026-10-01 Y plan\nrefs: \n")
        sh("git", "add", "-A"); sh("git", "commit", "-qm", "root"); base = sh("git", "rev-parse", "HEAD").stdout.strip()
        os.environ.pop("DYAD_INSTANCE", None)
        self.assertEqual(d.check_transaction(root, base, base), [])          # on main: nothing to say
        sh("git", "checkout", "-q", "-b", "agent/2-x"); (root / "f").write_text("f"); sh("git", "add", "-A"); sh("git", "commit", "-qm", "work (d-work #2)")
        head = sh("git", "rev-parse", "HEAD").stdout.strip()
        self.assertEqual(d.check_transaction(root, base, head), [])
        (root / "g").write_text("g"); sh("git", "add", "-A"); sh("git", "commit", "-qm", "more (d-work #3)")
        self.assertIn("#3 not in ledger", d.check_transaction(root, base, sh("git", "rev-parse", "HEAD").stdout.strip())[0])
        sh("git", "checkout", "-q", "--detach", base)                       # #617: a detached HEAD at the base, as
        self.assertEqual(d.check_transaction(root, base, base), [])          # `automaton sweep --stores` runs: empty, nothing claimed

    def test_a_mandated_row_may_not_touch_governing_text_whatever_its_plan_said(self):
        """steward #43: each commit is judged by the row it cites, one citing none by every row of the range, a merge's own
        content as uncited; an explicit plan-Y lifts it; another row of the batch is not touched by it."""
        import os, subprocess, tempfile
        root = Path(tempfile.mkdtemp()); sh = lambda *a: subprocess.run(a, cwd=root, check=True, capture_output=True, text=True)
        rev = lambda: sh("git", "rev-parse", "HEAD").stdout.strip()
        os.environ.pop("DYAD_INSTANCE", None)
        sh("git", "init", "-q", "-b", "main"); sh("git", "config", "user.email", "t@t"); sh("git", "config", "user.name", "t")
        rows = root / "agent-corpus" / "d-work" / "rows"; rows.mkdir(parents=True)
        m = "2026-10-01 Y intent; 2026-10-01 Y plan (mandate preference plan-mandate)"
        for i, d_ in ((2, m), (3, "2026-10-01 Y plan"), (4, m + "; 2026-10-02 Y plan (revision 2)")):
            (rows / f"{i}.md").write_text(f"id: {i}\ntitle: t\nopened: d\nstate: planned\ndisposed: {d_}\nrefs: \n")
        sh("git", "add", "-A"); sh("git", "commit", "-qm", "root"); base = rev()
        def work(*commits):
            sh("git", "checkout", "-q", "-B", "w", base)
            for n, (msg, path) in enumerate(commits):
                p = root / path; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(f"{n}{path}")
                sh("git", "add", "-A"); sh("git", "commit", "-qm", msg)
            return d.check_transaction(root, base, rev())
        rule = "dyad/rules/RULE-1.md"
        self.assertEqual(work(("a (d-work #2)", "src/a.py")), [])
        for p in (rule, "crafts/x/rules/a.md", "dyad/dmc/a.jsonld", "dyad/playbooks/a.md", "dyad/vocabulary/V.md", "CLAUDE.md", "preferences-corpus/PREFERENCES.md"):
            (got,) = work(("a (d-work #2)", "src/a.py"), ("b (d-work #2)", p))
            self.assertIn(p, got); self.assertIn("under #2", got)
        self.assertEqual(work(("a (d-work #2)", "src/a.py"), ("b (d-work #3)", rule)), [])       # a batch: each its own row
        self.assertEqual(work(("a (d-work #4)", rule)), [])                                     # asked since: lifted
        self.assertIn("cites no row of its own", work(("a (d-work #2)", "src/a.py"), ("b (d-work #3)", "src/b.py"), ("b", rule))[0])
        work(("a (d-work #2)", "src/a.py")); sh("git", "checkout", "-q", "-b", "side", base)
        (root / "src").mkdir(exist_ok=True); (root / "src/c.py").write_text("c"); sh("git", "add", "-A"); sh("git", "commit", "-qm", "c (d-work #2)")
        sh("git", "checkout", "-q", "w"); sh("git", "merge", "-q", "--no-ff", "--no-commit", "side")
        (root / rule).parent.mkdir(parents=True, exist_ok=True); (root / rule).write_text("x"); sh("git", "add", "-A"); sh("git", "commit", "-qm", "merge side")
        self.assertIn("a merge touches governing text", d.check_transaction(root, base, rev())[0])

    def test_ledger_only_range_is_clerical_and_skipped(self):
        """d-work #191: a range touching only <instance>/d-work/ records a prompt or a disposition and
        claims no d-work (Rule-2, Rule-3), so the gate skips it — measured over the branch's own commits
        (three-dot), so code `main` gained after the branch point never re-arms the gate."""
        import os, subprocess, tempfile
        root = Path(tempfile.mkdtemp()); sh = lambda *a: subprocess.run(a, cwd=root, check=True, capture_output=True, text=True)
        rev = lambda: sh("git", "rev-parse", "HEAD").stdout.strip()
        sh("git", "init", "-q", "-b", "main"); sh("git", "config", "user.email", "t@t"); sh("git", "config", "user.name", "t")
        rows = root / "agent-corpus" / "d-work" / "rows"; rows.mkdir(parents=True)
        (rows / "2.md").write_text("id: 2\ntitle: two\nopened: d\nstate: open\ndisposed: \nrefs: \n")
        sh("git", "add", "-A"); sh("git", "commit", "-qm", "root"); base = rev()
        os.environ.pop("DYAD_INSTANCE", None)
        sh("git", "checkout", "-q", "-b", "ledger")
        (rows / "2.md").write_text("id: 2\ntitle: two\nopened: d\nstate: planned\ndisposed: 2026-10-01 Y plan\nrefs: \n")
        sh("git", "add", "-A"); sh("git", "commit", "-qm", "ledger: #2 planned"); ledger = rev()
        self.assertTrue(d.ledger_only(root, base, ledger))
        self.assertEqual(d.check_transaction(root, base, ledger), [])        # no citation needed
        sh("git", "checkout", "-q", "main"); (root / "code.py").write_text("x"); sh("git", "add", "-A")
        sh("git", "commit", "-qm", "code lands on main"); moved = rev()
        sh("git", "checkout", "-q", "ledger")
        self.assertTrue(d.ledger_only(root, moved, ledger))                  # main's code is not the branch's
        self.assertEqual(d.check_transaction(root, moved, ledger), [])
        (root / "f.py").write_text("f"); sh("git", "add", "-A"); sh("git", "commit", "-qm", "code, no citation")
        mixed = rev()
        self.assertFalse(d.ledger_only(root, base, mixed))
        self.assertIn("cites no", d.check_transaction(root, base, mixed)[0])  # any other path re-arms the gate
        self.assertFalse(d.ledger_only(root, base, base))                    # an empty range is not ledger-only
        sh("git", "checkout", "-q", "-B", "audits", base)
        (root / "agent-corpus" / "audits").mkdir(parents=True); (root / "agent-corpus" / "audits" / "INCIDENTS.md").write_text("x")
        sh("git", "add", "-A"); sh("git", "commit", "-qm", "an audit, no citation")
        self.assertFalse(d.ledger_only(root, base, rev()))                   # the instance is not the ledger: d-work/ is the boundary
        self.assertIn("cites no", d.check_transaction(root, base, rev())[0])

    def test_a_records_only_range_cites_nothing(self):
        """Steward #53: typed records alone claim no d-work; a type file, or a record beside code, does."""
        import os, subprocess, tempfile
        root = Path(tempfile.mkdtemp()); sh = lambda *a: subprocess.run(a, cwd=root, check=True, capture_output=True, text=True)
        rev = lambda: sh("git", "rev-parse", "HEAD").stdout.strip()
        sh("git", "init", "-q", "-b", "main"); sh("git", "config", "user.email", "t@t"); sh("git", "config", "user.name", "t")
        os.environ.pop("DYAD_INSTANCE", None)
        def work(*paths):
            sh("git", "checkout", "-q", "--detach", base)
            for path in paths:
                p = root / path; p.parent.mkdir(parents=True, exist_ok=True); p.write_text("x")
            sh("git", "add", "-A"); sh("git", "commit", "-qm", "x")
            return d.check_transaction(root, base, rev())
        (root / "agent-corpus/d-work/rows").mkdir(parents=True); (root / "agent-corpus/d-work/rows/2.md").write_text("id: 2\ntitle: two\nopened: d\nstate: open\ndisposed: \nrefs: \n")
        sh("git", "add", "-A"); sh("git", "commit", "-qm", "root"); base = rev()
        rec = "agent-corpus/records/garden-plot/garden-plot-1.toml"
        self.assertEqual(work(rec), [])
        for more in ("agent-corpus/records/record-type/garden-plot.toml", "code.py"):
            self.assertIn("cites no", work(rec, more)[0])

    def test_a_move_of_code_into_the_ledger_is_not_ledger_only(self):
        """#191: `git diff --name-only` lists only a rename's destination; the gate must see the source too."""
        import os, subprocess, tempfile
        root = Path(tempfile.mkdtemp()); sh = lambda *a: subprocess.run(a, cwd=root, check=True, capture_output=True, text=True)
        rev = lambda: sh("git", "rev-parse", "HEAD").stdout.strip()
        sh("git", "init", "-q", "-b", "main"); sh("git", "config", "user.email", "t@t"); sh("git", "config", "user.name", "t")
        (root / "dyad").mkdir(); (root / "dyad" / "guard.py").write_text("x = 1\n" * 20)
        (root / "agent-corpus" / "d-work" / "rows").mkdir(parents=True)
        (root / "agent-corpus" / "d-work" / "rows" / "1.md").write_text("id: 1\ntitle: one\nopened: d\nstate: open\ndisposed: \nrefs: \n")
        sh("git", "add", "-A"); sh("git", "commit", "-qm", "root"); base = rev()
        os.environ.pop("DYAD_INSTANCE", None)
        sh("git", "checkout", "-q", "-b", "move"); sh("git", "mv", "dyad/guard.py", "agent-corpus/d-work/notes.py")
        sh("git", "commit", "-qm", "ledger: notes")
        self.assertFalse(d.ledger_only(root, base, rev()))
        self.assertIn("cites no", d.check_transaction(root, base, rev())[0])
        for form in (str(root / "agent-corpus"), "agent-corpus/"):           # the same verdict whatever form DYAD_INSTANCE takes
            with self.subTest(form=form):
                os.environ["DYAD_INSTANCE"] = form
                try:
                    sh("git", "checkout", "-q", "-B", "ok", base); (root / "agent-corpus" / "d-work" / "r.md").write_text("r")
                    sh("git", "add", "-A"); sh("git", "commit", "-qm", "ledger")
                    self.assertTrue(d.ledger_only(root, base, rev()))
                finally:
                    os.environ.pop("DYAD_INSTANCE", None)

    def test_events_only_range_is_clerical_and_skipped(self):
        """d-work #438: a range touching only `<host>/runbooks/events/` records observations and claims no
        d-work, so the gate skips it as it skips a ledger-only range; a range mixing ledger-only and
        events-only commits is neither, and so is a commit touching a run-book beside its events."""
        import os, subprocess, tempfile
        prev = {k: os.environ.pop(k, None) for k in ("DYAD_HOST", "DYAD_RUNBOOKS", "DYAD_INSTANCE")}
        def restore():
            for k, v in prev.items():
                os.environ.pop(k, None)
                if v is not None:
                    os.environ[k] = v
        self.addCleanup(restore)
        root = Path(tempfile.mkdtemp()); sh = lambda *a: subprocess.run(a, cwd=root, check=True, capture_output=True, text=True)
        rev = lambda: sh("git", "rev-parse", "HEAD").stdout.strip()
        sh("git", "init", "-q", "-b", "main"); sh("git", "config", "user.email", "t@t"); sh("git", "config", "user.name", "t")
        rows = root / "agent-corpus" / "d-work" / "rows"; rows.mkdir(parents=True)
        (rows / "2.md").write_text("id: 2\ntitle: two\nopened: d\nstate: open\ndisposed: \nrefs: \n")
        ev = root / "workstation-corpus" / "runbooks" / "events"; ev.mkdir(parents=True)
        sh("git", "add", "-A"); sh("git", "commit", "-qm", "root"); base = rev()
        sh("git", "checkout", "-q", "-b", "events")
        (ev / "sessions.jsonl").write_text('{"a": 1}\n'); sh("git", "add", "-A"); sh("git", "commit", "-qm", "events: sessions")
        events = rev()
        self.assertTrue(d.events_only(root, base, events)); self.assertFalse(d.ledger_only(root, base, events))
        self.assertEqual(d.check_transaction(root, base, events), [])        # no citation needed
        (rows / "2.md").write_text("id: 2\ntitle: two\nopened: d\nstate: planned\ndisposed: 2026-10-01 Y plan\nrefs: \n")
        sh("git", "add", "-A"); sh("git", "commit", "-qm", "ledger: #2 planned")
        mixed = rev()
        self.assertFalse(d.events_only(root, base, mixed)); self.assertFalse(d.ledger_only(root, base, mixed))
        self.assertIn("cites no", d.check_transaction(root, base, mixed)[0])  # one class at a time
        sh("git", "checkout", "-q", "-B", "runbook", base); ev.mkdir(parents=True, exist_ok=True)   # an empty directory is not tracked
        (root / "workstation-corpus" / "runbooks" / "sessions.md").write_text("x"); (ev / "sessions.jsonl").write_text('{"a": 1}\n')
        sh("git", "add", "-A"); sh("git", "commit", "-qm", "a run-book and its events")
        self.assertFalse(d.events_only(root, base, rev()))
        self.assertIn("cites no", d.check_transaction(root, base, rev())[0])  # a run-book is no observation

if __name__ == "__main__":
    unittest.main()
