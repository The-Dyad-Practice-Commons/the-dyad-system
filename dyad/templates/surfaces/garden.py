#!/usr/bin/env python3
"""An example surface: every bed of the garden as a card, what needs water first. It draws the records of the example type
`garden-plot` (dyad/templates/records/). What a surface is given and may call: dyad/templates/surface.md."""
import dyadlib
import project_operation as page
import typed_records as records

VIEW = ("garden", "Garden", 40)
INVARIANTS = [("its-key-is-one-word", lambda: VIEW[0].isalpha())]       # a check every file the core ships has; yours needs none
dyadlib.enforce(INVARIANTS, __name__)

STYLE = """<style>.beds{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px}
.bed{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px}.dry{border-color:var(--silent)}</style>"""
SCRIPT = """document.getElementById('dry-only').addEventListener('change',e=>document.querySelectorAll('.bed:not(.dry)').forEach(x=>x.hidden=e.target.checked))"""


def view(root, now):
    types, got, _ = records.load(root)
    beds = [r for r in got.values() if r.type == "garden-plot" and r.fields.get("status") != "archived"]
    if not beds:
        return ""                                                # a surface with nothing to show has no tab on the dashboard
    beds.sort(key=lambda r: (r.fields.get("watered", False), records.text_of(r.fields.get("title"))))
    cards = []
    for r in beds:
        dry = not r.fields.get("watered", False)
        facts = [("grows", page.esc(records.text_of(r.fields.get("crop")))), ("sown", page.esc(records.text_of(r.fields.get("sown"))))]
        cards.append(f'<div class="bed{" dry" if dry else ""}"><b>{page.link("record-" + r.id, records.text_of(r.fields.get("title")))}</b>'
                     f'{page.facts(facts)}<p>{"needs water" if dry else "watered"} · {page.link("edit-" + r.id, "Edit")}</p></div>')
    return (STYLE + '<p><label><input type="checkbox" id="dry-only"> Only the dry ones</label></p>'
            + f'<div class="beds">{"".join(cards)}</div><script>' + SCRIPT + "</script>")
