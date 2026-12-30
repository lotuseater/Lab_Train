// Read the generated ZIP, validate the actual previews and their reference links.
function verify(a, inflate, decode) {
    const v = new DataView(a.buffer, a.byteOffset, a.byteLength);
    const files = new Map();
    for (let p=0; v.getUint32(p,true)===0x04034b50;) {
        const n=v.getUint32(p+18,true), l=v.getUint16(p+26,true);
        const q=p+30+l+v.getUint16(p+28,true);
        const name=decode(a.subarray(p+30,p+30+l));
        if (files.has(name)||v.getUint16(p+8,true)!==0) throw new Error("invalid ZIP entry");
        files.set(name,a.subarray(q,q+n));p=q+n;
    }
    if (files.size !== 146) throw new Error("wrong archive inventory");
    const summary = {}, seen = new Set();
    for (const split of ["train","held"]) {
        const rows = decode(files.get(split+"/rows.jsonl")).trim().split("\n").map(JSON.parse);
        const photos = new Map(), pairs = new Map(), ids = new Set(), figures = new Map();
        const readPng = path => {
            if (photos.has(path)) return photos.get(path);
            const img=files.get(split+"/"+path);
            if (!img) throw new Error("missing raster");
            const d=new DataView(img.buffer,img.byteOffset,img.byteLength);
            if (d.getUint32(0)!==0x89504e47||d.getUint32(16)!==224||d.getUint32(20)!==224||
                img[24]!==8||img[25]!==3) throw new Error("wrong PNG layout");
            let raw;
            for (let k=8;k<img.length;) {
                const n=d.getUint32(k);
                if (decode(img.subarray(k+4,k+8))==="IDAT") raw=inflate(img.subarray(k+8,k+8+n));
                k+=n+12;
            }
            if (raw?.length!==224*225) throw new Error("wrong raster length");
            const key=Array.from(raw,b=>String.fromCharCode(b)).join("");
            if (seen.has(key)) throw new Error("duplicate raster");
            seen.add(key);photos.set(path,raw);
            return raw;
        };
        const tasks={};
        for (const r of rows) {
            if (ids.has(r.id)||r.split!==split) throw new Error("invalid identity");
            ids.add(r.id);tasks[r.task]=(tasks[r.task]||0)+1;
            if (r.input_image) readPng(r.input_image);
            if (r.response_type==="image") {
                readPng(r.target_preview);
                const svg=decode(files.get(split+"/"+r.target_image));
                if (!svg.startsWith("<svg ")||/<(?:script|foreignObject)|href=|url\(/i.test(svg))
                    throw new Error("invalid target");
                const rich=figures.get(r.family)||new Set();
                rich.add(r.target_preview);figures.set(r.family,rich);
                if (r.input_image && r.input_image===r.target_preview) throw new Error("identity edit");
            } else {
                const p=pairs.get(r.pair_id)||[];p.push(r);pairs.set(r.pair_id,p);
            }
        }
        for (const [a,b,c] of pairs.values()) {
            if (c||!b||a.prompt!==b.prompt||a.answer===b.answer||a.input_image===b.input_image)
                throw new Error("invalid visual pair");
        }
        let minDelta=224*224;
        for (const images of figures.values()) {
            const [a,b]=[...images].map(readPng);
            if (!a||!b||images.size!==2) throw new Error("invalid world images");
            let differences=0;
            for (let y=0;y<224;y++) for (let x=0;x<224;x++) {
                const q=y*225+1+x;
                if (a[q]===b[q]) continue;
                if (y<52||y>170) throw new Error("edit changed the sky or far ground");
                differences++;
            }
            if (differences<500) throw new Error("insufficient visual difference");
            minDelta=Math.min(minDelta,differences);
        }
        const n=split==="train"?24:12;
        if (rows.length!==n*12||photos.size!==n*2||pairs.size!==n*2||figures.size!==n)
            throw new Error("unexpected split size");
        summary[split]={families:n,images:photos.size,rows:rows.length,reading_pairs:pairs.size,
                        min_swapped_pixels:minDelta,tasks};
    }
    return summary;
}
if (typeof module !== "undefined") {
    module.exports = {verify};
    if (require.main === module) {
        const {readFileSync}=require("node:fs"), {inflateSync}=require("node:zlib");
        console.log(JSON.stringify(verify(readFileSync(process.argv[2]),inflateSync,x=>Buffer.from(x).toString("utf8")),null,2));
    }
}
