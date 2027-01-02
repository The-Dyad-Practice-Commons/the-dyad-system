"""seats.py (entity `seat`; #383; the cabinet craft's until steward #50): the unit-name form as the presence guard reads it, the advisory
lines over a fixture store, the mandates table against the template, and the live repo (never a failure)."""
import datetime, shutil, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
import dyadlib
seats, names = dyadlib.load_guard("agent", "seats"), dyadlib.load_guard("agent", "sessions")
PKG = Path(__file__).resolve().parents[3]                       # a root with no preferences: the shipped list, whatever this system adds
TEMPLATE = PKG / "templates" / "mandates.md"

def recorded(root: Path, **files: str) -> Path:
    """Board files under `root`: `_cos_alice="…"` is `_cos-alice.md`, `r8="…"` the entry of row 8."""
    d = root / "agent-corpus" / "d-work" / "board"; d.mkdir(parents=True, exist_ok=True)
    for n, text in files.items():
        (d / ((n.removeprefix("r") if n[0] == "r" else n.replace("_cos_", "_cos-")) + ".md")).write_text(text)
    return root

def fixture(names: list[str], mandates: str | None = None) -> Path:
    root = Path(tempfile.mkdtemp())
    d = root / "agent-corpus" / "d-work" / "sessions"; d.mkdir(parents=True)
    for n in names:
        (d / f"{n}.md").write_text(f"session: {n}\nseen: 2026-10-22T00:00:00+00:00\nroot: /r\nrows: \nfiles: \n")
    if mandates is not None:
        (root / "preferences-corpus").mkdir(); (root / "preferences-corpus" / "MANDATES.md").write_text(mandates)
    return root

class SeatForm(unittest.TestCase):
    def setUp(self):
        self.form, self.functions = seats.rules(root=PKG)
    def test_rules_file_declares_the_seven_functions(self):
        self.assertEqual(self.functions, ["program", "counsel", "audit", "engineer", "distribute", "operate", "communicate", "orchestrate"])
    def test_reading_rule(self):
        k = lambda n: names.seat_kind(names.parse_seat(n, self.form), self.functions, PKG)
        self.assertEqual(k("program-0123abcd"), "leader")
        self.assertEqual(k("counsel-4d5e6f7a"), "secretary")
        self.assertEqual(k("engineer-tools-1a2b3c4d"), "desk")
        self.assertEqual(k("program-alice-0123abcd"), "desk")     # no board records a home of that name: a unit the home tracks (organization.md §7); the words are data
        self.assertEqual(k("foo-4d5e6f7a"), "unknown-function")
        self.assertEqual(names.parse_seat("counsel-4d5e6f7a", self.form), {"function": "counsel", "topic": None, "hp": "4d5e6f7a"})
    def test_the_board_tells_a_second_home_from_a_unit_the_home_tracks(self):
        """steward #50: `program-<word>` is read from the record, by the one reader: a `_cos-<word>.md`, or an entry filed under that cabinet."""
        root = fixture([]); self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        k = lambda n: names.seat_kind(names.parse_seat(n, self.form), self.functions, root)
        self.assertEqual([k(f"program-{w}-0123abcd") for w in ("alice", "jars", "bob")], ["desk"] * 3)
        recorded(root, _cos="holder: program-0123abcd\n", _cos_alice="holder: program-alice-0123abcd\n", r8="holder: x\ncabinet: program-bob\n", r9="holder: x\nnote: see cabinet: program-jars\n")
        self.assertEqual(names.homes(root), {"alice", "bob"})
        self.assertEqual([k(f"program-{w}-0123abcd") for w in ("alice", "jars", "bob")], ["leader", "desk", "leader"])
        self.assertEqual(k("engineer-alice-0123abcd"), "desk"); self.assertEqual(k("program-0123abcd"), "leader")
        self.assertFalse(hasattr(seats, "parse_seat") or hasattr(seats, "kind"), "one reader, the presence guard's")
    def test_history_is_outside_the_form(self):
        for n in ("cab-2", "cos-1", "cos", "unnamed-00aa11bb22cc", "ds-cabinet-term-1", "Counsel-4d5e6f7a", "counsel-0032B4C0", "counsel-0032b4c"):
            self.assertIsNone(names.parse_seat(n, self.form), n)

