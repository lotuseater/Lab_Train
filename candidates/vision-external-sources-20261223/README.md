# Vision external sources (2026-12-23)

Pinned references to real photos and videos kept at their publishers. No media
bytes are committed here; each folder holds one `source.json` that the registry
(`vision-data/registry.json`, role `external_source`) pins by Git blob SHA-1.
None is admitted for training. Gated sources wait for the data owner to accept
the publisher's terms.

| Need | Source | Where | Pin | Media licence | Annotation licence | Access | Size |
|---|---|---|---|---|---|---|---|
| vqa, dense_captions | `docci` | google/docci | `a0a43eaf3467` | CC-BY-4.0 | CC-BY-4.0 | open | 14,847 photos (9,647 train / 5,000 test / 200 qual) + 9,932 AAR images; long human-written descriptions |
| grounding, vqa | `open-images-v7` | https://storage.googleapis.com/openimages/web/index.html | `V7` | CC-BY-2.0 | CC-BY-4.0 | open | ~9M images; 1.9M densely annotated (boxes ~8.3/img, masks, 38.6M point labels on 1.4M images, localized narratives, relations) |
| grounding | `pixmo-points` | allenai/pixmo-points | `2b5c6931e790` | NOASSERTION | ODC-BY-1.0 | open | 2,376,222 rows of referring expression + pixel points (incl. counting) |
| real_images_cc0 | `megalith-10m` | madebyollin/megalith-10m | `dcdd5dc4381e` | CC0-1.0 / PDM / no known copyright restrictions / US Government work | MIT | open | ~10M Flickr photo links (photos only, SFW-filtered) |
| real_images_cc0 | `pd12m` | Spawning/PD12M | `867988b01138` | CC0-1.0 / public domain | CDLA-Permissive-2.0 | open | 12.4M public-domain/CC0 images with synthetic captions |
| video_temporal_grounding | `charades-sta` | https://prior.allenai.org/projects/charades | `Charades v1 + Charades-STA (Gao et al. 2017)` | LicenseRef-Charades | LicenseRef-Charades | gated_terms | 6,672 indoor videos, 16,128 query-moment pairs |
| video_temporal_grounding | `didemo` | friedrichor/DiDeMo | `817ba686cc7a` | NOASSERTION | NOASSERTION | open | 10,464 videos of 25-30 s, 26,892 moments, 40,543 sentences, 5-second segment granularity |
| video_temporal_grounding | `qvhighlights` | https://github.com/jayleicn/moment_detr | `QVHighlights v1 (NeurIPS 2021 release)` | NOASSERTION | CC-BY-NC-SA-4.0 | open | 10,148 YouTube videos (150 s segments), 10,310 queries, 18,367 moments, saliency scores |
| video_temporal_grounding, grounding | `xs-vid-v1` | lanlanlan23/XS-VID | `bacc45271f21` | CC-BY-4.0 | CC-BY-4.0 | open | 38 videos, ~12K frames, ~251K boxes (49K extremely small <12^2 px); 8 categories; 10 scene types |
| video_temporal_grounding, grounding | `xs-vid-v2` | lanlanlan23/XS-VID-v2 | `d6cbae5448f8` | CC-BY-4.0 | CC-BY-4.0 | open | 222,924 real aerial video frames in 16 tar archives (~34 GB with extraction); COCO-VID boxes, track_id trajectories, MOT/SOT tracks; 7 categories incl. ignore |
| video_real_clips | `openvid-1m` | nkp37/OpenVid-1M | `d8a63bd22989` | NOASSERTION | CC-BY-4.0 | open | ~1M real clips >=512x512 with captions (433K 1080p OpenVidHD); multi-TB |
| image_editing | `magicbrush` | osunlp/MagicBrush | `6c254560879d` | NOASSERTION | CC-BY-4.0 | open | 10,388 manually annotated edit turns (8,807 train / 528 dev / 1,053 test), multi-turn, with masks; ~30 GB |
| image_editing | `omniedit` | TIGER-Lab/OmniEdit-Filtered-1.2M | `82455c6cd66d` | NOASSERTION | MIT | open | 1,202,797 train + 700 dev pairs, 7 edit skills, any aspect ratio, ~2.85 TB |
| image_editing | `ultraedit` | BleachNick/UltraEdit | `6889505ddb84` | NOASSERTION | CC-BY-4.0 | open | ~4M (per paper) free-form + region-based edit triples with CLIP/DINO/SSIM quality scores |

Recommended starting points: XS-VID v2 (CC BY 4.0, real aerial video with
tracks, for temporal and grounding questions), DOCCI and PD12M (CC BY 4.0 and
CC0 real photos for question generation), Open Images V7 (boxes, masks,
points), PixMo-Points (pointing/counting, research use) and MagicBrush
(human edit instructions; its test split must never enter training).
