"""Audit the expanded #330 supervised bank and its typed causal history joins."""
import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unicodedata

PINS = {
    "train": "9a095c5c80606749b960d5202a919ed8f7cd22f5d46c06ff97ed76926c2511b7",
    "held": "375dcf80a8c07e9537ee8a4b86ca0992835355959c63a7b738b9f53cf1264c98",
    "restoration": "a05a0bc90bd1107d670e601ad5557184fa061e21cdd53afe88a1e4d79eba96c4",
    "restoration_history": "26e858fea38a4e7189e9791b37b1f1b437346be6d5c2877e4c93a5f0a3d1177f",
}
SHAPE = {"id", "prompt", "response", "topic", "group_id", "language", "history"}
UPSTREAM_TOOLS = {
    "audit.py": "0702da8247bb217e3ee17eb9dae4b006f09f85b218b29c26cb0d9eee02acca03",
    "free_panel.py": "9249343bbf88c4d95d355e7927e8f1ca6f4560b8e07d362314d8d383aeeb54b5",
    "replay_pack.py": "0a1ed8a6c85d50250ff15e2db609f763287e384eec4a8bf33703d50bc2236e01",
}


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows(path):
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        return list(map(json.loads, stream))


def normalized(txt):
    return " ".join(unicodedata.normalize("NFC", txt).casefold().split())


def visible_events(history):
    return [e for e in history["events"] if e["episode"] <= history["observed_at"]]


def visible_state(history):
    # Reconstruct the actual live version set from independent interval/receipt logic.
    state = {}
    for e in visible_events(history):
        require(e["op"] in {"put", "withdraw"} and "support" in e, "unknown event")
        if e["op"] == "put":
            require(set(e) == {"episode","from","until","op","support","text"}, "gold fields in put event")
            state[e["support"]] = e
        else:
            require(set(e) == {"episode","op","support"}, "gold fields in withdraw event")
            del state[e["support"]]
    when = history["valid_at"]
    return tuple(sorted(e["text"] for e in state.values() if e["from"] <= when < e["until"]))


def project(exe, source):
    # The C++ boundary gets only input notices and the two cutoffs.
    projected = subprocess.run([str(exe.resolve()), "--export"],
        input="".join(json.dumps(r, ensure_ascii=False) + "\n" for r in source),
        check=True, text=True, capture_output=True)
    return {r["id"]: r for r in map(json.loads, projected.stdout.splitlines())}


def history_fingerprint(h):
    canonical = {k: h[k] for k in ("episode","valid_at","observed_at","events")}
    return json.dumps(canonical,sort_keys=True,separators=(",",":"))


