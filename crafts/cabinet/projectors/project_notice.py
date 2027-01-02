#!/usr/bin/env python3
"""Notice view of the Operation Dashboard (crafts/sysarch/rules/projection.md; steward d-work #44). Kernel: Python 3.12+.
What the records say about the units taken together, apart from the tree of Units: the solos to look at, late mail and
the boxes nobody reads, charters no unit holds, and what Units leaves out. Counts and lists read by code from what
`project_units.py` collects; it advises nothing.
  project_notice.py           write this view alone to <instance>/projections/notice.html
"""
import sys
if sys.version_info < (3, 12):
    sys.exit("project_notice.py: Python 3.12+ required")
import datetime
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[3] / "dyad" / "scripts"), str(Path(__file__).resolve().parent)]
import dyadlib
import project_operation as page
import project_units as pu

VIEW = ("notice", "Notice", 90)
LOOK = pu.STATUSES[:3]                                       # the statuses a solo is listed for: every one but working
INVARIANTS = [("working-needs-no-look", lambda: "working" not in LOOK and len(LOOK) == len(pu.STATUSES) - 1)]   # crafts/syseng/rules/invariants.md
dyadlib.enforce(INVARIANTS, __name__)


def solos(units: list) -> str:
    """The solos to look at, by status, each linked to its drawer in Units."""
    out = []
    for st in LOOK:
        got = [u for u in units if u.status == st and not u.paired]
        out.append(f'<p class="s-{st}"><b class="st">{pu.MARK[st]} {len(got)} {st}</b> '
                   + (", ".join(page.link("unit-" + u.name, u.name[:-9]) for u in got) or "none") + "</p>")
    return "".join(out)


def view(root: Path, now: datetime.datetime) -> str:
    units, free, past, odd = pu.collect(root, now)
    lost, slow = pu.stranded(root, now, units), sorted((u for u in units if u.late), key=lambda u: -u.late)
    desks = pu.channel_desks(root)
    talk = [("direct message", f"{sum(u.host.startswith('cloud') for u in units)} of {len(units)} units are recorded on a host that can take one. No message is recorded, so a lost one cannot be seen here"),
            ("inbox", "late at " + ", ".join(f"{page.link('unit-' + u.name, u.name[:-9])} ({u.late})" for u in slow) if slow else "no late relay or report"),
            ("boxes nobody reads", "<br>".join(f"{page.esc(n)}: {k} late, the newest sent {page.esc(w[:10])}" for n, k, w in lost) or "none"),
            ("channels", "" if desks is None else ", ".join(page.link("unit-" + d, d) for d in desks) + " speaks for this system" if desks else "no unit of this system posts there")]
    out = [pu.STYLE, f'<p class="lead">{len(units)} units: {", ".join(f"{sum(u.status == x for u in units)} {x}" for x in pu.STATUSES)}. '
                     f'{sum(u.paired for u in units)} are paired with you, the home included.</p>',
           page.drawer("Solos to look at", str(sum(u.status in LOOK and not u.paired for u in units)), solos(units), True, "top"),
           page.drawer("How units are reaching each other", f"{sum(u.late for u in units)} late message(s) at {len(slow)} unit(s), "
                       f"{sum(k for _, k, _ in lost)} in boxes nobody reads", page.facts(talk), True, "top")]
    if free:
        out.append(page.drawer("Charters no current unit holds", str(len(free)), page.facts([(c["seat"], page.esc(c.get("domain", ""))) for c in free]), cls="top"))
    out.append(f'<p class="lead">{past} earlier holder(s) not shown in Units: not in a unit table and not seen within the attendance window.'
               + (f" {odd} presence file(s) not shown: the name is outside the unit-name form." if odd else "") + "</p>")
    return "".join(out)


def main() -> int:
    root = dyadlib.repo_root()
    now = page.as_of(root)
    out = dyadlib.instance(root) / "projections" / "notice.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    text = page.render(pu.seats().presence().system_handle(root), now, [(VIEW[0], VIEW[1], view(root, now))])
    out.write_text(text)
    print(f"ok   [project] notice: {len(text.encode())} bytes -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
