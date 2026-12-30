#!/usr/bin/env python3
"""Pull the cowboy enemy sprites out of FISTFUL.WAD into a small WAD.

The WAD also gets the main game's red status bar digits: Fistful's are dark brown,
and on the small screen nobody can read them.

BDLite has its own soldier sprites with the same names, and the last file
loaded wins. Loading only these keeps BDLite's weapons and death animations.
Usage: make_west.py FISTFUL.WAD freedoom2.wad out.wad
"""
import struct, sys

def lumps(data):
    count, table = struct.unpack("<ii", data[4:12])
    for i in range(count):
        pos, size, name = struct.unpack("<ii8s", data[table + i * 16:table + i * 16 + 16])
        yield name.split(b"\0")[0].decode("latin1").upper(), data[pos:pos + size]

src = open(sys.argv[1], "rb").read()
keep = [(n, d) for n, d in lumps(src)
        if d and n[:4] in ("POSS", "SPOS", "CPOS") and len(n) >= 6 and n[4] in "ABCDEFG" and n[5] != "0"]
if len(keep) < 60:
    sys.exit(f"only {len(keep)} cowboy sprites found: wrong WAD?")
digits = [(n, d) for n, d in lumps(open(sys.argv[2], "rb").read()) if n.startswith(("STTNUM", "STTMINUS", "STTPRCNT", "STYSNUM"))]
out = digits + [("S_START", b"")] + keep + [("S_END", b"")]
body, table = b"", b""
for name, data in out:
    table += struct.pack("<ii8s", 12 + len(body), len(data), name.encode())
    body += data
open(sys.argv[3], "wb").write(b"PWAD" + struct.pack("<ii", len(out), 12 + len(body)) + body + table)
print(f"{len(keep)} sprites, {len(digits)} digits")
