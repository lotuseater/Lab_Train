"""Finite-domain bilingual quantifier-scope corpus with exact negation twins."""
import argparse, hashlib, itertools, json, random
from collections import Counter
from pathlib import Path

# six base queries; each gets its exact logical complement, not an
# epistemic statement such as "not known".
OPS=("all_some","some_all","all_col_some","some_row_all","all_all","some_some")
FORMS={
"en":[
[("Every robot visited at least one station.","At least one robot visited no station."),
 ("There is a station visited by every robot.","No station was visited by every robot."),
 ("Every station was visited by at least one robot.","At least one station was visited by no robot."),
 ("There is a robot that visited every station.","No robot visited every station."),
 ("Every robot visited every station.","Not every robot visited every station."),
 ("At least one robot visited at least one station.","No robot visited any station.")],
[("Each robot has a station it visited.","Not each robot has a station it visited."),
 ("Some station is common to the visits of all robots.","There is no station common to the visits of all robots."),
 ("Each station has a robot that visited it.","Not each station has a robot that visited it."),
 ("Some robot visited the entire set of stations.","There is no robot that visited the entire set of stations."),
 ("All robot-station pairs are visits.","At least one robot-station pair is not a visit."),
 ("There exists a robot-station pair that is a visit.","Not a single robot-station pair is a visit.")],
[("For every robot, there exists a station it visited.","There exists a robot for which every station was unvisited."),
 ("For some station, every robot visited that station.","For every station, at least one robot did not visit it."),
 ("For every station, there exists a robot that visited it.","There exists a station for which every robot did not visit it."),
 ("For some robot, every station was visited by that robot.","For every robot, at least one station was not visited by it."),
 ("For all choices of a robot and station, a visit occurred.","For some choice of a robot and station, no visit occurred."),
 ("For some choice of a robot and station, a visit occurred.","For all choices of a robot and station, no visit occurred.")],
[("For each robot, its set of visited stations is nonempty.","Some robot has an empty set of visited stations."),
 ("The intersection of all robots' visited-station sets is nonempty.","The intersection of all robots' visited-station sets is empty."),
 ("For each station, its set of visiting robots is nonempty.","Some station has an empty set of visiting robots."),
 ("The intersection of all stations' visiting-robot sets is nonempty.","The intersection of all stations' visiting-robot sets is empty."),
 ("The visit relation contains the full Cartesian product of robots and stations.","The visit relation omits at least one pair from the full Cartesian product."),
 ("The visit relation is nonempty.","The visit relation is empty.")]],
"uk":[
[("Кожен робот відвідав принаймні одну станцію.","Принаймні один робот не відвідав жодної станції."),
 ("Є станція, яку відвідав кожен робот.","Немає станції, яку відвідав кожен робот."),
 ("Кожну станцію відвідав принаймні один робот.","Є станція, яку не відвідав жоден робот."),
 ("Є робот, який відвідав кожну станцію.","Жоден робот не відвідав усіх станцій."),
 ("Кожен робот відвідав кожну станцію.","Не всі роботи відвідали всі станції."),
 ("Принаймні один робот відвідав принаймні одну станцію.","Жоден робот не відвідав жодної станції.")],
[("Для кожного робота знайдеться станція, яку він відвідав.","Не для кожного робота знайдеться станція, яку він відвідав."),
 ("Деяка станція була спільною для відвідувань усіх роботів.","Немає станції, спільної для відвідувань усіх роботів."),
 ("Для кожної станції знайдеться робот, який її відвідав.","Не для кожної станції знайдеться робот, який її відвідав."),
 ("Деякий робот відвідав увесь набір станцій.","Немає робота, який відвідав увесь набір станцій."),
 ("Усі пари робот–станція є відвідуваннями.","Принаймні одна пара робот–станція не є відвідуванням."),
 ("Існує пара робот–станція, що є відвідуванням.","Жодна пара робот–станція не є відвідуванням.")],
[("Для кожного робота існує станція, відвідана ним.","Існує робот, який не відвідав жодної зі станцій."),
 ("Існує станція, яку відвідали всі роботи.","Для кожної станції є принаймні один робот, який її не відвідав."),
 ("Для кожної станції існує робот, який її відвідав.","Існує станція, яку не відвідав жоден із роботів."),
 ("Існує робот, який відвідав усі станції.","Для кожного робота є принаймні одна станція, яку він не відвідав."),
 ("Для будь-якого вибору робота й станції відвідування відбулося.","Для деякого вибору робота й станції відвідування не відбулося."),
 ("Для деякого вибору робота й станції відвідування відбулося.","Для будь-якого вибору робота й станції відвідування не відбулося.")],
[("Для кожного робота множина відвіданих ним станцій непорожня.","Є робот, для якого множина відвіданих ним станцій порожня."),
 ("Перетин множин станцій, відвіданих окремими роботами, непорожній.","Перетин множин станцій, відвіданих окремими роботами, порожній."),
 ("Для кожної станції множина роботів, які її відвідали, непорожня.","Є станція, для якої множина роботів, що її відвідали, порожня."),
 ("Перетин множин роботів, які відвідали окремі станції, непорожній.","Перетин множин роботів, які відвідали окремі станції, порожній."),
 ("Відношення відвідування містить увесь декартів добуток роботів і станцій.","Відношення відвідування не містить принаймні однієї пари з декартового добутку."),
 ("Відношення відвідування непорожнє.","Відношення відвідування порожнє.")]]}
