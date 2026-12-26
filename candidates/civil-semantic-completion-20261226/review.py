"""Validate two separate manual annotations of one blinded review packet.

Agreement is not truth, and caller-supplied reviewer IDs do not prove
independence. Keep the result auxiliary; never replace frozen scores.
"""
from collections import Counter
from pathlib import Path
import argparse,hashlib,json,re
from semantic import VERSION,sha,bridge

ANSWER={"correct","incorrect","conflicting","no_final_answer","cannot_determine"}
EXPLANATION={"none","consistent","incorrect","contradictory","cannot_determine"}
CONSISTENCY={"consistent","contradictory","no_assertion","cannot_determine"}
FIELDS={"arm","id","record_sha256","reviewer","answer_status","explanation_status",
        "consistency","spans","note"}

def digest(record):
    return sha(json.dumps(record,ensure_ascii=False,sort_keys=True,separators=(",",":")))

def index_packet(packet):
    out={}
    for r in packet:
        if not isinstance(r,dict) or set(r)!={"arm","id","prompt","output","raw_sha256","prompt_sha256","finish_reason","rubric"}:
            raise ValueError("packet schema mismatch")
        if any(not isinstance(v,str) for v in r.values()) or r["rubric"]!=VERSION:
            raise ValueError("packet version/type mismatch")
        if r["raw_sha256"]!=sha(r["output"]) or r["prompt_sha256"]!=sha(r["prompt"]):
            raise ValueError("packet content drift")
        if r["arm"] not in {"before","after"} or r["finish_reason"] not in bridge.audit.REASONS:
            raise ValueError("bad packet identity or stop")
        k=(r["arm"],r["id"])
        if k in out:raise ValueError("duplicate packet identity")
        out[k]=r
    if not out:raise ValueError("empty packet")
    # Verify membership, exact prompt, bounded output against frozen dev.
    # Only packet content is shown to reviewers; the verifier sees the key.
    from semantic import Dev
    d=Dev()
    for (_,i),r in out.items():
        if i not in d.index or r["prompt"]!=d.index[i]["prompt"]:raise ValueError("foreign/context-cut packet")
        d.panel.judge(d.index[i],r["output"],r["finish_reason"])
    return out

def index_review(records,packet):
    out={};reviewers=set()
    for r in records:
        if not isinstance(r,dict) or set(r)!=FIELDS:
            raise ValueError("review schema mismatch")
        if not all(isinstance(r[k],str) for k in FIELDS-{"spans"}):raise ValueError("review types")
        k=(r["arm"],r["id"])
        if k not in packet or k in out:raise ValueError("foreign or duplicate review")
        p=packet[k]
        if r["record_sha256"]!=digest(p):raise ValueError("review does not bind packet record")
        if (not r["reviewer"].strip() or len(r["reviewer"])>100 or not r["note"].strip()
            or len(r["note"])>1600):raise ValueError("reviewer/note required, bounded")
        if r["answer_status"] not in ANSWER or r["explanation_status"] not in EXPLANATION or r["consistency"] not in CONSISTENCY:
            raise ValueError("unknown category")
        if not isinstance(r["spans"],list) or len(r["spans"])>32:
            raise ValueError("bad spans")
        requires_span=(r["answer_status"] in {"correct","incorrect","conflicting"} or
                       r["explanation_status"] in {"consistent","incorrect","contradictory"} or
                       r["consistency"]=="contradictory")
        if requires_span and not r["spans"]:raise ValueError("claim requires exact output evidence")
        for s in r["spans"]:
            if not isinstance(s,dict) or set(s)!={"start","end","quote"}:
                raise ValueError("span schema")
            a,b=s["start"],s["end"]
            if type(a) is not int or type(b) is not int or not 0<=a<b<=len(p["output"]) or p["output"][a:b]!=s["quote"]:
                raise ValueError("span not literal raw substring")
        out[k]=r;reviewers.add(r["reviewer"])
    if set(out)!=set(packet) or len(reviewers)!=1:raise ValueError("complete review from one named reviewer required")
    return out,next(iter(reviewers))

def reconcile(packet,one,two):
    p=index_packet(packet);a,ar=index_review(one,p);b,br=index_review(two,p)
    if ar.strip().casefold()==br.strip().casefold():raise ValueError("distinct reviewer identities required")
    keys=("answer_status","explanation_status","consistency")
    agreement=Counter();joint=0;records=[]
    for k in sorted(p):
        diff=[f for f in keys if a[k][f]!=b[k][f]]
        agreement.update(f for f in keys if f not in diff)
        joint+=not diff
        records.append(dict(arm=k[0],id=k[1],record_sha256=digest(p[k]),
             first={f:a[k][f] for f in keys},second={f:b[k][f] for f in keys},
             agreement=not diff,disagreed_axes=diff,
             disposition="adjudication_required" if diff else "two_reviewers_agreed"))
    return dict(rubric=VERSION,packet_rows=len(p),reviewers=[ar,br],axis_agreement={k:agreement[k] for k in keys},
                joint_agreement=joint,disagreement=len(p)-joint,records=records,
                caveat="caller-supplied identities and agreement do not prove reviewer independence or correctness; no frozen score replacement")

def main():
    p=argparse.ArgumentParser();p.add_argument("packet")
    p.add_argument("first");p.add_argument("second");a=p.parse_args()
    print(json.dumps(reconcile(*[bridge.read_jsonl(x) for x in (a.packet,a.first,a.second)]),indent=2,ensure_ascii=False))
if __name__=="__main__":main()
