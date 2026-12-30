#!/usr/bin/env python3
"""Cut the Hell on Earth Starter Pack down to the levels that ship, without its 110 MB of music.
Usage: cut_levels.py <hellonearthstarterpack.wad> <maps.wad> <art.wad>"""
import struct, sys
from raw_art import wad_lumps

KEEP = {f"MAP{i:02}" for i in (1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 14, 15, 17, 31, 32)}
PARTS = {"THINGS", "LINEDEFS", "SIDEDEFS", "VERTEXES", "SEGS", "SSECTORS", "NODES", "SECTORS", "REJECT", "BLOCKMAP",
         "BEHAVIOR", "SCRIPTS", "TEXTMAP", "ZNODES", "DIALOGUE", "ENDMAP"}
MUSIC = (b"ID3", b"OggS", b"\xff\xfb", b"\xff\xfa", b"\xff\xf3", b"MThd", b"MUS\x1a", b"fLaC")

def save(path, lumps):
    body, dirs = bytearray(), b""
    for n, d in lumps: dirs += struct.pack("<ii8s", 12 + len(body), len(d), n.encode("latin1")); body += d
    open(path, "wb").write(b"PWAD" + struct.pack("<ii", len(lumps), 12 + len(body)) + body + dirs)
    print(f"{path.split('/')[-1]}: {len(lumps)} lumps, {len(body) / 1e6:.1f} MB")

lumps = [(n.upper(), d) for n, d in wad_lumps(open(sys.argv[1], "rb").read())]
maps, art, i, inside = [], [], 0, False
while i < len(lumps):
    n, d = lumps[i]; i += 1
    if not inside and i < len(lumps) and lumps[i][0] in ("THINGS", "TEXTMAP"):
        j = i
        while j < len(lumps) and lumps[j][0] in PARTS: j += 1
        if n in KEEP: maps += [(n, b"")] + lumps[i:j]
        i = j; continue
    if n.endswith("_START"): inside = True
    if n.endswith("_END"): inside = False
    if inside or n.endswith("_END") or not (n in ("MAPINFO", "TITLEPIC") or d.startswith(MUSIC) and len(d) > 200000): art.append((n, d))
save(sys.argv[2], maps); save(sys.argv[3], art)
