import unittest
from build import build
from strata import annotations,literal
from score import summarize,exact,compare
class StrataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=build();cls.test=[r for r in cls.rows if r["split"]=="test"]
        cls.gold={r["id"]:r["answer"] for r in cls.test}
    def test_group_coverage(self):
        self.assertEqual(set(annotations()),{r["group_id"] for r in self.rows})
    def test_test_breakdown(self):
        s=summarize(self.test,exact(self.test,self.gold))
        self.assertEqual(s["stratified"]["answer_mode"]["explicit"],dict(correct=36,total=36,groups=3))
        self.assertEqual(s["stratified"]["answer_mode"]["derived"],dict(correct=144,total=144,groups=12))
        self.assertEqual(s["stratified"]["mode_x_literal"]["derived/literal"],dict(correct=72,total=72,groups=6))
        self.assertEqual(s["stratified_world_pairs"]["answer_mode"]["derived"]["changed"],dict(correct=48,total=48))
    def test_copy_proxy_diff(self):
        p={r["id"]:r["answer"] if literal(r) else "" for r in self.test}
        s=compare(self.test,self.gold,p,100)
        self.assertEqual(s["after"]["overall"]["correct"],108)
        self.assertEqual(s["after"]["stratified"]["answer_mode"]["derived"]["correct"],72)
        self.assertEqual(s["stratified_group_delta"]["answer_mode"]["derived"]["macro_delta"],-.5)
        self.assertEqual(s["stratified_group_delta"]["answer_mode"]["explicit"]["macro_delta"],0)
if __name__=="__main__":unittest.main()
