#!/usr/bin/env python3
"""Zip each folder of mod/ into a pk3. Usage: pack_mod.py <mod dir> <out dir>"""
import os, sys, zipfile
for name in ("common", "west", "area51", "city"):
    out = f"{sys.argv[2]}/{'brutalzero' if name == 'common' else name}.pk3"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(os.listdir(f"{sys.argv[1]}/{name}")):
            z.writestr(zipfile.ZipInfo(f, (2020, 1, 1, 0, 0, 0)), open(f"{sys.argv[1]}/{name}/{f}", "rb").read())
