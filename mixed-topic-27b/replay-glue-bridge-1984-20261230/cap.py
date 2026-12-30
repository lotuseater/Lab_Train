"""Optional exclusion overlay for raw row and group quotas in an existing stream."""
from build import NEAR,lines
import collections,gzip,hashlib,json,sys
from pathlib import Path

def overlay(directory,total_rows,total_groups,seed):
    rows=list(map(json.loads,gzip.open(directory/'train.jsonl.gz')))
    blocked={r['id'] for r in lines(directory/NEAR)}
    groups=collections.defaultdict(list)
    for r in rows:
        if r['id'] not in blocked:
            groups[r['group_id']].append(r)
    def rank(g):
        return hashlib.sha256((seed+'|'+g).encode()).digest()
    order=sorted(groups,key=lambda g:(groups[g][0]['topic']!='language',len(groups[g]),rank(g)))
    kept=sum(map(len,groups.values()))
    omit=[]
    for g in order:
        if 50*kept<=total_rows and 50*len(groups)<=total_groups:
            break
        remove=groups.pop(g)
        omit.extend(r['id'] for r in remove)
        kept-=len(remove)
    assert 50*kept<=total_rows and 50*len(groups)<=total_groups
    return sorted(omit),kept,len(groups)

if __name__=='__main__':
    omit,n,g=overlay(Path(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),sys.argv[4])
    Path(sys.argv[5]).write_text(''.join(json.dumps(dict(id=i))+'\n' for i in omit))
    print(len(omit),'excluded for share only',n,'retained rows',g,'groups')
