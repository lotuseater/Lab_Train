"""Dev-only auxiliary language-pair scoring; never changes frozen verdicts."""
from collections import Counter, defaultdict
from pathlib import Path
import argparse,gzip,hashlib,json,re,sys

ROOT=Path(__file__).resolve().parent
REPO=ROOT.parent.parent
DIRS={k:ROOT.parent/("civil-"+v+"-20261226") for k,v in {
    "order":"overlap-order-dev","notebook":"scoped-notebooks",
    "quant":"quantitative-retention","rule":"rule-reading-retention",
    "general":"general-retention"}.items()}
KEYS={
    "order":("group_id","current","other","direct","target","variant"),
    "notebook":("group_id","difficulty","owner","slot","edit","scope","time","copy","task"),
    "quant":("group_id","world"),"rule":("group_id","world"),
    "general":("group_id","world","question")}
EXPECTED={"order":4608,"notebook":3072,"quant":96,"rule":224,"general":180}
LABELS={"en":{"yes":"yes","no":"no","unknown":"unknown","inconsistent":"inconsistent"},
        "uk":{"так":"yes","ні":"no","невідомо":"unknown","суперечність":"inconsistent"}}
CELLS=("both_correct","uk_only","en_only","neither")
NEITHER=("same_known_wrong","different_known_wrong","uk_unmapped","en_unmapped","both_unmapped")
def sha(data):return hashlib.sha256(data).hexdigest()
def verify_sources():
    for line in (ROOT/"SOURCES.tsv").read_text().splitlines():
        if not line or line.startswith("#"):continue
        path,h=line.split("\t");b=(REPO/path).read_bytes()
        if hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()!=h:raise ValueError("source drift "+path)
