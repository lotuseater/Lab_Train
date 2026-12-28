"""Cross requested payment number with alias and withdrawal evidence."""

import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import importlib.util
from itertools import product
import json
from pathlib import Path
import random

HERE = Path(__file__).resolve().parent
SEED = 75877596
AXES = ("slot", "link", "amount")
ROLES = ("personal", "shared", "unrelated", "absent")
SPLIT_WORLDS = {"train": 24, "held": 12}
NAMES = {
    "train": ("AM AN AP AR AS AT", "JA JB JC JD JE JF JG JH JJ JK"),
    "held": ("OM ON OQ OS OT OV", "UA UB UC UD UE UF UG UH UJ UK"),
}
SETTINGS = {
    "train": (
        ("Neighbourhood theatre expense ledger", "Відомість витрат районного театру"),
        (
            "Rainwater association reimbursement records",
            "Відомість відшкодувань товариства зі збору дощової води",
        ),
    ),
    "held": (
        ("Repair café reimbursements", "Відшкодування витрат ремонтної майстерні"),
        ("Local seed exchange accounts", "Облік витрат місцевого обміну насінням"),
    ),
}
INSTRUCTIONS = {
    "en": "Resolve the alias using only active links and take exactly the payment number asked for. "
    "First line: known, ambiguous alias, no active alias, or missing amount. "
    "Second line: amount or -. Third line: payment ID or -. Give a short reason.",
    "uk": "Знайдіть власника за чинними зв’язками й виберіть виплату саме з указаним номером. "
    "У першому рядку напишіть: відомо, неоднозначний псевдонім, немає чинного псевдоніма або бракує суми. "
    "У другому рядку вкажіть суму або риску, у третьому — ідентифікатор виплати або риску. Стисло поясніть.",
}


def load_parent():
    spec = importlib.util.spec_from_file_location(
        "alias_ledger_parent",
        HERE.parent / "reasoning-alias-ledger-support-20261228/build.py",
    )
    parent = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(parent)
    return parent


BASE = load_parent()


def sample(split, rng):
    names, codes = (x.split() for x in NAMES[split])
    n = 3 if split == "train" else 4
    owners = rng.sample(names, n)
    aliases = rng.sample(codes, 2 * n + 2)
    ids = rng.sample(range(10, 98), 2 * n)
    amounts = rng.sample(range(11, 120), 2 * n)
    links = [
        (alias, owner, True)
        for owner, pair in zip(
            owners, zip(aliases[:-2:2], aliases[1:-2:2], strict=True), strict=True
        )
        for alias in pair
    ]
    entries = [
        (owner, slot, f"P{ids[i*2+slot-1]}", amounts[i * 2 + slot - 1], True)
        for i, owner in enumerate(owners)
        for slot in (1, 2)
    ]
    return owners, aliases, links, entries


def prompt_for(split, lang, world, links, entries, alias, slot):
    lines = BASE.render(
        split, lang, world % 2, links, entries, alias, (slot,)
    ).splitlines()
    lines[0] = SETTINGS[split][world % 2][0 if lang == "en" else 1]
    lines[-2] = INSTRUCTIONS[lang]
    return "\n".join(lines)


def frozen_rows(split, rng):
    for w in range(SPLIT_WORLDS[split]):
        owners, aliases, base_links, base_entries = sample(split, rng)
        shared, absent = aliases[-2:]
        both_owners = w % 3 != 0
        link_order = rng.sample(range(len(base_links) + 2), len(base_links) + 2)
        payment_order = rng.sample(range(len(base_entries)), len(base_entries))
        queries = dict(
            zip(ROLES, (aliases[0], shared, aliases[-3], absent), strict=True)
        )
        group = f"alias-slot-{split}-{w:03d}"
        for link_down, payment_down in product((False, True), (0, 1, 2)):
            all_links = [
                *base_links,
                (shared, owners[0], both_owners or not link_down),
                (shared, owners[1], both_owners and not link_down),
            ]
            links = [all_links[i] for i in link_order]
            entries = [
                (
                    owner,
                    slot,
                    ident,
                    amount,
                    not (owner == owners[0] and slot == payment_down),
                )
                for owner, slot, ident, amount, _ in (
                    base_entries[i] for i in payment_order
                )
            ]
            for lang, (role, alias), slot in product(
                BASE.LABELS, queries.items(), (1, 2)
            ):
                prompt = prompt_for(split, lang, w, links, entries, alias, slot)
                gold = BASE.solve(links, entries, alias, (slot,))
                if BASE.parse(prompt, split, lang) != gold:
                    raise ValueError("independent visible SQL oracle disagrees")
                ident = f"{group}-{lang}-{int(link_down)}{payment_down}-{role}-{slot}"
                status, amount, support = gold
                key = {
                    "id": ident,
                    "group_id": group,
                    "language": lang,
                    "role": role,
                    "slot": slot,
                    "link_withdrawn": link_down,
                    "withdrawn_slot": payment_down,
                    "status": status,
                    "amount": amount,
                    "support": support,
                }
                label = BASE.LABELS[lang][status]
                tail = (
                    {
                        "known": "The requested payment is active under the resolved owner.",
                        "ambiguity": "Two active owners share the alias.",
                        "no_link": "No active link matches the alias.",
                        "no_amount": "The requested payment has been withdrawn.",
                    }
                    if lang == "en"
                    else {
                        "known": "Потрібна виплата чинна й належить визначеному власнику.",
                        "ambiguity": "Цей псевдонім має двох чинних власників.",
                        "no_link": "Чинного зв’язку для псевдоніма немає.",
                        "no_amount": "Потрібну виплату відкликано.",
                    }
                )[status]
                response = f"{label}\n{amount if amount is not None else '-'}\n{' '.join(support) or '-'}\n{tail}"
                yield {"id": ident, "prompt": prompt}, key, response


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    exports = defaultdict(list)
    counts = defaultdict(Counter)
    rng = random.Random(SEED)
    for split in SPLIT_WORLDS:
        for row, key, response in frozen_rows(split, rng):
            counts[split][key["status"]] += 1
            if split == "train":
                exports["train"].append(
                    {
                        **row,
                        "response": response,
                        "group_id": key["group_id"],
                        "language": key["language"],
                        "topic": "reasoning",
                        "source_family": "alias-slot-control",
                    }
                )
            else:
                exports["held-input"].append(row)
                exports["held-key"].append(key)
    files = {}
    for name, rows in exports.items():
        data = gzip.compress(
            "".join(
                json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n"
                for row in rows
            ).encode(),
            mtime=0,
        )
        filename = f"{name}.jsonl.gz"
        (out / filename).write_bytes(data)
        files[filename] = {
            "rows": len(rows),
            "sha256": hashlib.sha256(data).hexdigest(),
        }
    manifest = {
        "license": "CC0-1.0",
        "source": "Original civilian expense ledgers",
        "seed": SEED,
        "worlds": SPLIT_WORLDS,
        "counts": counts,
        "files": files,
    }
    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE / "data")
    build(parser.parse_args().out)
