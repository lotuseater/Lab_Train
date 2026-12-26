"""Regression checks with independent expected outcomes and subprocess adapters."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from audit import DECODER, json_atom, classify, text_atom, read_predictions, ROOT


class Core(unittest.TestCase):
    def test_longest_whitespace_atom(self):
        # A shorter valid prefix cannot trump a longer valid one.
        canonical = {"12:30":750,"12:30 PM":750,"12:30 AM":30,"16":16,
                     "twenty":20,"twenty one":21}.get
        self.assertEqual(text_atom("12:30 AM 12:30 PM",canonical),(30," 12:30 PM"))
        self.assertEqual(text_atom("twenty one",canonical),(21,""))
        self.assertEqual(text_atom("16x",canonical),(None,"16x"))
        self.assertEqual(text_atom("not 16",canonical),(None,"not 16"))
        self.assertEqual(text_atom("16 16",canonical),(16," 16"))

    def test_json_boundaries(self):
        def normalize(v):
            if not isinstance(v,list) or len(v)!=2 or any(type(x) is not str for x in v):
                raise ValueError("pair required")
            return tuple(v)
        atom = lambda s:json_atom(s,normalize)
        g='["a","b"]'
        kw = dict(gold=("a","b"),atom=atom,full={"structured_whole":False},whitespace=" \r\n\t")
        cases = [(g+g,"unparsed",True),(g+" "+g,"repeat",True),
                 (g+' ["b","a"]',"conflict",True),
                 (g+' ["b","a"] @@',"conflict_and_unparsed",True),
                 (g+"\u00a0","unparsed",True),('["a",',"none",False),
                 ('{"a":1,"a":2}',"none",False),('[NaN,"a"]',"none",False),
                 ('["a","a","b"]',"none",False)]
        for raw,tail,first in cases:
            with self.subTest(raw=raw):
                q=classify(raw,"length",**kw)
                self.assertEqual((q["first_correct"],q["tail"],q["clean_stop"],q["length_stop"]),
                                 (first,tail,False,True))

    def test_prediction_schema(self):
        rows=[{"id":"x"},{"id":"y"}]
        good={"id":"x","output":"a","finish_reason":"unknown"}
        other={**good,"id":"y"}
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"raw.jsonl"
            def write(xs):
                f.write_text("\n".join(json.dumps(x) for x in xs)+"\n")
            write([good,other])
            self.assertEqual(set(read_predictions(f,rows)),{"x","y"})
            for xs in ([good], [good,good], [good,{**other,"id":"z"}],
                       [good,{**other,"finish_reason":None}],
                       [good,{**other,"finish_reason":"guess"}],
                       [good,{**other,"output":13}],
                       [good,{**other,"answer":"a"}]):
                write(xs)
                with self.assertRaises(ValueError):
                    read_predictions(f,rows)
            f.write_text('{"id":"x","id":"y","output":"a","finish_reason":"eos"}\n')
            with self.assertRaises(ValueError):
                read_predictions(f,rows)

    def test_actual_retention_edge_cases(self):
        code = """
from audit import Panel
p=Panel('retention')
rs=p.rows(['dev','test'])
number=next(r for r in rs if r['answer']=='39')
q=p.judge(number,'39x','eos')
assert not q['first_valid'] and not q['v2_whole']
q=p.judge(number,'39.0','length')
assert q['first_correct'] and q['v2_whole'] and not q['strict_whole'] and not q['whole_correct_and_clean']
q=p.judge(number,'39 not 39','eos')
assert q['first_correct'] and q['tail']=='unparsed' and not q['v2_whole']
q=p.judge(number,'39 40','unknown')
assert q['first_correct'] and q['tail']=='conflict' and not q['clean_stop']
clock=next(r for r in rs if r['group_id'] in p.v1.CLOCK_GROUPS and r['language']=='en')
# Longest AM/PM form, not the superficially valid 24h prefix.
assert p.judge(clock,'12:30 AM','eos')['first_correct']==(p.canonical(clock,clock['answer'])==30)
assert p.judge(clock,'12:30 PM','eos')['first_correct']==(p.canonical(clock,clock['answer'])==750)
"""
        subprocess.run([sys.executable,"-c",code],cwd=ROOT,check=True)

    def test_actual_anchor_edge_cases(self):
        code = """
from audit import Panel
p=Panel('anchor')
rs=p.rows(['test'])
r=next(r for r in rs if r['task']=='alternatives' and len(r['gold'])>1)
import json
raw=json.dumps(r['gold'][:1])
q=p.judge(r,raw,'eos')
assert q['schema_valid_whole'] and not q['structured_whole'] and not q['first_correct']
q=p.judge(r,r['response'][:-1],'length')
assert not q['first_valid'] and not q['structured_whole']
q=p.judge(r,r['response']+r['response'],'eos')
assert q['first_correct'] and q['tail']=='unparsed' and not q['structured_whole']
q=p.judge(r,json.dumps(r['gold'][::-1]),'delimiter')
assert q['structured_whole'] and q['whole_correct_and_clean']
"""
        subprocess.run([sys.executable,"-c",code],cwd=ROOT,check=True)

    def test_reproduce_diagnostics(self):
        pinned=json.loads((ROOT/"DIAGNOSTICS.json").read_text())
        for panel in ("retention","anchor"):
            result=json.loads(subprocess.check_output([sys.executable,"controls.py",panel],cwd=ROOT))
            self.assertEqual(result,pinned[panel])


if __name__=="__main__":
    unittest.main()
