"""Cross irrelevant alias fanout, new payments and duplicate publication."""

import argparse
from collections import Counter, defaultdict
from contextlib import closing
import gzip
import hashlib
from itertools import product
import json
from pathlib import Path
import re
import sqlite3

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / "reasoning-alias-ledger-support-20261228" / "data"
FANOUT = (0, 4, 16, 64)
PARENT_MANIFEST_SHA = "ee342de1433ff415a6ddb8bef9b06d98ba9a4e43dffd4dbd2ad834cc2ef2ac5d"
EXTRA = "P99"
LINKS = {
    "en": r"Alias ([A-Z]+) identifies ([A-Z]+)\. Status ([YN])\.",
    "uk": r"Псевдонім ([A-Z]+) належить ([A-Z]+)\. Стан ([YN])\.",
}
PAYMENTS = {
    "en": r"For payment (\d) of ([A-Z]+), ledger entry (P\d+) is ([YN]) and lists (\d+)\.",
    "uk": r"Виплата (\d) для ([A-Z]+): (P\d+), ([YN]), сума (\d+)\.",
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


def records(facts, lang):
    links, payments = [], []
    for fact in facts:
        match = re.fullmatch(LINKS[lang], fact)
        if match:
            links.append(match.groups())
            continue
        _, owner, ident, status, amount = re.fullmatch(PAYMENTS[lang], fact).groups()
        payments.append((owner, ident, status, int(amount)))
    return links, payments


def sql_answer(prompt, lang):
    _, _, *facts, _, question = prompt.splitlines()
    alias = re.search(r"\b[A-Z]{2,}\b", question)[0]
    links, payments = records(facts, lang)
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(
            "CREATE TABLE links(alias, owner, status); CREATE TABLE payments(owner, id, status, amount);"
        )
        db.executemany("INSERT INTO links VALUES (?,?,?)", links)
        db.executemany("INSERT INTO payments VALUES (?,?,?,?)", payments)
        owners = db.execute(
            "SELECT DISTINCT owner FROM links WHERE alias=? AND status='Y'", (alias,)
        ).fetchall()
        if len(owners) != 1:
            raise ValueError("expected one active owner")
        if db.execute(
            "SELECT id FROM (SELECT DISTINCT * FROM payments) GROUP BY id HAVING COUNT(*)>1"
        ).fetchone():
            raise ValueError("conflicting publications for payment ID")
        entries = db.execute(
            "SELECT DISTINCT id, amount FROM payments WHERE owner=? AND status='Y' ORDER BY id",
            owners[0],
        ).fetchall()
    return sum(amount for _, amount in entries), [ident for ident, _ in entries]


def variants():
    raw_manifest = (PARENT / "MANIFEST.json").read_bytes()
    if sha(raw_manifest) != PARENT_MANIFEST_SHA:
        raise ValueError("wrong #259 manifest")
    manifest = json.loads(raw_manifest)
    files = ("held-input.jsonl.gz", "held-key.jsonl.gz")
    for name in files:
        if sha((PARENT / name).read_bytes()) != manifest["files"][name]["sha256"]:
            raise ValueError("wrong parent artifact")
    prompts = {row["id"]: row for row in read(PARENT / files[0])}
    for key in read(PARENT / files[1]):
        if key["task"] != "sum" or key["link_withdrawn"] or key["amount_withdrawn"]:
            continue
        lang = key["language"]
        en = lang == "en"
        parent = prompts[key["id"]]["prompt"].splitlines()
        links, payments = records(parent[2:-2], lang)
        target_alias = re.search(r"\b[A-Z]{2,}\b", parent[-1])[0]
        (owner,) = {
            owner
            for alias, owner, status in links
            if alias == target_alias and status == "Y"
        }
        other = min(person for person, _, _, _ in payments if person != owner)
        if (
            sorted(i for p, i, s, _ in payments if p == owner and s == "Y")
            != key["support"]
        ):
            raise ValueError("parent payment support disagrees")
        original = key["amount"], key["support"]
        base_id = key["support"][0]
        payment_facts = [
            line for line in parent[2:-2] if not re.fullmatch(LINKS[lang], line)
        ]
        repeated = next(
            line for line in payment_facts if re.search(rf"\b{base_id}\b", line)
        )
        amount = 110 + int(key["group_id"].rsplit("-", 1)[1])
        new_payment = (
            f"For payment 3 of {owner}, ledger entry {EXTRA} is Y and lists {amount}."
            if en
            else f"Виплата 3 для {owner}: {EXTRA}, Y, сума {amount}."
        )
        rule = (
            "Total the active payments for the one active owner of the queried alias. Count a payment ID only once "
            "even if the same entry is printed twice. Give the total on line one and its payment IDs on line two."
            if en
            else "Підсумуйте чинні виплати єдиного чинного власника зазначеного псевдоніма. Однаковий запис з тим самим "
            "ідентифікатором рахуйте один раз. У першому рядку подайте суму, у другому — ідентифікатори виплат."
        )
        question = (
            f"What is the total for {target_alias}?"
            if en
            else f"Яка загальна сума для {target_alias}?"
        )
        for count, new, repeat in product(FANOUT, (False, True), (False, True)):
            aliases = [f"ZX{chr(65+i//26)}{chr(65+i%26)}" for i in range(count)]
            fanout = [
                (
                    f"Alias {alias} identifies {other}. Status Y."
                    if en
                    else f"Псевдонім {alias} належить {other}. Стан Y."
                )
                for alias in aliases
            ]
            lines = [*parent[:2], *fanout, *parent[2:-2]]
            if new:
                lines.append(new_payment)
            if repeat:
                lines.append(repeated)
            prompt = "\n".join([*lines, rule, question])
            expected = (
                original[0] + int(new) * amount,
                [*original[1], EXTRA] if new else original[1],
            )
            if sql_answer(prompt, lang) != expected:
                raise ValueError("visible SQL disagrees with parent-derived oracle")
            ident = f"{key['group_id']}-{lang}-fan{count}-{int(new)}{int(repeat)}"
            yield {"id": ident, "prompt": prompt}, {
                "id": ident,
                "parent": key["id"],
                "group_id": key["group_id"],
                "language": lang,
                "fanout": count,
                "new_payment": new,
                "duplicate": repeat,
                "amount": expected[0],
                "support": expected[1],
                "duplicate_id": base_id,
            }


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    rows = defaultdict(list)
    counts = Counter()
    for prompt, key in variants():
        rows["input"].append(prompt)
        rows["key"].append(key)
        counts[str(key["fanout"])] += 1
    manifest = {
        "license": "CC0-1.0",
        "worlds": 24,
        "rows": len(rows["input"]),
        "source": "Matched variants of #259 held personal-sum contexts",
        "source_manifest_sha256": sha((PARENT / "MANIFEST.json").read_bytes()),
        "fanout_counts": counts,
        "files": {},
    }
    for name, values in rows.items():
        payload = "".join(
            json.dumps(r, sort_keys=True, ensure_ascii=False) + "\n" for r in values
        ).encode()
        data = gzip.compress(payload, mtime=0)
        path = out / f"{name}.jsonl.gz"
        path.write_bytes(data)
        manifest["files"][path.name] = sha(data)
    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=HERE / "data")
    build(p.parse_args().out)
