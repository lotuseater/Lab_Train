#!/usr/bin/env python3
"""Strict metadata-only pairing. No prompt/response/held label access."""
import argparse, collections, hashlib, json, pathlib, re, sys
from typing import NamedTuple
TOKEN="fe000e3ed39ed12b8d2481d527d44f93c65d37e87645d2dcc80d1bf9d50d2927"
ENC="dec0779b34b9600c4b6dc80143451d80df316e471fdca09619e074618f5a72c1"
CANDIDATE="c95e4c3b0cfaa51440d91daa46f7a0ef3f940902150237041132483a5cc512cd"
T_RECEIPT="3a534c0d248111cf33a9754d1187fd660ce2e122f084c35a03b6ba5a5e9be541"
H_RECEIPT="6c9d463dc2a63d9c84b28d1977f4cd4582826f3ab00af66c537a08e91502162d"
T_SOURCE="66223a9cffb891bcbca7cd9cc61af300d83a2732858066335c96410e0cb5e734"
H_SOURCE="020481835c36f445ed4bbb134476437ac42198086969eb08890358a2d07323c1"
EXCLUSIONS={
"general_text_lab_train.jsonl":"968b4ffa06dbf07634133e2db7bf76d793a9181b",
"eval_panel_v1.jsonl":"1470404e3b3306cf5a206fafbf6e414008dcf428",
"eval_confirm_v1.jsonl":"32b2d79d73c019cbe8fd80de3e3b7975ced89ce5",
"eval_check_v1.jsonl":"0b5474f76b42f5d27ccc869e3a09d5b9db8b8718",
"eval_check_v2.jsonl":"c14f984729a661a0669eff399846e0f0f1454a1f"}
COLUMNS=["id","world","topic","language","prompt_tokens","answer_tokens","token_layout_ok","node_statements","effective_row_sha256"]
HEX=re.compile(r"[0-9a-f]{64}\Z")
def require(x,why):
    if not x:raise ValueError(why)
def sha(x):return hashlib.sha256(x).hexdigest()
def compact(x):return json.dumps(x,separators=(",",":"),ensure_ascii=False).encode()
def pinned(path,h):
    require(bool(HEX.fullmatch(h)),"invalid pin");raw=pathlib.Path(path).read_bytes();require(sha(raw)==h,"file digest mismatch");return raw
def receipt(path,h):
    j=json.loads(pinned(path,h));return j["check"] if isinstance(j.get("check"),dict) else j
def check_base(j,split,source):
    k=j["key"];require(j["status"]=="pass" and j["metadata_schema"]=="memory-dose-metadata.v1","not actual metadata receipt")
    require(k["split"]==split and k["file_sha256"]==source and k["tokenizer_sha256"]==TOKEN and
            k["tokenizer_encoding_sha256"]==ENC and k["reader"]=="text-rows-3" and k["tokens"]==384 and
            k["answer_cap"]==192 and k["field"]=="text" and not k["tail"],"receipt key mismatch")
def exclusion_ids(specs):
    out=set();blobs={};pins=[]
    for path,h in specs:
        p=pathlib.Path(path);raw=pinned(path,h);git=hashlib.sha1(("blob "+str(len(raw))+"\0").encode()+raw).hexdigest()
        require(p.name not in blobs,"duplicated exclude filename");blobs[p.name]=git;pins.append([p.name,h,git])
        for line in raw.splitlines():
            if line.strip():
                rid=json.loads(line)["id"];require(isinstance(rid,str) and rid,"empty exclude id");out.add(rid)
    require(blobs==EXCLUSIONS and len(out)==1387,"wrong historical exclusion provenance")
    return out,sorted(pins)
class Row(NamedTuple):
    id:str; world:str; topic:str; lang:str; p:int; a:int; layout:bool; statements:int; digest:str
