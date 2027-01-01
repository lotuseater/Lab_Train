import {outlineScore} from "./outline.mjs";

function trainingLocationPrior(train) {
  const boxes = new Map();
  for (const row of train) {
    if (row.language !== "en" || row.answer.status !== "outlined") continue;
    const xs = row.answer.points.map(([x]) => x);
    const ys = row.answer.points.map(([, y]) => y);
    const box = [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
    if (!boxes.has(row.target)) boxes.set(row.target, []);
    boxes.get(row.target).push(box);
  }
  const median = values => {
    const sorted = values.slice().sort((a,b) => a - b);
    return sorted[Math.floor(sorted.length / 2)];
  };
  return row => {
    if (!row.image) return {status:"need_image"};
    // Use only the target name, never the image, for this shortcut control.
    const samples = boxes.get(row.target);
    if (!samples) return {status:"target_absent"};
    const [x0, y0, x1, y1] = [0, 1, 2, 3].map(i => median(samples.map(box => box[i])));
    return {status:"outlined", points:[[x0,y0],[x1,y0],[x1,y1],[x0,y1]]};
  };
}

function scorePairs(held, lookup) {
  const scored = new Map(held.map(row => [row.id, outlineScore(row.answer, lookup(row))]));
  const samePrompt = [], samePhoto = [];
  for (let i = 0; i < held.length; i++) {
    const a = held[i];
    for (const b of held.slice(i + 1)) {
      if (a.language !== b.language) continue;
      if (a.prompt === b.prompt && a.image !== b.image && a.answer.status !== b.answer.status)
        samePrompt.push([a, b]);
      if (a.image === b.image && a.target !== b.target && a.answer.status === "outlined" &&
          b.answer.status === "outlined" && outlineScore(a.answer, b.answer).iou < .1)
        samePhoto.push([a, b]);
    }
  }
  const report = pairs => {
    const both = pairs.filter(([a,b]) => scored.get(a.id).pass && scored.get(b.id).pass);
    return {tested: pairs.length, bothCorrect: both.length, pairs: pairs.map(([a,b]) => [a.id,b.id])};
  };
  return {samePromptChangedPhoto: report(samePrompt), samePhotoChangedTarget: report(samePhoto)};
}

export {scorePairs, trainingLocationPrior};
