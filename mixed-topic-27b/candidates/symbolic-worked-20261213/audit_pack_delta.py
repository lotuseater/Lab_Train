#!/usr/bin/env python3
"""Read-only worked-target packing comparison; not an admission or tokenizer verifier."""
import argparse
import hashlib
import itertools
import json
from collections import Counter, defaultdict
from pathlib import Path

OLD_SELECTED = 'f1c3fe528b318957499b55764a0b74897fc9c38a127311763e8dc3b8b7710d0f'
OLD_MANIFEST = 'ff40e76dbbf81ae6dcf5e638864ed877de069232'
AUTHOR = 'program:independent-symbolic-verifier-v1'
FILES = {'worked-logic-matrix.jsonl': 'c61b913b5762a0f32af23ada6d2965fab5ca4e1c',
         'worked-probability-spatial.jsonl': 'c2aef0a4136631f758bfbe77e16da58bad10e6d1'}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def blob(raw):
    return hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest()


def read_candidates(folder):
    out = {}
    for name, pin in FILES.items():
        raw = (folder / name).read_bytes()
        require(blob(raw) == pin, 'candidate blob mismatch: ' + name)
        for line in raw.splitlines():
            c = json.loads(line)
            key = (c['source'], c['source_id'])
            require(key not in out and c['author'] == AUTHOR and c['split'] == 'train', 'candidate identity')
            out[key] = c
    require(len(out) == 816, 'candidate census mismatch')
    return out


def selected_delta(before, after, candidates, before_sha, after_sha):
    """Stream paired selected JSONL; bind IDs and every allowed replacement."""
    h0, h1 = hashlib.sha256(), hashlib.sha256()
    ids, found, changed = set(), set(), {}
    with before.open('rb') as f0, after.open('rb') as f1:
        for l0, l1 in itertools.zip_longest(f0, f1):
            require(l0 is not None and l1 is not None, 'selected row count changed')
            h0.update(l0); h1.update(l1)
            a, b = json.loads(l0), json.loads(l1)
            ident = a['id']
            require(isinstance(ident, str) and ident not in ids and b['id'] == ident, 'selected ID/order changed')
            ids.add(ident)
            k = (a.get('source'), a.get('source_id'))
            c = candidates.get(k)
            if c is None:
                require(l0 == l1, 'unrelated selected row changed: ' + ident)
                continue
            require(k not in found and a['author'] == 'program' and a['prompt'] == c['prompt']
                    and a['topic'] == c['topic'], 'selected source mismatch: ' + ident)
            require(a['response'] in (c['original_answer'], c['original_trace']), 'original response mismatch: ' + ident)
            require('worked_target_provenance' not in a, 'already overlaid: ' + ident)
            expected = dict(a, author=AUTHOR, response=c['worked_response'], worked_target_provenance={
                'schema': c['schema'], 'source_blob': c['source_blob'], 'source_id': c['source_id'],
                'parameter_key': c['parameter_key'], 'original_author': a['author'],
                'original_target_encoding': 'old_trace' if a['response'] == c['original_trace'] else 'old_bare_answer',
                'original_response': a['response']})
            require(b == expected, 'replacement identity/target mismatch: ' + ident)
            found.add(k); changed[ident] = (c['family'], c['lang'])
    require(h0.hexdigest() == before_sha and h1.hexdigest() == after_sha, 'selected stream digest mismatch')
    require(found == set(candidates), 'missing candidate source IDs')
    return ids, changed


def check_manifests(a, b, n, k):
    for field in ('format', 'seq_len', 'seed', 'pad_id', 'template'):
        require(a[field] == b[field], 'packing field changed: ' + field)
    for field in ('sha256', 'config_sha256', 'vocab_size'):
        require(a['tokenizer'][field] == b['tokenizer'][field], 'tokenizer changed: ' + field)
    require(a['config']['template'] == b['config']['template'], 'template config changed')
    old = a['authors']['counts']; expected = dict(old)
    require(old.get('program', 0) >= k and AUTHOR not in old, 'unexpected original author counts')
    expected['program'] -= k
    if not expected['program']:
        del expected['program']
    expected[AUTHOR] = k
    for m, counts in ((a, old), (b, expected)):
        s = m['splits']['train']
        require(set(m['splits']) == {'train'} and m['config']['splits'] == ['train'], 'non-train pack')
        require(m['authors']['counts'] == counts and s['authors'] == counts and sum(counts.values()) == n,
                'author census differs')
        require(s['records_read'] == s['records_packed'] == n and s['dropped_empty'] == s['dropped_too_long'] == 0
                and s['boundary_tokens'] == 0, 'record census or boundary differs')
    for field in ('allowed', 'field', 'default'):
        if field != 'allowed':
            require(a['authors'][field] == b['authors'][field], 'author config changed: ' + field)
    allowed = a['authors']['allowed']; new_allowed = b['authors']['allowed']
    require(AUTHOR not in allowed and len(set(allowed)) == len(allowed) and
            len(set(new_allowed)) == len(new_allowed) == len(allowed) + 1 and set(new_allowed) == set(allowed) | {AUTHOR},
            'author allowlist not exact one-author extension')
    for m in (a, b):
        require(m['config']['authors']['allowed'] == m['authors']['allowed'], 'effective author config differs')


