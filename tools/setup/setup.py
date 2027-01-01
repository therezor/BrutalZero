#!/usr/bin/env python3
"""The first start on a CardputerZero, when the package holds only what may be passed on: fetch BDLite and the guns of Project
Brutality from their makers, turn them into what the game reads, and do the same with Extermination Day if its zip is here.

Usage: setup.py <the game's folder in your home> <folder with freedoom2.wad and recipe> <folder with the engine>
Ends with 0 when the game can start. Every finished part stays, so a stopped setup goes on where it was."""
import fcntl, glob, hashlib, mmap, os, select, shutil, signal, socket, struct, subprocess, sys, threading, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); sys.path.insert(0, TOOLS)
from PIL import Image, ImageChops
import letters

HOME, SHARE, ENGINE = sys.argv[1:4]
DATA, CACHE = f"{HOME}/data", f"{HOME}/data/work"
W, H = 320, 170
ESC, ENTER, SPACE = 1, 28, 57
GOLD, WHITE, GREY, RED = ((255, 214, 90), (232, 160, 40)), ((255, 255, 255), (196, 196, 196)), ((170, 176, 190), (130, 136, 150)), ((255, 70, 40), (150, 0, 0))

class Stop(Exception): pass
class Trouble(Exception): pass

# ---- the screen, the keys and the shell ---------------------------------------------------------------------------------
class Panel:
    def __init__(self):
        path = os.environ.get("LV_LINUX_FBDEV_DEVICE") or os.environ.get("APPLAUNCH_LINUX_FBDEV_DEVICE") or "/dev/fb_lcd"
        self.fd = os.open(path, os.O_RDWR); self.stride = W * 2
        try:
            fix = bytearray(68); fcntl.ioctl(self.fd, 0x4602, fix); self.stride = struct.unpack_from("I", fix, 48)[0] or self.stride
        except OSError: pass                                  # a plain file, for the tests
        self.map = mmap.mmap(self.fd, self.stride * H); self.back = Image.open(f"{HERE}/back.png").convert("RGB")
        self.font = letters.glyphs(); self.drawn = {}

    def width(self, s, size=1): return sum((self.font[c].width + 1) * size if c in self.font else 4 * size for c in s.upper())

    def text(self, img, s, y, colour=WHITE, size=1, x=None):
        x = (W - self.width(s, size)) // 2 if x is None else x
        for c in s.upper():
            if c not in self.font: x += 4 * size; continue
            key = (c, size, colour)
            if key not in self.drawn: self.drawn[key] = letters.glyph(self.font[c], size, *colour)
            g = self.drawn[key]; img.paste(g, (x - size, y - size), g); x += (self.font[c].width + 1) * size

    def wrap(self, s, wide=292):
        lines = [""]
        for w in s.split():
            if lines[-1] and self.width(lines[-1] + " " + w) > wide: lines.append("")
            lines[-1] += (" " if lines[-1] else "") + w
        return lines

    def page(self, head, paragraphs, keys=(), bar=None, note=""):
        img = self.back.copy(); self.text(img, head, 12, RED, 2); y = 38
        for p in paragraphs:
            s, colour = p if isinstance(p, tuple) else (p, WHITE)
            for line in self.wrap(s): self.text(img, line, y, colour, x=14); y += 10
            y += 5
        if bar is not None:
            img.paste((70, 76, 96), (14, 112, 306, 124)); img.paste((10, 12, 24), (15, 113, 305, 123)); img.paste((232, 160, 40), (16, 114, 16 + int(288 * min(1, bar)), 122))
            self.text(img, f"{int(100 * min(1, bar))}%", 130, WHITE, x=14); self.text(img, note, 130, GREY, x=306 - self.width(note))
        x = 14
        for key, what in keys: self.text(img, key, 154, GOLD, x=x); x += self.width(key) + 6; self.text(img, what, 154, WHITE, x=x); x += self.width(what) + 18
        r, g, b = img.split()
        high = ImageChops.add(r.point(lambda v: v & 0xF8), g.point(lambda v: v >> 5)); low = ImageChops.add(g.point(lambda v: (v << 3) & 0xE0), b.point(lambda v: v >> 3))
        d = Image.merge("LA", (low, high)).tobytes()
        for y in range(H): self.map[y * self.stride:y * self.stride + 2 * W] = d[y * 2 * W:(y + 1) * 2 * W]

