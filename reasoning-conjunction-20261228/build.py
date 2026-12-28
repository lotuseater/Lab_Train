"""Generate signed conjunction tasks and test the actual first-antecedent projection."""

import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import random
import re
import runpy
import string

ROOT = Path(__file__).resolve().parent
ORACLE = ROOT.parent / "reasoning-proof-panel-20261228" / "oracle.py"
ORACLE_SHA256 = "f561fe77f227b560a6edc520f70cf5ae773013738b9e51d71f3df2be127e7868"
if hashlib.sha256(ORACLE.read_bytes()).hexdigest() != ORACLE_SHA256:
    raise ValueError("chain-baseline oracle source pin mismatch")
_oracle = runpy.run_path(str(ORACLE))
minimum_rounds = _oracle["minimum_rounds"]
clausal_verdict = _oracle["clausal_verdict"]

LANGUAGES = ("en", "uk")
LABELS = ("true", "false", "unknown")
LABEL_TEXT = {"en": ("True", "False", "Unknown"), "uk": ("Так", "Ні", "Невідомо")}
DOMAINS = {
    "library": ("A library counted books on four shelves.", "У бібліотеці порахували книжки на чотирьох полицях."),
    "garden": ("A gardener counted seedlings in four trays.", "У саду порахували сіянці в чотирьох лотках."),
    "studio": ("A pottery studio counted tiles in four crates.", "У гончарній майстерні порахували плитки в чотирьох ящиках."),
}
SHUFFLED_CODES = tuple(string.ascii_uppercase) + tuple(a + b for a in string.ascii_uppercase
                                                      for b in string.ascii_uppercase)
