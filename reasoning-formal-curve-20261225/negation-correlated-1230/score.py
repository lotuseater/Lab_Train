"""Score complete cut/intact pairs only, plus per-op/gold and world accuracy."""
import argparse,json
from collections import Counter,defaultdict
from pathlib import Path
from verify import load,lines

def score(keys,predictions):
 expected={q["id"] for r in keys for q in r["queries"]}
 pred={}
 for p in predictions:
  ident=p["id"]
  if ident not in expected or ident in pred:raise ValueError("unexpected/repeated id "+ident)
  pred[ident]=p["answer"].strip().lower() if isinstance(p["answer"],str) else ""
 rows=defaultdict(Counter);pairs=defaultdict(dict);worlds=defaultdict(list)
 for r in keys:
  lang=r["language"];kind=r["kind"];variant=r["variant"]
  for q in r["queries"]:
   y=q["answer"];op=q["op"];good=pred.get(q["id"])==y
   for key in (lang,f"{lang}/{kind}/{variant}",f"{lang}/{op}/{y}"):
    rows[key].update(n=1,correct=int(good))
   pairs[(r["group_id"],lang,op)][variant]=(y,good)
   worlds[(r["group_id"],lang)].append(good)
 for (_,lang,_),v in pairs.items():
  assert set(v)=={"intact","cut"}
  if v["intact"][0]!=v["cut"][0]:
   rows[f"{lang}/strict-changed-pair"].update(n=1,correct=int(v["intact"][1] and v["cut"][1]))
 for (_,lang),v in worlds.items():
  assert len(v)==20;rows[f"{lang}/strict-world"].update(n=1,correct=int(all(v)))
 return dict(sorted(rows.items()))
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("data",type=Path);p.add_argument("predictions",type=Path);a=p.parse_args()
 print(json.dumps(score(load(a.data,"held"),lines(a.predictions)),indent=2))
