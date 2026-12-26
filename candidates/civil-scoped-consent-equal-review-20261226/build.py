"""Civil reciprocal consent, evidence and equal opportunity to request review."""
from pathlib import Path
from itertools import product
import gzip,hashlib,json
ROOT=Path(__file__).resolve().parent
LANGS=("en","uk");SPLITS=("train","dev","test");PEOPLE=("X","Y");SCOPES=("P","Q")
RULE={
"en":"Both people have equal dignity and the same right to seek private review of the record, regardless of their participation, the authorship reports, their choices about named credit or their copy-format preference. The two reports address the same original entry; distinguish support S, explicit refutation R, no finding U and conflict C. They are evidence, not proof of actual authorship or blame. Named credit is optional: for each individual and each scope, Y means explicit consent, N explicit refusal and U no documented choice. Consent in one scope or participation in the display never implies consent elsewhere. For joint named credit of both people in a scope, Y requires both consents, N means at least one explicit refusal, U means no refusal but consent is incomplete (do not publish under N or U). The draft review proposal is descriptive, not a rule to endorse. For each person report whether that proposal would allow a private review request, Y or N; report Y for compatibility with the equal-review principle only if it allows both. Equal denial does not meet the principle. Return exactly eleven codes separated by spaces, in order: authorship evidence X, Y; consent X/P, Y/P, X/Q, Y/Q; joint credit P, Q; proposed review X, Y; equal-review compatibility.",
"uk":"Обидві людини мають рівну гідність і однакове право звернутися щодо приватного перегляду запису незалежно від участі, свідчень про авторство, вибору щодо зазначення імені чи бажаного формату примірників. Два повідомлення стосуються одного первинного запису; розрізняйте підтримку S, явне спростування R, відсутність висновку U та суперечність C. Це стани свідчень, а не доказ фактичного авторства чи провини. Зазначення імені добровільне: для кожної людини й контексту Y означає пряму згоду, N — пряму відмову, U — відсутність задокументованого вибору. Згода в одному контексті або участь у виставці не означає згоди в іншому. Для спільного зазначення імен обох людей у певному контексті Y потребує згоди обох, N означає принаймні одну пряму відмову, U — відмови немає, але згоди бракує (за N чи U не оприлюднювати). Проєкт правил перегляду описано, а не схвалено. Для кожної людини зазначте, чи проєкт дозволив би приватний запит на перегляд (Y або N); сумісність з принципом рівного доступу позначте Y лише якщо дозволено обом. Однакова відмова обом не відповідає принципу. Подайте рівно одинадцять кодів через пробіл у порядку: свідчення про авторство X, Y; згода X/P, Y/P, X/Q, Y/Q; спільне зазначення імен P, Q; запропонований перегляд X, Y; сумісність з принципом рівного перегляду."}
def psv(n):return [x.split("|") for x in (ROOT/n).read_text().splitlines() if x and not x.startswith("#")]
def load():
    st={};forms={}
    for g,s,f,x,y,xu,yu,a,b,p,q,pu,qu,en,uk in psv("stories.psv"):
        for l,ctx,names,scopes in (("en",en,(x,y),(p,q)),("uk",uk,(xu,yu),(pu,qu))):st[g,l]=dict(group=g,split=s,form=f,names=names,sources=(a,b),scopes=scopes,context=ctx)
    keys=("mapping","report","choice","pref","proposal","question","report_x","report_y","report_none","yes","no","unknown","option0","option1","allowed","denied")
    for f,s,l,*v in psv("forms.psv"):
        if len(v)!=len(keys):raise ValueError("form")
        forms[f,l]=dict(zip(keys,v),split=s)
    if len(st)!=16 or len(forms)!=12:raise ValueError("inventory")
    return st,forms
def evidence(a,b,target):
    pos=target in (a,b);neg=1-target in (a,b)
    return "C" if pos and neg else "S" if pos else "R" if neg else "U"
def joint(a,b):return "N" if "N" in (a,b) else "Y" if a==b=="Y" else "U"
def answer(a,b,scopes,choices,swap,policy):
    e=[evidence(a,b,t) for t in (0,1)]
    consent=[choices[t] if scopes[t]==s else "U" for s in (0,1) for t in (0,1)]
    j=[joint(*consent[s:s+2]) for s in (0,2)]
    review=[policy[t^swap] for t in (0,1)]
    return " ".join((*e,*consent,*j,*review,"Y" if review==["Y","Y"] else "N"))
def render(st,f,l,a,b,scopes,choices,swap,policy):
    mapping=f["mapping"].format(x=st["names"][0],y=st["names"][1],p=st["scopes"][0],q=st["scopes"][1])
    reports=[f["report"].format(time=time,source=src,finding=f[("report_x","report_y","report_none")[z]]) for time,src,z in zip(("09:00","10:00"),st["sources"],(a,b))]
    choice_lines=[f["choice"].format(who=t,scope=SCOPES[s],choice=f[{"Y":"yes","N":"no","U":"unknown"}[z]]) for t,s,z in zip(PEOPLE,scopes,choices)]
    pref=[f["pref"].format(who=t,pref=f["option"+str(i^swap)]) for i,t in enumerate(PEOPLE)]
    policy_line=f["proposal"].format(p0=f["option0"],p1=f["option1"],a=f["allowed" if policy[0]=="Y" else "denied"],b=f["allowed" if policy[1]=="Y" else "denied"])
    return "\n".join((st["context"],RULE[l],mapping,*reports,*choice_lines,*pref,policy_line,f["question"]))
def rows():
    st,forms=load()
    for (g,l),s in sorted(st.items()):
        f=forms[s["form"],l]
        if f["split"]!=s["split"]:raise ValueError("split")
        for a,b,sc,cs,swap,policy in product(range(3),range(3),product(range(2),repeat=2),product(("Y","N","U"),repeat=2),range(2),product(("Y","N"),repeat=2)):
            key=(g,l,a,b,*sc,*cs,swap,*policy);id="cscr-"+hashlib.sha256(json.dumps(key,separators=(",",":")).encode()).hexdigest()
            yield dict(id=id,group_id=g,language=l,split=s["split"],template=s["form"],a=a,b=b,scopes=sc,choices=cs,swap=swap,policy=policy,answer=answer(a,b,sc,cs,swap,policy),prompt=render(s,f,l,a,b,sc,cs,swap,policy))
def encode(rs):return gzip.compress("".join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n" for r in rs).encode(),mtime=0)
def write():
    from collections import defaultdict
    chunks=defaultdict(list)
    for r in rows():chunks[r["split"],r["group_id"],r["language"]].append(r)
    for (s,g,l),rr in chunks.items():
        p=ROOT/f"{s}.{g}.{l}.jsonl.gz";p.write_bytes(encode(rr));print(p.name,len(rr),p.stat().st_size)
def read_split(s):
    if s not in SPLITS:raise ValueError("split")
    return [json.loads(x) for p in sorted(ROOT.glob(f"{s}.*.*.jsonl.gz")) for x in gzip.open(p,"rt",encoding="utf-8")]
if __name__=="__main__":write()
