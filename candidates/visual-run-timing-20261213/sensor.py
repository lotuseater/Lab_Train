"""Train from the pixel candidate. Exercise the sensors on a separate synthetic renderer."""
import argparse
from collections import Counter
from math import gcd
import json
import platform
import resource
import time

import numpy as np

import pixels as p

CASES = ("large", "tiny", "diagonal_cut", "tiny_cut", "stripe")
SEEDS = (77191, 77213, 77239)
FOLLOWUP = (88079, 88117, 88169)
PER_CASE = 48


def crop(frame):
    mask = np.ptp(frame, axis=2) > 80
    y, x = np.nonzero(mask)
    if not len(x):
        return None
    return mask[y.min():y.max()+1, x.min():x.max()+1]


def key(mask):
    """Translation, quarter-turn and reflection invariant overlap key."""
    return min((m.shape, m.tobytes()) for f in [mask, mask.T]
               for m in (np.rot90(f, k) for k in range(4)))


def sample(mask):
    h, w = mask.shape
    u = (np.arange(8)+.5)/8
    return np.r_[1., mask[np.ix_((h*u).astype(int), (w*u).astype(int))].ravel()]


def inertia(mask):
    y, x = np.nonzero(mask)
    return (x.var()+y.var()) / len(x)


def missing(mask):
    """Count absent lattice points inside the convex hull, including its boundary."""
    # Row endpoints suffice for the hull. Pop collinear interior points.
    pts = []
    for y, row in enumerate(mask):
        xs = np.flatnonzero(row)
        if len(xs):
            pts.append((y, int(xs[0])))
            if len(xs) > 1:
                pts.append((y, int(xs[-1])))

    def chain(seq):
        stack = []
        for x, y in seq:
            while len(stack) >= 2:
                (a, b), (c, d) = stack[-2:]
                if (c-a)*(y-b) > (d-b)*(x-a):
                    break
                stack.pop()
            stack.append((x, y))
        return stack[:-1]

    hull = chain(pts) + chain(reversed(pts))
    total = sum(a*d-b*c + gcd(c-a, d-b)
                for (a, b), (c, d) in zip(hull, hull[1:]+hull[:1]))
    return total//2 + 1 - int(mask.sum())


def features(mask):
    return np.array([1., 100*(inertia(mask)-.16), missing(mask)/np.sqrt(mask.sum())])


def fit(rows, transform):
    x, y = [], []
    for row in rows:
        for i, frame in enumerate(p.bank(row)[1:], 1):
            x.append(transform(crop(frame)))
            y.append(1. if row["disk_index"] == i else -1.)
    x = np.stack(x)
    return np.linalg.solve(x.T @ x + np.eye(x.shape[1]), x.T @ y)


def predict(frame, method, weights):
    mask = crop(frame)
    if mask is None:
        return False
    if method == "hull":
        return missing(mask) == 0
    transform = {"grid": sample, "compact": features}[method]
    return bool(transform(mask) @ weights > 0)


def fresh(seed, i, case):
    # Direct inequalities, no area matching, different angle, crop and temporal support.
    r = np.random.default_rng([seed, i])
    radius = r.uniform(2.0, 3.3) if case.startswith("tiny") else r.uniform(4.1, 6.5)
    x, y = (p.X-r.uniform(8, 15))/radius, (p.Y-r.uniform(8, 15))/radius
    a = r.uniform(0, np.pi/2)
    u, v = abs(x*np.cos(a)+y*np.sin(a)), abs(x*np.sin(a)-y*np.cos(a))
    if case.endswith("cut"):
        visible = x+y < .50
    elif case == "stripe":
        visible = abs(x-.24) > .16
    else:
        visible = x < 100
    disk = visible & (x*x+y*y <= 1)
    plus = visible & (np.maximum(u, v) <= 1) & (np.minimum(u, v) <= r.uniform(.42, .62))
    bg = r.integers(15, 145, size=(*disk.shape, 1), dtype=np.uint8)
    images = np.repeat(bg, 3, axis=2)[None].repeat(3, 0)
    images[1, disk] = images[2, plus] = [30, 205, 80]
    # Different order (ABBA), two possible disk assignments. Direct arithmetic targets.
    s = int(r.integers(1, 3))
    t = int(r.integers(4, 6))
    orders = []
    for first, second in [(1, 2), (2, 1)]:
        order = [first]*s+[0]*2+[second]*t+[0]*4+[second]*s+[0]+[first]*t
        gold = (s, t+s+7, t) if first == 1 else (t, 4, s)
        orders.append((np.array(order), gold))
    return images, orders


