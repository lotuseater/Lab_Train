"""Verify rendered signed implications by exhaustive models, not generator clauses."""
import argparse, hashlib, json, re
from collections import Counter,defaultdict
from itertools import product
from pathlib import Path
from build import FORMS,OPS

def lines(p):return [json.loads(l) for l in p.read_text().splitlines()]
def load(data,split):
 if split=="train":return [r for p in sorted(data.glob("train-*.jsonl")) for r in lines(p)]
 inputs=[r for p in sorted(data.glob("held-input-*.jsonl")) for r in lines(p)]
 keys=[r for p in sorted(data.glob("held-key-*.jsonl")) for r in lines(p)]
 index={(r["group_id"],r["language"],r["variant"]):r for r in keys}
 assert len(index)==len(keys)==len(inputs)
 for r in inputs:
  k=index[(r["group_id"],r["language"],r["variant"])]
  assert [q["id"] for q in r["queries"]]==[q["id"] for q in k["queries"]]
  r.update({**k,"queries":[{**q,**v} for q,v in zip(r["queries"],k["queries"])]})
 return inputs

def parse(premises,lang,who):
 rs=[]
 for sentence in premises[:-1].split(". "):
  if lang=="en":
   m=re.fullmatch(r"If (\w+) (has|lacks) tag (\S+), then (\w+) (has|lacks) tag (\S+)",sentence)
   sign="has"
  else:
   m=re.fullmatch(r"Якщо об’єкт (\w+) (має|не має) мітку «([^»]+)», то об’єкт (\w+) (має|не має) мітку «([^»]+)»",sentence)
   sign="має"
  assert m and m[1]==m[4]==who,sentence
  rs.append((m[3],m[2]==sign,m[6],m[5]==sign))
 return rs

def model_pairs(rs,a,b):
 tags=sorted({t for x,_,y,_ in rs for t in (x,y)})
 out=set()
 for bits in product((False,True),repeat=len(tags)):
  v=dict(zip(tags,bits))
  if all(v[x]!=s or v[y]==t for x,s,y,t in rs):out.add((v[a],v[b]))
 return out

def solve(op,pairs):
 # Accepting assignments encoded as (A,B) bit indices 00=0, 01=1, 10=2, 11=3.
 masks={"and":8,"not_and":7,"or":14,"neither":1,"a_not_b":4,"not_a_b":2,
        "a_implies_b":11,"b_implies_a":13,"equiv":9,"xor":6}
 vals={bool(masks[op]&(1<<(2*a+b))) for a,b in pairs}
 assert vals
 return "true" if vals=={True} else "false" if vals=={False} else "unknown"

def verify(data):
 manifest=json.loads((data/"MANIFEST.json").read_text())
 assert set(manifest["files"])=={p.name for p in data.glob("*.jsonl")}
 for name,stats in manifest["files"].items():
  p=data/name;assert hashlib.sha256(p.read_bytes()).hexdigest()==stats["sha256"]
  r=lines(p);assert len(r)==stats["contexts"] and sum(len(x["queries"]) for x in r)==stats["prompts"]
 report={}; ids=set();prompts=set();lex=defaultdict(set);names=defaultdict(set)
 for split in ("train","held"):
  groups=defaultdict(dict); counts=Counter();types=Counter();nqueries=0
  for r in load(data,split):
   lang=r["language"];who=r["target"];a,b=r["tags"];prefix,_,empty=r["prefix"].split("\n")
   assert not empty and r["split"]==split
   rs=parse(prefix,lang,who); pairs=model_pairs(rs,a,b)
   assert {x for x,_ in pairs}=={False,True} and {y for _,y in pairs}=={False,True},r["group_id"]
   assert len(pairs)==4 if r["variant"]=="cut" else len(pairs) in (2,3)
   names[split].add(who);lex[split].update(t for x,_,y,_ in rs for t in (x,y))
   got={}
   for q in r["queries"]:
    op=q["op"]; ident=q["id"];prompt=r["prefix"]+q["question"]+"\nAnswer:"
    assert ident not in ids and prompt not in prompts and op not in got
    ids.add(ident);prompts.add(prompt)
    expected=FORMS[split][lang][OPS.index(op)].format(n=who,a=a if lang=="en" else f"«{a}»",b=b if lang=="en" else f"«{b}»")
    assert q["question"]==expected
    gold=solve(op,pairs); assert q["answer"]==gold,(ident,gold,q["answer"])
    got[op]=gold;counts[(lang,r["variant"],op,gold)]+=1;nqueries+=1
   assert set(got)==set(OPS)
   key=(lang,r["variant"]);assert key not in groups[r["group_id"]]
   groups[r["group_id"]][key]=(prefix,got,r["kind"],len(rs))
  distinguishing=Counter();changed=Counter()
  for wid,c in groups.items():
   assert len(c)==4
   for lang in ("en","uk"):
    intact=c[(lang,"intact")];cut=c[(lang,"cut")]
    assert intact[2:]==cut[2:] and Counter(intact[0].split())==Counter(cut[0].split())
    assert intact[0]!=cut[0]
    assert all(v=="unknown" for v in cut[1].values())
    n=sum(intact[1][op]!=cut[1][op] for op in OPS)
    assert n>0;distinguishing[lang]+=1;changed[lang]+=n
   assert c[("en","intact")][1:]==c[("uk","intact")][1:]
   types[c[("en","intact")][2]]+=1
  assert set(types.values())=={6}
  report[split]={"worlds":len(groups),"contexts":len(groups)*4,"prompts":nqueries,"changed_answers":dict(changed),"distinguishing_worlds":dict(distinguishing),
                 "relation_types":dict(types),"label_counts":{"/".join(k):v for k,v in sorted(counts.items())}}
 assert names["train"].isdisjoint(names["held"]) and lex["train"].isdisjoint(lex["held"])
 return {"distinct_prompts":len(prompts),"unique_ids":len(ids),"splits":report}

if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("data",type=Path);print(json.dumps(verify(p.parse_args().data),indent=2))
