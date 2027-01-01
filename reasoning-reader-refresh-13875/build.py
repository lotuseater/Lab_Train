"""Assemble the #518/#520 train-only reader candidate and audit held separation."""
from argparse import ArgumentParser
from collections import Counter
import gzip
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
DATA_COMMIT = "579db80dcd16e4669d68c91aeaec42dd7685f751"
SCOPE = ("e0b2fd7f21db3f2d233f468bbf8a1836b579b861", "reasoning-scope-13833")
PLAIN = ("2046027b6b45245deb5aacfc7a847ea0ebc00c04", "reasoning-plain-13855")
TRANSFER = (DATA_COMMIT, "reasoning-transfer-13862")
BASE_SHA = "63931c15ca0aa7206b1708415d16f012329972b1880e94f15a981b03c3ba5715"
PROOF = "reasoning-g3-proof-locality-20270101/data/"
BASE = [
    ("reasoning-formal-refresh-20261230/data/train.jsonl.gz", "b81b3009d821f102a33b2e2e836a2564e62f4f90009836c7e22b39c99ffc196b"),
    ("reasoning-g3-background-20261231/data/train.jsonl.gz", "2617d200f90dfdcdeadb8d707d684a03a0281deee73218184033caa100938028"),
    (PROOF+"train-00.jsonl.gz","d839e3c616e6a6a9faad726e8afad88b4b0912fb46450749d6cd23e87ba62170"),
    (PROOF+"train-01.jsonl.gz","643788d1db638c163593ce0173cd77a59c8d18a1d4044522efd49dedcd3fd2e6"),
    (PROOF+"train-02.jsonl.gz","cdc2171f9fc44a2b4c301ac1771408b0da424cb42aafd3fcba788afea922d63f"),
    (PROOF+"train-03.jsonl.gz","e7a45a6f8006f7c476e590bbfabea0ac612b13b46923d98e9e5be59336983ee2"),
    ("reasoning-glue-direction-20270101/b2/varied/train.jsonl.gz","be24807be12f4363153a621a5e07ef0d8ce242a310a40611b2d6e5e2183f2c82"),
]


def sha(data):
    return sha256(data).hexdigest()


def blob(repo, revision, name):
    return subprocess.check_output(["git", "-C", repo, "show", f"{revision}:{name}"])


def records(payload):
    decoded = gzip.decompress(payload)
    assert decoded.endswith(b"\n")
    return [json.loads(line) for line in decoded.splitlines()]


def scope_family(row):
    part = row["focus"]
    ends = [0, *row["statement_ends"]]
    text = row["prompt"].encode()[ends[part]:ends[part+1]].decode().strip().casefold()
    return re.sub(r"(?<![a-z])[a-z](?![a-z])", "*", text)


def exact_oracle(row):
    """Enumerate all Boolean valuations for the queried entity."""
    q, query = row["question"]
    assert q == "q_logic"
    assert all(op in ("r_fact", "r_if", "r_ifnot") for op, _ in row["statements"])
    atoms = sorted({query["trait"]} | {
        fields[name] for _, fields in row["statements"] for name in ("trait", "trait2") if name in fields
    })
    answers = set()
    for assignment in product((False, True), repeat=len(atoms)):
        state = dict(zip(atoms, assignment, strict=True))
        consistent = True
        for op, terms in row["statements"]:
            if op == "r_fact":
                consistent &= terms["who"] != query["who"] or state[terms["trait"]]
            else:
                consistent &= not state[terms["trait"]] or state[terms["trait2"]] == (op == "r_if")
        if consistent:
            answers.add(state[query["trait"]])
    assert answers
    return "unknown" if len(answers) == 2 else "true" if answers == {True} else "false"


def verify_labels(rows):
    for row in rows:
        assert row["subject"] == "logic" and row["split"] == "train" and row["language"] in ("en","uk")
        assert exact_oracle(row) == row["answer"]
        pieces = []
        for op, fields in [*row["statements"], row["question"]]:
            roles = ("who", "trait") if op in ("r_fact","q_logic") else ("trait","trait2")
            pieces.append(f"{op}({', '.join(fields[k] for k in roles)})")
        assert "; ".join(pieces) + f" => {row['answer']}." == row["formal"]
        prompt = row["prompt"].encode()
        ends = row["statement_ends"]
        points = [0, *ends, row["question_end"]]
        assert len(ends) == len(row["statements"])
        assert points == sorted(set(points))
        for start,end in zip(points[:-1],points[1:]):
            assert prompt[start:end].decode().strip().endswith(("?","."))


def values(rows, feature):
    return {r[feature] for r in rows if r.get(feature)}


def disjoint(left, right):
    return all(not values(left, key).intersection(values(right, key)) for key in ("id","prompt","world_id"))


