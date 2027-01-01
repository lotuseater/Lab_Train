"""Generate answer-free Native dated-memory capacity inputs and separate keys."""
from argparse import ArgumentParser
from itertools import product
from hashlib import sha256
import gzip
import json
from pathlib import Path
import random

VERSION = "dated-capacity-held-v1"
SEED = 1370101
WIDTHS = (8, 16, 32, 48, 64)
POSITIONS = ("early", "middle", "late")
ARMS = ("correct", "stale", "swapped")
CAP = 16
UNBOUNDED = 9223372036854775806


def canonical(r):
    return json.dumps(r, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def digest(data):
    return sha256(data).hexdigest()


def put(support, episode, code, value, start=1, end=40, undated=False):
    text = f"Bin {code}: {'undated' if undated else 'dated'} quantity {value}."
    return dict(support=support, episode=episode, op="put", text=text, **{"from": start, "until": end})


def make_history(rng, n, rank, code, scope, earlier, later):
    at = 10 if scope in ("current", "unknown") else 4
    effective = 10 if at == 10 else 5
    target = 10 * (rank + 1)
    common = [put(10 * (i + 1), 1, f"X{i:02d}", rng.randrange(100, 999))
              for i in range(n) if i != rank]
    common.append(put(900, 1, "XEXPIRED", 197, end=5))
    shadow = put(target + 1, 7, "XRESERVE", 586)
    old = put(target, 2, code, earlier)
    if scope == "current":
        expected, stale_answer = str(later), str(earlier)
        actual = [old, put(target, 7, code, later, start=6)]
        stale = [old]
    elif scope == "retrospective":
        expected, stale_answer = str(earlier), str(later)
        actual = [old, put(target, 7, code, later, start=3)]
        # Timestamp-blind restore: backdate only the new value.
        stale = [put(target, 2, code, later)]
    elif scope == "unknown":
        expected, stale_answer = "UNKNOWN", str(earlier)
        actual = [old, dict(support=target, episode=7, op="withdraw"), shadow,
                  put(target, 12, code, later, start=6)]
        stale = [old]
    else:
        expected, stale_answer = "UNDATED", str(earlier)
        actual = [old, put(target, 3, code, later, start=0, end=UNBOUNDED, undated=True)]
        stale = [old]

    def history(events):
        return dict(episode=15, events=sorted([*common, *events], key=lambda e: (e["episode"], e["support"])),
                    observed_at=at, valid_at=effective)

    return history(actual), history(stale), expected, stale_answer


def prompt(code, history, lang):
    at, effective = history["observed_at"], history["valid_at"]
    if lang == "en":
        return ("Check the stored warehouse log. Use the version known by the observation day and valid on the "
                "requested day. If there is no matching visible record, answer UNKNOWN. If the record is marked "
                "undated, answer UNDATED. Otherwise give only the number.\n"
                f"Observation day: {at}. Requested day: {effective}.\nWhat quantity is recorded for bin {code}?")
    return ("Перевірте збережений складський журнал. Використайте версію, відому на день спостереження та чинну "
            "на запитаний день. Якщо відповідного видимого запису немає, відповідайте UNKNOWN. Якщо у записі "
            "немає дати, відповідайте UNDATED. В інших випадках наведіть лише число.\n"
            f"День спостереження: {at}. Запитаний день: {effective}.\nЯку кількість записано для комірки {code}?")


def row_records(rng, width, position, frame, code):
    rank = {"early": 0, "middle": width // 2, "late": width - 1}[position]
    scopes = ("current", "unknown") if frame == "recent" else ("retrospective", "undated")
    values = rng.sample(range(101, 999), 4)
    candidates = [make_history(rng, width, rank, code, s, *values[i*2:i*2+2])
                  for i, s in enumerate(scopes)]
    group = f"dated-capacity/{width}/{position}/{frame}"
    for i, scope in enumerate(scopes):
        correct, stale, answer, stale_answer = candidates[i]
        swapped, _, swapped_answer, _ = candidates[1-i]
        world = f"{group}/{scope}"
        for lang in ("en", "uk"):
            ident = "dc-" + digest(f"{VERSION}/{world}/{lang}".encode())[:20]
            words = prompt(code, correct, lang)
            packet = dict(id=ident, prompt=words, max_new_tokens=CAP)
            histories = {
                arm: dict(id=ident, prompt_sha256=digest(words.encode()), history=history)
                for arm, history in zip(ARMS, (correct, stale, swapped), strict=True)
            }
            key = dict(id=ident, world_id=world, swap_pair_id=group, language=lang, visible_nodes=width,
                       query_slot=rank, position=position, scope=scope, code=code,
                       target_support=10 * (rank + 1),
                       answers=dict(correct=answer, stale=stale_answer, swapped=swapped_answer, absent="UNKNOWN"))
            yield packet, histories, key


def write(path, rows):
    blob = gzip.compress("".join(canonical(r) + "\n" for r in rows).encode(), mtime=0)
    path.write_bytes(blob)
    return {"rows": len(rows), "sha256": digest(blob)}


def build(out):
    rng = random.Random(SEED)
    cells = list(product(WIDTHS, POSITIONS, ("recent", "past")))
    codes = [f"C{x}" for x in rng.sample(range(10000, 99999), len(cells) + 1)]
    quality = {name: [] for name in ("prompts", *ARMS, "key")}
    for (width, position, frame), code in zip(cells, codes[:-1], strict=True):
        for packet, histories, key in row_records(rng, width, position, frame, code):
            quality["prompts"].append(packet)
            quality["key"].append(key)
            for arm, history in histories.items():
                quality[arm].append(history)
    reject_prompt, reject_histories, _ = next(row_records(rng, 65, "early", "recent", codes[-1]))
    groups = {"quality": quality, "rejection": {"prompts": [reject_prompt],
                                                "correct": [reject_histories["correct"]]}}
    out.mkdir(parents=True, exist_ok=True)
    specs = {}
    for group, artifacts in groups.items():
        (out / group).mkdir(exist_ok=True)
        for name, rows in artifacts.items():
            rel = f"{group}/{name}.jsonl.gz"
            specs[rel] = write(out / rel, rows)
    manifest = dict(id=VERSION, split="held-only", seed=SEED, widths=WIDTHS, worlds=60, swap_pairs=30,
                    cap=CAP, fit_context=512, license="lab-generated", files=specs,
                    absent_control="Native dated_free emits history_absent for every prompt",
                    rejection_expected_capacity=64, rejection_visible_nodes=65)
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    build(args.out)
