"""Build the BOARD 13377 replay pack from pinned local inputs."""
import argparse
from collections import defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import random
import unicodedata

from tokenizers import Tokenizer

TOKENIZER = "fe000e3ed39ed12b8d2481d527d44f93c65d37e87645d2dcc80d1bf9d50d2927"
SOURCE = "c90769fb9df5341f6b6945be9f8c7e76e864b28d5a80ec990a70515cfc1b133f"
EXCLUSIONS = "5541f19a68eee79326dd15f7f082ea9de95c1bdc2194998054954a0365f7d404"
VERSION_HELD = "020481835c36f445ed4bbb134476437ac42198086969eb08890358a2d07323c1"
HELD_SHA256 = {
    "eval_check_v1.jsonl": "a4708897a05d45bcf2af07cae6db34dd66d2597f1d0d741b68facd1ccf8b0cb6",
    "eval_check_v2.jsonl": "e29c9687c7adca26b8ec055c4bca986bb821e7effc5ccf4979e204c83670cfa0",
    "eval_confirm_v1.jsonl": "c4ccba4f3a5b7cd4f2612b16a8b36043a82c6c22bb4be135298021d8139e6598",
    "eval_panel_v1.jsonl": "b7e23b00be8b31585675f39e9dcc2d9005fb6463c85b46aa219fa073afd47360",
    "general_text_lab_train.jsonl": "1b47fc43403ecbb5f1d632b3f3efbf1ded282dd1b1ce32bedb3042801a5c1291",
    "long.jsonl.gz": "0b629f29dd5060f2e0f3a8d8fe3fef41ee2c2aff18b6afe9a8d611ad0c30cf85",
}
PROSE = {"en": ("language", "english-evidence", "recall", "analysis"),
         "uk": ("ukrainian", "planning", "recall", "analysis")}
MATH = ("mathematics", "probability")
FAMILIES = ("reset", "scale", "transfer", "exchange")
SURFACE = {
    "en": {
        "header": ("The storeroom ledger lists events from earliest to latest.",
                   "Read the workshop log in order, beginning with the oldest entry."),
        "set": "Set the number of items in {x} to {n}.",
        "add": "Add {n} items to {x}.",
        "scale": "Multiply the count in {x} by {n}.",
        "move": "Move {n} items from {x} to {y}.",
        "exchange": "Exchange all the contents of {x} and {y}.",
        "question": ("How many items are in {x} and {y} at the end? Give both totals.",
                     "After the final entry, give the inventory of {x} and then {y}."),
        "answer": "{x} contains {a} items and {y} contains {b} items.",
    },
    "uk": {
        "header": ("Записи в журналі комори подано від найдавнішого до найновішого.",
                   "Прочитайте журнал майстерні по черзі, починаючи з найдавнішого запису."),
        "set": "Встановіть кількість предметів у контейнері {x} на позначці {n}.",
        "add": "Додайте {n} предметів до контейнера {x}.",
        "scale": "Помножте кількість предметів у контейнері {x} на {n}.",
        "move": "Перекладіть {n} предметів із контейнера {x} до контейнера {y}.",
        "exchange": "Поміняйте місцями весь вміст контейнерів {x} і {y}.",
        "question": ("Скільки предметів залишилося в контейнерах {x} і {y}? Наведіть обидва підсумки.",
                     "Після останнього запису вкажіть кількість предметів спочатку в контейнері {x}, а потім у {y}."),
        "answer": "У контейнері {x} — {a}, у контейнері {y} — {b}.",
    },
}


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def checked(path, expected):
    blob = path.read_bytes()
    if digest(blob) != expected:
        raise ValueError(f"hash mismatch: {path}")
    return blob


def rows(blob):
    return (json.loads(line) for line in blob.splitlines())


def normalized(text):
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


def encode(tokenizer, text):
    return tokenizer.encode(unicodedata.normalize("NFC", text), add_special_tokens=False).ids


def target(row):
    prompt = row["prompt"]
    text = row.get("text", prompt + "\n" + row.get("response", ""))
    if not prompt or not text.startswith(prompt) or not text[len(prompt):].strip():
        return ""
    return text[len(prompt):]