VARIANTS = ("base", "rename", "layout")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def world(rng, depth, held, group_index):
    """Construct separate training and challenge rule families."""
    arithmetic = (2, 3)
    known = [4]
    rules = []
    size = 4

    def fresh():
        nonlocal size
        size += 1
        return size

    g, h = arithmetic
    if held:
        # The query's first antecedents are given in round zero. All long
        # dependencies run through independent secondary/tertiary rails.
        primary_positive, primary_negative = 4, fresh()
        known.append(primary_negative)
        hops = [depth - 1, rng.randrange(depth)]
        if group_index % 2:
            hops.reverse()
        guards = []
        for start, length in zip(arithmetic, hops):
            cursor = start
            for _ in range(length):
                target = fresh()
                rules.extend((((cursor,), target), ((-cursor,), -target)))
                cursor = target
            guards.append(cursor)
        if (group_index // 2) % 2:
            guards.reverse()
        rules.extend((((primary_positive, *guards), 1),
                      ((primary_negative, *(-value for value in guards)), -1)))
        slots = (3, 2) if (group_index // 2) % 2 else (2, 3)
        family = "parallel_signed_join" if depth > 1 else "distinct_anchor_join"
    elif depth == 1:
        guards = [g, h]
        if group_index % 2:
            guards.reverse()
        rules.extend((((4, *guards), 1), ((4, *(-value for value in guards)), -1)))
        slots = (3, 2) if group_index % 2 else (2, 3)
        family = "shared_anchor_join"
    else:
        primary = 4
        for _ in range(depth - 2):
            target = fresh()
            rules.append(((primary,), target))
            primary = target
        if group_index % 2:
            g, h = h, g
        raised, lowered = fresh(), fresh()
        rules.extend((((primary, g), raised), ((primary, -g), lowered)))
        # This known publication condition is held fixed. Both varying
        # measurements remain necessary, one at each stage of the proof.
        permit = fresh()
        known.append(permit)
        h_slot = 3 if (group_index // 2) % 2 else 2
        if h_slot == 3:
            rules.extend((((raised, permit, h), 1), ((lowered, permit, -h), -1)))
        else:
            rules.extend((((raised, h, permit), 1), ((lowered, -h, permit), -1)))
        slots = (h_slot, 2) if group_index % 2 else (2, h_slot)
        family = "serial_signed_guards"

    distractor = fresh()
    rules.append(((distractor,), fresh()))
    if rng.randrange(2):
        rules.append(((known[0],), -fresh()))
    rng.shuffle(rules)
    rng.shuffle(known)
    return rules, known, slots, family, size


def readings(rng, held):
    """Each base pair makes its comparison true; swapping makes it false."""
    if held:
        divisor = rng.choice((2, 3, 4, 5))
        first = divisor * rng.randint(2, 8)
        off = rng.choice([n for n in range(3, 46) if n % divisor])
        return (first, off), divisor
    first = rng.randint(2, 30)
    return (first, first + rng.randint(1, 14)), None


def truth(pair, divisor):
    # This evaluates the fact as described in the bilingual prompt.
    return pair[0] < pair[1] if divisor is None else divmod(pair[0], divisor)[1] == 0


def mask(rounds):
    return tuple(value for value in (1, -1) if value in rounds)


def projection(rules, slots):
    return [(tuple(value for i, value in enumerate(body, 1) if i in slots), head)
            for body, head in rules]


def states(rng, rules, known, specs, depth, slots):
    mixed = rng.choice(((True, False), (False, True)))
    variants = [(True, True), (False, False), mixed]
    rng.shuffle(variants)
    results = []
    for wanted in variants:
        ordered = [pair if positive else pair[::-1] for positive, (pair, _) in zip(wanted, specs)]
        arithmetic = tuple(atom if truth(pair, divisor) else -atom
                           for atom, pair, (_, divisor) in zip((2, 3), ordered, specs))
        if tuple(value > 0 for value in arithmetic) != wanted:
            raise ValueError("swapping a reading failed to change the arithmetic guard")
        facts = [*known, *arithmetic]
        rounds = minimum_rounds(facts, rules)
        if any(-value in rounds for value in rounds):
            raise ValueError("contradictory full world")
        answer = 0 if 1 in rounds else 1 if -1 in rounds else 2
        expected = 0 if all(wanted) else 1 if not any(wanted) else 2
        if answer != expected or answer != clausal_verdict(facts, rules):
            raise ValueError("full and independent CNF verdict mismatch")
        if answer != 2 and rounds[1 if answer == 0 else -1][0] != depth:
            raise ValueError("incorrect minimum conjunctive proof depth")
        unary = mask(minimum_rounds(facts, projection(rules, {1})))
        omissions = {i: mask(minimum_rounds(facts, projection(rules, {1, 2, 3} - {i}))) for i in (2, 3)}
        results.append({"answer": answer, "ordered": ordered, "facts": facts, "rounds": rounds,
                        "unary": unary, "omissions": omissions})

    unknown = next(item for item in results if item["answer"] == 2)
    for item in results:
        if item is unknown:
            continue
        changed = [i for i in range(2) if item["ordered"][i] != unknown["ordered"][i]]
        if len(changed) != 1:
            raise ValueError("a decisive contrast must change one ordered fact")
        changed_slot = slots[changed[0]]
        if item["omissions"][changed_slot] != unknown["omissions"][changed_slot]:
            raise ValueError("dropping the decisive position must erase the pair contrast")
        item["changed_slot"] = changed_slot
        item["changed_measurement"] = changed[0]
    if {item["unary"] for item in results} != {(1, -1)}:
        raise ValueError("unary signed query masks must match and conflict in all three cases")
    return results


def bit(language, value, codes):
    code = codes[abs(value)]
    if language == "en":
        return f"{code} holds" if value > 0 else f"{code} fails"
    return f"{code} істинне" if value > 0 else f"{code} хибне"


def render(language, domain, codes, rules, known, specs, ordered, layout):
    en = language == "en"
    held = specs[0][1] is not None
    calculations = []
    facts = []
    for index, ((first, second), (_, divisor)) in enumerate(zip(ordered, specs), 1):
        code = codes[index + 1]
        if en:
            facts.append(f"Pair {index} has counts {first} and {second}, in that order.")
            if held:
                calculations.append(f"{code} holds if the first count in pair {index} is divisible by {divisor}.")
            else:
                calculations.append(f"{code} holds if the first count in pair {index} is smaller than the second.")
        else:
            facts.append(f"У парі {index} підрахунки дали {first} і {second} у такому порядку.")
            if held:
                calculations.append(f"{code} істинне, якщо перше число в парі {index} ділиться на {divisor} без остачі.")
            else:
                calculations.append(f"{code} істинне, якщо перше число в парі {index} менше за друге.")

    definition = ("Each test fails when its arithmetic condition fails." if en
                  else "Кожне з цих тверджень хибне, якщо відповідна арифметична умова не виконана.")
    known_text = [bit(language, value, codes) + "." for value in known]
    clauses = []
    for body, head in rules:
        antecedents = (" and " if en else " і ").join(bit(language, value, codes) for value in body)
        conclusion = bit(language, head, codes)
        if en:
            clauses.append(f"{conclusion} whenever {antecedents}." if held else f"If {antecedents}, then {conclusion}.")
        else:
            clauses.append(f"{conclusion} за умови, що {antecedents}." if held else f"Якщо {antecedents}, то {conclusion}.")
    query = (f"Does {codes[1]} hold? Answer True if it follows, False if its negation follows, or Unknown otherwise."
             if en else f"Чи істинне {codes[1]}? Відповідайте «Так», якщо це випливає, «Ні», якщо випливає заперечення, "
             "або «Невідомо» в решті випадків.")
    title = DOMAINS[domain][0 if en else 1]
    if layout:
        return "\n\n".join((title, "\n".join(f"- {line}" for line in reversed(clauses)),
                             "\n".join(f"- {line}" for line in (*calculations, definition, *known_text)),
                             "\n".join(f"- {line}" for line in facts), query))
    return "\n".join((title, *facts, " ".join((*calculations, definition)), " ".join(known_text),
                      " ".join(clauses), query))


def explanation(language, codes, result):
    answer = result["answer"]
    rounds = result["rounds"]
    facts = result["facts"]
    en = language == "en"
    measured = ", ".join(bit(language, value, codes) for value in facts[-2:])
    lines = [LABEL_TEXT[language][answer],
             f"The numerical tests give {measured}." if en else f"Арифметичні перевірки дають такий результат: {measured}."]
    if answer == 2:
        lines.append(f"The rules derive neither {codes[1]} nor its negation." if en
                     else f"За цими правилами не випливає ані {codes[1]}, ані його заперечення.")
        return "\n".join(lines)

    used = set()

    def collect(value):
        if value in used or rounds[value][0] == 0:
            return
        used.add(value)
        for parent in rounds[value][1]:
            collect(parent)
        body = (" and " if en else " і ").join(bit(language, p, codes) for p in rounds[value][1])
        conclusion = bit(language, value, codes)
        lines.append(f"From {body}, infer that {conclusion}." if en else f"З умов «{body}» випливає, що {conclusion}.")

    collect(1 if answer == 0 else -1)
    return "\n".join(lines)


def word_bag(prompt):
    return Counter(re.findall(r"[^\W_]+", prompt.casefold()))


def groups(split, count, seed):
    held = split == "held"
    for depth in range(1, 7):
        for domain in DOMAINS:
            for index in range(count):
                group = f"conjunction28-{split}-{domain}-{depth}-{index:04}"
                rng = random.Random(int(digest(f"{seed}/{group}".encode()), 16))
                rules, known, slots, family, size = world(rng, depth, held, index)
                specs = [readings(rng, held) for _ in range(2)]
                solved = states(rng, rules, known, specs, depth, slots)
                identifiers = rng.sample(SHUFFLED_CODES, size * 2)
                codes = dict(enumerate(identifiers[:size], 1))
                renamed = dict(enumerate(identifiers[size:], 1))
                rows = []
                for language in LANGUAGES:
                    for variant in VARIANTS if held else VARIANTS[:1]:
                        names = renamed if variant == "rename" else codes
                        prompts = [render(language, domain, names, rules, known, specs, item["ordered"],
                                          variant == "layout") for item in solved]
                        if len(set(prompts)) != 3 or any(word_bag(p) != word_bag(prompts[0]) for p in prompts):
                            raise ValueError("matched prompts must be distinct and have identical word bags")
                        unknown = next(p for p, state in zip(prompts, solved) if state["answer"] == 2)
                        for case, (prompt, item) in enumerate(zip(prompts, solved)):
                            answer = item["answer"]
                            if answer != 2:
                                changed = [(a, b) for a, b in zip(prompt.splitlines(), unknown.splitlines()) if a != b]
                                cue = f"Pair {item['changed_measurement'] + 1}" if language == "en" else f"У парі {item['changed_measurement'] + 1}"
                                if len(changed) != 1 or any(cue not in line for line in changed[0]):
                                    raise ValueError("decisive pair must edit just the visible arithmetic fact line")
                            key = {"id": f"{group}-{variant}-{language}-{case}", "group_id": group, "case": case,
                                   "variant": variant, "language": language, "domain": domain, "family": family,
                                   "design_depth": depth, "proof_depth": depth if answer != 2 else None,
                                   "answer": LABEL_TEXT[language][answer], "label": LABELS[answer],
                                   "changed_slot_vs_unknown": item.get("changed_slot")}
                            rows.append((key, prompt, explanation(language, names, item)))
                yield solved, rows


def write_stream(out, filename, rows):
    raw = b"".join((json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n").encode() for row in rows)
    path = out / filename
    with path.open("wb") as file:
        with gzip.GzipFile(filename="", mode="wb", fileobj=file, mtime=0) as archive:
            archive.write(raw)
    return {"rows": len(rows), "sha256_uncompressed": digest(raw), "sha256_gzip": digest(path.read_bytes())}


def build(out, seed, train, held):
    out.mkdir(parents=True, exist_ok=True)
    files, audits, seen = {}, {}, set()
    for split, count in (("train", train), ("held", held)):
        prompts, keys = [], []
        metrics = Counter()
        strata = {}
        families = set()
        for solved, rows in groups(split, count, seed):
            metrics["groups"] += 1
            metrics["typed_cases"] += 3
            metrics["typed_decisive_pairs"] += 2
            metrics["full_correct_typed"] += 3
            metrics["unary_conflict_typed"] += 3
            metrics["unary_right_if_conflict_means_unknown_typed"] += 1
            metrics["max_right_with_fixed_unary_label_typed"] += 1
            metrics["unary_complete_triplets_typed"] += 0
            metrics["decisive_pairs_erased_by_removing_the_changed_slot_typed"] += 2
            for item in solved:
                if "changed_slot" in item:
                    metrics[f"typed_pairs_changed_slot_{item['changed_slot']}"] += 1
            for key, prompt, response in rows:
                fingerprint = " ".join(prompt.casefold().split())
                if fingerprint in seen:
                    raise ValueError(f"duplicate prompt: {key['id']}")
                seen.add(fingerprint)
                keys.append(key)
                families.add(key["family"])
                # The projection is the same contradictory mask on all variants.
                metrics["input_rows"] += 1
                metrics["full_correct_rows"] += 1
                metrics["unary_conflict_rows"] += 1
                unknown = int(key["label"] == "unknown")
                metrics["unary_right_if_conflict_means_unknown_rows"] += unknown
                cell = strata.setdefault(key["design_depth"], Counter())
                cell.update({"rows": 1, "unary_conflict": 1, "unary_right_if_conflict_means_unknown": unknown})
                if split == "train":
                    prompts.append({field: key[field] for field in ("id", "group_id", "language", "domain")}
                                   | {"prompt": prompt, "response": response})
                else:
                    prompts.append({"id": key["id"], "prompt": prompt})
        if split == "train":
            files["train.jsonl.gz"] = write_stream(out, "train.jsonl.gz", prompts)
        else:
            files["held-input.jsonl.gz"] = write_stream(out, "held-input.jsonl.gz", prompts)
            files["held-key.jsonl.gz"] = write_stream(out, "held-key.jsonl.gz", keys)
        audits[split] = {"totals": metrics, "by_design_depth": strata, "semantic_families": sorted(families)}
    if not set(audits["train"]["semantic_families"]).isdisjoint(audits["held"]["semantic_families"]):
        raise ValueError("split family overlap")
    manifest = {
        "schema": "lab_train.essential_conjunction.v1",
        "licence": "CC0-1.0",
        "provenance": "Original bilingual templates authored in Codex and deterministic civilian arithmetic worlds.",
        "seed": seed,
        "groups_per_depth_domain": {"train": train, "held": held},
        "source_sha256": {"build.py": digest(Path(__file__).read_bytes()),
                          "../reasoning-proof-panel-20261228/oracle.py": ORACLE_SHA256},
        "files": files,
        "audits": audits,
    }
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--seed", type=int, default=2026122802)
    parser.add_argument("--train", type=int, default=54, help="Train groups per depth and domain")
    parser.add_argument("--held", type=int, default=12, help="Held groups per depth and domain")
    args = parser.parse_args()
    if min(args.train, args.held) < 1:
        parser.error("group counts must be positive")
    build(args.out, args.seed, args.train, args.held)


if __name__ == "__main__":
    main()
