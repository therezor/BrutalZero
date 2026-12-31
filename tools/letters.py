#!/usr/bin/env python3
"""The letters of the menus and the messages: upright and thick with a black edge, like the name of the game on the title.
Freedoom's own lean over and have a diamond for an O and a triangle for an A, which on a small screen take guessing.
Usage: letters.py <out dir>    writes fonts/SmallFont and fonts/BigFont, and the red words after a level (needs Pillow)"""
import os, sys
from PIL import Image

W, H = 6, 7                                 # most letters; stems are two dots wide, bars are one dot high
DRAWN = """
A .####. ##..## ##..## ###### ##..## ##..## ##..##
B #####. ##..## ##..## #####. ##..## ##..## #####.
C .####. ##..## ##.... ##.... ##.... ##..## .####.
D #####. ##..## ##..## ##..## ##..## ##..## #####.
E ###### ##.... ##.... #####. ##.... ##.... ######
F ###### ##.... ##.... #####. ##.... ##.... ##....
G .####. ##..## ##.... ##.### ##..## ##..## .####.
H ##..## ##..## ##..## ###### ##..## ##..## ##..##
I #### .##. .##. .##. .##. .##. ####
J ....## ....## ....## ....## ##..## ##..## .####.
K ##..## ##..## ##.##. ####.. ##.##. ##..## ##..##
L ##.... ##.... ##.... ##.... ##.... ##.... ######
M ##...## ###.### ####### ##.#.## ##...## ##...## ##...##
N ##..## ###.## ###### ##.### ##..## ##..## ##..##
O .####. ##..## ##..## ##..## ##..## ##..## .####.
P #####. ##..## ##..## #####. ##.... ##.... ##....
Q .####. ##..## ##..## ##..## ##..## ##.##. .##.##
R #####. ##..## ##..## #####. ##.##. ##..## ##..##
S .####. ##..## ##.... .####. ....## ##..## .####.
T ###### ..##.. ..##.. ..##.. ..##.. ..##.. ..##..
U ##..## ##..## ##..## ##..## ##..## ##..## .####.
V ##..## ##..## ##..## ##..## ##..## .####. ..##..
W ##...## ##...## ##...## ##.#.## ####### ###.### ##...##
X ##..## ##..## .####. ..##.. .####. ##..## ##..##
Y ##..## ##..## ##..## .####. ..##.. ..##.. ..##..
Z ###### ....## ...##. ..##.. .##... ##.... ######
0 .####. ##..## ##.### ###### ###.## ##..## .####.
1 .##. ###. .##. .##. .##. .##. ####
2 .####. ##..## ....## ...##. ..##.. .##... ######
3 .####. ##..## ....## ..###. ....## ##..## .####.
4 ...### ..#### .##.## ##..## ###### ....## ....##
5 ###### ##.... #####. ....## ....## ##..## .####.
6 .####. ##.... ##.... #####. ##..## ##..## .####.
7 ###### ....## ...##. ..##.. ..##.. ..##.. ..##..
8 .####. ##..## ##..## .####. ##..## ##..## .####.
9 .####. ##..## ##..## .##### ....## ....## .####.
! ## ## ## ## ## .. ##
" ##.## ##.## ##.## ..... ..... ..... .....
# .##.## .##.## ###### .##.## ###### .##.## .##.##
$ ..##.. .##### ##.... .####. ....## #####. ..##..
% ##..## ##..## ...##. ..##.. .##... ##..## ##..##
& .###.. ##.##. .###.. .###.# ##.### ##.##. .###.#
' ## ## ## .. .. .. ..
( .## ##. ##. ##. ##. ##. .##
) ##. .## .## .## .## .## ##.
* ...... ##..## .####. ###### .####. ##..## ......
+ ...... ..##.. ..##.. ###### ..##.. ..##.. ......
, ... ... ... ... .## .## ##.
- .... .... .... #### .... .... ....
. .. .. .. .. .. ## ##
/ ....## ....## ...##. ..##.. .##... ##.... ##....
: .. ## ## .. .. ## ##
; ... .## .## ... .## .## ##.
< ...## ..##. .##.. ##... .##.. ..##. ...##
= ..... ..... ##### ..... ##### ..... .....
> ##... .##.. ..##. ...## ..##. .##.. ##...
? .####. ##..## ....## ...##. ..##.. ...... ..##..
@ .####. ##..## ##.### ##.### ##.### ##.... .#####
[ #### ##.. ##.. ##.. ##.. ##.. ####
\\ ##.... ##.... .##... ..##.. ...##. ....## ....##
] #### ..## ..## ..## ..## ..## ####
^ ..##.. .####. ##..## ...... ...... ...... ......
_ ...... ...... ...... ...... ...... ...... ######
` ##. .## ... ... ... ... ...
{ ..## .##. .##. ##.. .##. .##. ..##
| ## ## ## ## ## ## ##
} ##.. .##. .##. ..## .##. .##. ##..
~ ...... ...... .##..# ###### #..##. ...... ......
"""
def glyphs():
    """Every letter as a mask, 7 dots high"""
    out = {}
    for line in DRAWN.strip().splitlines():
        c, *rows = line.split(); wide = len(rows[0]); assert len(rows) == H and all(len(r) == wide for r in rows), line
        g = Image.new("L", (wide, H)); g.putdata([255 * (p == "#") for r in rows for p in r]); out[c] = g
    return out

