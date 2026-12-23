# Local data-prep helper (not part of the repo): list and extract single members of a remote ZIP (ZIP64 too) by HTTP
# range requests through curl, so a few videos can be taken from a 70 GB archive without downloading it.
import struct, subprocess, sys, zlib, json

def rng(url, start, end):
    out = subprocess.run(["curl", "-s", "-f", "-m", "600", "-r", f"{start}-{end}", url], capture_output=True, check=True).stdout
    if len(out) != end - start + 1: raise RuntimeError(f"short range {len(out)} != {end-start+1}")
    return out

def size(url):
    h = subprocess.run(["curl", "-s", "-f", "-I", "-m", "60", url], capture_output=True, check=True, text=True).stdout
    for line in h.splitlines():
        if line.lower().startswith("content-length:"): return int(line.split(":")[1])
    raise RuntimeError("no length")

def central(url):
    n = size(url)
    tail = rng(url, n - 65536, n - 1)
    i = tail.rfind(b"PK\x05\x06")
    cd_size, cd_off = struct.unpack("<II", tail[i + 12:i + 20])
    entries = struct.unpack("<H", tail[i + 10:i + 12])[0]
    if cd_off == 0xFFFFFFFF or cd_size == 0xFFFFFFFF or entries == 0xFFFF:
        j = tail.rfind(b"PK\x06\x07")
        z64 = struct.unpack("<Q", tail[j + 8:j + 16])[0]
        rec = rng(url, z64, z64 + 55)
        entries, cd_size, cd_off = struct.unpack("<QQQ", rec[32:56])
    cd = rng(url, cd_off, cd_off + cd_size - 1)
    out, p = {}, 0
    for _ in range(entries):
        assert cd[p:p + 4] == b"PK\x01\x02"
        method = struct.unpack("<H", cd[p + 10:p + 12])[0]
        csize, usize = struct.unpack("<II", cd[p + 20:p + 28])
        nlen, xlen, clen = struct.unpack("<HHH", cd[p + 28:p + 34])
        off = struct.unpack("<I", cd[p + 42:p + 46])[0]
        name = cd[p + 46:p + 46 + nlen].decode()
        extra = cd[p + 46 + nlen:p + 46 + nlen + xlen]
        q = 0
        while q < len(extra):
            hid, hl = struct.unpack("<HH", extra[q:q + 4])
            if hid == 1:
                vals = list(struct.unpack("<" + "Q" * (hl // 8), extra[q + 4:q + 4 + hl]))
                if usize == 0xFFFFFFFF: usize = vals.pop(0)
                if csize == 0xFFFFFFFF: csize = vals.pop(0)
                if off == 0xFFFFFFFF: off = vals.pop(0)
            q += 4 + hl
        out[name] = (method, csize, usize, off)
        p += 46 + nlen + xlen + clen
    return out

def extract(url, entry, dest):
    method, csize, usize, off = entry
    h = rng(url, off, off + 29)
    nlen, xlen = struct.unpack("<HH", h[26:30])
    data = rng(url, off + 30 + nlen + xlen, off + 30 + nlen + xlen + csize - 1)
    if method == 8: data = zlib.decompress(data, -15)
    elif method != 0: raise RuntimeError(f"method {method}")
    if len(data) != usize: raise RuntimeError("size mismatch")
    open(dest, "wb").write(data)

if __name__ == "__main__":
    url = sys.argv[1]
    if sys.argv[2] == "list":
        json.dump({k: list(v) for k, v in central(url).items()}, open(sys.argv[3], "w"))
