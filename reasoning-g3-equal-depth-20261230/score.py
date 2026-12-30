"""Score an aligned JSONL file of id and answer against the complete held groups."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from verify import load


def score(rows, predictions):
    by_id = {}
    for prediction in predictions:
        identifier = prediction["id"]
        if identifier in by_id:
            raise ValueError(f"Duplicate prediction ID: {identifier}")
        by_id[identifier] = prediction["answer"]
    if by_id.keys() != {row["id"] for row in rows}:
        raise ValueError("Prediction IDs must exactly cover the selected panel files")

    groups = defaultdict(list)
    for row in rows:
        prediction = by_id[row["id"]]
        correct = isinstance(prediction, str) and prediction.strip() == row["answer"]
        groups[row["world_id"], row["wording"]["language"], row["depth"]].append(correct)

    strata = defaultdict(Counter)
    bilingual = defaultdict(list)
    for (world, language, depth), correct in groups.items():
        if len(correct) != 8:
            raise ValueError(f"Incomplete gold group: {world}/{language}")
        for key in (language, f"{language}/depth-{depth}"):
            strata[key].update(rows=8, correct_rows=sum(correct),
                               groups=1, complete_8=int(all(correct)))
        bilingual[world].append(all(correct))
    result = {"strata": dict(sorted(strata.items()))}
    if bilingual and all(len(pair) == 2 for pair in bilingual.values()):
        result["complete_16"] = sum(all(pair) for pair in bilingual.values())
        result["bilingual_worlds"] = len(bilingual)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("predictions", type=Path)
    parser.add_argument("--language", choices=("en", "uk", "both"), default="both")
    args = parser.parse_args()
    langs = ("en", "uk") if args.language == "both" else (args.language,)
    data = Path(__file__).resolve().parent / "data"
    rows = [row for lang in langs for row in load(data, f"held_{lang}")]
    with args.predictions.open(encoding="utf-8") as stream:
        print(json.dumps(score(rows, map(json.loads, stream)), indent=2, sort_keys=True))
