#!/usr/bin/env python3
"""Turn gun_table.py into the game's guns.

make_guns.py files <list of all files in Project Brutality>     print the few it needs, as git sparse-checkout patterns
make_guns.py make <checkout with those files> <out dir>         write sprites/, graphics/, sounds/, GUNS and SNDINFO
"""
import io, os, re, struct, sys, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gun_table import FLYING, GUNS, ONLY
from slim_bdlite import to_wavs

PARTS = ("draw", "down", "idle", "fire", "hold", "reload", "begin", "each", "end")
TOKEN = re.compile(r"\{[^{}]*\}|<[^<>]+>|%\w+|[!~]|[^\s{}<>]+")
FRAMES = re.compile(r"(\w{4})\.([A-Z]+(?:-[A-Z])?)(?:/(\d))?(?:\+(\w{4})\.([A-Z](?:\|[A-Z])*)|&(\w{4}))?(?::(\d+))?")
LAST_ROW = 204                                                # nothing below this ever shows

def tokens(g):
    for part in PARTS: yield from ((part, t) for t in TOKEN.findall(g.get(part, "")))

def needed(paths):
    sprites, sounds = set(FLYING.values()), {"DRYFIRE", "FZR_MISSILEDEATH1", "HREXH"}   # and what the shots need
    for g in GUNS:
        sprites.add(g["spawn"][:4]); sounds.update([g["sound"]] if "sound" in g else [])
        for _, t in tokens(g):
            if t[0] == "<": sounds.add(t[1:-1])
            elif m := FRAMES.fullmatch(t): sprites.update(x for x in (m[1], m[4], m[6]) if x)
            sounds.update(n for n in re.findall(r'"pb/(\w+)"', t))
    pictures, noises = {}, {}
    for p in sorted(paths):
        base, ext = os.path.splitext(p.split("/")[-1])
        if p.startswith("SPRITES/") and ext.lower() == ".png" and base[:4].upper() in sprites: pictures.setdefault(base.upper(), p)
        if p.startswith("SOUNDS/COMBAT/WEAPONS/") or p.startswith("SOUNDS/COMBAT/CASING/") and base.lower() not in noises: noises[base.lower()] = p
    missing = [s for s in sprites if not any(b.startswith(s) for b in pictures)] + [s for s in sounds if s.lower() not in noises]
    if missing: sys.exit(f"not in Project Brutality: {sorted(missing)}")
    return pictures, {s: noises[s] for s in sorted({s.lower() for s in sounds})}

def load(path):
    from PIL import Image, ImageFile
    ImageFile.LOAD_TRUNCATED_IMAGES = True                    # some of the offset chunks have a wrong checksum
    d = open(path, "rb").read(); at = d.find(b"grAb")
    return Image.open(io.BytesIO(d)).convert("RGBA"), struct.unpack(">ii", d[at + 4:at + 12]) if at > 0 else (0, 0)

def save(img, left, top, path):
    f = io.BytesIO(); img.save(f, "PNG"); d = f.getvalue(); body = b"grAb" + struct.pack(">ii", left, top)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "wb").write(d[:33] + struct.pack(">I", 8) + body + struct.pack(">I", zlib.crc32(body)) + d[33:])

