"""Build the second independent visual-history panel from pinned source selections."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

from acquire_extension import known

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "independent-photo-history-v1"))

from assets import lines, scout
from build_sequences import GAPS, build
from pack_photos import materialize
from verify import rows, verify

HOME = Path(__file__).resolve().parent


def qualify(args):
    report = verify(args, source_history=known, splits=("train",))
    frames = {row["id"]: row for row in rows(args.data / "frames.jsonl.gz")}
    report["distinct_distractor_photos"] = {}
    for gap in GAPS:
        path = args.data / "train" / f"gap-{gap}" / "inputs.jsonl.gz"
        for row in rows(path):
            photo = frames[row["frames"][-1]]["photo_id"]
            distractors = [frames[frame]["photo_id"] for frame in row["frames"][2:-1]]
            if photo in distractors or len(set(distractors)) != gap:
                raise ValueError(f"repeated distractor source: {row['id']}")
        report["distinct_distractor_photos"][f"gap-{gap}"] = gap
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    modes = cli.add_subparsers(dest="mode",required=True)
    sc = modes.add_parser("scout")
    for name in ("repo","cache","zips","receipt","out"):
        sc.add_argument(f"--{name}",type=Path,required=True)
    pack = modes.add_parser("pack")
    for name in ("repo","cache","zips","assets","out"):
        pack.add_argument(f"--{name}",type=Path,required=True)
    pack.add_argument("--frames",type=Path)
    qa = modes.add_parser("verify")
    for name in ("repo","zips","assets","data","frames","tokenizer","encoder"):
        qa.add_argument(f"--{name}",type=Path,required=True)
    args = cli.parse_args()
    if args.mode == "scout":
        scout(args,source_history=known,quotas=(12,8))
    elif args.mode == "pack":
        selection = HOME/"selection.jsonl"
        if any(row["split"] != "train" for row in lines(selection)):
            raise ValueError("v2 accepts only source-screened TRAIN selections")
        materialize(args.repo,args.zips,args.cache,args.assets,selection=selection,
                    source_history=known,asset_id="independent-photo-history-v2-assets")
        build(args.assets,args.out,args.frames,panel_id="independent-photo-history-v2",splits=("train",))
    else:
        print(json.dumps(qualify(args),sort_keys=True,indent=2))
