"""Build public evaluation prompts and separate keys. No training split."""
import hashlib,json
from pathlib import Path
from stories import STORIES
ROOT=Path(__file__).resolve().parent
LANGS=("uk","en")
SPLITS=("dev","test")
TAIL={"uk":'Дай дві короткі відповіді як JSON-об’єкт із полями "evidence" (перша) і "detail" (друга).',
      "en":'Give two short answers as a JSON object with fields "evidence" (first) and "detail" (second).'}
def dumps(x):
    return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"))
def build():
    for group,(split,topic,genre,setting,langs) in STORIES.items():
        for lang,l in langs.items():
            for a in (0,1):
                for b in (0,1):
                    parts=[l["a"][a],l["b"][b]]
                    if l["order"]=="ba":parts.reverse()
                    prompt=" ".join([l["opening"],*parts,l["question"],TAIL[lang]])
                    ident="natural-dual-"+hashlib.sha256(f"{group}|{lang}|{a}|{b}".encode()).hexdigest()[:24]
                    yield dict(id=ident,prompt=prompt),dict(id=ident,split=split,group=group,topic=topic,genre=genre,setting=setting,language=lang,a=a,b=b,aliases={"evidence":l["aa"][a],"detail":l["bb"][b]})
def write(root=ROOT):
    rows=list(build())
    for split in SPLITS:
        selected=[(p,k) for p,k in rows if k["split"]==split]
        for i,name in enumerate((f"{split}.jsonl",f"{split}.key.ndjson")):
            (root/name).write_text("".join(dumps(pair[i])+"\n" for pair in selected),encoding="utf-8")
def read(path):
    return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines()]
if __name__=="__main__":write()
