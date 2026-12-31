"""Audit exact matched context and independently solve the decoded focused rule."""
from collections import Counter, defaultdict
import gzip
import hashlib
from itertools import product
import json
import re

from build import HOME, pinned

TAG = r"(Qov[a-z]{3})"
EN_STATE = r"(on|off|open|closed)"
UK_STATE = r"(увімкнена|вимкнена|відкрита|закрита)"
EN_ATOM = rf"indicator {TAG} is {EN_STATE}"
UK_ATOM = rf"позначка {TAG} {UK_STATE}"
EN = (
    rf"If {EN_ATOM} in a file, {EN_ATOM} in that file\.",
    rf"In a given file, if {EN_ATOM}, {EN_ATOM}\.",
    rf"When {EN_ATOM} in a file, {EN_ATOM} there\.",
    rf"For any given file, when {EN_ATOM}, {EN_ATOM}\.",
)
UK = (
    rf"Якщо в справі {UK_ATOM}, то в цій справі {UK_ATOM}\.",
    rf"У кожній справі, якщо {UK_ATOM}, то {UK_ATOM}\.",
    rf"Коли у справі {UK_ATOM}, там {UK_ATOM}\.",
    rf"Для кожної справи діє правило: якщо {UK_ATOM}, то {UK_ATOM}\.",
)
COMPLEMENT = {"on": "off", "open": "closed", "увімкнена": "вимкнена", "відкрита": "закрита"}


def segments(row):
    encoded = row["prompt"].encode()
    ends = [0, *row["statement_ends"], row["question_end"], len(encoded)]
    assert all(a < b for a, b in zip(ends[:-1], ends[1:], strict=True))
    return [encoded[a:b].decode() for a, b in zip(ends[:-1], ends[1:], strict=True)]


def models(records, who, goal):
    variables = sorted({v for slot, f in records for k, v in f.items() if k != "who"})
    solutions = set()
    for values in product((False, True), repeat=len(variables)):
        assignment = dict(zip(variables, values, strict=True))
        for slot, f in records:
            if slot == "r_fact":
                if f["who"] == who and not assignment[f["trait"]]:
                    break
            elif assignment[f["trait"]] and assignment[f["trait2"]] != (slot == "r_if"):
                break
        else:
            solutions.add(assignment[goal])
    return {frozenset((True,)): "true", frozenset((False,)): "false",
            frozenset((True, False)): "unknown"}[frozenset(solutions)]


def main():
    store = HOME / "data"
    manifest = json.loads((store / "MANIFEST.json").read_bytes())
    payload = (store / "train.jsonl.gz").read_bytes()
    assert hashlib.sha256(payload).hexdigest() == manifest["sha256"]
    candidate = list(map(json.loads, gzip.decompress(payload).splitlines()))
    totals, forms = Counter(), Counter()
    whole_prompts = [set(), set()]
    focus_text = [defaultdict(Counter), defaultdict(Counter)]
    for src, mate in zip(pinned(), candidate, strict=True):
        assert mate["id"] == src["id"] + "/ordinary" and mate["source_id"] == src["id"]
        for key in ("formal", "answer", "statements", "question", "world_id", "group_id", "split", "subject"):
            assert mate[key] == src[key]
        lang = src["wording"]["language"]
        assert mate["wording"]["language"] == lang and mate["split"] == "train"
        idx = src["contrast"]["statement_index"]
        original, ordinary = segments(src), segments(mate)
        assert original[:idx] + original[idx+1:] == ordinary[:idx] + ordinary[idx+1:]
        hits = [(form, match) for form, pattern in enumerate(EN if lang == "en" else UK)
                if (match := re.fullmatch(pattern, ordinary[idx].strip()))]
        (form, match), = hits
        a, before, b, after = match.groups()
        assert before in COMPLEMENT and after in (before, COMPLEMENT[before])
        heading = original[0].split(". ", 1)[0]
        assert heading.endswith(f"{before} {'and' if lang == 'en' else 'або'} {COMPLEMENT[before]}")
        statement = ["r_if" if before == after else "r_ifnot", {"trait": a, "trait2": b}]
        assert statement == mate["statements"][idx]
        assert mate["contrast"] == {
            "family": src["contrast"]["family"], "sign": int(before != after), "surface_not": 0,
            "consequence_first": 0, "unbound": src["contrast"]["unbound"],
            "statement_index": idx, "ordinary_form": form,
        }
        q = mate["question"][1]
        assert models(mate["statements"], q["who"], q["trait"]) == mate["answer"]
        forms[lang, statement[0], form] += 1
        totals[lang, "questions"] += 1
        totals[lang, "question_roles"] += len(q)
        for slot, fields in mate["statements"]:
            totals[lang, slot] += 1
            totals[lang, "statement_roles"] += len(fields)
        for arm, (text, key) in enumerate(((original, src["prompt"]), (ordinary, mate["prompt"]))):
            whole_prompts[arm].add(key)
            focus_text[arm][src["world_id"]][text[idx]] += 1
    assert len(candidate) == manifest["rows"] == 4096
    assert all(len(prompts) == len(candidate) for prompts in whole_prompts)
    for arm in focus_text:
        assert len(arm) == manifest["worlds"] == 128
        assert all(len(spans) == 16 and set(spans.values()) == {2} for spans in arm.values())
    assert len(forms) == 16 and set(forms.values()) == {256}
    for lang in ("en", "uk"):
        assert {k: n for (l, k), n in totals.items() if l == lang} == {
            "questions": 2048, "question_roles": 4096, "r_fact": 4096,
            "r_if": 3072, "r_ifnot": 3072, "statement_roles": 20480,
        }
    return {"worlds": 128, "pairs": len(candidate), "distinct_focus_per_world_both_languages": 16,
            "repetitions_per_distinct_focus": 2, "rows_per_language_sign_and_ordinary_form": 256,
            "matched_per_language": {lang: {k: n for (l, k), n in totals.items() if l == lang}
                                     for lang in ("en", "uk")}}


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True, indent=2))
