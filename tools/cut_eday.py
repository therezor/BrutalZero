#!/usr/bin/env python3
"""Cut Extermination Day down to the levels that ship and to what stands on them.
Usage: cut_eday.py <EDAY_VANILLA.17.zip> <bdlite.pk3> <freedoom2.wad> <maps.wad> <story.pk3> <dir with TITLEPIC.png and M_DOOM.png>

The pack is 185 MB, made for a PC: 45 levels, 1700 kinds of things, half of them as 3D models, which the software
renderer does not draw. This keeps the chosen levels, the things those need, down to the last splinter, and their
pictures and sounds. Cars and lamp posts become flat pictures (model_sprites.py), the music goes down to 56 kbit/s, and
the dialogue goes from scripts meant for 640x400 to our own subtitles (mod/STORY)."""
import collections, concurrent.futures as cf, io, os, re, struct, subprocess, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from raw_art import inner, wad_lumps
from hidden_rooms import settle
from model_sprites import RENAME, RUBBLE, sprites
from tank_view import TEXTURES as TANK_VIEW, pictures as tank_view
from walker_view import TEXTURES as WALKER_VIEW, pictures as walker_view

# level in the pack -> level in the game, and its music
LEVELS = {"MAP12": ("MAP12", "EDMU11"), "MAP15": ("MAP15", "EDMU14"), "MAP16": ("MAP16", "EDMU13"), "MAP18B": ("MAP18", "EDMU16"),
          "MAP19": ("MAP19", "EDMU17"), "MAP20": ("MAP20", "EDMU18"), "MAP21": ("MAP21", "EDMU15"), "MAP22": ("MAP22", "EDMU19"),
          "MAP01": ("MAP01", "EDMU01"), "MAP02": ("MAP02", "EDMU02"), "MAP03": ("MAP03", "EDMU03"), "MAP04": ("MAP04", "EDMU04"),
          "MAP05": ("MAP05", "EDMU05"), "MAP06": ("MAP06", "EDMU06"), "MAP10": ("MAP10", "EDMU10"),
          "MAP42": ("MAP42", "DUTY")}
# What we add. The 2019 version of the pack had tanks on these spots; the one made for other mods has guns and demons there.
TANK, MECH, BIKE, ENEMY_TANK = 25001, 25002, 25003, 25004
SWAP = {("MAP16", 848, 5024): ENEMY_TANK, ("MAP20", 2952, -11760): ENEMY_TANK, ("MAP20", 3504, -6448): ENEMY_TANK,
        ("MAP20", 3586, -17238): ENEMY_TANK, ("MAP20", -13536, -4808): TANK, ("MAP22", -9531, -427): TANK}
# ... and on these there was nothing: level, x, y, angle, what
ADD = [("MAP12", -2900, -1080, 180, BIKE), ("MAP15", -7050, -6000, 90, TANK), ("MAP15", -7182, -6002, 90, BIKE),
       ("MAP16", -7780, 4700, 90, BIKE), ("MAP21", -150, -2050, 90, MECH),
       ("MAP12", -632, -940, 135, 2)]                               # the pack has no place for the second player here
# Where the players of a deathmatch start: far from each other, and each can walk to all the others. The Mars levels have
# their own.
ARENAS = {"MAP18B": [(-482, 1096, 315), (350, -1976, 45), (446, -632, 0), (862, 1096, 270), (158, 328, 315), (-290, -1272, 45)],
          "MAP20": [(-4384, -6368, 135), (-7360, -5056, 0), (-5440, -4768, 135), (-6176, -6368, 90), (-6848, -3872, 315), (-5280, -3712, 270), (-5312, -5792, 90)],
          "MAP21": [(-1004, 370, 315), (1108, -1294, 180), (-684, -1422, 0), (724, 370, 270), (-140, -398, 315), (1268, -366, 225), (212, -1230, 45), (-1004, -590, 0)]}