class Advisory(unittest.TestCase):
    def test_names_are_counted_never_failed(self):
        msgs = seats.check_names(["cab-2", "counsel-4d5e6f7a", "unnamed-x", "zed-4d5e6f7a"], *seats.rules(root=PKG))
        self.assertEqual(len(msgs), 2)
        self.assertTrue(msgs[0].startswith("warning: 2 of 4 presence file(s) are outside the unit-name form"), msgs[0]); self.assertIn("cab-2, unnamed-x", msgs[0])
        self.assertTrue(msgs[1].startswith("warning: 1 presence file(s) name a function outside"), msgs[1]); self.assertIn("first: zed-4d5e6f7a", msgs[1])
        self.assertEqual(seats.check_names(["counsel-4d5e6f7a"], *seats.rules(root=PKG)), [])
    def test_two_live_leaders_of_one_operator_warn(self):
        form, functions = seats.rules(root=PKG)
        never, always = (lambda seen: False), (lambda seen: True)
        rec = lambda n: {"_path": f"{n}.md", "seen": "x"}
        two = [rec("program-0123abcd"), rec("program-4d5e6f7a"), rec("counsel-4d5e6f7a")]
        msgs = seats.check_leaders(two, form, functions, never)
        self.assertEqual(len(msgs), 1); self.assertIn("2 live homes for one Operator", msgs[0])
        self.assertIn("program-0123abcd, program-4d5e6f7a", msgs[0])
        self.assertEqual(seats.check_leaders(two, form, functions, always), [])          # a stale seat is off the board (d-work #531)
        operators = [rec("program-alice-0123abcd"), rec("program-bob-4d5e6f7a"), rec("program-1a2b3c4d")]
        root = fixture([]); self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        self.assertEqual(seats.check_leaders(operators + [rec("program-alice-1a2b3c4d")], form, functions, never, root), [])   # no board of theirs: units, not homes (steward #50)
        recorded(root, _cos_alice="holder: x\n", _cos_bob="holder: x\n")
        self.assertEqual(seats.check_leaders(operators, form, functions, never, root), [])     # one home per Operator: no warning
        same = operators + [rec("program-alice-1a2b3c4d")]
        msgs = seats.check_leaders(same, form, functions, never, root)
        self.assertEqual(len(msgs), 1); self.assertIn("Operator 'alice'", msgs[0])
        self.assertEqual(seats.check_leaders([rec("cos-1"), rec("cos-0123abcd"), rec("program-0123abcd")], form, functions, never), [])   # history is not a home
    def test_check_package_reads_live_leaders(self):
        root = fixture(["program-0123abcd", "program-4d5e6f7a"], TEMPLATE.read_text()); self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        self.assertEqual(seats.check_package(root), [])                                  # the fixture's `seen` is past the stale window
        d = root / "agent-corpus" / "d-work" / "sessions"
        now = datetime.datetime.now(datetime.UTC).isoformat()
        for n in ("program-0123abcd", "program-4d5e6f7a"):
            (d / f"{n}.md").write_text(f"session: {n}\nseen: {now}\nroot: /r\nrows: \nfiles: \n")
        msgs = seats.check_package(root)
        self.assertEqual(len(msgs), 1); self.assertTrue(msgs[0].startswith("warning: 2 live homes"), msgs)
    def test_mandates_table_against_the_template(self):
        _, functions = seats.rules(root=PKG)
        self.assertEqual(seats.check_mandates(TEMPLATE.read_text(), functions, "templates/mandates.md"), [])   # the template seeds a passing table
        bad = "| seat | function | domain |\n|---|---|---|\n| x | counsel | d |\n"
        self.assertEqual(len(seats.check_mandates(bad, functions)), 1); self.assertIn("columns", seats.check_mandates(bad, functions)[0])
        hdr = "| " + " | ".join(seats.MANDATE_COLUMNS) + " |\n|" + "---|" * len(seats.MANDATE_COLUMNS) + "\n"
        msgs = seats.check_mandates(hdr + "| x-1 | nobody | d | f | 1 | e | r |\n| y-1 | audit | d |\n", functions)
        self.assertEqual(len(msgs), 2); self.assertIn("'nobody'", msgs[0]); self.assertIn("3 cells", msgs[1])
    def test_check_package_over_a_fixture(self):
        root = fixture(["cab-2", "counsel-4d5e6f7a"]); self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        msgs = seats.check_package(root)
        self.assertEqual(len(msgs), 2); self.assertTrue(msgs[0].startswith("warning: 1 of 2")); self.assertTrue(msgs[1].startswith("warning: skip mandates: no preferences-corpus/MANDATES.md"))
        root2 = fixture(["counsel-4d5e6f7a"], TEMPLATE.read_text()); self.addCleanup(shutil.rmtree, root2, ignore_errors=True)
        self.assertEqual(seats.check_package(root2), [])
        self.assertIn("1 unit(s) in the form of 1 presence file(s)", seats.summary(root2))
    def test_live_repo_never_fails(self):
        root = dyadlib.repo_root()
        msgs = seats.check_package(root)
        self.assertTrue(all(m.startswith("warning:") for m in msgs), msgs)   # advisory by construction (Rule-16 Presence): the runner fails any other line
        d = seats.describe(root); self.assertEqual([f[0] for f in d["fields"]], list(seats.FIELDS))

