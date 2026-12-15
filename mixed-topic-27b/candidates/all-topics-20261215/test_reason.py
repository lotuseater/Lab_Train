"""Independently read all lights in the selected Bayesian network tasks."""
import json,re,collections,itertools
from graphlib import TopologicalSorter
from fractions import Fraction

def bayes(graph,evidence,query):
    deps = {}
    for node,table in graph.items():
        parents=[k for k,b in next(iter(table))]
        assert len(set(parents)) == len(parents)
        assert len(table)==2**len(parents)
        assert all([k for k,b in entry]==parents for entry in table)
        deps[node] = parents
    order=list(TopologicalSorter(deps).static_order())
    assert set(order)==set(graph) and query in graph and evidence.keys()<=graph.keys()
    # Sum integer weights over assignments compatible with all observations.
    total=success=0
    factors=[]
    for node in order:
        table=graph[node]
        by_index={tuple(b for k,b in key):v for key,v in table.items()}
        d=next(iter(by_index.values()))[1]
        assert all(0<=a<=b==d for a,b in by_index.values())
        factors.append((node,deps[node],{k:v[0] for k,v in by_index.items()},d))
    world=evidence.copy()
    def visit(i,w):
        nonlocal total,success
        if not w:return
        if i==len(factors):
            total+=w
            if world[query]:success+=w
            return
        node,parents,table,d=factors[i]
        a=table[tuple(world[k] for k in parents)]
        if evidence.get(node,False)==False:
            world[node]=False
            visit(i+1,w*(d-a))
        if evidence.get(node,True):
            world[node]=True
            visit(i+1,w*a)
    visit(0,1)
    return Fraction(success,total)

def bw1(prompt):
    def states(s):
        return tuple((name,lit=='lit') for name,lit in re.findall(r'(\w+) is (lit|dark)',s))
    parts=prompt.split('. ')
    graph=collections.defaultdict(dict)
    evidence={}
    for s in parts[2:-1]:
        if 'report says' in s:
            evidence=dict(states(s))
        else:
            node,a=re.search(r'(\w+) lights in (\d) of 8 cases$',s).groups()
            assert states(s) not in graph[node]
            graph[node][states(s)]=(int(a),8)
    query=states(parts[-1])[0][0]
    return bayes(graph,evidence,query)

def check_fld(t):
    p=t['prompt']
    r=t['response']
    facts=re.findall(r'\bfact\d+:',p)
    assert len(facts)==len(set(facts))
    refs=set(x[:-1] for x in facts)
    refs.add("void")
    assert re.fullmatch(r'__(UNKNOWN|DISPROVED|PROVED)__',r.split()[-1])
    if '->' not in r: return 'no trace'
    links=r.split('; ')[:-1]
    assert len(links)
    for l in links:
        src,dst=l.split(' -> ')
        for s in src.split(' & '):
            if s.strip("[]") not in refs:return 'unknown reference '+s[:30]
        if dst.startswith(('int','assump')):
            k=dst.split(':')[0]
            assert k not in refs
            refs.add(k)
        elif dst!='hypothesis': return 'unknown destination '+dst[:30]
    assert dst=='hypothesis'
    return 'proof links pass'
import math
pat=re.compile(r'(\w+) (?:lamp|сигнал) (is not on|is off|is dark|is lit|is on|stays on|comes on|lights up|glows|світиться|увімкнений|не світиться|вимкнений)')
def solve(t,ss,uk):
    g=collections.defaultdict(dict)
    rest=[]
    for s in ss:
        vals=[(k,v not in ('is not on','is off','is dark','не світиться','вимкнений')) for k,v in pat.findall(s)]
        nums=list(map(int,re.findall(r'\d+',s)))
        if not vals:continue
        if not rest and len(nums)==2 and '?' not in s:
            node,on=vals.pop(0 if ' whenever ' in s else -1)
            assert on and tuple(vals) not in g[node],s
            g[node][tuple(vals)]=tuple(nums)
        else:rest.extend(vals)
    query,on=rest.pop()
    p=bayes(g,dict(rest),query)
    if not on:p=1-p
    s=' '.join(ss[-3:])
    if re.search('odds|логарифм',s):return f'{math.log(p/(1-p)):.3f}'
    if re.search('digit|округли до найближчого|парне',s):return str(round(p*8))
    if re.search('proved|доведено',s):
        return (('доведено','спростовано','невідомо') if uk else ('proved','disproved','unknown'))[0 if p==1 else 1 if p==0 else 2]
    return f'{p.numerator}/{p.denominator}'
