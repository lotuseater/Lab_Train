import unittest

from probability import NEW_QUESTION, OLD_QUESTION, core_key, verify


def row(family, prompt, answer, lang="en"):
    return dict(topic="probability", family=family, prompt=prompt, answer=answer, lang=lang)


def symbolic(number, question, steps, answer):
    return row(f"mt-P{number}", question + "\nAnswer: ?", steps + "\nAnswer: " + answer)


CONDITION = row(
    "chance-conditioning",
    "Посилка надходить із крамниці A з імовірністю 3/5 або з крамниці B з імовірністю 2/5. "
    "У крамниці A в папір загортають 75% посилок, у B — 25%. " + OLD_QUESTION,
    "Початкове відношення шансів 3:2 множимо на 3. Шукана ймовірність — 9/(9 + 2) = 9/11.", "uk")

CASES = (
    CONDITION,
    row("chance-expectation", "A delivery takes 2 minutes with probability 2/3 and 5 minutes otherwise. "
        "What is its expected duration, and is that a possible single delivery time?",
        "(2 × 2 + 5)/3 = 3 minutes. No, the mean lies strictly between the two possible times."),
    row("chance-independence", "A spinner has 8 equal sectors, 2 marked. "
        "In three independent spins, what is the probability of at least one marked result?",
        "Each spin misses with probability 6/8. Subtract three misses from certainty to get 1 − (6/8)³ = 37/64."),
    row("chance-without-replacement", "Of 5 cards, 2 are green and 3 blue. Draw two uniformly without replacement. "
        "What is the chance of different colours?",
        "There are 6 mixed pairs among C(5,2) = 10 equally likely pairs. The probability is 3/5."),
    symbolic(1, "Assume all outcomes in the sample space are equally likely. Omega={1,...,8}; E={1,...,2}; P(E)=?",
             "2 / 8 = 1/4", "1/4"),
    symbolic(2, "C(5,1) * 15 = ?", "C(5,1) = 5; 5 * 15 = 75.", "75"),
    symbolic(3, "urn: A=1; B=6; replacement=0; P(A_1 & A_2)=?", "1 / 7 * 0 / 6 = 0", "0"),
    symbolic(4, "X=(2,8); counts=(2,4); E[X]=?", "(2 * 2 + 8 * 4) / (2 + 4) = 6", "6"),
    symbolic(5, "N(H & E)=2; N(~H & E)=4; N(H & ~E)=7; N(~H & ~E)=9; P(H|E)=?", "2 / (2 + 4) = 1/3", "1/3"),
    symbolic(6, "X~Binomial(n=3,p=1/2); P(X=0)=?", "C(3,0) * (1/2)^0 * (1/2)^3 = 1/8.", "1/8"),
)


class ProbabilityTest(unittest.TestCase):
    def test_full_solutions(self):
        for case in CASES:
            with self.subTest(family=case["family"]):
                verify(case)
                self.assertEqual(core_key(case)[0], case["family"])
                text = case["answer"]
                digit = next(i for i, c in enumerate(text) if c.isdigit())
                for answer in (text[:-1] + "?", text[:digit] + "99" + text[digit+1:]):
                    with self.assertRaises(ValueError):
                        verify(dict(case, answer=answer))
                with self.assertRaises(ValueError):
                    verify(dict(case, prompt=case["prompt"] + " Additional condition."))

    def test_reject_inconsistent_data(self):
        for case, old, new in [(CONDITION, "2/5", "3/5"), (CASES[1], "5 minutes", "2 minutes"),
                               (CASES[2], "2 marked", "9 marked"), (CASES[3], "5 cards", "6 cards"),
                               (CASES[6], "replacement=0", "replacement=1"), (CASES[9], "1/2", "1/0")]:
            with self.subTest(family=case["family"]), self.assertRaises(ValueError):
                core_key(dict(case, prompt=case["prompt"].replace(old, new)))

    def test_bilingual_scale_and_clarification(self):
        clarified = dict(CONDITION, prompt=CONDITION["prompt"].replace(OLD_QUESTION, NEW_QUESTION))
        english = row("chance-conditioning", "A parcel comes from shop A with probability 12/20, otherwise from B. "
                      "A uses paper wrapping 75% of the time and B 25%. Given paper, what is the probability it came from A?",
                      "Weight the prior odds 12:8 by the likelihood ratio 3. The posterior is 36/(36 + 8) = 9/11.")
        for case in (CONDITION, clarified, english):
            verify(case)
            self.assertEqual(core_key(case), ("chance-conditioning", 3, 2))

    def test_calculation_equivalence_not_same_result(self):
        a = symbolic(2, "C(5,4) * 15 = ?", "C(5,4) = 5; 5 * 15 = 75.", "75")
        b = symbolic(2, "C(3,1) * 25 = ?", "C(3,1) = 3; 3 * 25 = 75.", "75")
        self.assertEqual(core_key(CASES[5]), core_key(a))
        self.assertNotEqual(core_key(a), core_key(b))
        c = symbolic(4, "X=(8,2); counts=(2,1); E[X]=?", "(8 * 2 + 2 * 1) / (2 + 1) = 6", "6")
        self.assertEqual(core_key(c), core_key(CASES[7]))

    def test_conditioning_keeps_only_relevant_odds(self):
        a = symbolic(5, "N(H & E)=3; N(~H & E)=6; N(H & ~E)=2; N(~H & ~E)=4; P(H|E)=?",
                     "3 / (3 + 6) = 1/3", "1/3")
        verify(a)
        self.assertEqual(core_key(CASES[8]), core_key(a))

    def test_unknown_shapes(self):
        for case in [None, {}, dict(CONDITION, family="new"), dict(CONDITION, lang="en"),
                     dict(CONDITION, prompt=None), dict(CONDITION, answer=None)]:
            with self.assertRaises(ValueError):
                verify(case)


if __name__ == "__main__":
    unittest.main()
