"""What you see from the hatch of your tank: its hull, the roof, the long gun, the machine gun beside you.

Extermination Day has only a gun barrel for this, which looks like a rocket launcher in your hands. The tank's own 3D
model is drawn here from the commander's place, one picture for each moment of a shot, dot for dot at the board's 320x170.
"""
import io, math, multiprocessing, random, struct
from PIL import Image
from model_sprites import png, row

W, H, TOP, N = 320, 178, 44, 3                    # the picture; its first row; drawn so many times larger
CAM, PITCH, FOCAL, HORIZON = (-26, 2, 46), 0.15, 150, 90
AERIALS, BARREL, LONG = (4, 11), (2, 3), 2.2      # parts of the turret
# frame: how far the gun is thrown back, the fire at the gun, the fire at the machine gun
FRAMES = {"A": (0, 0, 0), "B": (9, 30, 0), "C": (15, 19, 0), "D": (7, 0, 0), "F": (0, 0, 10)}
# The engine shows a weapon's picture 0.7083 x 0.85 as large: this takes it back
TEXTURES = "".join(f'Sprite TNKV{f}0, {W}, {H - TOP} {{ XScale 0.70833 YScale 0.85 Offset 47, {27 - TOP} Patch TNKVP{f}, 0, 0 }}\n' for f in FRAMES)

def surfaces(data):
    count, at = struct.unpack_from("<i", data, 84)[0], struct.unpack_from("<i", data, 100)[0]
    for _ in range(count):
        _, _, verts, tris, o_tri, _, o_st, o_xyz, size = struct.unpack_from("<9i", data, at + 72)
        p = [tuple(v / 64 for v in struct.unpack_from("<3h", data, at + o_xyz + 8 * i)) + struct.unpack_from("<2f", data, at + o_st + 8 * i) for i in range(verts)]
        yield [[p[k] for k in struct.unpack_from("<3i", data, at + o_tri + 12 * i)] for i in range(tris)]; at += size

def see(x, y, z):
    """depth, and how far to the left and up"""
    x, y, z = x - CAM[0], y - CAM[1], z - CAM[2]
    return x * math.cos(PITCH) - z * math.sin(PITCH), y, z * math.cos(PITCH) + x * math.sin(PITCH)
def spot(x, y, z): d, l, u = see(x, y, z); return W / 2 - l / d * FOCAL, HORIZON - u / d * FOCAL

def render(parts):
    w2, h2 = W * N, H * N; near = [0.] * (w2 * h2); col = bytearray(4 * w2 * h2)
    for tris, skin in parts:
        w, h = skin.size; px = skin.load()
        for t in tris:
            e, f = [[t[k][i] - t[0][i] for i in range(3)] for k in (1, 2)]
            n = (e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0]); size = math.sqrt(sum(v * v for v in n)) or 1
            light = 0.55 + 0.55 * abs(n[2]) / size + 0.18 * abs(n[1]) / size
            P = [see(*p[:3]) + p[3:] for p in t]; cut = []; least = 4             # cut off what is behind you
            for a, b in zip(P, P[1:] + P[:1]):
                if a[0] >= least: cut.append(a)
                if (a[0] >= least) != (b[0] >= least): k = (least - a[0]) / (b[0] - a[0]); cut.append(tuple(p + (q - p) * k for p, q in zip(a, b)))
            for m in range(1, len(cut) - 1):
                (ax, ay, az, au, av), (bx, by, bz, bu, bv), (cx, cy, cz, cu, cv) = [((W / 2 - p[1] / p[0] * FOCAL) * N, (HORIZON - p[2] / p[0] * FOCAL) * N, 1 / p[0], p[3] / p[0], p[4] / p[0]) for p in (cut[0], cut[m], cut[m + 1])]
                area = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
                if abs(area) < 1e-6: continue
                for y in range(max(0, math.floor(min(ay, by, cy))), min(h2, math.ceil(max(ay, by, cy)) + 1)):
                    lo, hi = row(ax, ay, bx, by, cx, cy, area, y + .5)
                    for x in range(max(0, math.floor(lo)), min(w2, math.ceil(hi) + 1)):
                        X, Y = x + .5, y + .5
                        b = ((X - ax) * (cy - ay) - (Y - ay) * (cx - ax)) / area; g = ((bx - ax) * (Y - ay) - (by - ay) * (X - ax)) / area; a = 1 - b - g
                        if a < 0 or b < 0 or g < 0: continue
                        z = a * az + b * bz + g * cz; i = y * w2 + x
                        if z <= near[i]: continue
                        r = px[int((a * au + b * bu + g * cu) / z * w) % w, int((a * av + b * bv + g * cv) / z * h) % h]
                        if r[3] < 128: continue
                        near[i] = z; col[4 * i:4 * i + 4] = bytes([min(255, int(r[k] * light)) for k in range(3)] + [255])
    big = Image.frombytes("RGBA", (w2, h2), bytes(col)); solid = big.getchannel("A").resize((W, H), Image.BOX).point(lambda v: 255 if v >= 128 else 0)
    small = big.convert("RGBa").resize((W, H), Image.BOX).convert("RGBA"); small.putalpha(solid)
    return small, [max(near[(j * N + b) * w2 + i * N + a] for a in range(N) for b in range(N)) for j in range(H) for i in range(W)]

