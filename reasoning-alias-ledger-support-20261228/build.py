"""Build civilian ledger controls for alias resolution and required evidence."""

import argparse
from collections import Counter
import gzip
import hashlib
from itertools import product
import json
from pathlib import Path
import random
import re
import sqlite3

HERE = Path(__file__).resolve().parent
SEED = 75717558
SETTINGS = {
    "train": (
        ("Community workshop payments", "Виплати громадської майстерні"),
        ("Library reimbursement ledger", "Відомість відшкодувань бібліотеки"),
    ),
    "held": (
        ("Museum guide expenses", "Витрати музейних гідів"),
        ("Garden association refunds", "Повернення коштів у садовому товаристві"),
    ),
}
LABELS = {
    "en": {
        "known": "known",
        "ambiguity": "ambiguous alias",
        "no_link": "no active alias",
        "no_amount": "missing amount",
    },
    "uk": {
        "known": "відомо",
        "ambiguity": "неоднозначний псевдонім",
        "no_link": "немає чинного псевдоніма",
        "no_amount": "бракує суми",
    },
}
TARGETS = ("lookup", "sum", "shared", "absent", "unrelated")


def solve(links, entries, alias, wanted):
    owners = {owner for name, owner, live in links if name == alias and live}
    if len(owners) != 1:
        return ("ambiguity" if owners else "no_link"), None, []
    owner = owners.pop()
    selected = [
        (ident, amount)
        for name, slot, ident, amount, live in entries
        if name == owner and slot in wanted and live
    ]
    if len(selected) != len(wanted):
        return "no_amount", None, []
    return (
        "known",
        sum(amount for _, amount in selected),
        sorted(ident for ident, _ in selected),
    )


def render(split, lang, family, links, entries, alias, wanted):
    en = lang == "en"
    title = SETTINGS[split][family][0 if en else 1]
    codes = (
        "Y means active; N means withdrawn."
        if en
        else "Y означає чинний запис, N — відкликаний."
    )
    linkage = [
        (
            f"Alias {name} identifies {owner}. Status {status}."
            if en
            else f"Псевдонім {name} належить {owner}. Стан {status}."
        )
        for name, owner, live in links
        for status in ("Y" if live else "N",)
    ]
    payment = []
    for owner, slot, ident, amount, live in entries:
        status = "Y" if live else "N"
        if split == "train":
            line = (
                f"{ident}: {owner}, payment {slot}, amount {amount}, status {status}."
                if en
                else f"{ident}: {owner}, виплата {slot}, сума {amount}, стан {status}."
            )
        else:
            line = (
                f"For payment {slot} of {owner}, ledger entry {ident} is {status} and lists {amount}."
                if en
                else f"Виплата {slot} для {owner}: {ident}, {status}, сума {amount}."
            )
        payment.append(line)
    rule = (
        "Find an active owner for the alias. If several owners match, report ambiguity. "
        "If none match, report no active alias. If a required payment is missing, report missing amount. "
        "Use known, ambiguous alias, no active alias, or missing amount. Then give amount or - and supporting payment IDs or -, on separate lines. Briefly explain."
        if en
        else "Знайдіть чинного власника псевдоніма. Якщо власників кілька, вкажіть неоднозначність. "
        "Якщо власника немає, вкажіть відсутність чинного псевдоніма. Якщо потрібної виплати немає, вкажіть відсутність суми. "
        "Стани: відомо, неоднозначний псевдонім, немає чинного псевдоніма, бракує суми. Далі окремими рядками подайте суму або риску й ідентифікатори виплат або риску. Коротко поясніть."
    )
    if en:
        query = (
            f"For {alias}, what is the amount of payment {wanted[0]}?"
            if len(wanted) == 1
            else f"For {alias}, what is the total of payments 1 and 2?"
        )
    else:
        query = (
            f"Яка сума виплати {wanted[0]} для {alias}?"
            if len(wanted) == 1
            else f"Яка загальна сума виплат 1 та 2 для {alias}?"
        )
    return "\n".join([title, codes, *linkage, *payment, rule, query])


