"""The checks as records (dyad/scripts/code_records.py, steward d-work #56), over an invented clone with a core of its own, and this one.

- Code is read as text: a module that would write a file when run is shown and writes nothing; one that is no Python hides no other.
- What is missing: a Rule no code names, a Rule only a check names, a check whose owner line names no Rule.
- Whose number it is: `steward #4` opens the steward's row 4 in the steward's clone alone; a bare `#4` never opens this ledger's row 4.
- Where history ends: an installed core shows no commits; GitHub is linked only where the tag is here and holds the same text."""
import html, os, re, subprocess, sys, tempfile, unittest, unittest.mock
from pathlib import Path
PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG / "scripts"))
import dyadlib
import code_records as code
import native_records as native
import navigator as nav
GUARD = '''"""Plot guard (Rule-1 owns it, beside Rule-3; steward #4). See `rules/plots.md`."""
import pathlib
pathlib.Path(__file__).with_name("ran").write_text("x")
ENTITY, CORPUS = "plot", "agent"
NAME, OWNER = "garden plot", "Rule-1"

# Rule-1: a plot is <b>never</b> shared, steward d-work #4
def apart(a, b):
    """Two plots share no edge (#4, PR #9)."""
    return edge(a) != edge(b) and "#9"

def edge(a):
    return a

if GUARD:
    def sown(): return 1
else:
    def sown(): return 2   # an older garden, #7
'''
RECORD = "# Plots\n\n## Amendment — steward d-work #4 (2027-01-01: the edges)\nThe steward's reason.\n\n## Amendment — d-work #4 (2026-01-01: the seeds)\nThe older reason.\n"


class Base(unittest.TestCase):
    def git(self, *a):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", *a], cwd=self.root, check=True, capture_output=True, text=True, env=dyadlib.git_env()).stdout
    def write(self, rel, text):
        p = self.root / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text)
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); self.root = Path(d.name).resolve()
        p = unittest.mock.patch.dict(os.environ, {"DYAD_INSTANCE": "agent-corpus"}); p.start(); self.addCleanup(p.stop)
        self.git("init", "-q", "-b", "main"); self.write("dyad/VERSION", "1.0.0\n")
        for n, name, text in ((1, "plots", "Checked by `dyad/guards/agent/plots.py`."), (2, "seeds", "Sow in spring."), (3, "paths", "Keep them clear.")):
            self.write(f"dyad/rules/RULE-{n}-{name}.md", f"# Rule-{n}: {name}\n\n**Intent:** Tend.\n\n{text}\n")
        self.write("dyad/guards/agent/plots.py", GUARD); self.write("dyad/guards/agent/torn.py", "def (:\n"); self.write("dyad/guards/agent/weeds.py", 'NAME, OWNER = "weeds", "the gardener"\n')
        self.write("dyad/tests/guards/agent/test_plots.py", "class T:\n    def test_apart(self): plots.apart(1, 2)\n    def test_other(self): pass\n")
        self.write("dyad/falsification/rules/rule-1-plots.md", RECORD)
        self.write("agent-corpus/d-work/rows/4.md", "id: 4\ntitle: The steward row\nopened: 2027-01-01\nstate: open\ndisposed: \nrefs: \n")
        self.write("agent-corpus/d-work/provenance/4.md", "# Provenance #4\n\n## 1 prompt 2027-01-01\n\n```\nkeep the beds apart\n```\n"); self.write("agent-corpus/d-work/plans/4.md", "# Plan #4\n\nA fence of hazel.\n")
        self.git("add", "-A"); self.git("commit", "-qm", "the beds (d-work #4)")
    def main(self, at):
        r = nav.Site(self.root).answer(at); self.assertEqual(r.status, 200, (at, r.body[:2000])); t = r.body; return t[t.index("<main>"):t.index("</main>")]
    def steward(self, url="https://github.com/The-Dyad-Practice-Commons/the-dyad-system-steward.git"):
        self.git("config", "remote.origin.url", url)


