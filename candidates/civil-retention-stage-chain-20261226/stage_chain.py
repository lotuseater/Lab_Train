"""Stage-chain comparison on exact civil-quant dev receipts; no launches."""
import argparse,json,sys
from collections import Counter,defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/"civil-retention-raw-bridge-20261226"))
import bridge
from bridge import paired

STAGES=("parent","child","long")
QUEUE={
 "parent":"civil-quant-dev-v1-base-h100-r5-1226",
 "child":"civil-quant-dev-v1-c3-frombase-h100-1226",
 "long":"civil-quant-dev-v1-c3-frombase-long-h100-1226"}
TRAINED={
 "parent":"cv1-2b-base-h100-s0-r5-1225",
 "child":"c3-2b-all-text-frombase-h100-s0-1225",
 "long":"c3-2b-all-text-frombase-long-h100-s0-1226"}
KEYS=("whole_correct","whole_valid","first_correct","first_valid")

def verify_sources():
    bridge.verify_sources()
    for path,sha in bridge.pins(ROOT/"SOURCES.tsv").items():
        bridge.check_blob(ROOT.parent.parent/path,sha)

def parse_request(path):
    out={}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):continue
        key,value=line.split("=",1)
        if key=="set":
            prefix,arg,v=value.split(" ",2)
            if prefix!="run":raise ValueError("unknown set command")
            key="run."+arg;value=v
        if key in out:raise ValueError("duplicate request key")
        out[key]=value
    return out

def verify_queue(directory):
    """Verify the *queued* settings; this does not authenticate result execution."""
    p=bridge.pins(ROOT/"QUEUE-SOURCES.tsv");qs={}
    for stage,id in QUEUE.items():
        path=Path(directory)/(id+".req")
        bridge.check_blob(path,p["queue/"+id+".req"])
        q=parse_request(path)
        expected={"device":"h100","commit":bridge.LAB_REV,"experiment":"formal-stage-c",
                  "run.model":"2b","run.seed":"0","run.compare":"true","run.compare_set":"civil-quant-dev-v1",
                  "input.trained":TRAINED[stage],"run.mode":"glue_adjacent" if stage=="parent" else "all"}
        if any(q.get(k)!=v for k,v in expected.items()):raise ValueError(f"request mismatch: {stage}")
        qs[stage]=q
    def differs(a,b):
        return {k:[a.get(k),b.get(k)] for k in sorted(set(a)|set(b)) if a.get(k)!=b.get(k)}
    return dict(queued_ids=QUEUE,queued_trained=TRAINED,requests=qs,
                parent_to_child_differences=differs(qs["parent"],qs["child"]),
                child_to_long_differences=differs(qs["child"],qs["long"]),
                shared_glue=all(q["input.glue"]==qs["parent"]["input.glue"] for q in qs.values()),
                shared_specialist_weights=all(q["input.weights"]==qs["parent"]["input.weights"] for q in qs.values()),
                note="Exact queue request bytes, not attestation of completed execution, training lineage, identical original weights or matched decode configuration.")

def compare_pair(rows,a,b,keys):
    q=paired.compare(rows,a,b,keys)
    return dict(**q,whole_pairs=bridge.contrasts(rows,a,b,"quant","whole_correct"),
                   first_pairs=bridge.contrasts(rows,a,b,"quant","first_correct"))

def trajectory(rows,arms,key):
    names=list(arms)
    by=defaultdict(Counter);groups=defaultdict(list)
    for r in rows:
        i=r["id"];bits="".join(str(int(arms[s][i][key])) for s in names)
        by["all"][bits]+=1
        by["operation:"+r.get("operation","pair")][bits]+=1
        by["language:"+r.get("language","bilingual")][bits]+=1
        groups[r["group_id"]].append(bits)
    total=by["all"]
    def has(bits,one,two):
        return any(bits[i:i+2]==one and two in bits[i+1:] for i in range(len(bits)-1))
    return dict(columns=names,rows=len(rows),patterns=dict(sorted(total.items())),
        by_stratum={k:dict(sorted(v.items())) for k,v in sorted(by.items()) if k!="all"},
        rows_gain_then_loss=sum(n for b,n in total.items() if has(b,"01","10")),
        rows_loss_then_gain=sum(n for b,n in total.items() if has(b,"10","01")),
        rows_any_adjacent_loss=sum(n for b,n in total.items() if "10" in b),
        groups=len(groups),groups_any_adjacent_loss=sum(any("10" in b for b in v) for v in groups.values()),
        all_rows_correct_group_patterns=dict(sorted(Counter("".join(str(int(all(b[i]=="1" for b in v))) for i in range(len(names)))
                                                         for v in groups.values()).items())))