def strict(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("duplicate JSON key")
        d[k]=v
    return d
def read_lines(path):
    return [json.loads(l,object_pairs_hook=strict) for l in Path(path).read_text().splitlines()]
def predictions(path):
    p={}
    for r in read_lines(path):
        if not isinstance(r,dict) or set(r)!={"id","answer"} or not isinstance(r["id"],str) or not isinstance(r["answer"],str) or r["id"] in p:raise ValueError("prediction schema/duplicate")
        p[r["id"]]=r["answer"]
    return p
def pair_key(panel,r):return tuple(r[k] for k in KEYS[panel])
class Panel:
    def __init__(self,name):
        verify_sources()
        self.name=name;d=DIRS[name]
        sys.path.insert(0,str(d))
        if name=="order":
            import order_audit as s
            self.rows=s.rows()
        else:
            import score as s
            fs=[d/f"dev.{l}.jsonl.gz" for l in ("en","uk")] if name=="notebook" else [d/"dev.jsonl.gz"]
            self.rows=[json.loads(l,object_pairs_hook=strict) for f in fs for l in gzip.open(f,"rt")]
        if Path(s.__file__).parent!=d:raise ValueError("fresh process required for each panel")
        self.s=s
        if len(self.rows)!=EXPECTED[name] or any(r["split"]!="dev" for r in self.rows) or len({r["id"] for r in self.rows})!=len(self.rows):raise ValueError("unexpected source rows")
        self.pairs={}
        for r in self.rows:
            k=pair_key(name,r);p=self.pairs.setdefault(k,{})
            if r["language"] not in ("uk","en") or r["language"] in p:raise ValueError("duplicate language pair")
            p[r["language"]]=r
        if any(set(p)!={"uk","en"} for p in self.pairs.values()):raise ValueError("incomplete language pair")
        # General free text: only the current and the explicitly authored alternate
        # world aliases share cross-language concept IDs, not arbitrary words.
        self.aliases={}
        if name=="general":
            for r in self.rows:
                k=(r["group_id"],r["question"],r["language"])
                a=self.aliases.setdefault(k,{})
                cls="changed" if r["world"]=="changed" else "base"
                for t in r["accepted"]:
                    x=s.norm(t)
                    if x in a and a[x]!=cls:raise ValueError("ambiguous source alias")
                    a[x]=cls
        for p in self.pairs.values():
            g=[self.atom(r,r["answer"]) for r in p.values()]
            if None in g or g[0]!=g[1]:raise ValueError("cross-language gold mismatch")
    def atom(self,r,value):
        """Known comparable concept, or None (unresolved; not a wrong label)."""
        n=self.name;s=self.s
        if n=="order":return s.canonical(r,value)
        if n=="notebook":return s.canonical(r["task"],value)
        if n=="general":return self.aliases[r["group_id"],r["question"],r["language"]].get(s.norm(value))
        x=s.canonical(value)
        if n=="quant" and r["operation"]!="boundary":
            return ("number",x) if x is not None and re.fullmatch(r"-?[0-9]+",x) else None
        labels=LABELS[r["language"]]
        if n=="quant":labels={k:v for k,v in labels.items() if v in ("yes","no")}
        else:labels={k:v for k,v in labels.items() if v in ("yes","no","unknown")}
        return labels.get(x)
    def exact(self,r,value):
        n=self.name;s=self.s
        if n=="general":return s.norm(value) in {s.norm(a) for a in r["accepted"]}
        if n in ("order","notebook"):return self.atom(r,value)==self.atom(r,r["answer"])
        return s.canonical(value)==r["answer"]
    def check(self,pred):
        if set(pred)!={r["id"] for r in self.rows} or any(not isinstance(v,str) for v in pred.values()):raise ValueError("exact complete prediction IDs required")
    def classify(self,pred):
        self.check(pred);result={}
        for k,p in self.pairs.items():
            u,e=p["uk"],p["en"];uv,ev=pred[u["id"]],pred[e["id"]]
            uc,ec=self.exact(u,uv),self.exact(e,ev)
            ua,ea=self.atom(u,uv),self.atom(e,ev)
            cell="both_correct" if uc and ec else "uk_only" if uc else "en_only" if ec else "neither"
            sub=None
            if cell=="neither":
                sub=("both_unmapped" if ua is None and ea is None else "uk_unmapped" if ua is None
                     else "en_unmapped" if ea is None else "same_known_wrong" if ua==ea else "different_known_wrong")
            result[k]=dict(cell=cell,neither=sub,known_agreement=ua is not None and ea is not None and ua==ea,
                           both_known=ua is not None and ea is not None,
                           same_raw_unmapped=ua is None and ea is None and uv==ev)
        return result
    def report(self,pred):
        rs=self.classify(pred)
        def summarize(items):
            vals=list(items);c=Counter(x["cell"] for x in vals);w=Counter(x["neither"] for x in vals if x["neither"])
            return dict(pairs=len(vals),correctness={k:c[k] for k in CELLS},
                        neither={k:w[k] for k in NEITHER},
                        known_agreement=sum(x["known_agreement"] for x in vals),both_known=sum(x["both_known"] for x in vals),
                        same_raw_both_unmapped=sum(x["same_raw_unmapped"] for x in vals),
                        uk_correct=c["both_correct"]+c["uk_only"],en_correct=c["both_correct"]+c["en_only"])
        by=defaultdict(list)
        for k,v in rs.items():by[k[0]].append(v)
        gs={k:summarize(v) for k,v in sorted(by.items())}
        st=defaultdict(list)
        for k,p in self.pairs.items():
            r=p["en"]
            for f in ("operation","skill","task","variant","world","requirement"):
                if f in r:st[f+":"+r[f]].append(rs[k])
        return dict(panel=self.name,split="dev",overall=summarize(rs.values()),groups=gs,
                    strata={k:summarize(v) for k,v in sorted(st.items())},
                    group_macro_both_correct=sum(x["correctness"]["both_correct"]/x["pairs"] for x in gs.values())/len(gs))
    def compare(self,before,after):
        a,b=self.classify(before),self.classify(after)
        def matrix(key,cats):
            label=lambda v: "not_neither" if v is None else v
            return {label(i):{label(j):sum(x[key]==i and b[k][key]==j for k,x in a.items()) for j in cats} for i in cats}
        return {"before":self.report(before),"after":self.report(after),"correctness_transitions":matrix("cell",CELLS),
                "neither_transitions":matrix("neither",(*NEITHER,None)),
                "note":"auxiliary paired development diagnostic; not independent pairs or a model/receipt identity check"}
def main():
    p=argparse.ArgumentParser();p.add_argument("panel",choices=DIRS);p.add_argument("predictions");p.add_argument("--after");a=p.parse_args()
    panel=Panel(a.panel);b=predictions(a.predictions)
    result=panel.compare(b,predictions(a.after)) if a.after else panel.report(b)
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
