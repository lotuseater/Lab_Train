# Perception Test far questions v3: v2 re-split for a larger test (vision, 28 Dec 2026)

The rows of vision-perception-test-far-v2-questions-20261228 (foil, balanced far_where) pooled and split again by
video, so the test holds about 60 videos (literature, board 8355: on 66 rows from 11 videos a paired test can show only
20-30 point gains; about 360 rows from 60 videos show 10-15). Videos go to the test by a fixed hash (sha256 of
"far-v3|" and the video name): the first 60 videos that have far_where rows, and half of the videos that have only
far_gone_foil rows. Every video's rows stay together, so twins keep their offsets (checked).

- train.jsonl: 850 rows (far_where 694 from 61 videos, far_gone_foil 156 from 26), sha256 7db12316131e891b5aaf7ef581f2c61777107f105dfce6ba49e5832f8898698e
- valid.jsonl: 892 rows (far_where 696 from 60 videos, far_gone_foil 196 from 33), sha256 c2f126468945ef503d9c434a064d00f7fd9e4f08f131e9893199e9925da4129b

Rows and frames are v2's (frame paths prefixed by their package: train-20261223 or sample-20261223). The test now
holds videos of both packages; each study trains its own adapter from the train file, so no test video is trained on.
Source: Perception Test (CC BY 4.0).
