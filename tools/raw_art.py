#!/usr/bin/env python3
"""Turn a mod's pictures into raw palette pixels (LZ4) and its sounds into plain WAV, so the CardputerZero
copies them into memory instead of decoding them each time the game starts.

Matches the engine's own colour choices exactly (v_palette.cpp, textures/pngtexture.cpp); the format is
described in textures/bzrawtexture.cpp. Skies, decals, fonts and HUD art stay as they are.

Usage: raw_art.py <in.pk3|in.wad> <a wad with PLAYPAL> <out>      (needs Pillow, lz4 and ffmpeg)
"""
import functools, io, multiprocessing, os, shutil, struct, sys, tempfile, zipfile
import lz4.block
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from slim_bdlite import grab, to_wavs

def wad_lumps(data):
    n, at = struct.unpack("<ii", data[4:12])
    for i in range(n):
        p, s, nm = struct.unpack("<ii8s", data[at + 16 * i:at + 16 * i + 16])
        yield nm.split(b"\0")[0].decode("latin1"), data[p:p + s]

def inner(path):
    """The .pk3 in a pack's .zip. It goes to the disk: it is 180 MB, and the CardputerZero has 414 MB of memory."""
    z = zipfile.ZipFile(path); f = tempfile.TemporaryFile()
    with z.open(next(n for n in z.namelist() if n.lower().endswith(".pk3"))) as d: shutil.copyfileobj(d, f, 1 << 20)
    return zipfile.ZipFile(f)

PAL = []
@functools.lru_cache(None)
def near(r, g, b):                                            # BestColor: entries 1 to 254, the first of equals
    return min(range(1, 255), key=lambda i: ((r - PAL[i][0]) ** 2 + (g - PAL[i][1]) ** 2 + (b - PAL[i][2]) ** 2, i))
@functools.lru_cache(None)
def match(c):                                                 # MakeRemap: an exact colour first, entry 255 included
    return next((i for i in range(1, 256) if PAL[i] == c), None) or near(*c)
@functools.lru_cache(None)
def rough(r, g, b): return near(r << 2 | r >> 4, g << 2 | g >> 4, b << 2 | b >> 4)      # the RGB666 table

def raw(w, h, left, top, columns, holes):
    return struct.pack("<4sHHhhI", b"BZT2", w, h, left, top, 1 if holes else 0) + lz4.block.compress(columns, mode="high_compression", compression=12, store_size=False)

def turn(w, h, rows): return Image.frombytes("L", (w, h), rows).transpose(Image.TRANSPOSE).tobytes()

def from_png(data):
    w, h, depth, kind = struct.unpack(">IIBB", data[16:26])
    if kind not in (2, 3, 6) or depth > 8 or (kind == 2 and b"tRNS" in data[:4096]): return None
    img = Image.open(io.BytesIO(data)); img.load(); left, top = grab(data) or (0, 0)
    if kind == 3:
        colors = img.getpalette("RGB"); alpha = img.info.get("transparency", b"")
        if isinstance(alpha, int): alpha = b"\xff" * alpha + b"\0"
        size = len(colors) // 3; table = bytearray(256); holes = False
        for i in range(size):
            if i < len(alpha) and alpha[i] == 0: holes = True
            else: table[i] = match(tuple(colors[3 * i:3 * i + 3]))
        return raw(w, h, left, top, turn(w, h, img.tobytes().translate(bytes(table))), holes)
    px = img.convert("RGBA").tobytes(); seen = {}; out = bytearray(w * h)
    for i in range(w * h):
        c = px[4 * i:4 * i + 4]; v = seen.get(c)
        if v is None: v = seen[c] = 0 if c[3] < 128 else rough(c[0] >> 2, c[1] >> 2, c[2] >> 2)
        out[i] = v
    return raw(w, h, left, top, turn(w, h, bytes(out)), kind == 6)

