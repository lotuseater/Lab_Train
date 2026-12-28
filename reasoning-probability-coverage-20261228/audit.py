"""Bound historical percent answers to their data and audit exact chain coverage."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction
import gzip
import hashlib
from itertools import product
import json
from pathlib import Path
import runpy
import re
from statistics import mean

PINS = {
    "free_receipt": "abfff05c23c4bbeb73cbe020fc30384b592a50268497ecfb7a48722abba6a1d6",
    "training_receipt": "34452a8dab277763a1134eaaa46401b7268d4c4d6c51fee2e67dc4e27090deba",
    "train": "32b2b02ac73efeb907ca314ad4414f10b9e7dc149e12d9c54a8da9b76588895b",
    "replay": "e1f581b6414609e22545a4e96d912ccf56dbbcd826d7aee1de07bc2e4c775f24",
    "exclusions": "5541f19a68eee79326dd15f7f082ea9de95c1bdc2194998054954a0365f7d404",
    "words": "41b247eb84e7effebfce1989230b0027671fc0426c2b2e66ceccbe4324911c6d",
}
PERCENT = re.compile(r"(100|[1-9]?[0-9]) percent")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(test, error):
    if not test:
        raise ValueError(error)


def read_pinned(path, name):
    data = path.read_bytes()
    require(sha(data) == PINS[name], f"{name} digest mismatch")
    return data


def chain_of(row):
    """Recover tenths in topological order, with state 1 bound to the named event."""
    bases, incoming, on = {}, defaultdict(dict), {}
    for kind, data in row["statements"]:
        x, state, k = data["x"], data["on"], data["k"]
        require(type(k) is int and 0 <= k <= 10, "rate is not a valid number of tenths")
        require(on.setdefault(x, state) == state, "inconsistent named event")
        if kind == "ch_base":
            require(x not in bases, "duplicate prior")
            bases[x] = k
        elif kind == "ch_rule":
            condition = data["y"], data["state"]
            require(condition not in incoming[x], "duplicate conditional")
            incoming[x][condition] = k
        else:
            raise ValueError(f"unexpected probability statement: {kind}")
    query, data = row["question"]
    require(query == "q_chance" and on[data["x"]] == data["on"], "unexpected query")
    require(len(bases) == 1, "expected one root prior")
    root, prior = next(iter(bases.items()))
    children = {}
    for x, branch in incoming.items():
        parents = {parent for parent, _ in branch}
        require(len(parents) == 1 and len(branch) == 2, "expected both states of one parent")
        parent = parents.pop()
        require(parent not in children, "expected a chain rather than a branch")
        low, = [value for (_, state), value in branch.items() if state != on[parent]]
        children[parent] = x, (low, branch[parent, on[parent]])
    path = []
    while root in children:
        root, matrix = children.pop(root)
        path.append(matrix)
    require(not children and root == data["x"] and path, "query is not at the end of the chain")
    return prior, tuple(path)


def propagate(chain):
    value = Fraction(chain[0], 10)
    for low, high in chain[1]:
        value = (1 - value) * Fraction(low, 10) + value * Fraction(high, 10)
    return value


def enumerate_hidden(chain):
    prior, transitions = chain
    total = 0
    for states in product((0, 1), repeat=len(transitions)):
        weight = prior if states[0] else 10 - prior
        for previous, current, row in zip(states, (*states[1:], 1), transitions):
            rate = row[previous]
            weight *= rate if current else 10 - rate
        total += weight
    return Fraction(total, 10 ** (len(transitions) + 1))


def canonical(chain):
    """Rename hidden binary states, holding the queried event fixed."""
    prior, edges = chain
    alternatives = []
    for hidden in product((False, True), repeat=len(edges)):
        swaps = (*hidden, False)
        matrices = []
        for index, matrix in enumerate(edges):
            rates = matrix[::-1] if swaps[index] else matrix
            matrices.append(tuple(10 - k for k in rates) if swaps[index + 1] else rates)
        alternatives.append((10 - prior if swaps[0] else prior, tuple(matrices)))
    return min(alternatives)


def bucket(probability):
    return 10 * int(probability * 10 + Fraction(1, 2))


def final_average(chain):
    left, right = chain[1][-1]
    return bucket(Fraction(left + right, 20))


def parse_percent(text):
    match = PERCENT.fullmatch(text.strip())
    return int(match[1]) if match else None


def bank_rows(path, split):
    rows = [json.loads(line) for line in gzip.decompress(read_pinned(path, split)).splitlines()]
    expected = 20_000 if split == "train" else 256
    require([row["index"] for row in rows] == list(range(expected)), f"{split} row ordering mismatch")
    return rows


def bind(raw_free, raw_parent, words):
    free_outer = json.loads(raw_free)
    parent_outer = json.loads(raw_parent)
    free = json.loads(free_outer["result"])
    parent = json.loads(parent_outer["result"])
    require(free["status"] == parent["status"] == "pass" and free["updates"] == 0
            and parent["updates"] == 2000, "unexpected execution or training phase")
    identity = free["compare"]["paired_identity"]
    require(free_outer["inputs"]["trained"]["receipt_sha256"] == sha(raw_parent)
            and identity["trained_parent_result_sha256"] == sha(parent_outer["result"].encode()),
            "checkpoint parent mismatch")
    require(free["bank_sha256"] == parent["bank_sha256"]
            and all(free["bank_sha256"][split] == PINS[split] for split in ("train", "words")),
            "bank mismatch across receipts")
    for group, digest in identity["trained_saves"].items():
        require(parent["saved"][f"stage_c.{group}.params"] == digest
                and free["loaded"][group]["sha256"] == digest, f"saved/loaded group mismatch: {group}")
    row_digest = sha("".join(row["prompt"] + "\n" + row["answer"] + "\n" for row in words).encode())
    require(identity["ordered_raw_prompt_answer_sha256"] == row_digest
            and parent["eval_rows_sha256"]["words"] == row_digest
            and free["eval_rows_sha256"]["words"] == row_digest, "ordered word row mismatch")
    free_rows = free["compare"]["answers"]["words"]["rows"]
    require(len(words) == len(free_rows) == identity["rows"] == 256, "incomplete free comparison")
    for row, actual in zip(words, free_rows):
        require((row["index"], row["prompt"], row["answer"])
                == (actual["index"], actual["prompt"], actual["bank_answer"]), "prompt/gold join failed")
    for result in (free, parent):
        for arm in ("normal", "disconnected"):
            records = result["eval_rows"]["words"][arm]
            require(len(records["right"]) == len(records["answer_nll"]) == len(words)
                    and set(records["right"]) <= {"0", "1"}, "incomplete or malformed TF arm")
    return free, parent, free_rows, row_digest


def row_record(row, paired, free, parent, clean, training_chain_set, training_canonical, majority):
    chain = chain_of(row)
    probability = propagate(chain)
    target = parse_percent(row["answer"])
    require(probability == enumerate_hidden(chain), "independent enumeration disagrees")
    require(target == bucket(probability), "exported reporting grid disagrees")
    i = row["index"]
    depth = len(chain[1])
    trained_output = paired["glued"]
    original_output = paired["original"]
    normal = free["eval_rows"]["words"]["normal"]
    disconnected = free["eval_rows"]["words"]["disconnected"]
    reg_normal = parent["eval_rows"]["words"]["normal"]
    reg_disconnected = parent["eval_rows"]["words"]["disconnected"]
    last_average = final_average(chain)
    support = canonical(chain)
    nll = normal["answer_nll"][i]
    return {
        "index": i,
        "depth": depth,
        "true_percent_bucket": target,
        "exact_probability": str(probability),
        "train_same_rate_chain": chain in training_chain_set,
        "train_same_chain_after_latent_flip": support in training_canonical,
        "train_rows_with_equivalent_chain": training_canonical[support],
        "train_bucket_prior_by_depth": majority[depth],
        "terminal_average_bucket": last_average,
        "terminal_average_disagrees_with_gold": last_average != target,
        "free_glued_matches_terminal_average": parse_percent(trained_output["text"]) == last_average,
        "free_original_right": original_output["right"],
        "free_original_percent_format": parse_percent(original_output["text"]) is not None,
        "free_glued_right": trained_output["right"],
        "free_glued_percent_format": parse_percent(trained_output["text"]) is not None,
        "free_prompt_tokens": len(paired["prompt_token_ids"]),
        "tf_disconnected_right": disconnected["right"][i] == "1",
        "tf_normal_right": normal["right"][i] == "1",
        "tf_parent_disconnected_right": reg_disconnected["right"][i] == "1",
        "tf_parent_normal_right": reg_normal["right"][i] == "1",
        "tf_disconnected_answer_nll": disconnected["answer_nll"][i],
        "tf_normal_answer_nll": nll,
        "tf_query_and_all_statements_read_right": clean,
    }


def summarize(rows):
    if not rows:
        return {"rows": 0}

    def count(field):
        return sum(row[field] for row in rows)

    return {
        "rows": len(rows),
        "free_original_right": count("free_original_right"),
        "free_glued_right": count("free_glued_right"),
        "free_original_percent_format": count("free_original_percent_format"),
        "free_glued_percent_format": count("free_glued_percent_format"),
        "tf_disconnected_right": count("tf_disconnected_right"),
        "tf_normal_right": count("tf_normal_right"),
        "tf_repaired": sum(row["tf_normal_right"] and not row["tf_disconnected_right"] for row in rows),
        "tf_harmed": sum(row["tf_disconnected_right"] and not row["tf_normal_right"] for row in rows),
        "tf_disconnected_mean_answer_nll": round(mean(row["tf_disconnected_answer_nll"] for row in rows), 6),
        "tf_normal_mean_answer_nll": round(mean(row["tf_normal_answer_nll"] for row in rows), 6),
        "read_all_and_query_right": count("tf_query_and_all_statements_read_right"),
        "last_conditional_mean_right": len(rows) - count("terminal_average_disagrees_with_gold"),
        "last_conditional_mean_wrong_and_free_matches_it": sum(row["terminal_average_disagrees_with_gold"]
                                                               and row["free_glued_matches_terminal_average"] for row in rows),
        "train_bucket_prior_right": sum(row["train_bucket_prior_by_depth"] == row["true_percent_bucket"] for row in rows),
        "train_same_rate_chain": count("train_same_rate_chain"),
        "train_same_chain_after_latent_flip": count("train_same_chain_after_latent_flip"),
        "raw_prompt_tokens_min": min(row["free_prompt_tokens"] for row in rows),
        "raw_prompt_tokens_max": max(row["free_prompt_tokens"] for row in rows),
    }


def audit(train, words, raw_free, raw_parent):
    free, parent, paired, row_digest = bind(raw_free, raw_parent, words)
    seen = set()
    canonical_train = Counter()
    distribution = defaultdict(Counter)
    for row in train:
        if row["subject"] != "ahead":
            continue
        chain = chain_of(row)
        probability = propagate(chain)
        require(probability == enumerate_hidden(chain) and parse_percent(row["answer"]) == bucket(probability),
                "training chain or target fails")
        seen.add(chain)
        canonical_train[canonical(chain)] += 1
        distribution[len(chain[1])][parse_percent(row["answer"])] += 1
    majority = {depth: min(histogram, key=lambda value: (-histogram[value], value))
                for depth, histogram in distribution.items()}
    parser = parent["eval_rows"]["words"]["normal"]["parse"]
    facts = []
    for row, actual in zip(words, paired):
        if row["subject"] != "ahead":
            continue
        i = row["index"]
        statement_bits = parser["statements"][i]
        question_bit = parser["question"][i]
        require(len(statement_bits) == len(row["statements"]) and set(statement_bits) <= {"0", "1"}
                and question_bit in {"0", "1"}, "parser diagnostics malformed")
        clean = question_bit == "1" and set(statement_bits) == {"1"}
        facts.append(row_record(row, actual, free, parent, clean, seen, canonical_train, majority))
    require(len(facts) == 85, "unexpected number of percent rows")
    return {
        "schema": "lab_train.historical_percent_coverage.v1",
        "input_sha256": PINS,
        "ordered_prompt_answer_sha256": row_digest,
        "train_probability_rows_by_depth_and_report_bucket": distribution,
        "train_distinct_direct_chains": len(seen),
        "train_distinct_latent_flip_chains": len(canonical_train),
        "overall": summarize(facts),
        "by_depth": {depth: summarize([row for row in facts if row["depth"] == depth]) for depth in sorted(majority)},
        "by_canonical_train_match": {name: summarize([row for row in facts if row["train_same_chain_after_latent_flip"] == present])
                                      for name, present in (("present", True), ("absent", False))},
        "by_terminal_average_control": {
            name: summarize([row for row in facts if row["terminal_average_disagrees_with_gold"] == disagrees])
            for name, disagrees in (("agrees", False), ("disagrees", True))
        },
        "by_complete_tf_formal_read": {name: summarize([row for row in facts if row["tf_query_and_all_statements_read_right"] == clean])
                                       for name, clean in (("complete", True), ("incomplete", False))},
        "rows": facts,
    }


def replay_formats(replay, exclusions):
    """Reuse the whole-group replay inventory selection and census response formats."""
    module = (Path(__file__).resolve().parent.parent
              / "mixed-topic-27b/candidates/bilingual-supply-20261228/census.py")
    select = runpy.run_path(str(module))["select"]
    records = [json.loads(line) for line in gzip.decompress(read_pinned(replay, "replay")).splitlines()]
    excluded = {json.loads(line)["id"] for line in read_pinned(exclusions, "exclusions").splitlines()}
    rows, _ = select(records, excluded)
    mention = re.compile(r"\d\s*(?:%|percent\b|відсот\w*\b)", re.IGNORECASE)
    terminal = re.compile(
        r"(?:(?:answer|відповідь)\s*:\s*)?\d+(?:[.,]\d+)?\s*(?:%|percent|відсот(?:ок|ки|ків|ка))\.?",
        re.IGNORECASE,
    )
    counts = defaultdict(Counter)
    for row in rows:
        if row["topic"] not in ("probability", "mathematics"):
            continue
        response = row["response"].strip()
        final_line = response.splitlines()[-1].strip() if response else ""
        counts[f"{row['topic']}/{row['language']}"].update({
            "rows": 1,
            "response_has_numeric_percent": int(bool(mention.search(response))),
            "terminal_line_is_numeric_percent": int(bool(terminal.fullmatch(final_line))),
        })
    return {"source": "topics21 CE replay after v2 exclusions and whole-group topic selection",
            "selection_script_sha256": sha(module.read_bytes()), "counts": counts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("train", "words", "free-receipt", "training-receipt", "replay", "exclusions"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    result = audit(bank_rows(args.train, "train"), bank_rows(args.words, "words"),
                   read_pinned(args.free_receipt, "free_receipt"), read_pinned(args.training_receipt, "training_receipt"))
    result["current_ce_replay_percent_surface"] = replay_formats(args.replay, args.exclusions)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