CATS=re.compile(r'old cans|sharp blades|dry ropes|wooden blocks|small bolts|marked boxes|glass bottles|labelled crates|wet sacks|new jars|steel tools|brass keys|long pipes|heavy parcels|metal lids|clean trays')
ATOMS=re.compile(r'the (?:tank is full|valve is open|door is shut|switch is up|fan turns|pump runs|lamp is lit|tray is empty|belt moves|pipe is cold|lid is tight|alarm rings|sensor blinks|motor hums|gauge is high|filter is clean|wire is warm|seal is worn)|кран відкритий|бак повний|двері зачинені|сигналізація дзвонить|лампа світиться|стрілка висока|стрічка рухається|кришка щільна|перемикач угорі|труба холодна|фільтр чистий|мотор гудить|вентилятор крутиться|дріт теплий|насос працює|лоток порожній|ущільнювач зношений|датчик блимає')
def tags(text):
    size=int(re.search(r'exactly (\d+) distinct objects',text)[1])
    atoms=sorted(set(CATS.findall(text)))
    clauses=[]
    for s in text.split('. ')[4:]:
        if not CATS.search(s):continue
        x,y=CATS.findall(s)
        stmt=s.split(': ')[-1]
        if stmt.startswith('no'): k='none'
        elif stmt.startswith(('all','each','every object','an object')): k='all'
        elif stmt.startswith(('some','there are','at least')): k='some'
        else:raise ValueError(s)
        clauses.append((k,x,y))
    def count(cs):
        worlds=[dict(zip(atoms,z)) for z in itertools.product([0,1],repeat=len(atoms))]
        for k,x,y in cs:
            if k!='some':
                worlds=[w for w in worlds if not w[x] or w[y]==(k=='all')]
        required=[(x,y) for k,x,y in cs if k=='some']
        # Each existential premise requires at least one witness. Exclude
        # worlds missing any witness by inclusion/exclusion across objects.
        total=0
        for d in range(len(required)+1):
            for subs in itertools.combinations(required,d):
                valid=sum(all(not(w[x] and w[y]) for x,y in subs) for w in worlds)
                total+=(-1)**d*valid**size
        return total
    return Fraction(count(clauses),count(clauses[:-1]))
def prop(text):
    clauses=[]
    atoms=sorted(set(ATOMS.findall(text)))
    for s in text.split('. ')[1:]:
        m=list(ATOMS.finditer(s))
        if not m:continue
        literals=[]
        for h in m:
            neg=s[:h.start()].endswith(('it is false that ','хибно, що ','не є так, що ','it is not the case that ')) or s[h.end():].startswith((' is false',' does not hold',' не виконується'))
            literals.append((h[0],not neg))
        if len(literals)==2:
            if re.search('only if|implies|then |it follows that|should |випливає|, то |, тоді ',s):
                x,y=literals[0];literals[0]=x,not y
            elif not re.search('at least|cannot both|або|обидва|одне|хоча б',s):raise ValueError(s)
        clauses.append(literals)
    assert len(clauses)>1 and len(clauses[-1])==1
    valid=match=0
    for bits in itertools.product([0,1],repeat=len(atoms)):
        w=dict(zip(atoms,bits))
        if all(any(w[x]==y for x,y in clause) for clause in clauses[:-1]):
            valid+=1
            x,y=clauses[-1][0]
            match+=int(w[x]==y)
    return Fraction(match,valid)


def test_original():
    """Validate answer keys before edits, then confirm the adjusted binary label distribution."""
    import gzip, sys
    from pathlib import Path
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from build import PARENT, RAW, audit, reason
    from hashlib import sha256
    if not __debug__:
        raise RuntimeError("Run without -O")
    counts, binary = collections.Counter(), collections.Counter()
    digest=sha256()
    with gzip.open(PARENT,"rb") as source:
        for line in source:
            digest.update(line)
            row=json.loads(line)
            if 'reason-mix' not in row['source']:
                continue
            q,a,key=row['prompt'],row['response'],row['source_id']
            if key.startswith('fld-'):
                counts[check_fld(row)]+=1
                continue
            if key.startswith('bw1-'):
                p=bw1(q)
                assert int(8*p+Fraction(1,2))==int(a)
                counts['bw1']+=1
                if (8*p).denominator==2: counts['ties']+=1
                continue
            if audit.category(row)=='tariff':
                assert audit.tariff_result(q)==a
                counts['tariff']+=1
                continue
            if re.fullmatch(r'(?:yes|no|так|ні)(?: \d+)*',a):
                # repair() calls inventory() and checks the original closure and proof.
                answer=reason.repair(row)['response']
                if len(answer.split())==1:
                    binary[answer]+=1
                counts['inventory']+=1
                continue
            for sep in ('fresh independent draw for that lamp. ','якого стосується це правило. '):
                if sep in q:
                    assert solve(row,q.split(sep)[1].split('. '),'lamp' not in sep)==a
                    counts['lamp']+=1
                    break
            else:
                text=q.lower()
                tag='tags' if 'category names' in text else 'prop'
                p=tags(text) if tag=='tags' else prop(text)
                if 'доведено' in text or 'proved' in text:
                    labels=('доведено','спростовано','невідомо') if 'і' in text else ('proved','disproved','unknown')
                    result=labels[0 if p==1 else 1 if p==0 else 2]
                else:
                    result=f'{p.numerator}/{p.denominator}'
                assert result==a, key
                counts[tag]+=1
    assert digest.hexdigest()==RAW
    assert counts=={'proof links pass':4205,'no trace':9795,'bw1':14000,'ties':24,'tariff':2086,
                    'inventory':2827,'lamp':7013,'tags':973,'prop':1101},counts
    assert binary=={'yes':520,'no':520,'так':229,'ні':228},binary
    print(counts,binary)


if __name__=='__main__':
    test_original()
