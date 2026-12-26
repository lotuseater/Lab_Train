"""Verify frozen panel semantics, receipt fail-closed alignment and metadata parity."""
from pathlib import Path
import json,subprocess,sys,tempfile,unittest
from bridge import (ROOT,Panel,analyze,lab_arms,extract_compare,validate_manifest,paired,
                    verify_sources,read_json)
from bridge_controls import outputs

class Bridge(unittest.TestCase):
    def setUp(self):
        self.p=Panel("quant");self.rows=self.p.rows("dev")
    def test_pins(self):
        verify_sources()
    def receipt(self):
        return {"compare":{"text":{"samples":[dict(id=r["id"],prompt=r["prompt"],reference_answer="\n"+r["answer"],
                   original=r["answer"],trained=r["answer"]) for r in self.rows]}}}
    def test_lab_alignment_and_stops(self):
        a,b=lab_arms(self.receipt(),self.rows)
        self.assertEqual(len(a),96)
        self.assertTrue(all(v["finish_reason"]=="unknown" for v in a.values()))
        q=analyze(self.p,"dev",a,b)
        self.assertTrue(q["stop_metrics_omitted"])
        self.assertNotIn("clean_stop",q["metrics"])
        self.assertEqual(q["metrics"]["whole_correct"]["rows"]["after"],96)
    def test_reject_cut_shift_duplicate_and_missing(self):
        for mode in ("cut","wrong_reference","duplicate","missing","foreign","missing_raw","nonstring"):
            obj=self.receipt();rs=obj["compare"]["text"]["samples"]
            if mode=="cut":rs[0]["prompt"]=rs[0]["prompt"].split("\n")[-1]
            elif mode=="wrong_reference":rs[0]["reference_answer"]="\nwrong"
            elif mode=="duplicate":rs.append(rs[0].copy())
            elif mode=="missing":rs.pop()
            elif mode=="foreign":rs[0]["id"]="unknown"
            elif mode=="missing_raw":rs[0].pop("trained")
            elif mode=="nonstring":rs[0]["original"]=4
            with self.subTest(mode=mode),self.assertRaises(ValueError):lab_arms(obj,self.rows)
    def test_explicit_nested_pointer(self):
        obj=self.receipt()
        wrap={"result":json.dumps(obj)}
        self.assertEqual(lab_arms(wrap,self.rows,"/result/compare"),lab_arms(obj,self.rows))
        with self.assertRaises(ValueError):extract_compare(wrap,"/compare")
    def test_gold_independent_atom_grammar(self):
        r=next(r for r in self.rows if r["answer"]=="-150")
        q=self.p.judge(r,"-150 -149","eos")
        self.assertTrue(q["first_correct"]);self.assertFalse(q["whole_correct"]);self.assertEqual(q["tail"],"conflict")
        q=self.p.judge(r,"-150mL","eos")
        self.assertFalse(q["first_valid"]);self.assertFalse(q["whole_correct"])
        yes=next(r for r in self.rows if r["answer"]=="yes")
        self.assertFalse(self.p.judge(yes,"так","eos")["first_valid"])
        self.assertTrue(self.p.judge(yes,"YES yes","eos")["first_correct"])
        self.assertFalse(self.p.judge(yes,"YES yes","eos")["whole_correct"])
    def test_manifest_and_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);r=d/"raw";m=d/"meta";r.write_text("raw\n")
            meta=dict(panel="quant",split="dev",dataset_sha256=paired.digest(self.p.path/"dev.jsonl.gz"),
                      tokenizer_sha256="1"*64,prompt_format_sha256="2"*64,runner_revision="synthetic-control",
                      decode_config_sha256="3"*64,max_new_tokens=16,decode_seed=0,evidence_kind="synthetic",
                      arm="a",checkpoint_manifest_sha256="4"*64,raw_sha256=paired.digest(r))
            m.write_text(json.dumps(meta));self.assertEqual(validate_manifest(m,r,"quant","dev"),meta)
            for field,value in (("raw_sha256","0"*64),("dataset_sha256","0"*64),("max_new_tokens",True),
                                ("decode_seed",-1),("split","test"),("tokenizer_sha256","invalid")):
                m.write_text(json.dumps({**meta,field:value}))
                with self.assertRaises(ValueError):validate_manifest(m,r,"quant","dev")
            paired.check_pair(meta,{**meta,"arm":"b"})
            with self.assertRaises(ValueError):paired.check_pair(meta,{**meta,"arm":"b","max_new_tokens":32})
    def test_unknown_partial_stops_omit_joint(self):
        a=outputs(self.rows,"finish_only","before");b=outputs(self.rows,"finish_only","after")
        q=analyze(self.p,"dev",a,b);self.assertFalse(q["stop_metrics_omitted"])
        self.assertEqual(q["metrics"]["clean_stop"]["rows"]["regressed"],96)
        b[next(iter(b))]["finish_reason"]="unknown"
        q=analyze(self.p,"dev",a,b);self.assertTrue(q["stop_metrics_omitted"])
        self.assertEqual(q["stop_metadata_known"]["after"],95)
    def test_rules_in_separate_process(self):
        # Original module names build/score overlap, isolate the other panel.
        code="""
from bridge import Panel,analyze
from bridge_controls import outputs
p=Panel('rules');rs=p.rows('test')
a=outputs(rs,'conflict','before');b=outputs(rs,'conflict','after')
q=analyze(p,'test',a,b)
assert q['whole_contrasts']['asymmetric_permutation']['pairs']['regressed']==40
assert q['whole_contrasts']['symmetric_permutation']['pairs']['regressed']==24
assert q['first_contrasts']['asymmetric_permutation']['pairs']['regressed']==0
"""
        subprocess.run([sys.executable,"-c",code],cwd=ROOT,check=True)
if __name__=="__main__":unittest.main()
