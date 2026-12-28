"""Build a versioned group-first CE pilot and measure its text-reader budget."""

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
import gzip
import hashlib
import json
import math
from pathlib import Path
import re
import unicodedata

from tokenizers import Tokenizer


HERE = Path(__file__).resolve().parent
SEED = "ce-pilot-20261228-v1"
CAPS = (160, 384, 512, 1024)
TOPIC_GROUPS = {
    "language": {"concise", "recall", "english-evidence", "ukrainian"},
    "arithmetic-units": {"analysis", "mathematics", "physics"},
    "short-reasoning": {"logic", "probability"},
}
PACK_TOPICS = {
    "proof": "logic", "and": "logic", "probability": "probability",
    "graph": "graph-binding", "transfer": "mathematics", "perspective": "mathematics",
    "open": "open-language",
}
QUOTAS = {
    "language": 1200, "arithmetic-units": 1200, "short-reasoning": 1200,
    "proof": 288, "and": 144, "probability": 128, "graph": 120, "transfer": 96,
    "open": 12,
}
LEGACY_GUARDS = ("topics21-near", "general_text_lab_train", "eval_panel_v1",
                 "eval_confirm_v1", "eval_check_v1", "eval_check_v2")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as stream:
        for line in stream:
            yield json.loads(line)


def data_sources(external):
    config = json.loads((HERE / "INPUTS.json").read_text())
    bases = {"public": HERE.parents[2], "local": HERE, "external": external}
    paths = {}
    for item in config["inputs"]:
        path = bases[item["scope"]] / item["path"]
        if digest(path) != item["sha256"]:
            raise ValueError(f"pinned input changed: {item['name']}")
        paths[item["name"]] = path
    return config, paths


