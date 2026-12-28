"""Reparse exported bilingual prompts, then solve their visible constraints."""

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re

from build import clausal_verdict, minimum_rounds
from score import first_line, read_rows

NAMES = {
    "en": dict(
        bit=r"([A-Z]+) (holds|fails)",
        pair=r"Pair ([12]) has counts (\d+) and (\d+), in that order",
        less=r"([A-Z]+) holds if the first count in pair ([12]) is smaller than the second",
        divisible=r"([A-Z]+) holds if the first count in pair ([12]) is divisible by (\d+)",
        first=r"If (.+), then (.+)",
        last=r"(.+) whenever (.+)",
        join=" and ",
        positive="holds",
        query=r"Does ([A-Z]+) hold\?",
        definition="Each test fails when its arithmetic condition fails",
    ),
    "uk": dict(
        bit=r"([A-Z]+) (істинне|хибне)",
        pair=r"У парі ([12]) підрахунки дали (\d+) і (\d+) у такому порядку",
        less=r"([A-Z]+) істинне, якщо перше число в парі ([12]) менше за друге",
        divisible=r"([A-Z]+) істинне, якщо перше число в парі ([12]) ділиться на (\d+) без остачі",
        first=r"Якщо (.+), то (.+)",
        last=r"(.+) за умови, що (.+)",
        join=" і ",
        positive="істинне",
        query=r"Чи істинне ([A-Z]+)\?",
        definition="Кожне з цих тверджень хибне, якщо відповідна арифметична умова не виконана",
    ),
}
ANSWERS = {"en": ("true", "false", "unknown"), "uk": ("так", "ні", "невідомо")}


def parse(prompt, language):
    grammar = NAMES[language]
    query, = re.findall(grammar["query"], prompt)
    ids = {query: 1}
    numeric, definitions = {}, {}
    facts, rules = [], []
    definition_found = False

    def symbol(code):
        return ids.setdefault(code, len(ids) + 1)

    def lit(sentence):
        code, sign = re.fullmatch(grammar["bit"], sentence).groups()
        value = symbol(code)
        return value if sign == grammar["positive"] else -value

    text, sep, _ = prompt.rpartition("\n")
    if not sep:
        raise ValueError("missing answer instruction line")
    for sentence in text.split(".")[1:]:
        sentence = re.sub(r"^\s*-?\s*", "", sentence).strip()
        if not sentence:
            continue
        if sentence == grammar["definition"]:
            definition_found = True
        elif match := re.fullmatch(grammar["pair"], sentence):
            index, left, right = (int(s) for s in match.groups())
            if index in numeric:
                raise ValueError("duplicate measurement")
            numeric[index] = left, right
        elif match := re.fullmatch(grammar["less"], sentence):
            name, index = match.groups()
            if int(index) in definitions:
                raise ValueError("duplicate arithmetic definition")
            definitions[int(index)] = symbol(name), None
        elif match := re.fullmatch(grammar["divisible"], sentence):
            name, index, divisor = match.groups()
            if int(index) in definitions:
                raise ValueError("duplicate arithmetic definition")
            definitions[int(index)] = symbol(name), int(divisor)
        elif match := re.fullmatch(grammar["first"], sentence):
            body, head = match.groups()
            rules.append((tuple(lit(value) for value in body.split(grammar["join"])), lit(head)))
        elif match := re.fullmatch(grammar["last"], sentence):
            head, body = match.groups()
            rules.append((tuple(lit(value) for value in body.split(grammar["join"])), lit(head)))
        elif re.fullmatch(grammar["bit"], sentence):
            facts.append(lit(sentence))
        else:
            raise ValueError(f"unrecognized constraint: {sentence}")
    if not definition_found or set(numeric) != {1, 2} or set(definitions) != {1, 2}:
        raise ValueError("missing signed arithmetic semantics")
    for index in (1, 2):
        first, second = numeric[index]
        atom, divisor = definitions[index]
        criterion = second - first > 0 if divisor is None else first % divisor == 0
        facts.append(atom if criterion else -atom)
    return facts, rules


def check(prompt, language, expected):
    facts, rules = parse(prompt, language)
    actual = clausal_verdict(facts, rules)
    if ANSWERS[language][actual] != first_line(expected):
        raise ValueError("rendered prompt and exported answer disagree")
    rounds = minimum_rounds(facts, rules)
    determinate = (1 if actual == 0 else -1) if actual != 2 else None
    if determinate is not None and determinate not in rounds:
        raise ValueError("rendered prompt requires non-forward inference")
    if any(-literal in rounds for literal in rounds):
        raise ValueError("contradictory rendered prompt")
    unary = minimum_rounds(facts, [((body[0],), head) for body, head in rules])
    if not {1, -1} <= unary.keys():
        raise ValueError("rendered projection does not conflict")
    return None if determinate is None else rounds[determinate][0]


def audit(data):
    counts = {"train": Counter(), "held": Counter()}
    for row in read_rows(data / "train.jsonl.gz"):
        depth = check(row["prompt"], row["language"], row["response"])
        design_depth = int(row["group_id"].rsplit("-", 2)[1])
        if depth is not None and depth != design_depth:
            raise ValueError("rendered train proof depth mismatch")
        counts["train"].update({"cnf_match": 1, "unary_conflict": 1, "proof_depth_match": 1})
    keys = {row["id"]: row for row in read_rows(data / "held-key.jsonl.gz")}
    for row in read_rows(data / "held-input.jsonl.gz"):
        key = keys.pop(row["id"])
        if check(row["prompt"], key["language"], key["answer"]) != key["proof_depth"]:
            raise ValueError("rendered proof depth mismatch")
        counts["held"].update({"cnf_match": 1, "unary_conflict": 1, "proof_depth_match": 1})
    if keys:
        raise ValueError("scoring key contains unseen prompts")
    return counts


def context_lengths(data, path):
    from tokenizers import Tokenizer

    pin = hashlib.sha256(path.read_bytes()).hexdigest()
    if pin != "5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42":
        raise ValueError("tokenizer pin mismatch")
    tokenizer = Tokenizer.from_file(str(path))
    keys = {row["id"]: row for row in read_rows(data / "held-key.jsonl.gz")}
    strata = defaultdict(list)
    for row in read_rows(data / "held-input.jsonl.gz"):
        item = keys.pop(row["id"])
        name = f"{item['language']}/d{item['design_depth']}/{item['variant']}"
        strata[name].append(len(tokenizer.encode(row["prompt"], add_special_tokens=False).ids))
    if keys:
        raise ValueError("scoring key contains unseen prompts")
    return {
        "tokenizer_sha256": pin,
        "format": "Held raw prompt, without chat template or special tokens.",
        "strata": {name: {"rows": len(values), "min": min(values), "max": max(values),
                          "over_512": sum(length > 512 for length in values),
                          "over_768": sum(length > 768 for length in values)} for name, values in strata.items()},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", default=Path("data"), type=Path)
    parser.add_argument("--tokenizer", type=Path, help="Report context lengths instead of auditing text")
    args = parser.parse_args()
    result = context_lengths(args.data, args.tokenizer) if args.tokenizer else audit(args.data)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
