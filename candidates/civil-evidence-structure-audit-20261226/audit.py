"""Prompt-only, nonlexical diagnostics responding to board 3232.
No model training beyond small CPU classifiers. No active dataset admission.
"""
from collections import Counter,defaultdict
from itertools import combinations
from pathlib import Path
import gzip,hashlib,json,re,unicodedata
import sklearn
from sklearn.feature_extraction import DictVectorizer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline

ROOT=Path(__file__).resolve().parent
PUNCT=".,;:!?()[]«»—–-'’"
TOKEN=re.compile(r"\w+",re.UNICODE)

def features(prompt,structure=True):
    """Shape-only features. No token identities leave this function."""
    result={}
    def part(s,prefix):
        toks=TOKEN.findall(s.casefold())
        c=Counter(toks)
        result.update({prefix+"chars":len(s),prefix+"bytes":len(s.encode()),
            prefix+"tokens":len(toks),prefix+"types":len(c),
            prefix+"repeat_tokens":sum(v-1 for v in c.values()),
            prefix+"max_repeat":max(c.values(),default=0),
            prefix+"digits":sum(x.isdigit() for x in s),
            prefix+"upper":sum(x.isupper() for x in s),
            prefix+"spaces":sum(x.isspace() for x in s),
            prefix+"word_len1":sum(len(t)==1 for t in toks),
            prefix+"word_len2":sum(len(t)==2 for t in toks),
            prefix+"word_len3to5":sum(3<=len(t)<=5 for t in toks),
            prefix+"word_len6plus":sum(len(t)>=6 for t in toks)})
        for i,x in enumerate(PUNCT):result[prefix+"punct"+str(i)]=s.count(x)
    part(prompt,"global_")
    if structure:
        lines=prompt.splitlines()
        sentences=[s for s in re.split(r"(?<=[.!?;])\s+",prompt) if s]
        result["line_count"]=len(lines);result["sentence_count"]=len(sentences)
        for key,parts in (("line",lines),("sent",sentences)):
            for i,s in enumerate(parts):part(s,f"{key}{i}_")
    return result

def read():
    banks=defaultdict(list)
    for line in (ROOT/"SOURCES.tsv").read_text().splitlines()[1:]:
        bank,path,sha=line.split("\t")
        file=ROOT/".."/".."/path
        data=file.read_bytes()
        if hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()!=sha:raise ValueError(path)
        banks[bank].extend(json.loads(l) for l in gzip.decompress(data).decode().splitlines() if l)
    return banks

def changed_pairs(bank,rows):
    d=defaultdict(list)
    for r in rows:
        if bank=="172":k=(r["group_id"],r["language"],r["first_sign"],r["second_sign"],r["syntax"],r["style"],r["order"])
        elif bank=="171":k=(r["case_id"],r["template_id"])
        else:k=(r["group_id"],r["language"],r["template_id"])
        d[k].append(r)
    return [(a,b) for rs in d.values() for a,b in combinations(rs,2) if a["label"]!=b["label"]]

def run(bank,rows,language,structure,method):
    rs=[r for r in rows if r["language"]==language]
    fit=[r for r in rs if r["split"]=="train"]
    v=DictVectorizer(sparse=False)
    X=v.fit_transform([features(r["prompt"],structure) for r in fit]);y=[r["label"] for r in fit]
    if method=="forest":model=RandomForestClassifier(n_estimators=128,max_depth=8,random_state=26,n_jobs=1)
    else:model=make_pipeline(StandardScaler(),LogisticRegression(max_iter=2000,random_state=26))
    model.fit(X,y)
    out={}
    for split in ("train","dev","test"):
        selected=[r for r in rs if r["split"]==split]
        yp=model.predict(v.transform([features(r["prompt"],structure) for r in selected]))
        pred={r["id"]:p for r,p in zip(selected,yp)}
        def ok(r):return pred[r["id"]]==r["label"]
        groups=defaultdict(list)
        for r in selected:groups[r["group_id"]].append(r)
        pairs=changed_pairs(bank,selected)
        out[split]=dict(correct=sum(map(ok,selected)),total=len(selected),
            majority=Counter(r["label"] for r in selected)[Counter(y).most_common(1)[0][0]],
            paired_both_correct=sum(ok(a) and ok(b) for a,b in pairs),paired_total=len(pairs),
            groups={g:[sum(map(ok,m)),len(m)] for g,m in groups.items()})
    return out

def main():
    banks=read()
    result={"sklearn":sklearn.__version__,"banks":{}}
    for bank,rows in sorted(banks.items()):
        result["banks"][bank]={l:{f"{shape}-{method}":run(bank,rows,l,shape=="position",method)
            for shape in ("global","position") for method in ("linear","forest")} for l in ("uk","en")}
    print(json.dumps(result,sort_keys=True,indent=2))
if __name__=="__main__":main()
