"""Generate paired bilingual training worlds with all clauses supervised."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import random

SEED = 126120
BASE = Path(__file__).resolve().parent
# Each template has matched positive and negative predicates. Three place the
# consequence first, so chronological surface order cannot encode formal roles.
FORMS = {
    "en": (
        ("Whenever {a} applies, {b} {v}.", ("applies too", "is excluded")),
        ("The presence of {a} guarantees the {v} of {b}.", ("presence", "absence")),
        ("For every record marked {a}, {b} is {v}.", ("included", "excluded")),
        ("The {b} flag is {v} whenever the {a} flag is set.", ("set", "unset")),
        ("A record {v} show {b} if it shows {a}.", ("must", "must not")),
        ("Having {b} is {v} for every entry that has {a}.", ("required", "ruled out")),
    ),
    "uk": (
        ("Щоразу, коли діє ознака {a}, ознака {b} {v}.", ("теж діє", "виключена")),
        ("Наявність ознаки {a} гарантує {v} ознаки {b}.", ("наявність", "відсутність")),
        ("Для кожного запису з ознакою {a} ознаку {b} {v}.", ("додають", "виключають")),
        ("Позначку {b} {v}, щойно встановлено позначку {a}.", ("встановлюють", "вимикають")),
        ("Ознака {b} {v} бути в записі, якщо там є ознака {a}.", ("має", "не має")),
        ("Ознака {b} {v} для кожного запису з ознакою {a}.", ("обов’язкова", "виключена")),
    ),
}
FACT = {"en": "The register lists {who} with {trait}.",
        "uk": "У реєстрі запис {who} містить ознаку {trait}."}
QUERY = {"en": "Does {who} have {trait}?",
         "uk": "Чи має запис {who} ознаку {trait}?"}


def examples():
    rng = random.Random(SEED)
    for index in range(256):
        tags = rng.sample(range(26**3), 14)
        traits = ["velq" + "".join(chr(97 + tag // power % 26) for power in (676, 26, 1)) for tag in tags[:12]]
        who, spare = ("Vexa" + "".join(chr(97 + tag // power % 26) for power in (676, 26, 1)) for tag in tags[12:14])
        pairs = list(zip(traits[::2], traits[1::2], strict=True))
        styles = rng.sample(range(6), 6)
        order = rng.sample(range(8), 8)
        world = f"bgimpl-{index:04d}"
        for mirror in (0, 1):
            signs = [(i % 2) ^ mirror for i in range(6)]
            # Both facts bind different entities; only the first two rules can fire.
            rules = [("r_ifnot" if s else "r_if", (a, b), style)
                     for (a, b), s, style in zip(pairs, signs, styles, strict=True)]
            facts = [("r_fact", (who, traits[0]), None), ("r_fact", (spare, traits[2]), None)]
            clauses = [(*facts, *rules)[i] for i in order]
            for query in range(3):
                person, trait = (spare if query == 1 else who), pairs[query][1]
                answer = "unknown" if query == 2 else "false" if signs[query] else "true"
                for lang in FORMS:
                    text, ends, statements = "", [], []
                    for slot, (first, second), style in clauses:
                        if slot == "r_fact":
                            sentence = FACT[lang].format(who=first, trait=second)
                            fields = {"who": first, "trait": second}
                        else:
                            template, predicates = FORMS[lang][style]
                            sentence = template.format(a=first, b=second, v=predicates[slot == "r_ifnot"])
                            fields = {"trait": first, "trait2": second}
                        text += (" " if text else "") + sentence
                        ends.append(len(text.encode()))
                        statements.append([slot, fields])
                    question = ["q_logic", {"who": person, "trait": trait}]
                    body = text + "\n" + QUERY[lang].format(**question[1])
                    seq = "; ".join(f"{slot}({', '.join(fields.values())})" for slot, fields in [*statements, question])
                    yield dict(id=f"{world}/{mirror}/{query}/{lang}", world_id=world, group_id=world,
                               split="train", subject="logic", answer=answer, question=question,
                               statements=statements, statement_ends=ends, question_end=len(body.encode()),
                               formal=f"{seq} => {answer}.", licence="CC0-1.0",
                               prompt=body + ("\nAnswer:" if lang == "en" else "\nВідповідь:"),
                               wording={"language": lang, "writer": "program:background-12612"})


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    rows = list(examples())
    raw = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows).encode()
    file = out / "train.jsonl.gz"
    with file.open("wb") as stream, gzip.GzipFile(filename="", fileobj=stream, mode="wb", mtime=0) as gz:
        gz.write(raw)
    manifest = dict(split="train", seed=SEED, license="CC0-1.0", worlds=256, rows=len(rows),
                    file=file.name, sha256=hashlib.sha256(file.read_bytes()).hexdigest())
    (out / "MANIFEST.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=BASE / "data")
    build(cli.parse_args().out)
