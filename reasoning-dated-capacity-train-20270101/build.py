"""Build train-only Stage C dated replay at five exact visible widths."""
from argparse import ArgumentParser
from hashlib import sha256
from itertools import product
import gzip
import json
from pathlib import Path
import random

VERSION = "dated-capacity-train-v1"
SEED = 1371801
WIDTHS = (8, 16, 32, 48, 64)
POSITIONS = ("early", "middle", "late")
FAMILIES = ("museum", "greenhouse", "captions", "listening")
FAMILY_SCOPE = {
    "museum": (("revised", "withdrawn"), 18, 16),
    "greenhouse": (("retrospective", "unobserved"), 13, 14),
    "captions": (("effective", "expired"), 19, 14),
    "listening": (("dated_after_undated", "undated"), 18, 16),
}
RECORD = {
    "museum": ("Gallery", "charts"),
    "greenhouse": ("Greenhouse", "seedlings"),
    "captions": ("Studio", "clips"),
    "listening": ("Library", "headsets"),
}
UNBOUNDED = 9223372036854775806


def digest(b):
    return sha256(b).hexdigest()


def write(path, rows):
    raw = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
                  for row in rows).encode()
    with path.open("wb") as file:
        with gzip.GzipFile(filename="", mode="wb", fileobj=file, mtime=0) as stream:
            stream.write(raw)
    return {"rows": len(rows), "sha256": digest(path.read_bytes())}


def assertion(family, code, value, support, episode, lo=1, hi=50, undated=False):
    place, units = RECORD[family]
    status = "undated" if undated else "dated"
    text = f"{place} {code} records {value} {units}. Status: {status}."
    return dict(support=support, episode=episode, op="put", text=text, **{"from": lo, "until": hi})