class Keys:
    def __init__(self):
        self.fd = None
        for p in (os.environ.get("LV_LINUX_KEYBOARD_DEVICE"), os.environ.get("APPLAUNCH_LINUX_KEYBOARD_DEVICE"),
                  "/dev/input/cardputer-zero-internal", "/dev/input/by-path/platform-3f804000.i2c-event"):
            try: self.fd = os.open(p, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC); break
            except (OSError, TypeError): pass

    def read(self, wait):
        """The keys pressed within this time"""
        if self.fd is None: time.sleep(wait); return []
        if not select.select([self.fd], [], [], wait)[0]: return []
        try: d = os.read(self.fd, 24 * 64)
        except BlockingIOError: return []
        if not d: time.sleep(wait); return []
        return [code for _, _, kind, code, value in struct.iter_unpack("llHHi", d[:len(d) // 24 * 24]) if kind == 1 and value == 1]

def awake(on):
    """Gh0st OS stops an app when its screen goes dark: ask it to stay on. Elsewhere nobody listens."""
    fd = os.environ.get("GH0ST_SHELL_FD", "")
    if not fd.isdigit(): return
    try: s = socket.socket(fileno=os.dup(int(fd))); s.send(f"awake\t{int(on)}".encode(), socket.MSG_NOSIGNAL | socket.MSG_DONTWAIT); s.close()
    except OSError: pass

panel, keys = Panel(), Keys()
def ask(head, paragraphs, yes, no):
    panel.page(head, paragraphs, [("Enter", yes), ("Esc", no)])
    while True:
        for k in keys.read(0.5):
            if k in (ENTER, SPACE): return True
            if k == ESC: return False

# ---- what there is and what is missing ----------------------------------------------------------------------------------
def lines(path):
    try: return dict(l.split() for l in open(path) if l.strip())
    except OSError: return {}
RECIPE = lines(f"{SHARE}/recipe")
SOURCES = {name: (sha, url) for name, sha, url in (l.split() for l in open(f"{TOOLS}/sources"))}
FILES = {"guns": ["guns.pk3"], "bdlite": ["bdlite.pk3"], "levels": ["maps.wad", "story.pk3"], "index": ["pictures.idx"]}

def fresh(part): return lines(f"{DATA}/recipe").get(part) == RECIPE[part] and all(os.path.exists(f"{DATA}/{f}") for f in FILES[part])
def done(part):
    have = lines(f"{DATA}/recipe"); have[part] = RECIPE[part]
    with open(f"{DATA}/recipe.new", "w") as f: f.writelines(f"{k} {v}\n" for k, v in have.items()); f.flush(); os.fsync(f.fileno())
    os.replace(f"{DATA}/recipe.new", f"{DATA}/recipe")

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while d := f.read(1 << 20): h.update(d)
    return h.hexdigest()

def mark(p): s = os.stat(p); return f"{p} {s.st_size} {int(s.st_mtime)}"
def packs():
    home = os.path.expanduser("~"); known = open(f"{DATA}/other_zips").read().split("\n") if os.path.exists(f"{DATA}/other_zips") else []
    return [p for d in (f"{home}/Downloads", home, HOME) for p in sorted(glob.glob(f"{d}/*.[zZ][iI][pP]")) if "eday" in os.path.basename(p).lower() and os.path.isfile(p) and mark(p) not in known]

# ---- the work: each job has a name, the seconds it takes on the device, and something to do -----------------------------------
child = None
def call(*command, **more):
    global child
    env = {**os.environ, "TMPDIR": CACHE, "PYTHONDONTWRITEBYTECODE": "1", "BZIWAD": f"{SHARE}/freedoom2.wad", **more}
    with open(f"{DATA}/setup.log", "ab") as log:
        child = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=log, stderr=log, env=env, start_new_session=True)
        code = child.wait(); child = None
    return code

def fetch(name, seen):
    sha, url = SOURCES[name]; to = f"{CACHE}/{name}"
    if os.path.exists(to) and sha256(to) == sha: return
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "BrutalZero"}), timeout=20) as r, open(to + ".part", "wb") as f:
            size = int(r.headers.get("Content-Length") or 0)
            while d := r.read(1 << 16):
                f.write(d); seen(f.tell() / size if size else 0)
                if stopping: raise Stop
    except OSError as e: raise Trouble(f"github.com does not answer ({getattr(e, 'reason', e)}).") from e
    if sha256(to + ".part") != sha: os.remove(to + ".part"); raise Trouble("BDLite did not arrive whole. Try again.")
    os.replace(to + ".part", to)