def parse(prompt, split, lang):
    """Read the visible records into independent SQL relations and answer by joins."""
    _, _, *facts, _, question = prompt.splitlines()
    en = lang == "en"
    link = (
        r"Alias ([A-Z]+) identifies ([A-Z]+)\. Status ([YN])\."
        if en
        else r"Псевдонім ([A-Z]+) належить ([A-Z]+)\. Стан ([YN])\."
    )
    patterns = {
        (
            "train",
            "en",
        ): r"(P\d+): ([A-Z]+), payment (\d), amount (\d+), status ([YN])\.",
        ("train", "uk"): r"(P\d+): ([A-Z]+), виплата (\d), сума (\d+), стан ([YN])\.",
        (
            "held",
            "en",
        ): r"For payment (\d) of ([A-Z]+), ledger entry (P\d+) is ([YN]) and lists (\d+)\.",
        (
            "held",
            "uk",
        ): r"Виплата (\d) для ([A-Z]+): (P\d+), ([YN]), сума (\d+)\.",
    }
    alias = re.search(r"\b[A-Z]{2,}\b", question)[0]
    requested = tuple(map(int, re.findall(r"\d", question)))
    from contextlib import closing

    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(
            "CREATE TABLE links(alias, owner, active); CREATE TABLE payments(owner, slot INTEGER, id, amount INTEGER, active);"
        )
        for fact in facts:
            matched = re.fullmatch(link, fact)
            if matched:
                db.execute("INSERT INTO links VALUES (?, ?, ?)", matched.groups())
                continue
            fields = re.fullmatch(patterns[split, lang], fact).groups()
            if split == "held":
                slot, owner, ident, live, amount = fields
            else:
                ident, owner, slot, amount, live = fields
            db.execute(
                "INSERT INTO payments VALUES (?, ?, ?, ?, ?)",
                (owner, slot, ident, amount, live),
            )
        (n,) = db.execute(
            "SELECT COUNT(DISTINCT owner) FROM links WHERE alias=? AND active='Y'",
            (alias,),
        ).fetchone()
        if n != 1:
            return ("ambiguity" if n else "no_link"), None, []
        matches = db.execute(
            """SELECT id, amount FROM payments WHERE active='Y'
               AND owner IN (SELECT owner FROM links WHERE alias=? AND active='Y')
               AND ((slot=1 AND ?) OR (slot=2 AND ?)) ORDER BY id""",
            (alias, 1 in requested, 2 in requested),
        ).fetchall()
    if len(matches) != len(requested):
        return "no_amount", None, []
    return "known", sum(value for _, value in matches), [ident for ident, _ in matches]


