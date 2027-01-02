"""readonly.py: while a surface draws, each plain way to write, start, send or wait past the drawing is refused before it happens, and git reading and
ordinary reading go on; outside it, and in another thread, nothing changes; every shipped surface draws the same under it; what it does not stop is said."""
import os, shutil, socket, subprocess, sys, tempfile, threading, unittest
from pathlib import Path
PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG / "scripts"))
import dyadlib
import project_operation as page
import readonly as ro
tu = dyadlib.load_module(Path(__file__).with_name("test_project_units.py"), "readonly_fixture")


class FenceTests(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp()).resolve(); self.addCleanup(shutil.rmtree, self.d, True); self.f = self.d / "a"; self.f.write_text("a"); subprocess.run(["git", "init", "-q", "-b", "main", str(self.d)], check=True, env=dyadlib.git_env())
    def test_each_plain_way_to_write_is_refused(self):
        f, d, run = self.f, self.d, lambda *a, **k: (lambda: subprocess.run(a, cwd=self.d, capture_output=True, **k))
        tries = {"text": lambda: f.write_text("b"), "append": lambda: open(f, "a"), "update": lambda: open(f, "r+b"), "new": lambda: open(d / "n", "x"), "fd": lambda: os.open(d / "n", os.O_CREAT | os.O_RDWR), "remove": f.unlink, "rename": lambda: f.rename(d / "b"),
                 "replace": lambda: os.replace(f, d / "b"), "mkdir": lambda: (d / "m").mkdir(), "link": lambda: os.link(f, d / "l"), "symlink": lambda: (d / "s").symlink_to(f), "chmod": lambda: f.chmod(0), "truncate": lambda: os.truncate(f, 0), "utime": lambda: os.utime(f, (1, 1)),
                 "copy": lambda: shutil.copy(f, d / "c"), "tree": lambda: shutil.rmtree(d), "temp": lambda: tempfile.mkdtemp(dir=d), "system": lambda: os.system("true"), "fork": os.fork, "env": lambda: os.environ.__setitem__("GIT_TRACE", str(d / "t")), "thread": lambda: threading.Thread(target=print).start(),
                 "socket": lambda: socket.socket().connect(("127.0.0.1", 9)), "sh": run("sh", "-c", "true"), "shell": lambda: subprocess.run("git log", shell=True), "commit": run("git", "commit", "-m", "x"), "git -c": run("git", "-c", "alias.x=!true", "x"), "git output": run("git", "log", f"--output={d / 'o'}"),
                 "git config": run("git", "config", "user.name", "x"), "git ref": run("git", "symbolic-ref", "HEAD", "refs/heads/x"), "git env": run("git", "log", env={**os.environ, "GIT_TRACE": str(d / "t")})}
        before = sorted((p.name, p.read_bytes()) for p in d.iterdir() if p.is_file()); config = (d / ".git/config").read_bytes()
        for name, t in tries.items():
            with self.subTest(name), self.assertRaises(ro.Refused), ro.drawing():
                t()
        self.assertEqual(sorted((p.name, p.read_bytes()) for p in d.iterdir() if p.is_file()), before); self.assertEqual((d / ".git/config").read_bytes(), config); self.assertNotIn("GIT_TRACE", os.environ)
    def test_reading_goes_on_and_the_rest_is_as_before(self):
        with ro.drawing():
            self.assertEqual(self.f.read_text(), "a")
            for a in (["rev-parse", "--git-dir"], ["config", "--get", "core.bare"], ["symbolic-ref", "-q", "--short", "HEAD"], ["-C", str(self.d), "rev-parse", "--git-dir"]):
                self.assertEqual(subprocess.run(["git", *a], cwd=self.d, capture_output=True, stdin=subprocess.DEVNULL, env=dyadlib.git_env()).returncode, 0, a)
            subprocess.run(["git", "cat-file", "--batch"], cwd=self.d, input=b"HEAD\n", capture_output=True)
            with ro.drawing():
                pass
            self.assertRaises(ro.Refused, self.f.write_text, "b")                 # an inner end does not open the outer
        self.f.write_text("b"); inside, free = threading.Event(), threading.Event(); got = []
        def other():
            inside.wait(5); self.f.write_text("c"); got.append(self.f.read_text()); free.set()
        t = threading.Thread(target=other); t.start()
        with ro.drawing():
            inside.set(); free.wait(5)
        t.join(); self.assertEqual(got, ["c"])                                      # a save beside a drawing is not held
    def test_every_shipped_surface_draws_the_same(self):
        root = tu.fixture(self); now = page.as_of(root)
        for s in page.surfaces(root):
            body, wrong = page.draw(s, root, now); self.assertEqual(wrong, "", s.key); self.assertEqual(body, s.view(root, now), s.key)
    def test_a_surface_that_writes_shows_its_error_and_the_shipped_one(self):
        root = tu.fixture(self); now, d = page.as_of(root), root / "agent-corpus/surfaces"; d.mkdir(); row = root / "agent-corpus/d-work/rows/1.md"; was = row.read_bytes()
        (d / "rows.py").write_text(f'VIEW = ("rows", "Rows", 20)\ndef view(root, now):\n    open({str(row)!r}, "w").write("x")\n    return "mine"\n'); (d / "early.py").write_text(f'VIEW = ("early", "Early", 21)\nopen({str(row)!r}, "w")\ndef view(root, now):\n    return "mine"\n')
        for s in page.surfaces(root):
            if s.own:
                body, wrong = page.draw(s, root, now); self.assertIn("a surface only draws", wrong); self.assertNotIn("mine", body); self.assertEqual("row-2" in body, s.key == "rows")
        self.assertEqual(row.read_bytes(), was)
    def test_what_it_does_not_stop_is_said(self):
        self.assertIn("does not stop", ro.__doc__); self.assertIn("no wall", (PKG / "templates/surface.md").read_text())


if __name__ == "__main__":
    unittest.main()