def generate_pair(lang, family, index):
    randomizer = random.Random(f"13377/train/{lang}/{family}/{index}")
    x, y, z = randomizer.sample([f"{p}{q}" for p in "BCDFGKMNPTVZ" for q in "AEIOU"], 3)
    a, b, c, d, e, f = randomizer.sample(range(13, 82), 6)
    small = randomizer.randint(3, 8)
    common = [("set", x, "", a), ("set", y, "", b), ("set", z, "", c)]
    change = {
        "reset": (("set", x, "", d), ("add", x, "", small)),
        "scale": (("scale", y, "", 2), ("add", y, "", small)),
        "transfer": (("set", y, "", d), ("move", x, y, small)),
        "exchange": (("exchange", x, y, 0), ("add", x, "", small)),
    }[family]
    distractors = [("add", z, "", e), ("set", z, "", f)]
    randomizer.shuffle(common)
    randomizer.shuffle(distractors)
    style = randomizer.randrange(2)
    group = f"mem13377-train-{lang}-{family}-{index:03}"
    surface = SURFACE[lang]
    query = surface["question"][style].format(x=x, y=y)
    output = []
    for variant, sequence in enumerate((change, change[::-1])):
        events = [*common, sequence[0], distractors[0], sequence[1], distractors[1]]
        values = {}
        for action, left, right, n in events:
            if action == "set":
                values[left] = n
            elif action == "add":
                values[left] += n
            elif action == "scale":
                values[left] *= n
            elif action == "move":
                values[left] -= n
                values[right] += n
            elif action == "exchange":
                values[left], values[right] = values[right], values[left]
        history = [surface[k].format(x=left, y=right, n=n) for k, left, right, n in events]
        prompt = "\n".join([surface["header"][style], *history, query])
        response = surface["answer"].format(x=x, y=y, a=values[x], b=values[y])
        output.append(dict(id=f"{group}-{variant}", group_id=group, topic=f"memory-history-{family}",
                           language=lang, prompt=prompt, response=response))
    return output


def main(args):
    tokenizer = Tokenizer.from_str(checked(args.tokenizer, TOKENIZER).decode())
    excluded = {r["id"] for r in rows(checked(args.exclusions, EXCLUSIONS))}
    held = list(rows(checked(args.version_held, VERSION_HELD)))
    if {file.name for file in args.held} != HELD_SHA256.keys() or len(args.held) != len(HELD_SHA256):
        raise ValueError("expected the five comparison fixtures and long.jsonl.gz")
    for file in args.held:
        blob = checked(file, HELD_SHA256[file.name])
        held.extend(rows(gzip.decompress(blob) if file.suffix == ".gz" else blob))
    protected = {r[key] for r in held for key in ("id", "group_id", "world_id") if r.get(key)}
    prompts = {normalized(r["prompt"]) for r in held if r.get("prompt")}
    quota = {(lang, topic): 200 for lang in PROSE for topic in (*PROSE[lang], *MATH)}
    candidates = defaultdict(list)
    for row in rows(gzip.decompress(checked(args.source, SOURCE))):
        key = row.get("language"), row.get("topic")
        if key in quota and row["id"] not in excluded:
            candidates[key].append(row)
    accepted = []
    for key in sorted(quota):
        count = 0
        for row in sorted(candidates[key], key=lambda r: digest(("memory13377/" + r["id"]).encode())):
            ids = {row["id"], row["group_id"]}
            prompt_key = normalized(row["prompt"])
            answer = target(row)
            if ids & protected or prompt_key in prompts or not answer:
                continue
            pt, at = len(encode(tokenizer, row["prompt"])), len(encode(tokenizer, answer))
            if not (pt >= 4 and at > 0 and pt + at <= 384 and at <= 192):
                continue
            protected.update(ids)
            prompts.add(prompt_key)
            accepted.append(row)
            count += 1
            if count == quota[key]:
                break
        if count != quota[key]:
            raise ValueError(f"short stratum {key}: {count}")
    for lang in PROSE:
        for family in FAMILIES:
            for i in range(50):
                pair = generate_pair(lang, family, i)
                ids = {pair[0]["group_id"], *(row["id"] for row in pair)}
                texts = {normalized(row["prompt"]) for row in pair}
                if ids & (protected | excluded) or texts & prompts or len(texts) != 2:
                    raise ValueError("history collision")
                protected.update(ids)
                prompts.update(texts)
                accepted.extend(pair)
    accepted.sort(key=lambda row: digest(("order13377/" + row["id"]).encode()))
    args.out.write_bytes("".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n"
                                 for row in accepted).encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("tokenizer", "source", "exclusions", "version_held", "out"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--held", type=Path, nargs="+", required=True)
    main(parser.parse_args())