def from_patch(data):
    if len(data) < 13: return None
    w, h, left, top = struct.unpack("<HHhh", data[:8])
    if not (0 < w <= 2048 and 0 < h <= 2048 and w < len(data) // 4) or 8 + 4 * w > len(data): return None
    at = struct.unpack(f"<{w}I", data[8:8 + 4 * w])
    if min(at) != 8 + 4 * w or max(at) >= len(data): return None
    zero = next((i for i in range(1, 256) if PAL[i] == PAL[0]), 0)
    if not zero: return None
    table = bytes([zero, *range(1, 256)]); out = bytearray(w * h)
    for x, p in enumerate(at):
        y = -1
        while p < len(data) - 3 and data[p] != 255:
            y = y + data[p] if data[p] <= y else data[p]
            n = data[p + 1]; m = min(n, h - y)
            if m > 0: out[x * h + y:x * h + y + m] = data[p + 3:p + 3 + m].translate(table)
            if h == 256 and n == 0: return None               # the old 256-tall trick: leave it to the engine
            p += n + 4
    if len(out) != w * h: return None
    return raw(w, h, left, top, bytes(out), 0 in out)

def art(name, data):
    if name.upper().startswith(("SKY", "RSKY", "FIRESK", "TSKY", "SUNRISE", "DESERT")): return None
    try: return from_png(data) if data[:4] == b"\x89PNG" else from_patch(data)
    except (OSError, SyntaxError, ValueError, struct.error): return None

def art_of(one): return art(*one)

def main(src, palwad, dst):
    PAL[:] = [tuple(p[i:i + 3]) for n, p in wad_lumps(open(palwad, "rb").read()) if n == "PLAYPAL" for i in range(0, 768, 3)][:256]
    data = open(src, "rb").read(); items, inside = [], ""; pk3 = data[:2] == b"PK"
    if pk3:
        z = zipfile.ZipFile(io.BytesIO(data))
        for n in z.namelist():
            if not n.endswith("/"): items.append((n, z.read(n), n.lower().split("/")[0] in ("sprites", "textures", "patches"), n.lower().startswith("sounds/")))
    else:
        for n, d in wad_lumps(data):
            if n.upper().endswith("_START"): inside = n.upper()
            if n.upper().endswith("_END"): inside = ""
            items.append((n, d, inside in ("S_START", "SS_START", "TX_START", "P_START", "PP_START"), not inside and d[:4] in (b"OggS", b"RIFF") or d[:3] == b"ID3"))
    del data; done = kept = 0; out = [d for _, d, _, _ in items]; names = [n for n, _, _, _ in items]
    waves = [i for i, one in enumerate(items) if one[3]]; todo = [i for i, one in enumerate(items) if one[2] and one[1] and not one[3]]
    for i, d in zip(waves, to_wavs([out[i] for i in waves])): out[i] = d or out[i]
    with multiprocessing.get_context("fork").Pool(min(4, os.cpu_count())) as pool:
        for i, r in zip(todo, pool.imap(art_of, ((os.path.basename(names[i]), out[i]) for i in todo), 16)):
            done += r is not None; kept += r is None; out[i] = r or out[i]
    out = list(zip(names, out))
    if pk3:
        with zipfile.ZipFile(dst, "w") as z:                  # stored, not packed: the .deb packs it anyway
            for n, d in out: z.writestr(zipfile.ZipInfo(n, (2020, 1, 1, 0, 0, 0)), d)
    else:
        body, dirs = bytearray(), b""
        for n, d in out: dirs += struct.pack("<ii8s", 12 + len(body), len(d), n.encode("latin1")); body += d
        open(dst, "wb").write(b"PWAD" + struct.pack("<ii", len(out), 12 + len(body)) + body + dirs)
    print(f"{os.path.basename(dst)}: {done} pictures raw, {kept} left alone, {len(waves)} sounds, {os.path.getsize(dst) / 1e6:.1f} MB")

if __name__ == "__main__": main(*sys.argv[1:4])
