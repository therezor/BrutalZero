#!/usr/bin/env python3
"""Make BDLite lighter for the CardputerZero, the way Pocket Apocalypse did for the ESP32:
effect art at half size or less, and sound as plain 22 kHz mono.

The Zero's cores have 32 KB + 512 KB of cache. A 256x256 smoke puff is 64 KB and is drawn
some 40 pixels wide, so most of what the renderer reads never reaches the screen.
A TEXTURES lump scales the small art back up, so nothing changes size in the game.

The display also gets the number of hand grenades, which BDLite only shows with the classic status bar.

Usage: slim_bdlite.py bdlite.pk3 out.pk3      (needs Pillow and ffmpeg)
"""
import concurrent.futures as cf, io, os, struct, subprocess, sys, tempfile, zipfile
from PIL import Image, ImageFile

ImageFile.LOAD_TRUNCATED_IMAGES = True      # half of BDLite's PNGs have a wrong checksum on their offsets; the engine never looks

# folder -> longest side allowed. Monsters, weapons and items keep their full art.
LIMIT = {"flares": 48, "smoke": 64, "sfx": 64, "flames": 64, "particles": 32, "gore": 96}

GRENADES = b'''\t// hand grenades, small, over health and armor
\tdrawimage "PGRNA0", 14, -46, centerbottom;
\tdrawnumber 2, INDEXFONT_DOOM, untranslated, ammo(GrenadeAmmo), 32, -53;
'''

def grab(png):
    """The sprite offset ZDoom keeps in a grAb chunk."""
    at = 8
    while at < len(png) - 8:
        size, kind = struct.unpack(">I4s", png[at:at + 8])
        if kind == b"grAb":
            return struct.unpack(">ii", png[at + 8:at + 16])
        at += size + 12
    return None

