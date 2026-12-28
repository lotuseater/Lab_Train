"""Reparse rendered arithmetic and graph clauses and verify released labels."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re

from build import clausal_verdict, collapse_bound, feature_vectors, minimum_rounds
from score import first_line, read

CODE = r"[A-Z][0-9]{2}"
GRAMMAR = {
    "en": {
        "pair": r"Pair ([12]): (\d+), (\d+)\.",
        "define": rf"For pair ([12]), exactly one label holds\. ({CODE}) holds when "
                  rf"(?:the first count is smaller|the first count is divisible by (\d+))\. Otherwise ({CODE}) holds\.",
        "spare": r"Spare counts: \d+, \d+\.",
        "literal": rf"({CODE}) (holds|fails)",
        "positive": "holds",
        "first": r"If (.+), then (.+)",
        "last": r"(.+) whenever (.+)",
        "and": " and ",
        "query": rf"Does ({CODE}) hold\?",
        "answers": ("true", "false", "unknown"),
    },
    "uk": {
        "pair": r"Пара ([12]): (\d+), (\d+)\.",
        "define": rf"У парі ([12]) істинна рівно одна позначена умова\. ({CODE}) істинне, якщо "
                  rf"(?:перше число менше|перше число ділиться на (\d+) без остачі)\. Інакше ({CODE}) істинне\.",
        "spare": r"Додаткові числа: \d+, \d+\.",
        "literal": rf"({CODE}) (істинне|хибне)",
        "positive": "істинне",
        "first": r"Якщо (.+), то (.+)",
        "last": r"(.+) за умови, що (.+)",
        "and": " і ",
        "query": rf"Чи істинне ({CODE})\?",
        "answers": ("так", "ні", "невідомо"),
    },
}


def parse(prompt, language):
    grammar = GRAMMAR[language]
    evidence, graph, question = prompt.split("\n\n")
    match = re.match(grammar["query"], question)
    if match is None:
        raise ValueError("missing query")
    identifiers = {match[1]: 1}

    def identifier(code):
        return identifiers.setdefault(code, len(identifiers) + 1)

    def lit(text):
        name, sign = re.fullmatch(grammar["literal"], text).groups()
        position = identifier(name)
        return position if sign == grammar["positive"] else -position

    facts, rules = [], []
    observed = {}
    for line in evidence.splitlines()[1:]:
        if match := re.fullmatch(grammar["pair"], line):
            index, left, right = match.groups()
            if index in observed:
                raise ValueError("duplicate measurement")
            observed[index] = int(left), int(right)
        elif match := re.fullmatch(grammar["define"], line):
            index, on, divisor, off = match.groups()
            a, b = observed.pop(index)
            positive = a - b < 0 if divisor is None else (a // int(divisor)) * int(divisor) == a
            signs = identifier(on), identifier(off)
            facts.extend((signs[0], -signs[1]) if positive else (-signs[0], signs[1]))
        elif re.fullmatch(grammar["spare"], line) is None:
            facts.append(lit(line.removesuffix(".")))
    if observed:
        raise ValueError("measurement lacked a definition")
    for raw in graph.split("."):
        text = raw.strip().removeprefix("- ").strip()
        if not text:
            continue
        if match := re.fullmatch(grammar["first"], text):
            body, head = match.groups()
        elif match := re.fullmatch(grammar["last"], text):
            head, body = match.groups()
        else:
            raise ValueError(f"unparsed rule: {text}")
        rules.append((tuple(lit(part) for part in body.split(grammar["and"])), lit(head)))
    return facts, rules, (evidence, question)


def audit(directory):
    result = {}
    for split in ("train", "held"):
        stats, vectors, first_graphs = Counter(), defaultdict(dict), {}
        keys = {key["id"]: key for key in read(directory / "held-key.jsonl.gz")} if split == "held" else {}
        input_name = "train.jsonl.gz" if split == "train" else "held-input.jsonl.gz"
        for row in read(directory / input_name):
            key = keys.pop(row["id"]) if split == "held" else row
            language = key["language"]
            facts, rules, evidence = parse(row["prompt"], language)
            verdict = clausal_verdict(facts, rules)
            answer = GRAMMAR[language]["answers"][verdict]
            if answer != first_line(key["answer"] if split == "held" else row["response"]):
                raise ValueError("text oracle does not match exported verdict")
            rounds = minimum_rounds(facts, rules)
            depth = None if verdict == 2 else rounds[1 if verdict == 0 else -1][0]
            expected = key.get("proof_depth") if split == "held" else (
                int(key["group_id"].rsplit("-", 2)[1]) if verdict != 2 else None
            )
            if depth != expected:
                raise ValueError("text oracle does not match exported proof depth")
            # Rendered identifiers can acquire different numeric IDs when a
            # moved operand is encountered sooner. Compare actual visible codes.
            clauses = row["prompt"].split("\n\n")[1]
            first_graph = []
            grammar = GRAMMAR[language]
            for raw in clauses.split("."):
                text = raw.strip().removeprefix("- ").strip()
                if not text:
                    continue
                if match := re.fullmatch(grammar["first"], text):
                    body, head = match.groups()
                else:
                    head, body = re.fullmatch(grammar["last"], text).groups()
                first_graph.append((body.split(grammar["and"])[0], head))
            group = key["group_id"], language, key.get("variant", "base")
            if first_graphs.setdefault(group, first_graph) != first_graph:
                raise ValueError("rendered first-antecedent topology changed")
            unary = minimum_rounds(facts, [((body[0],), head) for body, head in rules])
            if not {1, -1} <= unary.keys():
                raise ValueError("first-only readback did not conflict")
            stats.update({"cnf_match": 1, "depth_match": 1, "unary_conflict": 1})
            for name, feature in feature_vectors(row["prompt"], evidence).items():
                cell = (key["group_id"], language, key.get("variant", "base"), feature)
                vectors[name].setdefault(cell, Counter())[answer] += 1
        if keys:
            raise ValueError("held key contains unseen IDs")
        result[split] = {"rows": stats, "shortcut_ceilings": collapse_bound(vectors)}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data"))
    args = parser.parse_args()
    print(json.dumps(audit(args.data), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
