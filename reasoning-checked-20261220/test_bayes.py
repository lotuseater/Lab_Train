"""Small synthetic fixtures for the worked-v2 lights verifier."""
import unittest
from fractions import Fraction

from bayes import core_key, verify


PROMPT = (
    "A museum records signals from a display. "
    "Each light is drawn independently given the lights named in its rule. "
    "Coral lights in 6 of 8 cases. "
    "When Coral is dark, Violet lights in 1 of 8 cases. "
    "When Coral is lit, Violet lights in 5 of 8 cases. "
    "When Violet is dark, Blue lights in 4 of 8 cases. "
    "When Violet is lit, Blue lights in 2 of 8 cases. "
    "The report says Violet is lit. What is the chance that Coral is lit?"
)
ANSWER = """lit Coral=lit:6 Violet=lit:5 = 6*5 = 30
Σlit = 30
dark Coral=dark:2 Violet=lit:1 = 2*1 = 2
Σdark = 2
P = 30/(30+2) = 15/16
8P = 15/2 = 7+1/2, 2*1>=2
8"""


class BayesCheck(unittest.TestCase):
    def test_exact_tie_and_mutations(self):
        self.assertEqual(verify(dict(prompt=PROMPT, answer=ANSWER)), Fraction(15, 16))
        for old, new in [("6*5", "5*6"), ("15/16", "14/16"), (">=", "<"), ("\n8", "\n7")]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                verify(dict(prompt=PROMPT, answer=ANSWER.replace(old, new)))

    def test_incomplete_duplicate_and_impossible(self):
        clause = "When Coral is dark, Violet lights in 1 of 8 cases. "
        for p in (PROMPT.replace(clause, ""), PROMPT.replace(clause, clause * 2),
                  PROMPT.replace("in 1 of", "in 0 of").replace("in 5 of", "in 0 of")):
            with self.subTest(prompt=p), self.assertRaises(ValueError):
                verify(dict(prompt=p, answer=ANSWER))

    def test_renaming_descendants_and_query(self):
        key = core_key(PROMPT)
        variant = PROMPT.replace("Coral", "Amber").replace("in 4 of", "in 0 of")
        self.assertEqual(core_key(variant), key)
        self.assertNotEqual(core_key(PROMPT.replace("in 5 of", "in 4 of")), key)
        self.assertNotEqual(core_key(PROMPT.replace("says Violet is lit", "says Violet is dark")), key)
        self.assertNotEqual(core_key(PROMPT.replace("that Coral", "that Blue")), key)

    def test_collider_parent_order_and_hidden_sum(self):
        prefix = PROMPT.split("When")[0] + "Blue lights in 4 of 8 cases. "

        def collider(swap):
            clauses = []
            for coral, blue, rate in [("lit", "lit", 6), ("lit", "dark", 2),
                                      ("dark", "lit", 1), ("dark", "dark", 7)]:
                pair = [f"Coral is {coral}", f"Blue is {blue}"]
                when = " and ".join(reversed(pair) if swap else pair)
                clauses.append(f"When {when}, Violet lights in {rate} of 8 cases. ")
            return prefix + "".join(clauses) + "The report says Violet is lit. What is the chance that Coral is lit?"

        self.assertEqual(core_key(collider(False)), core_key(collider(True)))
        answer = """lit Blue=lit:4 Coral=lit:6 Violet=lit:6 = 4*6*6 = 144
lit Blue=dark:4 Coral=lit:6 Violet=lit:2 = 4*6*2 = 48
Σlit = 144+48 = 192
dark Blue=lit:4 Coral=dark:2 Violet=lit:1 = 4*2*1 = 8
dark Blue=dark:4 Coral=dark:2 Violet=lit:7 = 4*2*7 = 56
Σdark = 8+56 = 64
P = 192/(192+64) = 3/4
8P = 6
6"""
        self.assertEqual(verify(dict(prompt=collider(True), answer=answer)), Fraction(3, 4))


if __name__ == "__main__":
    unittest.main()
