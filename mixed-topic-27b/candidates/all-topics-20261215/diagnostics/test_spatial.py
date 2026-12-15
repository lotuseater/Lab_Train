"""Offline check of 48 original spatial probes, with no modification of the sealed data."""
from pathlib import Path
from collections import Counter, deque
from hashlib import sha256
from itertools import product, permutations
from math import gcd
import json
import re
import unicodedata
from fractions import Fraction as F
ROOT = Path(__file__).resolve().parent


def grid(s):
    return [list(map(int, row)) for row in s.split('/')]


def silhouette(s, side):
    """Read the skyline left to right for a viewer on the named side."""
    rows = grid(s)
    west_to_east = [max(c) for c in zip(*rows)]
    north_to_south = [max(row) for row in rows]
    return ''.join(map(str, {'S': west_to_east, 'N': west_to_east[::-1], 'W': north_to_south, 'E': north_to_south[::-1]}[side]))


def bounds(r, c):
    r = list(map(int, r))
    c = list(map(int, c))
    totals = []
    for arr in product(*(range(min(i, j) + 1) for i in r for j in c)):
        mat = [arr[i:i + len(c)] for i in range(0, len(arr), len(c))]
        if list(map(max, mat)) == r and list(map(max, zip(*mat))) == c:
            totals.append(sum(arr))
    return (min(totals), max(totals))


def cube(s):
    tile = {(x, y): ch for y, row in enumerate(s.split('/')) for x, ch in enumerate(row) if ch != '.'}

    def neg(u):
        return tuple((-v for v in u))
    q = deque([(next(iter(tile)), (1, 0, 0), (0, 1, 0), (0, 0, 1))])
    norm = {}
    while q:
        (x, y), right, down, n = q.popleft()
        if (x, y) not in tile or tile[x, y] in norm:
            continue
        norm[tile[x, y]] = n
        q.extend([((x + 1, y), neg(n), down, right), ((x - 1, y), n, down, neg(right)), ((x, y + 1), right, neg(n), down), ((x, y - 1), right, n, neg(down))])
    assert len(set(norm.values())) == len(tile) == 6
    return {k: next((j for j, v in norm.items() if v == neg(n))) for k, n in norm.items()}


def folds(w, h, seq, target):
    cells = {(x, y): [(x, y)] for y in range(1, h + 1) for x in range(1, w + 1)}
    for op in seq:
        if op in 'RL':
            assert w % 2 == 0
        else:
            assert h % 2 == 0
        out = {}
        for (x, y), orig in cells.items():
            if op == 'R':
                x = min(x, w + 1 - x)
            if op == 'L':
                x = max(x, w + 1 - x) - w // 2
            if op == 'B':
                y = min(y, h + 1 - y)
            if op == 'T':
                y = max(y, h + 1 - y) - h // 2
            out.setdefault((x, y), []).extend(orig)
        cells = out
        if op in 'RL':
            w //= 2
        else:
            h //= 2
    return sorted(cells[target], key=lambda p: p[::-1])


def rotate(s):
    a = s.split('/')
    return '/'.join((''.join(r) for r in zip(*a[::-1])))


def mask(a, b, turns, op):
    for _ in range(turns):
        b = rotate(b)
    f = {'and': lambda x, y: x and y, 'or': lambda x, y: x or y, 'xor': lambda x, y: x != y, 'sub': lambda x, y: x and (not y)}[op]
    return '/'.join((''.join((str(int(f(x, y))) for x, y in zip(row, col))) for row, col in zip(grid(a), grid(b))))


def layers(letters, edges):
    return [''.join(a) for a in permutations(letters) if all((a.index(x) < a.index(y) for x, y in edges))]


def tilings(s):
    free = {(x, y) for y, row in enumerate(s.split('/')) for x, ch in enumerate(row) if ch == '.'}

    def visit(t):
        if not t:
            return [()]
        x, y = min(t)
        return [((x, y, q[0], q[1]),) + rest for q in [(x + 1, y), (x, y + 1)] if q in t for rest in visit(t - {(x, y), q})]
    return visit(free)


def sym(s):
    a = s
    ret = []
    for i in range(4):
        if a == s:
            ret.append(i * 90)
        if '/'.join((row[::-1] for row in a.split('/'))) == s:
            ret.append(['V', 'D', 'H', 'A'][i])
        a = rotate(a)
    return ret


