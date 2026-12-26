"""Versioned raw/paired adapters for #197/#198; #195/#196 untouched."""
import argparse, gzip, hashlib, json, re, subprocess, sys, tempfile
from pathlib import Path
from collections import defaultdict

ROOT=Path(__file__).resolve().parent
OLD=ROOT.parent/"civil-answer-completion-audit-20261226"
sys.path.insert(0,str(OLD))
import audit
import paired

PANELS={"quant":"civil-quantitative-retention-20261226",
        "rules":"civil-rule-reading-retention-20261226"}
LANG_LABELS={"en":{"yes","no","unknown"},"uk":{"так","ні","невідомо"}}
LAB_REV="437a8e3e888f640488331e4351d910175dc44fb3"

def blob(path):
    b=Path(path).read_bytes()
    return hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()
def pins(path):
    return dict(l.split("\t") for l in Path(path).read_text().splitlines()
                if l and not l.startswith("#"))
def check_blob(path,expected):
    if blob(path)!=expected:raise ValueError(f"pinned source mismatch: {path}")
def verify_sources():
    paired.verify_pair_sources()
    for path,sha in pins(ROOT/"SOURCES.tsv").items():
        check_blob(ROOT.parent.parent/path,sha)
def read_json(path):
    return audit.DECODER.decode(Path(path).read_text(encoding="utf-8").strip())
def read_jsonl(path):
    return [audit.DECODER.decode(l) for l in Path(path).read_text(encoding="utf-8").splitlines()]
def by_id(rs):
    if any(not isinstance(r,dict) or not isinstance(r.get("id"),str) for r in rs):
        raise ValueError("invalid row ID")
    out={r["id"]:r for r in rs}
    if len(out)!=len(rs):raise ValueError("duplicate IDs")
    return out

class Panel:
    def __init__(self,name):
        self.name=name;self.path=ROOT.parent/PANELS[name]
        sys.path.insert(0,str(self.path))
        import build,score
        self.build,self.score=build,score
        if Path(build.__file__).parent!=self.path or Path(score.__file__).parent!=self.path:
            raise RuntimeError("one panel adapter per process required")
    def rows(self,split):
        with gzip.open(self.path/f"{split}.jsonl.gz","rt",encoding="utf-8") as f:
            rs=[audit.DECODER.decode(l) for l in f]
        if any(r["split"]!=split or r["eval_only"] is not True for r in rs):raise ValueError("unexpected panel")
        by_id(rs)
        return rs
    def canonical(self,r,text):
        v=self.score.canonical(text)
        if self.name=="rules" or r["operation"]=="boundary":
            labels=LANG_LABELS[r["language"]]
            if self.name=="quant":
                labels=labels-{"unknown","невідомо"}
            return v if v in labels else None
        return v if v is not None and re.fullmatch(r"-?[0-9]+",v) else None
    def judge(self,r,raw,reason):
        if not isinstance(raw,str) or len(raw)>audit.MAX_CHARS or len(raw.split())>audit.MAX_WORDS:
            raise ValueError("invalid or oversized raw output")
        gold=self.canonical(r,r["answer"])
        if gold is None:raise ValueError("gold outside row-specific grammar")
        # Actual frozen whole answer score, not a replacement or widened grammar.
        full=self.score.canonical(raw)==r["answer"]
        valid=self.canonical(r,raw) is not None
        q=audit.classify(raw,reason,gold,lambda s:audit.text_atom(s,lambda t:self.canonical(r,t)),
                         {"whole_correct":full,"whole_valid":valid})
        q["whole_correct_and_clean"]=full and q["clean_stop"]
        q["first_correct_and_clean"]=q["first_correct"] and q["clean_stop"]
        return q

