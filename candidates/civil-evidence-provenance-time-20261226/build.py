"""Deterministic bilingual civilian evidence snapshots; no training integration."""
from collections import Counter, defaultdict
from itertools import permutations, combinations, product
from pathlib import Path
import gzip, hashlib, json, re, unicodedata

ROOT=Path(__file__).resolve().parent
LABELS=("supported","refuted","unknown","conflicting")
SPLITS=("train","dev","test")
LANGS=("uk","en")
P=tuple(permutations(range(3)))
SWAPS=tuple(combinations(range(3),2))
CUTOFFS=("10:00","13:00")
ROOTS=("A","B","C")

def load():
    result={}
    for line in (ROOT/"stories.tsv").read_text().splitlines():
        if line.startswith("#"):continue
        g,s,l,*fields=line.split("|")
        key=(g,l)
        if key in result:raise ValueError(key)
        result[key]=(s,fields)
    return result

def norm(s):return " ".join(unicodedata.normalize("NFC",s).casefold().split())
def words(s):return re.findall(r"\w+",norm(s))

def events(world,relay):
    a,b,c,w,swap=world
    initial=[dict(zip(p,"pnu")) for p in (a,b,c)]
    return [("09:00","observe","A",initial[0]),("09:15","observe","B",initial[1]),
            ("09:30","observe","C",initial[2]),("09:40","copy","D",relay),
            ("09:50","copy","E","D"),("11:00","withdraw","A",w),
            ("12:00","swap","B",swap)]

def replay(stream,cutoff,scope=0):
    current={}
    origins={}
    for time,op,actor,arg in stream:
        if time>cutoff:continue
        if op=="observe":current[actor]=arg.copy();origins[actor]=actor
        elif op=="copy":origins[actor]=origins[arg]
        elif op=="withdraw":current[actor][arg]="u"
        elif op=="swap":
            x,y=arg
            current[actor][x],current[actor][y]=current[actor][y],current[actor][x]
        else:raise ValueError(op)
    support=sorted(k for k,v in current.items() if v[scope]=="p")
    against=sorted(k for k,v in current.items() if v[scope]=="n")
    label=("conflicting" if support and against else "supported" if support else "refuted" if against else "unknown")
    return label,support,against,origins

def worlds(group):
    buckets=defaultdict(list)
    for w in product(P,P,P,range(3),SWAPS):
        pair=tuple(replay(events(w,"A"),t)[0] for t in CUTOFFS)
        buckets[pair].append(w)
    matchings=[tuple(zip(LABELS,p)) for p in permutations(LABELS)
               if all((a,b) in buckets for a,b in zip(LABELS,p))]
    remaining=set(buckets)
    chosen=[]
    for _ in range(6):
        m=max(matchings,key=lambda m: (len(remaining.intersection(m)),m not in chosen))
        chosen.append(m);remaining.difference_update(m)
    if remaining:raise ValueError(("uncovered transitions",remaining))
    used=set()
    for i,m in enumerate(chosen):
        for pair in m:
            def order(w):
                return hashlib.sha256(repr((group,w)).encode()).hexdigest()
            w=min((w for w in buckets[pair] if w not in used),key=order)
            used.add(w)
            yield w

def render(fields,world,lang,cutoff,question):
    ids=fields[:3];context=fields[3];obs=fields[4:7];relay,withdraw,swap=fields[7:10]
    a,b,c,w,xy=world
    names=("А","Б","В") if lang=="uk" else ROOTS
    lines=[context,
        ("Усі години нижче — час надходження повідомлень. Для відповіді враховуйте лише повідомлення до зазначеного моменту." if lang=="uk" else
         "All times below are report receipt times. For your answer, use only messages received by the stated cutoff.")]
    for t,actor,template,p in zip(("09:00","09:15","09:30"),names,obs,(a,b,c)):
        lines.append(f"{t} {actor}: "+template.format(**dict(zip("pnu",(ids[i] for i in p)))))
    lines.append(relay)
    k1,k2=[i for i in range(3) if i!=w]
    x,y=xy;z=next(i for i in range(3) if i not in xy)
    lines.append(f"11:00 {names[0]}: "+withdraw.format(w=ids[w],k1=ids[k1],k2=ids[k2]))
    lines.append(f"12:00 {names[1]}: "+swap.format(x=ids[x],y=ids[y],z=ids[z]))
    lines.append(fields[10+question].format(t=cutoff,q=ids[0]))
    return "\n".join(lines)

def response(lang,label,support,against,cutoff):
    counts=(len(support),len(against))
    if lang=="uk":
        names=dict(zip(ROOTS,("А","Б","В")))
        status=dict(zip(LABELS,("Підтверджено свідченнями","Спростовано свідченнями","Невідомо","Суперечливі свідчення")))[label]
        lst=lambda xs:", ".join(names[x] for x in xs) or "немає"
        return f"{status}. За: {counts[0]} ({lst(support)}); проти: {counts[1]} ({lst(against)}). Перекази Д та Е не є новими джерелами. "+("Пізніші виправлення ще не враховуємо." if cutoff=="10:00" else "Враховано лише виправлені чинні висновки щодо запитаного об'єкта або дати.")
    status=dict(zip(LABELS,("Supported by evidence","Refuted by evidence","Unknown","Conflicting evidence")))[label]
    lst=lambda xs:", ".join(xs) or "none"
    return f"{status}. For: {counts[0]} ({lst(support)}); against: {counts[1]} ({lst(against)}). D and E are not new sources. "+("The later corrections are not yet included." if cutoff=="10:00" else "Use the corrected active findings for the queried object or date.")

def build():
    stories=load();rows=[]
    for group in dict.fromkeys(g for g,l in stories):
        for j,world in enumerate(worlds(group)):
            case=f"cept26-{group}-{j:02}"
            for cutoff in CUTOFFS:
                for lang in LANGS:
                    split,fields=stories[group,lang]
                    relay=ROOTS[("09:00","09:15","09:30").index(next(t for t in ("09:00","09:15","09:30") if t in fields[7]))]
                    label,support,against,origins=replay(events(world,relay),cutoff)
                    for q in range(2):
                        row=dict(id=f"{case}-{cutoff.replace(':','')}-{lang}-{q}",case_id=case,group_id=group,
                                 split=split,language=lang,template_id=f"{group}-{lang}-{q}",cutoff=cutoff,
                                 label=label,support_count=len(support),against_count=len(against),
                                 support_roots=support,against_roots=against,relay_root=origins["E"],
                                 prompt=render(fields,world,lang,cutoff,q),response=response(lang,label,support,against,cutoff))
                        rows.append(row)
    return rows

def write(rows):
    for split in SPLITS:
        with (ROOT/f"{split}.jsonl.gz").open("wb") as raw:
            with gzip.GzipFile(filename="",mode="wb",fileobj=raw,mtime=0) as f:
                for r in rows:
                    if r["split"]==split:f.write((json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n").encode())

if __name__=="__main__":
    rows=build();write(rows)
    print(Counter(r["split"] for r in rows))
