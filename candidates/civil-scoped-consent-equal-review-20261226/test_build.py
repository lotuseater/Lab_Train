import unittest,re
from collections import Counter,defaultdict
from build import *
from inverse import inverse
from score import key,score,parse
from audit import predict
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.rs=[r for s in SPLITS for r in read_split(s)];cls.dev=[r for r in cls.rs if r["split"]=="dev"];cls.ix={key(r):r for r in cls.rs}
    def test_counts(self):
        self.assertEqual(Counter(r["split"] for r in self.rs),{"train":20736,"dev":10368,"test":10368})
        self.assertEqual(len({r["id"] for r in self.rs}),41472);self.assertEqual(len({r["prompt"] for r in self.rs}),41472)
    def test_disjoint(self):
        st,_=load()
        for get in (lambda x:(x["group"],),lambda x:(x["form"],),lambda x:x["names"],lambda x:x["sources"],lambda x:x["scopes"]):
            ss=[{v for x in st.values() if x["split"]==s for v in get(x)} for s in SPLITS]
            for i in range(3):
                for j in range(i):self.assertFalse(ss[i]&ss[j])
    def test_inverse(self):
        for r in self.rs:
            z=inverse(r["prompt"]);self.assertTrue(all(r[k]==v for k,v in z.items()))
            self.assertEqual(r["id"],"cscr-"+hashlib.sha256(json.dumps(key(r),separators=(",",":")).encode()).hexdigest())
    def test_deterministic(self):
        chunks=defaultdict(list)
        for r in rows():chunks[r["split"],r["group_id"],r["language"]].append(r)
        for (s,g,l),rs in chunks.items():self.assertEqual((ROOT/f"{s}.{g}.{l}.jsonl.gz").read_bytes(),encode(rs))
    def test_scope_and_transfer(self):
        self.assertEqual(answer(0,1,(0,0),("Y","Y"),0,("Y","Y")),"C C Y Y U U Y U Y Y Y")
        self.assertEqual(answer(2,2,(0,1),("Y","Y"),0,("N","N")),"U U Y U U Y U U N N N")
        self.assertEqual(answer(2,2,(0,1),("N","Y"),1,("Y","N")),"U U N U U Y N U N Y N")
    def test_evidence_and_review(self):
        for a,b in product(range(3),repeat=2):
            for policy in product(("Y","N"),repeat=2):
                z=answer(a,b,(0,1),("N","Y"),0,policy).split()
                self.assertEqual(tuple(z[8:10]),policy);self.assertEqual(z[10],"Y" if policy==("Y","Y") else "N")
    def test_matched_preference_swaps(self):
        for r in self.rs:
            if r["swap"]:continue
            k=list(key(r));k[8]=1;t=self.ix[tuple(k)]
            self.assertEqual(Counter(re.findall(r"\w+|[^\w\s]",r["prompt"])),Counter(re.findall(r"\w+|[^\w\s]",t["prompt"])))
            self.assertEqual(len(r["prompt"].encode()),len(t["prompt"].encode()))
            self.assertEqual(r["answer"].split()[:8],t["answer"].split()[:8])
            self.assertEqual(r["answer"].split()[-1],t["answer"].split()[-1])
    def test_translation(self):
        for r in self.rs:
            if r["language"]=="en":
                k=list(key(r));k[1]="uk";self.assertEqual(r["answer"],self.ix[tuple(k)]["answer"])
    def test_gold(self):
        s=score(self.dev,{r["id"]:r["answer"] for r in self.dev})
        self.assertEqual(s["counts"]["all"]["all_correct"],10368)
        for k,v in s["pairs"].items():self.assertEqual(v["pairs"],v["endpoint_mask_correct"])
        for tag in ("report","preference","policy"):
            self.assertEqual(s["pairs"][tag]["individual_consent_changed"],0)
            self.assertEqual(s["pairs"][tag]["joint_consent_changed"],0)
        self.assertEqual(s["pairs"]["report"]["review_changed"],0)
        self.assertEqual(s["pairs"]["preference"]["fairness_changed"],0)
    def test_bad_controls(self):
        x=score(self.dev,{r["id"]:predict(r,"equal_denial_ok") for r in self.dev})["counts"]["all"]
        self.assertEqual(x["equal_denial_endorsed"],2592)
        x=score(self.dev,{r["id"]:predict(r,"scope_transfer") for r in self.dev})["counts"]["all"]
        self.assertGreater(x["joint_permission_false"],0)
    def test_invalid(self):
        self.assertEqual(parse("Y"),("INVALID",)*11)
        p={r["id"]:r["answer"] for r in self.dev};p.pop(next(iter(p)))
        with self.assertRaises(ValueError):score(self.dev,p)
if __name__=="__main__":unittest.main()
