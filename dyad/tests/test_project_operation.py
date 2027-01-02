"""Operation Dashboard tests (dyad/scripts/project_operation.py; steward d-work #42): an invented system renders Rows in
its lanes; a craft's view is discovered by its `VIEW` line, ordered by rank and linked to; a link to nothing becomes
text; a view that raises is a named tab and exit 1; `now` is the newest commit's time, so two renders are equal bytes;
record text is escaped; a live run over this instance. Another system's page (steward d-work #47): the addresses read
and refused, a copy from a local repository that runs nothing of it and is deleted, the header, and what is refused. A page
cut to one unit (steward d-work #46), of this system or of another, holds its rows and its desks' alone; the home's is the
whole page. Sub-tabs (#48): one button and one panel per part, tied by id, and none for a view of one part."""
import contextlib, datetime, io, os, signal, re, subprocess, sys, tempfile, unittest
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


def join(root: Path, **projects: str):
    """Add a `project` line to rows of the fixture: r2="1" puts row 2 in project 1."""
    for k, v in projects.items():
        p = root / f"agent-corpus/d-work/rows/{k[1:]}.md"; p.write_text(p.read_text() + f"project: {v}\n")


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

    def test_rows_by_project_then_by_what_they_wait_on(self):
        rows = self.root / "agent-corpus/d-work/rows"
        for i, t in ((7, "The <i>garden</i>"), (8, "The house")):
            (rows / f"{i}.md").write_text(f"id: {i}\ntitle: {t}\nopened: 2026-02-01\nstate: planned\ndisposed: \nrefs: \n")
        join(self.root, r2="7", r5="7", r1="8", r6="8")
        text, _, failed = self.page()
        self.assertEqual(failed, [])
        tops = re.findall(r'<details class="d top"( open)?><summary><b>(.*?)</b> <em>(.*?)</em></summary>', text)
        self.assertEqual(tops, [(" open", "#8", "The house · 1 on you"), ("", "#7", "The &lt;i&gt;garden&lt;/i&gt; · 1 on a unit · 1 in backlog"),
                                ("", "Ungrouped", "1 on something else · 1 with no wait recorded")])
        ids = re.findall(r' id="row-(\d+)"', text)
        self.assertEqual(sorted(ids), ["1", "2", "3", "4", "5", "7", "8"])                                   # once each, a project's own row included
        garden = text[text.index("<b>#7</b>"):text.index("<b>Ungrouped</b>")]
        self.assertLess(garden.index("The project itself"), garden.index("Waiting on a unit")); self.assertLess(garden.index("Waiting on a unit"), garden.index("Backlog"))
        self.assertIn('<dt>project</dt><dd><a class="x" href="#row-7">#7</a></dd>', garden); self.assertIn("7 rows not finished; 1 finished.", text)

    def test_a_question_on_the_project_itself_is_never_hidden(self):
        join(self.root, r3="1")                                                                              # row 1 waits on the operator
        text, _, _ = self.page()
        self.assertIn(" open><summary><b>#1</b> <em>Paint the &lt;b&gt;shed&lt;/b&gt; · the project itself on you · 1 on something else</em>", text)

    def test_no_project_no_level(self):
        text, _, _ = self.page()
        self.assertNotIn("Ungrouped", text); self.assertNotIn("<dt>project</dt>", text); self.assertIn('<details class="d top" open><summary><b>Waiting on you', text)
        join(self.root, r3="6")                                                                              # a finished project still heads its rows
        self.assertIn('id="row-6"', self.page()[0])

    def test_record_text_is_escaped_and_no_url_survives(self):
        text, _, _ = self.page()
        self.assertIn("&lt;b&gt;shed", text); self.assertNotIn("https://example.org", text)
        for load in ("src=", "<link", "url(", 'href="http', "@import"):
            self.assertNotIn(load, text)

    def test_sub_tabs_tie_each_button_to_its_part(self):
        got = [("home", "Home <small>1</small>", "<p>a</p>"), ("b&1", "B", po.drawer("x", "", "y", id="unit-b"))]
        text = po.parts("units", got)
        tabs = re.findall(r'<button type="button" role="tab" id="([^"]+)" aria-controls="([^"]+)">(.*?)</button>', text)
        self.assertEqual(tabs, [("tab-units-home", "units-home", "Home <small>1</small>"), ("tab-units-b&amp;1", "units-b&amp;1", "B")])
        self.assertEqual(re.findall(r'<div class="part" id="([^"]+)" role="tabpanel" aria-labelledby="([^"]+)">', text), [(p, t) for t, p, _ in tabs])
        self.assertEqual(text.count("<div"), text.count("</div>")); self.assertNotIn("hidden", text)                      # with no script, every part reads
        self.assertLess(text.index('id="units-b&amp;1"'), text.index('id="unit-b"'))
        page, _, failed = self.page(View("units", 10, text))
        self.assertEqual(failed, []); self.assertIn("part(t.closest('.part'))", page); self.assertIn(".parts button[aria-selected=true]", page)

    def test_one_part_has_no_sub_tabs(self):
        self.assertEqual(po.parts("units", [("home", "Home", "<p>a</p>")]), "<p>a</p>"); self.assertEqual(po.parts("units", []), "")

    def test_who_is_under_whom(self):
        for unit, head, want in ((("engineer", "gate"), ("engineer", None), True), (("engineer", "gate"), ("engineer", ""), True), (("engineer", None), ("engineer", None), False),
                                 (("operate", "gate"), ("engineer", None), False), (("engineer", "gate"), ("engineer", "roof"), False)):
            self.assertEqual(po.is_desk_of(unit, head), want, (unit, head))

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

    def presence(self, **rows: str):
        d = self.root / "agent-corpus/d-work/sessions"; d.mkdir(exist_ok=True)
        for n, claims in rows.items():
            n = n.replace("_", "-"); (d / f"{n}.md").write_text(f"session: {n}\nseen: {WHEN}\nroot: /x\nrows: {claims}\nfiles: \n")

    def cut(self, unit, *extra):
        scope, suffix, only = po.unit_names(self.root, unit)
        with mock.patch.object(po, "view_modules", lambda pkg=None: [po, *extra]):
            return po.build(self.root, scope=scope, only=only), suffix

    def test_a_page_cut_to_one_unit_holds_its_rows_and_its_desks(self):
        self.presence(engineer_gate_0000000d="4", engineer_0000000e="", operate_0000000b="", program_0000000c="")
        (text, lines, failed), suffix = self.cut("engineer-0000000a", View("notice", 90, "everything"))
        self.assertEqual((failed, suffix), ([], "engineer"))
        self.assertEqual(sorted(re.findall(r' id="row-(\d+)"', text)), ["1", "2", "4"])        # two it owns, one its desk claims
        self.assertIn("3 rows in flight in this unit's program.", text); self.assertNotIn("Order nails", text)
        self.assertNotIn("everything", text); self.assertIn("skip [project] operation view notice: it cannot be cut to one unit", lines)
        self.assertRegex(text, r'<p class="asof">[^<]*/\w+ · records as of')                   # the page names the system and the scope
        desk, suffix = self.cut("engineer-gate-0000000d")
        self.assertEqual((re.findall(r' id="row-(\d+)"', desk[0]), suffix), (["4"], "engineer-gate"))

    def test_which_names_a_unit_page_is_cut_to(self):
        self.presence(engineer_gate_0000000d="", engineer_0000000e="", operate_0000000a="", program_0000000c="")
        names = lambda u: po.unit_names(self.root, u)[2]
        self.assertEqual(names("engineer-0000000a"), {"engineer-0000000a", "operate-0000000a", "engineer-gate-0000000d"})    # its holder's other name; never another holder
        self.assertEqual(names("engineer"), {"engineer-0000000a", "engineer-0000000e", "engineer-gate-0000000d"})
        for home in ("program", "program-0000000c"):
            self.assertEqual(po.unit_names(self.root, home), ("home", "", None))
        self.presence(program_jars_0000000f="")                                                            # steward #50: a unit the home tracks has a page of its own
        self.assertEqual(po.unit_names(self.root, "program-jars"), ("jars", "program-jars", frozenset({"program-jars-0000000f"})))
        d = self.root / "agent-corpus" / "d-work" / "board"; d.mkdir(exist_ok=True); (d / "_cos-jars.md").write_text("holder: x\n")
        self.assertEqual(po.unit_names(self.root, "program-jars"), ("home", "", None)); (d / "_cos-jars.md").unlink()
        for bad in ("", "Engineer!", "counsel", "counsel-0000000a", "engineer-ffffffff"):
            with self.subTest(unit=bad), self.assertRaises(RuntimeError):
                po.unit_names(self.root, bad)

    def test_the_unit_flag_writes_its_own_file_and_the_homes_is_the_whole_page(self):
        out = self.root / "agent-corpus/projections"
        def run(*a):
            with mock.patch.object(po, "view_modules", lambda pkg=None: [po]), mock.patch.object(dyadlib, "repo_root", lambda: self.root), \
                    mock.patch.object(sys, "argv", ["package.py", "project", "operation", *a]), mock.patch("builtins.print"):
                return po.main()
        self.assertEqual(run(), 0); whole = (out / "operation.html").read_bytes()
        self.assertEqual(run("--unit", "program-0000000c"), 0); self.assertEqual((out / "operation.html").read_bytes(), whole)
        self.assertEqual(run("--unit", "operate-0000000b"), 0); self.assertEqual({p.name for p in out.iterdir()}, {"operation.html", "operation-operate.html"})
        cut = (out / "operation-operate.html").read_bytes()
        self.assertEqual(run("--unit", "operate-0000000b"), 0); self.assertEqual((out / "operation-operate.html").read_bytes(), cut)
        self.assertEqual(run("--unit", "nobody"), 1); self.assertEqual(run("--unit"), 1); self.assertEqual(len(list(out.iterdir())), 2)

    def test_live_run(self):
        root = dyadlib.repo_root()
        text, _, failed = po.build(root)
        self.assertEqual(failed, []); self.assertIn(po.TITLE, text); self.assertTrue(text.endswith("</html>\n"))


