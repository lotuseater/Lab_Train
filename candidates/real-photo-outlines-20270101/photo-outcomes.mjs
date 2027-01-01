// One independent unit per source photo, even across translated prompts.
// Use full source masks for area; never the predicted or quantized mask.
export function photoOutcomes(rows) {
  const mean = xs => xs.length ? xs.reduce((a,b) => a+b, 0) / xs.length : null;
  const positive = rows.filter(r => r.target_id !== null);
  const background = rows.filter(r => r.target_id === null);
  const small = positive.filter(r => 20 * r.targetPixels < r.sourcePixels);
  function group(items, key) {
    const groups = new Map();
    for (const item of items) {
      const k = key(item);
      if (!groups.has(k)) groups.set(k, []);
      groups.get(k).push(item);
    }
    return [...groups.values()];
  }
  function byPhoto(items, value) {
    return group(items, r => r.photo_id).map(photo =>
      mean(group(photo, r => r.target_id).map(target => mean(target.map(value)))));
  }
  function paired(items, a, b, metric) {
    const delta = byPhoto(items, r => r[a][metric] - r[b][metric]);
    return {photos:delta.length, meanDelta:mean(delta),
      wins:delta.filter(x => x > 1e-12).length,
      ties:delta.filter(x => Math.abs(x) <= 1e-12).length,
      losses:delta.filter(x => x < -1e-12).length};
  }
  function slice(items) {
    const arm = name => ({
      iou:mean(byPhoto(items, r => r[name].iou)),
      boundaryF1At3px:mean(byPhoto(items, r => r[name].boundaryF1At3px)),
      spillPixels:mean(byPhoto(items, r => r[name].backgroundPixels)),
      pointAndInstance:mean(byPhoto(items, r => Number(r[name].anchorHit && r[name].pass))),
    });
    return {rows:items.length, photos:new Set(items.map(r => r.photo_id)).size,
      raw:arm("raw"), refined:arm("refined"), none:arm("none"),
      rawMinusNoneIoU:paired(items,"raw","none","iou"),
      refinedMinusRawIoU:paired(items,"refined","raw","iou"),
      refinedMinusRawBoundary:paired(items,"refined","raw","boundaryF1At3px")};
  }
  const absent = name => ({
    falseOutlineRate:mean(byPhoto(background, r => Number(r[name].status === "outlined"))),
    correctRate:mean(byPhoto(background, r => Number(r[name].status === "target_absent"))),
    meanSelectedPixels:mean(byPhoto(background, r => r[name].selectedPixels)),
  });
  return {positive:slice(positive), smallUnderFivePercent:slice(small),
    background:{rows:background.length, photos:new Set(background.map(r => r.photo_id)).size,
      raw:absent("raw"), refined:absent("refined"), none:absent("none")}};
}
