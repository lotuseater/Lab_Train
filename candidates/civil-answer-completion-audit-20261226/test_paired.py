"""Independent expected paired outcomes and frozen receipt validation."""
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from audit import ROOT, Panel
from paired import upper_binomial, transition, manifest, check_pair, compare, verify_pair_sources
from pair_controls import write_receipt
from pair_diagnostics import run

class Paired(unittest.TestCase):
    def test_source_pins(self):
        verify_pair_sources()

    def test_exact_bound(self):
        for alpha in (.05,.005):
            self.assertAlmostEqual(upper_binomial(0,15,alpha),1-alpha**(1/15))
            self.assertAlmostEqual(upper_binomial(1,2,alpha),math.sqrt(1-alpha))
            self.assertEqual(upper_binomial(2,2,alpha),1.)
            for n in (1,2,8,15,40,104):
                vals=[upper_binomial(k,n,alpha) for k in range(n+1)]
                self.assertTrue(all(a<=b for a,b in zip(vals,vals[1:])))
                # Direct enumeration of noncoverage, independent of root search.
                for p in (0,.001,.01,.025,.05,.1,.2,.37,.5,.72,.9,.99,1):
                    lost=sum(math.comb(n,k)*p**k*(1-p)**(n-k) for k,u in enumerate(vals) if u<p)
                    self.assertLessEqual(lost,alpha+1e-10)
        self.assertGreater(upper_binomial(0,58,.05),.05)
        self.assertLessEqual(upper_binomial(0,59,.05),.05)
        self.assertGreater(upper_binomial(0,103,.005),.05)
        self.assertLessEqual(upper_binomial(0,104,.005),.05)

    def test_invalid_bound(self):
        for k,n,a in ((-1,4,.05),(5,4,.05),(0,0,.05),(0,4,0),(0,4,1),(True,4,.05)):
            with self.assertRaises(ValueError):
                upper_binomial(k,n,a)

    def test_row_moves_track_regression_even_at_equal_score(self):
        self.assertEqual(transition([True,False,True,False],[False,True,True,False]),
                         {"both_correct":1,"both_incorrect":1,"improved":1,"regressed":1,"before":2,"after":2,"total":4})
        for a,b in (([],[]),([True],[]),([1],[True])):
            with self.assertRaises(ValueError):
                transition(a,b)

    def test_group_overlap_and_missing_ids(self):
        rs=[dict(id=i,group_id=g,language=l) for i,g,l in
            (("a","x","uk"),("b","x","en"),("c","y","uk"),("d","y","en"))]
        def arm(values):
            return {r["id"]:dict(k=v,content="single",finish_reason="eos",tail="none") for r,v in zip(rs,values)}
        a=arm([True,False,False,True]);b=arm([False,True,True,True])
        q=compare(rs,a,b,["k"])["metrics"]["k"]
        self.assertEqual((q["rows"]["improved"],q["rows"]["regressed"]),(2,1))
        g=q["authored_groups"]
        self.assertEqual((g["groups"],g["any_regression"],g["any_improvement"],g["both_gain_and_regression"]),(2,1,2,1))
        self.assertEqual(g["all_rows_correct_transition"]["improved"],1)
        self.assertAlmostEqual(g["group_macro_delta"],.25)
        with self.assertRaises(ValueError):
            compare(rs,a,{k:v for k,v in b.items() if k!="a"},["k"])

    def test_receipt_validation(self):
        # The manifest asserts provenance; raw bytes and fixed panel are verified.
        with tempfile.TemporaryDirectory() as d:
            d=Path(d)
            a,ma=write_receipt(d,"before",[("x","five","eos")],"retention","test")
            b,mb=write_receipt(d,"after",[("x","five","length")],"retention","test")
            aa=manifest(ma,a,"retention","test");bb=manifest(mb,b,"retention","test")
            check_pair(aa,bb)
            for field,val in (("max_new_tokens",64),("decode_seed",1),
                              ("prompt_format_sha256","5"*64),("runner_revision","other"),
                              ("tokenizer_sha256","6"*64),("decode_config_sha256","7"*64),
                              ("evidence_kind","runner_reported")):
                with self.assertRaises(ValueError):
                    check_pair(aa,{**bb,field:val})
            with self.assertRaises(ValueError):
                check_pair(aa,{**bb,"arm":"before"})
            for field,val in (("dataset_sha256","8"*64),("raw_sha256","9"*64),
                              ("split","dev"),("max_new_tokens",True),("decode_seed",-1)):
                mb.write_text(json.dumps({**bb,field:val}))
                with self.assertRaises(ValueError):
                    manifest(mb,b,"retention","test")
            mb.write_text(json.dumps(bb));b.write_text("tampered")
            with self.assertRaises(ValueError):
                manifest(mb,b,"retention","test")

    def test_full_synthetic_regression_receipt(self):
        stored=json.loads((ROOT/"PAIR-DIAGNOSTICS.json").read_text())
        self.assertEqual(run(),stored)
        self.assertEqual(sum(q["synthetic_outputs"] for q in stored["panels"].values()),10000)

if __name__=="__main__":
    unittest.main()