def glyph(mask, size, top=(255, 255, 255), bottom=(176, 176, 176)):
    """One letter for the game: running down from light to dark, with a black edge all round. The game colours grey ones."""
    w, h = mask.width * size, mask.height * size; big = mask.resize((w, h), Image.NEAREST); img = Image.new("RGBA", (w + 2 * size, h + 2 * size))
    for dx in range(-size, size + 1):
        for dy in range(-size, size + 1):
            if size == 1 or abs(dx) + abs(dy) <= size + 1: img.paste((0, 0, 0, 255), (size + dx, size + dy), big)
    ink = Image.new("RGBA", (w, h))
    for y in range(h): ink.paste((*(round(a + (b - a) * y / (h - 1)) for a, b in zip(top, bottom)), 255), (0, y, w, y + 1))
    img.paste(ink, (size, size), big); return img

WORDS = {"WIF": "finished", "WIENTER": "entering", "WIOSTK": "kills", "WIOSTI": "items", "WIOSTS": "secret", "WISCRT2": "secret", "WITIME": "time",
         "WIPAR": "par", "WISUCKS": "sucks", "WIPCNT": "%", "WICOLON": ":", "WIMINUS": "-", **{f"WINUM{i}": str(i) for i in range(10)}}
def word(font, s, size, *colours):
    masks = [font[c] for c in s.upper()]; img = Image.new("RGBA", (sum(m.width + 1 for m in masks) * size + size, (H + 2) * size)); x = 0
    for m in masks: g = glyph(m, size, *colours); img.alpha_composite(g, (x, 0)); x += g.width - size
    return img

if __name__ == "__main__":
    for name, size, space in (("SmallFont", 1, 4), ("BigFont", 2, 9)):
        d = f"{sys.argv[1]}/fonts/{name}"; os.makedirs(d, exist_ok=True)
        for c, mask in glyphs().items(): glyph(mask, size).save(f"{d}/{ord(c):04X}.png", optimize=True)
        with open(f"{d}/font.inf", "w") as f: f.write(f"Kerning {-size}\nSpaceWidth {space + size}\nFontHeight {H * size + 2 * size}\n")
    os.makedirs(f"{sys.argv[1]}/graphics", exist_ok=True)
    for name, s in WORDS.items(): word(glyphs(), s, 2, (255, 70, 40), (150, 0, 0)).save(f"{sys.argv[1]}/graphics/{name}.png", optimize=True)
