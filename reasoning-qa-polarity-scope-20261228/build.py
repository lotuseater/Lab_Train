"""Bilingual signed statements whose reply word does not determine polarity."""

import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import importlib.util
from itertools import product
import json
from pathlib import Path
import random
import re

HERE = Path(__file__).resolve().parent
ORACLE = HERE.parent / "reasoning-proof-panel-20261228" / "oracle.py"
spec = importlib.util.spec_from_file_location("qa_polarity_oracle", ORACLE)
logic = importlib.util.module_from_spec(spec)
spec.loader.exec_module(logic)
SEED = 78777871
WORLDS = {"train": 24, "held": 12}
LABELS = {"en": ("true", "false", "unknown"), "uk": ("істина", "хиба", "невідомо")}
ACTORS = {"en": ("Mira", "Nora", "Lina"), "uk": ("Міра", "Нора", "Ліна")}
META = {
    ("train", "en"): ("present", "absent", "Yes", "No"),
    ("train", "uk"): ("наявна", "відсутня", "Так", "Ні"),
    ("held", "en"): ("included", "excluded", "Yes", "No"),
    ("held", "uk"): ("додано", "вилучено", "Так", "Ні"),
}
HEAD = {
    (
        "train",
        "en",
    ): "Registry note. Each reply settles the specific status asked about.",
    (
        "train",
        "uk",
    ): "У цьому журналі кожна відповідь визначає саме той стан, про який запитано.",
    (
        "held",
        "en",
    ): "Exhibition registry. Each label has two possible settings, included or excluded.",
    (
        "held",
        "uk",
    ): "Реєстр виставки. Кожна мітка має два можливі стани: додано або вилучено.",
}
RULES = {
    ("train", "en"): "For every entry carrying {a}, is {b} {status}? {reply}.",
    ("train", "uk"): "Для кожного запису з міткою {a}: чи мітка {b} {status}? {reply}.",
    (
        "held",
        "en",
    ): "Take any entry marked {a}. Does its label {b} have the setting {status}? {reply}.",
    (
        "held",
        "uk",
    ): "Візьміть будь-який запис із міткою {a}. Чи має його мітка {b} стан «{status}»? {reply}.",
}
FACTS = {
    ("train", "en"): "In the entry for {actor}, is {b} {status}? {reply}.",
    ("train", "uk"): "У записі на ім’я {actor}: чи мітка {b} {status}? {reply}.",
    (
        "held",
        "en",
    ): "Consider the entry for {actor}. Does its label {b} have the setting {status}? {reply}.",
    (
        "held",
        "uk",
    ): "Розгляньте запис на ім’я {actor}. Чи має його мітка {b} стан «{status}»? {reply}.",
}
ASK = {
    "en": "For {actor}, does the entry carry {b}? Answer true, false or unknown under the stated rules and facts.",
    "uk": "Чи має запис на ім’я {actor} мітку {b}? За наведеними правилами й фактами напишіть істина, хиба або невідомо.",
}
ATOM = r"[A-Z]{2}[2-9]"


def pattern(template, meta):
    escaped = re.escape(template)
    for field, regex in {
        "a": ATOM,
        "b": ATOM,
        "actor": r"\w+",
        "status": "|".join(meta[:2]),
        "reply": "|".join(meta[2:]),
    }.items():
        escaped = escaped.replace(re.escape("{" + field + "}"), f"(?P<{field}>{regex})")
    return re.compile(escaped)


def written(split, lang, body, head, negative, question_negative, actor=None):
    present, absent, yes, no = META[split, lang]
    reply = yes if negative == question_negative else no
    convention = FACTS if actor is not None else RULES
    return convention[split, lang].format(
        a=body,
        b=head,
        actor=actor,
        status=absent if question_negative else present,
        reply=reply,
    )


def parsed(prompt, split, lang, answer_word_only=False):
    _, *lines, ask = prompt.splitlines()
    (target,) = re.findall(ATOM, ask)
    subject = next(actor for actor in ACTORS[lang] if re.search(rf"\b{actor}\b", ask))
    meta = META[split, lang]
    rule = pattern(RULES[split, lang], meta)
    fact = pattern(FACTS[split, lang], meta)
    atoms = {target: 1}
    facts, rules = [], []
    for line in lines:
        record = None
        match = rule.fullmatch(line)
        if match:
            record = match.groupdict()
        else:
            match = fact.fullmatch(line)
            record = match.groupdict() if match else None
        if record is None:
            raise ValueError("unexpected statement text")
        yes = record["reply"] == meta[2]
        negative = (
            (not yes) if answer_word_only else ((record["status"] == meta[1]) == yes)
        )
        head = record["b"]
        atoms.setdefault(head, len(atoms) + 1)
        signed = (-1 if negative else 1) * atoms[head]
        if "a" in record:
            body = record["a"]
            atoms.setdefault(body, len(atoms) + 1)
            rules.append(((atoms[body],), signed))
        elif record["actor"] == subject:
            facts.append(signed)
    return facts, rules


