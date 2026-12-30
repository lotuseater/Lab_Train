"""Build the pre-result, eval-only rule wording panel from new formal worlds."""
import argparse
import gzip
import hashlib
import io
import itertools
import json
from pathlib import Path
import random

FORMS = {
    ("en", "neutral"): ("For bearers of label {a}, label {b} is present.",
                        "For bearers of label {a}, label {b} is absent."),
    ("en", "interrogative"): ("What if someone carries label {a}? In that case they carry label {b}.",
                              "What if someone carries label {a}? In that case they do not carry label {b}."),
    ("en", "double"): ("It is not the case that this claim is untrue: every bearer of label {a} carries label {b}.",
                       "It is not the case that this claim is untrue: every bearer of label {a} lacks label {b}."),
    ("uk", "neutral"): ("У носіїв мітки {a} наявна мітка {b}.",
                        "У носіїв мітки {a} відсутня мітка {b}."),
    ("uk", "interrogative"): ("Що, як людина має мітку {a}? Тоді вона має мітку {b}.",
                              "Що, як людина має мітку {a}? Тоді вона не має мітки {b}."),
    ("uk", "double"): ("Неправда, що це твердження хибне: кожен з міткою {a} має мітку {b}.",
                       "Неправда, що це твердження хибне: кожен з міткою {a} не має мітки {b}."),
}
TRAITS = ("lilac garnet graphite azure umber ochre alabaster cobalt indigo topaz zircon marble "
          "porphyry granite basalt mica shale opal jasper onyx beryl saffron crimson viridian "
          "hazel clover artemis juniper spruce sorrel alder heather hawthorn safflower bronze "
          "lichen lotus myrtle willow yarrow bracken nettle kelp flax").split()
NAMES = ("Ilyra", "Tevina", "Marel", "Nerik", "Vesna", "Pavren", "Rulon", "Senara")


def rows():
    rng = random.Random(124961)
    for reach, extra_a, extra_b, extra_c in itertools.product(
        range(2, 6), range(2, 6), range(2, 5), range(6, 10)
    ):
        names, labels = rng.sample(NAMES, 2), iter(rng.sample(TRAITS, len(TRAITS)))
        world = f"g3unseen-{rng.getrandbits(64):016x}"
        records = []
        for i, depth in enumerate((reach, extra_a, extra_b, extra_c)):
            chain = [next(labels) for _ in range(depth + 1)]
            person = names[0 if i in (0, 2) else 1]
            records.append(("r_fact", {"who": person, "trait": chain[0]}))
            for j, (a, b) in enumerate(zip(chain, chain[1:])):
                if i == 0 and j == depth - 1:
                    focus = len(records)
                    goal = b
                records.append(("r_if", {"trait": a, "trait2": b}))
        order = list(range(len(records)))
        rng.shuffle(order)
        question = ["q_logic", {"who": names[0], "trait": goal}]
        for negative in (0, 1):
            for lang in ("en", "uk"):
                for style in ("neutral", "interrogative", "double"):
                    text, ends, statements = "", [], []
                    for ordinal in order:
                        slot, f = records[ordinal]
                        if slot == "r_fact":
                            phrase = (f"The register lists {f['who']} under label {f['trait']}."
                                      if lang == "en" else f"У реєстрі {f['who']} записано під міткою {f['trait']}.")
                        elif ordinal == focus:
                            slot = "r_ifnot" if negative else "r_if"
                            phrase = FORMS[lang, style][negative].format(a=f["trait"], b=f["trait2"])
                        else:
                            phrase = (f"Every bearer of label {f['trait']} also carries label {f['trait2']}."
                                      if lang == "en" else
                                      f"Кожен з міткою {f['trait']} також має мітку {f['trait2']}.")
                        text += (" " if text else "") + phrase
                        ends.append(len(text.encode()))
                        statements.append([slot, f])
                    text += ("\n" + (f"Does {names[0]} carry label {goal}?" if lang == "en"
                                    else f"Чи має {names[0]} мітку {goal}?"))
                    end = len(text.encode())
                    answer = "false" if negative else "true"
                    formal = "; ".join(f"{op}({', '.join(fields.values())})" for op, fields in [*statements, question])
                    yield {
                        "id": f"{world}/{lang}/{negative}/{style}", "world_id": world, "group_id": world,
                        "subject": "logic", "split": "held", "style": style, "proof_depth": reach,
                        "focus": order.index(focus), "sign": negative, "answer": answer,
                        "prompt": text + ("\nAnswer:" if lang == "en" else "\nВідповідь:"),
                        "formal": formal + f" => {answer}.", "question": question,
                        "question_end": end, "statements": statements, "statement_ends": ends,
                        "wording": {"language": lang, "writer": "data:g3-unseen-author-v1"},
                    }


def write(out):
    out.mkdir(parents=True, exist_ok=True)
    all_rows = list(rows())
    manifest = {"license": "CC0-1.0", "eval_only": True, "worlds": 192,
                "source": "New synthetic authored renderer and worlds, seed 124961", "files": {}}
    for lang in ("en", "uk"):
        base = f"held_{lang}"
        subset = [r for r in all_rows if r["wording"]["language"] == lang]
        for stem, content in ((base, subset), (base + "-input", [{k: r[k] for k in ("id", "prompt")} for r in subset])):
            data = "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in content).encode()
            buf = io.BytesIO()
            with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0, compresslevel=9) as archive:
                archive.write(data)
            blob = buf.getvalue()
            name = f"{stem}.jsonl.gz"
            (out / name).write_bytes(blob)
            manifest["files"][name] = {"rows": len(content), "sha256": hashlib.sha256(blob).hexdigest()}
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "data")
    write(cli.parse_args().out)
