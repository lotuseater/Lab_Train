"""Owner-only wrapper for #202 blinded review; no ratings are inferred."""
import argparse,hashlib,hmac,json,os,secrets,sys
from pathlib import Path
from pair_audit import ROOT,verify_sources,read_lines,sha
verify_sources()
sys.path.insert(0,str(ROOT.parent/"civil-semantic-completion-20261226"))
import review as old

PUBLIC_FIELDS={"review_id","prompt","output","finish_reason","rubric","record_sha256"}
RATING_FIELDS=(old.FIELDS-{"arm","id"})|{"review_id"}
def serialized(x):return json.dumps(x,ensure_ascii=False,separators=(",",":"),sort_keys=True).encode()
def digest(x):return sha(serialized(x))
def keyfile(path):
    p=Path(path);k=p.read_bytes()
    if len(k)!=32:raise ValueError("owner key must be exactly 32 bytes")
    return k
def mac(key,domain,data):
    if len(key)!=32:raise ValueError("invalid key")
    return hmac.new(key,domain.encode()+b"\0"+data,hashlib.sha256).hexdigest()
def create_key(path):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"wb") as f:f.write(secrets.token_bytes(32))
def project(packet,key,slot):
    """Return randomized reviewer packet and private lookup, never expose lookup."""
    if slot not in ("a","b"):raise ValueError("separate reviewer slot required")
    p=old.index_packet(packet);public=[];lookup={}
    # Bind to all source records, invariant to original ordering.
    packet_hash=digest(sorted(old.digest(x) for x in p.values()))
    for identity,r in p.items():
        rid=mac(key,"id/"+slot,serialized([packet_hash,*identity,old.digest(r)]))
        x={"review_id":rid,**{f:r[f] for f in ("prompt","output","finish_reason","rubric")}}
        x["record_sha256"]=digest(x)
        if rid in lookup:raise ValueError("opaque ID collision")
        lookup[rid]=(r,x);public.append(x)
    public.sort(key=lambda x:mac(key,"order/"+slot,x["review_id"].encode()))
    return public,lookup
def validate_public(public,expected):
    if public!=expected or any(set(x)!=PUBLIC_FIELDS for x in public):raise ValueError("review packet differs from owner projection")
def restore(packet,key,slot,public,ratings):
    exp,lookup=project(packet,key,slot)
    validate_public(public,exp)
    seen=set();restored=[]
    for r in ratings:
        if not isinstance(r,dict) or set(r)!=RATING_FIELDS:raise ValueError("rating schema mismatch")
        rid=r["review_id"]
        if not isinstance(rid,str) or rid not in lookup or rid in seen:raise ValueError("foreign/duplicate opaque review ID")
        seen.add(rid);original,shown=lookup[rid]
        if r["record_sha256"]!=shown["record_sha256"]:raise ValueError("rating not bound to public record")
        restored.append({**{f:r[f] for f in RATING_FIELDS-{"review_id","record_sha256"}},
                         "id":original["id"],"arm":original["arm"],"record_sha256":old.digest(original)})
    if seen!=set(lookup):raise ValueError("incomplete independent rating")
    return restored
def reconcile(packet,key,a_public,a_ratings,b_public,b_ratings):
    a=restore(packet,key,"a",a_public,a_ratings)
    b=restore(packet,key,"b",b_public,b_ratings)
    report=old.reconcile(packet,a,b)
    unresolved=sum(any(r[f]=="cannot_determine" for r in (x["first"],x["second"])
                       for f in ("answer_status","explanation_status","consistency")) for x in report["records"])
    report["unresolved_either_reviewer"]=unresolved
    report["review_blinding_note"]="Opaque per-slot IDs and separately shuffled order; hides explicit arm/ID, not any content cues or collusion. No authenticated independence."
    return report
def write_lines(path,rs):
    with Path(path).open("x",encoding="utf-8") as f:
        for r in rs:f.write(json.dumps(r,ensure_ascii=False)+"\n")
def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest="op",required=True)
    a=sub.add_parser("keygen");a.add_argument("key")
    a=sub.add_parser("emit");a.add_argument("source");a.add_argument("key");a.add_argument("slot",choices=("a","b"));a.add_argument("output")
    a=sub.add_parser("reconcile");a.add_argument("source");a.add_argument("key")
    for f in ("a_public","a_ratings","b_public","b_ratings"):a.add_argument(f)
    a=sub.parse_args()
    if a.op=="keygen":create_key(a.key);return
    packet=read_lines(a.source);k=keyfile(a.key)
    if a.op=="emit":write_lines(a.output,project(packet,k,a.slot)[0]);return
    print(json.dumps(reconcile(packet,k,*[read_lines(getattr(a,f)) for f in ("a_public","a_ratings","b_public","b_ratings")]),ensure_ascii=False,indent=2))
if __name__=="__main__":main()
