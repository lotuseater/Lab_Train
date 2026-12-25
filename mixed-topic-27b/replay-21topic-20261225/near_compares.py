# Rows of replay-21topic-20261225 to leave out because they come near a row the compares read (review, board 2465/2474).
# Rule: text lowercased, every run of non-word characters made one space; 13-word runs of prompt + response (replay) and
# prompt + text (compare); a run found in 20 or more replay rows is template and is not counted; a replay row is near
# when it shares 10 or more runs with one compare row of general_text_lab_train or eval_panel_v1; the compare rows' own
# ids are left out by the existing exclusion. A topics21 arm leaves out every row of each group (group_id) holding a near row.
# Usage: python3 -B near_compares.py FIXTURES_DIR (the lab repository's tools/lab-nn/tests/fixtures), run in this folder.
import json,gzip,re,collections,hashlib,sys
F=sys.argv[1].rstrip('/')+'/'
norm=lambda s: re.sub(r'\W+',' ',s.lower()).strip()
def grams(s,n=13):
    w=norm(s).split(); return {hashlib.blake2b(' '.join(w[i:i+n]).encode(),digest_size=8).digest() for i in range(max(0,len(w)-n+1))}
sets={k:[json.loads(l) for l in open(F+k+'.jsonl') if l.startswith('{')] for k in ('general_text_lab_train','eval_panel_v1')}
own={x['id'] for rows in sets.values() for x in rows}
owner=collections.defaultdict(list)
for k,rows in sets.items():
    for i,x in enumerate(rows):
        for h in grams(x.get('prompt','')+' '+x.get('text','')): owner[h].append((k,i))
rows=[json.loads(l) for l in gzip.open('train.jsonl.gz','rt')]
rg=[grams(r['prompt']+' '+r.get('response','')) for r in rows]
df=collections.Counter(h for g in rg for h in g if h in owner)
tmpl={h for h,c in df.items() if c>=20}
near=set()
for j,(r,g) in enumerate(zip(rows,rg)):
    if r['id'] in own: continue
    c=collections.Counter(o for h in g if h in owner and h not in tmpl for o in owner[h])
    if c and max(c.values())>=10: near.add(j)
groups={rows[j]['group_id'] for j in near}
drop=[r['id'] for r in rows if r['group_id'] in groups and r['id'] not in own]
out='replay-21topic-near-compares.jsonl'
open(out,'w').write(''.join(json.dumps({'id':i})+'\n' for i in sorted(drop)))
sha=hashlib.sha256(open(out,'rb').read()).hexdigest()
man={'file':out,'sha256':sha,'rows':len(drop),'near_rows':len(near),'groups':len(groups),'set':'mixed-topic-27b/replay-21topic-20261225/train.jsonl.gz','set_sha256':hashlib.sha256(open('train.jsonl.gz','rb').read()).hexdigest(),
 'compares':{k:hashlib.sha256(open(F+k+'.jsonl','rb').read()).hexdigest() for k in sets},
 'rule':'13-word runs of normalised text (lowercase, non-word runs to one space); runs in 20+ replay rows are template; a replay row is near when it shares 10+ other runs with one compare row; every row of a group holding a near row is listed; the compare rows themselves are left out by their own ids','by':'review, board 2465/2474'}
json.dump(man,open('replay-21topic-near-compares.manifest.json','w'),indent=1)
print(json.dumps({k:man[k] for k in ('sha256','rows','near_rows','groups')}))
