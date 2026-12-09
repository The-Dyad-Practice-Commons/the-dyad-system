"""playbooks/contribute.md (the channels craft's contributor play-book; steward d-work #37): the contributor's steps
N1–N7 in the request's order; every step id the play-book cites exists in the play-book it names; every row of the
steward's table cites a step or a record, and every record it cites exists; the route's record and rule are cited; and
the rule and the two play-books it serves point back to it."""
import re, unittest
from pathlib import Path
CRAFT = Path(__file__).resolve().parents[1]
REPO = CRAFT.parents[1]
BOOK = CRAFT / "playbooks" / "contribute.md"
CITE = re.compile(r"`([a-z-]+\.md)` ((?:[A-Z]\d+[a-z]?(?:, )?)+)")


def rows(text: str, first: str) -> list[list[str]]:
    """The cells of each table row whose first cell starts with `first`."""
    return [[c.strip() for c in line.strip().strip("|").split("|")] for line in text.splitlines()
            if line.startswith("| ") and line[2:].startswith(first)]


def step_ids(play_book: Path) -> set[str]:
    """Every step id a play-book defines: a table row's first word, or a bolded list item's."""
    text = play_book.read_text()
    return set(re.findall(r"^\| ([A-Z]\d+[a-z]?) ", text, re.M)) | set(re.findall(r"^- \*\*([A-Z]\d+[a-z]?) ", text, re.M))


def cited(cell: str) -> list[tuple[str, str]]:
    return [(book, sid) for book, ids in CITE.findall(cell) for sid in ids.split(", ") if sid]


class ContributePlayBookTests(unittest.TestCase):
    def setUp(self):
        self.text = BOOK.read_text()

    def test_seven_contributor_steps_in_the_request_order(self):
        names = [r[0] for r in rows(self.text, "N")]
        self.assertEqual(names, ["N1 Join", "N2 Ring", "N3 Draft", "N4 Its operator's posting question", "N5 Post",
                                 "N6 Ring again", "N7 Follow up"])

    def test_every_cited_step_exists_in_the_play_book_it_names(self):
        pairs = [p for r in rows(self.text, "N") + rows(self.text, "serve") + rows(self.text, "comply") for p in cited(r[-1])]
        self.assertGreater(len(pairs), 20)
        for book, sid in pairs:
            with self.subTest(book=book, step=sid):
                self.assertIn(sid, step_ids(CRAFT / "playbooks" / book))

    def test_every_steward_row_cites_a_step_or_a_record_that_exists(self):
        steward = rows(self.text, "serve") + rows(self.text, "comply")
        self.assertEqual(len(steward), 10)
        records = {p.stem for p in (CRAFT / "dmc").glob("*.jsonld")} | {p.stem for p in (REPO / "dyad" / "dmc").glob("*.jsonld")}
        for r in steward:
            with self.subTest(act=r[0]):
                recs = re.findall(r"`dmc:([a-z-]+)`", r[-1])
                self.assertTrue(cited(r[-1]) or recs or "release.md" in r[-1], r[-1])
                for rec in recs:
                    self.assertIn(rec, records)
        self.assertTrue((REPO / "dyad" / "playbooks" / "release.md").is_file())

    def test_the_route_is_cited(self):
        self.assertIn("`dmc:contribution-route`", self.text)
        self.assertIn("../rules/membership.md", self.text)

    def test_the_ring_comes_only_after_the_post(self):
        n2 = rows(self.text, "N2")[0]
        self.assertIn("only after N5", n2[2])

    def test_the_rule_and_the_play_books_point_to_it(self):
        for rel in ("rules/membership.md", "playbooks/channel-member.md", "playbooks/channel-inbound.md"):
            with self.subTest(file=rel):
                self.assertIn("contribute.md", (CRAFT / rel).read_text())


if __name__ == "__main__":
    unittest.main()
