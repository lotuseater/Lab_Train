"""Independent finite-model oracle; reconstruct matrices from rendered text."""
import argparse,hashlib,json,re
from collections import Counter,defaultdict
from itertools import permutations,product
from pathlib import Path
from build import FORMS,OPS

def lines(p):return [json.loads(s) for s in p.read_text().splitlines()]
def load(data,split):
 if split=="train":return [r for p in sorted(data.glob("train-*.jsonl")) for r in lines(p)]
 inputs=[r for p in sorted(data.glob("held-input-*.jsonl")) for r in lines(p)]
 keys=[r for p in sorted(data.glob("held-key-*.jsonl")) for r in lines(p)]
 index={(r["group_id"],r["language"]):r for r in keys}
 assert len(inputs)==len(keys)==len(index)
 for r in inputs:
  k=index[(r["group_id"],r["language"])]
  assert len(k["queries"])==len(r["queries"]) and [x["ids"] for x in k["variants"]]==[x["ids"] for x in r["variants"]]
  k={**k,"queries":[dict(**q,question=s) for q,s in zip(k["queries"],r["queries"])],
     "variants":[{**a,**b} for a,b in zip(k["variants"],r["variants"])]}
  r.update(k)
 return inputs

def parse(prefix,lang):
 evidence,instruction,end=prefix.split("\n");assert instruction and end==""
 parts=evidence[:-1].split(". ");assert len(parts)>2 and evidence.endswith(".")
 markers=("Robots: ","Stations: ") if lang=="en" else ("Роботи: ","Станції: ")
 assert parts[0].startswith(markers[0]) and parts[1].startswith(markers[1])
 rows=parts[0][len(markers[0]):].split(", ");cols=parts[1][len(markers[1]):].split(", ")
 assert len(set(rows))==len(rows)>0 and len(set(cols))==len(cols)>0 and set(rows).isdisjoint(cols)
 known={}
 for p in parts[2:]:
  if lang=="en":
   m=re.fullmatch(r"Robot (\w+) (visited|did not visit) station (\w+)",p);yes="visited"
  else:
   m=re.fullmatch(r"Робот (\w+) (відвідав|не відвідав) станцію (\w+)",p);yes="відвідав"
  assert m and m[1] in rows and m[3] in cols,p
  pos=(rows.index(m[1]),cols.index(m[3]));assert pos not in known
  known[pos]=int(m[2]==yes)
 matrix=[[known.get((i,j),2) for j in range(len(cols))] for i in range(len(rows))]
 return matrix,rows,cols

def canonical(m):
 # Independent approach: sorting permuted rows removes explicit row permutation.
 def canon(t):
  return min(tuple(sorted(tuple(row[j] for j in p) for row in t)) for p in permutations(range(len(t[0]))))
 c=canon(m)
 if len(m)==len(m[0]):c=min(c,canon(list(zip(*m))))
 return (len(m),len(m[0]),c)

def solve(m):
 nr,nc=len(m),len(m[0]);un=[(i,j) for i in range(nr) for j in range(nc) if m[i][j]==2];assert len(un)<=8
 vals=[set() for _ in OPS]
 for assignment in product((0,1),repeat=len(un)):
  edges={(i,j) for i in range(nr) for j in range(nc) if m[i][j]==1}
  edges.update(pos for pos,v in zip(un,assignment) if v)
  row_deg=Counter(i for i,_ in edges);col_deg=Counter(j for _,j in edges)
  answers=[len(row_deg)==nr,any(v==nr for v in col_deg.values()),
           len(col_deg)==nc,any(v==nc for v in row_deg.values()),len(edges)==nr*nc,bool(edges)]
  for s,v in zip(vals,answers):s.add(v)
 flip={"true":"false","false":"true","unknown":"unknown"}
 out=[]
 for s in vals:
  v="true" if s=={True} else "false" if s=={False} else "unknown";out.extend((v,flip[v]))
 return out

def verify(data):
 manifest=json.loads((data/"MANIFEST.json").read_text())
 assert set(manifest["files"])=={p.name for p in data.glob("*.jsonl")}
 for name,stats in manifest["files"].items():
  p=data/name;assert hashlib.sha256(p.read_bytes()).hexdigest()==stats["sha256"]
  r=lines(p);assert len(r)==stats["groups"] and sum(len(x["queries"])*len(x["variants"]) for x in r)==stats["prompts"]
 report={};ids=set();prompts=set();allcanon=set();names=defaultdict(set)
 for split in ("train","held"):
  worlds=defaultdict(dict);counts=Counter();shape_counts=Counter();changed=Counter();scope=Counter();classes=Counter();cases=Counter()
  for r in load(data,split):
   lang=r["language"];fam=r["family"];wid=r["group_id"];assert r["split"]==split and fam in ((0,1) if split=="train" else (2,3))
   assert lang not in worlds[wid];assert len(r["queries"])==12 and len(r["variants"])==2
   for i,q in enumerate(r["queries"]):
    assert q["op"]==OPS[i//2] and q["polarity"]==i%2 and q["question"]==FORMS[lang][fam][i//2][i%2]
   matrices=[];answers=[];prefixes=[]
   for i,v in enumerate(r["variants"]):
    assert v["variant"]==i
    m,rows,cols=parse(v["prefix"],lang);names[split].update(rows+cols)
    assert [len(m),len(m[0])]==r["shape"]
    a=solve(m);assert a==v["answers"],(wid,lang,i,a,v["answers"])
    matrices.append(m);answers.append(a);prefixes.append(v["prefix"])
    assert len(v["ids"])==12
    for j,q in enumerate(r["queries"]):
     ident=v["ids"][j];prompt=v["prefix"]+q["question"]+"\nAnswer:"
     assert ident not in ids and prompt not in prompts
     ids.add(ident);prompts.add(prompt);y=a[j];counts[(lang,q["op"],str(q["polarity"]),y)]+=1;classes[(lang,y)]+=1
    scope[lang]+=a[0]!=a[2] or a[4]!=a[6]
   m,n=matrices
   diffs=[(x,y) for r1,r2 in zip(m,n) for x,y in zip(r1,r2) if x!=y]
   assert sorted(diffs)==[(0,1),(1,0)]
   assert Counter(prefixes[0].split())==Counter(prefixes[1].split())
   ch=sum(x!=y for x,y in zip(answers[0],answers[1]));assert ch>=2
   changed[lang]+=ch
   cases[lang]+=1
   worlds[wid][lang]=(matrices,answers,r["shape"],fam)
  for v in worlds.values():
   assert v["en"]==v["uk"]
   matrices,_,shape,_=v["en"];shape_counts["x".join(map(str,shape))]+=1
   for m in matrices:
    c=canonical(m);assert c not in allcanon,"canonical matrix leak";allcanon.add(c)
  assert len(worlds)==(64 if split=="train" else 48)
  report[split]=dict(world_pairs=len(worlds),prompts=sum(counts.values()),shape_counts=dict(shape_counts),changed_answers=dict(changed),
      scope_distinguishing_contexts=dict(scope),label_counts={"/".join(k):v for k,v in sorted(classes.items())},
      by_operator={"/".join(k):v for k,v in sorted(counts.items())})
 assert names["train"].isdisjoint(names["held"])
 return dict(distinct_prompts=len(prompts),canonical_matrices=len(allcanon),splits=report)
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("data",type=Path);print(json.dumps(verify(p.parse_args().data),indent=2))
