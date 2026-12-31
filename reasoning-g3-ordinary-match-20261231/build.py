"""Rewrite only the controlled rule in each pinned #419 training row."""
import argparse
import copy
import gzip
import hashlib
import json
from pathlib import Path
import subprocess

HOME = Path(__file__).resolve().parent
REV = "91c7ebe0344e1a126ffce2689a3406bf2c90a062"
PATH = "reasoning-g3-implication-scope-20261231/data/train.jsonl.gz"
SOURCE_SHA = "9ce7b06f64e7ed1663df13b1ce27666509f4a77bbcc0b7c403235b6ac7ae4505"
STATES = {"en": (("on", "off"), ("open", "closed")),
          "uk": (("увімкнена", "вимкнена"), ("відкрита", "закрита"))}
RULE = {
    "en": (
        "If indicator {a} is {p} in a file, indicator {b} is {q} in that file.",
        "In a given file, if indicator {a} is {p}, indicator {b} is {q}.",
        "When indicator {a} is {p} in a file, indicator {b} is {q} there.",
        "For any given file, when indicator {a} is {p}, indicator {b} is {q}.",
    ),
    "uk": (
        "Якщо в справі позначка {a} {p}, то в цій справі позначка {b} {q}.",
        "У кожній справі, якщо позначка {a} {p}, то позначка {b} {q}.",
        "Коли у справі позначка {a} {p}, там позначка {b} {q}.",
        "Для кожної справи діє правило: якщо позначка {a} {p}, то позначка {b} {q}.",
    ),
}


def pinned():
    blob = subprocess.check_output(["git", "-C", str(HOME), "show", f"{REV}:{PATH}"])
    if hashlib.sha256(blob).hexdigest() != SOURCE_SHA:
        raise ValueError("Pinned #419 training payload hash changed")
    return list(map(json.loads, gzip.decompress(blob).splitlines()))


def rewrite(src):
    row = copy.deepcopy(src)
    factors = row["contrast"]
    lang = row["wording"]["language"]
    slot_index = factors["statement_index"]
    slot, fields = row["statements"][slot_index]
    form = 2 * factors["surface_not"] + factors["consequence_first"]
    positive, negative = STATES[lang][factors["family"]]
    clause = RULE[lang][form].format(a=fields["trait"], b=fields["trait2"],
                                    p=positive, q=negative if slot == "r_ifnot" else positive)
    prompt = row["prompt"].encode()
    start, end = row["statement_ends"][slot_index - 1:slot_index + 1]
    replacement = (" " + clause).encode()
    delta = len(replacement) - (end - start)
    row["prompt"] = (prompt[:start] + replacement + prompt[end:]).decode()
    row["statement_ends"] = [stop + (delta if i >= slot_index else 0)
                             for i, stop in enumerate(row["statement_ends"])]
    row["question_end"] += delta
    row["source_id"] = row["id"]
    row["id"] += "/ordinary"
    row["wording"]["writer"] = "program:ordinary-match-12728"
    row["contrast"] = {
        "family": factors["family"], "sign": factors["sign"], "surface_not": 0,
        "consequence_first": 0, "unbound": factors["unbound"], "statement_index": slot_index,
        "ordinary_form": form,
    }
    return row


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    rows = list(map(rewrite, pinned()))
    raw = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows).encode()
    file = out / "train.jsonl.gz"
    file.write_bytes(gzip.compress(raw, compresslevel=9, mtime=0))
    manifest = dict(split="train", license="CC0-1.0", worlds=128, rows=len(rows),
                    file=file.name, sha256=hashlib.sha256(file.read_bytes()).hexdigest(),
                    source_commit=REV, source_path=PATH, source_sha256=SOURCE_SHA)
    (out / "MANIFEST.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HOME / "data")
    build(parser.parse_args().out)