def validate_manifest(path,raw,panel,split):
    m=read_json(path)
    if not isinstance(m,dict) or set(m)!=set(paired.IDENTITY+paired.ARM):
        raise ValueError("manifest fields mismatch")
    for k in paired.HASH_FIELDS:
        if not isinstance(m[k],str) or not re.fullmatch("[0-9a-f]{64}",m[k]):
            raise ValueError(f"invalid digest {k}")
    for k in ("arm","runner_revision"):
        if not isinstance(m[k],str) or not m[k].strip():raise ValueError(f"bad identity {k}")
    if m["panel"]!=panel or m["split"]!=split:raise ValueError("wrong panel or split")
    if type(m["max_new_tokens"]) is not int or m["max_new_tokens"]<=0:raise ValueError("bad budget")
    if type(m["decode_seed"]) is not int or m["decode_seed"]<0:raise ValueError("bad seed")
    if m["evidence_kind"] not in ("synthetic","runner_reported"):raise ValueError("bad evidence kind")
    if m["dataset_sha256"]!=paired.digest(ROOT.parent/PANELS[panel]/f"{split}.jsonl.gz"):
        raise ValueError("wrong panel digest")
    if m["raw_sha256"]!=paired.digest(raw):raise ValueError("raw digest mismatch")
    return m

def native_gold(row):
    if row["operation"]=="boundary":
        return "true" if row["answer"] in ("yes","так") else "false"
    return row["answer"]

def verify_lab_fixture(source,fixture,key,manifest_path,panel):
    p=pins(ROOT/"LAB-SOURCES.tsv")
    for path,name in ((source,"results/civil-quant-1226/dev.jsonl"),
                      (fixture,"tools/lab-nn/tests/fixtures/civil_quant_dev_v1.jsonl"),
                      (key,"tools/lab-nn/tests/fixtures/civil_quant_dev_v1.key.jsonl"),
                      (manifest_path,"tools/lab-nn/tests/fixtures/civil_quant_dev_v1.manifest.json")):
        check_blob(path,p[name])
    if Path(source).read_bytes()!=gzip.decompress((panel.path/"dev.jsonl.gz").read_bytes()):
        raise ValueError("Lab source is not exact decompressed #197 dev")
    src=by_id(read_jsonl(source));fs=by_id(read_jsonl(fixture));ks=by_id(read_jsonl(key))
    if set(src)!=set(fs) or set(src)!=set(ks):raise ValueError("Lab fixture IDs differ")
    for i,r in src.items():
        f,k=fs[i],ks[i];g="logic" if r["operation"]=="boundary" else "value"
        expected={"family":r["operation"],"grader":g,"group":r["group_id"],"id":i,
                  "language":r["language"],"prompt":r["prompt"],"text":r["prompt"]+"\n"+r["answer"],
                  "topic":"civil-quant","world":r["world"]}
        if f!=expected or k!={"gold":native_gold(r),"grader":g,"id":i,"reference":r["answer"]}:
            raise ValueError(f"Lab fixture semantic mismatch: {i}")
    m=read_json(manifest_path)
    groups=len({r["group_id"] for r in src.values()})
    if (m.get("panel")!="civil-quant-dev-v1" or m.get("rows")!=len(src) or m.get("groups")!=groups
        or m.get("source_sha256")!=paired.digest(source) or m.get("panel_sha256")!=paired.digest(fixture)
        or m.get("key_sha256")!=paired.digest(key)):
        raise ValueError("Lab fixture manifest mismatch")
    return dict(rows=len(src),authored_groups=groups,
                source_sha256=paired.digest(source),fixture_sha256=paired.digest(fixture),key_sha256=paired.digest(key),
                lab_revision=LAB_REV,exact_all_fields=True,manifest_verified=True)

def extract_compare(receipt,pointer):
    # Explicit JSON pointer; no heuristic search across unrelated receipt arms.
    if not pointer.startswith("/"):raise ValueError("compare pointer must be explicit")
    x=receipt
    for key in pointer[1:].split("/"):
        if isinstance(x,str):x=audit.DECODER.decode(x)
        key=key.replace("~1","/").replace("~0","~")
        if not isinstance(x,dict) or key not in x:raise ValueError("compare pointer not found")
        x=x[key]
    if isinstance(x,str):x=audit.DECODER.decode(x)
    if not isinstance(x,dict):raise ValueError("compare object required")
    return x

