#!/usr/bin/env python3
"""Build a reproducible direct27b training selection. The historical pack stays immutable."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import gzip, json, re, shutil, subprocess, sys, tempfile, unicodedata

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import chance, audit, filter_uk, reason, software, concise, flight, pc, science, skills

PARENT = HERE.parents[1]/'data/pack-1210/train-0654014ad3ab/train.jsonl.gz'
RAW = 'f1c3fe528b318957499b55764a0b74897fc9c38a127311763e8dc3b8b7710d0f'
WORKED = '53f009ee9b127288a57160686573716b155418de19f040948ad58a40f6d2f392'
VALUES = 'eb4575f8fa22dd092e61b754696cc4181a662bfa36ebb72fef86ae84ba13c3fb'
CPP = '19c8c6720ad7b69fb7b65e9b4c04f09208308f1fc763be5ffc67931a2eae8001'
AUTHOR = 'synthetic:codex-multitopic-1215'
POLITICAL = {'anti-imperialism','occupation','genocide','imperial-propaganda','electoral-integrity',
             'self-determination','indigenous-cultures','dissent'}
PUBLIC = re.compile(r'\b(election\w*|vot(?:e|ers?|ing)|politic\w*|dictator\w*|parliament\w*|'
                    r'ukrain\w*|russia\w*|china|chinese|tibet\w*|taiwan\w*|uyghur\w*|'
                    r'georgia\w*|chech\w*|soviet\w*|kremlin|colonial\w*|imperial\w*|'
                    r'genocide|invasion|annexation|regime|aggressor|president|minister|'
                    r'trump|putin|xi jinping|musk|zuckerberg|holodomor|dostoevsky|tolstoy)\b',re.I)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def hashtext(s):
    return sha256(s.encode('utf8')).hexdigest()


def digest(file):
    with file.open('rb') as f:
        return sha256(f.read()).hexdigest()


def norm(s):
    # Keep code operators, signs, case-sensitive literals and line indentation in the record.
    return ' '.join(unicodedata.normalize('NFKC',s).casefold().split())


def dump(d):
    return json.dumps(d, ensure_ascii=False, sort_keys=True, separators=(',',':'), allow_nan=False)


def read(file, pin=None):
    if pin:
        require(digest(file)==pin, f'input digest mismatch: {file}')
    with file.open(encoding='utf8') as f:
        for line in f:
            yield json.loads(line)


def label(row):
    s, key, a = row['source'], row['source_id'], row['response']
    if row['topic']=='ukrainian':
        return 'ukrainian'
    if row['topic']=='cpp-software':
        if 'python' in s:
            return 'python'
        if 'issue-fix' in s or 'watcher-' in s:
            return 'software-engineering'
        return 'cpp'
    require(row['topic']=='logic-probability-reasoning', s)
    if 'spatial' in s:
        return 'spatial'
    if 'fact_group' in row:
        return dict(P='probability',F='physics',L='logic',M='mathematics',
                    A='mathematics',G='mathematics',S='spatial')[row['fact_group'][0]]
    if key.startswith('bw1-'):
        return 'probability'
    if key.startswith('fld-'):
        return 'logic'
    require(key.startswith('reason-'), key)
    if audit.category(row)=='tariff':
        return 'mathematics'
    if re.fullmatch(r'-?\d+(?:[./]\d+)?',a):
        return 'probability'
    require(a.split()[0] in ('yes','no','так','ні','proved','disproved','unknown',
                             'доведено','спростовано','невідомо'), 'unclassified: '+key)
    return 'logic'


def parent_rows(folder, counts):
    raw, worked = folder/'original.jsonl', folder/'worked.jsonl'
    with gzip.open(PARENT,'rb') as f, raw.open('xb') as target:
        shutil.copyfileobj(f,target)
    subprocess.run(['node', HERE/'apply.cjs', raw, RAW, worked],check=True)
    for row in read(worked,WORKED):
        counts['parent']+=1
        if row['topic']=='values':
            counts['legacy_values_superseded']+=1
            continue
        fail=filter_uk.exclusion(row)
        if fail:
            counts['uk_exclude_'+fail]+=1
            continue
        fixed=software.repair(row)
        if fixed is None:
            counts['software_excluded']+=1
            continue
        if 'worked_target_provenance' in row:
            counts['worked_targets']+=1
        if not row.get('author'):
            require(row['source'].endswith('/spatial-train.items.jsonl'),'unattributed row')
            row['author']='program:spatial-generator (templates Ornith-1.5-122B and Gemini 3.8 Flash)'
        if row['topic']=='logic-probability-reasoning':
            fixed=reason.repair(audit.repair(row))
        x=dict(fixed)
        x['parent_topic']=row['topic']
        x['topic']=label(row)
        x['group_id']='parent:'+str(x.get('fact_key') or x['id'])
        if (row['prompt'],row['response'])!=(x['prompt'],x['response']):
            counts['revised_'+x['topic']]+=1
            x['parent_author']=row['author']
            x['revision_author']=AUTHOR
            x['parent_id']=row['id']
            if x['prompt']!=row['prompt']:
                x['parent_question_sha256']=row.get('question_sha256')
                x['question_sha256']=hashtext(norm(x['prompt']))
                x['id']=hashtext('mix-1215|'+row['id']+'|'+x['question_sha256'])
        if 'language' not in x:
            x['language']=x.get('lang') or ('uk' if row['topic']=='ukrainian' or
                                         re.search(r'[А-ЯІЇҐЄа-яіїґє]{3}',x['prompt']) else 'en')
        yield x


def fresh(topic, lang, prompt, answer, group, source, key=None, author=AUTHOR, **extra):
    topic,lang,group=str(topic),str(lang),str(group)
    require(lang in ('uk','en') and group.strip() and topic.strip(),'bad source label')
    sid=key or group+'-'+lang+'-'+hashtext(prompt)[:16]
    q=hashtext(norm(prompt))
    return dict(topic=topic, language=lang, group_id=source+':'+group, source=source, source_id=sid,
                prompt=prompt, response=answer, author=author, question_sha256=q,
                id=hashtext('mix-1215|'+source+'|'+sid+'|'+q),**extra)


def values(folder):
    path=folder/'bilingual'
    subprocess.run(['node',HERE.parent/'values-depth-20261213/values-augmentation/augment.cjs',path],
                   check=True,stdout=subprocess.DEVNULL)
    rows=defaultdict(list)
    for v in read(path/'values.jsonl',VALUES):
        rows[v['case_id']].append(v)
    require(len(rows)==1220,'bad case count')
    for cid, vs in sorted(rows.items()):
        require(len(vs)==20,'missing translation')
        en=next(v for v in vs if v['language']=='en' and v['paraphrase_id']==1)
        political=en['subtopic'] in POLITICAL or PUBLIC.search(en['prompt']+' '+en['answer'])
        # Rotate three of nine alternate phrasings over cases. Both languages get the same four.
        chosen={1,*sorted(range(2,11),key=lambda k:hashtext(cid+'#'+str(k)))[:3]}
        for v in vs:
            if v['paraphrase_id'] in chosen:
                yield fresh('politics' if political else 'values',v['language'],v['prompt'],v['answer'],
                            v['group_id'],'values-10x',v['id'],v.get('author','synthetic:values-bilingual-1215'),case_id=cid,
                            paraphrase_id=v['paraphrase_id'],subtopic=v['subtopic'],source_refs=v.get('source_refs',[]))


def supplements(folder):
    yield from values(folder)
    for r in read(HERE.parent/'cpp-contract-contrast-20261213/train.jsonl',CPP):
        yield fresh('cpp',r['lang'],r['prompt'],r['response'],r['group_id'],'cpp-contract',r['id'],r['author'])
    for r in read(HERE/'ukrainian.jsonl'):
        yield fresh('ukrainian','uk',r['prompt'],r['answer'],r['group_id'],'uk-authored',r['id'])
    for mod in [flight,pc,science,skills,concise,chance]:
        for args in mod.examples():
            yield fresh(*args,source=mod.__name__+'.py')


def build(out):
    require(__debug__, 'validation needs Python without -O')
    out.mkdir()
    weights=json.loads((HERE/'weights.json').read_text())
    require(sum(weights.values())==1000 and min(weights.values())>0,'bad sampling weights')
    shutil.copyfile(HERE/'weights.json',out/'weights.json')
    stats,seen,ids=Counter(),{},set()
    groups={}
    counts=defaultdict(Counter)
    languages=defaultdict(Counter)
    source_counts=defaultdict(Counter)
    cases=defaultdict(set)
    with tempfile.TemporaryDirectory(dir=out) as root, \
         (out/'train.jsonl').open('x',encoding='utf8') as train, \
         (out/'check.jsonl').open('x',encoding='utf8') as check:
        def emit(r,split):
            q=hashtext(norm(r['prompt']))
            topic,group=r['topic'],r['group_id']
            require(r['prompt'].strip() and r['response'].strip() and r['author'].isascii()
                    and 'claude' not in r['author'].lower() and topic in weights, f'invalid {r["id"]}')
            require(not re.search(r'<\|im_(?:start|end)\|>', r['prompt']+r['response']), 'template injection')
            require(r['id'] not in ids, 'duplicate id '+r['id'])
            if q in seen:
                require(split=='train' and group.startswith('parent:') and
                        seen[q]==(split,norm(r['response'])), 'duplicate or conflicting prompt '+r['id'])
                stats['parent_redundant']+=1
                return
            seen[q]=(split,norm(r['response']))
            ids.add(r['id'])
            require(groups.setdefault(group,split)==split,'group split')
            r['split']=split
            counts[split][topic]+=1
            if split=='train':
                languages[topic][r['language']]+=1
                source_counts[topic][r['source']]+=1
            if 'case_id' in r:
                cases[split].add(r['case_id'])
            (train if split=='train' else check).write(dump(r)+'\n')
        for r in parent_rows(Path(root),stats):
            emit(r,'train')
        for r in supplements(Path(root)):
            held=int(hashtext('review-v1|'+r['group_id'])[:8],16)%20==0
            emit(r,'check' if held else 'train')
    require(stats['parent']==102021 and stats['worked_targets']==816,'incomplete parent')
    require(sum(counts['train'].values())>=100000,'below question floor')
    require(set(counts['train'])==set(counts['check'])==set(weights),
            'topic coverage '+str(set(weights)-set(counts['check'])))
    require(not cases['train'] & cases['check'] and len(cases['train']|cases['check'])==1220,
            'Values case leakage')
    result=dict(schema='lab.education-selection.1215.v1',status='assembled_not_native_receipt',
                parent_sha256=RAW,worked_sha256=WORKED,values_export_sha256=VALUES,
                parent_audit=stats,source_counts=source_counts,train_languages=languages,
                values_cases={k:len(v) for k,v in cases.items()},weights=weights,
                normalized_prompts=len(seen),groups=len(groups),
                **{k:dict(rows=sum(v.values()),topics=v,sha256=digest(out/(k+'.jsonl'))) for k,v in counts.items()})
    (out/'selection.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
    print(json.dumps(result['train']))


if __name__=='__main__':
    build(Path(sys.argv[1]).resolve())