def pair_trajectories(rows,arms,key):
    # Pair units keep original story clustering; no extra independent groups.
    by=defaultdict(dict)
    bi=defaultdict(list)
    for r in rows:
        by[r["group_id"],r["language"]][r["world"]]=r
        bi[r["group_id"],r["world"]].append(r)
    def run(units):
        rs=[];maps={s:{} for s in arms}
        for id,g,lang,op,ids in units:
            rs.append(dict(id=id,group_id=g,language=lang,operation=op))
            for s,a in arms.items():maps[s][id]={key:all(a[i][key] for i in ids)}
        return trajectory(rs,maps,key)
    out={}
    for w in ("changed","irrelevant"):
        units=[]
        for (g,l),m in sorted(by.items()):
            units.append((g+"|"+l,g,l,m["base"]["operation"],[m["base"]["id"],m[w]["id"]]))
        out["base_"+w]=run(units)
    units=[]
    for (g,w),rs in sorted(bi.items()):
        if len(rs)!=2:raise ValueError("missing bilingual pair")
        units.append((g+"|"+w,g,"bilingual",rs[0]["operation"],[r["id"] for r in rs]))
    out["bilingual"]=run(units)
    return out

def report(receipts,pointers=None,native_include=None):
    """At most one aligned receipt per planned stage; a valid prefix is allowed."""
    names=list(receipts)
    if not names or names!=list(STAGES[:len(names)]):raise ValueError("ordered stage prefix required")
    p=bridge.Panel("quant");rows=p.rows("dev");n=len(rows)
    raw={}
    for stage,x in receipts.items():
        raw[stage]=bridge.lab_arms(x,rows,(pointers or {}).get(stage,"/compare"))
    original=raw[names[0]][0]
    exact={}
    for s in names:
        other=raw[s][0]
        equal=[r for r in rows if other[r["id"]]["output"]==original[r["id"]]["output"]]
        eg=Counter(r["group_id"] for r in equal)
        groups=Counter(r["group_id"] for r in rows)
        exact[s]=dict(exact_rows=len(equal),total_rows=n,
                      all_exact_groups=sum(eg[g]==c for g,c in groups.items()),groups=len(groups))
    common=all(x["exact_rows"]==n for x in exact.values())
    cache={}
    # Compare identical raw arms only once, without assuming original identity.
    def grade(arm):
        identity=tuple(arm[r["id"]]["output"] for r in rows)
        if identity in cache:return cache[identity]
        q={r["id"]:p.judge(r,arm[r["id"]]["output"],"unknown") for r in rows}
        if native_include is not None:
            reads=bridge.native_reads(rows,arm,native_include)
            for r in rows:q[r["id"]]["native_correct"]=reads[r["id"]]==bridge.native_gold(r)
        cache[identity]=q;return q
    one={s:(grade(a),grade(b)) for s,(a,b) in raw.items()}
    keys=list(KEYS)+(["native_correct"] if native_include is not None else [])
    within={s:compare_pair(rows,a,b,keys) for s,(a,b) in one.items()}
    drift={}
    for s in names[1:]:
        drift[s]=compare_pair(rows,one[names[0]][0],one[s][0],keys)
    out=dict(rows=n,groups=len({r["group_id"] for r in rows}),received_stages=names,
             missing_stages=[s for s in STAGES if s not in names],original_exact=exact,
             common_original_raw_exact=common,within_receipt=within,original_drift=drift,
             stop_metadata_known=0,stop_metrics_omitted=True,
             native_reader_revision=bridge.LAB_REV if native_include is not None else None,
             chain=None,interpretation="Descriptive dev-only audit. Exact raw original equality does not authenticate settings/weights/provenance. No promotion or causal inference.")
    if not common:
        out["chain_blocker"]="original raw strings differ; do not substitute a common control or combine stage trajectories"
        return out
    if len(names)<2:
        out["chain_blocker"]="only parent receipt, no cross-stage comparison yet"
        return out
    arms={"original":one["parent"][0],**{s:one[s][1] for s in names}}
    comparisons={}
    # Compare trained endpoints directly, in addition to their own original controls.
    for i,s in enumerate(names):
        for t in names[i+1:]:
            comparisons[s+"_to_"+t]=compare_pair(rows,arms[s],arms[t],keys)
    out["chain"]=dict(columns=list(arms),trained_pairwise=comparisons,
                      trajectories={k:trajectory(rows,arms,k) for k in keys},
                      whole_pair_trajectories=pair_trajectories(rows,arms,"whole_correct"),
                      first_pair_trajectories=pair_trajectories(rows,arms,"first_correct"))
    return out

def main():
    p=argparse.ArgumentParser();p.add_argument("--queue-dir",required=True)
    p.add_argument("--parent",required=True);p.add_argument("--child");p.add_argument("--long")
    for s in STAGES:p.add_argument("--"+s+"-pointer",default="/compare")
    p.add_argument("--native-include");p.add_argument("--evidence-kind",choices=("synthetic","runner_reported"),required=True)
    a=p.parse_args()
    if a.long and not a.child:p.error("long requires child")
    verify_sources();q=verify_queue(a.queue_dir)
    paths={s:getattr(a,s) for s in STAGES if getattr(a,s)}
    if len({paired.digest(v) for v in paths.values()})!=len(paths):
        raise ValueError("duplicate receipt bytes cannot establish different checkpoints")
    out=report({s:bridge.read_json(v) for s,v in paths.items()},
               {s:getattr(a,s+"_pointer") for s in STAGES},a.native_include)
    out.update(queued=q,receipt_sha256={s:paired.digest(v) for s,v in paths.items()},evidence_kind=a.evidence_kind)
    print(json.dumps(out,indent=2,sort_keys=True))
if __name__=="__main__":main()
