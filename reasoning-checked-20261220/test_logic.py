import unittest

from logic import verify


def case(family, prompt, answer):
    return dict(family=family, prompt=prompt, answer=answer, lang="en")


class LogicTests(unittest.TestCase):
    def reject_mutation(self, row, old, new):
        verify(row)
        self.assertIn(old, row["answer"])
        with self.assertRaises(ValueError):
            verify(dict(row, answer=row["answer"].replace(old, new)))

    def test_wrong_truth_table_same_count(self):
        row = case("mt-L1", "A,B,C in {0,1}^3; #((A & B)=1)=?\nAnswer: ?",
                   "Check all 8 assignments (A,B,C). Satisfying: 110, 111.\nAnswer: 2")
        self.reject_mutation(row, "110", "101")
        self.reject_mutation(row, "Answer: 2", "Answer: 3")

    def test_invalid_counterexample(self):
        self.reject_mutation(case("mt-L2", "(A -> B) <=> B; equivalent=? {0,1}\nAnswer: ?",
                                  "Counterexample (A,B,C)=000: 1 != 0.\nAnswer: 0"), "000", "100")

    def test_nonempty_sets(self):
        self.reject_mutation(case("mt-L3", "A,B,C != empty; none(A,B); all(B,C); |= none(A,C) ? {0,1}\nAnswer: ?",
                                  "Counterexample: A={1}; B={2}; C={1,2}. The premises hold and the conclusion is false.\nAnswer: 0"),
                             "C={1,2}", "C={2}")

    def test_vacuous_entailment(self):
        self.reject_mutation(case("mt-L4", "A; ~(A); |= B ? {0,1}\nAnswer: ?",
                                  "Among all 8 assignments, none makes the premises true and the conclusion false.\nAnswer: 1"),
                             "Answer: 1", "Answer: 0")

    def test_wrong_intermediate(self):
        self.reject_mutation(case("mt-L5", "S(n)=n*(2*6+(n-1)*1)/2; k=18; S(k+1)-S(k)=?\nAnswer: ?",
                                  "S(k+1) - S(k) = 6 + 18 * 1 = 24\nAnswer: 24"), "18", "19")

    def test_invalid_witness(self):
        self.reject_mutation(case("mt-L6", "SAT{(~A | ~B); (A)}=? {0,1}\nAnswer: ?",
                                  "Witness (A,B,C)=100. All clauses are true.\nAnswer: 1"), "100", "111")

    def test_wrong_line_reference(self):
        self.reject_mutation(case("skills-logic-02", "Derive A400.\n1. A100\n2. A100 → A200\n3. A200 → A400\n4. A500",
                                  "5. A200 (1, 2).\n6. A400 (5, 3)."), "(5, 3)", "(4, 3)")

    def test_unsupported(self):
        with self.assertRaises(ValueError):
            verify(case("fld", "facts", "proof"))
