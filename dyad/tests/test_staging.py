"""Row staging (dyad/scripts/staging.py; steward d-work #43). The fence fails closed: no path, a path read in part, a
directory, a pattern, a brace group, a second list in another form, governing text in each place, and `acts:` absent or
other than none are each refused, as are a row with no accepted intent, one refused a plan since, and the preference
`off`. The word list's limit is pinned as a limit. Deadlines and batches are counted by code; with nothing staged every
reading is empty."""
import datetime, os, shutil, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import dyadlib, staging as st
bd = dyadlib.load_guard("agent", "board")
ENG, OPS = "engineer-0000000b", "operate-0000000d"
NOW = datetime.datetime(2026, 2, 3, 12, 0, tzinfo=datetime.timezone.utc)
PLAN = "# Plan #1\n\nfiles touched: `src/shed.py`, tests/test_shed.py\nacts: none\n\n## Mutation\nPaint the shed.\n"


def at(hours: float) -> str:
    return st.minute(NOW + datetime.timedelta(hours=hours))


class World(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, self.root, True)
        p = mock.patch.dict(os.environ); p.start(); self.addCleanup(p.stop)
        for k in ("DYAD_INSTANCE", "DYAD_SESSION", "DYAD_HOST"):
            os.environ.pop(k, None)
        self.d = self.root / "agent-corpus" / "d-work"
        for s in ("rows", "plans", "board"):
            (self.d / s).mkdir(parents=True)
        self.prefs(**{"plan-mandate": "on"})

    def prefs(self, **kv):
        p = self.root / dyadlib.PREFERENCES_REL; p.parent.mkdir(exist_ok=True)
        p.write_text("| key | value | allowed | read by |\n|---|---|---|---|\n" + "".join(f"| {k} | {v} | x | y |\n" for k, v in kv.items()))

    def row(self, i, disposed="2026-02-01 Y intent", state="open", plan=PLAN):
        (self.d / "rows" / f"{i}.md").write_text(f"id: {i}\ntitle: row {i}\nopened: 2026-02-01\nstate: {state}\ndisposed: {disposed}\nrefs: \n")
        if plan is not None:
            (self.d / "plans" / f"{i}.md").write_text(plan)
        return {r.id: r for r in dyadlib.read_rows(self.root)}[i]

    def staged(self, i, tier="asap", since=0.0, unit=ENG, extra=""):
        due = st.due_of(tier, at(since))
        sub = {"unit": [unit], "tier": [tier], **({"due": [due]} if due else {})}
        f = {"holder": "program-0000000a", "owner": unit, "phase": bd.phase_render("staged", sub), "since": at(since), "note": "asked for"}
        (self.d / "board" / f"{i}.md").write_text(bd.render({**f, **bd.derive(i, f)}, bd.FIELDS) + extra)


