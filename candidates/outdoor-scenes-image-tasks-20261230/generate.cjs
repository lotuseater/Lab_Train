// Original illustrated-scene QA and image targets. CC0-1.0. Node.js >= 18.
const SIZE = 224;
const LITTLE_ENDIAN = true;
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

const COLORS = ["#e4f4ff","#e6f0d6","#83b76c","#4f8c4a","#315941","#503937",
                "#c45e31","#f5d5ad","#efead8","#aa4a49","#48647d","#f0c95d",
                "#f0d8cf","#c5d8bc","#5d9ac3","#ab5330"];
const kinds = [["fox","oak"],["rabbit","house"],["bird","pine"],["house","oak"]];
const names = {
    fox: ["a fox","лисицю","лисиця"], rabbit: ["a rabbit","кролика","кролик"],
    bird: ["a bird","птаха","птах"], oak: ["an oak tree","дуб","дуб"],
    pine: ["a pine tree","сосну","сосна"], house: ["a house","будинок","будинок"]
};

function scene(world, side) {
    const shapes = [];
    const rect = (x,y,w,h,c) => shapes.push(["rect",c,x,y,w,h]);
    const oval = (x,y,rx,ry,c) => shapes.push(["ellipse",c,x,y,rx,ry]);
    const poly = (c,...points) => shapes.push(["polygon",c,...points]);
    const {held, id, objects} = world;
    rect(0,0,224,224,held ? 12 : 0);
    oval(held ? 44 : 172, 36, 15, 15, 11);
    if (held) {
        poly(13,0,141,35,94,81,141,132,82,224,146,224,190,0,190);
        oval(174,193,40,12,14);
    } else {
        oval(37,148,86,25,1);
        oval(164,153,105,36,1);
    }
    rect(0,166,224,58,held ? 13 : 2);
    if (held) oval(174,193,37,10,14);
    const shift = held ? 230 : 224;
    const pos = [55 + id % 5, shift - 61 - id % 7];
    const y = 154 + id % (held ? 7 : 5);
    for (const [i,kind] of objects.entries()) {
        const x = pos[i ^ side];
        if (kind === "oak") {
            rect(x-5,y-60,10,65,5);
            oval(x-12,y-61,19,15,3); oval(x+13,y-63,20,15,3);
            oval(x,y-77,23,18,4);
        } else if (kind === "pine") {
            rect(x-4,y-34,8,38,5);
            poly(4,x-30,y-15,x,y-85,x+30,y-15);
            poly(3,x-25,y-28,x,y-91,x+25,y-28);
            poly(4,x-18,y-47,x,y-94,x+18,y-47);
        } else if (kind === "house") {
            rect(x-26,y-39,52,44,8);
            poly(9,x-34,y-36,x,y-68,x+34,y-36);
            rect(x-5,y-15,10,20,5); rect(x-20,y-28,13,11,10); rect(x+7,y-28,13,11,10);
        } else if (kind === "fox") {
            oval(x-16,y-17,22,9,held ? 15 : 6);
            oval(x-34,y-18,8,5,7); oval(x,y-15,23,14,held ? 15 : 6);
            rect(x-9,y-7,6,10,5); rect(x+12,y-8,6,11,5);
            poly(6,x+7,y-21,x+8,y-48,x+21,y-31,x+29,y-48,x+33,y-21,x+23,y-12);
            poly(7,x+14,y-22,x+33,y-23,x+23,y-12);
            oval(x+27,y-27,2,2,5);
        } else if (kind === "rabbit") {
            oval(x-15,y-11,6,6,8);
            oval(x,y-15,21,15,7);
            oval(x+17,y-27,12,11,8);
            oval(x+12,y-46,4,17,7); oval(x+22,y-47,4,16,7);
            oval(x+23,y-28,2,2,5); oval(x+18,y-3,11,4,7);
        } else if (kind === "bird") {
            oval(x,y-39,22,15,10);
            poly(10,x-18,y-37,x-35,y-50,x-24,y-32);
            oval(x+13,y-52,12,12,10); oval(x,y-39,15,8,14);
            poly(11,x+22,y-51,x+33,y-47,x+22,y-44);
            oval(x+17,y-55,2,2,5);
            rect(x-2,y-25,2,12,5); rect(x+6,y-25,2,12,5);
        } else throw new Error("unknown object");
    }
    return shapes;
}