ADD += [("MAP02", -400, 408, 0, 11)]
ADD += [(name, x, y, angle, 11) for name, starts in ARENAS.items() for x, y, angle in starts]
# The army on the last level: 80 marines who looked for somebody to shoot every tic, with bullets that felt their way in
# steps of 2 units, 100 a tic. Half of the crowd at the start stays, thinks every other tic, and shoots thicker bullets.
ARMY = {4304, 4105, 4106, 4107}
CHEAPER = {"map21marinetracer": [(r"(?i)radius\s+2\b", "radius 8"), (r"(?i)speed\s+200\b", "speed 120")],
           "map21marines": [(r"([A-D])\1\1\1([A-D])\2\2\2 1 A_Chase", r"\1\1\2\2 2 A_Chase"), (r"(?i)speed\s+4\b", "speed 8")]}
# Lights only OpenGL shows, and other things that do nothing here. 9077 and 9078 showed a second storey of mountains over
# the canyon of MAP12, which is smaller than the road: further on you saw it from outside, cut off in the middle of the sky.
DROP = {9077, 9078, 9800, 9801, 9802, 9803, 9804, 9810, 9811, 9812, 9813, 9814, 9820, 9821, 9822, 9830, 9831, 9832, 21011, 32000}
# Subtitles for the 640x400 scripts: which of our scenes a class starts instead
SCENES = {"edaytxt01": 1, "edaytxt02": 2, "edaytxt03": 3, "edaytxt04": 4, "edaytxt05": 5}
# Pictures and sounds that our own code uses (mod/VEHICLES)
OURS = {"TNK1", "TNK9", "TANK", "TNKZ", "MECH", "BIKP", "BKHL", "BKHR", "BKHU", "8762"}
OUR_SOUNDS = {"tnkengs", "tankf", "tankre", "carcrash", "infrared", "mechwlk", "mechjump", "bike1", "bike1d", "bikesk", "bikesk2", "bikestrt", "mislfire"}
PARTS = {"THINGS", "LINEDEFS", "SIDEDEFS", "VERTEXES", "SEGS", "SSECTORS", "NODES", "SECTORS", "REJECT", "BLOCKMAP",
         "BEHAVIOR", "SCRIPTS", "TEXTMAP", "ZNODES", "DIALOGUE", "ENDMAP"}

outer, bdlite, freedoom, out_maps, out_pk3, title = sys.argv[1:7]
z = inner(outer)
files = {n.lower(): n for n in z.namelist() if not n.endswith("/")}          # of two files with one name, the later one counts
read = lambda n: z.read(files[n.lower()])
text = lambda n: read(n).decode("latin1").replace("\r", "")
base = lambda n: n.split("/")[-1].split(".")[0].upper()
strip = lambda t: re.sub(r"/\*.*?\*/", " ", re.sub(r"//[^\n]*", "", t), flags=re.S)
top = [n for n in files if "/" not in n]
bd = zipfile.ZipFile(bdlite)
bd_files = {n.lower(): n for n in bd.namelist() if not n.endswith("/")}
doom = {n.upper(): d for n, d in wad_lumps(open(freedoom, "rb").read())}
for n in ("TEXTURE1", "TEXTURE2"):
    if n in doom: d = doom[n]; doom.update({d[a:a + 8].split(b"\0")[0].decode("latin1").upper(): b"" for a in struct.unpack_from("<%di" % struct.unpack_from("<i", d)[0], d, 4)})

# ---- levels ---------------------------------------------------------------------------------------------------------
lumps = [(n.upper(), d) for n, d in wad_lumps(read("edaymaps.wad"))]
levels, i = {}, 0
while i < len(lumps):
    name = lumps[i][0]; i += 1; parts = []
    while i < len(lumps) and lumps[i][0] in PARTS: parts.append(lumps[i]); i += 1
    levels[name] = parts