def history_for(rng, family, scope, width, rank, codes, observed, effective):
    code, reference = codes
    target = 10 * (rank + 1)
    # Reserve a different visible position for the second operand.
    ref_rank = (rank + width // 2) % width
    old, latest, reference_value = rng.sample(range(550, 999), 3)
    reference_value -= 500
    spare = assertion(family, f"{code}-reserve", rng.randrange(100, 300), target + 1, 10)
    common = [
        assertion(family, reference if i == ref_rank else f"{code}-aux{i:02}",
                  reference_value if i == ref_rank else rng.randrange(100, 550), 10 * (i + 1), 2)
        for i in range(width) if i != rank
    ]
    # Same entity class and preceding assertion, but it is not valid today.
    common.append(assertion(family, f"{code}-expired", rng.randrange(100, 550), 900, 2, hi=14))
    first = assertion(family, code, old, target, 4)
    if scope == "revised":
        events, value = [first, assertion(family, code, latest, target, 15, lo=12)], latest
    elif scope == "withdrawn":
        events = [first, dict(support=target, episode=14, op="withdraw"), spare]
        value = None
    elif scope == "retrospective":
        events, value = [first, assertion(family, code, latest, target, 19, lo=9)], old
    elif scope == "unobserved":
        events, value = [assertion(family, code, latest, target, 19, lo=9), spare], None
    elif scope == "effective":
        events = [first, assertion(family, code, latest, target, 16, lo=14, hi=20)]
        value = latest
    elif scope == "expired":
        events = [first, assertion(family, code, latest, target, 16, lo=8, hi=14), spare]
        value = None
    elif scope == "dated_after_undated":
        events = [assertion(family, code, old, target, 5, lo=0, hi=UNBOUNDED, undated=True),
                  assertion(family, code, latest, target, 17, lo=15)]
        value = latest
    elif scope == "undated":
        events = [assertion(family, code, old, target, 5, lo=0, hi=UNBOUNDED, undated=True)]
        value = f"UNDATED {old}"
    else:
        raise ValueError(f"unsupported scope: {scope}")

    response = "UNKNOWN" if value is None else str(value)
    if isinstance(value, int) and family == "museum":
        response = str(value - reference_value)
    if isinstance(value, int) and family == "greenhouse":
        response = str(value + reference_value)
    history = dict(episode=24, observed_at=observed, valid_at=effective,
                   events=sorted(common + events, key=lambda e: (e["episode"], e["support"])))
    return history, response


def render(family, language, style, names, observed, effective):
    target, reference = names
    if language == "en":
        intro = (
            "Consult the records held in memory. Use only versions recorded by the log cutoff and in force on the service day.",
            "Base your answer on the stored register as it stood at the log cutoff, for the indicated service day.",
        )[style]
        cutoff = f"Log cutoff: day {observed}. Service day: {effective}."
        instruction = "Write UNKNOWN if a required entry is missing. Otherwise give only the requested result."
        question = {
            "museum": f"How many more charts does Gallery {target} hold than Gallery {reference}?",
            "greenhouse": f"Add the seedlings in Greenhouse {target} and Greenhouse {reference}. What is the total?",
            "captions": f"What is the number of captioned clips reported by Studio {target}?",
            "listening": f"How many headsets does Library {target} list? If its figure is undated, write UNDATED followed by the number.",
        }[family]
    else:
        intro = (
            "Зверніться до записів у пам’яті. Беріть лише версії, відомі на момент зрізу журналу й чинні на потрібний день.",
            "Дайте відповідь за збереженим реєстром на момент зрізу, враховуючи чинність записів на вказаний день.",
        )[style]
        cutoff = f"Зріз журналу: день {observed}. Потрібний день: {effective}."
        instruction = "Якщо потрібного запису немає, напишіть UNKNOWN. В іншому разі наведіть лише запитаний результат."
        question = {
            "museum": f"На скільки більше схем у галереї {target}, ніж у галереї {reference}?",
            "greenhouse": f"Скільки саджанців загалом у теплицях {target} і {reference}?",
            "captions": f"Скільки роликів із субтитрами зазначила студія {target}?",
            "listening": f"Скільки навушників зазначила бібліотека {target}? Якщо число подано без дати, напишіть UNDATED, а після нього число.",
        }[family]
    return "\n".join([intro, cutoff, question, instruction])


def build(out):
    rng = random.Random(SEED)
    cells = list(product(WIDTHS, POSITIONS, FAMILIES, range(2)))
    pairs = iter(rng.sample(range(10000, 99999), 2 * len(cells)))
    rows, index = [], []
    for width, position, family, style in cells:
        group = f"captrain13718/{width}/{position}/{family}/{style}"
        rank = {"early": 0, "middle": width // 2, "late": width - 1}[position]
        names = (f"TR{next(pairs)}", f"TR{next(pairs)}")
        scopes, observed, effective = FAMILY_SCOPE[family]
        for scope in scopes:
            history, answer = history_for(rng, family, scope, width, rank, names, observed, effective)
            world = f"{group}/{scope}"
            for lang in ("en", "uk"):
                ident = "ct-" + digest(f"{VERSION}/{world}/{lang}".encode())[:20]
                rows.append(dict(id=ident, group_id=group, topic="dated_capacity", language=lang,
                                 prompt=render(family, lang, style, names, observed, effective),
                                 response=answer, history=history))
                index.append(dict(id=ident, world_id=world, group_id=group, language=lang, visible_nodes=width,
                                  position=position, query_slot=rank, family=family, scope=scope, wording=style))
    out.mkdir(parents=True, exist_ok=True)
    files = {name: write(out / name, items) for name, items in
             (("train.jsonl.gz", rows), ("index.jsonl.gz", index))}
    manifest = dict(id=VERSION, schema="dated-replay.v1", split="train-only", seed=SEED, license="lab-generated",
                    worlds=240, history_pairs=120, rows=len(rows), widths=WIDTHS, recommended_replay_tokens=512,
                    tokenizer_sha256="fe000e3ed39ed12b8d2481d527d44f93c65d37e87645d2dcc80d1bf9d50d2927",
                    files=files)
    (out / "MANIFEST.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    build(args.out)
