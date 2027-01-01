"""Capture free-form outlines from a Qwen vision-language checkpoint."""
import argparse
import hashlib
import json
import pathlib
import re
import time

import torch
from PIL import Image
from transformers import AutoModelForImageTextToText, AutoProcessor

HERE = pathlib.Path(__file__).resolve().parent
SMOKE_IDS = {
    "photo-03-animal-en", "photo-07-tree_trunk_left-en", "photo-07-tree_trunk_right-en",
    "photo-15-building-en", "photo-11-animal-en", "photo-03-animal-en-no-image",
}

def read_rows(file):
    return [json.loads(line) for line in (HERE / file).read_text().splitlines() if line]

def capture(args):
    local = pathlib.Path(args.model).is_dir()
    if not local and (not args.revision or not re.fullmatch("[a-f0-9]{40}", args.revision)):
        raise ValueError("use an exact 40-character model revision for a remote model")
    torch.set_num_threads(args.cpu_threads)
    dtype = torch.bfloat16 if args.device == "cpu" else torch.float16
    model = AutoModelForImageTextToText.from_pretrained(
        args.model, revision=args.revision, dtype=dtype, attn_implementation="eager",
    ).to(args.device).eval()
    processor = AutoProcessor.from_pretrained(args.model, revision=args.revision)
    manifest = json.loads((HERE / "../real-photo-pilot-20261230/manifest.json").read_text())
    pins = {p["id"]: p["derivative_sha256"] for p in manifest}
    rows = read_rows("held.jsonl") + read_rows("controls.jsonl")
    if args.smoke:
        rows = [row for row in rows if row["id"] in SMOKE_IDS]
        assert {row["id"] for row in rows} == SMOKE_IDS
    if args.proposal_box and not args.smoke:
        raise ValueError("the proposal-box prompt is currently qualified only on the English smoke rows")
    with args.output.open("x", encoding="utf-8") as out, torch.inference_mode():
        for row in rows:
            content = []
            if row["image"] is not None:
                path = HERE / row["image"]
                if hashlib.sha256(path.read_bytes()).hexdigest() != pins[row["source_group"]]:
                    raise ValueError("image digest mismatch: " + row["id"])
                with Image.open(path) as photo:
                    if photo.size != (448,448):
                        raise ValueError("image size mismatch: " + row["id"])
                    image = photo.convert("RGB")
                content.append({"type":"image", "image": image})
            prompt = row["prompt"]
            if args.proposal_box:
                first = prompt.split(" Return only JSON", 1)[0]
                target = first.removeprefix("Mark ").removesuffix(" with one closed outline.")
                prompt = (
                    f"Locate {target}. If visible, return only a JSON array with one object "
                    'with "bbox_2d": [left, top, right, bottom] using integer coordinates from 0 to 1000 '
                    'relative to the full image. If the target is absent return {"status":"target_absent"}; '
                    'if the image is missing return {"status":"need_image"}.'
                )
            content.append({"type":"text", "text": prompt})
            chat = [{"role":"user", "content":content}]
            batch = processor.apply_chat_template(
                chat, add_generation_prompt=True, tokenize=True, return_dict=True, return_tensors="pt",
                enable_thinking=False,
            ).to(args.device)
            start = time.monotonic()
            output = model.generate(**batch, do_sample=False, max_new_tokens=args.max_new_tokens)
            continuation = output[:, batch["input_ids"].shape[1]:]
            answer = processor.batch_decode(
                continuation, skip_special_tokens=True, clean_up_tokenization_spaces=False,
            )[0]
            result = {
                "id":row["id"], "answer":answer, "model":args.model, "revision":args.revision,
                "new_tokens":int(continuation.shape[1]), "cap":args.max_new_tokens,
                "seconds":round(time.monotonic() - start, 3), "device":args.device, "smoke":args.smoke,
                "proposal_box":args.proposal_box,
            }
            print(json.dumps(result, ensure_ascii=False), file=out, flush=True)
            print(f'{row["id"]}: {result["new_tokens"]} tokens, {result["seconds"]} s', flush=True)

def main():
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--model", required=True)
    arg.add_argument("--revision")
    arg.add_argument("--output", type=pathlib.Path, required=True)
    arg.add_argument("--device", choices=["cpu", "cuda"], default="cuda")
    arg.add_argument("--max-new-tokens", type=int, default=768)
    arg.add_argument("--cpu-threads", type=int, default=4)
    arg.add_argument("--smoke", action="store_true")
    arg.add_argument("--proposal-box", action="store_true")
    capture(arg.parse_args())

if __name__ == "__main__":
    main()