class Gun:
    """One gun's pictures, gathered as its animations are read, under names of its own: PZA0A, PZA0B..."""
    def __init__(self, g, letter, root, pictures, out):
        self.g, self.code, self.root, self.pictures, self.out = g, "PZ" + letter, root, pictures, out
        self.seen, self.labels, self.letters = {}, 0, {}
        for b in pictures:
            if len(b) >= 6 and b[5] in "01": self.letters.setdefault(b[:4], {})[b[4]] = pictures[b]

    def frame(self, base, flash=None, faint=False):
        if (base, flash) not in self.seen:
            n = len(self.seen); name = f"{self.code}{n // 26}{chr(65 + n % 26)}"; self.seen[base, flash] = name
            if n >= 260: sys.exit(f"{self.g['id']}: too many frames")
            from PIL import Image
            layers = [load(f"{self.root}/{self.letters[x[:4]][x[4]]}") for x in (base, flash) if x]
            sheet = Image.new("RGBA", (640, 400))             # the screen's top left corner is at 160, 100
            if faint: layers[1][0].putalpha(layers[1][0].getchannel("A").point(lambda a: min(255, 7 * a // 4)))
            for img, (left, top) in layers: sheet.alpha_composite(img.crop((max(0, left - 160), 0, img.width, img.height)), (max(0, 160 - left), max(0, 132 - top)))
            box = sheet.getchannel("A").point(lambda a: 255 * (a >= 128)).crop((0, 0, 640, 100 + LAST_ROW)).getbbox() or (160, 299, 161, 300)
            save(sheet.crop(box), 160 - box[0], 132 - box[1], f"{self.out}/sprites/{name}0.png")
        return self.seen[base, flash]

    def play(self, line, shot=(), action=""):
        """An animation as lines of DECORATE"""
        out, back = [], []
        def show(name, tics, bright):
            head, tail = name[:4], f" {tics}{' Bright' if bright else ''}{action}"
            if out and out[-1][0] == (head, tail): out[-1][1] += name[4]
            else: out.append([(head, tail), name[4]])
            if back: out.append(back.pop())
        for t in TOKEN.findall(line):
            if t[0] == "<": out.append(f'TNT1 A 0 A_PlaySound("pb/{t[1:-1].lower()}", CHAN_AUTO)')
            elif t[0] == "{": out.append(t[1:-1])
            elif t[0] == "%": out.append(f'TNT1 A 0 A_SpawnItemEx("{t[1:]}", 17, 2, 35, 0, random(3, 6), 4)')
            elif t == "~": out.append("TNT1 A 0 A_ReFire")
            elif t == "!":
                out += shot; kick = self.g["kick"]
                if kick: out.append(f"TNT1 A 0 A_SetPitch(pitch - {kick})"); back = [f"TNT1 A 0 A_SetPitch(pitch + {kick / 2})"] * 2
            else:
                m = FRAMES.fullmatch(t)
                if not m: sys.exit(f"{self.g['id']}: cannot read {t!r}")
                base, span, step, flash, which, same, tics = m.groups(); have = sorted(self.letters.get(base, ())); tics = tics or 1
                if "-" in span:
                    a, b = span[0], span[2]; run = [x for x in have if min(a, b) <= x <= max(a, b)][::1 if a <= b else -1][::int(step or 1)]
                else: run = list(span)
                for x in run:
                    if x not in have: sys.exit(f"{self.g['id']}: no picture {base}{x}")
                    kinds = [flash + k for k in which.split("|")] if flash else [same + x] if same and x in self.letters.get(same, ()) else [None]
                    if len(kinds) == 1: show(self.frame(base + x, kinds[0], bool(same)), tics, bool(kinds[0])); continue
                    self.labels += 1; at = f"Flash{self.labels}"  # one of several muzzle flashes, by chance
                    out.append("TNT1 A 0 A_Jump(256, " + ", ".join(f'"{at}{k}"' for k in range(len(kinds))) + ")")
                    for k, kind in enumerate(kinds):
                        out += [f"{at}{k}:", f"{self.frame(base + x, kind)[:4]} {self.frame(base + x, kind)[4]} {tics} Bright", f"Goto {at}Done"]
                    out.append(f"{at}Done:")
                    if back: out.append(back.pop())
        return [f"{o[0][0]} {o[1]}{o[0][1]}" if isinstance(o, list) else o for o in out]

    def write(self):
        from PIL import Image
        g = self.g; name, mag, ammo, uses = "BZ_" + g["id"], g.get("mag"), g.get("ammo"), g.get("uses", 1)
        img, _ = load(f"{self.root}/{self.letters[g['spawn'][:4]][g['spawn'][5]]}"); img = img.crop(img.getchannel("A").getbbox())
        save(img, img.width // 2, img.height, f"{self.out}/sprites/{self.code}PA0.png")
        img.thumbnail((26, 26), Image.LANCZOS); f = f"{self.out}/graphics/{self.code}I.png"; os.makedirs(os.path.dirname(f), exist_ok=True); img.save(f)
        size = round(min(1, 44 * g.get("big", 1) / max(1, load(f"{self.out}/sprites/{self.code}PA0.png")[0].width)), 2)
        loaded = name + "Loaded" if mag else ammo; empty = "Reload" if mag else "Empty"
        check = [f'TNT1 A 0 A_JumpIfInventory("{loaded}", 1, 1)', f"Goto {empty}"] if ammo else []
        shot = check + ([f'TNT1 A 0 A_PlaySound("pb/{g["sound"].lower()}", CHAN_WEAPON)'] if "sound" in g else []) + ["TNT1 A 0 A_AlertMonsters"]
        if ammo: shot.append(f'TNT1 A 0 A_TakeInventory("{loaded}", {uses})')
        for a in g.get("shot", ()): n, _, rest = a.rpartition(": ") if re.match(r"A+: ", a) else ("A", "", a); shot.append(f"TNT1 {n} 0 {rest}")
        quiet = [f"TNT1 A 0 A_StopSound({g['loops']})"] if "loops" in g else []
        down = self.play(g["down"]) if "down" in g else [l for l in self.play(" ".join(t for t in TOKEN.findall(g["draw"]) if t[0] != "<")) if l[0] != "<"]
        if "down" not in g: down = [f"{l.split()[0]} {l.split()[1][::-1]} 1" for l in reversed(down)]
        flags = "WRF_ALLOWRELOAD | WRF_ALLOWZOOM" if mag else "WRF_ALLOWZOOM"
        states = {"Spawn": [f"{self.code}P A -1", "Stop"], "Ready": self.play(g["draw"]),
                  "ReadyLoop": self.play(g["idle"], action=f" A_WeaponReady({flags})") + ["Goto ReadyLoop"],
                  "Deselect": quiet + down + ["TNT1 AAAAAAAAAAAAAAAAAA 0 A_Lower", "TNT1 A 1", "Wait"]}
        then = [f'TNT1 A 0 A_JumpIfInventory("{ammo}", 1, "Reload")'] if g.get("again") else []
        if "hold" in g: states["Fire"] = check + ["TNT1 A 0 A_AlertMonsters"] + self.play(g["fire"]); states["Hold"] = self.play(g["hold"], shot) + ["Goto ReadyLoop"]
        else: states["Fire"] = self.play(g["fire"], shot) + then + ["Goto ReadyLoop"]
        dry = self.play(g["idle"].split(":")[0].split("-")[0].split()[-1])[-1].split()
        dry = [f'{dry[0]} {dry[1][0]} 8 A_PlaySound("pb/dryfire", CHAN_AUTO)', "Goto ReadyLoop"]
        more = [f'TNT1 A 0 A_GiveInventory("{loaded}", 1)', f'TNT1 A 0 A_TakeInventory("{ammo}", 1)']
        if mag:
            states["Reload"] = quiet + ["TNT1 A 0 A_ClearReFire", f'TNT1 A 0 A_JumpIfInventory("{loaded}", 0, "ReadyLoop")', f'TNT1 A 0 A_JumpIfInventory("{ammo}", 1, "ReloadAnimate")'] + dry
            if "each" in g:                                   # one shell at a time, and a shot can cut it short
                states["ReloadAnimate"] = self.play(g["begin"])
                states["ReloadOne"] = [f'TNT1 A 0 A_JumpIfInventory("{loaded}", 0, "ReloadDone")', f'TNT1 A 0 A_JumpIfInventory("{ammo}", 1, 1)', "Goto ReloadDone"] + self.play(g["each"]) + more + ["TNT1 A 0 A_ReFire(\"ReloadDone\")", "Goto ReloadOne"]
                states["ReloadDone"] = self.play(g["end"]) + ["Goto ReadyLoop"]
            else:
                states["ReloadAnimate"] = self.play(g["reload"])
                states["ReloadAmmo"] = ["TNT1 AAAA 0", f'TNT1 A 0 A_JumpIfInventory("{loaded}", 0, "ReadyLoop")', f'TNT1 A 0 A_JumpIfInventory("{ammo}", 1, 1)', "Goto ReadyLoop"] + more + ["Goto ReloadAmmo"]
        elif ammo: states["Empty"] = quiet + dry
        props = [f"Weapon.SlotNumber {g['key']}", f"Weapon.SlotPriority {g['rank']}", f"Weapon.SelectionOrder {g['order']}", f"Scale {size}",
                 'Inventory.PickupSound "pb/{}"'.format(re.search(r"<(\w+)>", g["draw"])[1].lower()), f'Inventory.PickupMessage "You got the {g["name"]}! ({g["key"]})"',
                 f'Obituary "%o was killed by %k\'s {g["name"]}."', f'Tag "{g["name"]}"']
        if mag: props += [f'Weapon.AmmoType1 "{loaded}"', f'Weapon.AmmoType2 "{ammo}"', f"Weapon.AmmoGive1 {mag}", f"Weapon.AmmoGive2 {g.get('gives', 0)}"]
        elif ammo: props += [f'Weapon.AmmoType1 "{ammo}"', f"Weapon.AmmoGive1 {g['gives']}"]
        if "extra" in g: props.append(g["extra"])
        text = f"// ---- {g['name']} ----\n"
        if mag: text += f'actor {loaded} : Ammo\n{{\n\tInventory.Amount 0\n\tInventory.MaxAmount {mag}\n\tAmmo.BackpackAmount 0\n\tAmmo.BackpackMaxAmount {mag}\n\tInventory.Icon "{self.code}I"\n}}\n'
        text += f"actor {name} : BdLiteWeapon{' replaces ' + g['instead'] if 'instead' in g else ''}\n{{\n" + "".join(f"\t{p}\n" for p in props) + "\tStates\n\t{\n"
        for label, lines in states.items(): text += f"\t{label}:\n" + "".join(f"\t{l}\n" if l.endswith(":") else f"\t\t{l}\n" for l in lines)
        return text + "\t}\n}\n\n"

def sounds(root, noises, out):
    """No noise needs more than two seconds, and the CardputerZero has to read them all"""
    os.makedirs(out, exist_ok=True); names = list(noises)
    cut = lambda i: () if "loop" in names[i] or names[i] in ("csawful", "csawredy") else ("-t", "2", "-af", "afade=t=out:st=1.6:d=0.4")
    for n, d in zip(names, to_wavs([open(f"{root}/{noises[n]}", "rb").read() for n in names], cut)):
        if not d: sys.exit(f"cannot read the sound {n}")
        open(f"{out}/{n}.wav", "wb").write(d)

def make(root, out):
    paths = [os.path.relpath(os.path.join(d, f), root) for d, _, fs in os.walk(root) if ".git" not in d.split(os.sep) for f in fs]
    pictures, noises = needed(paths); text = "// Made by tools/make_guns.py from tools/gun_table.py. Change those, not this.\n\n"
    for i, g in enumerate(GUNS):                              # what lies further down a key's list comes up first
        g["rank"], g["order"] = round((i + 1) / 100, 2), {1: 9500, 5: 9000, 7: 8000}.get(g["key"], 5000) - 10 * i
        gun = Gun(g, chr(65 + i), root, pictures, out); text += gun.write(); print(f"{g['id']}: {len(gun.seen)} frames")
    open(f"{out}/GUNS", "w").write(text)
    from PIL import Image
    for name, src in FLYING.items():
        for b, p in pictures.items():
            if b[:4] != src or b[4] not in ONLY.get(src, b[4]): continue
            img, (left, top) = load(f"{root}/{p}")
            if src in ("PBAL", "DB20", "FRPJ"):               # drawn as light: on black, and no larger than it shows
                black = Image.new("RGBA", img.size, (0, 0, 0, 255)); black.alpha_composite(img); img = black
                k = 48 / img.width; img = img.resize((48, max(1, round(img.height * k))), Image.LANCZOS); left, top = 24, img.height // 2
            save(img, left, top, f"{out}/sprites/{name}{b[4:]}.png")
    sounds(root, noises, f"{out}/sounds/pb")
    open(f"{out}/SNDINFO", "w").write("".join(f'pb/{n} "sounds/pb/{n}.wav"\n$limit pb/{n} 0\n' for n in noises))

if sys.argv[1] == "files": print("\n".join("/" + re.sub(r"([\[\]*?\\])", r"\\\1", p) for kind in needed([l.rstrip("\n") for l in open(sys.argv[2])]) for p in kind.values()))
else: make(*sys.argv[2:4])
