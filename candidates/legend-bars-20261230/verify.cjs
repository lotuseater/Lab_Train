// Validate labels from the raster rather than the generator's captions or geometry.
function verify(archive, inflate, decodeText) {
    const cursor = new DataView(archive.buffer, archive.byteOffset, archive.byteLength);
    const files = new Map();
    let p = 0;
    while (cursor.getUint32(p, true) === 0x04034b50) {
        const n = cursor.getUint32(p + 18, true);
        const nameLength = cursor.getUint16(p + 26, true);
        const start = p + 30 + nameLength + cursor.getUint16(p + 28, true);
        const name = decodeText(archive.subarray(p + 30, p + 30 + nameLength));
        if (cursor.getUint16(p + 8, true) !== 0 || files.has(name)) throw new Error("invalid ZIP entry");
        files.set(name, archive.subarray(start, start + n));
        p = start + n;
    }
    if (cursor.getUint32(p, true) !== 0x02014b50 || files.size !== 182) throw new Error("invalid member inventory");
    const seenRasters = new Set();
    const summary = {};
    for (const split of ["train", "held"]) {
        const rows = decodeText(files.get(split + "/rows.jsonl")).trim().split("\n").map(JSON.parse);
        const images = new Map();
        const pairs = new Map();
        const rowIds = new Set();
        for (const r of rows) {
            if (r.split !== split || rowIds.has(r.id)) throw new Error("invalid row identity");
            rowIds.add(r.id);
            if (!images.has(r.image)) {
                const im = files.get(split + "/" + r.image);
                const png = new DataView(im.buffer, im.byteOffset, im.byteLength);
                if (png.getUint32(0) !== 0x89504e47 || png.getUint32(16) !== 224 || png.getUint32(20) !== 224 ||
                    im[24] !== 2 || im[25] !== 3) throw new Error("expected indexed 224x224 PNG");
                let off = 8, raw;
                while (off < im.length) {
                    const count = png.getUint32(off);
                    if (decodeText(im.subarray(off + 4, off + 8)) === "IDAT") {
                        if (raw) throw new Error("expected one IDAT chunk");
                        raw = inflate(im.subarray(off + 8, off + 8 + count));
                    }
                    off += 12 + count;
                }
                if (raw?.length !== 224 * 57) throw new Error("wrong decoded PNG size");
                for (let y = 0; y < 224; y++) if (raw[y * 57] !== 0) throw new Error("unexpected filter");
                const key = Array.from(raw, b => String.fromCharCode(b)).join("");
                if (seenRasters.has(key)) throw new Error("duplicate raster: " + r.image);
                seenRasters.add(key);
                const pix = (x, y) => (raw[y * 57 + 1 + (x >> 2)] >> ((3 - x % 4) * 2)) & 3;
                const largest = [0, 0, 0, 0];
                const swatches = new Map();
                for (let y = 0; y < 224; y++) {
                    let color = -1, run = 0;
                    for (let x = 0; x <= 224; x++) {
                        const v = x < 224 ? pix(x, y) : -1;
                        if (v === color) { run++; continue; }
                        if (color >= 2) {
                            largest[color] = Math.max(largest[color], run);
                            if (run === 19 && !swatches.has(color)) swatches.set(color, [x - run, y]);
                        }
                        color = v; run = 1;
                    }
                }
                if (largest[2] === largest[3] || swatches.size === 1) throw new Error("ambiguous render geometry");
                let gold = "unknown";
                if (swatches.size === 2) {
                    const labels = new Map();
                    for (const [c, [x, y]] of swatches) {
                        const unit = split === "held" ? 2 : 3;
                        labels.set(c, pix(x + 26 + 2 * unit, y - 1 + 6 * unit) === 1 ? "B" : "A");
                    }
                    if (labels.get(2) === labels.get(3)) throw new Error("indistinguishable legend letters");
                    gold = labels.get(largest[2] > largest[3] ? 2 : 3);
                }
                images.set(r.image, gold);
            }
            const gold = images.get(r.image);
            if (r.answer !== (gold === "unknown" && r.language === "uk" ? "невідомо" : gold))
                throw new Error("render/gold disagreement: " + r.id);
            const group = pairs.get(r.pair_id) || [];
            group.push(r);
            pairs.set(r.pair_id, group);
        }
        const tasks = {};
        for (const [a, b, extra] of pairs.values()) {
            if (!b || extra || a.question !== b.question || a.group_id !== b.group_id ||
                a.language !== b.language || a.task !== b.task) throw new Error("invalid pair structure");
            if ((a.answer !== b.answer) !== (a.task === "mark" || a.task === "legend") ||
                (a.image === b.image) !== (a.task === "ambiguous")) throw new Error("invalid pair intervention");
            tasks[a.task] = (tasks[a.task] || 0) + 1;
        }
        const expected = split === "train" ? 24 : 12;
        if (rows.length !== expected * 16 || images.size !== expected * 5 ||
            Object.keys(tasks).length !== 4 || Object.values(tasks).some(n => n !== expected * 2)) throw new Error("wrong split dose");
        summary[split] = {rows: rows.length, images: images.size, families: expected, pairs: tasks};
    }
    return summary;
}
if (typeof module !== "undefined") {
    module.exports = {verify};
    if (require.main === module) {
        const {readFileSync} = require("node:fs");
        const {inflateSync} = require("node:zlib");
        console.log(JSON.stringify(verify(readFileSync(process.argv[2]), inflateSync, x => Buffer.from(x).toString("utf8")), null, 2));
    }
}