def records(folder, m):
    """Read actual token/mask rows, verify index accounting, retain only hashes and counts."""
    s, width = m['splits']['train'], m['seq_len']
    out = {}; total = targets = seq = 0
    with (folder/'train/records.jsonl').open('rb') as index, (folder/'train/tokens.u32.bin').open('rb') as tokens, (folder/'train/targets.u8.bin').open('rb') as masks:
        for line in index:
            j = json.loads(line); t = tokens.read(4*width); mask = masks.read(width)
            require(j['seq'] == seq and len(t) == 4*width and len(mask) == width and set(mask) <= {0, 1}, 'malformed packed sequence')
            end = used = row_targets = 0
            for r in j['records']:
                ident, start, length, n = (r[k] for k in ('id', 'start', 'len', 'targets'))
                require(isinstance(ident, str) and ident not in out and all(type(v) is int for v in (start, length, n))
                        and end <= start < start+length <= width and 0 < n <= length, 'malformed record index')
                raw, bits = t[4*start:4*(start+length)], mask[start:start+length]
                require(sum(bits) == n, 'target count mismatch: ' + ident)
                first, last = bits.index(1), bits.rindex(1)
                require(first > 0 and last-first+1 == n, 'noncontiguous or first-token target: ' + ident)
                # Prefix/suffix bind the unchanged context; this is not independent tokenization of the new response.
                out[ident] = (length, n, hashlib.sha256(raw+bits).digest(),
                              hashlib.sha256(raw[:4*first]).digest(), hashlib.sha256(raw[4*(last+1):]).digest(),
                              hashlib.sha256(raw[4*first:4*(last+1)]).digest())
                end = start+length; used += length; row_targets += n
            require(sum(mask) == row_targets, 'target outside indexed records')
            total += used; targets += row_targets; seq += 1
        require(not tokens.read(1) and not masks.read(1), 'extra packed bytes')
    require(seq == s['sequences'] and len(out) == s['records_packed'] and total == s['tokens'] and targets == s['target_tokens'], 'pack index totals differ')
    return out


def compare(ids, changed, a, b, old_target_pin=None):
    require(set(a) == set(b) == ids, 'packed record ID set differs')
    counts = defaultdict(Counter)
    for ident in ids:
        x, y = a[ident], b[ident]
        if ident not in changed:
            require(x == y, 'unrelated packed record changed: ' + ident)
            continue
        require(x[3:5] == y[3:5] and x[5] != y[5], 'replacement context unchanged or target-change check failed: ' + ident)
        for key in ('all', changed[ident][0], changed[ident][0]+'/'+changed[ident][1]):
            counts[key].update({'records': 1, 'old_tokens': x[0], 'new_tokens': y[0], 'old_targets': x[1], 'new_targets': y[1]})
    require(old_target_pin is None or counts['all']['old_targets'] == old_target_pin, 'original candidate target census differs')
    return dict(sorted(counts.items()))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('before-selected', 'after-selected', 'before-pack', 'after-pack'):
        p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--after-selected-sha256', required=True)
    args = p.parse_args()
    require(len(args.after_selected_sha256) == 64 and all(c in '0123456789abcdef' for c in args.after_selected_sha256), 'expected after-selected SHA256')
    raw = (args.before_pack/'manifest.json').read_bytes()
    require(blob(raw) == OLD_MANIFEST, 'original ft-format manifest mismatch')
    newraw = (args.after_pack/'manifest.json').read_bytes()
    a, b = json.loads(raw), json.loads(newraw)
    ids, changed = selected_delta(args.before_selected, args.after_selected, read_candidates(Path(__file__).resolve().parent), OLD_SELECTED, args.after_selected_sha256)
    require(len(ids) == 102021 and len(changed) == 816, 'historical selected census differs')
    check_manifests(a, b, len(ids), len(changed))
    result = compare(ids, changed, records(args.before_pack, a), records(args.after_pack, b), 6425)
    print(json.dumps({'schema': 'lab.worked-target-packed-delta.v1', 'comparison_passed': True, 'admission': False,
                      'old_manifest_sha256': hashlib.sha256(raw).hexdigest(), 'new_manifest_sha256': hashlib.sha256(newraw).hexdigest(),
                      'old_selected_sha256': OLD_SELECTED, 'new_selected_sha256': args.after_selected_sha256,
                      'unchanged_records': len(ids)-len(changed), 'changed': result,
                      'old_train': {k:a['splits']['train'][k] for k in ('sequences','tokens','target_tokens')},
                      'new_train': {k:b['splits']['train'][k] for k in ('sequences','tokens','target_tokens')},
                      'limits': 'Compared actual token/mask bytes by record; no tokenizer rerender, segment isolation, pack SHA256SUMS verification, schedule exposure, or admission.'}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