def boundary(s):
    mat = s.split('/')
    w, h = (len(mat[0]), len(mat))
    tile = {(x, y) for y, row in enumerate(mat) for x, ch in enumerate(row) if ch == '#'}

    def nbr(x, y):
        return [(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)]
    outer = set()
    q = [(-1, -1)]
    while q:
        p = q.pop()
        if p in outer or p in tile or (not (-1 <= p[0] <= w and -1 <= p[1] <= h)):
            continue
        outer.add(p)
        q.extend(nbr(*p))
    return (sum((n in outer for p in tile for n in nbr(*p))), sum((n not in tile | outer for p in tile for n in nbr(*p))))


def view(s):
    """Sight rays rise one unit per column toward the left."""
    return [i + 1 for i, h in enumerate(map(int, s)) if h > 0 and all((h + i > int(s[j]) + j for j in range(i)))]


def faces(s):
    vol = {(x, y, z) for y, r in enumerate(grid(s)) for x, h in enumerate(r) for z in range(h)}
    f = Counter()
    for p in vol:
        x, y, z = p
        for dx, dy, dz in [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]:
            if (x + dx, y + dy, z + dz) not in vol:
                f['base' if dz == -1 else 'top' if dz == 1 else 'side'] += 1
    return f


def line(w, h):
    ts = sorted({F(i, w) for i in range(w + 1)} | {F(i, h) for i in range(h + 1)})
    seq = [(int((x + y) * w / 2), int((x + y) * h / 2)) for x, y in zip(ts, ts[1:])]
    assert len(seq) == w + h - gcd(w, h)
    return seq


def targets():
    for s, d in [('2031/1320/4102', 'N'), ('302/041/213/120', 'E'), ('0042/1320/2113', 'W'), ('3024/0502/2311', 'S')]:
        yield ('elevation', (s, d), silhouette(s, d))
    for r, c in [('32', '213'), ('13', '332'), ('212', '22'), ('23', '313')]:
        yield ('projection-bounds', (r, c), bounds(r, c))
    for s in ['.A../BCDE/.F..', '..К./ЛМНО/.П..', '..R./STUV/..W.', '.Д./.Е./ЖЗИ/.К.']:
        yield ('cube-net', s, cube(s))
    for args in [(8, 6, 'RB', (2, 1)), (6, 8, 'TL', (1, 3)), (8, 4, 'RR', (1, 2)), (4, 8, 'BT', (4, 2))]:
        yield ('paper-fold', args, folds(*args))
    for args in [('110/010/001', '011/100/110', 1, 'and'), ('001/110/010', '100/101/010', 2, 'or'), ('101/011/100', '110/010/100', 3, 'xor'), ('1100/0101/1011/0001', '1001/1010/0100/1110', 1, 'sub')]:
        yield ('overlay', args, mask(*args))
    for s, es in [('ABCD', ['CA', 'AD', 'DB']), ('ЛМНС', ['МЛ', 'МС', 'ЛН', 'СН']), ('PQRST', ['PT', 'QT', 'TR', 'RS']), ('ВГДЕ', ['ЕВ', 'ГД', 'ВГ', 'ДЕ'])]:
        yield ('layer-order', (s, es), layers(s, es))
    for s in ['.../...', '.../.#./...', '#.../..../...#', '#.../..../..#.']:
        yield ('domino-cover', s, tilings(s))
    for s in ['1001/0110/0000/1001', '1000/1110/0111/0001', '010/111/010', '110/100/001']:
        yield ('stencil-symmetry', s, sym(s))
    for s in ['####/#..#/####', '#####/#.#.#/#####', '###./#.#./####/.###', '####/#..#/##.#/.###']:
        yield ('tile-boundary', s, boundary(s))
    for s in ['53241', '61721', '33654', '76259']:
        yield ('oblique-view', s, view(s))
    for s in ['210/131', '22/12', '201/121/010', '320/121']:
        yield ('block-surface', s, faces(s))
    for w, h in [(9, 6), (8, 5), (10, 4), (12, 9)]:
        yield ('grid-diagonal', (w, h), line(w, h))