numbers, textures, scripts, maps = collections.Counter(), set(), "", []
fix = lambda v: struct.pack("<i", round(v * 65536))
# The place and time of a level, big letters over the health and ammunition: up. The radio, 640x400: off the screen.
MOVES = [(struct.pack("<i", int(a * 65536)), fix(b)) for a, b in ((0.7, 0.13), (0.74, 0.19), (0.78, 0.25), (0.82, 0.31))] + [(fix(v), fix(2000)) for v in (340, 360, 370)]
for src, (dst, _) in LEVELS.items():
    maps.append((dst, b"")); done = crowd = 0; parts = dict(levels[src])
    if "VERTEXES" in parts:
        things, (moved, gone) = settle(parts); levels[src] = [(n, things if n == "THINGS" else d) for n, d in levels[src]]
        if moved or gone: print(f"{dst}: {moved} from hidden rooms stand on the level now, {gone} left out")
    for name, d in levels[src]:
        if name == "THINGS":
            keep = bytearray()
            for at in range(0, len(d) - 19, 20):
                t = list(struct.unpack_from("<HhhhHHHB5B", d, at)); 
                if t[5] == 11 and (src in ARENAS or t[1:3] == [-576, 2134]): continue       # that one of MAP02 is in the slime
                t[5] = swap = SWAP.get((src, t[1], t[2]), t[5]); done += (src, t[1], t[2]) in SWAP
                if swap in DROP: continue
                if src == "MAP22" and swap in ARMY and t[1] < -8000: crowd += 1
                if src == "MAP22" and swap in ARMY and t[1] < -8000 and crowd % 2: continue
                numbers[t[5]] += 1; keep += struct.pack("<HhhhHHHB5B", *t)
            for _, x, y, angle, what in (a for a in ADD if a[0] == src): numbers[what] += 1; keep += struct.pack("<HhhhHHHB5B", 0, x, y, 0, angle, what, 2023, *[0] * 6)
            d = bytes(keep)
        elif name == "SIDEDEFS":
            d = d.replace(b"FIRESK00", b"-\0\0\0\0\0\0\0")               # a picture that the pack does not have
            for at in range(0, len(d) - 29, 30):
                for k in (4, 12, 20): textures.add(d[at + k:at + k + 8].split(b"\0")[0].decode("latin1").upper())
        elif name == "SECTORS":
            for at in range(0, len(d) - 25, 26):
                for k in (4, 12): textures.add(d[at + k:at + k + 8].split(b"\0")[0].decode("latin1").upper())
        elif name == "TEXTMAP":
            t = d.decode("latin1"); textures |= {x.upper() for x in re.findall(r'texture\w*\s*=\s*"([^"]+)"', t, re.I)}
            def thing(m):
                n = int(re.search(r"\btype\s*=\s*(\d+)", m[0])[1])
                if n in DROP: return ""
                numbers[n] += 1; return m[0]
            d = re.sub(r"\bthing\b[^{]*\{[^}]*\}", thing, t).encode("latin1")
        elif name == "BEHAVIOR":
            for a, b in MOVES: d = d.replace(a, b)
        elif name == "SCRIPTS": scripts += d.decode("latin1"); continue
        maps.append((name, d))
    assert done == sum(k[0] == src for k in SWAP), src
textures |= {x.upper() for x in re.findall(r'(?:TEXTURE_\w+|sky\w*)\s*,\s*"(\w+)"', scripts)}
textures |= {x.upper() for x in re.findall(r'sky\d\s*=\s*"?(\w+)', text("mapinfo"))}
body, dirs = bytearray(), b""
for n, d in maps: dirs += struct.pack("<ii8s", 12 + len(body), len(d), n.encode()); body += d
open(out_maps, "wb").write(b"PWAD" + struct.pack("<ii", len(maps), 12 + len(body)) + body + dirs)

