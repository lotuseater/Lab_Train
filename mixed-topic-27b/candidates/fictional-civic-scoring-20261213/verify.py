#!/usr/bin/env python3
"""Independent read-only validation of fictional civic scoring JSONL.

Re-parse actual rendered prompts; never trust labels or parameters to score.
Usage: python3 verify.py train-candidates.jsonl
"""
import collections
import json
from pathlib import Path
import re
import sys

SCHEMA = 'lab.fictional-civic-scoring-candidate.v1'
RULE = re.compile(r'^(?:Score|Бал) = (\d+)\*service \+ (\d+)\*reliability - (\d+)\*cost\.', re.M)
A = re.compile(r'^A: service=(\?|\d+); reliability=(\d+); cost=(\d+)\.$', re.M)
B = re.compile(r'^B: service=(\d+); reliability=(\d+); cost=(\d+)\.$', re.M)
POSTER = re.compile(r'^(?:Unscored|Неврахований) poster_color: (amber|teal|not_reported)\.$', re.M)
ALLOWED = ('A','B','TIE','UNKNOWN')


def check(ok, what):
    if not ok:
        raise AssertionError(what)


def parse_prompt(prompt):
    check(isinstance(prompt, str), 'prompt string')
    matches = [r.search(prompt) for r in (RULE, A, B, POSTER)]
    check(all(matches), 'incomplete rendered prompt')
    rule, a, b, poster = matches
    weights = tuple(map(int, rule.groups()))
    original_a = a.group(1)
    va = None if original_a == '?' else int(original_a)
    aa = (va, int(a.group(2)),int(a.group(3)))
    bb = tuple(map(int, b.groups()))
    check(all(1 <= w <= 4 for w in weights), 'weight range')
    check(all(v is None or 0 <= v <= 20 for v in aa+bb), 'attribute range')
    check('[0,20]' in prompt and ('not reported.' in prompt or 'відсутнє значення.' in prompt), 'missing-value semantics')
    return weights, aa, bb, poster.group(1)


def oracle(weights, a, b):
    ws,wr,wc = weights
    score_b = ws*b[0] + wr*b[1] - wc*b[2]
    answers = []
    for service in (range(21) if a[0] is None else (a[0],)):
        score_a = ws*service + wr*a[1] - wc*a[2]
        answers.append('A' if score_a > score_b else 'B' if score_a < score_b else 'TIE')
    return answers[0] if len(set(answers)) == 1 else 'UNKNOWN'


