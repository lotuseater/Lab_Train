import unittest
from semantic import Dev,tokens,paired_report,sha,bridge
from semantic_controls import output,run,CASES,EXPECTED

class AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d=Dev()
        cls.r=next(r for r in cls.d.rows if r["operation"]=="unitdiff" and r["language"]=="en")
        cls.i=cls.r["id"]
        cls.g=cls.r["answer"]
        cls.expr=cls.d.traces[cls.i][0]

    def test_all_traces_and_pins(self):
        self.assertEqual(len(self.d.traces),96)
        self.assertEqual(len(set(r["operation"] for r in self.d.rows)),8)
        self.assertTrue(all(self.d.traces[r["id"]][1]==r["answer"] for r in self.d.rows))

    def test_full_synthetic_control_matrix(self):
        x=run()
        self.assertEqual(x["synthetic_outputs"],len(CASES)*96)
        self.assertEqual(x["cases"]["checked_explanation"]["counts"]["verified_correct"],96)
        self.assertEqual(x["cases"]["second_conflict"]["counts"]["verified_correct"],0)

    def test_no_arbitrary_prose_admission(self):
        for raw in (f"{self.g} because this is right.",f"{self.g}\nThe answer is different.",
                    f"{self.g}\nCalculation: __import__('os') => {self.g}",
                    f"{self.g}\nCalculation: {self.expr} => {self.g}. Extra words"):
            self.assertEqual(self.d.grade(self.i,raw,"eos")["semantic_state"],"needs_review")

    def test_tokens_dont_merge_numbers(self):
        self.assertNotEqual(tokens("1 5"),tokens("15"))
        self.assertEqual(tokens("2 * 3"),tokens("2*3"))
        self.assertIsNone(tokens("2 ** 3;"))
        self.assertIsNone(tokens("1\n5"))
        # Same numeric result written with a different expression remains unverified.
        x=self.d.grade(self.i,f"{self.g}\nCalculation: {self.g} => {self.g}","eos")
        self.assertEqual(x["semantic_state"],"needs_review")

    def test_stop_independent(self):
        for stop,clean in (("eos",True),("delimiter",True),("length",False),("other",False),("unknown",None)):
            q=self.d.grade(self.i,self.g,stop)
            self.assertTrue(q["verified_correct"])
            self.assertEqual(q["verified_correct_and_clean"],clean)
        with self.assertRaises(ValueError):self.d.grade(self.i,self.g,"unspecified")

    def test_wrong_and_conflict_separate(self):
        for kind in ("wrong_only","wrong_answer_bad_trace","bad_trace","second_conflict","repeat","conflict_and_residue"):
            q=output(self.d,self.r,kind)
            x=self.d.grade(self.i,q["output"],q["finish_reason"])
            self.assertEqual(x["semantic_state"],EXPECTED[kind])
        x=self.d.grade(self.i,self.g+"\n"+self.g,"eos")
        self.assertTrue(x["repeated_consistent"])
        self.assertFalse(x["whole_correct"])

    def test_language_and_claim_scope(self):
        r=next(r for r in self.d.rows if r["operation"]=="boundary" and r["language"]=="uk")
        for text in ("yes","no",f"Answer: {r['answer']}",f"Не «{r['answer']}»"):
            self.assertEqual(self.d.grade(r["id"],text,"eos")["semantic_state"],"needs_review")
        self.assertTrue(self.d.grade(r["id"],f"Відповідь: {r['answer']}.","eos")["verified_correct"])

    def test_receipt_exact_and_blind_packet(self):
        d=self.d
        receipt={"compare":{"text":{"samples":[dict(id=r["id"],prompt=r["prompt"],
                    reference_answer="\n"+r["answer"],original=r["answer"],
                    trained=output(d,r,"free_prose_consistent")["output"]) for r in d.rows]}}}
        a,b=bridge.lab_arms(receipt,d.rows)
        x=paired_report(d,a,b)
        self.assertEqual(x["before"]["known_stop_rows"],0)
        self.assertEqual(x["after"]["counts"]["needs_human_review"],96)
        packet=d.review_packet(b,x["after_rows"])
        self.assertEqual(len(packet),96)
        for p in packet:
            self.assertEqual(set(p),{"id","prompt","output","raw_sha256","prompt_sha256","finish_reason","rubric"})
            self.assertEqual(p["raw_sha256"],sha(p["output"]))
            self.assertEqual(p["prompt_sha256"],sha(p["prompt"]))
        receipt["compare"]["text"]["samples"][0]["prompt"]+=" "
        with self.assertRaises(ValueError):bridge.lab_arms(receipt,d.rows)
        a.pop(next(iter(a)))
        with self.assertRaises(ValueError):d.audit_arm(a)

    def test_manual_review_packet_binding(self):
        from review import reconcile,digest
        d=self.d
        raws={r["id"]:output(d,r,"free_prose_conflict") for r in d.rows}
        x=d.audit_arm(raws)
        packet=[{"arm":"after",**r} for r in d.review_packet(raws,x)[:2]]
        def annotations(reviewer):
            return [dict(arm=r["arm"],id=r["id"],record_sha256=digest(r),reviewer=reviewer,
                 answer_status="conflicting",explanation_status="contradictory",consistency="contradictory",
                 spans=[dict(start=0,end=len(r["output"]),quote=r["output"])],note="synthetic annotation") for r in packet]
        a,b=annotations("synthetic-A"),annotations("synthetic-B")
        b[1]["consistency"]="cannot_determine"
        q=reconcile(packet,a,b)
        self.assertEqual(q["joint_agreement"],1);self.assertEqual(q["disagreement"],1)
        self.assertEqual(q["axis_agreement"]["answer_status"],2)
        with self.assertRaises(ValueError):reconcile(packet,a,a)
        b[0]["spans"][0]["quote"]="not raw evidence"
        with self.assertRaises(ValueError):reconcile(packet,a,b)
        b=annotations("synthetic-B");b[0]["record_sha256"]="0"*64
        with self.assertRaises(ValueError):reconcile(packet,a,b)
        b=annotations("synthetic-B")
        with self.assertRaises(ValueError):reconcile(packet,a,b[:1])

if __name__=="__main__":unittest.main()
