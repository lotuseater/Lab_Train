import unittest,json
from replay import *
from audit import audit
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.rows=load_dev()
    def test_dev_replay(self):
        self.assertEqual(len(self.rows),288)
        self.assertEqual(Counter(closure(l.facts) for _,_,l in self.rows),{"S":72,"R":72,"C":24,"U":120})
    def test_alternative(self):
        for _,_,l in self.rows:
            minima=minimal_witnesses(l.facts)
            for s in minima:
                v=evaluate(l,json.dumps(answer(s)))
                self.assertTrue(v["witness_joint"])
                self.assertEqual(v["joint"],s==l.facts)
                self.assertEqual(v["present_witness"],closure(l.facts)!="U")
    def test_absence(self):
        for _,_,l in self.rows:
            v=evaluate(l,json.dumps(answer(frozenset(),closure(l.facts))))
            self.assertFalse(v["present_witness"])
            if closure(l.facts)=="U":
                self.assertTrue(v["witness_joint"])
                self.assertTrue(v["absence_requires_replay"])
            else:self.assertFalse(v["witness_joint"])
    def test_fail_closed(self):
        for p,k,l in self.rows:
            q=p["prompt"];x=q.splitlines()
            for bad in (q.replace("10:00","08:00"),q.replace("11:00","10:00"),q.replace("12:00","13:00") if k["language"]=="uk" else q.replace("At noon","At dusk"),"\n".join(x[:1]+["changed rule"]+x[2:])):
                with self.assertRaises(ValueError):replay(bad)
    def test_false_atoms_and_strict(self):
        for _,_,l in self.rows:
            g=closure(l.facts)
            v=evaluate(l,json.dumps(answer(l.facts|{("p1",l.relay)},g)))
            self.assertTrue(v["final"]);self.assertFalse(v["witness_joint"])
            raw=json.dumps(answer(l.facts))
            for bad in (raw+"\nS",raw[:-1]+',"status":"S"}',"null","[]",raw.replace('"status":','"status":"S","status":')):
                self.assertFalse(evaluate(l,bad)["valid"])
    def test_prediction_coverage(self):
        good=[dict(id=p["id"],raw=json.dumps(answer(l.facts))) for p,k,l in self.rows]
        self.assertEqual(score_predictions(self.rows,good)["total"]["joint"],288)
        for bad in (good[:-1],good+[good[0]]):
            with self.assertRaises(ValueError):score_predictions(self.rows,bad)
    def test_exhaustive(self):
        a=audit();c=a["controls"];n=a["enumeration"]
        self.assertEqual(n["source_relabelings"],288*24)
        self.assertEqual(n["multi_minimal"],24)
        self.assertEqual(c["minimal"]["witness_joint"],288)
        self.assertEqual(c["relay"]["witness_joint"],0)
        self.assertEqual(c["wrong_status"]["exact"],288)
        self.assertEqual(c["wrong_status"]["witness_joint"],0)
if __name__=="__main__":unittest.main()
