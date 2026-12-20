"""Build two separate specialist candidates, retaining all public splits and provenance."""
import argparse
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import json
import tempfile
from pathlib import Path

import braided
import entailment
import lots
import recording
import worked
from worked import normalize, prompt_hash, require

HERE = Path(__file__).resolve().parent
VERSION = "20261220"
CLEAN = "reasoning-checked-" + VERSION
EXTRA = "reasoning-supplement-" + VERSION
CONTROLS = {"train_candidate": "train", "public_dev": "dev-select"}
NEW = ("braided-paths", "braided-loops", "conditional-entailment", "copy-then-record", "two-draw-lots")


def line(record):
    return (json.dumps(record, sort_keys=True, ensure_ascii=False) + "\n").encode()


def pretty(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, indent=2) + "\n"


def receipt(data):
    return dict(rows=data.count(b"\n"), sha256=sha256(data).hexdigest())


def validate(rows):
    seen, prompts, sides = set(), set(), defaultdict(set)
    for r in rows:
        require(r["split"] in worked.SPLITS and r["lang"] in ("en", "uk"), "invalid split or language")
        require(r["id"] and r["id"] not in seen and r["cluster"], "duplicate id or missing identity")
        prompt = normalize(r["prompt"])
        require(prompt and prompt not in prompts and r["answer"].strip(), "repeated or empty prompt or empty answer")
        seen.add(r["id"])
        prompts.add(prompt)
        sides[r["cluster"]].add(r["split"] == "train")
    require(all(len(v) == 1 for v in sides.values()), "training cluster crosses the evaluation boundary")
    return prompts


def supplement(blocked):
    groups, languages, files = defaultdict(set), Counter(), defaultdict(bytearray)
    bank = []
    for module in (braided, entailment, lots, recording):
        for r in module.rows():
            family, split, lang = r["family"], r["split"], r["language"]
            require(family in NEW and split in CONTROLS and lang in ("en", "uk"), "unknown control")
            require(normalize(r["problem"]) not in blocked, "control matches worked bank")
            files[split].extend(line(r))
            group = r["group_id"]
            groups[family, split].add(group)
            languages[group, lang] += 1
            # Explicit conversion: never default unrecognized split labels to train.
            prompt = r["problem"] + "\n"
            digest = prompt_hash(prompt)
            bank.append(dict(id=r["id"], bank=EXTRA, kind=r["topic"], topic=r["topic"], family=family,
                             cluster=group, lang=lang, split=CONTROLS[split], writer="program:" + family,
                             licence="lab-generated", source=module.__name__ + ".py", pack_row_id=digest,
                             question_sha256=digest, prompt=prompt, answer=r["answer"]))
    validate(bank)
    coverage = {}
    for (family, split), ids in sorted(groups.items()):
        require(all(languages[g, "en"] == languages[g, "uk"] for g in ids), "unpaired languages")
        coverage[family + "/" + split] = dict(groups=len(ids), rows=sum(2*languages[g, "en"] for g in ids))
    # Avoid a family or language prefix if a bank reader samples the start of the file.
    bank.sort(key=lambda r: sha256(r["id"].encode()).digest())
    return bank, coverage, files


def make_bank(name, rows, attribution, out):
    digest = sha256()
    by_split = defaultdict(sha256)
    counts = Counter()
    data = bytearray()
    for r in rows:
        raw = line(r)
        digest.update(raw)
        by_split[r["split"]].update(raw)
        counts[r["split"]] += 1
        if out:
            data.extend(raw)
    manifest = dict(bank=name, version=VERSION, rows=len(rows), status="candidate",
                    sha256={"rows-00000.jsonl": digest.hexdigest()},
                    writers=Counter(r["writer"] for r in rows), licences=Counter(r["licence"] for r in rows),
                    licence_evidence=attribution, split_counts=counts,
                    split_sha256={k: h.hexdigest() for k, h in by_split.items()},
                    train_languages=Counter(r["lang"] for r in rows if r["split"] == "train"),
                    train_topics=Counter(r["topic"] for r in rows if r["split"] == "train"))
    if name == CLEAN:
        manifest["source_uncompressed_sha256"] = worked.SHA
    if out:
        out.mkdir()
        (out / "rows-00000.jsonl").write_bytes(data)
        (out / "MANIFEST.json").write_text(pretty(manifest), encoding="utf-8")
    return manifest


def run(out=None):
    source, attribution = worked.load()
    blocked = validate(source)
    clean, dropped, report = worked.select(source)
    blocked.update(validate(clean))
    def untouched(rows):
        return [r for r in rows if r["split"] != "train"]

    require(untouched(clean) == untouched(source), "changed original evaluation row or order")
    extra, coverage, files = supplement(blocked)
    validate(clean + extra)
    exclusions = b"".join(map(line, dropped))
    if out:
        out.mkdir(parents=True, exist_ok=False)
        (out / "excluded.jsonl").write_bytes(exclusions)
        for split, data in files.items():
            (out / (split + ".jsonl")).write_bytes(data)
    generated = {"attribution": "Original bilingual Lab synthetic problems, no external text or model outputs."}
    summary = dict(source_sha256=worked.SHA, source_splits=worked.SPLITS, audit=report,
                   exclusions=receipt(exclusions), supplemental_coverage=coverage,
                   controls={s: receipt(data) for s, data in files.items()},
                   checked=make_bank(CLEAN, clean, attribution, out / "checked" if out else None),
                   supplement=make_bank(EXTRA, extra, generated, out / "supplement" if out else None))
    if out:
        (out / "REPORT.json").write_text(pretty(summary), encoding="utf-8")
    return summary


def check_mirror(report):
    for stem, expected in {**report["controls"], "excluded": report["exclusions"]}.items():
        with gzip.open(HERE / "data" / (stem + ".jsonl.gz"), "rb") as f:
            require(receipt(f.read()) == expected, "stored data mismatch: " + stem)


def verified(out=None):
    """Publish only after matching the pinned report and all three compressed mirrors."""
    def verify(result):
        expected = json.loads((HERE / "REPORT.json").read_bytes())
        require(expected == result, "build differs from the committed report")
        check_mirror(result)
        return result

    if out is None:
        return verify(run())
    if out.exists() or out.is_symlink():
        raise FileExistsError(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as scratch:
        staged = Path(scratch) / "bank"
        result = verify(run(staged))
        staged.rename(out)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, help="New directory for bank_ids.py inputs, audit metadata and controls")
    args = p.parse_args()
    print(pretty(verified(args.out)), end="")
