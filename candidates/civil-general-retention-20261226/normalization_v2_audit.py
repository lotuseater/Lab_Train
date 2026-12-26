"""Differential regression, authored probes; not independent model/human output."""
import json
from collections import defaultdict,Counter
from build import SPLITS,norm
from score import exact,load_split
import score_dual as v1
import score_triple as v2
from normalization_audit import probes as previous_probes

def audit(rows):
    old=v1.alias_map();extra=v2.extension_map()
    counts=defaultdict(Counter)
    def probe(row,kind,answer,expected):
        gold1=v1.canonical(row,row["answer"],old);gold2=v2.canonical(row,row["answer"],old,extra)
        a=norm(answer) in {norm(x) for x in row["accepted"]}
        b=v1.canonical(row,answer,old)==gold1
        c=v2.canonical(row,answer,old,extra)==gold2
        for label in (kind,"all_"+expected):
            d=counts[label];d["total"]+=1;d["strict_accept"]+=a;d["v1_accept"]+=b;d["v2_accept"]+=c
            d["newly_accepted"]+=c and not b;d["previously_accepted_rejected"]+=b and not c
            d["v2_policy_error"]+=c!=(expected=="positive")
    for row,kind,ans,expected in previous_probes(rows):
        probe(row,"v1_frozen_positive" if expected else "v1_frozen_negative",ans,"positive" if expected else "negative")
    all_new={a for m in extra.values() for a in m}
    for r in rows:
        g,l,q=r["group_id"],r["language"],r["question"]
        gold=v1.canonical(r,r["answer"],old)
        local=extra.get((g,l,q),{})
        prefix="Відповідь: " if l=="uk" else "Answer: "
        neg="не " if l=="uk" else "not "
        for a in sorted(all_new):
            if a in local:
                expected="positive" if local[a]==gold else "negative"
                for v in (a,prefix+a,a.upper()+"."):
                    probe(r,"new_local_equivalent" if expected=="positive" else "new_opposite_class",v,expected)
                if expected=="positive":
                    for v in (neg+a,prefix+neg+a):
                        probe(r,"new_negated",v,"negative")
                    for v in (a+" / "+r["answer"],a+"; "+("можливо, ні" if l=="uk" else "possibly not")):
                        probe(r,"new_ambiguous_or_extra",v,"unsupported")
            else:
                # Closed policy: no new alias accepted across non-registered scope.
                probe(r,"unregistered_scope",a,"unsupported")
        if g=="ticket-exchange" and l=="uk":
            for a in ("у Романа","в Романа","у Данила","в Данила"):
                probe(r,"possession_not_intended_recipient",a,"unsupported")
        if g in v1.NUMBER_GROUPS|v1.CLOCK_GROUPS:
            a=r["answer"]
            unit=(" банок" if l=="uk" else " items") if g in v1.NUMBER_GROUPS else (" год" if l=="uk" else " hrs")
            for v in (a+unit, "**"+a+"**",("Відповідь - " if l=="uk" else "Answer - ")+a):
                probe(r,"format_excluded",v,"unsupported")
    return {k:dict(v) for k,v in sorted(counts.items())}

def paired_control(rs):
    old=v1.alias_map();extra=v2.extension_map()
    before={r["id"]:r["answer"] for r in rs};after=dict(before)
    for r in rs:
        g,l,q=r["group_id"],r["language"],r["question"]
        c=v1.canonical(r,r["answer"],old)
        variants=sorted(a for a,i in extra.get((g,l,q),{}).items() if i==c)
        if variants:after[r["id"]]=variants[0]
    t=v2.triple(rs,before,after)
    def summary(x):
        return {k:x[k] for k in ("improved","regressed","group_macro_delta","group_count")}
    return dict(changed_answers=sum(before[i]!=after[i] for i in before),strict=summary(t["strict"]),v1=summary(t["v1"]),v2=summary(t["v2"]))

if __name__=="__main__":
    v2.verify_sources()
    result={s:dict(probes=audit(load_split(s)),paired_format_control=paired_control(load_split(s))) for s in SPLITS}
    print(json.dumps(result,sort_keys=True,indent=2))