def rows_of(rows):
    out=[Row(*r) for r in rows]
    require(len({r.id for r in out})==len(out),"duplicate ids")
    for r in out:
        require(r.id and r.world and r.lang in ("en","uk") and r.layout is True and r.statements>0
                and 0<r.p and 0<r.a<=192 and r.p+r.a<=384 and HEX.fullmatch(r.digest),"invalid full row metadata")
    return out
def sig(r):return (r.lang,r.p,r.a)
def key(r):return (sha(("hope-ordinary-match-v1:"+r.world).encode()),r.id)
def choose(teacher,candidates,n=200):
    t=collections.defaultdict(list);c=collections.defaultdict(list)
    for r in teacher:t[sig(r)].append(r)
    for r in candidates:
        if r.lang=="en":c[sig(r)].append(r)
    for a in c.values():a.sort(key=key,reverse=True)
    availability={k:min(len(v),len(c[k])) for k,v in t.items()}
    # One row per teacher world per pass; all candidate worlds unique. Tie-breaks
    # depend only on identity metadata, never labels or answer text.
    byworld=collections.defaultdict(list)
    for r in teacher:byworld[r.world].append(r)
    for a in byworld.values():a.sort(key=key)
    order=sorted(byworld,key=lambda w:sha(("hope-teacher-match-v1:"+w).encode()))
    pairs=[]
    used_world=set()
    while len(pairs)<n:
        before=len(pairs)
        for w in order:
            pool=byworld[w]
            i=next((i for i,r in enumerate(pool) if c[sig(r)]),None)
            if i is None:continue
            r=pool.pop(i);x=c[sig(r)].pop();require(x.world not in used_world,"duplicate ordinary world");used_world.add(x.world)
            pairs.append((r,x))
            if len(pairs)==n:break
        if len(pairs)==before:break
    return availability,pairs
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--teacher",required=True);p.add_argument("--held",required=True)
    p.add_argument("--candidate",nargs=2,required=True,metavar=("PATH","SHA256"))
    p.add_argument("--exclude",nargs=2,action="append",required=True,metavar=("FILE","SHA256"))
    p.add_argument("--plan-out",help="optional selected pair identity manifest only (not Stage C plan or admission)")
    args=p.parse_args()
    teach=receipt(args.teacher,T_RECEIPT);held=receipt(args.held,H_RECEIPT)
    check_base(teach,"teacher",T_SOURCE);check_base(held,"held",H_SOURCE)
    require(teach["columns"]==COLUMNS and sha(compact(teach["rows"]))==teach["row_metadata_sha256"] and len(teach["rows"])==4096,"teacher metadata mismatch")
    require(set(held)=={"program","status","key","all","metadata_schema","admission","held_deny_ids","held_deny_worlds","held_deny_sha256"},"held content is not deny-only")
    hid,hw=held["held_deny_ids"],held["held_deny_worlds"]
    require(len(hid)==720 and len(hw)==48 and sha(compact([hid,hw]))==held["held_deny_sha256"],"held denyset identity")
    hid,hw=set(hid),set(hw);ex,epins=exclusion_ids(args.exclude)
    c=json.loads(pinned(*args.candidate))
    require(c["schema"]=="ordinary-long-candidate-metadata.v1" and c["source_sha256"]==CANDIDATE and c["tokenizer_sha256"]==TOKEN and
            c["encoding_sha256"]==ENC and c["reader"]=="text-rows-3" and c["tokens"]==384 and c["answer_cap"]==192 and
            c["tokenizer_split"]==teach["key"]["tokenizer_split"]==held["key"]["tokenizer_split"],"candidate key mismatch")
    require(c["raw_rows"]==79872 and c["raw_by_language"]=={"en":73728,"uk":6144} and c["columns"]==COLUMNS and
            sha(compact(c["rows"]))==c["rows_sha256"],"candidate metadata mismatch")
    require(sum(c["rejected"].values())+len(c["rows"])==79872,"missing candidate accounting")
    t=rows_of(teach["rows"]);cand=rows_of(c["rows"])
    require(len({r.world for r in cand})==len(cand),"candidate worlds not unique")
    require(all(r.id.startswith("hope-long-ordinary-20270101-r2-") and r.world==r.id+"-world" and
        r.topic in ("ordinary-long-math-control","ordinary-long-language-logic") for r in cand),"candidate namespace/topic")
    require(not {r.id for r in cand}&({r.id for r in t}|hid|ex) and not {r.world for r in cand}&({r.world for r in t}|hw),"candidate overlaps original or held")
    require(not {r.id for r in t}&hid and not {r.world for r in t}&hw,"teacher overlaps held")
    t=[r for r in t if r.id not in ex];require(len(t)==4093,"historic exclusion mismatch")
    teacher=[r for r in t if r.topic=="exact_geometry_version_teacher"]
    require(len(teacher)==256 and len({r.world for r in teacher})==64 and len({sig(r) for r in teacher})==36,"teacher population differs")
    av,pairs=choose(teacher,cand)
    histogram=[[p,a,len([r for r in teacher if sig(r)==("en",p,a)]),len([r for r in cand if sig(r)==("en",p,a)]),n]
               for (_,p,a),n in sorted(av.items())]
    manifest={"schema":"ordinary-control-pair-selection.v1","teacher_receipt_sha256":T_RECEIPT,"candidate_receipt_sha256":args.candidate[1],
              "candidate_source_sha256":CANDIDATE,"held_receipt_sha256":H_RECEIPT,"held_deny_sha256":held["held_deny_sha256"],
              "native_exclusion_files":epins,"native_exclusion_union_sha256":sha(compact(sorted(ex))),"node_filter":"disabled (actual historical no node memory)",
              "tokenizer_sha256":TOKEN,"encoding_sha256":ENC,"pairs":[[r.id,x.id,r.p,r.a,r.digest,x.digest] for r,x in pairs]}
    result={"eligible_candidates_by_language":dict(collections.Counter(r.lang for r in cand)),"max_unique_exact_pairs":sum(av.values()),
            "matched_pairs_selected":len(pairs),"teacher_worlds_selected":len({r.world for r,_ in pairs}),"joint_signature_histogram":histogram,
            "gate_200":len(pairs)==200,"manifest_sha256":sha(compact(manifest)),
            "status":"metadata-only pair selection; still requires reviewed bank materialization and actual fixed replay admission"}
    # Never write a partial plan; a shortfall must remain a measured blocker.
    if args.plan_out:
        require(len(pairs)==200,"fewer than 200 genuine matched worlds; no pair manifest written")
        with open(args.plan_out,"x",encoding="utf-8") as f:f.write(compact(manifest).decode()+"\n")
    print(json.dumps(result,sort_keys=True,indent=2))
