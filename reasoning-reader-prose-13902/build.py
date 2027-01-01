"""Build the #527-compatible prose and transfer training extension."""
from argparse import ArgumentParser
from collections import Counter
import gzip
import hashlib
from itertools import product
import json
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
PIN_527 = "d9a2dc25cdd09eb2291e513411cdd4830f7fc76e"
PIN_525 = "579db80dcd16e4669d68c91aeaec42dd7685f751"
PIN_6548 = "84c204225d897e115559536d3064b33d8a6ca003"
OLD_ROOT = "reasoning-reader-refresh-13875"
TRANSFER_ROOT = "reasoning-transfer-13862"
OLD_SHA = "bb1221035eb3cb3f526c7c88cf83a5685b88dc85800d76e76f8130accf20909f"
ROLES = {"r_fact": ("who", "trait"),"r_not": ("who", "trait"),
         "r_if": ("trait","trait2"), "r_ifnot": ("trait","trait2"),
         "r_and": ("trait","trait2","trait3"), "q_logic": ("who","trait")}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def blob(repo, pin, name):
    return subprocess.check_output(["git","-C",repo,"show",f"{pin}:{name}"])


def records(raw):
    stream = gzip.decompress(raw)
    assert stream.endswith(b"\n")
    return list(map(json.loads,stream.splitlines()))


def plain_record(op, args):
    return [op, dict(zip(ROLES[op],(a.lower() for a in args),strict=True))]


def worlds(path):
    head, clauses = None, []
    for line in path.read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        if line.startswith("@"):
            if head:
                yield head, clauses
            lang, world, domain = line[1:].split()
            assert lang in ("en","uk")
            head, clauses = (lang,world,domain), []
        else:
            left, text = line.split(" | ",1)
            op, *fields = left.split()
            assert len(fields) == (4 if op=="seed" else len(ROLES[op]))
            assert all(re.fullmatch(r"[A-Za-z]+", f) for f in fields)
            clauses.append((op,fields,text))
    if head:
        yield head, clauses


def signed_oracle(statements, question):
    """World truth by exact Boolean model enumeration, including unknown."""
    queried = question[1]
    roles = [row[1] for row in statements]
    atoms = sorted({queried["trait"]} | {fields[k] for fields in roles
                                       for k in fields.keys() & {"trait","trait2","trait3"}})
    assert len(atoms) <= 16
    positions = {name:i for i,name in enumerate(atoms)}
    allowed = {False,True}
    observed = set()
    relevant = [(op, fields) for op,fields in statements if fields.get("who", queried["who"]) == queried["who"]]
    for values in product((False,True), repeat=len(atoms)):
        match = True
        for op,fields in relevant:
            a = values[positions[fields["trait"]]]
            if op in ("r_fact","r_not"):
                match &= a == (op=="r_fact")
            elif op=="r_and":
                b = values[positions[fields["trait2"]]]
                match &= not (a and b) or values[positions[fields["trait3"]]]
            else:
                match &= not a or values[positions[fields["trait2"]]] == (op=="r_if")
            if not match:
                break
        if match:
            observed.add(values[positions[queried["trait"]]])
            if observed == allowed:
                return "unknown"
    assert len(observed)==1
    return "true" if observed == {True} else "false"


def forward_depth(statements, question):
    """Measure minimum synchronous rule depth of the answer."""
    q = question[1]
    depth = {
        (s["trait"],op=="r_fact"):0 for op,s in statements
        if op in ("r_fact","r_not") and s["who"] == q["who"]
    }
    for level in range(1,len(statements)+1):
        reached = set()
        for op,s in statements:
            if op in ("r_if","r_ifnot") and (s["trait"],True) in depth:
                reached.add((s["trait2"],op=="r_if"))
            if op=="r_and" and all((s[f],True) in depth for f in ("trait","trait2")):
                reached.add((s["trait3"],True))
        new = reached - depth.keys()
        if not new:
            break
        depth.update(dict.fromkeys(new,level))
    yes = (q["trait"],True) in depth
    no = (q["trait"],False) in depth
    assert not (yes and no)
    return ("true", depth[q["trait"],True]) if yes else (
        ("false", depth[q["trait"],False]) if no else ("unknown",None)
    )


