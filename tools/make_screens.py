#!/usr/bin/env python3
"""The loading picture (raw RGB565, 320x170), the title picture, the menu logo and the home-screen icon, from the level pack's own skyline.
Usage: make_screens.py <level pack art.wad> <freedoom2.wad> <out dir>   (needs Pillow)"""
import io, os, struct, sys, zlib
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from raw_art import wad_lumps

W, H = 320, 170
def glyphs(wad):
    """Freedoom's small font as masks: only the lit pixels, not the dark edge each letter comes with."""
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
    s = s.upper(); long = sum(font[c].width if c in font else 4 for c in s); mask = Image.new("L", (long, 8)); at = 0
    for c in s:
        if c in font: mask.paste(font[c], (at, 0)); at += font[c].width
        else: at += 4
    mask = mask.resize((long * size, 8 * size), Image.NEAREST); x = (wide - mask.width) // 2 if x is None else x
    for dx in range(-size, size + 1):
        for dy in range(-size, size + 1):
            if abs(dx) + abs(dy) <= size + 1: img.paste((0, 0, 0), (x + dx, y + dy), mask)
    ink = Image.new("RGB", mask.size)
    for j in range(mask.height): ink.paste(tuple(int(a + (b - a) * j / mask.height) for a, b in zip(top, bottom)), (0, j, mask.width, j + 1))
    img.paste(ink, (x, y), mask)

def main(pack, iwad, out):
    art = dict(wad_lumps(open(pack, "rb").read())); font = glyphs(dict(wad_lumps(open(iwad, "rb").read())))
    city = Image.open(io.BytesIO(art["INTER2"])).convert("RGB").crop((0, 22, 320, 192))
    red, dark, sand = (255, 70, 40), (120, 0, 0), (255, 214, 150)
    city.save(f"{out}/TITLEPIC.png", optimize=True)
    logo = Image.new("RGB", (190, 24), (255, 0, 255)); text(logo, font, "Brutal Doom", 4, 2, red, dark, wide=190)
    clear = logo.convert("RGBA"); clear.putdata([(0, 0, 0, 0) if c[:3] == (255, 0, 255) else c for c in clear.getdata()])
    file = io.BytesIO(); clear.save(file, "PNG"); d = file.getvalue()
    grab = b"grAb" + struct.pack(">ii", (190 - 132) // 2, -24)       # the menu expects a logo 132 wide: hang ours centred, and below the cut-off top
    open(f"{out}/M_DOOM.png", "wb").write(d[:33] + struct.pack(">I", 8) + grab + struct.pack(">I", zlib.crc32(grab)) + d[33:])
    img = city.copy(); shade = Image.new("RGB", (W, H)); mask = Image.new("L", (W, H))
    for y in range(H): mask.paste(min(225, max(0, (y - 64) * 6)), (0, y, W, y + 1))
    img.paste(shade, (0, 0), mask)
    text(img, font, "Brutal Doom", 16, 3, red, dark); text(img, font, "Hell on Earth", 46, 1, sand, (214, 130, 60))
    keys = [("F X", "Move"), ("Z C", "Turn"), ("D G", "Step aside"), ("Space", "Fire"), ("V", "Second fire"), ("E", "Open, use"), ("R", "Reload"), ("Q T", "Next weapon")]
    plain = ImageFont.load_default_imagefont(); d = ImageDraw.Draw(img); d.fontmode = "1"
    for i, (k, what) in enumerate(keys):
        x, y = (26, 168)[i // 4], 88 + 15 * (i % 4)
        d.text((x, y), k, (255, 150, 60), plain); d.text((x + 42, y), what, (240, 236, 228), plain)
    img.save(f"{out}/loading.png")
    px = img.tobytes()
    with open(f"{out}/loading.565", "wb") as f:
        for i in range(0, len(px), 3): f.write(struct.pack("<H", (px[i] >> 3) << 11 | (px[i + 1] >> 2) << 5 | px[i + 2] >> 3))
    icon = city.crop((170, 20, 320, 170)).resize((100, 100), Image.LANCZOS)
    text(icon, font, "Brutal", 6, 2, red, dark, wide=100); text(icon, font, "Doom", 26, 2, red, dark, wide=100)
    icon.save(f"{out}/brutalzero.png", optimize=True)

main(*sys.argv[1:])
