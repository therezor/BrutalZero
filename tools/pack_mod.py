#!/usr/bin/env python3
"""Pack folders into one .pk3, a later one wins; "letters" stands for what letters.py draws, and a picture or a text goes in
by its name: graphics/TITLEPIC.png=build/data/TITLEPIC.png
Usage: pack_mod.py <out.pk3> <folder | letters | name=file>..."""
import os, subprocess, sys, tempfile, zipfile

out = sys.argv[1]
files = {}
def add(top):
    for d, _, names in sorted(os.walk(top)):
        for n in sorted(names):
            if not n.startswith("."): files[os.path.relpath(os.path.join(d, n), top)] = open(os.path.join(d, n), "rb").read()
for what in sys.argv[2:]:
    if what == "letters":
        with tempfile.TemporaryDirectory() as d:
            subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "letters.py"), d], check=True); add(d)
    elif "=" in what: n, path = what.split("=", 1); files[n] = open(path, "rb").read()
    else: add(what)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for n, d in files.items(): z.writestr(zipfile.ZipInfo(n, (2020, 1, 1, 0, 0, 0)), d)