# ---- things: the classes that the levels name, and all that those name --------------------------------------------------
chunks = []
def include(n):
    for part in re.split(r'(?im)^[ \t]*(#include\s+"?[^"\n]+"?)[ \t]*$', strip(text(n))):
        m = re.match(r'(?i)#include\s+"?([^"\n]+?)"?\s*$', part)
        if m: include(m[1].strip())
        else: chunks.append(part)
for n in sorted(top):
    if n.split(".")[0] == "decorate": include(n)
Class = collections.namedtuple("Class", "name parent replaces number text")
classes = {}
for part in chunks:
    for m in re.finditer(r'(?im)^[ \t]*actor\s+"?(\w+)"?\s*(?::\s*"?(\w+)"?)?\s*(?:replaces\s+"?(\w+)"?)?\s*(\d+)?\s*\{', part):
        i, depth = m.end(), 1
        while depth and i < len(part): depth += (part[i] == "{") - (part[i] == "}"); i += 1
        classes[m[1].lower()] = Class(m[1], (m[2] or "").lower(), m[3], int(m[4] or 0), part[m.start():i].strip())
theirs = set()
for n, real in bd_files.items():
    if n.split("/")[0] in ("sprites", "sounds", "textures", "graphics", "flats", "patches", "music") or bd.getinfo(real).file_size > 600000: continue
    theirs |= {m.lower() for m in re.findall(r'(?im)^\s*(?:actor|class)\s+"?(\w+)', strip(bd.read(real).decode("latin1")))}
todo = [k for k, c in classes.items() if c.number and c.number in numbers or c.replaces] + [w.lower() for w in re.findall(r'"(\w+)"', scripts)]
need = set()
while todo:
    k = todo.pop()
    if k in need or k in theirs or k not in classes: continue
    need.add(k); todo.append(classes[k].parent); todo += [w.lower() for w in re.findall(r"\w+", classes[k].text)]
decorate = []
for k, c in classes.items():                                     # in their own order, so that parents come first
    if k not in need: continue
    t = c.text
    for a, b in next((v for name, v in CHEAPER.items() if k.startswith(name)), []): t = re.sub(a, b, t)
    for m in re.findall(r'ACS_NamedExecute\w*\s*\(\s*"(\w+)"[^)]*\)', t):
        t = re.sub(r'ACS_NamedExecute\w*\s*\(\s*"%s"[^)]*\)' % m, f'A_SpawnItem("BZ_Scene{SCENES[m.lower()]}")' if m.lower() in SCENES else "", t)
    def picture(m):                                              # a 3D model's frame -> our picture of it
        new, letters = (RUBBLE[2], {"D": "A"}) if m[2].upper() == RUBBLE[0] and set(m[4].upper()) == {"D"} else RENAME[m[2].upper()]
        return m[0] if not set(m[4].upper()) <= set(letters) else m[1] + new + m[3] + "".join(letters[c] for c in m[4].upper())
    t = re.sub(r"(?im)^([ \t]*(?:\w+:[ \t]*)?)(%s)([ \t]+)([A-Z]+)(?=\s)" % "|".join(RENAME), picture, t)
    decorate.append(t)
decorate = re.sub(r"\bPalmTree\b", "EdPalmTree", "\n".join(decorate) + "\n")                # the engine has a class of that name

# ---- pictures -------------------------------------------------------------------------------------------------------
out = {}
used = {w.upper() for w in re.findall(r'(?im)^\s*(?:\w+:\s*)?"?([\w\[\]\\^-]{4})"?\s+"?[A-Z\[\]\\#]+"?\s+(?:-?\d|random)', decorate)} | OURS
bd_pictures = {base(n) for n in bd_files if n.startswith("sprites/")}
for n in files:
    if n.startswith("sprites/") and base(n)[:4] in used and base(n) not in bd_pictures and base(n)[:4] not in ("PLAY", "POSS", "TNT1"): out["sprites/" + base(n).lower()] = read(n)