def get_prose(path):
    result, seen_worlds = [], set()
    for (lang,name,domain), clauses in worlds(path):
        assert name not in seen_worlds
        seen_worlds.add(name)
        assert clauses[-1][0]=="q_logic" and sum(op=="seed" for op,_,_ in clauses)==1
        question = plain_record("q_logic",clauses[-1][1])
        changed = [i for i,(op,_,_) in enumerate(clauses) if op=="seed"][0]
        switch_candidates = clauses[changed][1][1:]
        assert len(set(switch_candidates))==3
        world_id = f"prose13902-{lang}-{name}"
        prompts = []
        # Deliberately rotate serialization order across worlds. Pair grouping
        # and labels are always recomputed from the actual statements.
        offset = int(sha(world_id.encode())[:4],16) % 3
        for variant in [(i+offset)%3 for i in range(3)]:
            prompt, statements, ends = "", [], []
            for i,(op,args,body) in enumerate(clauses):
                if op=="seed":
                    assert body.count("{state}")==1
                    replacement = args[variant+1]
                    body=body.format(state=replacement)
                    args=[args[0],replacement]
                    op="r_fact"
                for arg in args:
                    assert re.search(r"\b"+re.escape(arg)+r"\b",body,re.IGNORECASE), (name,arg)
                assert body.endswith("?" if op=="q_logic" else ".")
                prompt += (" " if i else "") + body
                if op != "q_logic":
                    ends.append(len(prompt.encode()))
                    statements.append(plain_record(op,args))
            question_end = len(prompt.encode())
            prompt += "\nAnswer:" if lang=="en" else "\nВідповідь:"
            answer = signed_oracle(statements,question)
            target,depth = forward_depth(statements,question)
            assert target == answer == ("true","false","unknown")[variant], name
            formal = "; ".join(f"{op}({', '.join(fields.values())})" for op,fields in [*statements,question])
            row = dict(id=f"{world_id}-{variant+1}",world_id=world_id,language=lang,subject="logic",split="train",
                       prompt=prompt,statement_ends=ends,question_end=question_end,statements=statements,
                       question=question,answer=answer,formal=f"{formal} => {answer}.",
                       domain=domain,edit_statement=changed,proof_depth=depth)
            result.append(row)
            prompts.append(prompt.replace(
                clauses[changed][2].format(state=replacement),
                clauses[changed][2],1
            ))
        assert len(set(prompts))==1, name
    assert len(result)==72 and len(seen_worlds)==24
    return result


def identities(rows, field):
    return {r[field] for r in rows if r.get(field)}


def disjoint(left, right):
    return all(not identities(left,k).intersection(identities(right,k)) for k in ("id","world_id","prompt","formal"))


