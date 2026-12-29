"""Verify the immutable Stage C dated binding diagnostic using an independent replay."""
import collections, gzip, json, pathlib, re
root=pathlib.Path(__file__).parent/'data'
seen={}
for split, n in [('train',48),('dev',16),('words',16),('long',16),('other',16)]:
    path=root/f'{split}.jsonl.gz'
    rows=[json.loads(line) for line in gzip.open(path,'rt')]
    assert len(rows)==n
    keys=set()
    for r in rows:
        h=r['history']
        assert 0<=h['observed_at']<h['episode']
        active={}; last={}; previous=0
        for e in h['events']:
            t,k=e['episode'],e['support']
            assert 0<t and previous<=t and last.get(k,0)<t
            previous=last[k]=t
            if t>h['observed_at']: continue
            if e['op']=='put':
                assert e['from']<e['until']
                active[k]=e
            else:
                assert e['op']=='withdraw' and active.pop(k,None) is not None
        values={}
        for e in active.values():
            if e['from']<=h['valid_at']<e['until']:
                name, count=re.fullmatch(r'(\w+) has (\d+) pens\.',e['text']).groups()
                assert name not in values
                values[name]=int(count)
        who=r['prompt'].split()[0]
        answer='unknown' if who not in values else f'{values[who]} plus 3 is {values[who]+3}'
        assert r['answer']==answer
        assert r['formal']==f'c_find({who}, 3); q_count({who}, pens)'
        assert r['prompt'][:r['statement_ends'][0]]==f'{who} finds 3.'
        assert r['prompt'][r['question_end']:]=='\nAnswer:'
        key=(r['prompt'],json.dumps(h,sort_keys=True))
        assert key not in keys
        keys.add(key)
    assert not any(keys & other for other in seen.values()),split
    seen[split]=keys
    print(split,len(rows),dict(collections.Counter(r['answer'] for r in rows)))
print('PASS 112 rows, exact independent replay answers; no duplicate complete rows across splits')
