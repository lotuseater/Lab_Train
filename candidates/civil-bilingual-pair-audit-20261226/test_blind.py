import copy,tempfile,unittest
from pathlib import Path
from blind import project,restore,reconcile,create_key,keyfile
from semantic import Dev
from semantic_controls import output

class BlindTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        d=Dev();cls.key=bytes(range(32));cls.packet=[]
        for arm,kind in (("before","free_prose_consistent"),("after","free_prose_conflict")):
            rs={r["id"]:output(d,r,kind) for r in d.rows};gr=d.audit_arm(rs)
            cls.packet.extend({"arm":arm,**x} for x in d.review_packet(rs,gr,True)[:6])
        cls.a=project(cls.packet,cls.key,"a")[0];cls.b=project(cls.packet,cls.key,"b")[0]
    def ratings(self,public,reviewer):
        return [dict(review_id=r["review_id"],record_sha256=r["record_sha256"],reviewer=reviewer,
            answer_status="cannot_determine",explanation_status="cannot_determine",consistency="cannot_determine",
            spans=[],note="synthetic unresolved test, not a human rating") for r in public]
    def test_opaque_projection(self):
        self.assertEqual(len(self.a),12)
        self.assertFalse({x["review_id"] for x in self.a}&{x["review_id"] for x in self.b})
        for r in self.a+self.b:
            self.assertFalse(set(r)&{"id","arm","answer","gold","reference","model","raw_sha256"})
        self.assertEqual(project(self.packet[::-1],self.key,"a")[0],self.a)
        self.assertNotEqual([r["output"] for r in self.a],[r["output"] for r in self.b])
    def test_reconcile_and_unresolved(self):
        a=self.ratings(self.a,"reviewer-a");b=self.ratings(self.b,"reviewer-b")
        b[0]["answer_status"]="no_final_answer"
        q=reconcile(self.packet,self.key,self.a,a,self.b,b)
        self.assertEqual(q["packet_rows"],12)
        self.assertEqual(q["joint_agreement"],11)
        self.assertEqual(q["disagreement"],1)
        self.assertEqual(q["unresolved_either_reviewer"],12)
    def test_tamper_and_incomplete(self):
        a=self.ratings(self.a,"reviewer-a")
        bad=copy.deepcopy(self.a);bad[0]["prompt"]+=" changed"
        for public,ratings in [(bad,a),(self.a,a[:-1]),(self.a,a+[a[0]]),(self.b,a)]:
            with self.assertRaises(ValueError):restore(self.packet,self.key,"a",public,ratings)
        wrong=copy.deepcopy(a);wrong[0]["record_sha256"]="0"*64
        with self.assertRaises(ValueError):restore(self.packet,self.key,"a",self.a,wrong)
    def test_same_reviewer_rejected(self):
        a=self.ratings(self.a,"same");b=self.ratings(self.b,"Same")
        with self.assertRaises(ValueError):reconcile(self.packet,self.key,self.a,a,self.b,b)
    def test_key_exclusive_creation(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"private.key";create_key(p);self.assertEqual(len(keyfile(p)),32)
            self.assertEqual(p.stat().st_mode&0o777,0o600)
            with self.assertRaises(FileExistsError):create_key(p)
if __name__=="__main__":unittest.main()
