"""The folded craft and `dyad craft retire` (Rule-11 property 2, steward #50), in scratch repositories with a real core install:
a tree of crafts/cabinet left by an upgrade, unchanged or changed, is read by nothing and one line says so; the install and the
craft install refuse or report it; what was stored under its old names still resolves; and retire's four states — unchanged
(removed, a second run 0 changes), changed (every path named, nothing removed), no registry row, still cited by a core Rule —
with what it compares and what it deletes. No live core file names the craft's old path but the fold's own."""
import hashlib, re, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
PKG = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PKG / "scripts"))
import dyadlib, livetest

SCRATCH = livetest.ScratchInstalls()
tearDownModule = SCRATCH.cleanup
NAME = "cabinet"
OLD = {"VERSION": "0.9.1\n", "LICENSE": "x\n", "MANIFEST.md": "name: cabinet\nrequires: dyad-operator>=1.2.0\n",
       "vocabulary/CRAFT.md": "| term | definition | rule |\n|---|---|---|\n| unit | another meaning | r |\n", "rules/r.md": "# r\n",
       "guards/seats.py": 'ENTITY, CORPUS, TRANSACTION = "seat", "agent", False\nFIELDS = ("a",)\nBUNDLED_WITH_CORE = True\ndef check_package(root): return ["the old guard ran"]\n',
       "projectors/project_units.py": 'VIEW = ("units", "Units", 10)\n', "tests/test_x.py": "import unittest\n",
       "runbooks/session-tidy.md": "# Run-book: session-tidy\n", "dmc/monitor-setup.jsonld": "{}\n"}


def git(d, *a, want=0):
    r = subprocess.run(["git", "-C", str(d), "-c", "user.name=t", "-c", "user.email=t@example.org", *a], capture_output=True, text=True, env=dyadlib.git_env())
    assert r.returncode == want, r.stdout + r.stderr
    return r.stdout.strip()


def dyad(d, *a):
    return subprocess.run([sys.executable, str(d / "dyad" / "scripts" / "package.py"), *a], capture_output=True, text=True,
                          env={**dyadlib.git_env(), "DYAD_NO_NESTED_TESTS": "1"}, cwd=d)


def snapshot(d: Path) -> dict[str, str]:
    return {p.relative_to(d).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(d.rglob("*"))
            if p.is_file() and ".git" not in p.relative_to(d).parts and "__pycache__" not in p.parts}


class FoldCase(unittest.TestCase):
    def setUp(self):
        self.d = SCRATCH.copy(with_craft=False); self.addCleanup(shutil.rmtree, self.d, True)
        self.craft = dyadlib.load_module(PKG / "scripts" / "craft.py", "craft")

    def plant(self, name=NAME, files=OLD, row=True, commit=True) -> Path:
        """`crafts/<name>/` as an install left it: its tree, its registry row and, with `commit`, the commit that holds both."""
        for rel, text in files.items():
            f = self.d / "crafts" / name / rel; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(text)
        if row:
            rows = self.craft.registry_rows(self.d)
            rows[name] = {"craft": name, "version": files["VERSION"].strip(), "source": "x.tar.gz", "sha256": self.craft.tree_sha(self.d, name), "d-work": "#1"}
            self.craft.write_registry(self.d, rows)
        if commit:
            git(self.d, "add", "-A"); git(self.d, "commit", "-q", "--no-verify", "-m", "install")
        return self.d / "crafts" / name

    def refused(self, *a, says=()):
        before = snapshot(self.d)
        r = dyad(self.d, "craft", "retire", *a)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr); self.assertTrue(r.stderr.startswith("refused: "), r.stderr)
        for s in says:
            self.assertIn(s, r.stderr)
        self.assertEqual(snapshot(self.d), before, "a refusal writes nothing")
        return r.stderr


