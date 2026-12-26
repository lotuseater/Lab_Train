import unittest
from build import *
from inverse_check import check
from score import score
class Corpus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.rows=build();cls.stories=load()
    def test_counts(self):
        self.assertEqual(Counter(r["split"] for r in self.rows),{"train":256,"dev":128,"test":128})
        self.assertEqual(Counter(r["label"] for r in self.rows),dict.fromkeys(LABELS,128))
        self.assertEqual(Counter(r["domain"] for r in self.rows),{"science":256,"ethics":256})
        self.assertEqual(len({r["case_id"] for r in self.rows}),128)
    def test_split(self):
        for key in ("group_id","case_id"):
            d=defaultdict(set)
            for r in self.rows:d[r[key]].add(r["split"])
            self.assertTrue(all(len(v)==1 for v in d.values()))
        ids=defaultdict(set)
        for (g,l),(s,f) in self.stories.items():
            for n in names(f):
                for v in n.values():ids[l,v].add(s)
        self.assertTrue(all(len(v)==1 for v in ids.values()))
    def test_design(self):
        for (g,l),(s,f) in self.stories.items():
            ns=names(f)
            for form in FORMS:
                self.assertEqual(len({(len(n[form]),len(n[form].encode())) for n in ns}),1)
                self.assertEqual(len({n[form] for n in ns}),4)
            self.assertEqual(set(gold(f,p)[0] for p in PERMS),set(LABELS))
            for text in f[8:10]:
                slots=[v for _,v,_,_ in string.Formatter().parse(text) if v]
                self.assertEqual(sorted(v[0] for v in slots),list("abcd"))
                self.assertEqual(len({v[1:] for v in slots}),1)
    def test_unique(self):
        for key in ("id","prompt"):self.assertEqual(len({norm(r[key]) for r in self.rows}),len(self.rows))
    def test_exact_bags(self):
        strata=defaultdict(list)
        for r in self.rows:strata[r["group_id"],r["language"],r["order"]].append(r)
        self.assertEqual(len(strata),64)
        for m in strata.values():
            self.assertEqual(Counter(r["label"] for r in m),dict.fromkeys(LABELS,2))
            self.assertEqual(len({tuple(sorted(Counter(words(r["prompt"])).items())) for r in m}),1)
            self.assertEqual(len({tuple(sorted(Counter(r["prompt"]).items())) for r in m}),1)
    def test_inverse(self):
        for r in self.rows:check(r,self.stories[r["group_id"],r["language"]][1])
    def test_mutation(self):
        r=self.rows[0];f=self.stories[r["group_id"],r["language"]][1]
        for k,v in (("label","bad"),("support_count",3),("binding",[3,2,1,0]),("order",1-r["order"])):
            with self.assertRaises(ValueError):check(dict(r,**{k:v}),f)
        with self.assertRaises(ValueError):check(dict(r,prompt=r["prompt"].replace(f[5]+": ","Unknown: ")),f)
    def test_invariance(self):
        d=defaultdict(list)
        for r in self.rows:d[r["case_id"]].append(r)
        for m in d.values():
            self.assertEqual(len(m),4)
            self.assertEqual(len({(r["label"],tuple(r["support_roots"]),tuple(r["against_roots"])) for r in m}),1)
    def test_gzip(self):
        for s in SPLITS:
            with gzip.open(ROOT/f"{s}.jsonl.gz","rt") as f:self.assertEqual([json.loads(l) for l in f],[r for r in self.rows if r["split"]==s])
    def test_score(self):
        rs=[r for r in self.rows if r["split"]=="test"]
        p={r["id"]:{k:r[k] for k in ("label","support_count","against_count")} for r in rs}
        full=score(rs,p);empty=score(rs,{})
        self.assertEqual(full["exact"],128)
        self.assertEqual(full["contrasts"]["both_exact"],full["contrasts"]["total"])
        self.assertEqual(full["matched_strata"],{"all_exact":16,"total":16})
        self.assertEqual(empty["contrasts"]["both_exact"],0)
if __name__=="__main__":unittest.main()