class Domains(unittest.TestCase):
    """steward d-work #29: the `domain:` lines (a function's scope, organization.md §9) and their S5 warnings."""
    FNS = ["program", "counsel", "audit", "engineer"]
    def test_rules_file_gives_every_function_its_noun_and_warns_nothing(self):
        _, functions = seats.rules(root=PKG)
        self.assertEqual(seats.domains(root=PKG), {"program": "home", "counsel": "governance", "audit": "assurance", "engineer": "engineering",
                                           "distribute": "distribution", "operate": "operations", "communicate": "communications",
                                           "orchestrate": "orchestration"})
        self.assertEqual(seats.check_domains(seats.domain_lines(root=PKG), functions), [])
    def test_rules_still_returns_the_form_and_functions_alone(self):   # the core's seat_form reads a two-tuple
        self.assertEqual(len(seats.rules(root=PKG)), 2)
    def one(self, lines, topics=()):
        msgs = seats.check_domains(lines, self.FNS, list(topics))
        self.assertEqual(len(msgs), 1, msgs); self.assertTrue(msgs[0].startswith("warning:"), msgs)
        return msgs[0]
    def test_each_warning(self):
        ok = [("program", "home"), ("counsel", "governance"), ("audit", "assurance"), ("engineer", "engineering")]
        self.assertEqual(seats.check_domains(ok, self.FNS), [])
        self.assertIn("'audit' has no `domain:` line", self.one(ok[:2] + ok[3:]))
        self.assertIn("not one lower-case word", self.one(ok[:3] + [("engineer", "Engineering")]))
        self.assertIn("not one lower-case word", self.one(ok[:3] + [("engineer", "")]))
        self.assertIn("share the scope 'governance'", self.one(ok[:2] + [("audit", "governance")] + ok[3:]))
        msgs = seats.check_domains(ok[:3] + [("engineer", "home")], self.FNS)
        self.assertTrue(any("home's scope" in m for m in msgs) and any("share the scope 'home'" in m for m in msgs), msgs)
        self.assertIn("topic 'engineering'", self.one(ok, ["engineering", "tools"]))
        self.assertIn("second domain line", self.one(ok + [("audit", "oversight")]))
        self.assertIn("no `function:` line names", self.one(ok + [("ghost", "ghosts")]))
    def test_desk_topics_skip_a_recorded_homes_operator_handle(self):
        form, functions = seats.rules(root=PKG)
        root = recorded(fixture([]), _cos_alice="holder: x\n"); self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        got = seats.desk_topics(["program-alice-0123abcd", "program-jars-0123abcd", "engineer-tools-1a2b3c4d", "counsel-4d5e6f7a", "cab-2"], form, functions, root)
        self.assertEqual(got, ["jars", "tools"])
    def test_check_package_warns_on_a_desk_topic_equal_to_a_scope(self):
        root = fixture(["engineer-assurance-1a2b3c4d"], TEMPLATE.read_text()); self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        msgs = seats.check_package(root)
        self.assertEqual(len(msgs), 1, msgs); self.assertIn("topic 'assurance' equals the scope of audit", msgs[0])