for n, d in sprites(read, files): out["sprites/" + n.lower()] = d
for n, d in [*tank_view(read), *walker_view(read)]: out["patches/" + n] = d
for n in ("TITLEPIC", "M_DOOM"): out[f"graphics/{n}.png"] = open(f"{title}/{n}.png", "rb").read()
out["textures.vehicles"] = (TANK_VIEW + WALKER_VIEW).encode()
anim = "\n".join(strip(text(n)) for n in sorted(top) if n.split(".")[0] == "animdefs" or n == "animfsa")
blocks = [b for b in re.split(r"(?im)^(?=\s*(?:texture|flat|switch|warp2?|animatedDoor|cameratexture)\b)", anim) if b.strip()]
keep_anim = []
for _ in range(3):                                               # a switch can lead to an animation, and the other way round
    for b in blocks:
        first = re.match(r'(?is)\s*(?:switch\s+(?:doom\s+\d+\s+|doom\s+)?|warp2?\s+(?:texture|flat)\s+|animatedDoor\s+|(?:texture|flat)\s+(?:optional\s+)?)"?([\w\[\]\\^-]+)', b)
        if not first or b in keep_anim or first[1].upper() not in textures: continue
        keep_anim.append(b); textures |= {x.upper() for x in re.findall(r'(?i)\b(?:pic|openpic)\s+"?([\w\[\]\\^-]+)', b)}
        for a, c in re.findall(r'(?is)range\s+"?(\w+)"?', b) and [(first[1].upper(), x.upper()) for x in re.findall(r'(?is)range\s+"?(\w+)"?', b)]:
            textures |= {base(n) for n in files if n.startswith("textures/") and a <= base(n) <= c and len(base(n)) == len(a)}
for n in files:
    if n.split("/")[0] in ("textures", "flats") and base(n) in textures: out["textures/" + base(n).lower()] = read(n)
    if n.startswith("graphics/") and base(n) in textures and base(n).startswith(("TSKY", "SUNRISE", "DESERT")): out["textures/" + base(n).lower()] = read(n)
    if n.startswith("patches/"): out["patches/" + base(n).lower()] = read(n)
lost = sorted(t for t in textures - set(doom) - {"-", ""} if "textures/" + t.lower() not in out)

# ---- sounds ---------------------------------------------------------------------------------------------------------
define, random, how = {}, {}, []
for n in sorted(top):
    if n.split(".")[0] != "sndinfo": continue
    for l in strip(text(n)).split("\n"):
        m = re.match(r'\s*\$random\s+"?([^\s"]+)"?\s*\{([^}]*)\}', l)
        if m: random[m[1].lower()] = (m[1], m[2].split()); continue
        m = re.match(r'(?i)\s*\$(volume|limit|rolloff|attenuation)\s+(\S+)\s+(.*\S)', l)
        if m: how.append((m[2].lower(), f"${m[1].lower()} {m[2]} {m[3]}")); continue
        m = re.match(r'\s*"?([\w/.-]+)"?\s*=?\s*"?([\w/.-]+)"?\s*$', l)
        if m: define[m[1].lower()] = (m[1], m[2])
known = {m.lower() for n, r in bd_files.items() if "/" not in n and n.startswith("sndinfo") for m in re.findall(r'(?m)^\s*(?:\$random\s+)?"?([\w/.-]+)', strip(bd.read(r).decode("latin1")))}
words = {w.lower() for w in re.findall(r'"([\w/.-]+)"', decorate + scripts)} | {w.lower() for w in re.findall(r'(?im)^\s*\w*sound\s+"?([\w/.-]+)', decorate)} | OUR_SOUNDS
def short(d):
    """Radio chatter and the noise of far-off fights run for minutes, and the game keeps all sounds in memory: half a minute will do."""
    if len(d) < 800000: return d
    r = subprocess.run(["ffmpeg", "-v", "error", "-t", "30", "-i", "pipe:0", "-map", "0:a:0", "-ac", "1", "-ar", "11025", "-af", "afade=t=in:d=1,afade=t=out:st=28:d=2",
                        "-f", "wav", "pipe:1"], input=d, capture_output=True)
    return d if r.returncode else r.stdout
