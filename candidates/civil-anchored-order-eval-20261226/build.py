"""Evaluation-only anchored directed-chain reconstruction."""
import gzip,hashlib,json
from itertools import product
from pathlib import Path
from graph import paths,edges,status
ROOT=Path(__file__).resolve().parent
LANGS=("uk","en")
TASKS=("anchor","alternatives","certain","query_forward","query_reverse")
def cases():
    ss={x["id"]:x for x in json.loads((ROOT/"stories.json").read_text())}
    return [{**ss[g["id"]],**g} for g in json.loads((ROOT/"graphs.json").read_text())]
def names(s,rename):
    return [s["codes"][s["rename"][i] if rename else i] for i in range(s["n"])]
def graph(s,g):return frozenset(map(tuple,s["graphs"][g]))
def solutions(s,g):return paths(graph(s,g),s["n"],tuple(s["anchor"]))
def ident(*v):return hashlib.sha256("|".join(map(str,v)).encode()).hexdigest()[:24]
def answer(ps,a,q,nm,t):
    named=lambda x:[nm[i] for i in x]
    if t=="anchor":return named(a)
    if t=="alternatives":return sorted(named(p) for p in ps)
    if t=="certain":
        e=set(edges(ps[0])) if ps else set()
        for p in ps[1:]:e.intersection_update(edges(p))
        return sorted(named(x) for x in e)
    if t in ("query_forward","query_reverse"):return status(ps,q if t=="query_forward" else q[::-1])
    raise ValueError(t)
