"""Independent parser and table composition; does not import build.py."""
import collections, gzip, hashlib, json, re, sys
from pathlib import Path
def get(p):return [json.loads(l) for l in gzip.decompress(p.read_bytes()).splitlines()]
def read_prompt(r):
    p=r['prompt']; patterns=[
      (r'In transition table (\w+), apply (\w+) to state (N\d\d)\. Give the resulting state\.\nAnswer:',(1,3,2),'atomic'),
      (r'Table (\w+): which state follows (N\d\d) under the single operation (\w+)\?\nAnswer:',(1,2,3),'atomic'),
      (r'У таблиці переходів (\w+) застосуйте (\w+) до стану (N\d\d)\. Вкажіть отриманий стан\.\nВідповідь:',(1,3,2),'atomic'),
      (r'Таблиця (\w+): який стан слідує за (N\d\d) після єдиної операції (\w+)\?\nВідповідь:',(1,2,3),'atomic'),
      (r'In transition table (\w+), start at (N\d\d)\. Apply operations ([a-z, ]+), in the listed order\. Give the final state\.\nAnswer:',(1,2,3),'chain'),
      (r'У таблиці переходів (\w+) почніть зі стану (N\d\d)\. Застосуйте операції ([a-z, ]+) у вказаному порядку\. Вкажіть кінцевий стан\.\nВідповідь:',(1,2,3),'chain')]
    hits=[]
    for pat,order,kind in patterns:
        if m:=re.fullmatch(pat,p):hits.append((*[m.group(i) for i in order],kind))
    assert len(hits)==1;w,s,ops,kind=hits[0]
    return w,s,tuple(ops.split(', ')),kind
def verify(root):
    t=json.loads((root/'TABLES.json').read_text());m=json.loads((root/'MANIFEST.json').read_text());assert hashlib.sha256((root/'TABLES.json').read_bytes()).hexdigest()==m['table_sha256']
    assert len(t)==12
    all_edges={}; reserved=collections.defaultdict(set)
    for w,table in t.items():
        assert len(table)==6
        for op,values in table.items():
            assert len(values)==32 and set(values)=={e['target'] for e in values.values()}
            assert collections.Counter(e['class'] for e in values.values())=={'chain':24,'dev-only':4,'held-only':4}
            for s,e in values.items():
                all_edges[w,s,op]=e['target'];reserved[e['class']].add((w,s,op))
    rows={}; prompts=set(); ids=set(); seen_chain={}; classes_by_file={}; counts={}
    for file,meta in m['files'].items():
        p=root/file;data=get(p);assert len(data)==meta['rows'] and len({r['group_id'] for r in data})==meta['groups']
        assert hashlib.sha256(p.read_bytes()).hexdigest()==meta['sha256']
        rows[file]=data
        if '-input' in file:
            assert all('answer' not in r and 'trace' not in r and 'operations' not in r and 'edge_classes' not in r for r in data)
            continue
        cls=collections.Counter()
        for r in data:
            assert r['id'] not in ids and r['prompt'] not in prompts;ids.add(r['id']);prompts.add(r['prompt'])
            w,s,ops,kind=read_prompt(r);assert (w,s,ops,kind)==(r['world_id'],r['start'],tuple(r['operations']),r['kind'])
            assert len(ops)==r['depth'];edges=[];trace=[s]
            for op in ops:
                e=(w,trace[-1],op);edges.append(e);trace.append(all_edges[e])
            mask=[next(key for key,val in reserved.items() if e in val) for e in edges]
            assert trace==r['trace'] and trace[-1]==r['answer'] and mask==r['edge_classes']
            cls.update(edges)
            if kind=='chain':
                z=(w,s,ops);old=seen_chain.setdefault(z,(r['split'],r['group_id'],r['arm']));assert old==(r['split'],r['group_id'],r['arm'])
                if r['split']=='train' or r['arm']=='chain':assert set(mask)=={'chain'}
                else:
                    assert r['arm']==r['split']+'-only' and mask.count(r['arm'])==1 and set(mask)=={'chain',r['arm']}
        classes_by_file[file]=cls;counts[file]=len(data)
    assert set(classes_by_file['train-atomic.jsonl.gz'])==set(all_edges)
    assert set(classes_by_file['train-chain.jsonl.gz'])==reserved['chain']
    for split in ['dev','held']:
        for kind in ['atomic','chain']:
            key=rows[f'{split}-{kind}-key.jsonl.gz'];inp=rows[f'{split}-{kind}-input.jsonl.gz']
            assert len(key)==len(inp);assert all(all(a[k]==v for k,v in b.items()) for a,b in zip(key,inp))
            if kind=='atomic':
                assert set(classes_by_file[f'{split}-{kind}-key.jsonl.gz'])==reserved[split+'-only']
                continue
            groups=collections.defaultdict(list);pos=collections.Counter()
            for r in key:groups[r['group_id']].append(r)
            for g,rs in groups.items():
                assert len(rs)==4
                assert {r['language'] for r in rs}=={'en','uk'}
                assert len({tuple(r['operations']) for r in rs})==1 and len({r['world_id'] for r in rs})==1
                for lang in ['en','uk']:
                    a,b=[r for r in rs if r['language']==lang]
                    assert {a['arm'],b['arm']}=={'chain',split+'-only'} and a['start']!=b['start'] and a['answer']!=b['answer']
                target=next(r for r in rs if r['arm']==split+'-only')
                pos[target['world_id'],target['depth'],target['edge_classes'].index(split+'-only')]+=1
            for w in t:
                for depth in [2,4,8]:
                    assert all(pos[w,depth,i]==24//depth for i in range(depth))
    return dict(verified_annotated_rows=len(ids),unique_prompts=len(prompts),files_checked=len(rows),atomic_edges=len(all_edges),ordinary_edges_seen_in_actual_train_chains=len(reserved['chain']),dev_edges_seen_atomic_only=len(reserved['dev-only']),held_edges_seen_atomic_only=len(reserved['held-only']),unique_chain_semantics=len(seen_chain),cross_split_chain_overlap=0,paired_semantic_groups_per_split=864,matched_operation_sequence=True,held_transition_position_balanced=True,eval_input_omits_answers=True,label_oracle='independent text parser and sequential permutation lookup',counts=counts)
if __name__=='__main__':print(json.dumps(verify(Path(sys.argv[1])),indent=2,sort_keys=True))
