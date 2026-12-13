#!/usr/bin/env python3
"""Derive strict prefix parity labels from exact public Lab_Train PR5 TRAIN data.

This is an alternative supervision TARGET, not independent training questions.
No private/heldout data, model checkpoint or native Lab integration is accessed.
"""
import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path

SOURCE_SHA256 = "b15f38fdefccad56b995e46f77f847c8dd0857b9db67dac9f1f4bf0f5e5dc96d"
SCHEMA = "lab.parity-prefix-target.v1"


def derive(rows):
    if len(rows) != 768:
        raise ValueError("expected exactly 768 bilingual PR5 rows")
    paired = {}
    unique_ids = set()
    for row in rows:
        if row.get("schema") != "lab.parity-counterfactual-candidate.v1":
            raise ValueError("source schema")
        if row.get("split") != "train" or row.get("admission") != "candidate_not_admitted":
            raise ValueError("source is not public train-only candidate")
        bits = row.get("bits")
        if not isinstance(bits, str) or len(bits) not in (9, 12, 15, 18, 23, 28, 33, 38) or any(b not in '01' for b in bits):
            raise ValueError("invalid binary input")
        count = bits.count('1')
        if row.get("count") != count or row.get("parity") != ("odd" if count % 2 else "even"):
            raise ValueError("source math labels mismatch")
        lang = row.get("lang")
        if lang not in ("en", "uk"):
            raise ValueError("language")
        expected = ("odd" if count % 2 else "even") if lang == "en" else ("непарна" if count % 2 else "парна")
        if row.get("answer") != expected:
            raise ValueError("translated label")
        if not isinstance(row.get("id"), str) or row['id'] in unique_ids:
            raise ValueError("duplicate or missing source id")
        unique_ids.add(row['id'])
        group = row.get("group_id")
        if not isinstance(group, str) or not group.startswith('parity-cf-n'):
            raise ValueError("source group")
        view, counter = row.get('view'), row.get('counterfactual')
        if type(view) is not int or type(counter) is not int or view not in (0, 1) or counter not in (0, 1):
            raise ValueError("view/counterfactual index")
        key = (group, view, counter)
        p = paired.setdefault(key, {})
        if lang in p:
            raise ValueError("repeated language")
        p[lang] = row
    if len(paired) != 384:
        raise ValueError("expected exactly 384 mathematical identities")
    out = []
    seen_bits = set()
    by_group = defaultdict(list)
    for (group, view, counter), langs in sorted(paired.items()):
        if set(langs) != {'en', 'uk'}:
            raise ValueError("unpaired bilingual source")
        en, uk = langs['en'], langs['uk']
        if (en['bits'], en['count'], en['parity'], en['flip_index']) != (uk['bits'], uk['count'], uk['parity'], uk['flip_index']):
            raise ValueError("bilingual mathematical mismatch")
        bits = en['bits']
        if bits in seen_bits:
            raise ValueError("bit string linked to multiple sources")
        seen_bits.add(bits)
        state = []
        parity = 0
        for bit in bits:
            parity ^= int(bit)
            state.append(parity)
        if state[-1] != en['count'] % 2:
            raise AssertionError('state trace final parity')
        out.append({
            'schema': SCHEMA,
            'id': f"parity-state-{group}-v{view}-c{counter}",
            'source_group_id': group,
            'source_ids': [en['id'], uk['id']],
            'bits': bits,
            'source_length': len(bits),
            'prefix_parity': state,
            'terminal_parity': en['parity'],
            'target_kind': 'auxiliary_state_labels',
            'split': 'train',
            'admission': 'candidate_not_admitted',
            'provenance': 'Lab_Train PR5 parity-counterfactual',
        })
        by_group[group].append((view, counter, bits, state[-1]))
    if len(out) != 384 or len(by_group) != 96 or any(len(a) != 4 for a in by_group.values()):
        raise ValueError("source group coverage")
    for group, entries in by_group.items():
        m = {(v, c):(bits, odd) for v, c, bits, odd in entries}
        for v in (0,1):
            a, b = m[(v,0)], m[(v,1)]
            if a[1] != 0 or b[1] != 1 or sum(x!=y for x,y in zip(a[0],b[0]))!=1:
                raise ValueError('counterfactual parity/flip')
        for c in (0,1):
            if m[(0,c)][0].count('1') != m[(1,c)][0].count('1'):
                raise ValueError('permutation count')
    return out


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source', required=True)
    p.add_argument('--out', required=True)
    a=p.parse_args()
    blob=Path(a.source).read_bytes()
    if hashlib.sha256(blob).hexdigest() != SOURCE_SHA256:
        raise ValueError('source stored-file SHA256 mismatch')
    rows=[json.loads(x) for x in blob.splitlines()]
    result=derive(rows)
    output=('\n'.join(json.dumps(row,ensure_ascii=False,separators=(',',':')) for row in result)+'\n').encode('utf-8')
    with Path(a.out).open('xb') as f:
        f.write(output)
    print(json.dumps({'schema':SCHEMA,'derived_rows':len(result),'groups':96,'distinct_questions_added':0,
                      'source_sha256':SOURCE_SHA256,'output_sha256':hashlib.sha256(output).hexdigest(),
                      'output_bytes':len(output)},indent=2))

if __name__ == '__main__':
    main()
