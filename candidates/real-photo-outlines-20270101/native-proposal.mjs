import {SIDE} from "./outline.mjs";

function nativeProposal(answer) {
  if (typeof answer !== "string") return null;
  const raw = answer.trim().replace(/^```json\s*/i,"").replace(/\s*```$/,"");
  let value;
  try { value = JSON.parse(raw); } catch { return null; }
  if (!Array.isArray(value) || value.length !== 1 || !value[0] || typeof value[0] !== "object") return null;
  const unit = v => Number.isInteger(v) && v >= 0 && v <= 1000;
  const pixel = v => Math.round(v * (SIDE - 1) / 1000);
  const {point_2d:point,bbox_2d:box} = value[0];
  if (Array.isArray(point) && point.length === 2 && point.every(unit) && box === undefined)
    return {kind:"point", xy:point.map(pixel)};
  if (!Array.isArray(box) || box.length !== 4 || !box.every(unit) || point !== undefined) return null;
  const [x0,y0,x1,y1] = box.map(pixel);
  if (x0 >= x1 || y0 >= y1) return null;
  return {kind:"box", outline:{status:"outlined",points:[[x0,y0],[x1,y0],[x1,y1],[x0,y1]]}};
}

export {nativeProposal};
