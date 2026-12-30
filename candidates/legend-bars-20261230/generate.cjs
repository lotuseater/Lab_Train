// Original paired chart assets. CC0-1.0. Node.js >= 18.
const SIZE = 224;
const WIDTH = SIZE / 4;
const LITTLE_ENDIAN = true;
const alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
const bytes = (s) => Uint8Array.from([...s].flatMap((x) => {
    const p = x.codePointAt(0);
    return p < 128 ? [p] : p < 2048 ? [192 | p >> 6, 128 | p & 63]
        : p < 65536 ? [224 | p >> 12, 128 | (p >> 6) & 63, 128 | p & 63]
        : [240 | p >> 18, 128 | (p >> 12) & 63, 128 | (p >> 6) & 63, 128 | p & 63];
}));
const array = (...parts) => {
    const out = new Uint8Array(parts.reduce((n, p) => n + p.length, 0));
    let at = 0;
    for (const p of parts) { out.set(p, at); at += p.length; }
    return out;
};
function crc32(data) {
    let c = -1;
    for (const x of data) {
        c ^= x;
        for (let i = 0; i < 8; i++) c = (c >>> 1) ^ ((c & 1) ? 0xedb88320 : 0);
    }
    return (c ^ -1) >>> 0;
}
function word(x) { return [x >>> 24, x >>> 16 & 255, x >>> 8 & 255, x & 255]; }
function chunk(tag, data) {
    const body = array(bytes(tag), data);
    return array(word(data.length), body, word(crc32(body)));
}
function reverse(v, n) {
    let a = 0;
    for (let i = 0; i < n; i++) a = (a << 1) | ((v >> i) & 1);
    return a;
}
function fixed(symbol) {
    if (symbol < 144) return [48 + symbol, 8];
    if (symbol < 256) return [400 + symbol - 144, 9];
    if (symbol < 280) return [symbol - 256, 7];
    return [192 + symbol - 280, 8];
}
const starts = [3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227,258];
const extra = [0,0,0,0,0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,0];
function zlib(raw) {
    const out = [120, 1];
    let bits = 0, n = 0;
    const write = (v, count) => {
        bits |= v << n;
        n += count;
        while (n >= 8) { out.push(bits & 255); bits >>>= 8; n -= 8; }
    };
    const symbol = (s) => { const [v, k] = fixed(s); write(reverse(v, k), k); };
    write(3, 3);
    for (let i = 0; i < raw.length;) {
        let run = 0;
        if (i && raw[i] === raw[i - 1]) {
            while (run < 258 && i + run < raw.length && raw[i + run] === raw[i - 1]) run++;
        }
        if (run < 3) { symbol(raw[i++]); continue; }
        let k = starts.length - 1;
        while (starts[k] > run) k--;
        symbol(257 + k);
        write(run - starts[k], extra[k]);
        write(0, 5); // distance one
        i += run;
    }
    symbol(256);
    if (n) out.push(bits & 255);
    let a = 1, b = 0;
    for (const x of raw) { a = (a + x) % 65521; b = (b + a) % 65521; }
    return Uint8Array.from([...out, ...word(b * 65536 + a)]);
}
function png(canvas, style) {
    const scan = new Uint8Array(SIZE * (WIDTH + 1));
    for (let y = 0; y < SIZE; y++) for (let x = 0; x < SIZE; x++)
        scan[y * (WIDTH + 1) + 1 + (x >> 2)] |= canvas[y * SIZE + x] << ((3 - x % 4) * 2);
    const palette = style
        ? [245,242,231,28,28,33,161,51,105,25,111,79]
        : [255,255,255,24,24,24,37,96,188,219,119,30];
    return array([137,80,78,71,13,10,26,10], chunk("IHDR", [...word(SIZE), ...word(SIZE), 2,3,0,0,0]),
        chunk("PLTE", palette), chunk("IDAT", zlib(scan)), chunk("IEND", []));
}
const GLYPHS = {
    A: ["01110","11011","11011","11111","11011","11011","11011"],
    B: ["11110","11011","11011","11110","11011","11011","11110"],
};
function render(world, variant) {
    const { held, w, a, b, reverseLegend, reverseBars } = world;
    const canvas = new Uint8Array(SIZE * SIZE);
    const rect = (x, y, width, height, color) => {
        for (let dy = 0; dy < height; dy++) canvas.fill(color, (y + dy) * SIZE + x, (y + dy) * SIZE + x + width);
    };
    const glyph = (name, x, y) => {
        const scale = held ? 2 : 3;
        GLYPHS[name].forEach((row, j) => [...row].forEach((ink, i) => {
            if (ink === "1") rect(x + i * scale, y + j * scale, scale, scale, 1);
        }));
    };
    const x = held ? 35 + w % 4 : 39 - w % 5;
    const y = held ? 54 + w % 5 : 83 + w % 7;
    const gap = held ? 40 : 31;
    const swatchY = held ? 172 : 34;
    const swatchX = held ? [62, 146] : [54, 139];
    const legend = reverseLegend !== (variant === "legend");
    for (let i = 0; variant !== "hidden" && i < 2; i++) {
        rect(swatchX[i], swatchY, 19, 19, 2 + i);
        glyph((i === Number(legend)) ? "A" : "B", swatchX[i] + 26, swatchY - 1);
    }
    rect(x - 2, y - 8, 2, gap + 29, 1);
    rect(x - 2, y + gap + 19, 157, 2, 1);
    const lengths = variant === "mark" ? [b, a] : [a, b];
    rect(x, y, lengths[0], held ? 13 : 15, reverseBars ? 3 : 2);
    rect(x, y + gap, lengths[1], held ? 13 : 15, reverseBars ? 2 : 3);
    if (variant === "border") rect(7, 8, 8, 7, 1);
    return canvas;
}
function answer(world, variant) {
    if (variant === "hidden") return "unknown";
    const firstWins = (world.a > world.b) !== (variant === "mark");
    const winner = Number(firstWins === world.reverseBars);
    return winner === Number(world.reverseLegend !== (variant === "legend")) ? "A" : "B";
}
function zip(files) {
    const parts = [], central = [];
    let offset = 0, cd = 0;
    const put = (n, build) => {
        const a = new Uint8Array(n);
        const v = new DataView(a.buffer);
        build((at, x) => v.setUint16(at, x, LITTLE_ENDIAN), (at, x) => v.setUint32(at, x, LITTLE_ENDIAN));
        return a;
    };
    for (const [name, data] of files) {
        const path = bytes(name), crc = crc32(data);
        const local = put(30, (s, w) => {
            w(0, 0x04034b50); s(4, 20); s(12, 0x5d9e); w(14, crc); w(18, data.length); w(22, data.length); s(26, path.length);
        });
        const entry = put(46, (s, w) => {
            w(0, 0x02014b50); s(4, 20); s(6, 20); s(14, 0x5d9e); w(16, crc); w(20, data.length); w(24, data.length);
            s(28, path.length); w(42, offset);
        });
        parts.push(local, path, data);
        central.push(entry, path);
        offset += local.length + path.length + data.length;
        cd += entry.length + path.length;
    }
    const end = put(22, (s, w) => { w(0, 0x06054b50); s(8, files.size); s(10, files.size); w(12, cd); w(16, offset); });
    return array(...parts, ...central, end);
}
function build() {
    const files = new Map();
    const groups = [["mark", "base", "mark"], ["legend", "base", "legend"],
                    ["invariant", "base", "border"], ["ambiguous", "hidden", "hidden"]];
    for (const [split, count] of [["train", 24], ["held", 12]]) {
        const held = split === "held";
        const rows = [];
        for (let w = 0; w < count; w++) {
            const lo = (held ? 71 : 36) + ((w * 5) % 23);
            const hi = (held ? 119 : 92) + ((w * 11) % 21);
            const [a, b] = w % 2 ? [lo, hi] : [hi, lo];
            const world = {held, w, a, b, reverseLegend: Boolean((w >> 1) % 2), reverseBars: Boolean((w >> 2) % 2)};
            const family = "legend-" + split + "-" + String(w).padStart(2, "0");
            for (const variant of ["base", "mark", "legend", "border", "hidden"])
                files.set(split + "/images/" + family + "-" + variant + ".png", png(render(world, variant), held));
            for (const [task, a, b] of groups) for (const language of ["en", "uk"]) for (const [side, variant] of [a, b].entries()) {
                const pair = family + "-" + task + "-" + language;
                const gold = answer(world, variant);
                rows.push({id: pair + "-" + side, group_id: family, pair_id: pair, split, task, language,
                    image: "images/" + family + "-" + variant + ".png",
                    question: language === "en" ? "Which series has the longer bar? Answer A, B, or unknown." :
                        "У якого ряду довший стовпчик? Відповідайте: A, B або невідомо.",
                    answer: gold === "unknown" && language === "uk" ? "невідомо" : gold});
            }
        }
        files.set(split + "/rows.jsonl", bytes(rows.map(row => JSON.stringify(row)).join("\n") + "\n"));
    }
    return zip(files);
}
if (typeof module !== "undefined") {
    module.exports = {build};
    if (require.main === module) {
        const output = process.argv[2];
        if (!output) throw new Error("usage: node generate.cjs OUTPUT.zip");
        require("node:fs").writeFileSync(output, build(), {flag: "wx"});
    }
}
