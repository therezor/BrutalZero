#!/usr/bin/env python3
"""The loading picture (raw RGB565, 320x170), the title picture, the menu logo and the home-screen icon, from the level pack's own burning city.
With "-" in place of the two packs it draws a city of its own, for the package that may be passed on.
Usage: make_screens.py <EDAY_VANILLA.17.zip | -> <freedoom2.wad> <bdlite.pk3 | -> <out dir> [name of the game]   (needs Pillow)"""
import io, os, random, struct, sys, zipfile, zlib
from PIL import Image, ImageDraw, ImageFile, ImageFont, ImageOps
ImageFile.LOAD_TRUNCATED_IMAGES = True      # half of BDLite's PNGs carry a bad checksum
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from raw_art import inner, wad_lumps
import letters

W, H = 320, 170
def glyphs(wad):
    """Freedoom's small font as masks, for the name of the game: only the lit pixels, not the dark edge each letter comes with."""
    font = {}; pal = wad["PLAYPAL"]; lit = lambda c: sum(pal[3 * c:3 * c + 3]) > 125
    for name, d in wad.items():
        if name.startswith("STCFN") and len(name) == 8:
            w, h, left, top = struct.unpack("<HHhh", d[:8]); g = Image.new("L", (w, 8))
            for x in range(w):
                p = struct.unpack_from("<I", d, 8 + 4 * x)[0]
                while d[p] != 255:
                    for i in range(d[p + 1]):
                        y = d[p] + i - top
                        if 0 <= y < 8 and lit(d[p + 3 + i]): g.putpixel((x, y), 255)
                    p += d[p + 1] + 4
            font[chr(int(name[5:]))] = g
    return font

def text(img, font, s, y, size, top, bottom, x=None, wide=W):
    """One line, centred unless x is given, with a black edge and a colour that runs from top to bottom."""
    s = s.upper(); long = sum(font[c].width if c in font else 4 for c in s); high = max(g.height for g in font.values()); mask = Image.new("L", (long, high)); at = 0
    for c in s:
        if c in font: mask.paste(font[c], (at, 0)); at += font[c].width
        else: at += 4
    mask = mask.resize((long * size, high * size), Image.NEAREST); x = (wide - mask.width) // 2 if x is None else x
    for dx in range(-size, size + 1):
        for dy in range(-size, size + 1):
            if abs(dx) + abs(dy) <= size + 1: img.paste((0, 0, 0), (x + dx, y + dy), mask)
    ink = Image.new("RGB", mask.size)
    for j in range(mask.height): ink.paste(tuple(int(a + (b - a) * j / mask.height) for a, b in zip(top, bottom)), (0, j, mask.width, j + 1))
    img.paste(ink, (x, y), mask)