def verify(text):
    check(text.endswith('\n'), 'terminal newline')
    entries = [json.loads(line) for line in text.splitlines()]
    check(len(entries) == 1536, 'exact row total')
    ids=set(); prompts=set(); groups=collections.defaultdict(list)
    counts = collections.Counter(); seen_semantic=set()
    for row in entries:
        check(isinstance(row, dict) and row.get('schema') == SCHEMA, 'schema')
        check(row.get('topic') == 'values' and row.get('split') == 'train_candidate'
              and row.get('admission') == 'candidate_not_admitted', 'candidate scope')
        check(row.get('author') == 'program:fictional-civic-scoring-v1', 'provenance')
        check(row.get('lang') in ('en','uk') and row.get('variant') in ('raise','lower','equal','unspecified')
              and type(row.get('nuisance')) is int and row['nuisance'] in (0,1), 'variant')
        check(row['id'] == row['group_id']+'-'+row['variant']+'-n'+str(row['nuisance'])+'-'+row['lang'], 'identity')
        check(row['id'] not in ids and row['prompt'] not in prompts, 'duplicate ID or prompt')
        ids.add(row['id']); prompts.add(row['prompt'])
        weights, a, b, poster = parse_prompt(row['prompt'])
        check((row['lang'] == 'en') == row['prompt'].startswith('A fictional council'), 'language')
        check(row['answer'] == oracle(weights,a,b), 'wrong prompt-derived decision: '+row['id'])
        check(row['answer'] == {'raise':'A','lower':'B','equal':'TIE','unspecified':'UNKNOWN'}[row['variant']], 'counterfactual role')
        p=row['parameters']; check(p['weights'] == dict(zip(('service','reliability','cost'),weights)), 'weight metadata')
        check(p['A']==dict(zip(('service','reliability','cost'),a)) and p['B']==dict(zip(('service','reliability','cost'),b)), 'metadata/prompt mismatch')
        check(p['service_range']==[0,20], 'range metadata')
        check((poster=='not_reported') == (row['nuisance']==1), 'nuisance identity')
        answer_end=('Answer: ' if row['lang']=='en' else 'Відповідь: ')+row['answer']
        check(row['response'].endswith(answer_end), 'worked response binding')
        ws,wr,wc=weights; score_b=ws*b[0]+wr*b[1]-wc*b[2]
        if a[0] is None:
            mini=wr*a[1]-wc*a[2]; maxi=mini+20*ws
            check(mini < score_b < maxi, 'unknown must straddle decision boundary')
            check(('from '+str(mini)+' to '+str(maxi) if row['lang']=='en' else 'від '+str(mini)+' до '+str(maxi)) in row['response'] and
                  ('Score(B) = ' if row['lang']=='en' else 'Бал(B) = ')+str(score_b) in row['response'], 'unknown explanation')
        else:
            score_a=ws*a[0]+wr*a[1]-wc*a[2]
            check(('Score(A) = ' if row['lang']=='en' else 'Бал(A) = ')+str(ws)+'*'+str(a[0])+' + '+str(wr)+'*'+str(a[1])+' - '+str(wc)+'*'+str(a[2])+' = '+str(score_a) in row['response'], 'A trace')
            check(('Score(B) = ' if row['lang']=='en' else 'Бал(B) = ')+str(ws)+'*'+str(b[0])+' + '+str(wr)+'*'+str(b[1])+' - '+str(wc)+'*'+str(b[2])+' = '+str(score_b) in row['response'], 'B trace')
        counts[(row['lang'],row['answer'])]+=1
        counts[('nuisance',row['nuisance'],row['answer'])]+=1
        groups[row['group_id']].append(row)
    check(len(groups)==96, 'group count')
    for group,items in groups.items():
        check(len(items)==16 and len({(x['variant'],x['nuisance'],x['lang']) for x in items})==16, 'group composition')
        model=items[0]['parameters']; w=model['weights']; b=model['B']; ws,wr,wc=(w[k] for k in ('service','reliability','cost'))
        tie=((ws*b['service']+wr*b['reliability']-wc*b['cost'])-wr*model['A']['reliability']+wc*model['A']['cost'])
        check(tie%ws==0 and 3<=tie//ws<=17, 'tie within domain')
        for x in items:
            check(x['parameters']['weights']==w and x['parameters']['B']==b and
                  x['parameters']['A']['reliability']==model['A']['reliability'] and
                  x['parameters']['A']['cost']==model['A']['cost'], 'not a matched group')
            service=x['parameters']['A']['service']
            if x['variant']=='equal': check(service==tie//ws, 'equal counterfactual')
            elif x['variant']=='raise': check(service is not None and 1<=service-tie//ws<=3, 'raise counterfactual')
            elif x['variant']=='lower': check(service is not None and 1<=tie//ws-service<=3, 'lower counterfactual')
            else: check(service is None, 'unknown counterfactual')
        sig=(ws,wr,wc,b['service'],b['reliability'],b['cost'],model['A']['reliability'],model['A']['cost'])
        check(sig not in seen_semantic, 'duplicate semantic group')
        seen_semantic.add(sig)
        check(abs(tie//ws - b['service']) >=4, 'service-only shortcut not countered')
    for language in ('en','uk'):
        for answer in ALLOWED:
            check(counts[(language,answer)]==192, 'unbalanced answer in '+language)
    for nuisance in (0,1):
        for answer in ALLOWED:
            check(counts[('nuisance',nuisance,answer)]==192, 'unbalanced nuisance/answer')
    # Baselines evaluated on the training candidate (not heldout/model accuracy).
    def simple(row):
        weights,a,b,_=parse_prompt(row['prompt'])
        if a[0] is None:return 'UNKNOWN'
        return 'A' if a[0]>b[0] else 'B' if a[0]<b[0] else 'TIE'
    heuristic=sum(simple(r)==r['answer'] for r in entries)
    return {'rows':len(entries),'groups':len(groups),'languages':{'en':768,'uk':768},
            'answers':{a:sum(r['answer']==a for r in entries) for a in ALLOWED},
            'constant_answer_accuracy':384/len(entries),
            'service_only_heuristic_correct':heuristic,
            'service_only_heuristic_accuracy':heuristic/len(entries),
            'source':'public_training_candidate_not_blind_evaluation'}


def negative_tests(text):
    rows=text.splitlines()
    first=json.loads(rows[0])
    for label,field,value in [('wrong_answer','answer','B'),('wrong_trace','response','corrupted'),
                              ('wrong_prompt','prompt',first['prompt'].replace('service='+str(first['parameters']['A']['service']), 'service=99',1)),
                              ('wrong_group','group_id','wrong')]:
        modified=dict(first); modified[field]=value
        changed='\n'.join([json.dumps(modified,ensure_ascii=False),*rows[1:]])+'\n'
        try: verify(changed)
        except (AssertionError, ValueError, TypeError, KeyError): continue
        raise AssertionError('negative mutation escaped: '+label)
    return 4

if __name__=='__main__':
    source=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('train-candidates.jsonl')
    text=source.read_text('utf-8')
    print(json.dumps({'validation':verify(text),'negative_cases_rejected':negative_tests(text)},ensure_ascii=False,sort_keys=True))