class ReadTests(Base):
    def test_a_check_is_read_and_never_run(self):
        g, f = native.read(self.root, "guard"), native.read(self.root, "function")
        plots = g["agent/plots"]; self.assertEqual((plots["name"], plots["rules"], plots["also"], plots["version"], plots["from"]), ("garden plot", ["Rule-1"], ["Rule-3"], "1.0.0", dyadlib.CORE_CRAFT))
        self.assertEqual(plots["functions"], [f"agent/plots/{x}" for x in ("apart", "edge", "sown", "sown.2")]); self.assertIn("not in the form", g["agent/torn"].get("what", "") + str(g["agent/torn"]))
        apart, edge = f["agent/plots/apart"], f["agent/plots/edge"]; self.assertTrue(apart["code"].startswith("# Rule-1: a plot")); self.assertEqual((apart["rules"], apart["line"], apart["lines"]), (["Rule-1"], 7, 4))
        self.assertEqual((edge["used-by"], edge["helper"]), (["agent/plots/apart"], True)); self.assertFalse(list(self.root.rglob("ran")))
        for at in ("/rule/Rule-1", "/function/agent/plots/apart", "/guard/agent/plots", "/guard/agent/torn", "/guard", "/function"):
            self.assertNotIn('class="failed"', self.main(at))
        self.assertFalse(list(self.root.rglob("ran"))); self.assertEqual(native.read(self.root, "rule")["Rule-1"]["guards"], ["agent/plots"])
    def test_a_number_is_told_apart(self):
        self.assertEqual(code.numbers("steward #29, steward d-work #4; the steward's #3; #7, PR #9, &#39; #fff #12a"), [("steward", 29), ("steward", 4), ("steward", 3), ("earlier", 7)])
        self.assertEqual(code.numbers(code.remarks('    x = "#1"  # #2\n    y = z[3]')), [("earlier", 1), ("earlier", 2)])
    def test_what_is_missing_comes_first(self):
        got = code.unnamed(*(native.read(self.root, k) for k in ("rule", "guard", "function")))
        self.assertEqual(got, {"judgement": ["Rule-2"], "silent": ["Rule-3"], "ownerless": ["agent/torn", "agent/weeds"], "functions": (3, 4)})
        t = self.main("/rule/Rule-2"); self.assertLess(t.index("What is missing"), t.index("<h2>The Rule</h2>")); self.assertLess(t.index("<h2>The Rule</h2>"), t.index("Code that names this Rule</h2>")); self.assertIn("It is kept by judgement", t); self.assertIn('href="/guard/agent/weeds"', t)
        t = self.main("/rule/Rule-1"); self.assertIn('href="/function/agent/plots/apart"', t); self.assertIn("a plot is &lt;b&gt;never&lt;/b&gt; shared", t); self.assertIn("3 more functions", t); self.assertIn("its owner line names this Rule", t)
        self.assertIn("It does not show that the Rule is kept", t); self.assertNotRegex(re.sub(r"does not show that the Rule is kept|kept by judgement", "", html.unescape(t)), r"(?i)implements|keeps this Rule|Rule is kept")
        self.assertIn("This Rule names no code itself", self.main("/rule/Rule-3")); self.assertIn("What is missing", self.main("/rule"))


class TrailTests(Base):
    def test_a_stewards_row_opens_in_the_stewards_clone_alone(self):
        at = "/function/agent/plots/apart"; row = 'href="/row/4"'
        for url in ("", "https://github.com/x/the-dyad-system", "https://github.com/x/garden-system.git"):
            if url:
                self.steward(url)
            t = self.main(at); self.assertNotIn(row, t, url); self.assertNotIn("keep the beds apart", t); self.assertNotIn("hazel", t); self.assertIn("The steward&#x27;s reason", t); self.assertIn("steward&#x27;s ledger, which this clone is not", t)
        for url in ("git@github.com:x/the-dyad-system-steward.git", "https://github.com/x/the-dyad-system-steward/"):
            self.steward(url); t = self.main(at); self.assertIn(row, t); self.assertIn("keep the beds apart", t); self.assertIn("hazel", t)
    def test_a_bare_number_never_opens_a_row_of_this_ledger(self):
        self.write("dyad/guards/agent/plots.py", GUARD.replace("steward d-work #4", "#4").replace("steward #4", "#4")); self.steward()
        for at in ("/function/agent/plots/apart", "/function/agent/plots/edge", "/guard/agent/plots"):
            t = self.main(at); self.assertNotIn('href="/row/4"', t, at); self.assertNotIn('href="/plan/4"', t); self.assertNotIn("keep the beds apart", t)
        t = self.main("/function/agent/plots/apart"); self.assertIn("The older reason", t); self.assertNotIn("The steward&#x27;s reason", t); self.assertIn("of an earlier ledger", t)
        t = self.main("/function/agent/plots/sown.2"); self.assertIn("<b>#7</b>", t); self.assertIn("No shipped record speaks of it", t); self.assertIn("the trail ends here", t)
        self.assertIn("names no row itself", self.main("/function/agent/plots/edge"))
    def test_commits_tests_and_the_end_of_history(self):
        at = "/function/agent/plots/apart"; t = self.main(at); self.assertIn("the beds (d-work #4)", t); self.assertIn("the first commit this clone holds", t); self.assertNotIn('href="/row/4"', t); self.assertIn("No link to GitHub", t)
        if dyadlib.find_guard("craft", "tests"):
            self.assertIn("T.test_apart", t); self.assertNotIn("T.test_other", t)
        self.git("tag", "dyad-operator-v1.0.0"); self.assertIn(f'href="{code.REFERENCE}/blob/dyad-operator-v1.0.0/dyad/guards/agent/plots.py#L7-L10"', self.main(at))
        self.write("crafts/REGISTRY.md", "| craft | version | source | sha256 | d-work |\n|---|---|---|---|---|\n| dyad-operator | 1.0.0 | a file | x |  |\n")
        t = self.main(at); self.assertIn("was installed here", t); self.assertNotIn("the beds (d-work #4)", t); self.assertIn("/blob/", t)
        self.write("dyad/guards/agent/plots.py", GUARD + "\n"); self.assertNotIn("/blob/", self.main(at))
    def test_live(self):
        """Every Rule's page of this repository, and one function of each check."""
        self.root = dyadlib.repo_root(); site = nav.Site(self.root); rules = native.read(self.root, "rule"); checks = native.read(self.root, "guard")
        self.assertIn("agent/rows", checks); self.assertEqual(checks["agent/rules"]["rules"], ["Rule-4"])
        for at in [f"/rule/{k}" for k in rules] + [f"/function/{g['functions'][0]}" for g in checks.values()]:
            r = site.answer(at); self.assertEqual(r.status, 200, at); self.assertNotIn('class="failed"', r.body, at)


if __name__ == "__main__":
    unittest.main()
