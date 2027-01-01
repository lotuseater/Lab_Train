# Photo gate risk calibration

Source-disjoint English/Ukrainian calibration data for Learning Lab BOARD 13966 and 13976. Each photo is a cluster. A reciprocal pair keeps the final photo and question fixed while reversing its two cue frames. A second view swaps the exact foreground and background cue coordinates. All available instance masks are checked around the selected background. The chosen calibration backgrounds were also visually reviewed.

This calibration may be used to choose one gate policy at the foreground coverage of the prior #537 gate. Record the exact selection rule, prior and candidate gate versions, foreground coverage, threshold and all hashes before final scoring. Report background false positives and both-correct pairs by source, alongside IoU and boundary F1 at three original photo pixels. Report mask scores on accepted foregrounds and on all foregrounds, assigning zero for missed foregrounds in the latter measure.

Runner input uses only `data/calibration/inputs.jsonl.gz` and its frame IDs. `key.jsonl.gz` contains calibration labels. The full upstream annotation PNGs and inverse-view geometry are in `native-masks`. For a mask scored in source coordinates, undo the view offset, reflection and centering, crop the padded canvas at the recorded crop offset, then map to the original photo raster by nearest neighbor. Map the untouched upstream annotation to the same original photo raster. If the renderer cropped support, report its loss under this same mapping.

The release contains calibration material only. Open Images source partition names are recorded separately from the Lab_Train split. Photo credits and original Flickr CC BY 2.0 links are in the source manifest. The prior source list is pinned at #537 and includes #534, #513, #521 and #501. Use only this calibration panel for threshold selection. The earlier panels retain their roles.

## Regenerate runner frames

From repo root, rebuild the frozen calibration rows and frame images from the committed assets. The comparison checks the exact manifest and compressed table bytes.

```sh
dir=candidates/photo-gate-risk-calibration-v1
out=$(mktemp -d)
PYTHONPATH=candidates/photo-coordinate-control-v1 python -B - "$dir" "$out" <<'PY'
from pathlib import Path
import sys
from assemble import build
src, out = map(Path, sys.argv[1:])
build(src / "assets", out / "data", out / "frames",
      release="photo-gate-risk-calibration-v1", split="calibration")
PY
diff -qr "$dir/data" "$out/data"
```