def drawn_city(w, h, seed=7):
    """Our own: towers with lit windows against a fire behind them"""
    img = Image.new("RGB", (w, h)); d = ImageDraw.Draw(img); r = random.Random(seed)
    for y in range(h): d.line([(0, y), (w, y)], tuple(int(a + (b - a) * (y / h) ** 1.6) for a, b in zip((24, 6, 16), (255, 120, 30))))
    for _ in range(26):                                       # smoke
        x, y, s = r.randrange(w), r.randrange(h // 2), r.randrange(h // 16, h // 5)
        d.ellipse([x - 2 * s, y - s // 3, x + 2 * s, y + s // 3], tuple(int(v * 0.72) for v in img.getpixel((x, y))))
    for ink, low, high, wide in (((74, 24, 22), 0.35, 0.62, 0.05), ((26, 12, 16), 0.16, 0.5, 0.075)):
        x = -r.randrange(w // 20)
        while x < w:
            k = int(w * wide * r.uniform(0.6, 1.4)); top = int(h * (1 - r.uniform(low, high))); d.rectangle([x, top, x + k, h], ink)
            if r.random() < 0.3: d.line([(x + k // 2, top), (x + k // 2, top - h // 14)], ink, max(1, w // 300))
            if wide > 0.06:
                s = max(2, w // 160)
                for wy in range(top + 2 * s, h, 3 * s):
                    for wx in range(x + s, x + k - s, 2 * s):
                        if r.random() < 0.16: d.rectangle([wx, wy, wx + s - 2, wy + s - 1], (250, 170, 70))
            x += k + r.randrange(max(1, w // 90))
    return img

def sprite(wad, name):
    """A picture out of Freedoom, in Doom's own format or in that of raw_art.py"""
    d, pal = wad[name], wad["PLAYPAL"]
    if d[:4] == b"BZT2":
        import lz4.block
        w, h = struct.unpack_from("<HH", d, 4); px = lz4.block.decompress(d[16:], uncompressed_size=w * h)
        flat = Image.new("RGBA", (h, w)); flat.putdata([(*pal[3 * c:3 * c + 3], 255 * (c > 0)) for c in px]); return flat.transpose(Image.TRANSPOSE)
    w, h = struct.unpack("<HH", d[:4]); img = Image.new("RGBA", (w, h))
    for x in range(w):
        p = struct.unpack_from("<I", d, 8 + 4 * x)[0]
        while d[p] != 255:
            for i in range(d[p + 1]): c = d[p + 3 + i]; img.putpixel((x, d[p] + i), (*pal[3 * c:3 * c + 3], 255))
            p += d[p + 1] + 4
    return img

def make_icon(art, head):
    """A cacodemon in front of the burning city. No words: the launcher shows it at 60 to 76 pixels, with the name below."""
    side = 80; head = head.crop(head.getbbox())
    mask = head.getchannel("A").point(lambda a: 255 if a > 127 else 0); x, y = (side - head.width) // 2, (side - head.height) // 2
    icon = art.resize((side, side), Image.LANCZOS)
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)): icon.paste((14, 4, 4), (x + dx, y + dy), mask)      # a dark edge
    icon.paste(head.convert("RGB"), (x, y), mask)
    return icon.resize((side * 2, side * 2), Image.NEAREST)

def main(pack, iwad, mod, out, title="Brutal Doom"):
    wad = dict(wad_lumps(open(iwad, "rb").read())); font = glyphs(wad)
    if pack == "-": sky = drawn_city(1186, 506); head = sprite(wad, "HEADA1")
    else:
        zin = inner(pack); sky = Image.open(io.BytesIO(zin.read("GRAPHICS/HDSKIES/SKYCIT2.png"))).convert("RGB"); z = zipfile.ZipFile(mod)
        head = Image.open(io.BytesIO(z.read(next(n for n in z.namelist() if n.upper().endswith("/HEADC1.PNG"))))).convert("RGBA")
    small = {c: ImageOps.expand(g, (0, 0, 1, 0)) for c, g in letters.glyphs().items()}        # a dot between two letters
    city = sky.crop((230, 0, 1186, 506)).resize((W, H), Image.LANCZOS)
    red, dark, sand = (255, 70, 40), (120, 0, 0), (255, 214, 150)
    # By night, in dark blue: the menu's letters stand out against it, and so does the red name of the game
    city.info.clear(); grey = city.convert("L")
    night = lambda *k: Image.merge("RGB", [grey.point([int(top * (i / 255) ** 1.25) + low for i in range(256)]) for low, top in k])
    # The menu shows Doom's own 256 colours, whose only dark blues are pure ones, and darkens the picture by half
    blue = lambda k: [int(max(0, min(255, k(i / 255)))) for i in range(256)]
    none = [0] * 256
    Image.merge("RGB", [grey.point(c) for c in (none, none, blue(lambda v: 50 + v * 420))]).save(f"{out}/TITLEPIC.png", optimize=True)
    city = night((4, 62), (8, 92), (18, 128))
    if pack == "-": Image.eval(city, lambda v: v * 2 // 5).save(f"{out}/back.png", optimize=True)          # behind the words of the setup
    logo = Image.new("RGB", (190, 24), (255, 0, 255)); text(logo, font, title, 4, 2, red, dark, wide=190)
    clear = logo.convert("RGBA"); clear.putdata([(0, 0, 0, 0) if c[:3] == (255, 0, 255) else c for c in clear.getdata()])
    file = io.BytesIO(); clear.save(file, "PNG"); d = file.getvalue()
    grab = b"grAb" + struct.pack(">ii", (190 - 132) // 2, -24)       # the menu expects a logo 132 wide: hang ours centred, and below the cut-off top
    open(f"{out}/M_DOOM.png", "wb").write(d[:33] + struct.pack(">I", 8) + grab + struct.pack(">I", zlib.crc32(grab)) + d[33:])
    img = city.copy(); shade = Image.new("RGB", (W, H)); mask = Image.new("L", (W, H))
    for y in range(H): mask.paste(min(225, max(0, (y - 56) * 6)), (0, y, W, y + 1))
    img.paste(shade, (0, 0), mask)
    text(img, font, title, 16, 3, red, dark)
    if pack != "-": text(img, small, "Extermination Day", 46, 1, sand, (214, 130, 60))
    keys = [("F X", "Move"), ("Z C", "Turn"), ("D G", "Step aside"), ("1 - 7", "Guns"), ("Enter", "Open"),
            ("Space", "Fire"), ("M", "Jump"), ("N", "Kick"), ("B", "Grenade"), ("J", "Reload")]
    plain = ImageFont.load_default_imagefont(); d = ImageDraw.Draw(img); d.fontmode = "1"
    for i, (k, what) in enumerate(keys):
        x, y = (26, 178)[i // 5], 74 + 13 * (i % 5)
        d.text((x, y), k, (255, 150, 60), plain); d.text((x + 42, y), what, (240, 236, 228), plain)
    text(img, small, "Loading", 145, 1, sand, (214, 130, 60))
    img.save(f"{out}/loading.png")
    px = img.tobytes()
    with open(f"{out}/loading.565", "wb") as f:
        for i in range(0, len(px), 3): f.write(struct.pack("<H", (px[i] >> 3) << 11 | (px[i + 1] >> 2) << 5 | px[i + 2] >> 3))
    make_icon(sky.crop((440, 86, 860, 506)), head).save(f"{out}/brutalzero.png", optimize=True)

main(*sys.argv[1:])