def lab_arms(receipt,rows,pointer="/compare"):
    cmp=extract_compare(receipt,pointer)
    text=cmp.get("text")
    if not isinstance(text,dict) or not isinstance(text.get("samples"),list):
        raise ValueError("compare.text.samples missing")
    samples=by_id(text["samples"]);expected=by_id(rows)
    if set(samples)!=set(expected):
        raise ValueError(f"incomplete or foreign receipt: {len(samples)} samples, {len(expected)} expected")
    a,b={},{}
    for i,r in expected.items():
        s=samples[i]
        if s.get("prompt")!=r["prompt"]:
            raise ValueError(f"prompt mismatch (possible context cut): {i}")
        if s.get("reference_answer")!="\n"+r["answer"]:
            raise ValueError(f"reference mismatch: {i}")
        for arm,out in (("original",a),("trained",b)):
            if not isinstance(s.get(arm),str):raise ValueError(f"raw {arm} answer missing: {i}")
            # This receipt schema supplies no authenticated termination reason.
            out[i]={"id":i,"output":s[arm],"finish_reason":"unknown"}
    return a,b

def compile_native(include,exe):
    inc=Path(include);p=pins(ROOT/"LAB-SOURCES.tsv")
    for f in ("eval_panel.h","paired_compare.h"):
        check_blob(inc/"labnn"/f,p["tools/lab-nn/include/labnn/"+f])
    subprocess.run(["g++","-std=c++23","-O2","-Wall","-Wextra","-I",str(inc),
                    str(ROOT/"native_read.cpp"),"-o",str(exe)],check=True)
def native_reads(rows,raws,include):
    # Run actual sealed Lab grader, not a Python approximation of its rules.
    seq=[]
    for r in rows:
        s=raws[r["id"]]["output"]
        if not isinstance(s,str) or len(s)>audit.MAX_CHARS:
            raise ValueError("invalid native input")
        g="logic" if r["operation"]=="boundary" else "value"
        seq.append(g+"\t"+s.encode("utf-8").hex())
    with tempfile.TemporaryDirectory() as d:
        exe=Path(d)/"native_read";compile_native(include,exe)
        got=subprocess.run([str(exe)],input="".join(x+"\n" for x in seq),
            encoding="ascii",capture_output=True,check=True).stdout.splitlines()
    if len(got)!=len(rows):raise ValueError("native reader lost rows")
    return {r["id"]:None if x=="-" else bytes.fromhex(x).decode("utf-8") for r,x in zip(rows,got)}

def contrasts(rows,a,b,panel,key):
    by=defaultdict(dict)
    for r in rows:by[r["group_id"],r["language"]][r["world"]]=r
    kinds=[("base_changed","base","changed"),("base_irrelevant","base","irrelevant")]
    if panel=="rules":
        kinds.extend([("base_missing","base","missing"),("asymmetric_permutation","perm_a","perm_b"),
                      ("symmetric_permutation","perm_a","perm_b")])
    asym={"and_or","or_and","exception","override","switch"}
    out={}
    for name,w1,w2 in kinds:
        rs=[];va={};vb={}
        for (g,l),m in by.items():
            op=m[w1]["operation"]
            if name=="asymmetric_permutation" and op not in asym:continue
            if name=="symmetric_permutation" and op in asym:continue
            i=g+"|"+l
            rec=dict(id=i,group_id=g,language=l)
            rs.append(rec);va[i]={key:a[m[w1]["id"]][key] and a[m[w2]["id"]][key]}
            vb[i]={key:b[m[w1]["id"]][key] and b[m[w2]["id"]][key]}
        out[name]=dict(pairs=paired.transition([va[r["id"]][key] for r in rs],[vb[r["id"]][key] for r in rs]),
                       authored_groups=paired.group_report(rs,va,vb,key))
    return out

