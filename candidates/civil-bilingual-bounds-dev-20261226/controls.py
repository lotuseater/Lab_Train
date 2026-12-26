"""Fixed synthetic envelopes across existing dev panels; no human ratings."""
import argparse,json,subprocess,sys
from bounds import Panel,DIRS,report,compare,sample_pairs
def run(name):
    p=Panel(name);gold={r["id"]:r["answer"] for r in p.rows}
    u={r["id"]:("unmapped explanatory prose" if r["language"]=="uk" else r["answer"]) for r in p.rows}
    both={r["id"]:"unmapped explanatory prose" for r in p.rows}
    out={k:report(p,v)["overall"] for k,v in (("gold",gold),("uk_unmapped",u),("both_unmapped",both))}
    if name=="rule":
        tr={r["id"]:("nevidomo" if r["language"]=="uk" and r["answer"]=="невідомо" else r["answer"]) for r in p.rows}
        out["transliteration"]=report(p,tr)["overall"]
    extra={}
    if name=="quant":
        m=sample_pairs(p,gold,u,bytes(range(32)),2)
        extra={"synthetic_sample_population":m["population_pairs"],"synthetic_sample_pairs":m["sample_pairs"],"strata":[{k:x[k] for k in ("stratum","population_pairs","sample_pairs","inclusion_fraction")} for x in m["strata"]]}
    return dict(panel=name,cases=out,delta_gold_to_uk_unmapped=compare(p,gold,u)["difference_both_correct_interval"],**extra)
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("panel",choices=(*DIRS,"all"));a=ap.parse_args()
    if a.panel=="all":print(json.dumps({"evidence_kind":"synthetic_only","panels":{n:json.loads(subprocess.check_output([sys.executable,__file__,n])) for n in DIRS}},indent=2,sort_keys=True))
    else:print(json.dumps(run(a.panel),indent=2,sort_keys=True))