class FenceTests(World):
    def files(self, line):
        return st.files_problems(f"# Plan #1\n\n{line}\n\nacts: none\n", st.Tree(self.root))

    def test_a_plain_plan_is_admitted(self):
        self.assertEqual(st.admission_problems(self.row(1), self.root), [])

    def test_no_path_read_is_refused(self):
        for line in ("", "files touched:", "files touched: none", "files touched: the shed and its tests",
                     "files touched: see the mutation\nsrc/shed.py", "## Files touched\nsrc/shed.py", "- files touched: src/shed.py"):
            with self.subTest(line=line):
                self.assertIn("names no file", self.files(line)[0])

    def test_a_list_read_in_part_is_refused(self):
        for line, word in (("files touched: src/a.py, src/{b,c}.py", "src/{b"), ("files touched: src/a.py src/<name>.py", "<name>"),
                           ("files touched: src/b.py src/a.py;dyad/rules/RULE-1-containment.md", "src/a.py;dyad"),
                           ("files touched: src/a.py, dyad\\rules\\x.md", "which cannot be read as one file"),
                           ("files touched: src/a.py\n\nfiles touched: every Rule that names it", "every Rule"),
                           ("files touched: src/a.py\n\n## Files touched, revision 2\ndyad/rules/RULE-1.md", "a second `files touched` list"),
                           ("files touched: src/a.py\n\n- files touched: dyad/rules/RULE-1.md", "a second `files touched` list")):
            with self.subTest(line=line):
                self.assertTrue(any(word in p for p in self.files(line)), self.files(line))

    def test_a_directory_a_pattern_and_a_bare_name_are_refused(self):
        (self.root / "dyad" / "rules").mkdir(parents=True); (self.root / "README.md").write_text("x")
        for line, word in (("src/a.py dyad/", "a directory"), ("src/a.py dyad/rules", "a directory"), ("src/a.py dyad", "'dyad'"),
                           ("src/a.py dyad/*", "a pattern"), ("dyad/r*/RULE-1.md", "a pattern"), ("dyad/scripts/../rules/a.md", "not plain"),
                           ("src/b.py src//a.py", "cannot be read as one file"), ("VOCABULARY.md", "a name with no directory"), ("new/thing", "may be a directory")):
            with self.subTest(line=line):
                self.assertTrue(any(word in p for p in self.files(f"files touched: {line}")), self.files(f"files touched: {line}"))
        self.assertEqual(self.files("files touched: README.md, src/a.py"), [])

    def test_governing_text_is_refused_in_each_place(self):
        for p in ("dyad/rules/RULE-3-d-work.md", "./dyad/rules/RULE-3-d-work.md", "crafts/x/rules/a.md", "workstation-corpus/rules/a.md",
                  "dyad/vocabulary/VOCABULARY.md", "crafts/x/vocabulary/CRAFT.md", "dyad/dmc/batch-share.jsonld", "crafts/x/dmc/a.jsonld",
                  "agent-corpus/dmc/a.jsonld", "dyad/playbooks/staging.md", "crafts/x/playbooks/a.md", "dyad/CLAUDE.md", "./CLAUDE.md",
                  "preferences-corpus/MANDATES.md", "preferences-corpus/PREFERENCES.md", "dyad/templates/PREFERENCES.md",
                  "crafts/x/templates/mandates.md", "DYAD/Rules/RULE-3-d-work.md"):
            with self.subTest(path=p):
                self.assertTrue(any("touches governing text" in m for m in self.files(f"files touched: src/a.py, `{p}`")), p)
        self.assertEqual(self.files("files touched: dyad/falsification/rules/rule-3-d-work.md, dyad/scripts/rules.py"), [])

    def test_acts_must_be_none(self):
        body = "\n\n## Mutation\nPaint it.\n"
        for line, word in (("", "no `acts: none` line"), ("acts:", "(empty)"), ("acts: a push of a tag", "a push of a tag"),
                           ("acts: none, except the release", "except the release"), ("acts: none\n**acts:** the release", "the release"),
                           ("acts: nothing", "nothing"), ("the acts are none", "no `acts: none` line")):
            with self.subTest(line=line):
                self.assertIn(word, st.acts_problems(line + body)[0])
        for line in ("acts: none", "- `acts: none`", "**acts:** none.", "Acts: None"):
            with self.subTest(line=line):
                self.assertEqual(st.acts_problems(line + body), [])

    def test_the_word_list_is_a_second_net_and_has_holes(self):
        m = lambda s, head="Mutation": st.acts_problems(f"acts: none\n\n## {head}\n{s}\n\n## Falsification\nA destructive act is none.\n")
        self.assertIn("destructive", m("Run the destructive step.")[0])
        self.assertIn("publish", m("Then publish it.", "Revision 2: the page")[0])           # a revision's own section is read
        self.assertEqual(m("Paint it."), [])                                                 # the falsification part is not
        self.assertIn("publish", st.acts_problems("acts: none\npublish it\n")[0])            # no mutation part: the whole text
        for hole in ("Run git push --force.", "Make the repository public.", "Cut 1.8.0 for everyone.", "Drop the table."):
            self.assertEqual(m(hole), [], "a hole the plan states (F4): only the `acts:` line stands there")

    def test_the_row_must_hold_an_accepted_intent_and_no_plan_answer(self):
        for disposed, state, word in (("", "open", "no accepted intent"), ("2026-02-01 Y intent; 2026-02-01 N intent", "open", "no accepted intent"),
                                      ("2026-02-01 Y intent; 2026-02-01 Y plan", "open", "already holds"), ("2026-02-01 Y intent", "planned", "planned, not open"),
                                      ("2026-02-01 Y intent; 2026-02-02 N plan", "open", "asked and refused")):
            with self.subTest(disposed=disposed, state=state):
                self.assertIn(word, st.admission_problems(self.row(1, disposed, state), self.root)[0])
        self.assertEqual(st.admission_problems(self.row(1, "2026-02-01 Y intent; 2026-02-02 N plan; 2026-02-02 Y intent"), self.root), [])
        self.assertIn("no plan file", st.admission_problems(self.row(2, plan=None), self.root)[0])

    def test_off_and_absent_admit_nothing(self):
        for kv in ({"plan-mandate": "off"}, {}, {"plan-mandate": "yes"}):
            self.prefs(**kv)
            self.assertIn("only while it is `on`", st.admission_problems(self.row(1), self.root)[0])

    def test_mandated_only(self):
        e = f"2026-02-03 {st.ENTRY}"
        for disposed, want in ((e, True), (f"2026-02-01 Y intent; {e}", True), (f"{e}; 2026-02-04 Y plan (revision 2)", False),
                               ("2026-02-04 Y plan", False), ("", False), ("2026-02-03 Y plan (mandate preference hardening-mandate)", False)):
            self.assertEqual(st.mandated_only(disposed), want, disposed)

    def test_an_entry_that_claims_the_mandate_is_known_in_any_spelling(self):
        d = "2026-02-03 "
        for e in (st.ENTRY, "Y plan (Mandate  preference plan_mandate)", "Y plan (batch #1, mandate preference plan-mandate)",
                  "Y plan (mandate preference planmandate)", "Y plan (mandate preference hardening-mandate, plan-mandate)"):
            self.assertTrue(st.names_mandate(d + e), e)
        for e in ("Y plan", "Y plan (mandate #4)", "Y plan (mandate preference hardening-mandate)", "Y plan (mandate preference attention-mandate)",
                  "N plan (plan-mandate)", "Y done (plan-mandate)"):
            self.assertFalse(st.names_mandate(d + e), e)