def analyze(panel,split,aa,bb,include=None):
    rows=panel.rows(split);ids=set(by_id(rows))
    if set(aa)!=ids or set(bb)!=ids:raise ValueError("raw arm IDs mismatch")
    def grade(raw):
        return {r["id"]:panel.judge(r,raw[r["id"]]["output"],raw[r["id"]]["finish_reason"]) for r in rows}
    a,b=grade(aa),grade(bb)
    keys=["whole_correct","whole_valid","first_correct","first_valid"]
    known=[sum(r["finish_reason"]!="unknown" for r in arm.values()) for arm in (a,b)]
    if known==[len(rows),len(rows)]:
        keys+=["clean_stop","whole_correct_and_clean","first_correct_and_clean"]
    native=None
    if include is not None:
        if panel.name!="quant" or split!="dev":
            raise ValueError("native grader pinned only for civil-quant-dev-v1")
        na=native_reads(rows,aa,include);nb=native_reads(rows,bb,include)
        for r in rows:
            i=r["id"]
            a[i]["native_correct"]=na[i]==native_gold(r);b[i]["native_correct"]=nb[i]==native_gold(r)
        keys.append("native_correct")
        def gap(arm):
            return dict(both_correct=sum(r["native_correct"] and r["whole_correct"] for r in arm.values()),
                both_wrong=sum(not r["native_correct"] and not r["whole_correct"] for r in arm.values()),
                native_only=sum(r["native_correct"] and not r["whole_correct"] for r in arm.values()),
                strict_only=sum(r["whole_correct"] and not r["native_correct"] for r in arm.values()))
        native=dict(revision=LAB_REV,before=gap(a),after=gap(b))
    result=paired.compare(rows,a,b,keys)
    result.update(panel=panel.name,split=split,rows=len(rows),
        stop_metadata_known={"before":known[0],"after":known[1],"total_per_arm":len(rows)},
        stop_metrics_omitted=known!=[len(rows),len(rows)],
        whole_contrasts=contrasts(rows,a,b,panel.name,"whole_correct"),
        first_contrasts=contrasts(rows,a,b,panel.name,"first_correct"),
        native_vs_whole=native)
    return result

def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest="command",required=True)
    f=sub.add_parser("verify-fixture")
    for x in ("source","fixture","key","manifest"):f.add_argument("--"+x,required=True)
    a=sub.add_parser("paired");a.add_argument("--panel",choices=PANELS,required=True);a.add_argument("--split",choices=("dev","test"),required=True)
    for x in ("before","before-meta","after","after-meta"):a.add_argument("--"+x,required=True)
    a.add_argument("--native-include")
    l=sub.add_parser("lab");l.add_argument("--result",required=True);l.add_argument("--compare-pointer",default="/compare")
    l.add_argument("--native-include",required=True);l.add_argument("--evidence-kind",choices=("synthetic","runner_reported"),required=True)
    args=p.parse_args();verify_sources()
    if args.command=="verify-fixture":
        out=verify_lab_fixture(args.source,args.fixture,args.key,args.manifest,Panel("quant"))
    elif args.command=="paired":
        panel=Panel(args.panel);rows=panel.rows(args.split)
        ma=validate_manifest(args.before_meta,args.before,args.panel,args.split)
        mb=validate_manifest(args.after_meta,args.after,args.panel,args.split)
        paired.check_pair(ma,mb)
        a=audit.read_predictions(args.before,rows);b=audit.read_predictions(args.after,rows)
        out=analyze(panel,args.split,a,b,args.native_include)
        out.update(before_manifest=ma,after_manifest=mb,provenance="declared matched metadata; raw/panel bytes verified")
    else:
        panel=Panel("quant");rows=panel.rows("dev")
        a,b=lab_arms(read_json(args.result),rows,args.compare_pointer)
        out=analyze(panel,"dev",a,b,args.native_include)
        out.update(receipt_sha256=paired.digest(args.result),evidence_kind=args.evidence_kind,
                   arm_names=["original","trained"],provenance="single Lab compare receipt; exact ID/prompt/reference; no authenticated stop reason or decode/weight parity")
    print(json.dumps(out,sort_keys=True,indent=2))
if __name__=="__main__":main()
