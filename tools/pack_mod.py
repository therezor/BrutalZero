#!/usr/bin/env python3
"""Pack mod/ with the title art and the guns that make_guns.py made.
Usage: pack_mod.py <mod dir> <guns dir> <dir with TITLEPIC.png and M_DOOM.png> <out.pk3>"""
import os, subprocess, sys, tempfile, zipfile

mod, guns, screens, out = sys.argv[1:5]
files = {}
def add(top):
    for d, _, names in sorted(os.walk(top)):
        for n in sorted(names):
            if not n.startswith("."): files[os.path.relpath(os.path.join(d, n), top)] = open(os.path.join(d, n), "rb").read()
add(mod)
for n in ("TITLEPIC", "M_DOOM"): files[f"graphics/{n}.png"] = open(f"{screens}/{n}.png", "rb").read()
add(guns)
with tempfile.TemporaryDirectory() as d:
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "letters.py"), d], check=True); add(d)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for n, d in files.items(): z.writestr(zipfile.ZipInfo(n, (2020, 1, 1, 0, 0, 0)), d)