class FoldedTreeTests(FoldCase):
    def discovered(self) -> str:
        """What the core installed here finds, by its own library: every guard, projector, test root, record, run-book and craft."""
        code = ("import sys; sys.path.insert(0, 'dyad/scripts'); import dyadlib, package, runbook; from pathlib import Path\n"
                "d = dyadlib.load_guard('agent', 'dmc')\n"
                "got = [*dyadlib.guard_files(), *dyadlib.projector_files(), *package.test_suites(), *[p for _, p, _ in d.records(Path.cwd())], *runbook.all_runbooks(Path.cwd()).values(), *dyadlib.craft_dirs(), *dyadlib.load_guard('craft', 'crafts').crafts(Path.cwd())]\n"
                "print('\\n'.join(map(str, got))); print('bundled', package.bundled_crafts()); print('units' , [k for k in package.projectors() if k.endswith('/units')]); print(len(got))")
        r = subprocess.run([sys.executable, "-c", code], cwd=self.d, capture_output=True, text=True, env=dyadlib.git_env())
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def test_nothing_reads_the_tree_changed_or_not(self):
        bare = self.discovered()
        d = self.plant()
        self.assertEqual(self.discovered(), bare); self.assertNotIn("crafts/cabinet", bare)
        self.assertIn("units ['dyad-operator/units']", bare)
        (d / "guards" / "seats.py").write_text(OLD["guards/seats.py"] + "# mine\n")
        self.assertEqual(self.discovered(), bare)

    def test_one_line_says_what_it_is_and_what_to_do(self):
        g = lambda: dyadlib.load_guard("craft", "crafts").folded(self.d)
        self.assertEqual(g(), [])
        d = self.plant()
        (line,) = g(); self.assertIn("folded into the core and read by nothing; `dyad craft retire cabinet` removes it", line)
        self.assertIn(line, dyad(self.d, "craft", "list").stdout)
        self.assertEqual([m for m in dyadlib.load_guard("craft", "crafts").check_package(self.d) if "cabinet" in m], [f"warning: {line}"])   # a warning: no push is refused
        (d / "rules" / "r.md").write_text("# mine\n")
        (line,) = g(); self.assertIn("CHANGED here", line)
        self.craft.write_registry(self.d, {k: v for k, v in self.craft.registry_rows(self.d).items() if k != NAME})
        (line,) = g(); self.assertIn("written here, not installed", line)

    def test_an_install_leaves_the_tree_and_says_so(self):
        d = self.plant(); (d / "rules" / "r.md").write_text("# mine\n"); before = snapshot(d)
        r = dyad(self.d, "install", str(self.d)); self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("crafts/cabinet is folded into the core", r.stdout); self.assertIn("CHANGED", r.stdout)
        self.assertEqual(snapshot(d), before); self.assertIn(NAME, self.craft.registry_rows(self.d))

    def test_installing_it_again_is_refused_with_the_reason(self):
        src = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, src, True)
        shutil.copytree(self.plant(commit=False), src / "crafts" / NAME); shutil.rmtree(self.d / "crafts" / NAME)
        for a in ([str(src), "--craft", NAME], [str(src / "crafts" / NAME), "--force"]):
            r = dyad(self.d, "craft", "install", *a); self.assertEqual(r.returncode, 1, r.stdout); self.assertIn("folded into the core craft", r.stderr)
        self.assertFalse((self.d / "crafts" / NAME).exists())

    def test_old_names_still_resolve(self):
        """An event, a row's `refs` and a ruling stored before the fold are read, and the old run-book key names the new one."""
        rb = dyadlib.load_module(PKG / "scripts" / "runbook.py", "runbook"); ref = dyadlib.load_guard("agent", "references")
        self.assertEqual([rb.folded_runbook(x) for x in ("cabinet:session-tidy", "cabinet-session-tidy", "session-tidy", "channels:channels")], ["session-tidy", "session-tidy", None, None])
        with self.assertRaises(rb.Refused) as e:
            rb.runbook_path(self.d, "cabinet:session-tidy")
        self.assertIn("now session-tidy", str(e.exception))
        c = ref.Corpus(self.d, self.d / "dyad")
        self.assertTrue(ref.command_exists(c, "cabinet-session-tidy/census")); self.assertFalse(ref.command_exists(c, "cabinet-session-tidy/nothing"))
        self.assertFalse(ref.command_exists(c, "orchard-session-tidy/census"))
        self.assertEqual(c.craft_state("crafts/cabinet/")[0], "skip")
        self.plant(); self.assertEqual(ref.Corpus(self.d, self.d / "dyad").craft_state("crafts/cabinet/")[0], "skip")     # its row still stands: no "installed then deleted"

    def test_no_live_core_file_names_the_old_path(self):
        own = {"vocabulary/crosswalk.md", "tests/test_fold.py"}                       # the map of old names, and this file
        said = [p.relative_to(PKG).as_posix() for p in sorted(PKG.rglob("*")) if p.suffix in (".md", ".py", ".txt", ".jsonld") and "falsification" not in p.parts
                and "__pycache__" not in p.parts and re.search(r"crafts/cabinet|cabinet:session-tidy", p.read_text(errors="replace"))]
        self.assertEqual(set(said) - own, set())


