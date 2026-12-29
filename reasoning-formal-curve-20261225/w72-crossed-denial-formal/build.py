"""Formal-side export of w72-crossed-denial-absence (Lab_Train #361) for stage A: train/dev/held .jsonl.gz in the w72 wire format.

English rows only. Worlds stay whole (all four variants of a world in one split). dev = one train world in eight per
family, drawn by seed. The role-named people (tpersonN, tdistractorN, hpersonN, hdistractorN) are renamed per world:
train and dev from w72's 60 train names, held from w72-names' 60 unseen names, the two people of a world drawn at
random and distinct. Offsets move with each name's length. family = variant/kind (e.g. missing/r_and-fact).
witness_rules: where the answer is settled (true or false), the statement indices of rules (r_if, r_ifnot, r_and)
whose removal alone changes the answer, found by this script's own satisfiability check (not the bank's verifier and
not the Lab's engine); none where the answer is unknown. Every row's answer is replayed by the same check first.
No sentence is written: prompts are the source's, only the names change.

python3 -B build.py SOURCE_DIR W72_TRAIN_GZ W72_NAMES_DIR OUT_DIR
"""
import gzip, hashlib, json, os, random, re, sys

SEED = 1229


def clauses_of(statements, who):
    """Each statement as clauses over traits of one person: a clause is a set of (trait, sign)."""
    cl = []
    for kind, f in statements:
        if kind == "r_if":
            cl.append({(f["trait"], False), (f["trait2"], True)})
        elif kind == "r_ifnot":
            cl.append({(f["trait"], False), (f["trait2"], False)})
        elif kind == "r_and":
            cl.append({(f["trait"], False), (f["trait2"], False), (f["trait3"], True)})
        elif kind == "r_fact":
            if f["who"] == who: cl.append({(f["trait"], True)})
        elif kind == "r_not":
            if f["who"] == who: cl.append({(f["trait"], False)})
        else:
            raise ValueError("unknown statement " + kind)
    return cl


def satisfiable(clauses):
    """DPLL with unit propagation."""
    clauses = [frozenset(c) for c in clauses]
    def dpll(cs, assign):
        while True:
            unit = None
            nxt = []
            for c in cs:
                if any(assign.get(t) == s for t, s in c): continue
                rest = [(t, s) for t, s in c if t not in assign]
                if not rest: return False
                if len(rest) == 1: unit = rest[0]
                nxt.append(c)
            cs = nxt
            if not cs: return True
            if unit is None: break
            assign = dict(assign); assign[unit[0]] = unit[1]
        t = next(t for c in cs for t, _ in c if t not in assign)
        for v in (True, False):
            a = dict(assign); a[t] = v
            if dpll(cs, a): return True
        return False
    return dpll(clauses, {})


def answer(statements, question):
    who, trait = question[1]["who"], question[1]["trait"]
    cl = clauses_of(statements, who)
    can_true = satisfiable(cl + [{(trait, True)}])
    can_false = satisfiable(cl + [{(trait, False)}])
    if not (can_true or can_false): raise ValueError("contradictory row")
    return "unknown" if can_true and can_false else ("true" if can_true else "false")


def witness(statements, question, got):
    if got == "unknown": return []
    out = []
    for i, (kind, _) in enumerate(statements):
        if kind not in ("r_if", "r_ifnot", "r_and"): continue
        if answer(statements[:i] + statements[i + 1:], question) != got: out.append(i)
    return out


ROLE = re.compile(r"\b[th](?:person|distractor)\d+\b")


def rename(row, names):
    """Replace every role name in prompt, statements, question and formal; move the offsets."""
    p = row["prompt"]
    pieces, shift_at = [], []   # shift_at: (old position, cumulative shift after it)
    last, shift = 0, 0
    for m in ROLE.finditer(p):
        new = names[m.group(0)]
        pieces.append(p[last:m.start()]); pieces.append(new)
        shift += len(new) - (m.end() - m.start())
        shift_at.append((m.end(), shift))
        last = m.end()
    pieces.append(p[last:])
    def moved(pos):
        s = 0
        for end, sh in shift_at:
            if end <= pos: s = sh
        return pos + s
    r = dict(row)
    r["prompt"] = "".join(pieces)
    r["statement_ends"] = [moved(e) for e in row["statement_ends"]]
    r["question_end"] = moved(row["question_end"])
    def fix(x):
        if isinstance(x, str): return ROLE.sub(lambda m: names[m.group(0)], x)
        if isinstance(x, list): return [fix(y) for y in x]
        if isinstance(x, dict): return {k: fix(v) for k, v in x.items()}
        return x
    r["statements"] = fix(row["statements"]); r["question"] = fix(row["question"]); r["formal"] = fix(row["formal"])
    r["renamed_people"] = {k: names[k] for k in sorted(names)}
    if ROLE.search(r["prompt"]) or ROLE.search(r["formal"]): raise ValueError("role name left in " + row["id"])
    return r