def audit(args):
    for f,expected in UPSTREAM_TOOLS.items():
        require(sha(args.upstream/f)==expected, f"unexpected #340 conversion helper {f}")
    sys.path.insert(0,str(args.upstream.resolve()))
    from audit import extract, TRAIN
    from free_panel import prompt_only as held_prompt
    from replay_pack import prompt_only as train_prompt
    for name,pin in PINS.items():
        require(sha(getattr(args,name))==pin,f"unexpected frozen source checksum {name}")
    # Project without opening any held answer, then compare identity and training
    # labels in their own join. The source held key is not a CLI input.
    original={r["id"]:r for r in rows(args.train)}
    out=rows(args.pack)
    original_held=rows(args.held)
    restoration=rows(args.restoration)
    restore_sidecar=rows(args.restoration_history)
    held_ids={r["id"] for r in original_held + restoration}
    require(len(held_ids)==5808 and len(original)==11520, "incomplete input pins")
    require(len(out)==len({r["id"] for r in out}), "repeated rows")
    require(not held_ids & original.keys(),"train/held ID collision")
    parsed={r["id"]:extract({"id":r["id"],"prompt":r["prompt"]},True) for r in original.values()}
    inferred=project(args.projector,parsed.values())
    held_parsed=[extract(r,False) for r in original_held]
    held_projected=project(args.projector,held_parsed)
    hp={normalized(held_prompt(r["prompt"],item,r["id"].split("/")[3]))
        for r,item in zip(original_held,held_parsed,strict=True)}
    hp.update(normalized(r["prompt"]) for r in restoration)
    held_histories={history_fingerprint(r["history"]) for r in [*held_projected.values(),*restore_sidecar]}
    held_joined = {(normalized(held_prompt(r["prompt"], item, r["id"].split("/")[3])),
                   visible_state(held_projected[r["id"]]["history"]))
                   for r,item in zip(original_held,held_parsed,strict=True)}
    restore_texts={r["id"]:normalized(r["prompt"]) for r in restoration}
    held_joined.update((restore_texts[r["id"]],visible_state(r["history"])) for r in restore_sidecar)
    held_visible={visible_state(r["history"]) for r in [*held_projected.values(),*restore_sidecar]}
    held_groups={"/".join(r["id"].split("/")[:3]) for r in original_held}
    held_groups.update("/".join(r["id"].split("/")[:2]) for r in restoration)
    require(len(held_projected)==5760 and len(restore_sidecar)==48,"held history counts")
    require({r["id"] for r in restoration}=={r["id"] for r in restore_sidecar},"restoration sidecar IDs")
    restore_prompts={r["id"]:r["prompt"] for r in restoration}
    for r in restore_sidecar:
        require(hashlib.sha256(restore_prompts[r["id"]].encode()).hexdigest()==r["prompt_sha256"],
                "restoration prompt/history mismatch")
    exclusion_reasons=defaultdict(Counter)
    for rid,origin in original.items():
        h=inferred[rid]["history"]
        txt=normalized(train_prompt(origin["prompt"],parsed[rid],origin["language"]))
        state=visible_state(h)
        flags={"full_history":history_fingerprint(h) in held_histories,
               "visible_payload":state in held_visible, "prompt":txt in hp,
               "complete_visible_example":(txt,state) in held_joined}
        for flag,hit in flags.items():
            if hit:
                exclusion_reasons[origin["group_id"]][flag]+=1
    keep=set(original)-{r["id"] for r in original.values() if r["group_id"] in exclusion_reasons}
    if args.screened is not None:
        require({r["id"] for r in out}==original.keys(), "screening input must be the full #330 projection")
        out=[r for r in out if r["id"] in keep]
        raw="".join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n" for r in out)
        args.screened.write_bytes(gzip.compress(raw.encode(),mtime=0))
    require({r["id"] for r in out}==keep, "missing eligible rows or held-overlap group")
    excluded={"worlds":len(exclusion_reasons),"rows":len(original)-len(keep),
              "groups":{g:dict(counts) for g,counts in sorted(exclusion_reasons.items())}}
    args.exclusions.write_text(json.dumps(excluded,indent=2,sort_keys=True)+"\n")
    groups=defaultdict(list)
    known=Counter()
    versions=Counter()
    effective=set()
    prompts=set()
    for row in out:
        ident=row["id"]
        origin=original[ident]
        inp=parsed[ident]
        prediction=inferred[ident]
        h=row["history"]
        require(set(row)==SHAPE and set(h)=={"episode","events","notice_sha256","observed_at","valid_at"},
                "wire contains extra metadata")
        require(row["response"]==origin["response"] and row["group_id"]==origin["group_id"]
                and row["language"]==origin["language"] and row["topic"]==origin["topic"],
                "source answer or group lineage changed")
        require(row["prompt"]==train_prompt(origin["prompt"],inp,origin["language"])
                and not any(TRAIN.fullmatch(line) for line in row["prompt"].splitlines()),"visible journal or wrong prompt")
        require(h==prediction["history"] and (h["observed_at"],h["valid_at"])==(origin["observed"],origin["effective"]),
                "projected history or cutoff changed")
        pred=prediction["projected"]
        require(pred["answer"]==origin["answer"] and set(pred["evidence"])==set(origin["evidence"])
                and pred["equations"]==origin["equations"], "arithmetic/evidence/steps mismatch")
        txt=normalized(row["prompt"])
        state=visible_state(h)
        fp=history_fingerprint(h)
        require(txt not in hp and fp not in held_histories and (txt,state) not in held_joined
                and state not in held_visible and row["group_id"] not in held_groups,
                "projected held prompt, full history, complete visible instance or group overlap")
        known["visible_payload_only_overlap"]+=state in held_visible
        require(len(state)==pred["visible"],"causal replay and typed reader disagree")
        effective.add((txt,state))
        prompts.add(txt)
        groups[row["group_id"]].append((origin,state,ident))
        versions[len(state)]+=1
        known["after_cutoff"]+=len(h["events"])>len(visible_events(h))
        known[f"{row['language']}/rows"]+=1
        known[f"mode/{origin['mode']}"]+=1
    group_index=[]
    for group,values in groups.items():
        cells={(r["language"],r["observed"],r["effective"],r["arm"]):(r,state,ident) for r,state,ident in values}
        require(len(values)==len(cells)==24,"incomplete group")
        require({k[0] for k in cells}=={"en","uk"} and {k[3] for k in cells}=={"base","current","stale"},
                "wrong cells")
        pairs=[]
        for r,state,ident in values:
            if r["arm"]!="current":
                continue
            coord=r["language"],r["observed"],r["effective"]
            old,old_state,old_id=cells[(*coord,"stale")]
            known["current_stale_pairs"]+=1
            known["changed_current_stale_total"]+=old["answer"]!=r["answer"]
            known["changed_current_stale_response"]+=old["response"]!=r["response"]
            known["changed_current_stale_visible_history"]+=old_state!=state
            pairs.append({"language":coord[0],"observed_at":coord[1],"valid_at":coord[2],
                          "base_id":cells[(*coord,"base")][2],"current_id":ident,"stale_id":old_id})
        require(len(pairs)==8,"incomplete paired cutoffs")
        group_index.append({"group_id":group,"pairs":pairs})
    require(len(groups)+len(exclusion_reasons)==480,"unexpected source coverage")
    args.groups.write_text("".join(json.dumps(x,sort_keys=True,separators=(",",":"))+"\n" for x in group_index))
    args.held_ids.write_text("".join(i+"\n" for i in sorted(held_ids)))
    print(json.dumps(dict(known,rows=len(out),worlds=len(groups),unique_prompt_texts=len(prompts),
                    unique_prompt_visible_history=len(effective), held_ids=len(held_ids),
                    held_prompt_history_or_identity_overlap=0, visible_versions_histogram=versions,
                    excluded_worlds=excluded["worlds"], excluded_rows=excluded["rows"],
                    exclusions_sha256=sha(args.exclusions),
                    groups_sha256=sha(args.groups), held_ids_sha256=sha(args.held_ids)),indent=2,sort_keys=True))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("upstream","projector","pack","train","held","restoration","restoration_history","groups","held_ids","exclusions"):
        p.add_argument(n,type=Path)
    p.add_argument("--screened",type=Path)
    audit(p.parse_args())