class RetireTests(FoldCase):
    def test_an_unchanged_craft_goes_with_its_row_and_a_second_run_is_no_change(self):
        for name in (NAME, "orchard"):                                                      # folded or not: any installed craft
            with self.subTest(craft=name):
                d = self.plant(name); (d / "guards" / "__pycache__").mkdir(); (d / "guards" / "__pycache__" / "x.pyc").write_bytes(b"x"); (d / "empty").mkdir()
                others = {k: v for k, v in snapshot(self.d).items() if not k.startswith(f"crafts/{name}/") and k != "crafts/REGISTRY.md"}
                r = dyad(self.d, "craft", "retire", name)
                self.assertEqual((r.returncode, r.stderr), (0, "")); self.assertIn(f"retired crafts/{name} 0.9.1: {len(OLD)} file(s) and its registry row removed", r.stdout)
                self.assertFalse(d.exists()); self.assertNotIn(name, self.craft.registry_rows(self.d)); self.assertIn("sysadmin", self.craft.registry_rows(self.d))
                after = snapshot(self.d); self.assertEqual({k: v for k, v in after.items() if k != "crafts/REGISTRY.md"}, others)
                r = dyad(self.d, "craft", "retire", name); self.assertEqual(r.returncode, 0); self.assertIn("0 changes", r.stdout); self.assertEqual(snapshot(self.d), after)

    def test_a_changed_craft_is_refused_and_each_path_named(self):
        d = self.plant(); at = git(self.d, "rev-parse", "--short=12", "HEAD")
        (d / "rules" / "r.md").write_text("# mine\n"); (d / "own.md").write_text("mine\n"); (d / "LICENSE").unlink()
        says = ("modified crafts/cabinet/rules/r.md", "added crafts/cabinet/own.md", "removed crafts/cabinet/LICENSE", "unit_types.txt")
        self.refused(NAME, says=(f"compared with {at}", *says))
        git(self.d, "add", "-A"); git(self.d, "commit", "-q", "--no-verify", "-m", "my change")     # committed since: the install commit is found behind it
        self.refused(NAME, says=(f"compared with {at}", *says))
        src = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, src, True)
        for rel, text in OLD.items():
            f = src / "crafts" / NAME / rel; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(text)
        self.refused(NAME, "--against", str(src), says=(f"compared with {src}", *says))
        (src / "crafts" / NAME / "VERSION").write_text("0.9.0\n")
        self.refused(NAME, "--against", str(src), says=("not compared", "is not the tree the registry row names"))
        self.refused(NAME, "--against", str(src / "nowhere"), says=("not compared", "no such source"))

    def test_an_ignored_file_and_a_linked_directory_are_changes_too(self):
        d = self.plant()
        (self.d / ".git" / "info" / "exclude").write_text("notes.log\n"); (d / "notes.log").write_text("mine\n")
        self.refused(NAME, says=("added crafts/cabinet/notes.log",)); (d / "notes.log").unlink()
        away = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, away, True); (away / "a").write_text("x")
        (d / "link").symlink_to(away)
        self.refused(NAME, says=("added crafts/cabinet/link (a linked directory)",)); self.assertTrue((away / "a").is_file())

    def test_an_install_no_commit_holds_is_refused_not_guessed(self):
        d = self.plant(commit=False); (d / "rules" / "r.md").write_text("# mine\n")
        self.refused(NAME, says=("not compared: no commit here holds the installed tree", "--against"))

    def test_no_row_is_refused(self):
        self.plant(row=False)
        self.refused(NAME, says=("has no row in crafts/REGISTRY.md", "written here, not installed"))

    def test_a_craft_a_core_rule_cites_is_refused(self):
        self.plant()
        self.refused("sysadmin", says=("still cited by RULE-", "install the core that no longer cites it first"))
        rule = self.d / "dyad" / "rules" / "RULE-3-d-work.md"; rule.write_text(rule.read_text() + "\n`crafts/cabinet/docs/operating-guide.md`\n")   # the older core: the wrong order
        self.refused(NAME, says=("still cited by RULE-3-d-work.md",))

    def test_a_row_whose_folder_is_gone_and_a_bad_name(self):
        shutil.rmtree(self.plant())
        r = dyad(self.d, "craft", "retire", NAME); self.assertEqual(r.returncode, 0, r.stderr); self.assertIn("0 file(s) and its registry row removed", r.stdout)
        self.refused("dyad-operator", says=("is the core craft",))
        for bad in ("../dyad", "Cabinet", "a/b"):
            self.assertEqual(dyad(self.d, "craft", "retire", bad).returncode, 2, bad)
        self.assertTrue((self.d / "dyad").is_dir())


if __name__ == "__main__":
    unittest.main()