class Types(unittest.TestCase):
    """steward d-work #46: a type's label and purpose, and the operator's own file, one list with the craft's."""
    OWN = ("# ours\nfunction: garden\ndomain: garden garden\npurpose: garden plans the beds\n"
           "domain: counsel rulebook\npurpose: counsel keeps our house rules\n")
    def root(self, own: str | None = None, names=("counsel-4d5e6f7a", "garden-1a2b3c4d")) -> Path:
        root = fixture(list(names), TEMPLATE.read_text()); self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        if own is not None:
            (root / "preferences-corpus" / seats.OWN).write_text(own)
        return root
    def test_every_shipped_type_has_a_label_and_a_purpose(self):
        _, functions = seats.rules(root=PKG)
        said, nouns = seats.purposes(root=PKG), seats.domains(root=PKG)
        self.assertEqual(set(said), set(functions)); self.assertTrue(all(said.values())); self.assertEqual(seats.check_types(functions, PKG), [])
        self.assertEqual([seats.label(f, nouns=nouns) for f in ("program", "counsel", "engineer")], ["Home", "Governance", "Engineering"])
        self.assertEqual(seats.label("communicate", "channels", nouns), "Communications · channels")
        self.assertEqual(seats.label("zed", nouns=nouns), "zed")                         # no label: the word
    def test_an_own_type_and_own_words(self):
        root = self.root(self.OWN)
        form, functions = seats.rules(root=root)
        self.assertEqual(functions, seats.rules(root=PKG)[1] + ["garden"]); self.assertEqual(names.seat_kind(names.parse_seat("garden-1a2b3c4d", form), functions), "secretary")
        nouns = seats.domains(root=root)
        self.assertEqual((seats.label("garden", nouns=nouns), seats.label("counsel", nouns=nouns), seats.label("audit", nouns=nouns)), ("Garden", "Rulebook", "Assurance"))
        self.assertEqual(seats.purposes(root=root)["counsel"], "keeps our house rules"); self.assertEqual(seats.purposes(root=root)["audit"], seats.purposes(root=PKG)["audit"])
        self.assertEqual(seats.check_package(root), [])
        self.assertTrue(any("'garden-1a2b3c4d'" in m or "garden-1a2b3c4d" in m for m in seats.check_package(self.root())))   # without the file: unknown, as before
    def test_types_own_makes_the_file_the_whole_list(self):
        """steward #50: with `types: own` a shipped type the file does not name is no type here, the home's word aside; without it the file adds."""
        root = self.root("types: own\nfunction: garden\ndomain: garden garden\npurpose: garden plans the beds\nfunction: counsel\n", ["counsel-4d5e6f7a", "garden-1a2b3c4d"])
        self.assertEqual(seats.rules(root=root)[1], ["program", "garden", "counsel"]); self.assertEqual(seats.check_package(root)[:1], [m for m in seats.check_package(root) if "MANDATES" in m][:1])
        self.assertEqual(set(seats.domains(root=root)), {"program", "garden", "counsel"}); self.assertEqual(seats.domains(root=root)["counsel"], "governance")   # a shipped type it names keeps its words
        self.assertEqual([m for m in seats.check_types(seats.rules(root=root)[1], root)], [])
        root2 = self.root("types: own\n", ["audit-4d5e6f7a"])
        self.assertEqual(seats.rules(root=root2)[1], ["program"]); self.assertTrue(any("audit-4d5e6f7a" in m for m in seats.check_package(root2)))
    def test_one_reader_of_a_charter(self):
        """steward #50: every reader of the mandates table takes its rows from `charters`, and a unit's row from `charter_of`."""
        head = "| " + " | ".join(seats.MANDATE_COLUMNS) + " |\n|" + "---|" * len(seats.MANDATE_COLUMNS) + "\n"
        root = fixture([], head + "| `garden-<hp>` | garden | d | f | 2 | e | r |\n| garden-beds-<hp> | garden | d | f | 1 | e | r |\n| program-0123abcd | program | d | f | 0 (none) | e | r |\n")
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        rows = seats.charters(root); self.assertEqual([r["seat"] for r in rows], ["garden-<hp>", "garden-beds-<hp>", "program-0123abcd"])
        of = lambda n: (seats.charter_of(n, rows) or {}).get("ceiling")
        self.assertEqual([of(n) for n in ("garden-1a2b3c4d", "garden-beds-1a2b3c4d", "garden-pond-1a2b3c4d", "program-4d5e6f7a")], ["2", "1", None, "0 (none)"])
        plans = dyadlib.load_guard("agent", "plans"); self.assertEqual([plans.charter_ceiling(n, root) for n in ("garden-beds-1a2b3c4d", "garden-pond-1a2b3c4d", "program-4d5e6f7a", None)], [1, 2, 0, None])
        self.assertEqual(seats.charters(fixture([])), [])
    def test_a_charter_row_of_an_own_type_passes(self):
        row = "| garden-<hp> | garden | d | f | 0 | e | r |\n"
        self.assertEqual(seats.check_mandates(TEMPLATE.read_text() + row, seats.rules(root=self.root(self.OWN))[1]), [])
        self.assertEqual(len(seats.check_mandates(TEMPLATE.read_text() + row, seats.rules(root=PKG)[1])), 1)
    def test_each_bad_line_warns(self):
        for own, says in (("function: garden\ndomain: garden garden\n", "'garden' has no `purpose:`"), ("purpose: ghost haunts\n", "purpose line for 'ghost'"),
                          ("function: my-garden\n", "'my-garden' is not one lower-case word"), ("form: ^x$\n", "line `form: ^x$`"), ("colour: red\n", "line `colour: red`"), ("types: mine\n", "line `types: mine`"),
                          ("duty: ghost haunt\n", "duty line for 'ghost'"), ("read: audit dyad/nowhere.md\n", "no file 'dyad/nowhere.md'")):
            msgs = seats.check_package(self.root(own, ["counsel-4d5e6f7a"]))
            self.assertEqual(len(msgs), 1, msgs); self.assertTrue(msgs[0].startswith("warning:")); self.assertIn(says, msgs[0])
    def test_kit_lines_add_and_an_absent_craft_is_no_warning(self):
        root = self.root("duty: audit count the jars\nread: audit crafts/no-such-craft/rules/x.md\n", ["audit-4d5e6f7a"])
        self.assertEqual(seats.check_package(root), [])
        craft, both = (seats.kit_lines("duty", "audit", root=r) for r in (PKG, root)); self.assertEqual(both, craft + ["count the jars"])
        self.assertEqual(set(seats.kit_lines("duty", "audit", False, root=root)), set(both) - set(seats.kit_lines("duty", "zed", root=root)))
    def test_every_shipped_type_has_a_charter_to_propose_with_its_page(self):
        rows = {r["function"]: r for r in seats.template_rows(TEMPLATE)}
        self.assertEqual(set(rows), set(seats.rules(root=PKG)[1])); self.assertTrue(all("one private page of its own" in r["fence"] for r in rows.values()))
    def test_the_own_files_name_passes_the_naming_guard(self):
        """steward d-work #48: `UNIT_TYPES.txt` was no name of the closed uppercase list, so a system that added it failed its push."""
        py = PKG.parent / "crafts" / "syseng" / "guards" / "naming.py"
        if not py.is_file():
            self.skipTest("the syseng craft is not installed")
        naming = dyadlib.load_guard_file(py)
        upper = naming.load_rules()["upper"]
        check = lambda name: naming.check_case([f"preferences-corpus/{name}"], upper, set())
        self.assertEqual(check(seats.OWN), []); self.assertEqual(len(check(seats.OWN.upper())), 1)
    def test_the_form_is_the_crafts_alone(self):
        self.assertEqual(seats.rules(root=self.root("form: ^x$\nfunction: my-garden\n"))[0], seats.rules(root=PKG)[0])
    def test_the_core_reads_both_lists(self):
        from unittest import mock
        root = self.root(self.OWN)
        sessions = seats.presence()
        with mock.patch.object(dyadlib, "repo_root", lambda start=None: root):
            self.assertIn("garden", seats.rules()[1]); self.assertEqual(seats.domains()["garden"], "garden")
            self.assertEqual(sessions.title_scope(sessions.parse_seat("garden-1a2b3c4d"), seats.domains()), ("garden", "secretary"))

if __name__ == "__main__":
    unittest.main()