def render(s,g,r,l,t):
    nm=names(s,r);a=tuple(s["anchor"]);q=tuple(s["query"]);q=q if t!="query_reverse" else q[::-1]
    dev=s["split"]=="dev";pairs=sorted(graph(s,g),reverse=not dev)
    codes=", ".join(nm[i] for i in s["display"])
    pairtext=", ".join(f"({nm[i]}, {nm[j]})" for i,j in pairs)
    if l=="uk":
        if dev:
            intro="Відновлюється єдиний лінійний порядок: кожен перелічений запис має з'явитися рівно один раз. Список можливих сусідніх пар є повним, але сам по собі не визначає, які пари справді реалізувались. У парі перший код безпосередньо передує другому."
            inventory=f"Коди записів: {codes}."
            allowed=f"Можливі спрямовані сусідні пари: {pairtext}."
            anchor=f"За незалежним первинним журналом підтверджено, що запис {nm[a[0]]} був безпосередньо перед записом {nm[a[1]]}."
            tasks={"anchor":'Вкажіть лише підтверджене первинним журналом спрямоване відношення. JSON-масив [попередній код, наступний код].',
                   "alternatives":'Перелічіть усі повні порядки, сумісні зі списком пар і первинним журналом. Тільки JSON-масив упорядкованих списків кодів.',
                   "certain":'Які спрямовані сусідні пари є в кожному сумісному повному порядку? Тільки JSON-масив пар [попередній код, наступний код].',
                   "query_forward":f'Чи був запис {nm[q[0]]} безпосередньо перед записом {nm[q[1]]}? Тільки JSON-рядок "certain", якщо так у кожному сумісному порядку; "excluded", якщо ні в жодному; "possible", якщо в деяких, але не всіх.'}
        else:
            intro="Шукаємо послідовності, де кожен із наведених кодів трапляється один раз. У звіреному переліку є всі допустимі переходи між сусідніми записами. Пара (X, Y) означає, що X може стояти одразу перед Y, а не навпаки."
            inventory=f"Перелік записів — {codes}."
            allowed=f"Допустимі переходи — {pairtext}."
            anchor=f"Окремий справжній запис уточнює: одразу після {nm[a[0]]} було внесено {nm[a[1]]}."
            tasks={"anchor":'Зазначте тільки те спрямоване сусідство, яке безпосередньо засвідчує окремий запис. Формат: JSON-масив [що було раніше, що було одразу після].',
                   "alternatives":'Які повні послідовності задовольняють усі допустимі переходи та окремий запис? Відповідь — JSON-масив списків кодів у їхній фактичній черговості.',
                   "certain":'Визначте сусідства, які не змінюються між усіма допустимими послідовностями. Лише JSON-масив спрямованих пар [раніший код, наступний код].',
                   "query_forward":f'Оцініть твердження «одразу після {nm[q[0]]} внесено {nm[q[1]]}». Поверніть JSON-рядок: "certain" — в усіх сумісних послідовностях; "excluded" — у жодній; "possible" — лише в частині.'}
    else:
        if dev:
            intro="One linear order is to be reconstructed: each listed record occurs exactly once. The list of possible neighbouring pairs is exhaustive, but does not itself establish which pairs actually occurred. The first code in a pair immediately precedes the second."
            inventory=f"Record codes: {codes}."
            allowed=f"Possible directed neighbouring pairs: {pairtext}."
            anchor=f"An independent primary log confirms that record {nm[a[0]]} was immediately before record {nm[a[1]]}."
            tasks={"anchor":'Return only the directed relation confirmed by the primary log. JSON array [preceding code, following code].',
                   "alternatives":'List every complete order compatible with the pair list and the primary log. Only a JSON array of ordered lists of codes.',
                   "certain":'Which directed neighbouring pairs occur in every compatible complete order? Only a JSON array of pairs [preceding code, following code].',
                   "query_forward":f'Was record {nm[q[0]]} immediately before record {nm[q[1]]}? Only a JSON string "certain" if in every compatible order, "excluded" if in none, "possible" if in some but not all.'}
        else:
            intro="Find sequences in which every listed code occurs once. The verified list contains all permitted transitions between adjacent records. A pair (X, Y) means X may come directly before Y, not the reverse."
            inventory=f"List of records — {codes}."
            allowed=f"Permitted transitions — {pairtext}."
            anchor=f"A separate authentic entry clarifies that {nm[a[1]]} was logged immediately after {nm[a[0]]}."
            tasks={"anchor":'State only the directed adjacency independently attested by the separate entry. Format: JSON array [earlier code, immediately following code].',
                   "alternatives":'Which complete sequences satisfy the permitted transitions and the separate entry? Respond with a JSON array of code lists in their sequence order.',
                   "certain":'Identify adjacencies that do not change across all compatible sequences. Only a JSON array of directed pairs [earlier code, following code].',
                   "query_forward":f'Assess the statement “{nm[q[1]]} was logged immediately after {nm[q[0]]}”. Return a JSON string: "certain" in all compatible sequences; "excluded" in none; "possible" in only some.'}
    # Test Ukrainian anchor expresses "after X, Y"; English uses reversed
    # mention order (Y immediately after X) to falsify first-mention shortcuts.
    return "\n".join([s[l],intro,inventory,allowed,anchor,tasks["query_forward" if t.startswith("query") else t]])
def rows():
    out=[]
    for s in cases():
        for g,r,l,t in product(range(2),range(2),LANGS,TASKS):
            ps=solutions(s,g);a=answer(ps,tuple(s["anchor"]),tuple(s["query"]),names(s,r),t)
            out.append(dict(id=ident(s["id"],g,r,l,t),group=s["id"],world=ident(s["id"],g),split=s["split"],domain=s["domain"],language=l,
                graph=g,renamed=r,task=t,size=s["n"],kind=s["kind"],prompt=render(s,g,r,l,t),gold=a,response=json.dumps(a,ensure_ascii=False,separators=(",",":")),eval_only=True))
    return out
def build():
    rs=rows()
    for sp in ("dev","test"):
        raw="".join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n" for r in rs if r["split"]==sp).encode()
        (ROOT/f"{sp}.jsonl.gz").write_bytes(gzip.compress(raw,mtime=0))
if __name__=="__main__":build()
