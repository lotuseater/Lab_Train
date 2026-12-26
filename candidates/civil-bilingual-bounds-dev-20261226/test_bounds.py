import unittest,copy,subprocess,sys,json
from itertools import product
from bounds import Panel,STATUS,interval,pair_interval,diff_interval,report,compare,sample_pairs,rating_summary,select_packet
class FormulaTests(unittest.TestCase):
    def test_all_status_and_transition_envelopes(self):
        pairs=list(product(STATUS,repeat=2))
        poss=lambda s:range(interval(s)[0],interval(s)[1]+1)
        def outcomes(pair):return [x*y for x,y in product(*map(poss,pair))]
        for u,e in pairs:
            v=outcomes((u,e));self.assertEqual(pair_interval(u,e),(min(v),max(v)))
        for b,a in product(pairs,repeat=2):
            x=[j-i for i,j in product(outcomes(b),outcomes(a))]
            self.assertEqual(diff_interval(pair_interval(*b),pair_interval(*a)),(min(x),max(x)))
    def test_rule_panel_frozen_exact_and_unmapped(self):
        # Separate process because #205 deliberately requires one panel/process.
        code="""from bounds import Panel,report,compare
p=Panel('rule');g={r['id']:r['answer'] for r in p.rows}
v={r['id']:('nevidomo' if r['language']=='uk' and r['answer']=='невідомо' else r['answer']) for r in p.rows}
a=report(p,v)['overall'];assert a['semantic_both_correct_interval']==[96,112];assert a['adjudicable_both']==96
assert a['by_language']['uk']['unmapped']==16
assert compare(p,g,v)['difference_both_correct_interval']==[-16,0]
w={r['id']:('ні' if r['language']=='uk' and r['answer']!='ні' else 'так' if r['language']=='uk' else 'no' if r['answer']!='no' else 'yes') for r in p.rows}
assert report(p,w)['overall']['semantic_both_correct_interval']==[0,0]
"""
        subprocess.run([sys.executable,"-c",code],check=True)
class QuantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p=Panel("quant");cls.g={r["id"]:r["answer"] for r in cls.p.rows}
        cls.u={r["id"]:("unmapped prose" if r["language"]=="uk" else r["answer"]) for r in cls.p.rows}
        cls.key=bytes(range(32))
    def test_asymmetric_coverage(self):
        q=report(self.p,self.u)["overall"]
        self.assertEqual(q["semantic_both_correct_interval"],[0,48])
        self.assertEqual(q["adjudicable_both"],0)
        self.assertEqual(q["by_language"]["uk"]["mapped"],0)
        self.assertEqual(q["by_language"]["en"]["mapped"],48)
    def test_delta_and_complete(self):
        q=compare(self.p,self.g,self.u)
        self.assertEqual(q["difference_both_correct_interval"],[-48,0])
        x=self.g.copy();x.pop(next(iter(x)))
        with self.assertRaises(ValueError):report(self.p,x)
    def test_sampling(self):
        m=sample_pairs(self.p,self.g,self.u,self.key,2)
        self.assertEqual(m,sample_pairs(self.p,self.g,self.u,self.key,2))
        self.assertEqual(sum(x["population_pairs"] for x in m["strata"]),48)
        self.assertEqual(sum(x["sample_pairs"] for x in m["strata"]),m["sample_pairs"])
        seen=set()
        for s in m["strata"]:
            self.assertEqual(s["inclusion_fraction"],s["sample_pairs"]/s["population_pairs"])
            self.assertLessEqual(s["sample_pairs"],2)
            for pair in s["selected"]:
                for l in ("uk","en"):
                    self.assertNotIn(pair[l],seen);seen.add(pair[l]);self.assertIn(pair[l],self.g)
        with self.assertRaises(ValueError):sample_pairs(self.p,self.g,self.u,b"bad",1)
        with self.assertRaises(ValueError):sample_pairs(self.p,self.g,self.u,self.key,0)
    def test_prepare_binds_exact_complete_raw(self):
        import blind
        from semantic import Dev
        d=Dev();packet=[]
        for arm,pred in (("before",self.g),("after",self.u)):
            raw={i:dict(id=i,output=v,finish_reason="unknown") for i,v in pred.items()}
            grade=d.audit_arm(raw)
            packet.extend({"arm":arm,**x} for x in d.review_packet(raw,grade,True))
        m=sample_pairs(self.p,self.g,self.u,self.key,1)
        q=select_packet(m,packet,self.key)
        self.assertEqual(len(q),4*m["sample_pairs"])
        for bad in (packet[:-1],):
            with self.assertRaises(ValueError):select_packet(m,bad,self.key)
        bad=copy.deepcopy(m);bad["prediction_content_sha256"]="0"*64
        with self.assertRaises(ValueError):select_packet(bad,packet,self.key)
    def test_rating_summary_and_fail_closed(self):
        m=sample_pairs(self.p,self.g,self.u,self.key,1);rs=[]
        for s in m["strata"]:
            for p in s["selected"]:
                for l in ("uk","en"):
                    for arm in ("before","after"):
                        first=dict(answer_status="cannot_determine",explanation_status="none",consistency="no_assertion")
                        second=first.copy()
                        if l=="uk":second["answer_status"]="incorrect"
                        rs.append(dict(arm=arm,id=p[l],first=first,second=second))
        q=rating_summary(m,{"records":rs})
        self.assertEqual(q["by_language"]["uk"]["disagreement"],2*m["sample_pairs"])
        self.assertEqual(q["by_language"]["en"]["disagreement"],0)
        self.assertEqual(q["by_language"]["en"]["unresolved_either"],2*m["sample_pairs"])
        for bad in (rs[:-1],rs+[rs[0]]):
            with self.assertRaises(ValueError):rating_summary(m,{"records":bad})
if __name__=="__main__":unittest.main()