def package(args):
    previous_path=OLD_ROOT+"/data/MANIFEST.json"
    previous=json.loads(blob(args.repo,PIN_527,previous_path))
    before=[]
    for name,pin in previous["base_members"]:
        raw=blob(args.repo,previous["base_commit"],name)
        assert sha(raw)==pin
        before.append(raw)
    earlier_supplement=blob(args.repo,PIN_527,OLD_ROOT+"/data/train.jsonl.gz")
    assert sha(earlier_supplement)==previous["supplement_sha256"]
    old=b"".join([*before,earlier_supplement])
    assert sha(old)==previous["candidate_sha256"]==OLD_SHA
    earlier=records(old)
    assert len(earlier)==40810
    transfer=blob(args.repo,PIN_525,TRANSFER_ROOT+"/train.jsonl.gz")
    transfer_rows=records(transfer)
    assert len(transfer_rows)==576 and all(r["split"]=="train" for r in transfer_rows)
    assert all(signed_oracle(r["statements"],r["question"])==r["answer"] for r in transfer_rows)
    authored=get_prose(HERE/"worlds.txt")
    assert len({r["prompt"] for r in authored})==len(authored)
    assert disjoint(earlier,transfer_rows) and disjoint(authored,earlier+transfer_rows)
    prose=gzip.compress("".join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n"
                                for r in authored).encode(),mtime=0)
    extra=transfer + prose
    total=old + extra
    checkpoints={}
    for name, commit, path in (
        ("518",previous["supplement_members"]["scope-518"]["commit"],"reasoning-scope-13833/held.jsonl.gz"),
        ("520",previous["supplement_members"]["plain-520"]["commit"],"reasoning-plain-13855/held.jsonl.gz"),
        ("525",PIN_525,TRANSFER_ROOT+"/held.jsonl.gz"),
        *[(f"legacy-{name}",previous["base_commit"],f"reasoning-formal-refresh-20261230/data/{name}.jsonl.gz")
          for name in previous["legacy_held_audit"]],
        *[(f"prose-{name}",previous["base_commit"],pin["repo_path"]) for name,pin in previous["b2_fresh_held_audit"].items()],
        ("swap-en",previous["base_commit"],"reasoning-g3-query-swap-20261230/data/held_en.jsonl.gz"),
        ("swap-uk",previous["base_commit"],"reasoning-g3-query-swap-20261230/data/held_uk.jsonl.gz"),
    ):
        payload=blob(args.repo,commit,path)
        hold=records(payload)
        assert disjoint(authored+transfer_rows,hold), name
        checkpoints[name]=dict(commit=commit,repo_path=path,rows=len(hold),sha256=sha(payload))
    manifest=dict(role="train-only B2 and C proposal",registered_in_native_catalog=False,
                  native_audited_commit=PIN_6548,unchanged_parent=dict(commit=PIN_527,sha256=OLD_SHA,rows=len(earlier)),
                  member_order=["exact #527 materialized train","exact #525 train","authored prose train"],
                  transfer=dict(commit=PIN_525,path=TRANSFER_ROOT+"/train.jsonl.gz",sha256=sha(transfer),rows=len(transfer_rows)),
                  authored=dict(source_sha256=sha((HERE/"worlds.txt").read_bytes()),sha256=sha(prose),
                                rows=len(authored),worlds=len(identities(authored,"world_id")),
                                languages=dict(Counter(r["language"] for r in authored)),
                                depth=dict(Counter(str(r["proof_depth"]) for r in authored)),
                                domains=dict(Counter(r["domain"] for r in authored))),
                  supplement=dict(sha256=sha(extra),rows=len(authored)+len(transfer_rows)),
                  candidate=dict(sha256=sha(total),rows=len(authored)+len(transfer_rows)+len(earlier)),
                  excluded_held=checkpoints)
    args.out.mkdir(parents=True,exist_ok=True)
    (args.out/"prose-train.jsonl.gz").write_bytes(prose)
    (args.out/"MANIFEST.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
    if args.private_bank:
        args.private_bank.mkdir(parents=True,exist_ok=False)
        (args.private_bank/"train.jsonl.gz").write_bytes(total)
        if args.copy_legacy_eval:
            for name,audit in previous["legacy_held_audit"].items():
                path=f"reasoning-formal-refresh-20261230/data/{name}.jsonl.gz"
                exact=blob(args.repo,previous["base_commit"],path)
                assert sha(exact)==audit["sha256"]
                (args.private_bank/f"{name}.jsonl.gz").write_bytes(exact)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--repo",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--private-bank",type=Path)
    parser.add_argument("--copy-legacy-eval",action="store_true")
    options=parser.parse_args()
    if options.copy_legacy_eval and not options.private_bank:
        parser.error("--copy-legacy-eval needs --private-bank")
    package(options)
