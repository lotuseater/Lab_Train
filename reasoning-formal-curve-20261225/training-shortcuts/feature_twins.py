"""Build train-only one-edit logic twins that preserve audited count features."""

import argparse
from collections import Counter
import json
from pathlib import Path
import random

from audit import HERE, load
from feature_audit import (FEATURES, ROOT, bucket_depth, correlate, feature_row,
                           logic_parts, pearson, w72_rows)

FILLER = (
    "methodical", "diligent", "inventive", "generous", "observant", "discreet",
    "versatile", "resourceful", "deliberate", "reflective", "articulate", "punctual",
    "meticulous", "cooperative", "courteous", "spirited", "practical", "supportive",
    "unhurried", "enthusiastic", "considerate", "resilient", "genuine", "optimistic",
)
SEED = 10307
PER_CELL = 24


def render_pair(module, forms, source, slot_index, field, alternate, depth):
    original = source["statements"]
    who = source["question"][1]["who"]
    trait = source["question"][1]["trait"]
    slot, args = original[slot_index]
    changed = list(original)
    changed[slot_index] = [slot, dict(args, **{field: alternate})]
    for records in (original, changed):
        _, _, rules = logic_parts(dict(source, statements=records))
        keys = {(*sorted(premises), conclusion) for premises, conclusion, _ in rules}
        if len(keys) != len(rules) or any(conclusion in premises or len(set(premises)) != len(premises)
                                          for premises, conclusion, _ in rules):
            return None
    if module.verdict(changed, who, trait) != "unknown":
        return None
    original_depth = feature_row(source)["forward_closure_depth"]
    taken = {value for _, attrs in original for value in attrs.values()} | {alternate, trait, who}
    padding = [word for word in FILLER if word not in taken]
    if len(padding) <= original_depth:
        return None

    base_text = module.base_sentences(source)
    meta = source["wording"]["templates"]
    option = forms[slot][meta[slot_index][1]]
    edited_text = module.sentence(option["text"], changed[slot_index][1])
    question_text = source["prompt"].splitlines()[-2]
    source_world = f"w72/{source['seed']}/{source['split']}/{source['index']}"
    group = source_world + "/feature-twin"

    def render(length):
        extra = (
            [["r_fact", {"who": who, "trait": padding[0]}]]
            + [["r_if", {"trait": a, "trait2": b}] for a, b in zip(padding, padding[1:length+1])]
            if length else []
        )
        extra_forms = [forms[s][min(forms[s])] for s, _ in extra]
        extra_text = [module.sentence(form["text"], fields)
                      for (_, fields), form in zip(extra, extra_forms, strict=True)]
        extra_meta = [[s, form["index"], form["axis"]] for (s, _), form in zip(extra, extra_forms, strict=True)]
        output = []
        for records, texts, answer, variant in (
            (original, base_text, source["answer"], "source"),
            (changed, [*base_text[:slot_index], edited_text, *base_text[slot_index+1:]], "unknown", "edited"),
        ):
            full = [*records, *extra]
            row = module.materialize(source_world, group, f"feature-{variant}", full, texts + extra_text,
                                     source["question"], question_text,
                                     [*meta[:-1], *extra_meta, meta[-1]], answer, ())
            if module.verdict(full, who, trait) != answer:
                return None
            if bucket_depth({k: v for k, v in row.items() if k != "depth"}) != depth:
                return None
            row.update(depth=depth, depth_kind="structural", source_index=source["index"],
                       shared_padding_rules=length, edit_statement=slot_index, edit_field=field)
            output.append(row)
        return output if feature_row(output[0]) == feature_row(output[1]) else None

    return render(0) or render(original_depth)


