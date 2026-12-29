"""Render the frozen English person-binding quartets in Ukrainian."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

from binding import normalized, score
from build import HERE, materialize, read, sentence, sha, write

ENGLISH_PINS = {
    "held-input.jsonl.gz": "a1bb4125df362c4380c5f63890a80b63e271a76774d3dce59b37a667205d933f",
    "held-key.jsonl.gz": "8dd37a4eaa07c0d3d445fed486af1c1eb2831f2dc9732e11d743d17245e77eac",
    "oracle-records.jsonl.gz": "205a1f94cc6c60212a3b6ad10edb7045cc540b548fae423199452106a6dfbb86",
}
TRAITS = {
    "careful": "обачність", "tidy": "охайність", "patient": "терплячість",
    "quiet": "мовчазність", "methodical": "методичність", "observant": "спостережливість",
    "calm": "спокій", "punctual": "пунктуальність", "generous": "щедрість",
    "curious": "допитливість", "helpful": "готовність допомогти", "alert": "пильність",
    "reliable": "надійність", "cheerful": "життєрадісність", "focused": "зосередженість",
    "steady": "врівноваженість", "friendly": "привітність", "modest": "скромність",
    "thrifty": "ощадливість", "lively": "жвавість", "graceful": "граційність",
    "polite": "ввічливість", "bold": "сміливість", "sincere": "щирість",
    "quick": "швидкість", "diligent": "старанність", "thoughtful": "розважливість",
    "artistic": "артистичність", "gentle": "лагідність", "practical": "практичність",
    "adaptable": "здатність пристосовуватися", "precise": "точність",
    "resourceful": "винахідливість", "energetic": "енергійність",
    "decisive": "рішучість", "flexible": "гнучкість",
}
SETTINGS = ("бібліотеки", "громадської майстерні", "садівничого клубу", "театрального гуртка")
VERDICTS = {"істина": "true", "хиба": "false", "невідомо": "unknown"}
FORMS = {
    "r_and": (
        "За правилом {place}, якщо людині властиві «{trait}» і «{trait2}», їй також властива риса «{trait3}».",
        "У правилах {place} записано: поєднання рис «{trait}» та «{trait2}» в однієї людини гарантує рису «{trait3}».",
        "У нотатках {place} діє така умова: кожній людині з рисами «{trait}» й «{trait2}» притаманна також риса «{trait3}».",
        "Правило {place} вимагає зарахувати людині рису «{trait3}», коли їй притаманні обидві риси — «{trait}» та «{trait2}».",
        "Застосуйте правило {place}: якщо та сама людина має риси «{trait}» і «{trait2}», то вона має й рису «{trait3}».",
    ),
    "r_if": (
        "Якщо людині властива риса «{trait}», їй властива також риса «{trait2}».",
        "Кожна людина з рисою «{trait}» має і рису «{trait2}».",
        "Риса «{trait2}» притаманна кожній людині, якій притаманна риса «{trait}».",
        "Якщо до людини застосовний опис «{trait}», до неї застосовний і опис «{trait2}».",
        "Наявність риси «{trait}» у людини гарантує, що та сама людина має рису «{trait2}».",
    ),
    "r_fact": (
        "Людина «{who}» має рису «{trait}».",
        "Риса «{trait}» притаманна людині «{who}».",
        "У записі про людину «{who}» підтверджена риса «{trait}».",
        "Нотатки засвідчують, що людині «{who}» властива риса «{trait}».",
        "До людей з рисою «{trait}» група зарахувала людину «{who}».",
    ),
    "r_not": (
        "Людина «{who}» не має риси «{trait}».",
        "Риса «{trait}» не притаманна людині «{who}».",
        "У записі про людину «{who}» прямо заперечено наявність риси «{trait}».",
        "Нотатки засвідчують, що людині «{who}» не властива риса «{trait}».",
        "З переліку людей з рисою «{trait}» група виключила людину «{who}».",
    ),
    "q_logic": (
        "Оцініть твердження, що людині «{who}» притаманна риса «{trait}». Відповідь: істина, хиба або невідомо.",
        "Чи має людина «{who}» рису «{trait}»? Напишіть лише одне: істина, хиба або невідомо.",
        "Дайте один вердикт щодо твердження, що людина «{who}» має рису «{trait}»: істина, хиба або невідомо.",
        "Визначте статус твердження про наявність риси «{trait}» у людини «{who}»: істина, хиба або невідомо.",
        "Що можна сказати про твердження, що людина «{who}» має рису «{trait}»? Оберіть: істина, хиба або невідомо.",
    ),
}


def localize(slot, attrs):
    return slot, {key: TRAITS[value] if key.startswith("trait") else value
                  for key, value in attrs.items()}


def render(slot, values, form, setting):
    return sentence(FORMS[slot][form], dict(values, place=SETTINGS[setting]))


def build(out):
    source = HERE / "binding"
    manifest = json.loads((source / "MANIFEST.json").read_text())
    names = tuple(ENGLISH_PINS)
    for name, pin in ENGLISH_PINS.items():
        if sha(source / name) != pin or manifest["files"][name]["sha256"] != pin:
            raise ValueError(f"changed English parent file: {name}")
    keys = {row["id"]: row for row in read(source / names[1])}
    inputs, translated_keys, records, multisets, pairs = {}, [], [], {}, {}
    for row in read(source / names[2]):
        key = keys[row["id"]]
        form = key["form"]
        world = row["world_id"]
        # The source groups enumerate depth, setting and form in that order.
        setting = (int(world.rsplit("/", 1)[1]) // len(FORMS["r_and"])) % len(SETTINGS)
        statements = [localize(*statement) for statement in row["statements"]]
        question = localize(*row["question"])
        texts = [render(slot, attrs, form, setting) for slot, attrs in statements]
        question_text = render(*question, form, setting)
        templates = [[slot, 2100 + form, f"binding-uk-held-{form}"]
                     for slot, _ in (*statements, question)]
        translated = materialize(world, world, "conjunctive-binding-uk", statements, texts,
                                 question, question_text, templates, row["answer"],
                                 row["witness_rules"])
        translated["prompt"] = translated["prompt"].removesuffix("Answer:") + "Відповідь:"
        ident = sha256(("w72-tollens/conjunctive-binding-uk/" + translated["prompt"]).encode()).hexdigest()
        translated["id"] = ident
        translated["wording"]["language"] = "uk"
        lex = sorted(normalized(translated["prompt"]))
        if multisets.setdefault(world, lex) != lex:
            raise ValueError(f"unmatched lexical multiset: {world}")
        if ident in inputs:
            raise ValueError(f"duplicate localized prompt: {world}")
        pairs[row["id"]] = ident
        inputs[ident] = dict(id=ident, prompt=translated["prompt"])
        translated_keys.append(dict(key, id=ident, source_id=row["id"], language="uk"))
        records.append(dict(row, **translated, source_id=row["id"]))
    out.mkdir(parents=True, exist_ok=True)
    ordered = [inputs[pairs[row["id"]]] for row in read(source / names[0])]
    files = {name: write(out / name, rows)
             for name, rows in zip(names, (ordered, translated_keys, records), strict=True)}
    localized = dict(manifest, files=files, source="Original Ukrainian renderings of #336 held worlds",
                     language="uk", parent_english_files=manifest["files"])
    (out / "MANIFEST.json").write_text(json.dumps(localized, indent=2, sort_keys=True) + "\n")


def score_uk(keys, predictions):
    localized = []
    for row in predictions:
        raw = row["answer"]
        if not isinstance(raw, str):
            raise ValueError(f"invalid prediction {row['id']}")
        match = re.fullmatch(r"(істина|хиба|невідомо)\.?", raw.strip().casefold())
        localized.append(dict(row, answer=VERDICTS[match[1]] if match else ""))
    return score(keys, localized)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    builder = sub.add_parser("build")
    builder.add_argument("--out", type=Path, default=HERE / "binding-uk")
    scorer = sub.add_parser("score")
    scorer.add_argument("--key", type=Path, default=HERE / "binding-uk/held-key.jsonl.gz")
    scorer.add_argument("--predictions", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "build":
        build(args.out)
    else:
        print(json.dumps(score_uk(read(args.key), read(args.predictions)), indent=2, sort_keys=True))