def fetch_guns(seen):
    over = threading.Event()
    def watch():                                              # git keeps quiet, but what has arrived can be measured
        while not over.wait(1):
            try: seen(min(0.97, sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(f"{CACHE}/pb/.git/objects") for f in fs) / GUNS_SIZE))
            except OSError: pass
    threading.Thread(target=watch, daemon=True).start()
    try: code = call("bash", f"{TOOLS}/get_guns.sh", f"{CACHE}/pb", GIT_TERMINAL_PROMPT="0")
    finally: over.set()
    if code: raise Trouble("github.com does not answer, or stopped in the middle.")

def make(part):
    def work(seen):
        if call("bash", f"{TOOLS}/make_data.sh", part, CACHE, CACHE + "/out", "BrutalZero"): raise Trouble(f"Could not prepare this part. The reason is at the end of {DATA}/setup.log".replace(os.path.expanduser("~"), "~"))
        for f in os.listdir(CACHE + "/out"): os.replace(f"{CACHE}/out/{f}", f"{DATA}/{f}")
        if part == "levels": os.path.exists(f"{DATA}/brutalzero.png") and os.remove(f"{DATA}/brutalzero.png")
        done(part)
    return work

def index(seen):
    """One start of the game without a screen: it writes down the sizes of all pictures, which spares every later start 2 s, and
    shows that all parts fit together."""
    levels = fresh("levels"); files = [f"{DATA}/maps.wad"] * levels + [f"{DATA}/bdlite.pk3", f"{DATA}/guns.pk3"] + [f"{DATA}/story.pk3"] * levels + [f"{SHARE}/brutalzero.pk3"] + [f"{SHARE}/freedoom.pk3"] * (not levels)
    open(f"{CACHE}/q.cfg", "w").write("wait 2; quit\n")
    code = call("timeout", "150", f"{ENGINE}/lzdoom", "-iwad", f"{SHARE}/freedoom2.wad", "-config", f"{CACHE}/c.ini", "-savedir", CACHE, "-width", "320", "-height", "170", "-noautoload", "-nostartup",
                "-nosound", "+vid_forcesurface", "1", "+vid_renderer", "0", "+fullscreen", "0", "-file", *files, "+map", "MAP12" if levels else "MAP01", "+exec", f"{CACHE}/q.cfg",
                HOME=CACHE, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", ALSOFT_DRIVERS="null", BZMAKEINDEX=f"{DATA}/pictures.new")
    if code or not os.path.exists(f"{DATA}/pictures.new"): raise Trouble(f"The game does not start with these files. The reason is at the end of {DATA}/setup.log".replace(os.path.expanduser("~"), "~"))
    os.replace(f"{DATA}/pictures.new", f"{DATA}/pictures.idx")

GUNS_SIZE = 42e6
stopping = False
def run(jobs, head):
    """Work in the background, the bar and the keys here"""
    global stopping
    stopping = False; total = sum(t for _, t, _ in jobs); state = {"at": 0, "part": 0.0, "since": time.monotonic(), "error": None}; began = time.monotonic()
    def work():
        try:
            for i, (_, _, job) in enumerate(jobs):
                state.update(at=i, part=0.0, since=time.monotonic()); job(lambda p: state.update(part=p))
                if stopping: return
            state["at"] = len(jobs)
        except BaseException as e: state["error"] = e
    t = threading.Thread(target=work, daemon=True); t.start(); awake(True); best = 0
    try:
        while t.is_alive():
            i = min(state["at"], len(jobs) - 1); name, takes, _ = jobs[i]; gone = time.monotonic() - state["since"]
            part = max(state["part"], 1 - 0.5 ** (1.6 * gone / takes) if gone > takes / 2 else 0.85 * gone / takes) if not state["part"] else state["part"]
            best = max(best, (sum(t for _, t, _ in jobs[:i]) + takes * min(part, 0.98)) / total); left = total * (1 - best)
            panel.page(head, [name], [("Esc", "Stop here")], best, f"{max(1, round(left / 60))} min left" if left > 50 else "less than a minute left")
            if ESC in keys.read(0.5):
                stopping = True; panel.page(head, ["Stopping. What is done stays."])
                if child: os.killpg(child.pid, signal.SIGTERM)
                t.join(8); raise Stop
    finally: awake(False)
    if isinstance(state["error"], BaseException): raise state["error"]

def main():
    os.makedirs(CACHE, exist_ok=True); os.makedirs(CACHE + "/out", exist_ok=True)
    first = not (fresh("guns") and fresh("bdlite")); zips = [] if fresh("levels") else packs(); pack = None
    if zips:
        panel.page("One moment", ["Looking at Extermination Day."])
        pack = next((p for p in zips if os.path.getsize(p) > 1e8 and sha256(p) == SOURCES["eday17.zip"][0]), None)
    other = ("This zip of Extermination Day is another version. The game needs EDAY_VANILLA.17.zip.", GOLD)
    if zips and not pack:                                                    # say so once, and don't read them again at every start
        with open(f"{DATA}/other_zips", "a") as f: f.writelines(mark(p) + "\n" for p in zips)
        if not first and not ask("New levels", [other], "Play", "Close"): return 1
    there = ("Extermination Day is here: its levels come along.", GOLD) if pack else \
        other if zips else \
        ("Extermination Day is not here. Get EDAY_VANILLA.17.zip from ModDB into the folder Downloads, now or later. Without it you play Freedoom's levels.", GREY)
    jobs = []; need_bd = not fresh("bdlite")
    if need_bd or pack: jobs.append(("Fetching BDLite", 10, lambda seen: fetch("bdlite.pk3", seen)))
    if not fresh("guns"): jobs += [("Fetching the guns of Project Brutality", 50, fetch_guns), ("Preparing the guns", 110, make("guns"))]
    if need_bd: jobs.append(("Preparing blood, soldiers and demons", 55, make("bdlite")))
    if pack: jobs.append(("Preparing Extermination Day", 285, make("levels")))
    if not jobs and os.path.exists(f"{DATA}/pictures.idx"):
        shutil.rmtree(CACHE, ignore_errors=True); return 0
    jobs.append(("Trying it out", 15, index)); minutes = max(1, round(sum(t for _, t, _ in jobs) / 60))
    if shutil.disk_usage(HOME).free < 9e8: panel.page("No room", ["Setting up the game needs 900 MB of free space on the card."], [("Esc", "Close")]); wait_esc(); return 1
    if first: go = ask("BrutalZero", ["First start. The game fetches BDLite and the guns of Project Brutality from their makers' pages on GitHub and prepares them: "
                                       f"55 MB, about {minutes} minutes, only once.", there], "Start", "Close")
    elif pack: go = ask("New levels", [there, f"Preparing them takes about {minutes} minutes, only once."], "Do it now", "Play without")
    else: go = True
    if not go: return 1 if first else 0
    while True:
        try:
            if pack and not os.path.exists(f"{CACHE}/eday17.zip"): os.symlink(pack, f"{CACHE}/eday17.zip")
            run(jobs, "BrutalZero"); break
        except Stop: return 1 if not (fresh("guns") and fresh("bdlite")) else 0
        except Trouble as e:
            if not ask("It stopped", [str(e), "Is the Wi-Fi on?" if "github" in str(e) else "You can try once more."], "Try again", "Close"): return 1 if first else 0
            jobs = [j for j in jobs if not (j[0] == "Preparing the guns" and fresh("guns")) and not (j[0].startswith("Fetching the guns") and fresh("guns")) and not (j[0].startswith("Preparing blood") and fresh("bdlite")) and not (j[0].startswith("Preparing Ext") and fresh("levels"))]
    shutil.rmtree(CACHE, ignore_errors=True); return 0

def wait_esc():
    while ESC not in keys.read(0.5): pass

def end(*_):
    if child:
        try: os.killpg(child.pid, signal.SIGTERM)
        except OSError: pass
    os._exit(1)
signal.signal(signal.SIGTERM, end)
sys.exit(main())
