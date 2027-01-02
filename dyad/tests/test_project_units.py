"""Units view tests (dyad/scripts/project_units.py; steward d-work #42): an invented system of beekeepers
renders one node per holder, each with the status its records give, its charter, rows, mail and three routes; late mail
in a box no current unit reads is named; a charter nobody holds and a unit with no charter row are both said; record
text is escaped; two renders are equal bytes; the page links units and rows both ways; `dmc:unit-status` names the same
statuses; a live run over this instance."""
import datetime, json, os, re, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG / "scripts"))
import dyadlib
import project_operation as page
import project_units as pu

NOW = datetime.datetime(2026, 2, 3, 12, tzinfo=datetime.timezone.utc)
ago = lambda hours: (NOW - datetime.timedelta(hours=hours)).isoformat()
HOME, ENG, OPS, AUD, LAW, SHIP, ORCH = ("program-0000000a", "engineer-0000000b", "operate-0000000c", "audit-0000000d",
                                        "counsel-0000000e", "distribute-0000000f", "orchestrate-00000010")
HIVES, HIVES_WAS, TABLED, GONE = "engineer-hives-00000011", "operate-hives-00000011", "communicate-00000012", "audit-00000013"
PRESENCE = {HOME: (1, "cloud linux x", "1"), ENG: (1, "cloud linux x", "2 8 9"), OPS: (9, "terminal linux x", "3"), AUD: (1, "", "4 5 7"),
            LAW: (48, "cloud linux x", ""), SHIP: (9, "cloud linux x", ""), ORCH: (1, "cloud linux x", ""),
            HIVES: (2, "cloud linux x", ""), HIVES_WAS: (30, "cloud linux x", ""), GONE: (480, "cloud linux x", ""), "desk-one": (1, "", "")}
ROWS = {1: ("open", "Name the <b>queen</b>", f"owner: {HOME}\nwaiting-on: operator"),
        2: ("planned", "Build a hive stand", f"owner: {ENG} [s1]; {HOME}\nwaiting-on: unit {ENG}"),
        3: ("open", "Oil the smoker", f"owner: {OPS}\nwaiting-on: unit {OPS}"),
        4: ("open", "Count the frames", f"owner: {AUD}\nwaiting-on: external the supplier"),
        5: ("open", "Check the stand", f"owner: {AUD}\nwaiting-on: unit {ENG}"),
        6: ("done", "Buy a veil", f"owner: {LAW}\nwaiting-on: unit {LAW}"), 7: ("blocked", "Weigh the honey", ""),
        8: ("open", "Paint the lid", ""), 9: ("open", "Cut the mesh", "waiting-on: external the weather"), 10: ("backlog", "Plant clover", "")}
MAIL = [(AUD, 6, "report", False), (AUD, 2, "relay", False), (SHIP, 7, "relay", False), (ORCH, 50, "report", False), (LAW, 90, "notice", False),
        (HIVES_WAS, 40, "report", True), (GONE, 300, "report", False), (GONE, 200, "relay", False), ("nobody", 200, "report", True)]
CHARTERS = [("program-<hp>", "the yard"), (ENG, "stands & <i>lids</i>"), ("operate-<hp>", "tools"), ("audit-<hp>", "counts"), ("counsel-<hp>", "the yard's rules"),
            ("distribute-<hp>", "jars"), ("orchestrate-<hp>", "the season"), ("communicate-<hp>", "labels"), ("communicate-fair-<hp>", "the summer fair")]