# Explicit finite domain; unspecified visits can be present or absent.
INSTR={
"en":"The listed robots and stations are the entire nonempty domains. Unmentioned visits are unknown, not false. A complete world assigns each unmentioned visit either true or false independently. Evaluate the entire statement: true if it holds in every compatible complete world, false if it fails in every compatible complete world, otherwise unknown. Answer exactly true, false or unknown.",
"uk":"Перелічені роботи й станції утворюють повні непорожні області квантифікації. Неповідомлені відвідування невідомі, а не хибні. Повний світ незалежно визначає кожне неповідомлене відвідування як істинне або хибне. Оцініть ціле судження: true, якщо воно істинне в кожному сумісному повному світі, false, якщо хибне в кожному, інакше unknown. Дайте рівно одне слово."}
NAMES={"train":(["Aron","Bero","Cira","Dena"],["Leto","Mero","Nava","Olia"]),
       "held":(["Faro","Gina","Hera","Ivo"],["Pavo","Qira","Rena","Sola"])}
FLIP={"true":"false","false":"true","unknown":"unknown"}

def extremes(matrix):
 # For monotone formulas, all-unknown-false and all-unknown-true suffice.
 def ev(m):
  cols=list(zip(*m))
  return (all(any(r) for r in m), any(all(c) for c in cols),
          all(any(c) for c in cols),any(all(r) for r in m),
          all(all(r) for r in m),any(any(r) for r in m))
 lo=ev([[x==1 for x in r] for r in matrix])
 hi=ev([[x!=0 for x in r] for r in matrix])
 return tuple("true" if l else ("false" if not h else "unknown") for l,h in zip(lo,hi))

def canonical(m):
 # Canonicalize under robot/station renames, including transpose on square grids.
 def canon(x):
  return min(tuple(x[i][j] for i in rr for j in cc)
             for rr in itertools.permutations(range(len(x)))
             for cc in itertools.permutations(range(len(x[0]))))
 rep=canon(m)
 if len(m)==len(m[0]):rep=min(rep,canon(list(zip(*m))))
 return (len(m),len(m[0]),rep)

def pairs():
 seen=set()
 for split,shapes in (("train",[(2,3,16),(3,3,48)]),("held",[(3,3,16),(3,4,16),(4,4,16)])):
  rng=random.Random(98341230+(split=="held"));seq=0
  for nr,nc,count in shapes:
   made=tries=0;coverage=Counter()
   while made<count:
    tries+=1
    if tries>50000:raise RuntimeError((split,nr,nc,made))
    # Vary densities; constrain unmentioned count for independent enumeration.
    weights=rng.choice([(4,4,2),(3,2,5),(2,5,3),(5,2,3),(2,3,5)])
    m=[rng.choices([0,1,2],weights,k=nc) for _ in range(nr)]
    flat=sum(m,[])
    if set(flat)!={0,1,2} or flat.count(2)>8:continue
    gold=extremes(m)
    candidates=[(i,j,k,l) for i in range(nr) for j in range(nc) for k in range(nr) for l in range(nc) if m[i][j]==1 and m[k][l]==0]
    rng.shuffle(candidates)
    cm=canonical(m)
    if cm in seen:continue
    for i,j,k,l in candidates:
     alt=[r.copy() for r in m];alt[i][j],alt[k][l]=0,1
     other=extremes(alt);ca=canonical(alt)
     changed=sum(a!=b for a,b in zip(gold[:4],other[:4]))
     if ca in seen or ca==cm or changed<1:continue
     # Ensure order contrast is present somewhere; prefer groups with a useful
     # changed order answer and variety across all three labels.
     if not (gold[0]!=gold[1] or gold[2]!=gold[3] or other[0]!=other[1] or other[2]!=other[3]):continue
     seen.update((cm,ca));yield split,seq,m,alt
     made+=1;seq+=1;break

