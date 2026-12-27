import contextlib
import io
import unittest
from pathlib import Path

from citequill import check
from citequill.check import is_claim
from citequill.cli import load_sources, main
from citequill.text import numbers, sentences

EXAMPLES = Path(__file__).parent.parent / "examples"
SOURCE = "The bridge opened in 1932. It carries 160,000 cars a day. Tolls fell by 12.4% last year."


def verdict(claim, source=SOURCE):
    return check(claim, {"s": source}).findings[0].verdict


class Text(unittest.TestCase):
    def test_sentences_survive_abbreviations_and_decimals(self):
        text = "Dr. Lee paid $3.50. It was e.g. Fine."
        self.assertEqual(sentences(text), ["Dr. Lee paid $3.50.", "It was e.g. Fine."])

    def test_markdown_is_removed(self):
        text = "# Title\n\n- **Bold** [link](http://x.io/9)\n- two\n\n```\ncode 5\n```"
        self.assertEqual(sentences(text), ["Bold link", "two"])

    def test_numbers_are_normalised(self):
        found = [(n.value, n.kind) for n in numbers("1,200 people, $2.4 million, $5k, 12 percent, 7%, three, 800m")]
        self.assertEqual(found, [(1200, ""), (2.4e6, "$"), (5000, "$"), (12, "%"), (7, "%"), (3, ""), (800, "")])

    def test_rounding(self):
        def one(text):
            return numbers(text)[0]

        self.assertTrue(one("12%").matches(one("12.4%")))
        self.assertTrue(one("$2.4 million").matches(one("$2,380,000")))
        self.assertFalse(one("13%").matches(one("12.4%")))
        self.assertFalse(one("12").matches(one("12%")))
        self.assertFalse(one("1932").matches(one("1933")))


class Claims(unittest.TestCase):
    def test_what_counts_as_a_claim(self):
        self.assertTrue(is_claim("Sales rose 5% in spring."))
        self.assertTrue(is_claim("The office moved to Berlin."))
        self.assertFalse(is_claim("Is it worth the money for 5 people?"))
        self.assertFalse(is_claim("Let us take a look."))


class Verdicts(unittest.TestCase):
    def test_supported(self):
        self.assertEqual(verdict("The bridge opened in 1932."), "supported")
        self.assertEqual(verdict("Tolls fell by 12% last year."), "supported")

    def test_wrong_number_is_a_conflict(self):
        finding = check("The bridge opened in 1936.", {"s": SOURCE}).findings[0]
        self.assertEqual(finding.verdict, "conflict")
        self.assertIn("1936", finding.reason)
        self.assertIn("1932", finding.reason)

    def test_flipped_negation_is_a_conflict(self):
        self.assertEqual(verdict("The drug does not reduce pain.", "The drug does reduce pain."), "conflict")

    def test_unrelated_claim_is_unsupported(self):
        self.assertEqual(verdict("Whales sleep 9 hours."), "unsupported")

    def test_no_sources_support_nothing(self):
        self.assertEqual(check("Whales sleep 9 hours.", {}).support, 0)

    def test_fact_split_over_two_sentences(self):
        self.assertEqual(verdict("The bridge carries 160,000 cars a day."), "supported")


class Example(unittest.TestCase):
    def test_planted_errors_are_found(self):
        report = check((EXAMPLES / "article.md").read_text(), load_sources([EXAMPLES / "sources"]))
        found = {f.claim.split()[0] + " " + f.claim.split()[1]: f.verdict for f in report.findings}
        self.assertEqual(found, {
            "The Harbour": "supported", "It found": "conflict", "Remote staff": "supported",
            "The survey": "conflict", "Small companies": "supported", "Remote teams": "unsupported",
        })

    def test_exit_codes(self):
        paths = [str(EXAMPLES / "article.md"), str(EXAMPLES / "sources"), "--json"]
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(paths), 0)
            self.assertEqual(main([*paths, "--min-support", "0.4"]), 1)


if __name__ == "__main__":
    unittest.main()