def selftest():
    def row(i,world,p=234,a=9,lang="en"):
        return Row(i,world,"ordinary-long-math-control",lang,p,a,True,5,"a"*64)
    ts=[row("t0","A"),row("t1","A",235),row("t2","B"),row("t3","C",236)]
    cs=[row("c0","D"),row("c1","E"),row("c2","F",235),row("c3","G",236,10),row("c4","H",236,9,"uk")]
    a,p=choose(ts,cs,4);require(sum(a.values())==3 and len(p)==3,"exact pair gate")
    require(choose(list(reversed(ts)),list(reversed(cs)),4)==(a,p),"deterministic order")
    require(all(sig(t)==sig(c) for t,c in p),"exact slot mismatch")
    require(len({c.world for _,c in p})==3,"reused candidate world")
    negatives=0
    for v in [[list(cs[0]),list(cs[0])],[list(cs[0][:-1])+["bad"]],[list(cs[0][:4])+[383,9,True,5,"a"*64]]]:
        try:rows_of(v)
        except ValueError:negatives+=1
    require(negatives==3,"negative metadata fixture")
    print(json.dumps({"selftest":"pass","fixture_only":True,"negative_checks":negatives}))
if __name__=="__main__":
    if sys.argv[1:]==["--selftest"]:selftest()
    else:main()

