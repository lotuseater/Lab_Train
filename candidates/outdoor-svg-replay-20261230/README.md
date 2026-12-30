# Outdoor SVG answer replay candidate

Text-to-image task targets transported as complete SVG documents. Derived only from Lab_Train #393 (`861ec25d8333c807519235eeffa270d54fa64af0`, archive Git blob `5537c408e7bd1d3148b9f0f717a39c7448a066b2`). License CC0-1.0. The model response is an image artifact when rendered. SVG is its transport format. The annotations and image designs are original.

- `train.jsonl.gz`: 96 complete draw_scene rows from 24 training families. Fields are id, group_id, language, topic, prompt, response. The prompt asks for an image and ends with an instruction for complete SVG in the same language.
- `held.jsonl`: 48 equivalent test rows from 12 held families. Never mix them into the replay archive. Image editing and picture reading remain in the multimodal source candidate.
- UTF-8 NFC prompts and 48 EN / 48 UK training rows. There are no repeated SVG references across train and held. The training targets contain 931–1127 ASCII bytes (96 responses, 48 unique SVGs). Size in bytes is not the number of model tokens.

## Admission

Stage C TextReader sees the prompt plus response. At source inspection its normal replay call caps the answer at half of replay_tokens. The usual 512 setting therefore leaves at most 256 answer tokens. Before admitting this candidate, run the exact selected model tokenizer and TextReader. Require zero dropped rows, no cut prompts, and every supervised answer intact through closing SVG tag. Verify code rendered as an image via the normal image-export path. Preserve group IDs, track replay dose separately and keep text retention controls. This candidate changes no active replay mix or Native catalog.

```sh
python3 export.py ../outdoor-scenes-image-tasks-20261230/outdoor-scenes-v1.zip /tmp/outdoor-svg-replay
gzip -cd train.jsonl.gz | cmp - /tmp/outdoor-svg-replay/train.jsonl
cmp held.jsonl /tmp/outdoor-svg-replay/held.jsonl
```