FIRE = ((0.34, (255, 255, 235)), (0.52, (255, 244, 150)), (0.7, (255, 196, 64)), (0.86, (244, 124, 24)), (1, (170, 56, 12)))
def fire(img, near, at, size, seed):
    """A muzzle flash: white in the middle, ragged and dark red at its edge, three long tongues. What is nearer to you than
    the muzzle, like the barrel, stays in front of it."""
    x, y = spot(*at); depth = 1 / see(*at)[0]
    dice = random.Random(seed); px = img.load(); waves = [(k, dice.uniform(0, 6.28), dice.uniform(0.04, 0.11)) for k in (3, 5, 7, 11, 17)]
    tongues = [(math.radians(d), dice.uniform(0.5, 0.9)) for d in (90, 2, 178, 42, 138)]
    for j in range(max(0, int(y - 2 * size)), min(H, int(y + 2 * size))):
        for i in range(max(0, int(x - 2 * size)), min(W, int(x + 2 * size))):
            if near[j * W + i] > depth: continue
            dx, dy = i + .5 - x, y - j - .5; a = math.atan2(dy, dx); far = 0.8 + sum(s * math.sin(k * a + p) for k, p, s in waves)
            for t, l in tongues: far += l * max(0, 1 - abs(math.remainder(a - t, math.tau)) / 0.22) ** 2
            r = math.hypot(dx, dy) / size / far + dice.uniform(-0.05, 0.05)
            for edge, c in FIRE:
                if r < edge: px[i, j] = c + (255,); break

def pictures(read):
    img = lambda n: Image.open(io.BytesIO(read("models/vehicles/" + n))).convert("RGBA")
    turret, hull = list(surfaces(read("models/vehicles/tankturret1.md3"))), list(surfaces(read("models/vehicles/tankbase.md3")))
    steel, paint = img("turret1.png"), img("tankchasis.png")
    hull = [([[(x * 1.7, y * 1.3, z - 16, u, v) for x, y, z, u, v in t] for t in s], paint) for s in hull]        # a longer one, further down
    backs = sorted({back for back, _, _ in FRAMES.values()})
    long = lambda s, back: [[(27 + (p[0] - 27) * LONG - back,) + p[1:] for p in t] for t in s]
    scenes = [[(long(s, back) if i in BARREL else s, steel) for i, s in enumerate(turret) if i not in AERIALS] + hull for back in backs]
    with multiprocessing.get_context("fork").Pool(min(4, len(backs))) as pool: done = dict(zip(backs, pool.map(render, scenes)))
    for name, (back, shot, guns) in FRAMES.items():
        view, near = done[back][0].copy(), done[back][1]
        if shot: fire(view, near, (27 + 37.2 * LONG - back, 1.1, 14), shot, name)
        if guns:
            for k, y in enumerate((-9.1, -14)): fire(view, near, (31, y, 25.6), guns - 2 * k, name + str(k))
        yield "tnkvp" + name.lower(), png(view.crop((0, TOP, W, H)), 0, 0)
