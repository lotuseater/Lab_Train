"""Deterministic topics21 replay replacement for BOARD 11315."""
import argparse
import gzip
import hashlib
import json
import re
import shutil
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

BANKS = {
    360: ("negation-sol-1229", "e924477e744e0bc23540ec41fee0cd8098f5acc4"),
    374: ("negation-scope-1230", "59c24396998f30ea4af7011f7c565d39963ee732"),
    375: ("negation-correlated-1230", "73ea529dfa527ae1b71d5d41e812aaf38b8f6aed"),
    377: ("negation-quantifiers-1230", "2998e0375c2636ab3bef1c4309b9d428aedf38b2"),
}
FIXTURES = ("general_text_lab_train", "eval_panel_v1", "eval_confirm_v1", "eval_check_v1", "eval_check_v2")
NEAR = "replay-21topic-near-compares-v2.jsonl"
BASE_SHA = "e1f581b6414609e22545a4e96d912ccf56dbbcd826d7aee1de07bc2e4c775f24"
NEAR_SHA = "5541f19a68eee79326dd15f7f082ea9de95c1bdc2194998054954a0365f7d404"
SEED = "11315"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def priority(*parts):
    return digest("\0".join((SEED, *map(str, parts))).encode())


def normalize(prompt):
    return " ".join(unicodedata.normalize("NFKC", prompt).casefold().split())


def json_lines(path):
    raw = path.read_bytes()
    if path.suffix == ".gz":
        raw = gzip.decompress(raw)
    return [json.loads(line) for line in raw.splitlines()]


def data_dir(root, number):
    return root / "reasoning-formal-curve-20261225" / BANKS[number][0] / "data"


def flatten(number, path, train):
    """Same model-facing prompt/answer projection as each source flattener."""
    for row in json_lines(path):
        lang, group = row["language"], row["group_id"]
        assert lang in {"en", "uk"}
        if number == 360:
            items = [(row["id"], row["prompt"], row["answer"] if train else None)]
        elif number == 377:
            items = [(v["ids"][i], v["prefix"] + (q["question"] if train else q) + "\nAnswer:",
                      v["answers"][i] if train else None)
                     for v in row["variants"] for i, q in enumerate(row["queries"])]
        else:
            items = [(q["id"], row["prefix"] + q["question"] + "\nAnswer:",
                      q["answer"] if train else None) for q in row["queries"]]
        for doc_id, prompt, gold in items:
            if train and (row["split"] != "train" or not re.match(r"^train[-/]", doc_id) or
                          gold not in {"true", "false", "unknown"}):
                raise ValueError(f"invalid training label or split, #{number}: {doc_id}")
            if not train and (row.get("split", "held") != "held" or not re.match(r"^held[-/]", doc_id)):
                raise ValueError(f"invalid held split, #{number}: {doc_id}")
            yield dict(id=f"lt{number}/{doc_id}", language=lang, group_id=f"lt{number}/{group}",
                       prompt=prompt, response=gold, topic=f"logic-lt{number}")


def read_logic(root):
    train, held, pins = [], [], {}
    for number, (_, rev) in BANKS.items():
        data = data_dir(root, number)
        paths = sorted(data.glob("train-*.jsonl"))
        tests = sorted(data.glob("held-[0-9]*.jsonl" if number == 360 else "held-input-*.jsonl"))
        if not paths or not tests:
            raise ValueError(f"missing source shards: {data}")
        train.extend(row for p in paths for row in flatten(number, p, True))
        held.extend(row for p in tests for row in flatten(number, p, False))
        pins[str(number)] = {"revision": rev, "files": {p.name: digest(p.read_bytes()) for p in paths + tests}}
    for field in ("id", "group_id"):
        if {row[field] for row in train} & {row[field] for row in held}:
            raise ValueError(f"train/held lineage overlap in {field}")
    if len({row["id"] for row in train}) != len(train):
        raise ValueError("duplicate teacher ID")
    return train, held, pins


def select_slots(groups, exclusions):
    active = {name: [i for i, row in entries if row["id"] not in exclusions]
              for name, entries in groups.items()}
    active = {name: indexes for name, indexes in active.items() if indexes}
    eligible_rows = sum(map(len, active.values()))
    row_target, group_target = round(eligible_rows / 4), round(len(active) / 4)
    double_target = row_target - group_target
    singles = defaultdict(list)
    doubles = []
    languages = Counter()
    for name, entries in groups.items():
        indexes = active.get(name, [])
        langs = [row["language"] for i, row in entries if i in indexes]
        languages.update(langs)
        if len(indexes) != len(entries):
            continue
        if len(entries) == 1:
            singles[langs[0]].append(indexes[0])
        elif len(entries) == 2 and set(langs) == {"en", "uk"}:
            doubles.append(dict(zip(langs, indexes, strict=True)))
    selected_pairs = sorted(doubles, key=lambda group: priority("pair", group["en"]))[:double_target]
    selected_singles = {}
    en_target = round(row_target * languages["en"] / eligible_rows)
    for lang, total in (("en", en_target), ("uk", row_target - en_target)):
        choices = sorted(singles[lang], key=lambda i: priority("single", i))
        selected_singles[lang] = choices[:total - double_target]
    if len(selected_pairs) != double_target or sum(map(len, selected_singles.values())) + 2*len(selected_pairs) != row_target:
        raise ValueError("insufficient complete topics21 groups for the matched replacement")
    return selected_pairs, selected_singles, eligible_rows, len(active)


