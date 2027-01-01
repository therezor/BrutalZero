#!/usr/bin/env python3
"""The story pack for the store: the same levels, things, pictures and sounds, but with the store's name on the title, and without
the music that belongs to other games. The makers of the levels cannot give that away, so Freedoom's tunes play there.
Every other file keeps its length, those tunes too (zeros fill them up): the engine compares the lengths before a network game, and
so this package and the full one can play together.
Usage: store_story.py <story.pk3> <freedoom2.wad> <dir with TITLEPIC.png and M_DOOM.png> <out.pk3>"""
import os, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from raw_art import wad_lumps

# Whose it is, from the pack's own Music/CREDIT and the files' tags -> Freedoom's tune in its place
MUSIC = {"edmu04": "D_STALKS", "edmu05": "D_COUNTD", "edmu06": "D_BETWEE", "edmu10": "D_THE_DA",     # Quake II and III (Sonic Mayhem)
         "edmu14": "D_DDTBLU", "edmu17": "D_IN_CIT", "edmu18": "D_DEAD",                             # the same
         "edmu19": "D_ROMERO",                                                                     # Descent II
         "duty": "D_ADRIAN",                                                                       # Quake, Scourge of Armagon
         "edmu11": "D_RUNNIN"}                                                                     # nobody is named

story, freedoom, title, out = sys.argv[1:5]
doom = dict(wad_lumps(open(freedoom, "rb").read())); todo = set(MUSIC)
with zipfile.ZipFile(story) as z, zipfile.ZipFile(out, "w") as o:
    for i in z.infolist():
        d = z.read(i); top, _, name = i.filename.partition("/"); base = name.split(".")[0]
        if top == "graphics" and base in ("TITLEPIC", "M_DOOM"): d = open(f"{title}/{name}", "rb").read()
        if top == "music" and base in MUSIC:
            tune = doom[MUSIC[base]]; todo.remove(base)
            if len(tune) > len(d): sys.exit(f"{MUSIC[base]} is longer than {base}")
            d = tune + bytes(len(d) - len(tune))
        o.writestr(zipfile.ZipInfo(i.filename, (2020, 1, 1, 0, 0, 0)), d)
if todo: sys.exit(f"not in the pack: {todo}")
print(f"{os.path.basename(out)} for the store: {len(MUSIC)} tunes of other games replaced")