def independent_checks(specs):
    for i, (family, args, res) in enumerate(specs, 1):
        if family == 'elevation':
            assert res == ['2334', '2343', '433', '3524'][i - 1]
        if family == 'projection-bounds':
            assert res == [(6, 11), (9, 11), (5, 10), (9, 12)][i - 5]
            assert res[1] == sum((min(int(r), int(c)) for r in args[0] for c in args[1]))
        if family == 'cube-net':
            for x, y in ['AF CE BD', 'КП НЛ ОМ', 'RW US VT', 'ДЗ ЕК ЖИ'][i - 9].split():
                assert res[x] == y and res[y] == x
        if family == 'paper-fold':
            cols, rows = [([2, 7], [1, 6]), ([3, 4], [2, 7]), ([1, 4, 5, 8], [2]), ([4], [1, 4, 5, 8])][i - 13]
            assert set(res) == set(product(cols, rows))
        if family == 'overlay':
            assert res == ['110/000/001', '011/111/011', '101/101/001', '0100/0001/0001/0000'][i - 17]
        if family == 'layer-order':
            assert set(res) == [{'CADB'}, {'МЛСН', 'МСЛН'}, {'PQTRS', 'QPTRS'}, set()][i - 21]
        if family == 'domino-cover':
            v = [sum((y != h for x, y, w, h in t)) for t in res]
            assert sorted(v) == [[1, 1, 3], [2, 2], [2, 2, 2, 4, 4], []][i - 25]
        if family == 'stencil-symmetry':
            assert set(res) == [{0, 'V'}, {0, 180}, {0, 90, 180, 270, 'V', 'D', 'A', 'H'}, {0, 'D'}][i - 29]
        if family == 'tile-boundary':
            assert res == [(14, 6), (16, 8), (16, 4), (16, 8)][i - 33]
        if family == 'oblique-view':
            assert res == [[1, 4], [1, 3], [1, 2, 3], [1, 4, 5]][i - 37]
            if i == 40:
                assert view('77259') == [1, 2, 5]
        if family == 'block-surface':
            mat = grid(args)
            rim = sum(mat[0] + mat[-1]) + sum((row[0] + row[-1] for row in mat))
            diff = sum((abs(b - a) for r in mat + list(zip(*mat)) for a, b in zip(r, r[1:])))
            assert res['side'] == rim + diff
            assert (rim, diff, res['top']) == [(12, 10, 5), (14, 2, 4), (9, 13, 6), (14, 8, 5)][i - 41]
        if i == 45:
            assert len(res) == 12
        if i == 46:
            assert [x + 1 for x, y in res if y == 2] == [4, 5]
        if i == 47:
            assert res[5:7] == [(4, 1), (5, 2)]
        if i == 48:
            assert sum(((x + y) % 2 == 0 for x, y in res)) == 9


def check():
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    records = [json.loads(line) for line in (ROOT / 'spatial.jsonl').read_text().splitlines()]
    assert sha256((ROOT / 'spatial.jsonl').read_bytes()).hexdigest() == 'd562a9b8193e69f5ca1bb83c330b69902e7de05c78fe70ad4e59a78d04a1e40b'
    specs = list(targets())
    independent_checks(specs)
    assert len(records) == len(specs) == 48
    assert Counter((r['language'] for r in records)) == {'uk': 24, 'en': 24}
    assert len(set((r['family'] for r in records))) == 12
    assert set(Counter(((r['family'], r['language']) for r in records)).values()) == {2}

    def norm(s):
        return ' '.join(unicodedata.normalize('NFKC', s).casefold().split())
    qs = set()
    for i, (r, (family, args, res)) in enumerate(zip(records, specs), 1):
        assert list(r) == ['id', 'topic', 'family', 'language', 'prompt', 'response', 'rubric']
        assert r['id'] == f'sp-{i:03d}' and r['topic'] == 'spatial' and (r['family'] == family)
        assert r['language'] == ('en' if i % 2 else 'uk')
        for k in ['prompt', 'response', 'rubric']:
            assert r[k] and r[k].strip() == r[k] and ('\ufffd' not in r[k])
            assert bool(re.search('[А-Яа-яіІїЇєЄ]', r[k])) == (r['language'] == 'uk')
        if family in ['cube-net', 'domino-cover', 'stencil-symmetry', 'tile-boundary', 'block-surface']:
            assert args in r['prompt']
        if family in ['elevation', 'overlay']:
            assert args[0] in r['prompt'] and res in r['response']
        if family == 'overlay':
            assert args[1] in r['prompt']
        if family == 'oblique-view':
            assert ', '.join(args) in r['prompt']
        assert norm(r['prompt']) not in qs
        qs.add(norm(r['prompt']))
    print('PASS 48 spatial calculations in 12 families')
if __name__ == '__main__':
    check()
