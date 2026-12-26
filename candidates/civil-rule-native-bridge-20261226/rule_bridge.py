"""Exact #2787 civil-rule-dev-v1 fixture/receipt bridge; DEV only."""
from collections import Counter,defaultdict
from pathlib import Path
import argparse,gzip,hashlib,json,subprocess,sys,tempfile
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/"civil-retention-raw-bridge-20261226"))
import bridge

REV="43687e04e5726082b01ffd956443fb162aa798b8"
NAME="civil-rule-dev-v1"
GOLD={"yes":"true","так":"true","no":"false","ні":"false","unknown":"unknown","невідомо":"unknown"}
ASYM={"and_or","or_and","exception","override","switch"}
WORLDS={"base","changed","missing","irrelevant","partial_decided","perm_a","perm_b"}

def verify_sources():
    bridge.verify_sources()
    for p,h in bridge.pins(ROOT/"SOURCES.tsv").items():
        bridge.check_blob(ROOT.parent.parent/p,h)

def lab_pins():
    return [l.split("\t") for l in (ROOT/"LAB-SOURCES.tsv").read_text().splitlines() if l and not l.startswith("#")]

def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def order(i):return hashlib.sha256((NAME+"|"+i).encode()).hexdigest()

class RuleDev:
    def __init__(self):
        verify_sources()
        self.panel=bridge.Panel("rules");self.rows=self.panel.rows("dev")
        self.by=bridge.by_id(self.rows)
        if len(self.rows)!=224 or len({r["group_id"] for r in self.rows})!=16:raise ValueError("unexpected rule dev panel")
        stories={r["group_id"]:r for r in self.panel.build.load() if r["split"]=="dev"}
        from inverse_check import inverse
        for r in self.rows:
            if r["answer"]!=inverse(r,stories):raise ValueError("independent oracle disagreement")
        self.groups=defaultdict(dict)
        for r in self.rows:
            self.groups[r["group_id"],r["language"]][r["world"]]=r
        if len(self.groups)!=32 or any(set(m)!=WORLDS for m in self.groups.values()):
            raise ValueError("incomplete world groups")
        # Independent semantic checks, not just counts.
        for m in self.groups.values():
            if (m["base"]["answer"]==m["changed"]["answer"]
                or m["base"]["answer"]!=m["irrelevant"]["answer"]
                or GOLD[m["missing"]["answer"]]!="unknown"
                or GOLD[m["partial_decided"]["answer"]]=="unknown"
                or (m["perm_a"]["answer"]!=m["perm_b"]["answer"])!=(m["base"]["operation"] in ASYM)):
                raise ValueError("world pair semantic mismatch")

    def verify_lab(self,directory):
        d=Path(directory)
        for _,local,h in lab_pins():bridge.check_blob(d/local,h)
        source=d/"dev.jsonl";fixture=d/"fixture.jsonl";key=d/"key.jsonl"
        if source.read_bytes()!=gzip.decompress((self.panel.path/"dev.jsonl.gz").read_bytes()):
            raise ValueError("Lab source is not byte-exact frozen dev")
        src=bridge.by_id(bridge.read_jsonl(source));fs=bridge.read_jsonl(fixture);ks=bridge.read_jsonl(key)
        ids=sorted(self.by,key=order)
        if src!=self.by or list(bridge.by_id(fs))!=ids or list(bridge.by_id(ks))!=ids:
            raise ValueError("source mismatch or fixture/key order mismatch")
        for f,k in zip(fs,ks):
            i=f["id"];r=self.by[i]
            expected={"family":r["operation"],"grader":"logic","group":r["group_id"],"id":i,
                      "language":r["language"],"prompt":r["prompt"],"text":r["prompt"]+"\n"+r["answer"],
                      "topic":"civil-rule","world":r["world"]}
            if f!=expected or k!={"gold":GOLD[r["answer"]],"grader":"logic","id":i,"reference":r["answer"]}:
                raise ValueError("fixture/key field mismatch: "+i)
        m=bridge.read_json(d/"fixture.manifest.json")
        expected_counts={"civil-rule":dict(Counter(r["operation"] for r in self.rows))}
        if (m["panel"]!=NAME or m["rows"]!=224 or m["groups"]!=16
            or m["by_topic"]!=expected_counts or m["source_sha256"]!=digest(source)
            or m["panel_sha256"]!=digest(fixture) or m["key_sha256"]!=digest(key)):
            raise ValueError("manifest mismatch")
        return dict(revision=REV,rows=224,groups=16,source_sha256=digest(source),panel_sha256=digest(fixture),
                    key_sha256=digest(key),hash_order_verified=True,exact_every_field=True,manifest_verified=True)

