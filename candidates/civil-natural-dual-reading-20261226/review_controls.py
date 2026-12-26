"""Artificial completion streams, generated from frozen keys; never model receipts."""
import json
from build import dumps
from paired_review import keys_for,extended,paired_extended,WORDS,CHOICES
from audit import predictions as legacy
MODES=("gold","both_wrong","mixed_cross","uk_only","en_only","detail_error_uk",
       "unknown_as_no","unknown_as_yes","all_yes_consent","all_unknown_consent",
       "other_consent","invalid_consent","wrong_language_consent")
def predictions(keys,mode):
    if mode=="gold":return legacy(keys,"gold")
    if mode=="both_wrong":return legacy(keys,"wrong_both")
    if mode not in MODES:raise ValueError(mode)
    idx={(k["group"],k["language"],k["a"],k["b"]):k for k in keys}
    out=[]
    for k in keys:
        g,l,a,b=(k[x] for x in ("group","language","a","b"));ai,bi=a,b
        wrong=(mode=="mixed_cross" and ((l=="uk" and a==1) or (l=="en" and b==1))) or (mode=="uk_only" and l=="en") or (mode=="en_only" and l=="uk")
        if wrong:ai,bi=1-a,1-b
        if mode=="detail_error_uk" and l=="uk":bi=1-b
        q={f:vs[0] for f,vs in idx[g,l,ai,bi]["aliases"].items()}
        invalid=False
        if g in CHOICES:
            gold=CHOICES[g][a]
            if gold=="U" and mode=="unknown_as_no":q["evidence"]=WORDS[l]["N"][0]
            if gold=="U" and mode=="unknown_as_yes":q["evidence"]=WORDS[l]["Y"][0]
            if mode=="all_yes_consent":q["evidence"]=WORDS[l]["Y"][0]
            if mode=="all_unknown_consent":q["evidence"]=WORDS[l]["U"][0]
            if mode=="other_consent":q["evidence"]="?"
            if mode=="wrong_language_consent":q["evidence"]=WORDS["en" if l=="uk" else "uk"][gold][0]
            if mode=="invalid_consent":invalid=True
        out.append({"id":k["id"],"raw":"unstructured" if invalid else dumps(q)})
    return out
def run():
    out={"kind":"artificial completion controls only","splits":{}}
    for s in ("dev","test"):
        k,pins=keys_for(s)
        p={m:predictions(k,m) for m in MODES}
        report={m:extended(k,v) for m,v in p.items()}
        out["splits"][s]={"source_git_blobs":pins,"controls":report,
            "gold_to_detail_error_uk":paired_extended(k,p["gold"],p["detail_error_uk"]),
            "mixed_to_gold":paired_extended(k,p["mixed_cross"],p["gold"])}
    return out
if __name__=="__main__":print(json.dumps(run(),ensure_ascii=False,sort_keys=True,separators=(",",":")))
