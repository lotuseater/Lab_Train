"""Missing/invalid predictions are wrong; strict matched-world and scope tests."""
import argparse,json
from collections import Counter,defaultdict
from pathlib import Path
from verify import load,lines

def score(keys,predictions):
 expected={i for r in keys for v in r["variants"] for i in v["ids"]};pred={}
 for p in predictions:
  i=p["id"]
  if i not in expected or i in pred:raise ValueError("unexpected or duplicate id "+i)
  pred[i]=p["answer"].strip().lower() if isinstance(p["answer"],str) else ""
 rows=defaultdict(Counter)
 def add(key,ok):rows[key].update(n=1,correct=int(ok))
 for r in keys:
  lang=r["language"];shape="x".join(map(str,r["shape"]));correct=[];gold=[]
  for v in r["variants"]:
   g=v["answers"];c=[pred.get(i)==y for i,y in zip(v["ids"],g)];gold.append(g);correct.append(c)
   for j,q in enumerate(r["queries"]):
    for key in (lang,lang+"/"+shape,lang+"/"+q["op"]+"/"+str(q["polarity"])+"/"+g[j]):add(key,c[j])
   for i in range(0,12,2):add(lang+"/strict-negation",c[i] and c[i+1])
   for i,j in ((0,2),(4,6),(1,3),(5,7)):
    if g[i]!=g[j]:add(lang+"/strict-order-contrast",c[i] and c[j])
   add(lang+"/strict-context",all(c))
  for j in range(12):
   if gold[0][j]!=gold[1][j]:add(lang+"/strict-edited-fact-pair",correct[0][j] and correct[1][j])
  add(lang+"/strict-world",all(correct[0]) and all(correct[1]))
 return dict(sorted(rows.items()))
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("data",type=Path);p.add_argument("predictions",type=Path);a=p.parse_args()
 print(json.dumps(score(load(a.data,"held"),lines(a.predictions)),indent=2))
