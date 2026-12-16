#!/usr/bin/env python3
"""Convert verified public fact-candidate JSONL to the legacy fact-data TSV contract.
No model, tokenizer, training, or private evaluation is involved.
"""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def convert(source, out, reference):
    source, out, reference = map(Path, (source, out, reference))
    require(not out.exists(), 'destination exists')
    ref = json.loads(reference.read_text(encoding='utf-8'))
    require(ref['schema'] == 'lab.train.ffn-continual-second-mix.reference.v1', 'wrong reference schema')
    # Bind all three inputs to one immutable reference seed, never to a self-reported manifest alone.
    names = ('facts.jsonl', 'train.jsonl', 'template-heldout.jsonl')
    raw = {n: (source / n).read_bytes() for n in names}
    matches = [s for s in ref['seeds'] if {f['path']: (f['sha256'], f['bytes']) for f in s['files']}
               == {n: (sha(raw[n]), len(raw[n])) for n in names}]
    require(len(matches) == 1, 'input bytes do not match exactly one pinned seed')
    seed = matches[0]['seed']
    rows = {n: [json.loads(line) for line in raw[n].splitlines()] for n in names}
    attrs = list(dict.fromkeys(r['attribute'] for r in rows[names[0]]))
    people = list(dict.fromkeys(r['entity'] for r in rows[names[0]]))
    require(len(people) == 600 and len(attrs) == 6, 'invalid dimensions')
    person = {p: i for i, p in enumerate(people)}
    facts = {r['fact_id']: r for r in rows[names[0]]}
    require(len(facts) == len(rows[names[0]]) == 3600, 'duplicate or missing fact')
    require(len({(r['entity'], r['attribute']) for r in facts.values()}) == 3600, 'duplicate entity/attribute')
    for r in facts.values():
        require(r['seed'] == seed and r['batch'] == person[r['entity']] // 200, 'fact phase mismatch')
    pools = {a: {r['answer'] for r in facts.values() if r['attribute'] == a} for a in attrs}
    require(all(len(v) == 10 for v in pools.values()), 'wrong value pool')

    def esc(x):
        return str(x).replace('\\', '\\\\').replace('\t', '\\t').replace('\n', '\\n')

    def tsv(header, data):
        return ('\t'.join(header) + '\n' + ''.join('\t'.join(map(esc, r)) + '\n' for r in data)).encode()

    train, questions, seen, prompts = [], [], set(), set()
    for n, count, split in ((names[1], 8, 'train'), (names[2], 3, 'template_heldout')):
        for r in rows[n]:
            f = facts[r['fact_id']]
            require(all(r[k] == f[k] for k in ('seed', 'batch', 'entity', 'attribute')), 'row identity mismatch')
            require(r['target'] == ' ' + f['answer'] and r['split'] == split, 'target or split mismatch')
            i = r['template_id']
            key = (n, r['fact_id'], i)
            require(type(i) is int and 0 <= i < count and key not in seen, 'template identity mismatch')
            seen.add(key)
            require(r['prompt'] not in prompts and r['prompt'] == r['prompt'].rstrip(), 'duplicate or trailing prompt')
            prompts.add(r['prompt'])
            prefix = (r['batch'], person[r['entity']], r['attribute'], i + 1)
            if split == 'train':
                require(r['full_text'] == r['prompt'] + r['target'] + '.', 'training text mismatch')
                train.append(prefix + (r['full_text'],))
            else:
                vals = r['candidate_values']
                require(len(vals) == 10 and set(vals) == pools[r['attribute']], 'candidate set mismatch')
                # Position permutation uses only fact identity, not its target or template.
                vals = sorted(vals, key=lambda v: sha((r['fact_id'] + '|candidate|' + v).encode()))
                questions.append(prefix + (r['prompt'], vals.index(f['answer']), *vals))
        require(len(rows[n]) == len(facts) * count, 'wrong split size')
    require(len(seen) == 39600, 'wrong template coverage')
    manifest = dict(format_version=1, generator='convert.py', seed=seed, people=600, batches=3,
                    people_per_batch=200, candidates=10, train_templates_per_attr=8,
                    heldout_templates_per_attr=3, train_sentences=len(train), questions=len(questions),
                    attrs=[dict(id=a, pool=10) for a in attrs], status='public_candidate_not_admitted',
                    source_reference_sha256=sha(reference.read_bytes()), source_sha256={n: sha(raw[n]) for n in names})
    files = {
        'people.tsv': tsv(('person', 'batch', 'name'), ((i, i // 200, p) for i, p in enumerate(people))),
        'facts.tsv': tsv(('person', 'batch', 'attr', 'value'), ((person[r['entity']], r['batch'], r['attribute'], r['answer']) for r in facts.values())),
        'train.tsv': tsv(('batch', 'person', 'attr', 'template', 'text'), train),
        'questions.tsv': tsv(('batch', 'person', 'attr', 'template', 'prompt', 'correct', *(f'c{i}' for i in range(10))), questions),
        'manifest.json': (json.dumps(manifest, indent=2, sort_keys=True) + '\n').encode(),
    }
    files['SHA256SUMS'] = ''.join(f'{sha(data)}  {n}\n' for n, data in sorted(files.items())).encode()
    out.mkdir(parents=True, exist_ok=False)
    for n, data in files.items():
        with (out / n).open('xb') as f:
            f.write(data)
    positions = Counter(r[5] for r in questions)
    return dict(seed=seed, rows=[len(train), len(questions)], sums_sha256=sha(files['SHA256SUMS']),
                selection=sum(r[3] == 1 + (r[1] + attrs.index(r[2])) % 3 for r in questions),
                correct_position_counts=dict(sorted(positions.items())))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--reference', type=Path, default=Path(__file__).with_name('REFERENCE.json'))
    args = p.parse_args()
    print(json.dumps(convert(args.source, args.out, args.reference), sort_keys=True))


if __name__ == '__main__':
    main()