def band_score(mask):
    # Missing full columns separate visible pieces. This assumes a vertical occluder.
    bounds = np.flatnonzero(np.diff(np.r_[False, mask.any(axis=0), False]))
    defects = sum(missing(mask[:, i:j]) for i, j in bounds.reshape(-1, 2))
    return defects, round(inertia(mask), 12)


def rank_score(mask, method, weights):
    if mask is None:
        return None
    if method == "rank_grid":
        return round(-float(sample(mask) @ weights), 12)
    if method == "rank_inertia":
        return round(inertia(mask), 12)
    if method == "rank_hull":
        return missing(mask), round(inertia(mask), 12)
    return band_score(mask)


def evaluate(images, orders, method, weights):
    if method == "relative" or method.startswith("rank_"):
        # One foreground exemplar of each kind, in arbitrary order. Abstain on ties.
        scores = [rank_score(m, method, weights) for m in map(crop, images)]
        valid = [s for s in scores if s is not None]
        best = min(valid)
        labels = np.array([s == best and valid.count(best) == 1 for s in scores])
    else:
        labels = np.array([predict(image, method, weights) for image in images])
    guesses = [p.timing(labels[order]) for order, _ in orders]
    return (all(g == gold for g, (_, gold) in zip(guesses, orders)),
            any(g is None for g in guesses), bool(labels[1]), bool(labels[2]))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--followup", action="store_true")
    followup = parser.parse_args().followup
    seeds = FOLLOWUP if followup else SEEDS
    start = time.perf_counter()
    rows = p.load()
    seen = {key(crop(image)) for row in rows for image in p.bank(row)[1:]}
    report = dict(train_keys=len(seen), python=platform.python_version(), numpy=np.__version__,
                  input_sha256=p.digest(p.DATA.read_bytes()), cases={}, fit_ms={}, train={})
    models = {"hull": None}
    for name, transform in [("grid", sample), ("compact", features)]:
        tic = time.perf_counter()
        models[name] = fit(rows, transform)
        report["fit_ms"][name] = round(1000*(time.perf_counter()-tic), 3)
    if followup:
        models["relative"] = None
        models.update(rank_grid=models["grid"], rank_inertia=None, rank_hull=None)
    for method, w in models.items():
        report["train"][method] = sum(evaluate(p.bank(row),
            [(np.array(c["order"]), tuple(c["target"])) for c in row["clips"]],
            method, w)[0] for row in rows)
    elapsed = Counter()
    for case in CASES:
        by_seed = {}
        for seed in seeds:
            counts = Counter()
            for i in range(PER_CASE):
                images, orders = fresh(seed, i, case)
                overlap = any(key(crop(f)) in seen for f in images[1:])
                counts["train_overlap"] += overlap
                counts["identical"] += np.array_equal(images[1], images[2])
                ok = {}
                for method, w in models.items():
                    tic = time.perf_counter()
                    good, invalid, tp, fp = evaluate(images, orders, method, w)
                    elapsed[method] += time.perf_counter()-tic
                    ok[method] = good
                    counts[method] += good
                    counts[method+"_novel"] += good and not overlap
                    counts[method+"_invalid"] += invalid
                    counts[method+"_miss"] += not tp
                    counts[method+"_fp"] += fp
                for alt in models.keys() - {"grid"}:
                    counts[alt+"_gain"] += ok[alt] and not ok["grid"]
                    counts[alt+"_loss"] += ok["grid"] and not ok[alt]
                if followup:
                    for ref in ["rank_grid", "rank_inertia", "rank_hull"]:
                        counts[ref+"_to_relative"] += ok["relative"] and not ok[ref]
                        counts[ref+"_over_relative"] += ok[ref] and not ok["relative"]
            by_seed[seed] = counts
        report["cases"][case] = by_seed
    report["ms_per_pair"] = {k: round(1000*v/(len(CASES)*len(seeds)*PER_CASE), 4)
                             for k, v in elapsed.items()}
    report["seconds"] = round(time.perf_counter()-start, 4)
    report["peak_rss_linux_kib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
