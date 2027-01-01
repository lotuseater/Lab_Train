"""Generate the independent bilingual causal-order-v1 held panel."""
import argparse
from collections import defaultdict
from itertools import product
import json
from pathlib import Path
import random

SEED = 202701011463
AXES = ("left", "above")
LANG = {
    "en": ("Do these statements force the order shown in the query? Choose yes, no, or unknown.",
           "Can the queried order be deduced? Use yes, no, or unknown."),
    "uk": ("Чи випливає порядок у запиті з наведених умов? Оберіть yes, no або unknown.",
           "Чи можна однозначно встановити заданий порядок? Відповідайте yes, no або unknown."),
}
# Roles are tied to graph structure, not textual positions or emitted labels.
# Object 0 is a predecessor of 1 and lets the reversal remain transitive.
MOTIFS = {
    "serial-gate": ([(1, 2), (2, 3), (3, 5), (2, 4)], (2, 3)),
    "merged-approaches": ([(1, 2), (1, 4), (2, 3), (4, 3), (3, 5)], (3, 5)),
    "forked-tail": ([(1, 2), (2, 3), (2, 4), (3, 5), (4, 5)], (1, 2)),
    "detour-then-gate": ([(1, 2), (2, 4), (4, 3), (3, 5), (0, 2)], (3, 5)),
}


def forward(edges, axis, start):
    adjacent = defaultdict(list)
    for tag,u,v,_ in edges:
        if tag == axis:
            adjacent[u].append(v)
    seen, stack = {start}, [start]
    while stack:
        for v in adjacent[stack.pop()]:
            if v not in seen:
                seen.add(v)
                stack.append(v)
    return seen


def answer(edges, query):
    axis,u,v = query
    if v in forward(edges,axis,u):
        return 0
    return 1 if u in forward(edges,axis,v) else 2


def ranks(n, edges, axis, extra, rng):
    outgoing = defaultdict(list)
    indegree = [0] * n
    arcs = [(u,v) for a,u,v,_ in edges if a == axis]
    if extra and extra[0] == axis:
        arcs.append(extra[1:])
    for u,v in arcs:
        outgoing[u].append(v)
        indegree[v] += 1
    queue = [i for i,d in enumerate(indegree) if not d]
    placement = [None]*n
    for rank in range(n):
        if not queue:
            raise ValueError("inconsistent geometric graph")
        u=queue.pop(rng.randrange(len(queue)))
        placement[u]=round((rank+1+rng.uniform(-.16,.16))/(n+1),9)
        for v in outgoing[u]:
            indegree[v]-=1
            if not indegree[v]:
                queue.append(v)
    return placement


def scene(names, declarations, edges, query, label, seed):
    rng=random.Random(seed)
    a,u,v=query
    result=[]
    for i in range(2):
        extra = (a,v,u) if i else query
        x=ranks(len(names),edges,"left",extra if label==2 else None,rng)
        y=ranks(len(names),edges,"above",extra if label==2 else None,rng)
        points = {key:{"label":key,"x":x[j],"y":y[j],"w":.008,"h":.008} for j,key in enumerate(names)}
        result.append([points[key] for key in declarations])
    return result


def generate(held, metadata):
    occupied=set()
    worlds=product(MOTIFS,LANG,AXES,range(2),range(4))
    with held.open("w",encoding="utf-8") as output, metadata.open("w",encoding="utf-8") as provenance:
        for i,(family,language,axis,orientation,repeat) in enumerate(worlds):
            world_seed=SEED+i
            rng=random.Random(world_seed)
            n=13+repeat
            other=AXES[1-AXES.index(axis)]
            names=[]
            while len(names)<n:
                label=f"K{rng.randrange(1000,10000)}"
                if label not in occupied:
                    occupied.add(label)
                    names.append(label)
            route, bridge=MOTIFS[family]
            main_arcs=[(0,1),*route,(6,7),(7,8),(8,9),(6,9)]
            orthogonal=[(10,11),(11,12)]
            # Extra premises stay within the distractor block on the affected
            # axis and can share nodes across axes without adding same-axis paths.
            main_arcs += [(u,v) for u in range(13,n) for v in range(u+1,n) if rng.randrange(2)]
            orthogonal += [(u,v) for u,v in ((0,4),(2,6),(4,8),(5,9),(3,10)) if rng.randrange(2)]
            orthogonal += [(10,u) for u in range(13,n) if rng.randrange(2)]
            edges=[(axis,u,v,rng.choice(("0.012","0.014","0.016"))) for u,v in main_arcs]
            edges += [(other,u,v,rng.choice(("0.012","0.014","0.016"))) for u,v in orthogonal]
            rng.shuffle(edges)
            cut = next(e for e in edges if e[:3]==(axis,*bridge))
            redundant=next(e for e in edges if e[:3]==(axis,6,9))
            deleted=[e for e in edges if e!=cut]
            flip=(axis,5,0,cut[3])
            flipped=deleted.copy()
            flipped.insert(edges.index(cut),flip)
            sham=[e for e in edges if e!=redundant]
            variants=(edges,deleted,flipped,sham)
            queries=[(axis,1,5),(axis,6,9),(other,10,12),(axis,1,6)]
            for j,swap in enumerate((orientation,orientation^(repeat&1),orientation^(repeat>>1),repeat&1)):
                if swap:
                    a,u,v=queries[j]
                    queries[j]=(a,v,u)
            # Shuffle entity declaration separately from graph traversal and names.
            declarations=names.copy()
            rng.shuffle(declarations)
            id=f"causal-held-v128-{i:03d}"
            meta={"video":id,"family":family,"language":language,"seed":world_seed,"axis":axis,
                  "essential_edge":[cut[0],names[cut[1]],names[cut[2]]],
                  "sham_edge":[redundant[0],names[redundant[1]],names[redundant[2]]],
                  "flip_edge":[flip[0],names[flip[1]],names[flip[2]]]}
            provenance.write(json.dumps(meta,sort_keys=True)+"\n")
            for k,graph in enumerate(variants):
                header=f"Geometry: {' '.join(declarations)} | 1 1 | "+"; ".join(
                    f"{a} {names[u]} {names[v]} {m}" for a,u,v,m in graph)
                for j,(a,u,v) in enumerate(queries):
                    query=a,u,v
                    label=answer(graph,query)
                    row={"video":id,"kind":"causal-order-v1","options":["yes","no","unknown"],"answer":label,
                         "scene":scene(names,declarations,graph,query,label,world_seed*100+4*k+j),
                         "question":f"{header}\nGeometry query: {a} {names[u]} {names[v]}\n{LANG[language][repeat%2]}",
                         "causal_variant":k,"causal_query":j,"question_index":4*k+j,"entity_count":n,"reply":"words"}
                    output.write(json.dumps(row,sort_keys=True,ensure_ascii=False,separators=(",",":"))+"\n")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("held","metadata"):
        cli.add_argument(name,type=Path)
    a=cli.parse_args()
    generate(a.held,a.metadata)
