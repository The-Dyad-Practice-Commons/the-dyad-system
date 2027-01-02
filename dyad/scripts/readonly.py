#!/usr/bin/env python3
"""While a surface draws, nothing is written (dyad/templates/surface.md): the record library alone saves. Kernel: Python 3.12+, stdlib.
`drawing()` holds over one surface's loading and drawing. Under it Python's own audit events are read, and each of these raises `Refused`
before it happens: a file opened for writing, made, moved, linked, changed or removed; a process, but for git reading; a thread; a
network connection; a change of the environment; `ctypes`.

**What it does not stop.** It is a fence and no wall: it runs in the same Python as what it fences. It stops a surface that writes by mistake
or in plain sight. Code made to get past it can: by changing this module or the core's functions, by leaving something to run after the
drawing ends, or by a compiled module that raises no event. So another's surface is still read before it is installed.
"""
import sys
if sys.version_info < (3, 12):
    sys.exit("readonly.py: Python 3.12+ required")
import contextlib, os, threading
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dyadlib

WRITES = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND
EVENTS = frozenset({"os.remove", "os.rename", "os.rmdir", "os.mkdir", "os.link", "os.symlink", "os.truncate", "os.chmod", "os.chown", "os.utime", "os.chflags", "os.setxattr",
                    "os.removexattr", "os.putenv", "os.unsetenv", "os.system", "os.exec", "os.fork", "os.forkpty", "os.posix_spawn", "os.spawn", "os.startfile", "os.kill", "pty.spawn",
                    "_thread.start_new_thread", "_thread.start_joinable_thread", "signal.pthread_kill", "sqlite3.connect", "socket.connect", "socket.bind", "socket.sendto", "socket.sendmsg", "socket.getaddrinfo"})
FAMILIES = ("shutil.", "tempfile.", "ctypes.", "ftplib.", "smtplib.", "urllib.", "webbrowser.")
GIT_READS = frozenset({"cat-file", "config", "diff-tree", "for-each-ref", "log", "ls-files", "ls-tree", "merge-base", "rev-list", "rev-parse", "show", "symbolic-ref"})
GIT_WRITES = ("--output", "--exec", "--ext-diff", "--textconv", "--open-files-in-pager", "--add", "--unset", "--replace-all", "--edit", "--delete", "--rename-section", "--remove-section", "-d", "-e", "-m")
GETS = {"config": ("--get", "--get-all", "--get-regexp", "--list", "-l"), "symbolic-ref": ("-q", "--quiet", "--short")}      # two verbs that also write: what each must open with
INVARIANTS = [("a-verb-that-also-writes-is-one-read", lambda: set(GETS) <= GIT_READS),   # crafts/syseng/rules/invariants.md
              ("families-end-in-a-dot", lambda: all(f.endswith(".") for f in FAMILIES))]
dyadlib.enforce(INVARIANTS, __name__)


class Refused(PermissionError):
    """A surface tried what only the record library may do. An OSError, so Python's own import goes on without its cache file."""


_now = threading.local()
_hooked = threading.Lock()


def git_reads(args, env) -> bool:
    """Whether a process is git, in the environment of this one, only reading."""
    words = [os.fsdecode(x) for x in args] if isinstance(args, (list, tuple)) else []
    if words[:1] != ["git"] or env is not None and any(os.environ.get(os.fsdecode(k)) != os.fsdecode(v) for k, v in env.items()):
        return False
    words = words[1:]
    while words[:1] == ["-C"]:
        words = words[2:]
    verb, rest = next(iter(words), ""), words[1:]
    if verb not in GIT_READS or any(w == x or w.startswith(f"{x}=") for w in rest for x in GIT_WRITES):
        return False
    if verb == "symbolic-ref":
        return sum(not w.startswith("-") for w in rest) == 1
    return verb not in GETS or rest[:1] != [] and rest[0] in GETS[verb]


def _hook(event: str, args: tuple) -> None:
    if not getattr(_now, "deep", 0):
        return
    if event == "open":
        path, mode, flags = args
        if isinstance(path, int) or path in (os.devnull, os.fsencode(os.devnull)) or not ((flags or 0) & WRITES or isinstance(mode, str) and set(mode) & set("wax+")):
            return
        raise Refused("a surface only draws: it may not write a file. A save is the Navigator's form (dyad/templates/surface.md)")
    if event == "subprocess.Popen":
        if git_reads(args[1], args[3]):
            return
        raise Refused("a surface only draws: it may start no process but git reading (dyad/templates/surface.md)")
    if event in EVENTS or event.startswith(FAMILIES):
        raise Refused(f"a surface only draws: {event} is not open to it (dyad/templates/surface.md)")


@contextlib.contextmanager
def drawing():
    """Nothing is written by this thread until the block ends."""
    if _hooked.acquire(blocking=False):      # taken once and kept: a hook can be added and never taken away
        sys.addaudithook(_hook)
    _now.deep = getattr(_now, "deep", 0) + 1
    try:
        yield
    finally:
        _now.deep -= 1
