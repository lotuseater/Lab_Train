"""Parse inventory queries from reason-20261130. Check rule closure and explicit chains."""
import re,collections,hashlib
PRED = r"\b(?:made of (?:wood|glass|steel)|heavy|wet|fragile|light|sharp|dangerous|strong|cold|new|clean|marked|counted|легкий|важкий|крихкий|мокрий|дерев[’']яний|сталевий|скляний|міцний|гострий|небезпечний|холодний|новий|чистий|позначений|порахований)\b"
OBJ=re.compile(r'(\b\w+ \d+)(?: is | was listed as | counts as | — | має властивість: |: )('+PRED+')')
RULE=re.compile(r'\b(?:Правило|Rule) (\d+)[:.] ([^.]+)\.')
def inventory(s,r):
    uk=bool(re.match('так|ні',r))
    facts=collections.defaultdict(set)
    rules={}; exclusions=[]
    for match in RULE.finditer(s):
        n,text=match.groups()
        *lhs,b=re.findall(PRED,text);a=set(lhs)
        if text.startswith(('No object','Nothing is','An object cannot','Предмет не може','Жоден')):
            exclusions.append((lhs[0],b))
        else: rules[n]=a,b
        end=match.end()
    tail=s[end:]
    factlist=tail.split('.')[0]
    for obj,pred in OBJ.findall(factlist):facts[obj].add(pred)
    assert len(facts)>=2,(factlist,facts)
    examples=OBJ.findall(tail[len(factlist):])
    obj,pred=examples[-1]
    assert obj in facts, (obj,facts)
    known={o:k.copy() for o,k in facts.items()}
    for o,ks in known.items():
        for _ in rules:
            for a,b in rules.values():
                if a <= ks: ks.add(b)
        for a,b in exclusions: assert not (a in ks and b in ks),'inconsistent'
    for o,p in examples[:-1]:assert p in known[o],'bad worked example'
    valid=pred in known[obj]
    assert valid==(r.split()[0] in ('yes','так')),'incorrect answer'
    if not valid:
        augmented=known[obj]|{pred}
        for _ in rules:
            for a,b in rules.values():
                if a <= augmented:augmented.add(b)
        assert any(a in augmented and b in augmented for a,b in exclusions),'negative not proved'
    if len(r.split())>1:
        ks=facts[obj].copy()
        for n in r.split()[1:]:
            a,b=rules[n]
            assert a <= ks,'incorrect steps'
            ks.add(b)
        assert pred in ks,'incomplete chain'
    return facts,rules,known,examples,end

# Cut points are the 419th of 719 EN and 182nd of 324 UK eligible positive
# items in ascending salted source-id digest order. Query changes are confined
# to binary entailment. Examples with explicit rule chains keep the same task.
_CUTOFF = {
    'yes':'97faa42570ac10c6509f1235716882b1bdd50758b9501ffd5d5e0d0eab24cb76',
    'так':'83517f000c31eda8b2cdbae84c2c8b84c9f9c735c8b11c77e1d4ba533f828b96'
}

def repair(row):
    """For the original selected train only. Caller recomputes changed IDs and hashes."""
    source = row.get('source','')
    s,r = row['prompt'],row['response']
    if source=='results/math-train-20261111/data/P1/train.jsonl':
        prefix = ('Усі елементарні події рівноймовірні. ' if 'Відповідь' in s
                  else 'Assume all outcomes in the sample space are equally likely. ')
        if not s.startswith(prefix):
            s=prefix+s
    elif source=='reason-mix-ids/2b-writer-1203/train.jsonl':
        sid=row['source_id']
        if sid.startswith('bw1-'):
            # Apply to *all* prompts so wording does not signal a half case.
            s=s.replace('the nearest number of cases out of eight.\nAnswer:',
                        'the nearest number of cases out of eight. Round exact ties up.\nAnswer:')
        elif sid.startswith('reason-'):
            if re.fullmatch(r'(?:yes|no|так|ні)(?: \d+)*',r):
                _,rules,known,examples,end=inventory(s,r)
                obj,pred=examples[-1]
                uk=r.split()[0] in ('так','ні')
                if len(r.split())==1:
                    digest=hashlib.sha256(('inventory-v1:'+sid).encode()).hexdigest()
                    alternatives=sorted(o for o,k in known.items() if pred not in k)
                    if r in _CUTOFF and alternatives and digest<=_CUTOFF[r]:
                        obj=alternatives[int(digest[-8:],16)%len(alternatives)]
                    # Every rule is a positive Horn clause or a prohibition.
                    # The checked closure itself is a satisfying model, so an
                    # absent property is NOT entailed, even if it could be true.
                    r=(('так' if uk else 'yes') if pred in known[obj]
                       else ('ні' if uk else 'no'))
                    intro=s[:s.rfind('. ',0,list(OBJ.finditer(s))[-1].start())+2]
                    assert intro.endswith('. ')
                    if uk:
                        q=[f'Чи випливає з наведених фактів і правил, що {obj} — {pred}?',
                           f'Чи доводять ці факти й правила твердження «{obj} — {pred}»?',
                           f'Чи можна з цих фактів і правил зробити однозначний висновок, що {obj} — {pred}?']
                        suffix=' Відповідай «так», якщо твердження випливає з умов, і «ні» в усіх інших випадках.'
                    else:
                        q=[f'Does it follow from these facts and rules that {obj} is {pred}?',
                           f'Do the facts and rules prove that {obj} is {pred}?',
                           f'Must {obj} be {pred} under these facts and rules?']
                        suffix=' Answer yes if the claim follows and no otherwise.'
                    s=intro+q[int(digest[8:16],16)%len(q)]+suffix
                else:
                    intro=s[:s.rfind('. ',0,list(OBJ.finditer(s))[-1].start())+2]
                    assert intro.endswith('. ')
                    if uk:
                        s=intro+f'Чи доводять ці факти й правила твердження «{obj} — {pred}»? Напиши «так» або «ні», а далі через пробіл наведи номери застосованих правил у порядку доведення.'
                    else:
                        s=intro+f'Do these facts and rules prove that {obj} is {pred}? Write yes or no followed by the rule numbers you used, in order, separated by spaces.'
            s=re.sub(r'\b(Оксана|Галина|Софія|Марта|Надія|Клара|Роза|Олена) (записав|вивів)\b',
                lambda m:m[1]+' '+('записала' if m[2]=='записав' else 'вивела'),s)
            s=s.replace('у 1 випадках з ', 'в одному випадку з ')
    if (s,r)==(row['prompt'],row['response']):return row
    return {**row,'prompt':s,'response':r}
