#!/usr/bin/env python3
"""Pack mod/ with the title art and the guns that make_guns.py made.
Usage: pack_mod.py <mod dir> <guns dir> <dir with TITLEPIC.png and M_DOOM.png> <out.pk3>"""
import os, sys, zipfile

mod, guns, screens, out = sys.argv[1:5]
files = {n: open(f"{mod}/{n}", "rb").read() for n in sorted(os.listdir(mod)) if not n.startswith(".")}
for n in ("TITLEPIC", "M_DOOM"): files[f"graphics/{n}.png"] = open(f"{screens}/{n}.png", "rb").read()
for d, _, names in sorted(os.walk(guns)):
    for n in sorted(names): files[os.path.relpath(os.path.join(d, n), guns)] = open(os.path.join(d, n), "rb").read()
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for n, d in files.items(): z.writestr(zipfile.ZipInfo(n, (2020, 1, 1, 0, 0, 0)), d)