def shrink(png, limit):
    try: img = Image.open(io.BytesIO(png)); img.load()
    except (OSError, SyntaxError, ValueError): return None      # a few files are odd; leave them alone
    w, h = img.size; f = 1
    while max(w, h) / f > limit: f *= 2
    if f == 1: return None
    nw, nh = max(1, round(w / f)), max(1, round(h / f))
    rgba = img.convert("RGBA"); a = rgba.getchannel("A")
    solid = a.getextrema()[0] == 255
    if solid:
        out = rgba.convert("RGB").resize((nw, nh), Image.BOX)
    else:
        pre = Image.composite(rgba.convert("RGB"), Image.new("RGB", (w, h)), a.point(lambda v: 255 if v > 127 else 0))
        cover = a.point(lambda v: 255 if v > 127 else 0).resize((nw, nh), Image.BOX)
        small = pre.resize((nw, nh), Image.BOX); px, c = small.load(), cover.load()
        for y in range(nh):
            for x in range(nw):
                if c[x, y]: px[x, y] = tuple(min(255, v * 255 // c[x, y]) for v in px[x, y])
        out = small.convert("RGBA"); out.putalpha(cover.point(lambda v: 255 if v >= 100 else 0))
    buf = io.BytesIO(); out.save(buf, "PNG", optimize=True)
    ox, oy = grab(png) or (0, 0)
    return buf.getvalue(), nw, nh, nw / w, nh / h, round(ox * nw / w), round(oy * nh / h)

def sample_rate(data):
    """Out of the header. Asking ffprobe takes the CardputerZero 0.8 s a file."""
    if data[:4] == b"RIFF" and (at := data.find(b"fmt ", 0, 200)) > 0: return struct.unpack_from("<I", data, at + 12)[0]
    if data[:4] == b"OggS" and (at := data.find(b"\x01vorbis", 0, 200)) > 0: return struct.unpack_from("<I", data, at + 12)[0]
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=sample_rate", "-of", "csv=p=0", "-i", "pipe:0"],
                           input=data, capture_output=True)
    try: return int(probe.stdout.split(b"\n")[0].strip(b", \r"))
    except ValueError: return 0

def ready(data):
    """Already as it should be: what came out of here once comes out the same"""
    return len(data) > 100 and data[:4] == b"RIFF" and data[8:24] == b"WAVEfmt \x10\0\0\0" and data[36:40] == b"data" and \
        struct.unpack_from("<HHI", data, 20)[:2] == (1, 1) and struct.unpack_from("<I", data, 24)[0] <= 22050 and data[34:36] == b"\x10\0"

def to_wavs(files, cut=lambda i: ()):
    """Sounds as plain 16-bit mono, 22 kHz at most; None for one that can't be read. Many at once, because on the CardputerZero
    ffmpeg needs longer to start than for its work."""
    done = [d if ready(d) and not cut(i) else None for i, d in enumerate(files)]
    todo = [(i, r) for i, d in enumerate(files) if done[i] is None and (r := min(22050, sample_rate(d)))]
    with tempfile.TemporaryDirectory() as t:
        def convert(part):
            call = ["ffmpeg", "-v", "error", "-y", "-filter_threads", "1", "-filter_complex_threads", "1"]
            for i, _ in part:
                open(f"{t}/{i}.in", "wb").write(files[i]); call += ["-threads", "1", "-i", f"{t}/{i}.in"]
            for k, (i, r) in enumerate(part):
                call += ["-map", f"{k}:a:0", *cut(i), "-ac", "1", "-ar", str(r), "-map_metadata", "-1", "-fflags", "+bitexact", "-c:a", "pcm_s16le", "-f", "wav", f"{t}/{i}.out"]
            if subprocess.run(call, capture_output=True, stdin=subprocess.DEVNULL).returncode:
                for one in part if len(part) > 1 else (): convert([one])           # one bad file spoils all: find it
                return
            for i, _ in part:
                d = open(f"{t}/{i}.out", "rb").read(); os.remove(f"{t}/{i}.out"); os.remove(f"{t}/{i}.in"); done[i] = d if len(d) >= 100 else None
        with cf.ThreadPoolExecutor(os.cpu_count()) as pool: list(pool.map(convert, [todo[k:k + 20] for k in range(0, len(todo), 20)]))
    return done

def main(src, dst):
    zin = zipfile.ZipFile(src); names = [n for n in zin.namelist() if not n.endswith("/")]
    files = {n: zin.read(n) for n in names}; textures, art, before, after = [], 0, 0, 0
    at = files["SBARINFO"].index(b"\t//ammo")                 # in the full-screen display, which comes first
    files["SBARINFO"] = files["SBARINFO"][:at] + GRENADES + files["SBARINFO"][at:]
    for n in names:
        parts = n.lower().split("/")
        if parts[0] != "sprites" or len(parts) < 3 or parts[1] not in LIMIT or files[n][:4] != b"\x89PNG": continue
        done = shrink(files[n], LIMIT[parts[1]])
        if done:
            w, h = struct.unpack(">II", files[n][16:24]); before += w * h; after += done[1] * done[2]; art += 1
            files[n] = done[0]; name = os.path.splitext(os.path.basename(n))[0].upper()
            textures.append(f'Sprite "{name}", {done[1]}, {done[2]}\n{{\n\tXScale {done[3]:.4f}\n\tYScale {done[4]:.4f}\n\tOffset {done[5]}, {done[6]}\n\tPatch "{name}", 0, 0\n}}\n')
    sounds = [n for n in names if n.lower().startswith("sounds/")]
    for n, wav in zip(sounds, to_wavs([files[n] for n in sounds])):
        if wav: files[n] = wav
        else: print("kept as it is:", n)
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        def put(n, d): z.writestr(zipfile.ZipInfo(n, (2020, 1, 1, 0, 0, 0)), d, zipfile.ZIP_DEFLATED, 9)
        for n in names: put(n, files[n])
        put("TEXTURES.bdzero", "// Written by tools/slim_bdlite.py\n" + "".join(textures))
    print(f"{art} sprites: {before / 1e6:.1f} -> {after / 1e6:.1f} MB of pixels; {len(sounds)} sounds; {os.path.getsize(dst) / 1e6:.1f} MB")

if __name__ == "__main__": main(*sys.argv[1:3])
