#!/usr/bin/env python3
"""Evaluation-only W72 order and fact-binding controls (BOARD 10953/10962).
Source is the exact w72 dev/words/long gzip bytes. Never use for CE.
Order only on declarative logic and conditional-probability records.
Binding swaps just two source-person names in two fact spans, retaining
the source question and the entire word multiset. Drop ambiguous or
non-answer-changing swaps, count exclusions. Independent replay below.
"""
from __future__ import annotations
import collections, copy, gzip, hashlib, itertools, json, random, re, sys
from fractions import Fraction
from pathlib import Path
SEED=122930
FIELDS={"r_fact":("who","trait"),"r_not":("who","trait"),"r_if":("trait","trait2"),
"r_ifnot":("trait","trait2"),"r_and":("trait","trait2","trait3"),"q_logic":("who","trait"),
"c_start":("who","n","items"),"c_find":("who","n"),"c_lose":("who","n"),"c_give":("who","other","n"),
"q_count":("who","items"),"ch_base":("x","on","k"),"ch_rule":("y","state","x","on","k"),"q_chance":("x","on")}
def dump(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"))
def sha(x):return hashlib.sha256(x).hexdigest()
def blob_sha(x):return hashlib.sha1(b"blob "+str(len(x)).encode()+b"\0"+x).hexdigest()
def logic_models(stmts,who,trait):
    # Exhaustive semantic oracle; traits in these rows are few. Prune facts,
    # check every assignment against each independent implication.
    facts={}
    rules=[]
    vocab={trait}
    for k,a in stmts:
        vocab.update(v for f,v in a.items() if f.startswith("trait"))
        if k in ("r_fact","r_not"):
            if a["who"]==who:
                t=a["trait"]; flag=k=="r_fact"
                if t in facts and facts[t]!=flag: return set()
                facts[t]=flag
        else:rules.append((k,a))
    free=sorted(vocab-facts.keys()); possible=set()
    for bits in itertools.product((False,True),repeat=len(free)):
        m={**facts,**dict(zip(free,bits))}
        good=True
        for k,a in rules:
            p=m[a["trait"]];q=m[a["trait2"]]
            if k=="r_if":good=not p or q
            elif k=="r_ifnot":good=not p or not q
            elif k=="r_and":good=not(p and q) or m[a["trait3"]]
            else:raise ValueError(k)
            if not good:break
        if good:possible.add(m[trait])
        if len(possible)==2:break
    return possible
def logic_ans(stmts,q):
    who=q[1]["who"];t=q[1]["trait"]
    people={a["who"] for k,a in stmts if k in ("r_fact","r_not")}|{who}
    results={w:logic_models(stmts,w,t) for w in people}
    if any(not a for a in results.values()):return None
    bits=results[who];return "unknown" if len(bits)==2 else "true" if True in bits else "false"
def count_ans(stmts,q):
    holdings={}
    for k,a in stmts:
        w=a["who"];n=a["n"]
        if k=="c_start":
            if w in holdings:return None
            holdings[w]=n
        elif w not in holdings:return None
        elif k=="c_find":holdings[w]+=n
        elif k=="c_lose":holdings[w]-=n
        elif k=="c_give":
            other=a["other"]
            if other not in holdings or other==w:return None
            holdings[w]-=n;holdings[other]+=n
        else:raise ValueError(k)
        if any(v<0 for v in holdings.values()):return None
    return str(holdings[q[1]["who"]])
def chance_ans(stmts,q):
    bases={};ons={};rules=collections.defaultdict(list)
    for k,a in stmts:
        if a["x"] in ons and ons[a["x"]]!=a["on"]:return None
        ons[a["x"]]=a["on"]
        if k=="ch_base":
            if a["x"] in bases:return None
            bases[a["x"]]=Fraction(a["k"],10)
        elif k=="ch_rule":rules[a["x"]].append(a)
        else:raise ValueError(k)
    seen=set()
    def prob(x):
        if x in bases:return bases[x]
        if x in seen:raise ValueError("cycle")
        seen.add(x);rs=rules[x]
        if len(rs)!=2 or rs[0]["y"]!=rs[1]["y"]:raise ValueError("bad conditional pair")
        y=rs[0]["y"];p=prob(y)
        a,b=sorted(rs,key=lambda a:a["state"]!=ons[y])
        if a["state"]!=ons[y] or b["state"]==ons[y]:raise ValueError("bad state")
        seen.remove(x)
        return p*Fraction(a["k"],10)+(1-p)*Fraction(b["k"],10)
    p=prob(q[1]["x"])
    if q[1]["on"]!=ons[q[1]["x"]]:p=1-p
    scaled=p*10
    # Exact half-step: do not make an arbitrary rounding choice for new data.
    if scaled.denominator==2:return None
    return f"{int(scaled+Fraction(1,2))*10} percent"
def answer(r,stmts):
    return {"logic":logic_ans,"counts":count_ans,"ahead":chance_ans}[r["subject"]](stmts,r["question"])
def spans(r):
    p=r["prompt"].encode();ends=r["statement_ends"]
    assert len(ends)==len(r["statements"]) and len(ends)+1==len(r["wording"]["templates"])
    assert p[r["question_end"]:]==b"\nAnswer:"
    a=[p[i:j].decode().strip() for i,j in zip([0]+ends,ends)]
    q=p[ends[-1]:r["question_end"]].decode().strip()
    assert (" ".join(a)+"\n"+q+"\nAnswer:")==r["prompt"],(r["split"],r["index"])
    return a,q
def formal(stmts,q,gold):
    return " "+"; ".join(k+"("+", ".join(str(a[f]) for f in FIELDS[k])+")" for k,a in stmts+[q])+f" => {gold}."
def variant(r,stmts,parts,q,order,gold,arm,edit=None):
    rr=copy.deepcopy(r)
    st=[stmts[i] for i in order];text=[parts[i] for i in order]
    cur=0;ends=[]
    for t in text:
        cur+=len(t.encode());ends.append(cur);cur+=1
    body=" ".join(text)+"\n"+q
    rr.update(statements=st,prompt=body+"\nAnswer:",statement_ends=ends,question_end=len(body.encode()),
              answer=gold,formal=formal(st,r["question"],gold),
              worked=" Exact independently replayed answer: "+gold+".",
              paired_source_id=f'{r["split"]}:{r["index"]}',control_arm=arm,
              source_statement_order=order)
    rr["wording"]["templates"]=[r["wording"]["templates"][i] for i in order]+[r["wording"]["templates"][-1]]
    if edit:rr["binding_swap"]=edit
    assert spans(rr)==(text,q)
    return rr
def name_swap_span(text,old,new):
    out,n=re.subn(r"(?<![\w])"+re.escape(old)+r"(?![\w])",lambda _:new,text)
    if n!=1:return None
    # A second owner in the same fact would make this a different manipulation.
    if re.search(r"(?<![\w])"+re.escape(new)+r"(?![\w])",text):return None
    return out
def tokens(s):return collections.Counter(re.findall(r"[\w]+|[^\w\s]",s.casefold()))
def main():
    inp,out,pin=sys.argv[1:4];inp=Path(inp);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    manifest={"source":"reasoning-formal-curve-20261225/w72","source_commit":pin,
              "seed":SEED,"purpose":"evaluation-only","sources":{},"files":{},"counts":{}}
    for split in ("dev","words","long"):
        raw=(inp/(split+".jsonl.gz")).read_bytes()
        rows=[json.loads(x) for x in gzip.decompress(raw).splitlines()]
        manifest["sources"][split]={"sha256":sha(raw),"git_blob":blob_sha(raw),"rows":len(rows)}
        outrows=collections.defaultdict(list);ct=collections.Counter()
        for r in rows:
            subj=r["subject"];ct["source/"+subj]+=1
            try:a,q=spans(r)
            except AssertionError:ct["excluded/unaligned-text/"+subj]+=1;continue
            st=r["statements"];g=answer(r,st)
            if g!=r["answer"]:
                ct["excluded/source-gold-mismatch-or-half-step/"+subj]+=1;continue
            order=list(range(len(st)));rng=random.Random(f"{SEED}:{split}:{r['index']}")
            rng.shuffle(order)
            if order==list(range(len(st))):order=order[1:]+order[:1]
            if subj in ("logic","ahead"):
                assert answer(r,[st[i] for i in order])==g
                v=variant(r,st,a,q,order,g,"shuffle")
                assert tokens(v["prompt"])==tokens(r["prompt"]) and v["prompt"]!=r["prompt"]
                outrows["shuffle"].append(v);ct["shuffle/"+subj]+=1
            if subj not in ("logic","counts"):continue
            eligible=("r_fact","r_not") if subj=="logic" else ("c_start","c_find","c_lose")
            pairs=[(i,j) for i in range(len(st)) for j in range(i+1,len(st))
                   if st[i][0] in eligible and st[j][0] in eligible and st[i][1]["who"]!=st[j][1]["who"]]
            rng.shuffle(pairs)
            for i,j in pairs:
                x,y=st[i][1]["who"],st[j][1]["who"]
                ai=name_swap_span(a[i],x,y);aj=name_swap_span(a[j],y,x)
                if ai is None or aj is None:continue
                ss=copy.deepcopy(st);ss[i][1]["who"]=y;ss[j][1]["who"]=x
                gg=answer(r,ss)
                if gg is None or gg==g:continue
                aa=a.copy();aa[i]=ai;aa[j]=aj
                meta={"indices":[i,j],"old_owners":[x,y],"new_owners":[y,x],"source_answer":g}
                v=variant(r,ss,aa,q,list(range(len(st))),gg,"reassign",meta)
                if tokens(v["prompt"])!=tokens(r["prompt"]):continue
                assert v["prompt"]!=r["prompt"] and v["question"]==r["question"]
                outrows["reassign"].append(v);ct["reassign/"+subj]+=1
                parent=copy.deepcopy(r);parent.update(paired_source_id=v["paired_source_id"],control_arm="original",source_statement_order=list(range(len(st))))
                edited=copy.deepcopy(v)
                pair=[parent,edited];rng.shuffle(pair)
                for pair_pos,row in enumerate(pair):
                    row["source_index"]=r["index"];row["index"]=2*r["index"]+pair_pos
                outrows["binding_pairs"].extend(pair)
                ct[f"transition/{subj}/{g}->{gg}"]+=1
                if subj=="logic":
                    assert answer(r,[ss[k] for k in order])==gg
                    vv=variant(r,ss,aa,q,order,gg,"shuffle_reassign",meta)
                    assert tokens(vv["prompt"])==tokens(r["prompt"])
                    outrows["shuffle_reassign"].append(vv);ct["shuffle_reassign/"+subj]+=1
                break
            else:ct["excluded/no_clean_changed_binding/"+subj]+=1
        for arm,rs in outrows.items():
            assert len({(r["paired_source_id"],r["control_arm"]) for r in rs})==len(rs)
            data=b"".join((dump(r)+"\n").encode() for r in rs)
            dest=out/arm/(split+".jsonl.gz");dest.parent.mkdir(exist_ok=True)
            dest.write_bytes(gzip.compress(data,compresslevel=9,mtime=0))
            manifest["files"][str(dest.relative_to(out))]={"rows":len(rs),"sha256":sha(dest.read_bytes()),
              "git_blob":blob_sha(dest.read_bytes()),"plain_sha256":sha(data),
              "subjects":dict(collections.Counter(r["subject"] for r in rs))}
        manifest["counts"][split]=dict(sorted(ct.items()))
    (out/"MANIFEST.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
    print(json.dumps(manifest["counts"],indent=2))
if __name__=="__main__":main()
