"""dmc/contribution-route.jsonld (the channels craft's contribution route; steward d-work #34): the record loads through
the core's DMC store reader; its four outcomes in the stated precedence, the default `return the missing part`; a
back-port is applied only with every commit fetchable and signed off, the author kept and the steward's trailers added,
never a `Signed-off-by:` written for the operator; the back-port channel's own record requires the same sign-off; and
the rule and the play-book step that carry it cite it."""
import json, sys, unittest
from pathlib import Path
CRAFT = Path(__file__).resolve().parents[1]
REPO = CRAFT.parents[1]
sys.path.insert(0, str(REPO / "dyad" / "scripts"))
import dyadlib
dmc = dyadlib.load_module(REPO / "dyad" / "guards" / "agent" / "dmc.py", "channels_test_dmc")
RECORD = CRAFT / "dmc" / "contribution-route.jsonld"
BACKPORT = CRAFT / "dmc" / "backport-post.jsonld"


class ContributionRouteRecordTests(unittest.TestCase):
    def setUp(self):
        self.rec = json.loads(RECORD.read_text())
        self.out = {t["termCode"]: t for t in self.rec["hasDefinedTerm"]}

    def test_the_record_is_found_by_the_dmc_store_reader(self):
        paths = [p.resolve() for _, p, _ in dmc.records(REPO)]
        self.assertIn(RECORD.resolve(), paths)
        self.assertEqual(self.rec["@id"], "urn:dyad:dmc:channels/contribution-route")

    def test_four_outcomes_in_the_stated_precedence_and_the_default(self):
        self.assertEqual(list(self.out), ["refuse", "return-missing", "implement", "apply"])
        prec = self.rec["dyad:precedence"]
        names = [self.out[c]["name"] for c in self.out]
        self.assertEqual(sorted(names, key=prec.index), names)
        self.assertEqual(self.rec["dyad:default"], self.out["return-missing"]["name"])

    def test_apply_needs_a_fetchable_signed_off_commit_and_keeps_the_author(self):
        a = self.out["apply"]
        self.assertIn("public bound repository", a["dyad:when"])
        self.assertIn("Signed-off-by:", a["dyad:when"])
        self.assertIn("licence release", a["dyad:when"])
        for trailer in ("keeping its author", "Link:", "Steward-d-work:", "Tested-by:", "separate commits after"):
            self.assertIn(trailer, a["dyad:then"])
        self.assertIn("Signed-off-by:", self.out["return-missing"]["dyad:when"])

    def test_one_merge_point_and_no_sign_off_for_the_operator(self):
        d = self.rec["description"]
        self.assertIn("no member pushes to the reference", d)
        self.assertIn("never writes a Signed-off-by: for the operator", d)
        self.assertIn("done-Y", d)
        self.assertIn("deferred", d)

    def test_the_backport_channel_requires_the_sign_off(self):
        bp = {t["termCode"]: t for t in json.loads(BACKPORT.read_text())["hasDefinedTerm"]}
        self.assertEqual(list(bp), ["fits", "other-channel", "missing-part"])
        for code in ("fits", "missing-part"):
            self.assertIn("Signed-off-by:", bp[code]["dyad:when"])
            self.assertIn("public bound repository", bp[code]["dyad:when"])

    def test_the_rule_and_the_play_book_step_cite_the_record(self):
        rule = (CRAFT / "rules" / "membership.md").read_text()
        self.assertIn("## 5. How a contribution lands", rule)
        self.assertIn("dmc:contribution-route", rule)
        inbound = (CRAFT / "playbooks" / "channel-inbound.md").read_text()
        i8 = next(l for l in inbound.splitlines() if l.startswith("| I8 "))
        self.assertIn("dmc:contribution-route", i8)


if __name__ == "__main__":
    unittest.main()
