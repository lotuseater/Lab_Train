"""Audit #130 braid prompts for repeated signed paths and a local decision rule.

The printed endpoint order in this generator runs from root to leaves. The
constraints themselves are symmetric. This is a key for these templates,
not a canonicalizer for arbitrary systems of XOR constraints.
"""
from collections import defaultdict
from itertools import product
import re


TRAIN, DEV = "train_candidate", "public_dev"
FAMILIES = {"braided-paths": TRAIN, "braided-loops": DEV}
RELATION = {"the same state": 0, "однаковий стан": 0,
            "opposite states": 1, "протилежні стани": 1}
RULE = re.compile(r"(\d+)\. ([A-Z]) (?:and|і) ([A-Z]) (?:have|мають) ([^.]+)\. ")
QUESTION = re.compile(r"(?:Give all possible states of |Перелічіть усі можливі стани )"
                      r"([A-Z]) [^0-9]+ (\d+)\.")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def parse(text):
    labels = text.split(": ", 1)[1].split(".")[0].split(", ")
    anchor = re.search(r"([A-Z]) = ([01])\. ", text)
    question = QUESTION.search(text)
    require(anchor and question, "missing anchor or deletion question")
    root, bit = anchor.groups()
    target, number = question.groups()
    edges = {}
    pos = anchor.end()
    while pos < question.start():
        match = RULE.match(text, pos)
        require(match, "unparsed rule")
        index, src, dst, relation = match.groups()
        require(int(index) == len(edges) + 1 and relation in RELATION and
                (src, dst) not in edges and src != dst, "invalid rule")
        edges[src, dst] = RELATION[relation]
        pos = match.end()
    require(1 <= int(number) <= len(edges), "invalid deletion index")
    require(len(labels) == len(set(labels)) and set(labels) == {x for e in edges for x in e},
            "switch inventory differs")
    return root, int(bit), target, edges, list(edges)[int(number)-1]


def reduce_edges(edges, cut):
    """Each removed edge needs a proof using only retained, uncut edges."""
    nodes = {x for e in edges for x in e}
    triangles = {(u, v): [(u, w), (w, v)] for u, v in edges for w in sorted(nodes)
                 if (u, w) in edges and (w, v) in edges}
    kept = {e: bit for e, bit in edges.items() if e not in triangles}
    require(cut in kept, "cannot remove the queried edge")
    for edge, (a, b) in triangles.items():
        require(a in kept and b in kept and cut not in (a, b), "unsafe triangle proof")
        require(kept[a] ^ kept[b] == edges[edge], "inconsistent triangle parity")
    return kept


def inspect(row):
    """Return a signed path pair, marked cut and a sign-blind FREE prediction."""
    root, start, target, edges, cut = parse(row["problem"])
    # Only predict whether both states become possible, never the actual bit.
    guess = any(src == cut[1] and (mid, target) in edges for src, mid in edges)
    kept = reduce_edges(edges, cut)
    require(len(edges)-len(kept) == (2 if row["family"] == "braided-loops" else 0),
            "unexpected redundant edges")
    children = defaultdict(list)
    for u, v in kept:
        children[u].append(v)
    require(len(children[root]) == 2, "expected two branches")
    visited, paths, marker = {root}, {}, None
    for first in children[root]:
        nodes, signs = [root], []
        u = first
        while True:
            require(u not in visited and len(children[u]) <= 1, "not independent chains")
            visited.add(u)
            signs.append(kept[nodes[-1], u])
            nodes.append(u)
            if not children[u]:
                break
            u = children[u][0]
        queried = u == target
        paths[queried] = tuple(signs)
        if cut[1] in nodes:
            marker = (queried, nodes.index(cut[1]))
    require(len(paths) == 2 and len(visited) == len(kept)+1 and marker,
            "unreachable edge, cut or target")
    bit = start ^ (sum(paths[True]) % 2)
    require(row["answer_exact"] == {"before": [bit], "after": [0, 1] if marker[0] else [bit]},
            "target disagrees with signed paths")
    return (start, paths[True], paths[False]), marker, guess


def audit(rows):
    """Hold out shared path pairs even under another cut or global bit inversion."""
    groups = defaultdict(dict)
    pairs, marked = defaultdict(set), defaultdict(set)
    records = []
    for row in rows:
        if row["family"] not in FAMILIES:
            continue
        side, group = row["split"], row["group_id"]
        require(side == FAMILIES[row["family"]], "unexpected braid split")
        pair, cut, guess = inspect(row)
        key = (row["variant"], row["language"])
        require(key not in groups[group], "duplicate braid view")
        groups[group][key] = side, pair, cut
        pairs[side].add(pair)
        marked[side].add((pair, cut))
        records.append((side, group, pair, cut, guess))
    expected = set(product(("straight-left", "straight-right", "crossed-left", "crossed-right"),
                           ("en", "uk")))
    for views in groups.values():
        require(views.keys() == expected, "incomplete braid group")
        require(len({v[0] for v in views.values()}) == 1 and
                all(views[v, "en"] == views[v, "uk"] for v, _ in expected), "inconsistent braid group")
    require(pairs[TRAIN] and pairs[DEV], "missing braid split")
    shared = pairs[TRAIN] & pairs[DEV]
    exact = marked[TRAIN] & marked[DEV]
    # Inverting every bit preserves all edge signs and only changes the anchor.
    relative = {s: {p[1:] for p in pairs[s]} for s in (TRAIN, DEV)}
    common = relative[TRAIN] & relative[DEV]
    common_cut = {(p[1:], c) for p, c in marked[TRAIN]} & {(p[1:], c) for p, c in marked[DEV]}
    drop = {g for s, g, p, _, _ in records if s == TRAIN and p[1:] in common}
    retained = {p[1:] for s, g, p, _, _ in records if s == TRAIN and g not in drop}
    report = dict(shared_signed_pairs=len(shared), shared_with_cut=len(exact),
                  shared_up_to_inversion=len(common), shared_with_cut_up_to_inversion=len(common_cut),
                  shared_pairs_after=len(retained & relative[DEV]), dropped_train_groups=len(drop),
                  dropped_train_rows=sum(g in drop for _, g, *_ in records))
    for side in (TRAIN, DEV):
        part = [(p, c, h) for s, _, p, c, h in records if s == side]
        report[side] = dict(rows=len(part), signed_pairs=len(pairs[side]),
                            matching_rows=sum((p, c) in exact for p, c, _ in part),
                            matching_rows_up_to_inversion=sum((p[1:], c) in common_cut for p, c, _ in part),
                            two_hop_free_correct=sum(h == c[0] for _, c, h in part),
                            free_rows=sum(c[0] for _, c, _ in part))
    return drop, report
