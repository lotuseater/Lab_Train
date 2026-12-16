"""Independent parsing and arithmetic checks for synthetic case families."""
from collections import Counter
from itertools import permutations
from fractions import Fraction
from skills import examples,TOPICS
import json,re
def numbers(s):
    return [int(x) for x in re.findall(r'(?<![a-zA-Z])\b\d+\b',s)]
def clocks(s):
    return [60*int(h)+int(m) for h,m in re.findall(r'(\d\d):(\d\d)',s)]
def without_times(s):
    return re.sub(r'\d\d:\d\d','',s)
def atoms(s):
    return re.findall(r'[A-Z]\d{3}',s)
def proof(k,q,a):
    if k==0:
        base,step,base0,step0=map(int,re.findall(r'[0-9]+',q))
        assert base==base0 and step==step0
        cur=base
        for idx in range(12):
            assert cur==base+step*idx
            cur+=step
    elif k==1:
        base,divisor=[int(x) for x in re.findall(r'(\d+)ⁿ',q)+re.findall(r'(\d+)\.',q)]
        assert all((base**n-1)%divisor==0 for n in range(24))
    elif k==2:
        target=atoms(q.splitlines()[0])[0]
        facts={i+1:atoms(line) for i,line in enumerate(q.splitlines()[1:])}
        for proof_line in a.splitlines():
            n,x,y=numbers(proof_line)
            head=atoms(proof_line)
            assert facts[x]+head==facts[y]
            facts[n]=head
        assert facts[6]==[target]
    elif k==3:
        literals=r'¬?[A-Z]\d{3}'
        clauses={i:set(re.findall(literals,s)) for i,s in enumerate(re.split(r'\(\d\) ',q)[1:],1)}
        for i,s in enumerate(re.split(r'\(\d\) ',a)[1:],4):
            xx,yy=numbers(s)
            resolvent=clauses[xx]|clauses[yy]
            x=next(x for x in resolvent if '¬'+x in resolvent)
            resolvent-={x,'¬'+x}
            assert set(re.findall(literals,s))==resolvent
            clauses[i]=resolvent
        assert clauses[5]=={atoms(q)[0]}
    elif k==4:
        assert (a.startswith(('Yes.','Так.')))==(atoms(q).count(atoms(q)[0])==2 and '⊢' in a)
        implication=re.search(r'([A-Z]\d{3}) → ([A-Z]\d{3})',q)
        assert implication
        affirmative=a.startswith(('Yes.','Так.'))
        assert affirmative==((atoms(q)[-1] if q.startswith('Does') else atoms(q)[0])==implication[2])
    elif k==5:
        m,n,n2,o,o2,m2=atoms(q)
        assert n==n2 and o==o2 and m==m2
        assert atoms(a)==[n,o,o,n,m,n,n,m]
    elif k==6:
        start,x,m,y,n,z,z2,v=atoms(q)
        assert start==x and y==m and n==v and z==z2
        closure={start}
        for _ in range(4):
            for deps,res in [({x},m),({n,y},z),({z},v)]:
                if deps<=closure:closure.add(res)
        assert closure==set(atoms(a.split('.')[0]))
    else:
        x,u=re.search(r'(\d+)n \+ (\d+)',q).groups()
        assert (int(u)%int(x)==0)==a.startswith(('True.','Істинне.'))