def worlds(split, rng):
    for w in range(48 if split == "train" else 24):
        owners = rng.sample(
            (
                ("AL", "BO", "CY", "DE", "EL", "FI")
                if split == "train"
                else ("GA", "HU", "IV", "JO", "KE", "LU", "ME", "NO")
            ),
            3 if split == "train" else 4,
        )
        codes = rng.sample(
            (
                ("AX", "BE", "CA", "DI", "EM", "FE", "GI", "HO", "IR")
                if split == "train"
                else (
                    "JA",
                    "KO",
                    "LE",
                    "MI",
                    "NU",
                    "OP",
                    "PA",
                    "QU",
                    "RE",
                    "SI",
                    "TO",
                    "VA",
                )
            ),
            2 * len(owners) + 2,
        )
        aliases = [(codes[2 * i], codes[2 * i + 1]) for i in range(len(owners))]
        shared, absent = codes[-2:]
        ordinal = list(range(1, 2 * len(owners) + 1))
        rng.shuffle(ordinal)
        amounts = rng.sample(range(5, 96 if split == "train" else 156), len(ordinal))
        link_order = rng.sample(range(2 * len(owners) + 2), 2 * len(owners) + 2)
        payment_order = rng.sample(range(len(ordinal)), len(ordinal))
        for link_gone, amount_gone in product((False, True), repeat=2):
            links = [
                (alias, owner, True)
                for owner, names in zip(owners, aliases, strict=True)
                for alias in names
            ]
            links.extend(
                ((shared, owners[0], w % 4 != 0), (shared, owners[1], not link_gone))
            )
            raw = [
                (
                    owner,
                    slot,
                    f"P{ordinal[i*2+slot-1]:02d}",
                    amounts[i * 2 + slot - 1],
                    not (i == 0 and slot == 2 and amount_gone),
                )
                for i, owner in enumerate(owners)
                for slot in (1, 2)
            ]
            links = [links[i] for i in link_order]
            entries = [raw[i] for i in payment_order]
            queries = (
                (aliases[0][0], (1,)),
                (aliases[0][0], (1, 2)),
                (shared, (1, 2)),
                (absent, (1, 2)),
                (aliases[-1][1], (1, 2)),
            )
            for lang, (task, (alias, slots)) in product(
                LABELS, zip(TARGETS, queries, strict=True)
            ):
                prompt = render(split, lang, w % 2, links, entries, alias, slots)
                status, value, ids = solve(links, entries, alias, slots)
                if parse(prompt, split, lang) != (status, value, ids):
                    raise ValueError("visible SQL oracle disagrees")
                group = f"alias-ledger-{split}-{w:03d}"
                ident = f"{group}-{lang}-{int(link_gone)}{int(amount_gone)}-{task}"
                key = {
                    "id": ident,
                    "group_id": group,
                    "language": lang,
                    "task": task,
                    "link_withdrawn": link_gone,
                    "amount_withdrawn": amount_gone,
                    "status": status,
                    "amount": value,
                    "support": ids,
                }
                label = LABELS[lang][status]
                if status == "known":
                    terms = " + ".join(
                        str(amount)
                        for _, _, ident, amount, _ in entries
                        if ident in ids
                    )
                    tail = f"{terms} = {value}."
                else:
                    tail = {
                        "en": {
                            "ambiguity": "Two active owners share this alias.",
                            "no_link": "No active link matches this alias.",
                            "no_amount": "A required payment is withdrawn.",
                        },
                        "uk": {
                            "ambiguity": "Цей псевдонім має двох чинних власників.",
                            "no_link": "Чинного зв’язку для цього псевдоніма немає.",
                            "no_amount": "Потрібну виплату відкликано.",
                        },
                    }[lang][status]
                response = f"{label}\n{value if value is not None else '-'}\n{' '.join(ids) or '-'}\n{tail}"
                yield {"id": key["id"], "prompt": prompt}, key, response


def build(out):
    out.mkdir(exist_ok=True, parents=True)
    rows = {"train": [], "held-input": [], "held-key": []}
    census = {}
    rng = random.Random(SEED)
    for split in SETTINGS:
        counts = Counter()
        for prompt, key, response in worlds(split, rng):
            counts[key["status"]] += 1
            if split == "train":
                rows["train"].append(
                    {
                        **prompt,
                        "response": response,
                        "group_id": key["group_id"],
                        "language": key["language"],
                        "topic": "reasoning",
                        "source_family": "alias-ledger-support",
                    }
                )
            else:
                rows["held-input"].append(prompt)
                rows["held-key"].append(key)
        census[split] = counts
    files = {}
    for name, items in rows.items():
        payload = "".join(
            json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in items
        )
        data = gzip.compress(payload.encode(), mtime=0)
        path = out / f"{name}.jsonl.gz"
        path.write_bytes(data)
        files[path.name] = {
            "sha256": hashlib.sha256(data).hexdigest(),
            "rows": len(items),
        }
    manifest = {
        "seed": SEED,
        "license": "CC0-1.0",
        "source": "Original civilian payment ledgers",
        "worlds": {"train": 48, "held": 24},
        "counts": census,
        "files": files,
    }
    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, sort_keys=True, indent=2) + "\n"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=HERE / "data")
    build(p.parse_args().out)
