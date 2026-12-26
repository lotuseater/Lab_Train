"""Deterministic public prompt format-transfer panel. No train split."""
from pathlib import Path
import hashlib,json
from stories import STORIES
ROOT=Path(__file__).resolve().parent
SPLITS=("dev","test")
LANGS=("uk","en")
MODES=("plain","object")
TAIL={
 "uk":{"plain":"Подай лише коротку відповідь українською, одним рядком, без пояснення.",
       "object":'Подай лише JSON-об’єкт з одним полем "answer", у якому коротка відповідь українською як рядок; без пояснення.'},
 "en":{"plain":"Give only a short answer in English on one line, without explanation.",
       "object":'Give only a JSON object with one field "answer", containing the short answer in English as a string; no explanation.'}}
def dumps(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"))
def read(path):return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines()]
def build():
    for g,(s,t,genre,langs) in STORIES.items():
        for l,d in langs.items():
            for a in (0,1):
                base=d["text"][a]+" "+d["question"]
                for m in MODES:
                    i="civil-format-"+hashlib.sha256(f"{g}|{l}|{a}|{m}".encode()).hexdigest()[:24]
                    yield dict(id=i,prompt=base+" "+TAIL[l][m]),dict(id=i,split=s,group=g,topic=t,genre=genre,language=l,world=a,mode=m,aliases=d["aliases"][a],foil=d["aliases"][1-a],other=d["other"])
def write(root=ROOT):
    rows=list(build())
    for s in SPLITS:
        rr=[(p,k) for p,k in rows if k["split"]==s]
        for i,n in enumerate((f"{s}.jsonl",f"{s}.key.ndjson")):
            (root/n).write_text("".join(dumps(x[i])+"\n" for x in rr),encoding="utf-8")
if __name__=="__main__":write()