def inspect(topic,lang,q,a,g):
    assert all(v and v.strip()==v and '\ufffd' not in v for v in (q,a,g))
    k=int(g.split('/')[2])
    if topic=='recall':
        assert a in q
    elif topic=='analysis':
        if k==0:
            x,u,y,v=numbers(q)
            assert (Fraction(x,u)>Fraction(y,v))==('>' in a)
        elif k==1:
            step,*xs=numbers(q)
            diffs=[(p,xs[0]+step*i) for i,p in enumerate(xs) if p!=xs[0]+step*i]
            assert diffs==[tuple(numbers(a)[:2])]
        elif k==2:
            x,y,u,v=numbers(q)
            assert Fraction(a.split('= ')[1].split()[0])==Fraction(x*u+y*v,x+y)
        elif k==3:
            x,y,both=numbers(q)
            assert numbers(a)[-1]==x+y-2*both
        elif k==4:
            limit=numbers(q)[0]
            data=[s.split(' | ') for s in q.splitlines()[1:]]
            assert a==(', '.join(name for name,v,ok in data if ok in ('так','yes') and int(v)<=limit) or ('None qualify.' if lang=='en' else 'Жодне не підходить.'))
        elif k==5:
            x,y=numbers(q)
            assert f'{y-x:+d}' in a
        elif k==6:
            x,y,z,s=numbers(q)
            assert abs(x+y+z-s)==numbers(a)[0]
            assert (x+y+z<s)==a.startswith(('Overstated','Завищено'))
        elif k==7:
            vals=numbers(q.replace('1,000','1000'))
            assert (vals[-1]>=10*vals[0])==a.startswith(('Yes.','Так.'))
    elif topic=='planning':
        ns=numbers(without_times(q))
        ts=clocks(q)
        if k==0:
            end=ts[0]+max(ns[:2]);assert clocks(a)==[end,end+ns[2]]
        elif k==1:
            x,u=sorted(ns,reverse=True)
            n,last=numbers(a);assert x==(n-1)*u+last and 1<=last<=u
        elif k==2:
            assert clocks(a)==[ts[0]-sum(ns)]
        elif k==3:
            assert clocks(a)==[ts[0]+ns[0]+ns[1],ts[0]+sum(ns)]
        elif k==4:
            order=atoms(a)
            assert len(set(order))==4
            for s in q.splitlines()[1:]:
                x,y=atoms(s);assert order.index(x)<order.index(y)
        elif k==5:
            t,x,u,y,v=ns
            assert numbers(a)==[x+t*u,y+t*v]
        elif k==6:
            x,avail,u=ns;count,waste=numbers(a)
            assert avail+count*u==x+waste and 0<=waste<u
        elif k==7:
            assert clocks(a)==[max(ts[::2]),min(ts[1::2])]
    elif topic=='tool-use':
        if k<4:
            args=json.loads(a)
            sig=re.findall(r'(\w+):(integer|string|boolean)',q)
            assert set(args)==set(dict(sig))
            for field,t in sig:
                assert type(args[field])=={'integer':int,'string':str,'boolean':bool}[t]
                assert str(args[field]) in q or args[field] is True
        elif k==4:
            data=json.loads(q.splitlines()[1]);assert a==sorted((d['cost'],d['ref']) for d in data if d['open'])[0][1]
        elif k==5:assert a.endswith('?') and ('minutes' in a or 'хвилин' in a)
        elif k==6:
            ls=sum([json.loads(s) for s in q.splitlines()[1:]],[])
            assert sorted(set(ls),key=ls.index)==json.loads(a)
        elif k==7:
            obj=json.loads(q.splitlines()[1]);key,field=re.search(r'(stats|previous)\.(\w+)',q).groups()
            assert obj[key][field]==int(a)
    elif topic=='english-evidence':
        assert lang=='en'
        if k==5:
            x,y,diff=numbers(q)
            assert y-x==diff and y<=100 and f'{diff} percentage points' in a
        if k==6:
            low,high,b=numbers(q)
            assert (low<=b<=high)==a.startswith('It is possible')
    elif topic=='logic':proof(k,q,a)
if __name__=='__main__':
    rows=list(examples())
    assert rows==list(examples())
    assert len({q.casefold() for _,_,q,_,_ in rows})==len({g for *_,g in rows})==len(rows)==5760
    assert Counter(t for t,*_ in rows)=={t:960 for t in TOPICS}
    for row in rows:
        try:inspect(*row)
        except Exception:
            print(row)
            raise
    print('PASS',len(rows),Counter(x[1] for x in rows))