def build(args):
    emitted = {}
    inputs = {}
    for name, (commit, path) in (("scope-518",SCOPE),("plain-520",PLAIN)):
        name_on_repo = path + "/train.jsonl.gz"
        data = blob(args.repo,commit,name_on_repo)
        inputs[name] = data
        emitted[name] = dict(repo_path=name_on_repo,commit=commit,sha256=sha(data),rows=len(records(data)))
    assert [r["rows"] for r in emitted.values()] == [896,384]
    extension = b"".join(inputs.values())
    scope,plain = map(records,inputs.values())
    train = scope + plain
    assert disjoint(scope,plain)
    assert len(values(train,"id")) == len(values(train,"prompt")) == len(train)
    verify_labels(train)
    held = {}
    for name,(commit,path) in (("scope-518",SCOPE),("plain-520",PLAIN),("transfer-525",TRANSFER)):
        hold = blob(args.repo,commit,path+"/held.jsonl.gz")
        rows = records(hold)
        assert disjoint(train,rows)
        assert not values(train,"formal").intersection(values(rows,"formal"))
        assert not {scope_family(r) for r in train}.intersection(scope_family(r) for r in rows)
        held[name] = dict(rows=len(rows),sha256=sha(hold))
    checked = {}
    original_eval = {}
    for path in ("dev","digits","held_all","held_longcount","held_tollens","held_tollens_path","long","other","words"):
        data = blob(args.repo,DATA_COMMIT,f"reasoning-formal-refresh-20261230/data/{path}.jsonl.gz")
        original_eval[path+".jsonl.gz"] = data
        held_rows = records(data)
        assert disjoint(train,held_rows)
        checked[path] = dict(rows=len(held_rows),sha256=sha(data),
                             exact_named_formal_overlap=len(values(train,"formal").intersection(values(held_rows,"formal"))))
    optional_b2 = {}
    b2_prefix = "reasoning-g3-unseen-wording-20261230/data/"
    for path, pin in (
        ("held_en.jsonl.gz","01ba027e399e835c1b1cb45ec31e0d6a8ed33ed80e1b63526388fb94a6c8dd1f"),
        ("held_uk.jsonl.gz","3e149fcf663160c2cf703306f2f54ff05b7718b07fafae8facc33d7b2ffd084b"),
    ):
        archived = blob(args.repo,DATA_COMMIT,b2_prefix+path)
        assert sha(archived) == pin
        held_rows = records(archived)
        assert disjoint(train,held_rows)
        optional_b2[path] = dict(rows=len(held_rows),sha256=pin,repo_path=b2_prefix+path)
    parts = [blob(args.repo,DATA_COMMIT,path) for path,_ in BASE]
    assert [sha(p) for p in parts] == [checksum for _,checksum in BASE]
    baseline = b"".join(parts)
    assert sha(baseline) == BASE_SHA
    before = records(baseline)
    assert len(before)==39530 and disjoint(train,before)
    assert not values(train,"formal").intersection(values(before,"formal"))
    joined = baseline + extension
    assert len(records(joined)) == 40810
    report = dict(candidate="reader-scope-1280-v1", split="train", for_stages=["B2","C"],
                  native_source_commit="ec6f823645482a83402cf0a78c18e73e5461b170",
                  current_catalog_admission=False, base_commit=DATA_COMMIT, base_members=BASE,
                  baseline_sha256=BASE_SHA,baseline_rows=39530,supplement_members=emitted,
                  supplement_sha256=sha(extension),candidate_sha256=sha(joined),candidate_rows=40810,
                  score_rows=Counter(r["answer"] for r in train), language=Counter(r["language"] for r in train),
                  source_worlds=len(values(train,"world_id")), exact_formal_records=len(values(train,"formal")),
                  focus_families=len({scope_family(r) for r in train}), held_excluded=held,
                  legacy_held_audit=checked, b2_fresh_held_audit=optional_b2, exact_oracle_rows=len(train))
    args.out.mkdir(parents=True,exist_ok=True)
    (args.out/"train.jsonl.gz").write_bytes(extension)
    (args.out/"MANIFEST.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    if args.private_bank:
        args.private_bank.mkdir(parents=True, exist_ok=False)
        (args.private_bank/"train.jsonl.gz").write_bytes(joined)
        if args.copy_legacy_eval:
            for name,payload in original_eval.items():
                (args.private_bank/name).write_bytes(payload)


if __name__ == "__main__":
    args=ArgumentParser(description=__doc__)
    for name in ("repo","out","private-bank"):
        args.add_argument(f"--{name}",type=Path,required=name!="private-bank")
    args.add_argument("--copy-legacy-eval",action="store_true",
                      help="copy only the original #397 evaluation files into --private-bank")
    options = args.parse_args()
    if options.copy_legacy_eval and not options.private_bank:
        args.error("--copy-legacy-eval requires --private-bank")
    build(options)
