#!/usr/bin/env python3
"""Pack mod/ with the title art, and the art and sounds of the extra weapons from the full Brutal Doom.
Usage: pack_mod.py <mod dir> <brutalv20b.pk3> <dir with TITLEPIC.png and M_DOOM.png> <out.pk3>"""
import array, io, math, os, random, sys, wave, zipfile

ART = ("PISG", "PISS", "PISF", "PISR", "MP40", "MP4S", "MP4R", "GLAN", "GLAF", "GLR1", "GLAP", "RAIL", "RAIS", "RAIF", "RAIR", "SRCG")
SOUNDS = {"DSPISTOL.OGG": "pistol", "MP40.OGG": "mp40", "DSGRFIRE": "launcher", "DSGROPEN": "open", "DSGRLOAD": "load", "DSGRCLOS": "close"}

def railgun():
    """Brutal Doom has no sound of its own for the railgun: a crack, then a falling hum."""
    rate, rnd, out, phase = 22050, random.Random(1), array.array("h"), 0.0
    for i in range(int(rate * 0.8)):
        t = i / rate; phase += 2 * math.pi * (70 + 2300 * math.exp(-9 * t)) / rate
        v = 0.75 * math.exp(-5 * t) * (math.sin(phase) + 0.4 * math.sin(2.01 * phase)) + 0.8 * math.exp(-38 * t) * rnd.uniform(-1, 1)
        out.append(int(32000 * max(-1, min(1, v))))
    f = io.BytesIO(); w = wave.open(f, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(out.tobytes()); w.close()
    return f.getvalue()

mod, brutal, screens, out = sys.argv[1:5]
files = {n: open(f"{mod}/{n}", "rb").read() for n in sorted(os.listdir(mod)) if not n.startswith(".")}
for n in ("TITLEPIC", "M_DOOM"): files[f"graphics/{n}.png"] = open(f"{screens}/{n}.png", "rb").read()
files["sounds/bz/railgun.ogg"] = railgun()                    # the engine goes by the contents, not the name
with zipfile.ZipFile(brutal) as z:
    for n in z.namelist():
        base = n.split("/")[-1].upper()
        if n.upper().startswith("SPRITES/") and base[:4] in ART: files["sprites/" + base.split(".")[0]] = z.read(n)
        if n.upper().startswith("SOUNDS/") and base in SOUNDS: files[f"sounds/bz/{SOUNDS[base]}.ogg"] = z.read(n)
missing = [a for a in ART if not any(n.startswith("sprites/" + a) for n in files)] + [s for s in SOUNDS.values() if f"sounds/bz/{s}.ogg" not in files]
if missing: sys.exit(f"not in the level pack's Brutal Doom: {missing}")
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for n, d in files.items(): z.writestr(zipfile.ZipInfo(n, (2020, 1, 1, 0, 0, 0)), d)
