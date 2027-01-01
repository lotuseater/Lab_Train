import {photoOutcomes} from "./photo-outcomes.mjs";
function check(ok) { if (!ok) throw new Error("photo outcome regression"); }
function row(photo_id, target_id, targetPixels, quality) {
  const mask = iou => ({iou, boundaryF1At3px:iou, backgroundPixels:0,
    anchorHit:iou > .5, pass:iou > .5, status:"outlined", selectedPixels:12});
  const empty = {...mask(0), status:"incomplete", selectedPixels:0};
  return {photo_id, target_id, targetPixels, sourcePixels:100,
    raw:mask(quality), refined:mask(.5), none:empty};
}
const a = row("a", "cat", 4, 1);
const b = row("b", "tree", 5, 0);
const c = row("a", "tree", 10, 0);
const d = row("d", null, null, 0);
const x = photoOutcomes([a,a,b,c,d]);
check(x.positive.photos === 2 && x.positive.raw.iou === .25);
check(x.positive.raw.pointAndInstance === .25);
check(x.positive.rawMinusNoneIoU.wins === 1 && x.positive.rawMinusNoneIoU.ties === 1);
check(x.smallUnderFivePercent.photos === 1 && x.smallUnderFivePercent.rows === 2);
check(x.smallUnderFivePercent.refinedMinusRawBoundary.losses === 1);
check(x.background.raw.falseOutlineRate === 1 && x.background.raw.meanSelectedPixels === 12);
check(x.background.none.correctRate === 0 && x.background.none.falseOutlineRate === 0);
check(photoOutcomes([]).positive.raw.iou === null);
check(photoOutcomes([b]).smallUnderFivePercent.raw.iou === null);
check(photoOutcomes([a]).background.raw.correctRate === null);
