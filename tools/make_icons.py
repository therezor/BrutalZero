#!/usr/bin/env python3
"""Draw the three 100x100 home-screen icons. Usage: make_icons.py <out dir>   (needs Pillow)"""
import sys
from PIL import Image, ImageDraw

N = 400  # drawn at 4x, then scaled down

def sky(top, bottom):
    img = Image.new("RGB", (N, N)); d = ImageDraw.Draw(img)
    for y in range(N):
        t = y / N
        d.line([(0, y), (N, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bottom)))
    return img, d

def splat(d, x, y, r):
    red = (176, 12, 16)
    d.ellipse([x - r, y - r, x + r, y + r], fill=red)
    for dx, dy, s in ((-1.3, -.5, .35), (1.2, -.8, .28), (.9, 1.1, .4), (-.9, 1.2, .25), (1.6, .3, .18), (-1.7, .6, .16)):
        d.ellipse([x + dx * r - s * r, y + dy * r - s * r, x + dx * r + s * r, y + dy * r + s * r], fill=red)

def west():
    img, d = sky((120, 34, 20), (246, 150, 52))
    d.ellipse([130, 110, 290, 270], fill=(255, 214, 110))
    d.polygon([(0, 270), (40, 190), (120, 190), (150, 270)], fill=(110, 44, 26))
    d.polygon([(270, 270), (300, 160), (380, 160), (400, 220), (400, 270)], fill=(110, 44, 26))
    d.rectangle([0, 268, N, N], fill=(66, 28, 18))
    c = (24, 14, 12)
    d.rounded_rectangle([176, 120, 226, 350], 25, fill=c)
    d.rounded_rectangle([106, 170, 140, 260], 17, fill=c); d.rounded_rectangle([106, 230, 190, 262], 16, fill=c)
    d.rounded_rectangle([262, 150, 296, 240], 17, fill=c); d.rounded_rectangle([212, 210, 296, 242], 16, fill=c)
    splat(d, 318, 330, 34); return img

def area51():
    img, d = sky((6, 10, 30), (30, 60, 74))
    for x, y in ((50, 60), (120, 30), (330, 50), (290, 110), (70, 140), (370, 150)): d.ellipse([x, y, x + 7, y + 7], fill=(220, 230, 255))
    d.polygon([(165, 150), (235, 150), (320, 330), (80, 330)], fill=(92, 168, 104))
    d.ellipse([140, 70, 260, 160], fill=(150, 220, 170)); d.ellipse([70, 105, 330, 175], fill=(120, 130, 146))
    for x in (110, 185, 260): d.ellipse([x, 135, x + 28, 157], fill=(255, 226, 120))
    d.rectangle([0, 330, N, N], fill=(48, 40, 30))
    for x in range(10, N, 60): d.line([(x, 262), (x, 372)], fill=(200, 204, 208), width=8)
    for y in (276, 306, 336): d.line([(0, y), (N, y)], fill=(170, 176, 182), width=5)
    splat(d, 300, 350, 30); return img

def city():
    img, d = sky((10, 8, 26), (92, 32, 52))
    d.ellipse([270, 40, 340, 110], fill=(238, 232, 210))
    for x, w, h in ((0, 80, 190), (90, 70, 270), (170, 90, 220), (270, 60, 300), (340, 60, 180)):
        d.rectangle([x, 340 - h, x + w, 340], fill=(20, 20, 32))
        for wy in range(340 - h + 18, 320, 34):
            for wx in range(x + 12, x + w - 14, 26):
                if (wx * 7 + wy * 3) % 5 < 2: d.rectangle([wx, wy, wx + 12, wy + 16], fill=(252, 206, 96))
    d.rectangle([0, 340, N, N], fill=(38, 38, 46))
    for x in range(20, N, 90): d.rectangle([x, 366, x + 46, 374], fill=(226, 206, 120))
    splat(d, 110, 330, 34); return img

for name, draw in (("west", west), ("area51", area51), ("city", city)):
    draw().resize((100, 100), Image.LANCZOS).save(f"{sys.argv[1]}/brutalzero-{name}.png", optimize=True)