def generate(split, rng):
    lo = 1 if split == "train" else 2
    vocab = [
        f"{prefix}{hi}{n}"
        for prefix in ("GH" if split == "train" else "KL")
        for hi in "ACDEFG"
        for n in range(2, 10)
    ]
    for world in range(WORLDS[split]):
        depth = lo + world % 3
        left, right = rng.sample(vocab, depth), []
        right = rng.sample([x for x in vocab if x not in left], depth)
        goal, decoy = rng.sample([x for x in vocab if x not in left + right], 2)
        order = rng.sample(range(2 * depth + 3), 2 * depth + 3)
        question_bits = [rng.choice((False, True)) for _ in order]
        group = f"qa-polarity-{split}-{world:03d}"
        for lang, swap, complement in product(LABELS, (0, 1), (0, 1)):
            actors = ACTORS[lang]
            rules = [
                (a, b, False) for lane in (left, right) for a, b in zip(lane, lane[1:])
            ]
            rules.extend(((left[-1], goal, bool(swap)), (right[-1], goal, not swap)))
            facts = [
                (actors[0], left[0], False),
                (actors[1], right[0], False),
                (actors[2], decoy, False),
            ]
            sentences = [
                written(split, lang, a, b, neg, question_bits[i] ^ complement)
                for i, (a, b, neg) in enumerate(rules)
            ]
            sentences.extend(
                written(
                    split,
                    lang,
                    None,
                    b,
                    neg,
                    question_bits[len(rules) + i] ^ complement,
                    actor,
                )
                for i, (actor, b, neg) in enumerate(facts)
            )
            for target in range(3):
                prompt = "\n".join(
                    (
                        HEAD[split, lang],
                        *(sentences[i] for i in order),
                        ASK[lang].format(actor=actors[target], b=goal),
                    )
                )
                verdict = (target ^ swap) if target < 2 else 2
                fs, rs = parsed(prompt, split, lang)
                logic.audit(fs, rs, verdict, depth)
                guess = logic.clausal_verdict(
                    *parsed(prompt, split, lang, answer_word_only=True)
                )
                ident = f"{group}-{lang}-{swap}{complement}{target}"
                key = {
                    "id": ident,
                    "group_id": group,
                    "language": lang,
                    "swap": swap,
                    "echo": complement,
                    "target": target,
                    "verdict": LABELS["en"][verdict],
                    "label": LABELS[lang][verdict],
                    "matched_depth": depth,
                    "proof_depth": depth if verdict != 2 else None,
                    "reply_only": LABELS[lang][guess],
                }
                yield {"id": ident, "prompt": prompt}, key, key["label"]


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED)
    exports, census = defaultdict(list), defaultdict(Counter)
    for split in WORLDS:
        for prompt, key, response in generate(split, rng):
            census[split][key["verdict"]] += 1
            if split == "train":
                exports["train"].append(
                    {
                        **prompt,
                        "response": response,
                        "language": key["language"],
                        "group_id": key["group_id"],
                        "topic": "logic",
                        "source_family": "qa-polarity-scope",
                    }
                )
            else:
                exports["held-input"].append(prompt)
                exports["held-key"].append(key)
    files = {}
    for name, rows in exports.items():
        blob = gzip.compress(
            "".join(
                json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n"
                for row in rows
            ).encode(),
            mtime=0,
        )
        path = out / f"{name}.jsonl.gz"
        path.write_bytes(blob)
        files[path.name] = {
            "rows": len(rows),
            "sha256": hashlib.sha256(blob).hexdigest(),
        }
    manifest = {
        "license": "CC0-1.0",
        "seed": SEED,
        "source": "Original bilingual registry dialogues",
        "worlds": WORLDS,
        "verdicts": census,
        "files": files,
        "oracle_sha256": hashlib.sha256(ORACLE.read_bytes()).hexdigest(),
    }
    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, sort_keys=True, indent=2) + "\n"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=HERE / "data")
    build(p.parse_args().out)