def main():
    src, w72_train, names_dir, out = sys.argv[1:5]
    train_pool = sorted({s[1]["who"] for l in gzip.open(w72_train, "rt") for s in json.loads(l)["statements"] if "who" in s[1]})
    held_pool = set()
    for f in sorted(os.listdir(names_dir)):
        if f.endswith(".jsonl.gz") and f not in ("train.jsonl.gz", "shown.jsonl.gz"):
            for l in gzip.open(os.path.join(names_dir, f), "rt"): held_pool |= set(json.loads(l).get("renamed_people", {}).values())
    held_pool = sorted(held_pool)
    assert len(train_pool) == 60 and len(held_pool) == 60 and not set(train_pool) & set(held_pool)
    rows = []
    for f in sorted(os.listdir(src)):
        if f.endswith(".jsonl"):
            rows += [r for r in (json.loads(l) for l in open(os.path.join(src, f))) if r["language"] == "en"]
    rng = random.Random(SEED)
    worlds = {}
    for r in rows: worlds.setdefault(r["world_id"], []).append(r)
    by_family = {}
    for w, rs in sorted(worlds.items()):
        if rs[0]["split"] == "train": by_family.setdefault(rs[0]["family"], []).append(w)
    dev_worlds = set()
    for fam, ws in sorted(by_family.items()):
        dev_worlds |= set(rng.sample(ws, max(1, len(ws) // 8)))
    splits = {"train": [], "dev": [], "held": []}
    for w, rs in sorted(worlds.items()):
        split = "held" if rs[0]["split"] == "held" else ("dev" if w in dev_worlds else "train")
        people = sorted({m.group(0) for r in rs for m in ROLE.finditer(r["prompt"] + r["formal"])})
        drawn = rng.sample(held_pool if split == "held" else train_pool, len(people))
        names = dict(zip(people, drawn))
        for r in sorted(rs, key=lambda x: x["id"]):
            got = answer(r["statements"], r["question"])
            if got != r["answer"]: raise ValueError(f"{r['id']}: replay {got}, bank {r['answer']}")
            n = rename(r, names)
            if answer(n["statements"], n["question"]) != got: raise ValueError("renaming changed " + r["id"])
            kind = r["family"]
            n["family"] = f"{r['variant']}/{kind}"
            n["kind"] = kind
            n["witness_rules"] = witness(n["statements"], n["question"], got)
            n["split"] = split
            n["source_id"] = r["id"]
            splits[split].append(n)
    os.makedirs(out, exist_ok=True)
    manifest = {"source": "reasoning-formal-curve-20261225/w72-crossed-denial-absence (Lab_Train #361)", "seed": SEED, "files": {}}
    for s, rs in splits.items():
        path = os.path.join(out, s + ".jsonl.gz")
        with gzip.GzipFile(path, "wb", mtime=0) as g:
            for r in rs: g.write((json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n").encode())
        manifest["files"][s + ".jsonl.gz"] = {"rows": len(rs), "worlds": len({r["world_id"] for r in rs}),
                                              "with_witness": sum(1 for r in rs if r["witness_rules"]),
                                              "sha256": hashlib.sha256(open(path, "rb").read()).hexdigest()}
    manifest["catalog_digests"] = ",".join(f"{s}={manifest['files'][s + '.jsonl.gz']['sha256']}" for s in ("train", "dev", "held"))
    with open(os.path.join(out, "MANIFEST.json"), "w") as f: json.dump(manifest, f, indent=1, sort_keys=True); f.write("\n")
    print(json.dumps(manifest["files"]))


if __name__ == "__main__":
    main()
