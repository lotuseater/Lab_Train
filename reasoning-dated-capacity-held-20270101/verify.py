"""Independently verify paired capacities, bitemporal answers and disjointness."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import re

from audit import FILES, PIN346, PIN348, ROOT, read_pin, visible_payload
from build import ARMS, WIDTHS, digest

EVENT = re.compile(r"Bin (C\d+): (dated|undated) quantity (\d+)\.")
CUTOFF = {
    "en": re.compile(r"Observation day: (\d+)\. Requested day: (\d+)\.\nWhat quantity is recorded for bin (C\d+)\?"),
    "uk": re.compile(r"День спостереження: (\d+)\. Запитаний день: (\d+)\.\nЯку кількість записано для комірки (C\d+)\?"),
}


def oracle(history, code, observed, effective):
    # Reverse lookup of the last observed assertion independently for each
    # support. A withdrawn or expired latest version shadows its predecessors.
    if history is None:
        return "UNKNOWN"
    for support in {e["support"] for e in history["events"]}:
        candidates = [e for e in history["events"] if e["support"] == support and e["episode"] <= observed]
        if not candidates:
            continue
        last = max(candidates, key=lambda e: e["episode"])
        if last["op"] != "put" or not last["from"] <= effective < last["until"]:
            continue
        match = EVENT.fullmatch(last["text"])
        if match and match[1] == code:
            return "UNDATED" if match[2] == "undated" else match[3]
    return "UNKNOWN"


def norm(text):
    return " ".join(text.casefold().split())


def verify(repo, data):
    manifest = json.loads((data / "MANIFEST.json").read_text())
    entries = {}
    for name, expected in manifest["files"].items():
        blob = (data / name).read_bytes()
        rows = [json.loads(line) for line in gzip.decompress(blob).splitlines()]
        assert expected == {"rows": len(rows), "sha256": digest(blob)}
        entries[name] = rows

    past_ids, past_prompts, past_states = set(), set(), set()
    validation_inputs = set(entry for pins in FILES.values() for entry in pins)
    validation_inputs.add((PIN346, f"{ROOT}/stage-c-held-restoration-v1/prompts.jsonl.gz"))
    validation_inputs.update((PIN348, f"{ROOT}/stage-c-held-restoration-48-v1/shard-{i:02d}/prompts.jsonl.gz")
                             for i in range(1, 7))
    for pin, path in sorted(validation_inputs):
        _, rows = read_pin(repo, pin, path)
        for row in rows:
            past_ids.add(row["id"])
            if "prompt" in row:
                past_prompts.add(norm(row["prompt"]))
            if row.get("history"):
                past_states.add(visible_payload(row["history"]))

    prompts = entries["quality/prompts.jsonl.gz"]
    keys = entries["quality/key.jsonl.gz"]
    assert all(set(p) == {"id", "prompt", "max_new_tokens"} for p in prompts)
    assert [p["id"] for p in prompts] == [k["id"] for k in keys]
    assert len(set(k["id"] for k in keys)) == len(keys)
    assert not {k["id"] for k in keys} & past_ids
    assert not {norm(p["prompt"]) for p in prompts} & past_prompts

    by_prompt = {p["id"]: p["prompt"] for p in prompts}
    arms = {arm: {row["id"]: row for row in entries[f"quality/{arm}.jsonl.gz"]} for arm in ARMS}
    assert all(list(arm) == list(by_prompt) for arm in arms.values())
    worlds, donors = defaultdict(set), defaultdict(list)
    scope_counts, widths = Counter(), Counter()
    for key in keys:
        ident, lang = key["id"], key["language"]
        prompt = by_prompt[ident]
        cutoff = CUTOFF[lang].search(prompt)
        assert cutoff and cutoff[3] == key["code"]
        observed, effective = int(cutoff[1]), int(cutoff[2])
        width = key["visible_nodes"]
        assert width in WIDTHS
        scope_counts[key["scope"]] += 1
        widths[width] += 1
        worlds[key["world_id"]].add(lang)
        donors[key["swap_pair_id"], lang].append(ident)
        assert oracle(None, key["code"], observed, effective) == key["answers"]["absent"]
        for arm, rows in arms.items():
            packet = rows[ident]
            assert set(packet) == {"id", "prompt_sha256", "history"}
            assert packet["prompt_sha256"] == digest(prompt.encode())
            h = packet["history"]
            assert (h["observed_at"], h["valid_at"]) == (observed, effective)
            payload = visible_payload(h)
            assert len(payload) == width and payload not in past_states
            prediction = oracle(h, key["code"], observed, effective)
            assert prediction == key["answers"][arm]
            assert "XEXPIRED:" not in "".join(e[-1] for e in payload)
            if arm == "correct":
                expected_at_slot = key["target_support"] + int(key["scope"] == "unknown")
                assert payload[key["query_slot"]][0] == expected_at_slot
                # Verify that observing the future revision would change the
                # answer at the same valid date, for the two designated cells.
                if key["scope"] in ("retrospective", "unknown"):
                    assert oracle(h, key["code"], 13, effective) != prediction
        assert key["answers"]["correct"] != key["answers"]["stale"]
        assert key["answers"]["correct"] != key["answers"]["swapped"]

    assert len(worlds) == manifest["worlds"] and all(languages == {"en", "uk"} for languages in worlds.values())
    assert len(donors) == manifest["swap_pairs"] * 2
    for a, b in donors.values():
        assert arms["swapped"][a]["history"] == arms["correct"][b]["history"]
        assert arms["swapped"][b]["history"] == arms["correct"][a]["history"]
        assert by_prompt[a] == by_prompt[b]

    rejects = entries["rejection/correct.jsonl.gz"]
    assert len(rejects) == 1 and len(visible_payload(rejects[0]["history"])) == 65
    assert rejects[0]["id"] not in by_prompt
    assert len(entries["rejection/prompts.jsonl.gz"]) == 1
    assert entries["rejection/prompts.jsonl.gz"][0]["id"] == rejects[0]["id"]
    return {"worlds": len(worlds), "independent_swap_pairs": len(donors) // 2,
            "rows_per_present_arm_by_visible_width": dict(widths),
            "rows_per_scope": dict(scope_counts), "all_stale_and_swapped_change_reference": len(keys),
            "absent_correct_is_unknown": scope_counts["unknown"], "quality_used_as_training": False,
            "past_collision_counts": {"ids": 0, "normalized_prompts": 0, "visible_payloads": 0},
            "rejection_visible_nodes": 65}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--repo", type=Path, required=True)
    cli.add_argument("--data", type=Path, required=True)
    args = cli.parse_args()
    print(json.dumps(verify(args.repo, args.data), indent=2, sort_keys=True))
