"""Audit independent graph closure, geometric witnesses, and split identity."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re

BASE_SHA = {
    "pilot_train": "9aa2bd6e78455e55890abb571769fb48a8a004f59a839cd14af5420021475c13",
    "pilot_held": "ff919497fda89364c30a96bb460fb78bfb251be41d9de6041a274ed8eef397ec",
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def parse(row):
    header, query, instruction = row["question"].splitlines()
    prefix, frame, edge_text = header.split(" | ")
    keyword, *nodes = prefix.split()
    first, word, axis, u, v = query.split()
    require(keyword == "Geometry:" and frame == "1 1" and (first,word) == ("Geometry","query:"),
            "native header mismatch")
    require(len(nodes)==len(set(nodes))==row["entity_count"] and u in nodes and v in nodes and u!=v,
            "bad declaration/query")
    edges = {}
    for token in edge_text.split("; "):
        a,s,t,m = token.split()
        key = a,s,t
        require(a in ("left","above") and s in nodes and t in nodes and s!=t and key not in edges,
                "invalid or duplicate edge")
        require(0 < float(m) < 1,"margin out of range")
        edges[key]=float(m)
    return nodes, edges, (axis,u,v), instruction


def closure(nodes, edges, query):
    # Floyd–Warshall min-plus closure is independent of the generator DFS and
    # yields the shortest signed path used for the structural split audit.
    axis,u,v=query
    n=len(nodes)
    ix={label:i for i,label in enumerate(nodes)}
    dist=[[n+1]*n for _ in nodes]
    for tag,s,t in edges:
        if tag==axis:
            dist[ix[s]][ix[t]]=1
    for k in range(n):
        for i in range(n):
            for j in range(n):
                dist[i][j]=min(dist[i][j],dist[i][k]+dist[k][j])
    require(all(dist[i][i]>n for i in range(n)),"cycle in order constraints")
    return dist[ix[u]][ix[v]],dist[ix[v]][ix[u]]


def audit_scene(scene, nodes, edges, query, label):
    require(len(scene)==2,"expected two diagnostic witnesses")
    axis,u,v=query
    field={"left":"x","above":"y"}
    signs=[]
    for frame in scene:
        require([o["label"] for o in frame]==nodes,"oracle object order")
        values={o["label"]:o for o in frame}
        for o in frame:
            for coord,length in [("x","w"),("y","h")]:
                require(0<o[length]<1 and o[length]/2<o[coord]<1-o[length]/2,"oracle bbox out of frame")
        for (a,s,t),m in edges.items():
            dim=field[a]
            require(values[t][dim] - values[s][dim] >= m,"oracle frame violates premise margin")
        signs.append(values[u][field[axis]] < values[v][field[axis]])
    require(signs==([True,False] if label==2 else [label==0]*2),"wrong query direction in witnesses")


def scene_key(row):
    return tuple(tuple((o["x"],o["y"],o["w"],o["h"]) for o in f) for f in row["scene"])


def root_paths(rows):
    distances=[]
    for r in rows:
        if r["causal_variant"]==0 and r["causal_query"]==0:
            nodes,edges,query,_=parse(r)
            distances.append(min(closure(nodes,edges,query)))
    return distances


def verify(args):
    for attr,pin in BASE_SHA.items():
        require(sha(getattr(args,attr))==pin,"expected exact #431 pin")
    old_train,old_held=load(args.pilot_train),load(args.pilot_held)
    old=old_train+old_held
    fixed=load(args.held)
    worlds={m["video"]:m for m in load(args.worlds)}
    require(len(fixed)==2048 and len(worlds)==128,"wrong held shape")
    old_names={n for row in old for n in parse(row)[0]}
    old_scenes={scene_key(r) for r in old}
    old_questions={r["question"] for r in old}
    old_ids={r["video"] for r in old}
    old_path_depths=set(root_paths(old))
    old_seeds={2027010101,2027010102}
    require(len({m["seed"] for m in worlds.values()})==128 and not old_seeds & {m["seed"] for m in worlds.values()},
            "seed overlap or reuse")
    groups=defaultdict(list)
    stats=Counter()
    labels=Counter()
    changed=stable=0
    for row in fixed:
        nodes,edges,query,text=parse(row)
        world=worlds[row["video"]]
        lang=world["language"]
        require(row["kind"]=="causal-order-v1" and row["reply"]=="words" and row["options"]==["yes","no","unknown"],
                "wrong evaluator wire format")
        require(not old_names & set(nodes) and row["question"] not in old_questions
                and row["video"] not in old_ids and scene_key(row) not in old_scenes,"pilot overlap")
        require((lang=="uk")==bool(re.search(r"[а-яіїєґ]",text,re.I)),"language provenance mismatch")
        forward,reverse=closure(nodes,edges,query)
        require(not (forward<=len(nodes) and reverse<=len(nodes)),"contradictory answer")
        # Check the other subgraph too. Neither axis is allowed a hidden cycle.
        other="above" if query[0]=="left" else "left"
        closure(nodes,edges,(other,nodes[0],nodes[1]))
        answer=0 if forward<=len(nodes) else 1 if reverse<=len(nodes) else 2
        require(row["answer"]==answer,"independent answer mismatch")
        audit_scene(row["scene"],nodes,edges,query,answer)
        if row["causal_variant"]==0 and row["causal_query"]==0:
            depth=min(forward,reverse)
            require(depth>=3 and depth not in old_path_depths,"old affected motif template")
            stats[f"root_affected_path_{depth}"]+=1
        if row["causal_variant"]==2 and row["causal_query"]==0:
            require(min(forward,reverse)>=2,"flip answer is a direct-edge shortcut")
        groups[row["video"]].append((row,nodes,edges,query))
        labels[f"{lang}/{row['options'][answer]}"]+=1
    require(groups.keys()==worlds.keys(),"missing world")
    require(len({r["question"] for r in fixed})==2048,"duplicate prompts")
    require(len({scene_key(r) for r in fixed})==2048,"duplicate diagnostic layouts")
    by_family=Counter((m["language"],m["family"],m["axis"]) for m in worlds.values())
    require(len(by_family)==16 and set(by_family.values())=={8},"unbalanced families, axes or languages")
    for group,rows in groups.items():
        require(len(rows)==16,"incomplete paired world")
        require([r["question_index"] for r,*_ in rows]==list(range(16)),"row order or identity mismatch")
        m=worlds[group]
        essential,flip,sham=[tuple(m[k]) for k in ("essential_edge","flip_edge","sham_edge")]
        base=rows[0][2]
        for ix,(row,nodes,edges,query) in enumerate(rows):
            var,role=divmod(ix,4)
            require((row["causal_variant"],row["causal_query"])==(var,role)
                    and nodes==rows[0][1] and query==rows[role][3],"paired layout or query changed")
            expected=(base, {k:v for k,v in base.items() if k!=essential},
                      {**{k:v for k,v in base.items() if k!=essential},flip:base[essential]},
                      {k:v for k,v in base.items() if k!=sham})[var]
            order=(
                list(base),
                [k for k in base if k!=essential],
                [flip if k==essential else k for k in base],
                [k for k in base if k!=sham],
            )[var]
            require(edges==expected and list(edges)==order,"unexpected edit or premise reordering")
            root_answer=rows[role][0]["answer"]
            if var:
                should_change=role==0 and var in (1,2)
                require((row["answer"]!=root_answer)==should_change,"wrong contrast")
                if should_change:
                    changed+=1
                    require(row["answer"]==(2 if var==1 else 1-root_answer),"incorrect deletion or inversion")
                else:
                    stable+=1
            if role==3:
                require(row["answer"]==2,"stable-unknown target decided")
    require(changed==256 and stable==1280,"wrong changed/stable balance")
    require(labels == {f"{lang}/{label}": n for lang in ("en","uk")
                       for label,n in (("yes",352),("no",352),("unknown",320))}, "wrong language/answer balance")
    print(json.dumps({"rows":2048,"worlds":128,"answers":labels,"changed_contrasts":changed,
                      "stable_contrasts":stable,"structural_counts":stats,
                      "pilot_root_affected_path_lengths":sorted(old_path_depths),
                      "held_sha256":sha(args.held),"world_metadata_sha256":sha(args.worlds)},indent=2,sort_keys=True))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("held","worlds","pilot_train","pilot_held"):
        cli.add_argument(name,type=Path)
    verify(cli.parse_args())