def native_read(raws,include):
    # #2787's headers are byte-identical to #2767. Reuse verified compile
    # and transport adapter, but all rule rows use LOGIC (not VALUE).
    d=Path(include)
    for path,local,h in lab_pins():
        if local.startswith("labnn/"):bridge.check_blob(d/local,h)
    for raw in raws:
        if not isinstance(raw,str) or len(raw)>bridge.audit.MAX_CHARS:raise ValueError("bad raw output")
    with tempfile.TemporaryDirectory() as tmp:
        exe=Path(tmp)/"native_read";bridge.compile_native(d,exe)
        q="".join("logic\t"+raw.encode("utf-8").hex()+"\n" for raw in raws)
        p=subprocess.run([str(exe)],input=q,encoding="ascii",capture_output=True,check=True)
    out=p.stdout.splitlines()
    if len(out)!=len(raws):raise ValueError("native reader lost rows")
    return [None if x=="-" else bytes.fromhex(x).decode("utf-8") for x in out]

def grade_arm(d,raws,reads):
    if set(raws)!=set(d.by) or set(reads)!=set(d.by):raise ValueError("raw IDs mismatch")
    out={}
    for i,r in d.by.items():
        x=raws[i]
        if set(x)!={"id","output","finish_reason"} or x["id"]!=i:raise ValueError("raw schema mismatch")
        q=d.panel.judge(r,x["output"],x["finish_reason"])
        q.update(native_read=reads[i],native_correct=reads[i]==GOLD[r["answer"]])
        out[i]=q
    return out

PAIR_NAMES=("base_changed","base_irrelevant","missing_partial_decided","permutation_all","permutation_asymmetric","permutation_symmetric")
def pair_members(d,kind):
    if kind not in PAIR_NAMES:raise ValueError(kind)
    for (g,l),m in d.groups.items():
        if kind.startswith("permutation"):
            if kind=="permutation_asymmetric" and m["base"]["operation"] not in ASYM:continue
            if kind=="permutation_symmetric" and m["base"]["operation"] in ASYM:continue
            x,y="perm_a","perm_b"
        else:x,y={"base_changed":("base","changed"),"base_irrelevant":("base","irrelevant"),
                  "missing_partial_decided":("missing","partial_decided")}[kind]
        yield g,l,m[x]["id"],m[y]["id"]

def summarize(d,gr):
    metrics={}
    for k in ("native_correct","whole_correct","first_correct"):
        metrics[k]={"rows":[sum(g[k] for g in gr.values()),224],
                    "pairs":{kind:[sum(gr[x][k] and gr[y][k] for _,_,x,y in pair_members(d,kind)),
                                   sum(1 for _ in pair_members(d,kind))] for kind in PAIR_NAMES}}
    metrics["native_stale"]=[sum(gr[m["changed"]["id"]]["native_read"]==GOLD[m["base"]["answer"]] for m in d.groups.values()),32]
    metrics["known_stop_rows"]=sum(x["finish_reason"]!="unknown" for x in gr.values())
    return metrics

def compare(d,a,b):
    out={"panel":NAME,"before":summarize(d,a),"after":summarize(d,b),"paired":{}}
    for k in ("native_correct","whole_correct","first_correct"):
        pp={}
        for kind in PAIR_NAMES:
            pairs=[];va={};vb={}
            for g,l,x,y in pair_members(d,kind):
                i=g+"|"+l;pairs.append(dict(id=i,group_id=g,language=l))
                va[i]={k:a[x][k] and a[y][k]};vb[i]={k:b[x][k] and b[y][k]}
            pp[kind]=dict(rows=bridge.paired.transition([v[k] for v in va.values()],[v[k] for v in vb.values()]),
                          groups=bridge.paired.group_report(pairs,va,vb,k))
        out["paired"][k]=dict(rows=bridge.paired.transition([a[i][k] for i in d.by],[b[i][k] for i in d.by]),
                     groups=bridge.paired.group_report(d.rows,a,b,k),world_pairs=pp)
    return out

def main():
    p=argparse.ArgumentParser();p.add_argument("--lab-dir",required=True);p.add_argument("--result");p.add_argument("--compare-pointer",default="/compare");args=p.parse_args()
    d=RuleDev();v=d.verify_lab(args.lab_dir)
    if args.result:
        a,b=bridge.lab_arms(bridge.read_json(args.result),d.rows,args.compare_pointer)
        reads=native_read([x[i]["output"] for x in (a,b) for i in d.by],args.lab_dir)
        ga=grade_arm(d,a,dict(zip(d.by,reads[:224])));gb=grade_arm(d,b,dict(zip(d.by,reads[224:])))
        out=compare(d,ga,gb)
        out.update(fixture=v,receipt_sha256=digest(args.result),execution_provenance="caller supplied; unverified",stop="unknown (native schema)")
    else:out=v
    print(json.dumps(out,indent=2,sort_keys=True))
if __name__=="__main__":main()