def paired_sources(teacher):
    grouped = defaultdict(dict)
    for row in teacher:
        key = re.sub(r"/(?:en|uk)/", "/", row["id"], count=1)
        if key == row["id"] or row["language"] in grouped[key]:
            raise ValueError(f"unmatched language key: {row['id']}")
        grouped[key][row["language"]] = row
    if any(set(rows) != {"en", "uk"} for rows in grouped.values()):
        raise ValueError("source pairs are incomplete")
    return [rows for _, rows in sorted(grouped.items(), key=lambda item: priority("teacher-pair", item[0]))]


def build(root, source, fixtures, out):
    base_dir = root / "mixed-topic-27b/replay-21topic-20261225"
    raw = (base_dir / "train.jsonl.gz").read_bytes()
    if digest(raw) != BASE_SHA or digest((base_dir / NEAR).read_bytes()) != NEAR_SHA:
        raise ValueError("topics21 source pin mismatch")
    compare_paths = [fixtures / (name + ".jsonl") for name in FIXTURES]
    exclusions = {row["id"] for p in [base_dir / NEAR, *compare_paths] for row in json_lines(p)}
    teacher, held, pins = read_logic(source)
    held_prompts = {normalize(row["prompt"]) for row in held}
    if held_prompts.intersection(normalize(row["prompt"]) for row in teacher):
        raise ValueError("teacher prompt overlaps held")
    lines = gzip.decompress(raw).splitlines(keepends=True)
    groups = defaultdict(list)
    base_ids = set()
    for i, line in enumerate(lines):
        row = json.loads(line)
        if row["id"] in base_ids or normalize(row["prompt"]) in held_prompts:
            raise ValueError("base ID collision or held prompt overlap")
        base_ids.add(row["id"])
        groups[row["group_id"]].append((i, row))
    pairs, singles, eligible_rows, eligible_groups = select_slots(groups, exclusions)
    sources = paired_sources(teacher)
    use = Counter()
    replaced = {}
    def assign(slot, row):
        doc_id = f"topics21-logic-quarter/{slot:05d}/{row['id']}"
        old = json.loads(lines[slot])
        if old["id"] in exclusions or old["language"] != row["language"] or doc_id in base_ids:
            raise ValueError("invalid replacement slot")
        record = dict(row, id=doc_id, group_id=old["group_id"])
        replaced[slot] = record
        use[row["id"]] += 1
    for slots, rows in zip(pairs, sources, strict=False):
        for lang, slot in slots.items():
            assign(slot, rows[lang])
    if len(pairs) > len(sources):
        raise ValueError("cannot supply distinct bilingual replacements")
    for lang, slots in singles.items():
        population = [row for row in teacher if row["language"] == lang]
        ranking = sorted(population, key=lambda row: (use[row["id"]], priority(lang, row["id"])))
        for i, slot in enumerate(slots):
            assign(slot, ranking[i % len(ranking)])
    if len(use) != len(teacher) or not set(use).issubset(row["id"] for row in teacher):
        raise ValueError("teacher coverage mismatch")
    out.mkdir(parents=True, exist_ok=True)
    contents = b"".join((json.dumps(replaced[i], ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()
                        if i in replaced else line for i, line in enumerate(lines))
    pack = gzip.compress(contents, mtime=0)
    (out / "train.jsonl.gz").write_bytes(pack)
    shutil.copyfile(base_dir / NEAR, out / NEAR)
    manifest = {
        "base_sha256": BASE_SHA, "near_sha256": NEAR_SHA, "sources": pins,
        "fixture_sha256": {p.name: digest(p.read_bytes()) for p in compare_paths},
        "file_sha256": digest(pack), "rows": len(lines), "eligible_rows": eligible_rows,
        "eligible_groups": eligible_groups, "replaced_rows": len(replaced),
        "replaced_groups": len(pairs)+sum(map(len, singles.values())),
        "source_train_rows": len(teacher), "source_held_rows": len(held), "held_normalized_prompt_overlap": 0,
        "reuse_histogram": dict(sorted(Counter(use.values()).items())),
        "teacher_by_bank_language": dict(sorted(Counter(f"{row['topic']}/{row['language']}" for row in replaced.values()).items())),
        "seed": SEED,
        "license": "Base topics21 source terms retained; original logic sources as documented in their banks",
    }
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return manifest


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--root", type=Path, required=True)
    cli.add_argument("--source", type=Path)
    cli.add_argument("--fixtures", type=Path, required=True)
    cli.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "data")
    args = cli.parse_args()
    manifest = build(args.root, args.source or args.root, args.fixtures, args.out)
    print(json.dumps({k: v for k, v in manifest.items() if k != "sources"}, indent=2))
