"""Where new work goes before it is planned (steward d-work #40): the record `dmc:charter-route` reads the work against
the charters' domains and its lifetime; it names six outcomes, its precedence orders each once, its default is the
question back, so work no charter or lifetime reading places is never routed unseen, and the Guide's Route item cites it."""
import json
import unittest
from pathlib import Path
PKG = Path(__file__).resolve().parents[1]
RECORD = PKG / "dmc" / "charter-route.jsonld"
GUIDE = PKG / "playbooks" / "operating-guide.md"
OUTCOMES = {"ask": "asks", "desk": "asks", "charter-unit": "settles", "home-inside": "settles",
            "propose-charter": "asks", "one-off": "settles"}
NAMES = ["a question back", "a unit under the area", "the charter's unit", "the home inside the charter", "a proposed charter",
         "an ordinary row"]

def record() -> dict:
    return json.loads(RECORD.read_text())

class CharterRouteTests(unittest.TestCase):
    def test_record_names_six_outcomes_with_their_effects(self):
        rec = record()
        self.assertEqual(rec["@id"], "urn:dyad:dmc:dyad-operator/charter-route")
        self.assertEqual(rec["identifier"], "charter-route")
        self.assertEqual({t["termCode"]: t["dyad:effect"] for t in rec["hasDefinedTerm"]}, OUTCOMES)

    def test_precedence_names_each_outcome_once_in_order(self):
        rec = record()
        order = rec["dyad:precedence"].split(":")[0]
        positions = [order.find(n) for n in NAMES]
        self.assertTrue(all(p >= 0 for p in positions), positions)
        self.assertEqual(positions, sorted(positions))
        names = {t["termCode"]: t["name"] for t in rec["hasDefinedTerm"]}
        self.assertEqual([names[c] for c in OUTCOMES], NAMES)

    def test_default_is_the_question_back(self):
        self.assertTrue(record()["dyad:default"].startswith("a question back:"))

    def test_lifetime_and_domains_are_inputs(self):
        inputs = " ".join(record()["dyad:inputs"])
        self.assertIn("lifetime", inputs)
        self.assertIn("domain", inputs)

    def test_a_stream_no_domain_covers_is_asked_as_a_charter(self):
        term = {t["termCode"]: t for t in record()["hasDefinedTerm"]}["propose-charter"]
        self.assertIn("no charter's domain covers", term["dyad:when"])
        self.assertEqual(term["dyad:effect"], "asks")

    def test_guide_route_item_cites_the_record(self):
        self.assertIn("**Before routing: which charter, and does it recur** (`dmc:charter-route`", GUIDE.read_text())
        self.assertEqual(record()["dyad:home"], "playbooks/operating-guide.md")

if __name__ == "__main__":
    unittest.main()
