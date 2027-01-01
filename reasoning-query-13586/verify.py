"""Use the lab #6444 solve_fields executable for independent answer checks."""
import gzip
import json
import subprocess
from pathlib import Path
import sys

assert __debug__
source,bank,solver=map(Path,sys.argv[1:])
def read(file):
    with gzip.open(file) as f:
        return list(map(json.loads,f))
original=read(source)
train,fresh,reverse=[read(bank/(name+'.jsonl.gz')) for name in ('change','fresh','reverse')]
assert len(original)==len(train)==1024 and len(fresh)==len(reverse)==96
assert len({r['prompt'] for r in train})==1024
changed=0
for a,b in zip(original,train,strict=True):
    if a==b:
        continue
    changed+=1
    assert a['statements']==b['statements'] and a['statement_ends']==b['statement_ends']
    assert a['prompt'].splitlines()[0]==b['prompt'].splitlines()[0]
    assert a['question'][1]['trait']==b['question'][1]['trait']
    assert a['question'][1]['who']!=b['question'][1]['who'] and a['answer']!=b['answer']
assert changed==192 and original[:384]==train[:384] and original[768:]==train[768:]
for i in range(384,768,4):
    a,b,c,d=train[i:i+4]
    assert a['formal']==b['formal'] and c['formal']==d['formal']
    assert a['question']!=c['question'] and a['answer']==c['answer']
def people(rows):
    return {s[1]['who'] for r in rows for s in r['statements'] if 'who' in s[1]}
assert people(fresh).isdisjoint(people(train))
for a,b in zip(fresh,reverse,strict=True):
    assert a['formal']==b['formal'] and a['prompt']!=b['prompt']
    assert a['prompt'].splitlines()[0]==b['prompt'].splitlines()[0]
for rows in (train[384:768],fresh,reverse):
    for r in rows:
        text=r['prompt'].encode()
        assert text[r['question_end']-1]==ord('?')
        assert all(text[i-1]==ord('.') for i in r['statement_ends'])
    out=subprocess.check_output([solver],input=''.join(r['formal']+'\n' for r in rows),text=True)
    assert out.splitlines()==[r['answer'] for r in rows]
print('192 changed, 832 unchanged, 576 answer checks passed')
word=read(bank/'word.jsonl.gz')
assert len({r['prompt'] for r in word})==1024
for a,b,c in zip(original,train,word,strict=True):
    assert (a==b)==(a==c)
    assert a['formal']==c['formal'] and a['question']==c['question']
    assert a['statements']==c['statements'] and a['statement_ends']==c['statement_ends']
    if a!=c:
        assert c['prompt'].encode()[c['question_end']-1]==ord('?')
        assert a['prompt'].splitlines()[0]==c['prompt'].splitlines()[0]
        q=c['prompt'].splitlines()[1]
        assert q.index(c['question'][1]['trait'])<q.index(c['question'][1]['who'])
print('wording control preserves every formal label')