def fixture(tc, desk: str | None = None) -> Path:
    """The invented system as a committed repository; `desk`: the unit its member entry names on a channels checkout."""
    tmp = tempfile.TemporaryDirectory(prefix="dyad-units-"); tc.addCleanup(tmp.cleanup)
    root = Path(tmp.name) / "bee-yard"
    work = root / "agent-corpus" / "d-work"

    def write(p: Path, text: str):
        p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text)
    for n, (h, host, rows) in PRESENCE.items():
        write(work / "sessions" / f"{n}.md", f"session: {n}\nseen: {ago(h)}\nroot: /x\nrows: {rows}\nfiles: \n" + (f"host: {host}\n" if host else ""))
    for i, (state, title, entry) in ROWS.items():
        write(work / "rows" / f"{i}.md", f"id: {i}\ntitle: {title}\nopened: 2026-02-01\nstate: {state}\ndisposed: \nrefs: \n")
        if entry:
            write(work / "board" / f"{i}.md", f"holder: {HOME}\n{entry}\nsince: {ago(3)}\n")
    write(work / "board" / "_cos.md", f"holder: {HOME}\nseats: {ENG} [s1]; {TABLED}\n")
    for k, (to, h, kind, read) in enumerate(MAIL):
        write(work / "inbox" / to / f"m{k}.md", f"from: {HOME}\nto: {to}\nrow: 2\nkind: {kind}\nsent: {ago(h)}\nbody: hello\n")
        if read:
            write(work / "inbox" / to / f"m{k}.read", f"read: {ago(h - 1)}\nreader: {to}\n")
    write(root / "preferences-corpus" / "PREFERENCES.md", "| key | value | allowed | read by |\n|---|---|---|---|\n| paired-units | counsel | x | x |\n")
    cols = pu.seats().MANDATE_COLUMNS
    write(root / "preferences-corpus" / "MANDATES.md", "| " + " | ".join(cols) + " |\n" + "|---" * len(cols) + "|\n"
          + "".join(f"| {s} | {s.split('-')[0]} | {d} | the shed | 2 | a new hive | x |\n" for s, d in CHARTERS))
    if desk is not None:
        write(root / "agent-corpus" / "channels.local.txt", f"clone: {root.parent / 'channels'}\nsystem: bees\n")
        write(root.parent / "channels" / "registry" / "members" / "bees.md", f"system: bees\nunits: {desk}\n")
    env = {**dyadlib.git_env(), "GIT_COMMITTER_DATE": NOW.isoformat(), "GIT_AUTHOR_DATE": NOW.isoformat()}
    for a in (["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@example.org", "commit", "-qm", "x"]):
        subprocess.run(["git", *a], cwd=root, check=True, capture_output=True, env=env)
    return root


