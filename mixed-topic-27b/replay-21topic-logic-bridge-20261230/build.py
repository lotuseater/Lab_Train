"""Interleave the capped reader curriculum without rewriting a single base row."""
from collections import Counter
from pathlib import Path
from hashlib import sha256
from argparse import ArgumentParser
import gzip
import json
import zlib

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'replay-21topic-logic-quarter-20261230' / 'data'
EXTRA = HERE.parent / 'replay-glue-bridge-1984-20261230' / 'data'
TRAIN = 'train.jsonl.gz'
NEAR = 'replay-21topic-near-compares-v2.jsonl'
PINS = {
    BASE / TRAIN: '984faa7d311352caca3c9cd2182d4439bc423d0d01cb0f86fd142f3c00c6b995',
    BASE / NEAR: '5541f19a68eee79326dd15f7f082ea9de95c1bdc2194998054954a0365f7d404',
    BASE / 'MANIFEST.json': '3f98ddf494dc3f1508af85be9131540984f288ac9c52ff1d37bb1260f8f6056c',
    EXTRA / TRAIN: '01a8ad9eea7535cf1bddcbb469ffcb554038670cb7702a07809e8fa1902062d5',
    EXTRA / 'cap-2pct.jsonl': 'db447beec4992cc7203d17dc0fbdd0d77bba32f45137e75eed08a93f9322cadb',
    EXTRA / NEAR: sha256(b'').hexdigest(),
}
FIELDS = {'id', 'language', 'topic', 'group_id', 'prompt', 'response'}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check(ok, what):
    if not ok:
        raise ValueError(what)


def ids(path):
    return {json.loads(line)['id'] for line in path.read_bytes().splitlines() if line.startswith(b'{')}


def build(out):
    for path, pin in PINS.items():
        check(digest(path) == pin, str(path))
    out.mkdir(parents=True, exist_ok=True)
    omit = ids(EXTRA / 'cap-2pct.jsonl')
    additions = [line for line in gzip.open(EXTRA / TRAIN) if json.loads(line)['id'] not in omit]
    check(len(omit) == 194 and len(additions) == 1790, 'overlay')
    # The prefix of length j in the merged file includes exactly floor(j*m/n)
    # bridge rows. Keep source order and whole group identities on both sides.
    n, m = 96507 + len(additions), len(additions)
    with gzip.open(BASE / TRAIN) as base, (out / TRAIN).open('wb') as raw, gzip.GzipFile(
            filename='', mode='wb', fileobj=raw, mtime=0, compresslevel=6) as packed:
        j = 0
        for i in range(1, n + 1):
            if i * m // n > j:
                packed.write(additions[j])
                j += 1
            else:
                packed.write(next(base))
        check(j == m and base.read(1) == b'', 'base size')
    (out / NEAR).write_bytes((BASE / NEAR).read_bytes())


def verify(out, fixtures):
    for path, pin in PINS.items():
        check(digest(path) == pin, str(path))
    check(digest(out / NEAR) == PINS[BASE / NEAR], 'near')
    fixture_pins = json.loads((BASE / 'MANIFEST.json').read_text())['fixture_sha256']
    excluded = ids(out / NEAR)
    for name, pin in fixture_pins.items():
        check(digest(fixtures / name) == pin, name)
        excluded.update(ids(fixtures / name))
    omit = ids(EXTRA / 'cap-2pct.jsonl')
    with gzip.open(EXTRA / TRAIN) as f:
        all_extra = {json.loads(line)['id']: line for line in f}
    check(omit <= all_extra.keys() and len(all_extra) == 1984, 'overlay IDs')
    wanted = {k: line for k, line in all_extra.items() if k not in omit}
    seen, groups, bridge, topics, languages = set(), set(), Counter(), Counter(), Counter()
    count = 0
    with gzip.open(BASE / TRAIN) as base, gzip.open(out / TRAIN) as pack:
        for i, line in enumerate(pack, 1):
            row = json.loads(line)
            key, group = row['id'], row['group_id']
            check(row.keys() == FIELDS and all(isinstance(s, str) and s.strip() for s in row.values()), key)
            check(key not in seen and key not in omit, 'duplicate or omitted ID')
            seen.add(key)
            if key in wanted:
                check(key not in excluded and group.startswith('gb1984/'), 'excluded addition')
                check(wanted[key] == line, 'changed bridge row')
                bridge[group] += 1
                count += 1
            else:
                check(not group.startswith('gb1984/') and next(base) == line, 'changed base row')
            check(count == i * 1790 // 98297, 'prefix balance')
            if key not in excluded:
                groups.add(group)
                topics[row['topic']] += 1
                languages[row['language']] += 1
        check(base.read(1) == b'' and len(seen) == 98297, 'dropped or extra rows')
    check(wanted.keys() <= seen and count == 1790, 'bridge IDs')
    check(Counter(bridge.values()) == {1: 734, 2: 432, 4: 48}, 'bridge groups')
    check(sum(topics.values()) == 91298 and len(groups) == 75327, 'eligible')
    check(count * 50 <= sum(topics.values()) and len(bridge) * 50 <= len(groups), '2 percent')
    return dict(source='c8cdca1e752938a52e4bce063f2a38d35b47c400',
                inputs={str(k.relative_to(HERE.parent)): v for k, v in PINS.items()},
                fixture_sha256=fixture_pins, file_sha256=digest(out / TRAIN), near_sha256=digest(out / NEAR),
                rows=len(seen), eligible_rows=sum(topics.values()), eligible_groups=len(groups),
                bridge_rows=count, bridge_groups=len(bridge), bridge_group_sizes=Counter(bridge.values()),
                eligible_by_topic=topics, eligible_by_language=languages)


if __name__ == '__main__':
    cli = ArgumentParser()
    cli.add_argument('--fixtures', required=True, type=Path)
    cli.add_argument('--out', type=Path, default=HERE / 'data')
    cli.add_argument('--write', action='store_true')
    args = cli.parse_args()
    if args.write:
        build(args.out)
    result = verify(args.out, args.fixtures)
    manifest = args.out / 'MANIFEST.json'
    text = json.dumps(result, sort_keys=True, indent=2) + '\n'
    if args.write:
        manifest.write_text(text)
    check(manifest.read_text() == text, 'manifest drift')
    print(result['file_sha256'], 'zlib', zlib.ZLIB_RUNTIME_VERSION)