sound_files = {base(n): n for n in files if n.startswith("sounds/")}
bd_sounds = {base(n) for n in bd_files if n.startswith("sounds/")}
info, todo, done = [], sorted(words), set()
while todo:
    w = todo.pop()
    if w in done or w in known: continue
    done.add(w)
    if w in random: info.append("$random %s { %s }" % (random[w][0], " ".join(random[w][1]))); todo += [x.lower() for x in random[w][1]]
    if w in define or w.upper() in sound_files:
        name, lump = define.get(w, (w, w)); lump = base(lump)
        if lump in sound_files and lump not in bd_sounds:         # under a name of its own: the pack has another DSPISTOL
            info.append(f"{name} sounds/ed_{lump.lower()}"); out[f"sounds/ed_{lump.lower()}"] = short(read(sound_files[lump]))
        elif lump in bd_sounds or lump in doom: info.append(f"{name} {lump}")
names = {l.split()[0 if l[0] != "$" else 1].lower() for l in info}
info += [l for n, l in how if n in names]                         # how loud and how far
if OUR_SOUNDS - names: sys.exit(f"the pack has no sound for {OUR_SOUNDS - names}")
def music(level):
    tune = level[1]; at = next((n for n in files if n.startswith("music/") and base(n) == tune), None)
    if not at: return tune, None
    return tune, subprocess.run(["ffmpeg", "-v", "error", "-i", "pipe:0", "-map", "0:a:0", "-map_metadata", "-1", "-ac", "1", "-ar", "32000", "-c:a", "libvorbis", "-b:a", "56k", "-f", "ogg", "pipe:1"],
                                input=read(at), stdout=subprocess.PIPE, check=True).stdout
have = {base(n) for n in files if n.startswith("music/")}
silent = sorted({t for _, t in LEVELS.values()} - have)
with cf.ThreadPoolExecutor(os.cpu_count()) as pool:
    for tune, d in pool.map(music, {t: (None, t) for _, t in LEVELS.values() if t in have}.values()): out["music/" + tune.lower() + ".ogg"] = d

# ---- words ----------------------------------------------------------------------------------------------------------
lines = {}
for name, quoted in re.findall(r'(?s)(EDAYTXT\d+)\s*=\s*((?:"[^"]*"\s*)+);', text("language")):
    lines[name] = re.sub(r"\s+", " ", "".join(re.findall(r'"([^"]*)"', quoted)).replace("\\n", " ").replace("deployhere", "deploy here")).strip()
for a, b in (("without an unit", "without a unit"), ("have, successI", "have success, I"), ("our on.", "our own."), ("is looking", "is looking"), ("droping", "dropping"),
             ("rethreating", "retreating"), ("a difficulty enough", "a difficult enough"), ("  ", " ")):
    lines = {k: v.replace(a, b) for k, v in lines.items()}
out["decorate"] = decorate.encode("latin1")
out["animdefs"] = "".join(keep_anim).encode("latin1")
out["sndinfo"] = ("\n".join(info) + "\n").encode("latin1")
out["language"] = ("[enu default]\n" + "".join(f'{k} = "{v}";\n' for k, v in lines.items())).encode("latin1")
with zipfile.ZipFile(out_pk3, "w", zipfile.ZIP_STORED) as o:
    for n, d in out.items(): o.writestr(zipfile.ZipInfo(n, (2020, 1, 1, 0, 0, 0)), d)
size = collections.Counter()
for n, d in out.items(): size[n.split("/")[0]] += len(d)
print(f"{len(LEVELS)} levels, {len(need)} of {len(classes)} kinds of things;", ", ".join(f"{k} {v / 1e6:.1f} MB" for k, v in size.most_common(6)))
if lost: print("no picture for:", *lost)
if silent: print("no music for:", *silent)