def render():
 for split,seq,m,alt in pairs():
  rng=random.Random(98340000+seq+(100000 if split=="held" else 0))
  nr,nc=len(m),len(m[0])
  rp,sp=NAMES[split]
  robots=[x+str(seq+101) for x in rng.sample(rp,nr)]
  stations=[x+str(seq+501) for x in rng.sample(sp,nc)]
  family=seq%2+(2 if split=="held" else 0)
  coords=[(i,j) for i in range(nr) for j in range(nc) if m[i][j]!=2]
  rng.shuffle(coords);wid=f"{split}-{seq:03d}"
  for lang in ("en","uk"):
   queries=[dict(op=op,polarity=p,question=FORMS[lang][family][i][p]) for i,op in enumerate(OPS) for p in (0,1)]
   versions=[]
   for vi,matrix in enumerate((m,alt)):
    domain=(f"Robots: {', '.join(robots)}. Stations: {', '.join(stations)}." if lang=="en" else f"Роботи: {', '.join(robots)}. Станції: {', '.join(stations)}.")
    facts=[]
    for i,j in coords:
     x=matrix[i][j]
     if lang=="en":facts.append(f"Robot {robots[i]} {'visited' if x else 'did not visit'} station {stations[j]}.")
     else:facts.append(f"Робот {robots[i]} {'відвідав' if x else 'не відвідав'} станцію {stations[j]}.")
    answers=[y for a in extremes(matrix) for y in (a,FLIP[a])]
    ids=[f"{wid}/{lang}/{vi}/{q['op']}/{q['polarity']}" for q in queries]
    versions.append(dict(variant=vi,prefix=domain+" "+" ".join(facts)+"\n"+INSTR[lang]+"\n",answers=answers,ids=ids))
   yield dict(split=split,group_id=wid,language=lang,family=family,shape=[nr,nc],queries=queries,variants=versions)

def write(out):
 out.mkdir(parents=True,exist_ok=True);manifest={}
 rows=list(render())
 for split in ("train","held"):
  group=[r for r in rows if r["split"]==split]
  for i in range(0,len(group),16):
   part=group[i:i+16];files={f"{split}-{i//16:02d}.jsonl":part}
   if split=="held":
    files={f"held-input-{i//16:02d}.jsonl":[dict(group_id=r["group_id"],language=r["language"],queries=[q["question"] for q in r["queries"]],variants=[{k:v for k,v in x.items() if k!="answers"} for x in r["variants"]]) for r in part],
           f"held-key-{i//16:02d}.jsonl":[{**{k:v for k,v in r.items() if k not in ("queries","variants")},"queries":[{k:v for k,v in q.items() if k!="question"} for q in r["queries"]],"variants":[{k:v for k,v in x.items() if k!="prefix"} for x in r["variants"]]} for r in part]}
   for name,records in files.items():
    raw="".join(json.dumps(r,ensure_ascii=False,separators=(",",":"))+"\n" for r in records).encode()
    (out/name).write_bytes(raw);manifest[name]={"groups":len(records),"prompts":sum(len(r["queries"])*len(r["variants"]) for r in records),"sha256":hashlib.sha256(raw).hexdigest()}
 (out/"MANIFEST.json").write_text(json.dumps(dict(writer="GPT-6.2 Sol",license="CC0-1.0",source="BOARD 9834,11245,11259; Lab_Train #360/#374/#375",files=manifest),indent=2)+"\n")
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("out",type=Path);write(p.parse_args().out)