class BatchTests(World):
    def groups(self, now=NOW):
        return [(x["ids"], x["runs"]) for x in st.batches(self.root, bd.load(self.root), now)]

    def test_rows_share_by_unit_and_place(self):
        self.prefs(**{"host-path": "workstation-corpus"})
        for i, files, unit in ((1, "dyad/scripts/a.py", ENG), (2, "dyad/hooks/b.py", ENG), (3, "dyad/scripts/a.py", OPS),
                               (4, "crafts/x/scripts/a.py", ENG), (5, "crafts/y/scripts/a.py", ENG)):
            self.row(i, plan=PLAN.replace("`src/shed.py`, tests/test_shed.py", files)); self.staged(i, "optimal", unit=unit)
        self.assertEqual(sorted(self.groups()), [([1, 2], True), ([3], False), ([4], False), ([5], False)])
        self.prefs(**{"batch-min": "3"})
        self.assertIn(([1, 2], False), self.groups())

    def test_a_deadline_starts_a_lone_row_and_not_urgent_never_starts_alone(self):
        self.row(1); self.staged(1, "asap"); self.row(2, plan="# Plan\n"); self.staged(2, "not-urgent")
        self.assertEqual(self.groups(), [([1], False), ([2], False)])
        self.assertEqual(self.groups(NOW + datetime.timedelta(minutes=256)), [([1], True), ([2], False)])
        self.assertEqual(self.groups(NOW + datetime.timedelta(days=90))[1], ([2], False))

    def test_an_unmet_gate_holds_a_row_out(self):
        files = PLAN.replace("`src/shed.py`, tests/test_shed.py", "dyad/scripts/a.py")
        self.row(1, plan=files); self.row(2, plan=files); self.row(3, "2026-02-01 Y plan", "planned")
        self.staged(1); self.staged(2, extra="gates: #3:done\n")
        self.assertEqual(self.groups(NOW + datetime.timedelta(days=9)), [([1], True), ([2], False)])
        self.assertIn("waits on #3", "\n".join(st.stage_lines(self.root, NOW)))
        self.row(3, "2026-02-01 Y plan; 2026-02-02 Y done", "done")
        self.assertEqual(self.groups(), [([1, 2], True)])

    def test_coming_part(self):
        self.assertIsNone(st.coming_part([], now=NOW))
        self.row(1); self.staged(1, "asap"); self.row(2); self.staged(2, "not-urgent", since=-30)
        got = bd.load(self.root)
        self.assertEqual(st.coming_part(got, now=NOW), f"staged 2, next due {at(256 / 60)} (oldest not urgent 1d6h)")
        self.assertEqual(st.coming_part(got, now=NOW + datetime.timedelta(hours=5)), "staged 2, 1 overdue (oldest not urgent 1d11h)")
        self.assertIn("Coming: staged 2", bd.closing_line(self.root))
        self.assertEqual(bd.derived_queue(self.root)["plan-ready"], [])                 # a staged row's plan is not owed a question

    def test_nothing_staged_reads_empty(self):
        self.prefs(**{"plan-mandate": "off"}); self.row(1, state="planned", disposed="2026-02-01 Y plan")
        self.assertEqual(st.stage_lines(self.root, NOW), ["stage: nothing staged"])
        line = bd.closing_line(self.root)
        with mock.patch.object(st, "coming_part", lambda *a, **k: None):
            self.assertEqual(bd.closing_line(self.root), line)
        self.assertNotIn("staged", line)


if __name__ == "__main__":
    unittest.main()