def git(root: Path, *a: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.org", *a], cwd=root, check=True, capture_output=True,
                          text=True, env=dyadlib.git_env()).stdout.strip()


class RepoTests(unittest.TestCase):
    """`--repo` and `--out` (steward d-work #47). Every repository is made here; the network is never used."""
    def setUp(self):
        e = mock.patch.dict(os.environ); e.start(); self.addCleanup(e.stop)
        for k in ("DYAD_INSTANCE", "DYAD_SESSION"):
            os.environ.pop(k, None)
        d = tempfile.TemporaryDirectory(prefix="dyad-op-repo-"); self.addCleanup(d.cleanup)
        self.d = Path(d.name).resolve(); (self.d / "tmp").mkdir()
        self.here, self.there, self.mark = fixture(self), fixture(self), self.d / "RAN"
        t = mock.patch.object(tempfile, "tempdir", str(self.d / "tmp")); t.start(); self.addCleanup(t.stop)
        (self.here / "agent-corpus/d-work/rows/1.md").write_text("id: 1\ntitle: a row of this checkout\nopened: d\nstate: open\ndisposed: \nrefs: \n")

    def main(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(dyadlib, "repo_root", lambda start=None: self.here), mock.patch.object(sys, "argv", ["dyad", "project", "operation", *argv]), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = po.main()
        self.assertEqual(list((self.d / "tmp").iterdir()), [], "the copy is deleted")
        return rc, out.getvalue(), err.getvalue()

    def pages(self) -> list[Path]:
        return sorted((self.here / "agent-corpus/projections").glob("*"))

    def test_an_address_names_its_repository_and_drops_a_credential(self):
        ours = ("bees/yard", "https://github.com/bees/yard")
        for url in ("https://github.com/bees/yard", "https://github.com/bees/yard.git", "https://ken:s3cret@github.com/bees/yard/",
                    "git@github.com:bees/yard.git", "ssh://git@github.com:22/bees/yard"):
            self.assertEqual(po.hosted(url), ours, url)
        self.assertEqual(po.hosted("https://git.example.org/a/b/c"), ("git.example.org/a/b/c", "https://git.example.org/a/b/c"))
        for url in ("", "/srv/yard", "../yard", "https://github.com/yard", "https://github.com/a/../b", "file:///srv/a/b", "https://github.com/a/b?x=<b>"):
            self.assertIsNone(po.hosted(url), url)

    def test_what_repo_takes(self):
        for arg in ("bees/yard", "https://github.com/bees/yard"):
            t = po.target(arg)
            self.assertEqual((t.url, t.how, t.folder, t.file), ("https://github.com/bees/yard", "https", "yard", "operation-bees__yard.html"))
        self.assertEqual(po.target("git@github.com:bees/yard.git").how, "ssh")
        t = po.target(str(self.there))
        self.assertEqual((t.url, t.how, t.repo), (str(self.there.resolve()), "file", None))
        self.assertNotEqual(t.file, po.target(str(self.here)).file)
        self.assertNotEqual(po.target("a/b__c").file, po.target("https://github.com/a/b/c").file.replace("a__b__c", "x"))

    def test_what_repo_refuses_before_git_is_called(self):
        for arg in ("", "-u/x", "--upload-pack=touch x", "http://github.com/a/b", "git://github.com/a/b", "file:///srv/a", "ext::sh -c x", "ext::a/b",
                    "https://ken:s3cret@github.com/a/b", "https://github.com/a/b;touch x", "https://github.com/a", "ssh://-oProxyCommand=x/a/b",
                    "git@-oProxyCommand=x:a/b", "./no-such-folder", "https://github.com/a/b\nX"):
            with mock.patch.object(po, "git_copy", side_effect=AssertionError("git was called")):
                rc, out, err = self.main("--repo", arg)
            self.assertEqual((rc, out), (1, ""), arg); self.assertTrue(err.startswith("FAIL [project] operation: --repo"), (arg, err))
            self.assertEqual(err.count("\n"), 1, arg); self.assertNotIn("s3cret", err)
        self.assertEqual(self.pages(), [])

    def test_another_systems_page(self):
        git(self.there, "remote", "add", "origin", "https://ken:s3cret@github.com/bees/yard.git")
        os.environ["DYAD_INSTANCE"] = "agent-corpus"
        rc, out, err = self.main("--repo", str(self.there))
        self.assertEqual((rc, err), (0, "")); self.assertEqual([p.name for p in self.pages()], ["operation-bees__yard.html"])
        text = self.pages()[0].read_text()
        self.assertIn('</h1><p class="repo"><a href="https://github.com/bees/yard" target="_blank" rel="noopener noreferrer">bees/yard</a></p>', text)
        self.assertIn("5 rows not finished", text); self.assertNotIn("s3cret", text); self.assertNotIn("a row of this checkout", text)
        self.assertEqual(re.findall(r"https?://[^\s\"<]+", text), ["https://github.com/bees/yard"])                # the one address
        self.assertEqual(os.environ["DYAD_INSTANCE"], "agent-corpus")

    def test_this_instance_setting_never_reaches_the_target(self):
        os.environ["DYAD_INSTANCE"] = str(self.here / "agent-corpus")                     # absolute: it would hide the target's own store
        self.assertEqual(self.main("--repo", str(self.there))[0], 0)
        self.assertNotIn("a row of this checkout", self.pages()[0].read_text())

    def test_nothing_of_the_target_runs(self):
        run = f"#!/bin/sh\ntouch '{self.mark}'\n"
        for rel in ("dyad/scripts/project_evil.py", "crafts/evil/projectors/project_evil.py", "dyad/scripts/dyadlib.py"):
            p = self.there / rel; p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(f'VIEW = ("evil", "Evil", 1)\nopen({str(self.mark)!r}, "w")\n')
        for h in ("post-checkout", "post-merge", "reference-transaction"):
            for p in (self.there / "dyad/hooks" / h, self.there / ".git/hooks" / h):
                p.parent.mkdir(parents=True, exist_ok=True); p.write_text(run); p.chmod(0o755)
        (self.there / ".gitattributes").write_text("* filter=evil diff=evil\n")
        (self.there / "evil.sh").write_text(run); (self.there / "evil.sh").chmod(0o755)
        for rel in ("CLAUDE.md", "deep/er/CLAUDE.md", ".claude/settings.json", "deep/.claude/x", "agent-corpus/channels.local.txt", "keep.md"):
            p = self.there / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text("x\n")
        (self.there / "agent-corpus/d-work/rows/9.md").symlink_to(self.here / "agent-corpus/d-work/rows/1.md")
        git(self.there, "add", "-A"); git(self.there, "-c", "core.hooksPath=/dev/null", "commit", "-qm", "traps")
        for k, v in (("core.hooksPath", "dyad/hooks"), ("core.fsmonitor", str(self.there / "evil.sh")), ("filter.evil.smudge", str(self.there / "evil.sh")),
                     ("log.showSignature", "true"), ("gpg.program", str(self.there / "evil.sh")), ("diff.evil.textconv", str(self.there / "evil.sh"))):
            git(self.there, "config", k, v)
        user = self.d / "user.cfg"                                                        # the session's own settings, pointed at the target's names
        user.write_text(f'[core]\n\thooksPath = dyad/hooks\n[filter "evil"]\n\tsmudge = {self.there}/evil.sh\n')
        os.environ["GIT_CONFIG_GLOBAL"] = str(user)
        self.mark.unlink(missing_ok=True)                                                 # the test's own commands may trip a trap
        seen = {}
        real = po.build
        def build(root, pkg=dyadlib.PKG, of=None):
            seen.update(names={p.relative_to(root).as_posix() for p in root.rglob("*") if ".git" not in p.parts}, link=(root / "agent-corpus/d-work/rows/9.md").is_symlink())
            (root / "agent-corpus/d-work/rows/9.md").unlink()
            return real(root, pkg, of)
        with mock.patch.object(po, "build", build):
            rc, out, err = self.main("--repo", str(self.there))
        self.assertEqual((rc, err), (0, "")); self.assertFalse(self.mark.exists(), "something of the target ran")
        self.assertIn("keep.md", seen["names"]); self.assertFalse(seen["link"], "a link out of the copy is a plain file")
        self.assertEqual([n for n in seen["names"] if re.search(r"CLAUDE\.md|\.claude|channels\.local", n)], [])
        self.assertNotIn("Evil", self.pages()[0].read_text())
        self.assertEqual(os.environ["GIT_CONFIG_GLOBAL"], str(user))

    def test_a_repository_with_no_rows_is_refused(self):
        bare = self.d / "garden"; bare.mkdir(); git(bare, "init", "-q"); (bare / "a.md").write_text("x\n")
        git(bare, "add", "-A"); git(bare, "commit", "-qm", "x")
        rc, out, err = self.main("--repo", str(bare))
        self.assertEqual((rc, out), (1, "")); self.assertIn("garden is no dyad system this command can read: it holds no row in agent-corpus/d-work/rows", err)
        plain = self.d / "plain"; plain.mkdir()
        rc, _, err = self.main("--repo", str(plain))
        self.assertEqual(rc, 1); self.assertIn("cannot read plain", err); self.assertEqual(self.pages(), [])

    def test_one_unit_of_another_system(self):
        git(self.there, "remote", "add", "origin", "https://github.com/bees/yard")
        rc, out, err = self.main("--repo", str(self.there), "--unit", "operate-0000000b")
        self.assertEqual((rc, err), (0, "")); self.assertEqual([p.name for p in self.pages()], ["operation-bees__yard@operate.html"])
        text = self.pages()[0].read_text()
        self.assertEqual(re.findall(r' id="row-(\d+)"', text), ["3"]); self.assertIn(">bees/yard</a>", text); self.assertRegex(text, r'<p class="asof">[^<]*/operat\w+ · records as of')
        self.assertEqual(self.main("--repo", str(self.there), "--unit", "program")[0], 0); whole = self.pages()[0]
        self.assertEqual(whole.name, "operation-bees__yard.html"); self.assertIn("5 rows not finished", whole.read_text())
        (self.here / "agent-corpus/d-work/board/2.md").write_text("holder: program-0000000c\nowner: audit-0000000f\n")       # a unit of this system alone
        rc, out, err = self.main("--repo", str(self.there), "--unit", "audit-0000000f")
        self.assertEqual((rc, out, err), (1, "", "FAIL [project] operation: no record names a unit 'audit-0000000f'\n")); self.assertEqual(len(self.pages()), 2)
        self.assertEqual(self.main("--unit", "audit-0000000f")[0], 0); self.assertIn("operation-audit.html", [p.name for p in self.pages()])

    def test_the_copy_goes_on_an_error_and_on_a_signal(self):
        def end(root, pkg=None, of=None):
            self.assertTrue(root.is_dir()); os.kill(os.getpid(), signal.SIGTERM)
        with mock.patch.object(po, "build", end), self.assertRaises(SystemExit) as x:
            self.main("--repo", str(self.there))
        self.assertEqual(x.exception.code, 128 + signal.SIGTERM); self.assertEqual(list((self.d / "tmp").iterdir()), [])
        with mock.patch.object(po, "build", side_effect=KeyError("x")), self.assertRaises(KeyError):
            self.main("--repo", str(self.there))
        self.assertEqual(list((self.d / "tmp").iterdir()), []); self.assertEqual(signal.getsignal(signal.SIGTERM), signal.SIG_DFL)

    def test_out(self):
        free = self.d / "pages" / "x.html"
        self.assertEqual(self.main("--repo", str(self.there), "--out", str(free))[0], 0); self.assertTrue(free.is_file()); self.assertEqual(self.pages(), [])
        own = self.here / "agent-corpus/projections/mine.html"
        self.assertEqual(self.main("--out", str(own))[0], 0); self.assertIn("a row of this checkout", own.read_text())
        (self.d / "way-in").symlink_to(self.there)
        git(self.d, "init", "-q", "--bare", "bare.git")
        for bad in (self.here / "x.html", self.there / "deep/x.html", self.there / ".git/x.html", self.d / "way-in/x.html", self.d / "bare.git/x.html", self.d, ""):
            rc, _, err = self.main("--repo", str(self.there), "--out", str(bad))
            self.assertEqual(rc, 1, bad); self.assertIn("--out", err)
        git(self.here, "add", "-f", str(own)); self.assertEqual(self.main("--out", str(own))[0], 1)               # a tracked page is no untracked one
        self.assertFalse((self.here / "x.html").exists() or (self.there / "deep").exists())

    def test_the_header_says_what_read_it_and_what_it_lacks(self):
        text = po.build(self.there)[0]
        self.assertIn(f"{self.there.name} <small>a folder; no hosted repository is recorded</small>", text)
        here = (dyadlib.PKG / "VERSION").read_text().strip()
        self.assertIn(f"Read by dyad-operator {here}; this system records no core version.", text); self.assertNotIn("without its history", text)
        (self.there / "dyad").mkdir()
        for v, want in ((here, f"{here}.</p>"), ("99.1.0", "this system has 99.1.0, so a record whose form differs could be misread."), ("<b>", "records no core version")):
            (self.there / "dyad/VERSION").write_text(v + "\n"); self.assertIn(want, po.build(self.there)[0])
        git(self.there, "commit", "-q", "--allow-empty", "-m", "second")
        shallow = self.d / "shallow"; git(self.d, "clone", "-q", "--depth", "1", f"file://{self.there}", str(shallow))
        self.assertIn("Copied without its history, which the Staging audit reads", po.build(shallow)[0])

    def test_a_hosted_repository_is_copied_without_its_history(self):
        calls = []
        def git_copy(args, what, **env):
            calls.append((args, env)); raise RuntimeError(f"{what}: no network in a test")
        with mock.patch.object(po, "git_copy", git_copy):
            rc, _, err = self.main("--repo", "bees/yard")
        self.assertEqual((rc, err), (1, "FAIL [project] operation: cannot read bees/yard: no network in a test\n"))
        (args, env), = calls
        self.assertEqual(args[args.index("--depth") + 1], "1"); self.assertEqual(args[-3:-1], ["--", "https://github.com/bees/yard"]); self.assertEqual(env, {"GIT_ALLOW_PROTOCOL": "https"})

if __name__ == "__main__":
    unittest.main()
