"""Public evaluation-only civilian bilingual general-capability checks."""
from collections import Counter, defaultdict
from pathlib import Path
import gzip,json,re,unicodedata
ROOT=Path(__file__).resolve().parent
SPLITS=("dev","test")
SKILLS=("arithmetic","time","reference","science","language")
LANGS=("uk","en")
WORLDS=("base","changed","irrelevant")
def norm(s):
    s=unicodedata.normalize("NFC",s).casefold().translate(str.maketrans({"’":"'","ʼ":"'","‘":"'"}))
    s=" ".join(s.split())
    return s.rstrip(".!?").rstrip()
def words(s):return re.findall(r"\w+",norm(s))
def load():
    out={}
    for line in (ROOT/"stories.psv").read_text().splitlines():
        if not line or line.startswith("#"):continue
        g,s,skill,l,context,r0,r1,d0,d1,q0,q1,a0,a1=line.split("|")
        if (g,l) in out:raise ValueError("duplicate story")
        if s not in SPLITS or skill not in SKILLS or l not in LANGS:raise ValueError("schema")
        if context.count("{r}")!=1 or context.count("{d}")!=1 or r0==r1 or d0==d1 or q0==q1:raise ValueError("contrast")
        aliases=[a0.split("~"),a1.split("~")]
        sets=[{norm(a) for a in aa} for aa in aliases]
        if any(not aa or "" in aa for aa in sets) or sets[0]&sets[1]:raise ValueError("ambiguous answer")
        out[g,l]=dict(split=s,skill=skill,context=context,relevant=(r0,r1),distractor=(d0,d1),questions=(q0,q1),aliases=aliases)
    for g,l in out:
        a,b=out[g,l],out[g,LANGS[1-LANGS.index(l)]]
        if (a["split"],a["skill"])!=(b["split"],b["skill"]):raise ValueError("bilingual split mismatch")
    return out
def build():
    rows=[]
    for (g,l),f in load().items():
        for w in WORLDS:
            r=int(w=="changed");d=int(w=="irrelevant")
            c=f["context"].format(r=f["relevant"][r],d=f["distractor"][d])
            for q,question in enumerate(f["questions"]):
                rows.append(dict(id=f"cgr26-{g}-{w}-{l}-{q}",group_id=g,split=f["split"],skill=f["skill"],language=l,
                    world=w,question=q,eval_only=True,prompt=c+"\n"+question,
                    answer=f["aliases"][r][0],accepted=f["aliases"][r]))
    return rows
def write(rows):
    for s in SPLITS:
        with (ROOT/f"{s}.jsonl.gz").open("wb") as raw:
            with gzip.GzipFile(filename="",mode="wb",fileobj=raw,mtime=0) as f:
                for r in rows:
                    if r["split"]==s:f.write((json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n").encode())
if __name__=="__main__":
    rows=build();write(rows);print(Counter(r["split"] for r in rows))