function toSvg(shapes) {
    const body = shapes.map(([tag,c,...a]) => {
        const attrs = tag === "rect" ? 'x="'+a[0]+'" y="'+a[1]+'" width="'+a[2]+'" height="'+a[3]+'"'
            : tag === "ellipse" ? 'cx="'+a[0]+'" cy="'+a[1]+'" rx="'+a[2]+'" ry="'+a[3]+'"'
            : 'points="'+a.join(" ")+'"';
        return '<'+tag+' '+attrs+' fill="'+COLORS[c]+'"/>';
    });
    return '<svg xmlns="http://www.w3.org/2000/svg" width="224" height="224" viewBox="0 0 224 224">\n'+body.join("\n")+"\n</svg>\n";
}
function toPng(shapes) {
    const scan = new Uint8Array(SIZE * (SIZE + 1));
    for (const [tag,c,...a] of shapes) {
        for (let y = 0; y < SIZE; y++) for (let x = 0; x < SIZE; x++) {
            const px = x + .5, py = y + .5;
            let hit = false;
            if (tag === "rect") hit = px >= a[0] && px < a[0]+a[2] && py >= a[1] && py < a[1]+a[3];
            else if (tag === "ellipse") hit = ((px-a[0])/a[2])**2 + ((py-a[1])/a[3])**2 <= 1;
            else {
                for (let i = 0, j = a.length-2; i < a.length; j = i, i += 2)
                    if ((a[i+1] > py) !== (a[j+1] > py) && px < (a[j]-a[i]) * (py-a[i+1])/(a[j+1]-a[i+1]) + a[i]) hit = !hit;
            }
            if (hit) scan[y*(SIZE+1)+1+x] = c;
        }
    }
    const palette = COLORS.flatMap(hex => [1,3,5].map(i => parseInt(hex.slice(i,i+2),16)));
    return array([137,80,78,71,13,10,26,10],chunk("IHDR",[...word(SIZE),...word(SIZE),8,3,0,0,0]),
        chunk("PLTE",palette),chunk("IDAT",zlib(scan)),chunk("IEND",[]));
}

function build() {
    const files = new Map();
    for (const [split,count] of [["train",24],["held",12]]) {
        const held = split === "held";
        const rows = [];
        for (let id = 0; id < count; id++) {
            const family = "outdoor-" + split + "-" + String(id).padStart(2,"0");
            const objects = kinds[id % kinds.length];
            const flip = (Math.floor(id / kinds.length)) % 2;
            const world = {held,id,objects};
            for (const side of [0,1]) {
                const scenePath = (v, ext) => "images/"+family+"-"+v+"."+ext;
                const actual = side ^ flip;
                const shapes = scene(world, actual);
                files.set(split+"/"+scenePath(side,"svg"),bytes(toSvg(shapes)));
                files.set(split+"/"+scenePath(side,"png"),toPng(shapes));
                const left = objects[actual], right = objects[1 ^ actual];
                for (const language of ["en","uk"]) {
                    const uk = language === "uk";
                    const stem = family+"-"+language;
                    const ground = uk
                        ? (held ? "Пастельна сцена з пагорбами та ставком." : "Сонячна галявина із зеленим тлом.")
                        : (held ? "A pastel outdoor scene with hills and a pond." : "A sunny meadow with green ground.");
                    const ref = {family,split,language,side};
                    const target = {target_image:scenePath(side,"svg"), target_preview:scenePath(side,"png"),
                                    mime_type:"image/svg+xml", expected:{left,right}};
                    rows.push(
                        {...ref,id:stem+"-read-"+side,task:"read_left",pair_id:stem+"-read",
                         input_image:scenePath(side,"png"), response_type:"text",
                         prompt:uk ? "Що зображено ліворуч?" : "What is on the left?",
                         answer:uk ? names[left][2] : left},
                        {...ref,id:stem+"-draw-"+side,task:"draw_scene",response_type:"image",...target,
                         prompt:ground+" "+(uk ? "Намалюйте "+names[left][1]+" ліворуч, а "+names[right][1]+" праворуч. Відповідь має бути картинкою."
                                              : "Draw "+names[left][0]+" on the left and "+names[right][0]+" on the right. Respond with an image.")},
                        {...ref,id:stem+"-edit-"+side,task:"swap_objects",response_type:"image",...target,
                         input_image:scenePath(1 ^ side,"png"),
                         prompt:uk ? "Поміняйте місцями два головні об’єкти й збережіть тло. Відповідь має бути картинкою."
                                   : "Swap the two main objects and keep the background. Respond with an image."});
                }
            }
        }
        files.set(split+"/rows.jsonl",bytes(rows.map(x=>JSON.stringify(x)).join("\n")+"\n"));
    }
    return {archive:zip(files), files};
}
if (typeof module !== "undefined") {
    module.exports = {build};
    if (require.main === module) {
        if (!process.argv[2]) throw new Error("usage: node generate.cjs OUTPUT.zip");
        require("node:fs").writeFileSync(process.argv[2],build().archive,{flag:"wx"});
    }
}
