"""record_forms.py: a typed record's type and view as controls, and a form sent back as changes: a field closed by either is no control
and is named when it is sent; only what was typed over is a change; a list is its lines; a reason stands at its field; every value is escaped."""
import datetime, sys, unittest
from pathlib import Path
PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG / "scripts"))
import dyadlib
import record_forms as rf
fx = dyadlib.load_module(Path(__file__).with_name("test_typed_records.py"), "record_forms_fixture")


class FormTests(fx.Base):
    def setUp(self):
        super().setUp(); self.put("record-view/v.toml", fx.VIEW); self.types = rf.lib.load(self.root)[0]; self.t = self.types["garden-plot"]; self.v = rf.lib.load_views(self.root)[0]["v"]
    def test_open_by_the_type_and_the_view(self):
        opens = lambda v: {f.name for f in rf.shown(self.t, v) if rf.is_open(f)}
        self.assertLess(opens(self.v), opens(None)); self.assertEqual(opens(self.v), {"watered", "remarks"}); self.assertFalse(opens(None) & {"id", "type", "created", "updated", "by", "source", "size"})
    def test_only_what_was_typed_over_is_a_change(self):
        now = {"title": "Bed", "tools": ["a, b", "c"], "sown": datetime.date(2027, 1, 1), "remarks": "one\ntwo", "watered": True}; fields = rf.shown(self.t, None); by = {f.name: f for f in fields}
        sent = {f"f.{k}": rf.words(by[k], v).replace("\n", "\r\n") for k, v in now.items()} | {f"was.{k}": rf.words(by[k], v) for k, v in now.items()}
        self.assertEqual(rf.changes(fields, sent, now), ({}, [])); self.assertEqual(rf.changes(fields, sent, {**now, "title": "Theirs"}), ({}, []))      # untouched, so another's change stays
        self.assertEqual(rf.changes(fields, sent | {"f.tools": "a, b\r\n\r\n d \r\n", "f.sown": ""}, now), ({"tools": ["a, b", "d"], "sown": ""}, []))
        self.assertEqual(rf.changes(rf.shown(self.t, self.v), {"f.title": "x", "f.watered": "no", "f.zz": "1"}, now), ({"watered": "no"}, ["title", "zz"]))
    def test_reasons_stand_at_their_field(self):
        at, rest = rf.by_field(["`soil` is not one of its choices (clay)", "the status cannot move from a to b", "this clone is not on main", "`gone` is x"], {"soil", "status"})
        self.assertEqual((set(at), rest), ({"soil", "status"}, ["this clone is not on main", "`gone` is x"]))
    def test_each_kind_is_a_control_and_every_value_is_text(self):
        evil = '</textarea><script>alert(1)</script>"\'&'
        for f in self.t.fields:
            if f.kind not in rf.NO_CONTROL:
                t = rf.control(f, evil, evil, [evil], rf.picks(self.t, f, {"status": "empty"}), evil); self.assertNotIn("<script", t); self.assertEqual(t.count("</textarea>"), t.count("<textarea")); self.assertIn(f'name="f.{f.name}"', t); self.assertIn("aria-invalid", t)
        self.assertEqual(rf.picks(self.t, next(f for f in self.t.fields if f.name == "status"), {"status": "empty"}), ("empty", "planted")); self.assertNotIn("by", {f.name for f in rf.asked(self.t)}); self.assertTrue(rf.asked(self.t)[0].required)
        self.assertIn(">\n\nx</textarea>", rf.control(next(f for f in self.t.fields if f.name == "remarks"), "\nx", None, []))


if __name__ == "__main__":
    unittest.main()