def fresh_depth_one(module, forms, rng, index, gold):
    # Native validation rules out the original single-step templates with
    # opposed implications. Make an independent single-step example instead.
    names = ("Amira", "Tomas", "Iryna", "Lena", "Marta", "Samir", "Nora", "Taras")
    who, other = rng.sample(names, 2)
    premise, alternate, goal, spare = rng.sample(FILLER, 4)
    records = [
        ["r_fact", {"who": who, "trait": premise}],
        ["r_fact", {"who": other, "trait": alternate}],
        ["r_if" if gold == "true" else "r_ifnot", {"trait": premise, "trait2": goal}],
        ["r_if", {"trait": premise, "trait2": spare}],
    ]
    ask = ["q_logic", {"who": who, "trait": goal}]
    templates, text = [], []
    for slot, fields in (*records, ask):
        form = rng.choice(list(forms[slot].values()))
        templates.append([slot, form["index"], form["axis"]])
        text.append(module.sentence(form["text"], fields))
    initial = module.materialize("fresh", "fresh", "feature-seed", records, text[:-1],
                                 ask, text[-1], templates, gold, ())
    initial.update(seed=SEED, split="feature-fresh-train", index=index)
    return render_pair(module, forms, initial, 2, "trait", alternate, 1)



def build(out):
    module = load("w72-tollens")
    path = ROOT / "w72/WORDINGS.json"
    if module.sha(path) != module.PINS["WORDINGS.json"]:
        raise ValueError("changed wording inventory")
    forms = {s: {option["index"]: option for option in entry["taught"]}
             for s, entry in json.loads(path.read_text())["templates"].items()}
    original = w72_rows(module, "train")
    rng = random.Random(SEED)
    rng.shuffle(original)
    census, rows = Counter(), []
    for row in original:
        label = row["answer"]
        depth = bucket_depth(row)
        cell = f"depth-{depth}/{label}"
        if label == "unknown" or not 2 <= depth <= 5 or census[cell] >= PER_CELL:
            continue
        who, asked = (row["question"][1][f] for f in ("who", "trait"))
        if module.verdict(row["statements"], who, asked) != label:
            continue
        # Reuse traits already present in this source world. A fixed unseen
        # replacement word would itself become a new shortcut.
        alternates = sorted({name for _, fields in row["statements"] for key, name in fields.items()
                             if key.startswith("trait") and name != asked})
        rng.shuffle(alternates)
        twin = None
        for index, (slot, fields) in enumerate(row["statements"]):
            if slot in ("r_fact", "r_not"):
                continue
            for field in ("trait", "trait2") if slot == "r_and" else ("trait",):
                if fields[field] != asked:
                    for alternate in alternates:
                        if alternate in fields.values():
                            continue
                        twin = render_pair(module, forms, row, index, field, alternate, depth)
                        if twin:
                            break
                if twin:
                    break
            if twin:
                break
        if twin:
            census[cell] += 1
            rows.extend(twin)
    for label in ("true", "false"):
        for i in range(PER_CELL):
            twin = fresh_depth_one(module, forms, rng, i + (PER_CELL if label == "false" else 0), label)
            if not twin:
                raise ValueError("could not construct a fresh depth-1 twin")
            rows.extend(twin)
            census[f"depth-1/{label}"] += 1
    if len(census) != 10 or min(census.values()) != PER_CELL:
        raise ValueError(f"incomplete depth/label cells: {census}")
    held = w72_rows(module, "held_all")
    held_worlds = {f"w72/{r['seed']}/{r['split']}/{r['index']}" for r in held}
    held_prompts = {r["prompt"] for r in held}
    if any(r["world_id"] in held_worlds or r["prompt"] in held_prompts for r in rows):
        raise ValueError("held sources overlap twin training data")
    out.mkdir(exist_ok=True, parents=True)
    file = "feature-twins-train.jsonl.gz"
    suffix_summary = {feature: pearson([feature_row(r)[feature] for r in rows],
                                      [int(r["answer"] != "unknown") for r in rows])
                      for feature in FEATURES}
    receipt = dict(license="CC0-1.0", split="train-only", seed=SEED, pairs_by_cell=census,
                   padded_pairs=sum(r["shared_padding_rules"] > 0 for r in rows[::2]),
                   files={file: module.write(out / file, rows)}, feature_audit=correlate(rows),
                   pooled_settled_vs_unknown_pearson=suffix_summary)
    (out / "FEATURE-TWINS.json").write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=HERE / "data")
    build(cli.parse_args().out)