def words(text):
    return tuple(re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", text).casefold()))


def grams(tokens, n):
    return {tokens[i:i+n] for i in range(len(tokens)-n+1)}


def original_group(row):
    group = row.get("group_id") or row.get("group") or row["id"]
    return re.sub(r"/(?:en|uk)$", "", group)


class HoldoutIndex:
    def __init__(self, paths):
        self.ids = set()
        self.groups = set()
        self.hashes = set()
        self.short_postings = defaultdict(set)
        self.long_postings = defaultdict(set)
        self.windows = []
        self.counts = {}
        for bank, path in paths.items():
            rows = 0
            for row in read(path):
                rows += 1
                if isinstance(row.get("id"), str):
                    self.ids.add(row["id"])
                group = row.get("group_id") or row.get("group")
                if group:
                    self.groups.add(original_group(row))
                # Historical fixtures can carry an explicit text field with appended answer.
                for text in dict.fromkeys(row[field] for field in ("prompt", "text", "response")
                                          if isinstance(row.get(field), str) and row[field]):
                    tokens = words(text)
                    self.hashes.add(tokens)
                    if len(tokens) >= 5:
                        short = grams(tokens, 5)
                        document = len(self.windows)
                        for gram in short:
                            self.short_postings[gram].add(document)
                        for gram in grams(tokens, 13):
                            self.long_postings[gram].add(document)
                        self.windows.append(short)
            self.counts[bank] = rows

    def collision(self, row):
        if row["id"] in self.ids or original_group(row) in self.groups:
            return "held-id-or-group"
        for field in ("prompt", "response"):
            tokens = words(row[field])
            if tokens in self.hashes and (field == "prompt" or len(tokens) >= 8):
                return "held-exact"
            five = grams(tokens, 5)
            if not five or (field == "response" and len(tokens) < 8):
                continue
            long_runs = (self.long_postings.get(gram, ()) for gram in grams(tokens, 13))
            long_hits = Counter(doc for postings in long_runs if len(postings) <= 8 for doc in postings)
            if long_hits and max(long_hits.values()) >= 3:
                return "held-near"
            distinct = {gram for gram in five if len(self.short_postings.get(gram, ())) <= 8}
            candidates = {doc for gram in distinct for doc in self.short_postings.get(gram, ())}
            for doc in candidates:
                other = self.windows[doc]
                if min(len(five), len(other)) * 2 < max(len(five), len(other)):
                    continue
                shared = len(distinct & other)
                if shared >= 3 and shared * 2 >= len(five) + len(other) - shared:
                    return "held-near"
        return None


def tokenize(tokenizer, rows):
    for start in range(0, len(rows), 256):
        batch = rows[start:start+256]
        prompts = [unicodedata.normalize("NFC", r["prompt"]) for r in batch]
        answers = ["\n" + unicodedata.normalize("NFC", r["response"]) for r in batch]
        if any(not p.strip() or not a.strip() for p, a in zip(prompts, answers, strict=True)):
            raise ValueError("empty prompt or answer")
        for row, prompt, answer in zip(batch, tokenizer.encode_batch(prompts, add_special_tokens=False),
                                       tokenizer.encode_batch(answers, add_special_tokens=False), strict=True):
            yield row, len(prompt.ids), len(answer.ids)


@dataclass(frozen=True)
class TextBudget:
    prompt: int
    answer: int

    def at(self, cap):
        kept_answer = min(self.answer, cap // 2)
        kept_prompt = min(self.prompt, max(8, cap - kept_answer))
        accepted = kept_answer > 0 and kept_prompt > 0 and kept_prompt + kept_answer >= 8
        return kept_prompt, kept_answer, accepted

    def complete(self, cap):
        prompt, answer, accepted = self.at(cap)
        return accepted and (prompt, answer) == (self.prompt, self.answer)


def scope(source, row):
    if source != "topics21":
        return source
    topic, group = row["topic"], original_group(row)
    for category, topics in TOPIC_GROUPS.items():
        if topic in topics:
            if topic == "ukrainian" and group.startswith("parent:"):
                return None
            return category
    return None


def accumulate_length(counter, budget):
    for cap in CAPS:
        prompt, answer, accepted = budget.at(cap)
        counter[f"{cap}/pieces"] += accepted
        counter[f"{cap}/full_premise"] += accepted and prompt == budget.prompt
        counter[f"{cap}/full_answer"] += accepted and answer == budget.answer
        counter[f"{cap}/both_full"] += budget.complete(cap)
        counter[f"{cap}/answer_label_tokens"] += answer if accepted else 0
    counter.update({"rows": 1, "uncut_prompt_tokens": budget.prompt, "uncut_answer_tokens": budget.answer})


def stable_order(item):
    return hashlib.sha256(f"{SEED}/{item}".encode()).hexdigest()


def choose_groups(category, groups, pool, quota):
    ordered = sorted(groups, key=stable_order)
    if category not in TOPIC_GROUPS:
        return ordered[:quota]
    profiles = defaultdict(list)
    for group_id in ordered:
        profile = tuple(sorted({row["language"] for _, _, row, _ in pool[group_id]}))
        profiles[profile].append(group_id)
    paired = profiles["en", "uk"][:quota // 2]
    monolingual_quota = (quota - len(paired)) // 2
    picked = paired + profiles["en",][:monolingual_quota] + profiles["uk",][:monolingual_quota]
    found = set(picked)
    return picked + [group for group in ordered if group not in found][:quota - len(picked)]


def write_gzip(path, rows):
    with path.open("wb") as raw, gzip.GzipFile(fileobj=raw, filename="", mode="wb", mtime=0) as zipped:
        for row in rows:
            zipped.write((json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n").encode())


def expected_multiplicities(groups, draws):
    """Expected histogram for marginal Binomial(draws, 1/groups) exposures."""
    p = 1 / groups
    value = math.exp(draws * math.log1p(-p))
    probabilities = {}
    for count in range(5):
        probabilities[str(count)] = groups * value
        value *= (draws - count) / (count + 1) * p / (1 - p)
    probabilities["5+"] = max(0, groups - sum(probabilities.values()))
    return {key: round(value, 3) for key, value in probabilities.items()}


def build(external, tokenizer_path, out):
    config, inputs = data_sources(external)
    if digest(tokenizer_path) != config["tokenizer_sha256"]:
        raise ValueError("pinned tokenizer changed")
    tokenizer = Tokenizer.from_file(str(tokenizer_path))
    paths = {name: path for name, path in inputs.items() if name not in PACK_TOPICS and name != "topics21"}
    held = HoldoutIndex(paths)
    native_exclusions = {row["id"] for name in LEGACY_GUARDS for row in read(inputs[name])}
    legacy_counts = defaultdict(Counter)
    candidate_lengths = defaultdict(Counter)
    rejected = defaultdict(Counter)
    pool = defaultdict(list)
    used_ids = set()
    release_inventory = {}
    for source in ("topics21", *PACK_TOPICS):
        rows = list(read(inputs[source]))
        if len({row["id"] for row in rows}) != len(rows):
            raise ValueError(f"duplicate IDs in {source}")
        legacy_member = 0
        for row, prompt, answer in tokenize(tokenizer, rows):
            budget = TextBudget(prompt, answer)
            identifier = row["id"]
            group = f"{source}/{original_group(row)}"
            if source == "topics21" and identifier not in native_exclusions:
                legacy_member += 1
                for key in ("all", f"{row['topic']}/{row['language']}"):
                    accumulate_length(legacy_counts[key], budget)
            category = scope(source, row)
            if category:
                accumulate_length(candidate_lengths[f"{source}/{category}/{row['language']}"], budget)
            pool[group].append((source, category, row, budget))
        release_inventory[source] = {
            "rows": len(rows), "native_id_eligible_rows": legacy_member,
            "membership": "topics21" if source == "topics21" else "opt_in",
        }

    eligible = defaultdict(list)
    allowed_group_lengths = Counter()
    for group_id, records in pool.items():
        source = records[0][0]
        categories = {category for _, category, _, _ in records}
        reason = None
        if len(categories) != 1 or None in categories:
            reason = "outside-strata-or-mixed-source-group"
        elif source == "perspective":
            reason = "reserved-same-update-diagnostic"
        elif any(row["id"].startswith(("lf1-", "lfx-")) for _, _, row, _ in records):
            reason = "reserved-holdout-namespace"
        else:
            reason = next(filter(None, (held.collision(row) for _, _, row, _ in records)), None)
            if not reason and not all(budget.complete(512) for _, _, _, budget in records):
                reason = "group-not-complete-at-512"
        if reason:
            for _, category, _, _ in records:
                rejected[category or source].update({f"{reason}/rows": 1})
            rejected[source].update({f"{reason}/groups": 1})
            continue
        category = next(iter(categories))
        allowed_group_lengths[category] += 1
        eligible[category].append(group_id)

    selected = {}
    for category, quota in QUOTAS.items():
        chosen = choose_groups(category, eligible[category], pool, quota)
        selected.update({group_id: category for group_id in chosen})
    ordered_groups = sorted(selected, key=stable_order)
    if not selected:
        raise ValueError("empty candidate mix")

    def export():
        for group_id in ordered_groups:
            category = selected[group_id]
            for source, _, row, budget in pool[group_id]:
                yield source, group_id, category, row, budget

    selection, training = [], []
    kept = defaultdict(Counter)
    group_sizes = Counter()
    draw_stats = defaultdict(Counter)
    for group_id in ordered_groups:
        members = pool[group_id]
        group_sizes[str(len(members))] += 1
        weight = 1 / (len(ordered_groups) * len(members))
        for _, _, row, budget in members:
            for key in ("all", f"{selected[group_id]}/{row['language']}", f"overall_language/{row['language']}"):
                draw_stats[key]["row_probability"] += weight
                draw_stats[key]["expected_supervised_tokens_per_draw"] += weight * budget.answer
    for source, group_id, category, row, budget in export():
        if row["id"] in used_ids:
            raise ValueError(f"repeated id selected: {row['id']}")
        used_ids.add(row["id"])
        out_row = {k: row[k] for k in ("id", "language", "prompt", "response")}
        out_row.update(topic=row["topic"] if source == "topics21" else PACK_TOPICS[source],
                       source_family=source, group_id=group_id)
        training.append(out_row)
        selection.append({"id": row["id"], "source": source, "group_id": group_id, "stratum": category,
                          "prompt_tokens": budget.prompt, "supervised_tokens": budget.answer})
        for key in ("all", f"{category}/{row['language']}", f"topic/{out_row['topic']}/{row['language']}"):
            accumulate_length(kept[key], budget)
    out.mkdir(parents=True, exist_ok=True)
    for name, data in (("train.jsonl.gz", training), ("selection.jsonl.gz", selection)):
        write_gzip(out / name, data)
    census = {
        "historical_topics21": legacy_counts, "sources": release_inventory,
        "before_candidate_filters": candidate_lengths, "candidate_rejections": rejected,
        "eligible_group_counts": allowed_group_lengths, "candidate": kept,
        "uniform_group_draw": {key: {field: round(value, 8) for field, value in stats.items()}
                               for key, stats in draw_stats.items()},
        "selected_groups_by_stratum": Counter(selected.values()), "group_size_histogram": group_sizes,
        "protected_rows": held.counts,
        "expected_groups_by_draw_count_with_replacement": {
            str(draws): expected_multiplicities(len(ordered_groups), draws) for draws in (8000, 16000, 32000)
        },
        "selection_seed": SEED, "candidate_cap": 512,
        "files": {name: digest(out / name) for name in ("train.jsonl.gz", "selection.jsonl.gz")},
    }
    (out / "CENSUS.json").write_text(json.dumps(census, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--external", type=Path, required=True)
    parser.add_argument("--tokenizer", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    build(args.external, args.tokenizer, args.out)