class UnitsTests(unittest.TestCase):
    def setUp(self):
        for k in ("DYAD_INSTANCE", "DYAD_SESSION"):
            p = mock.patch.dict(os.environ); p.start(); self.addCleanup(p.stop); os.environ.pop(k, None)
        self.root = fixture(self)

    def units(self, root=None) -> dict[str, pu.Unit]:
        return {u.name: u for u in pu.collect(root or self.root, NOW)[0]}

    def node(self, name: str, root=None) -> str:
        text = pu.view(root or self.root, NOW)
        start = text.rindex("<details", 0, text.index(f'id="unit-{name}"'))
        depth = 0
        for m in re.finditer(r"<details|</details>", text[start:]):         # the unit's own drawer, those inside it included
            depth += 1 if m[0] == "<details" else -1
            if not depth:
                return text[start:start + m.end()]
        self.fail(f"{name}: an unclosed drawer")

    def test_status_table(self):
        for own, late, quiet, want in ((["me", "operator"], 0, True, "silent"), (["me"], 3, False, "working"), ([], 0, True, "idle"), ([], 0, False, "idle"),
                                       ([], 1, True, "silent"), ([], 1, False, "working"), (["operator"], 0, True, "starved"),
                                       (["operator"], 1, True, "silent"), (["operator"], 1, False, "starved")):
            self.assertEqual(pu.status(own, late, quiet), want, (own, late, quiet))

    def test_each_unit_reads_its_status_from_the_records(self):
        self.assertEqual({n: u.status for n, u in self.units().items()},
                         {HOME: "starved", ENG: "working", OPS: "silent", AUD: "starved", LAW: "idle", SHIP: "silent", ORCH: "working",
                          HIVES: "idle", TABLED: "idle"})
        self.assertIn("mail to read", self.node(ORCH)); self.assertIn("no presence file", self.node(TABLED))
        starved = self.node(AUD)
        self.assertIn("every row waits on someone else · 3 on others · 1 late message(s)</em>", starved)
        self.assertIn("2 unread, 1 of them late relays or reports; the oldest has waited 6h. Never read", starved)
        self.assertIn("Last read 1d15h ago", self.node(HIVES))                  # mail read under its earlier name

    def test_the_window_the_page_states_is_the_store_s(self):
        self.assertEqual(pu.seats().presence().STALE_AFTER, datetime.timedelta(hours=6))

    def test_rows_of_a_unit(self):
        us = self.units()
        self.assertEqual(us[ENG].rows, [(2, "me"), (8, "me"), (9, "external the weather")])   # owned; claimed; entry with no owner
        self.assertEqual(us[AUD].rows, [(4, "external the supplier"), (5, "unit " + ENG), (7, "another row")])
        self.assertEqual(us[HOME].rows, [(1, "operator"), (2, "unit " + ENG)]); self.assertEqual(us[LAW].rows, [])

    def test_one_node_per_holder_under_its_newest_name(self):
        us = self.units()
        self.assertEqual(us[HIVES].names, [HIVES, HIVES_WAS]); self.assertNotIn(HIVES_WAS, us)
        node = self.node(HIVES_WAS)
        self.assertIn(f'id="unit-{HIVES}"', node); self.assertIn(f"<dd>{HIVES_WAS}</dd>", node)

    def test_shown_and_earlier_holders(self):
        _, _, past, odd = pu.collect(self.root, NOW)
        self.assertEqual((past, odd), (1, 1)); self.assertNotIn(GONE, self.units())

    def test_home_paired_and_solo(self):
        us = self.units()
        self.assertEqual({n for n, u in us.items() if u.home}, {HOME}); self.assertEqual({n for n, u in us.items() if u.paired}, {HOME, LAW})
        text = pu.view(self.root, NOW)
        for n, mine, route in ((HOME, True, "its own chat"), (LAW, True, "its own chat"), (OPS, False, "through the home")):
            self.assertEqual(us[n].paired, mine); line = self.node(n); self.assertIn(f"</small> · {route} · ", line[:line.index("</summary>")]); self.assertIn(f"<dt>you reach it</dt><dd>{route}</dd>", self.node(n))
        self.assertLess(text.index(f'id="unit-{HOME}"'), text.index(f'id="unit-{LAW}"'))             # the home first, whatever its status

    def sub_tabs(self, root=None, **k) -> list[tuple[str, str, list[str]]]:
        """(key, the button's words, the unit ids in its panel) of each sub-tab."""
        text = pu.view(root or self.root, NOW, **k)
        buttons = re.findall(r'<button type="button" role="tab" id="tab-units-([^"]+)" aria-controls="units-([^"]+)">(.*?)</button>', text)
        panels = re.split(r'<div class="part" id="units-', text)[1:]
        self.assertEqual([p[:p.index('"')] for p in panels], [k for k, _, _ in buttons])
        return [(k, re.sub(r"<[^>]+>", "", b), re.findall(r'<i id="unit-([^"]+)">', p)) for (k, at, b), p in zip(buttons, panels) if k == at]

    def presence(self, name: str, hours: int = 1):
        (self.root / f"agent-corpus/d-work/sessions/{name}.md").write_text(f"session: {name}\nseen: {ago(hours)}\nroot: /x\nrows: \nfiles: \n")

    def test_home_areas_and_units(self):
        got = {k: (b, ids) for k, b, ids in self.sub_tabs()}
        self.assertEqual({k: b for k, (b, _) in got.items()}, {"home": "◐ Home", "areas": "Areas 7", "units": "Units 1"})
        self.assertEqual(got["home"][1], [HOME]); self.assertEqual(got["areas"][1], [AUD, TABLED, SHIP, ENG, LAW, OPS, ORCH]); self.assertEqual(got["units"][1], [HIVES, HIVES_WAS])   # one drawer each, a unit in both its names
        text = pu.view(self.root, NOW); tree = text[text.index("<b>Areas</b>"):text.index('id="units-areas"')]
        self.assertEqual(re.findall(r'href="#unit-([^"]+)"', tree), [AUD, TABLED, SHIP, ENG, HIVES, LAW, OPS, ORCH])                                                  # the home's tree links every area and the unit under one
        self.assertEqual(text.count(" open><summary><b><i id="), 0)

    def each_once(self, units) -> list[tuple[str | None, list[str]]]:
        got = pu.programs(units)
        self.assertEqual(sorted(u.name for h, kids in got for u in [h, *kids] if u), sorted(u.name for u in units))
        return [(h and h.name, [u.name for u in kids]) for h, kids in got]

    def test_every_unit_is_in_exactly_one_part(self):
        def unit(name, home=False):
            f, *topic, _ = name.split("-")
            return pu.Unit(name, [name], f, "-".join(topic), label=f, home=home)
        home, sec, two = unit("program-0000000a", True), unit("engineer-0000000b"), unit("engineer-0000000c")
        desk, own, orphan = unit("engineer-gate-0000000d"), unit("program-book-0000000e"), unit("audit-jars-0000000f")
        for units, want in (([desk, sec, home, own], [(home.name, [own.name]), (sec.name, [desk.name])]),
                            ([orphan, home], [(home.name, [orphan.name])]),                                            # no area of its function: the home's
                            ([two, desk, sec], [(sec.name, [desk.name]), (two.name, [])]),                            # two areas: the first by name
                            ([desk, sec, orphan, own], [(sec.name, [desk.name]), (None, [orphan.name, own.name])]),    # no home
                            ([desk], [(None, [desk.name])]), ([], [])):
            self.assertEqual(self.each_once(units), want)
        alice = unit("program-alice-00000010", True)                                                                  # a home whose name carries its operator
        self.assertEqual(self.each_once([own, alice]), [(alice.name, [own.name])])
        everyone = list(self.units().values()); self.each_once(everyone); self.each_once([u for u in everyone if not u.home])

    def test_two_areas_a_lone_function_and_no_home(self):
        self.presence("engineer-00000020"); self.presence("garden-bed-00000021")
        text = pu.view(self.root, NOW); tree = text[text.index("<b>Areas</b>"):text.index('id="units-areas"')]
        self.assertIn(f">Engineering {ENG[-8:]}</a>", tree); self.assertIn(">Engineering 00000020</a>", tree)                       # two of one label are told apart
        self.assertIn('href="#unit-garden-bed-00000021"', tree[tree.index("Units under the home"):])
        only = frozenset({"garden-bed-00000021", HIVES, LAW})                                                         # a page with no home and two functions without an area
        self.assertEqual(self.sub_tabs(only=only), []); text = pu.view(self.root, NOW, only)
        self.assertEqual(re.findall(r'<i id="unit-([^"]+)">', text), [LAW, HIVES, HIVES_WAS, "garden-bed-00000021"])

    def test_program_and_a_word_is_a_unit_of_the_homes_until_its_board_stands(self):   # steward d-work #50
        d = self.root / "agent-corpus" / "d-work"; n = "program-jars-0a0a0a0a"
        (d / "sessions" / f"{n}.md").write_text(f"session: {n}\nseen: {ago(1)}\nroot: /x\nrows: \nfiles: \n")
        cut = {h.name: [u.name for u in kids] for h, kids in pu.programs(list(self.units().values())) if h}
        self.assertIn(n, cut[HOME]); self.assertNotIn(n, cut); self.assertFalse(self.units()[n].home or self.units()[n].purpose)
        (d / "board" / "_cos-jars.md").write_text(f"holder: {n}\n")
        self.assertIn(n, {h.name for h, _ in pu.programs(list(self.units().values())) if h}); self.assertTrue(self.units()[n].home)

    def test_one_part_shows_no_sub_tabs(self):
        for only in (frozenset({ENG, HIVES}), frozenset({HIVES}), frozenset({LAW})):
            text = pu.view(self.root, NOW, only)
            self.assertNotIn("role=\"tab\"", text); self.assertNotIn('class="part', text); self.assertEqual(text.count("<details"), text.count("</details>"))
        self.assertIn('id="unit-' + LAW, text); self.assertIn("No unit yet.", text)

    def test_direct_message_route_by_host(self):
        for n, fact in ((ENG, "possible: a cloud session"), (OPS, "not possible: a terminal session"), (AUD, page.MISSING)):
            self.assertIn(f"<dt>direct message</dt><dd>{fact}", self.node(n))

    def test_channels_route(self):
        self.assertIsNone(pu.channel_desks(self.root)); self.assertIn(f"<dt>channels</dt><dd>{page.MISSING}", self.node(ENG))
        root = fixture(self, desk=HIVES)
        self.assertEqual(pu.channel_desks(root), [HIVES])
        self.assertIn("it speaks for this system on the channels", self.node(HIVES, root))
        self.assertIn(f'through <a class="x" href="#unit-{HIVES}">', self.node(ENG, root))
        self.assertIn("no unit of this system posts there", self.node(ENG, fixture(self, desk="")))

    def test_boxes_nobody_reads(self):
        self.assertEqual(pu.stranded(self.root, NOW, list(self.units().values())), [(GONE, 2, ago(200))])

    def test_charters(self):
        _, free, _, _ = pu.collect(self.root, NOW)
        self.assertEqual([c["seat"] for c in free], ["communicate-fair-<hp>"])
        self.assertIn("no charter row", self.node(HIVES)); self.assertIn("<dt>domain</dt><dd>tools</dd>", self.node(OPS))

    def test_a_plain_label_and_purpose_before_the_name(self):
        said = pu.seats().purposes(root=PKG)
        line = lambda n: re.search(r'</span> ([^<]*)</b> <em>(.*?)</em></summary>', self.node(n)).groups()
        self.assertEqual(line(ENG)[0], "Engineering"); self.assertTrue(line(ENG)[1].startswith(f"{said['engineer']} <small>engineer</small> · "), line(ENG))
        self.assertEqual(line(HOME)[0], "Home"); self.assertTrue(line(HOME)[1].startswith(f"{said['program']} <small>program</small> · its own chat · "))
        self.assertEqual(line(HIVES)[0], "Engineering · hives"); self.assertTrue(line(HIVES)[1].startswith("<small>engineer-hives</small> · through the home · "))   # a desk: its topic, no purpose
        (self.root / "preferences-corpus" / "unit_types.txt").write_text("domain: engineer joinery\npurpose: engineer makes & mends <hives>\n")
        self.assertEqual(line(ENG)[0], "Joinery"); self.assertIn("makes &amp; mends &lt;hives&gt; <small>", line(ENG)[1])
        self.assertIn(f"<dt>unit name</dt><dd>{ENG}</dd>", self.node(ENG))

    def test_the_view_cut_to_one_unit(self):
        mods = [pu, page]
        with mock.patch.object(page, "view_modules", lambda pkg=None: mods):
            scope, suffix, only = page.unit_names(self.root, ENG)
            text, _, failed = page.build(self.root, scope=scope, only=only)
            self.assertEqual(text, page.build(self.root, scope=scope, only=only)[0])
        self.assertEqual((failed, suffix, only), ([], "engineer", {ENG, HIVES}))
        self.assertEqual({n for n in re.findall(r'id="unit-([^"]+)"', text)}, {ENG, HIVES, HIVES_WAS})                    # it and the unit under it, every name of each
        self.assertEqual(sorted(re.findall(r' id="row-(\d+)"', text)), ["2", "8", "9"]); self.assertNotIn("the yard", text)
        self.assertRegex(text, rf'<details class="d unit s-working" open><summary><b><i id="unit-{ENG}">')               # its own drawer opens
        self.assertRegex(text, rf'<details class="d unit s-idle"><summary><b><i id="unit-{HIVES}">')
        self.assertLess(text.index(f'id="unit-{ENG}"'), text.index(f'id="unit-{HIVES}"'))                                 # itself first, then the units under it
        ids = re.findall(r' id="([^"]+)"', text); self.assertTrue(set(re.findall(r'href="#([^"]+)"', text)) <= set(ids))

    def test_no_table_no_charter(self):
        (self.root / "preferences-corpus" / "MANDATES.md").unlink()
        self.assertEqual(pu.collect(self.root, NOW)[1], []); self.assertIn("no charter row", self.node(OPS))

    def test_an_entry_later_than_the_commit_is_no_negative_age(self):
        self.assertEqual(pu.since(ago(-2), NOW), "0h"); self.assertEqual(pu.since(ago(2), NOW), "2h")

    def test_page_escapes_links_and_repeats(self):
        mods = [pu, page]
        with mock.patch.object(page, "view_modules", lambda pkg=None: mods):
            text, _, failed = page.build(self.root)
            self.assertEqual(text, page.build(self.root)[0])
        self.assertEqual(failed, [])
        self.assertIn("stands &amp; &lt;i&gt;lids&lt;/i&gt;", text); self.assertNotIn("<b>queen", text)
        ids = re.findall(r' id="([^"]+)"', text)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(set(re.findall(r'href="#([^"]+)"', text)) <= set(ids))
        units, rows = text[text.index('id="view-units"'):text.index('id="view-rows"')], text[text.index('id="view-rows"'):]
        self.assertIn(f'href="#unit-{ENG}"', rows); self.assertIn('id="row-2"', rows); self.assertNotIn('id="row-', units)

    def test_open_work_is_drawers_by_whose_move(self):
        us, text = self.units(), self.node(HOME)
        rows, entries = page.rows_data(self.root)
        inner, counts = pu.work(us[HOME], rows, entries, False, NOW)
        self.assertEqual(counts, "1 on you · 1 on others"); self.assertIn(counts, text[:text.index("</summary>")])   # read closed
        self.assertIn(inner, text); self.assertLess(inner.index("<b>On you</b>"), inner.index("<b>On others</b>")); self.assertNotIn("Its own move", inner)
        self.assertIn('<details class="d" open><summary><b>On you</b>', inner)                       # two taps to a row that waits on you
        self.assertIn('<details class="d" open><summary><b>Open work</b>', text)
        self.assertNotIn("open", re.match(r"<details[^>]*>", text)[0]); self.assertNotIn("open", re.match(r"<details[^>]*>", self.node(HIVES))[0])
        self.assertIn("No open work in the ledger.", self.node(LAW))

    def join(self, **projects: str):
        for k, v in projects.items():
            p = self.root / f"agent-corpus/d-work/rows/{k[1:]}.md"; p.write_text(p.read_text() + f"project: {v}\n")

    def test_open_work_by_project_then_by_whose_move(self):
        rows = self.root / "agent-corpus/d-work/rows"
        for i, t in ((11, "The spring yard"), (12, "The honey room")):
            (rows / f"{i}.md").write_text(f"id: {i}\ntitle: {t}\nopened: 2026-02-01\nstate: planned\ndisposed: \nrefs: \n")
            (self.root / f"agent-corpus/d-work/board/{i}.md").write_text(f"holder: {HOME}\nowner: {HOME}\nwaiting-on: unit {HOME}\n")
        before = {n: u.status for n, u in self.units().items() if n != HOME}
        self.join(r1="12", r2="11", r8="11", r4="12")
        us = self.units()
        self.assertEqual({n: u.status for n, u in us.items() if n != HOME}, before)
        self.assertEqual((us[HOME].rows, us[HOME].projects, us[HOME].status), ([(1, "operator"), (2, "unit " + ENG)], [(11, "me"), (12, "me")], "starved"))
        home, eng = self.node(HOME), self.node(ENG)
        heads = lambda t: re.findall(r'<details class="d"( open)?><summary><b>(#1[12]|Ungrouped)</b> <em>(.*?)</em>', t)
        self.assertEqual(heads(home), [(" open", "#12", "The honey room · 1 on you"), ("", "#11", "The spring yard · 1 on others")])
        self.assertEqual(heads(eng), [("", "#11", "The spring yard · 2 its own move"), ("", "Ungrouped", "1 on others")])
        self.assertIn("The project itself", eng); self.assertNotIn(' id="row-', eng)                             # held by another unit, shown, no second target
        self.assertIn('<details class="d" open><summary><b>On you</b>', home); self.assertIn("1 on you · 1 on others", home[:home.index("</summary>")])
        with mock.patch.object(page, "view_modules", lambda pkg=None: [pu, page]):
            text, _, failed = page.build(self.root)
        ids = re.findall(r' id="([^"]+)"', text)
        self.assertEqual((failed, len(ids)), ([], len(set(ids)))); self.assertTrue(set(re.findall(r'href="#([^"]+)"', text)) <= set(ids))

    def test_a_unit_whose_only_row_is_a_project(self):
        self.join(r4="3")                                                                                        # 3 is all the operate unit holds
        u = self.units()[OPS]
        self.assertEqual((u.rows, u.projects, u.status), ([], [(3, "me")], "idle")); self.assertIn("1 project(s), no open row", self.node(OPS))

    def test_a_question_on_a_project_itself_reads_closed(self):
        self.join(r8="1")
        text = self.node(HOME)
        self.assertIn("1 project(s) themselves on you · 1 on others", text[:text.index("</summary>")]); self.assertIn("the project itself on you", text)

    def test_no_project_no_level(self):
        self.assertNotIn("Ungrouped", pu.view(self.root, NOW))

    def test_the_page_discovers_this_view(self):
        self.assertIn("units", [m.VIEW[0] for m in page.view_modules()])

    def test_record_names_the_same_statuses(self):
        rec = json.loads((PKG / "dmc" / "unit-status.jsonld").read_text())
        self.assertEqual(sorted(t["termCode"] for t in rec["hasDefinedTerm"]), sorted(pu.STATUSES))
        self.assertEqual([t["name"] for t in rec["hasDefinedTerm"]], [t["termCode"] for t in rec["hasDefinedTerm"]])
        self.assertEqual(rec["dyad:judgedBy"], {"dyad:kind": "mechanical", "dyad:implementation": "scripts/project_units.py"})

    def test_live_run(self):
        root = dyadlib.repo_root()
        text = pu.view(root, page.as_of(root))
        self.assertTrue(text.startswith(pu.STYLE)); self.assertIn("What the statuses mean", text)

    def test_the_tree_comes_first(self):
        text = pu.view(self.root, NOW).removeprefix(pu.STYLE)
        self.assertTrue(text.startswith('<div><div class="parts" role="tablist"><button'), text[:90])
        for other in ("to look at", "reaching each other", GONE, "earlier holder"):                    # the Notice view's
            self.assertNotIn(other, text)


if __name__ == "__main__":
    unittest.main()
