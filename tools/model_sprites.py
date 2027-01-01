#!/usr/bin/env python3
"""Pictures of Extermination Day's 3D cars, lamp posts and signs from 16 sides: LZDoom's software renderer draws sprites only."""
import io, math, multiprocessing, os, struct, zlib
from PIL import Image

# model, skin, scale, height above the floor, animation frame -> our sprite and its frame
RENDER = [("models/cars/car1.md3", "models/cars/car1.png", 1.1, 0, 0, "ZCARA"), ("models/cars/car.md2", "models/cars/car2.png", 1.1, -2, 0, "ZCARB"),
          *[("models/cars/lightpost.md3", "models/cars/lightpost.png", 1.3, 0, i, "ZPOS" + "ABCDEF"[i]) for i in range(6)],
          ("models/stopsign.md3", "models/stopsign1.png", 30.3, 0, 0, "ZSTPA"), ("models/rubble1.md3", "models/rubble1.png", 2, 0, 0, "ZRBLA"),
          ("models/decoration/bed2.md3", "models/decoration/bed1.png", 1.5, 0, 0, "ZBEDA")]
# the frames under which the pack's DECORATE names them
RENAME = {"ELEC": ("ZCAR", {"B": "A", "C": "B"}), "PSTE": ("ZPOS", dict(zip("BFGHIJ", "ABCDEF"))), "RUBL": ("ZSTP", {"F": "A"}), "SPDE": ("ZBED", {"N": "A"})}
RUBBLE = ("RUBL", "D", "ZRBL", "A")
SIDES = [c for i in range(8) for c in ("12345678"[i], "9ABCDEFG"[i])]        # clockwise, 22.5 degrees each
TILT = math.radians(6)                                                       # you look down on a car a little

def md3(data, want):
    surfaces, at = struct.unpack_from("<i", data, 84)[0], struct.unpack_from("<i", data, 100)[0]; tris = []
    for _ in range(surfaces):
        frames, _, verts, count, o_tri, _, o_st, o_xyz, size = struct.unpack_from("<9i", data, at + 72); f = min(want, frames - 1)
        pos = [struct.unpack_from("<3h", data, at + o_xyz + 8 * (f * verts + i)) for i in range(verts)]
        st = [struct.unpack_from("<2f", data, at + o_st + 8 * i) for i in range(verts)]
        for i in range(count):
            tris.append([tuple(v / 64 for v in pos[k]) + st[k] for k in struct.unpack_from("<3i", data, at + o_tri + 12 * i)])
        at += size
    return tris

def png(img, left, top):
    buf = io.BytesIO(); img.save(buf, "PNG"); d = buf.getvalue(); body = b"grAb" + struct.pack(">ii", left, top)
    return d[:33] + struct.pack(">I", 8) + body + struct.pack(">I", zlib.crc32(body)) + d[33:]

def row(ax, ay, bx, by, cx, cy, area, Y):
    """Where a row of dots enters and leaves a triangle, a dot more on both sides: the exact test follows."""
    lo, hi = min(ax, bx, cx), max(ax, bx, cx)
    b, g = (-ax * (cy - ay) - (Y - ay) * (cx - ax)) / area, ((bx - ax) * (Y - ay) + (by - ay) * ax) / area         # at X = 0
    for zero, slope in ((b, (cy - ay) / area), (g, (ay - by) / area), (1 - b - g, (by - cy) / area)):
        if slope > 1e-9: lo = max(lo, -zero / slope - 1.5)
        elif slope < -1e-9: hi = min(hi, -zero / slope + 1.5)
    return lo, hi

def draw(tris, skin, scale, lift, turn):
    """The model as someone sees it who looks along the angle `turn`, the model itself facing angle 0."""
    c, s = math.cos(turn), math.sin(turn); w, h = skin.size; px = skin.load(); pts = []
    for t in tris:
        out = []
        for x, y, z, u, v in t:
            x, y, z = x * scale, y * scale, z * scale + lift; depth = x * c + y * s
            out.append((x * s - y * c, -(z * math.cos(TILT) + depth * math.sin(TILT)), depth * math.cos(TILT) - z * math.sin(TILT), u, v))
        pts.append(out)
    x0 = math.floor(min(p[0] for t in pts for p in t)); x1 = math.ceil(max(p[0] for t in pts for p in t)) + 1
    y0 = math.floor(min(p[1] for t in pts for p in t)); y1 = math.ceil(max(p[1] for t in pts for p in t)) + 1
    N = 2; W, H = (x1 - x0) * N, (y1 - y0) * N; near = [1e9] * (W * H); col = bytearray(4 * W * H)
    for t, src in zip(pts, tris):
        (ax, ay, az, au, av), (bx, by, bz, bu, bv), (cx, cy, cz, cu, cv) = [((p[0] - x0) * N, (p[1] - y0) * N) + p[2:] for p in t]
        area = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        if abs(area) < 1e-6: continue
        e, f = [[src[k][i] - src[0][i] for i in range(3)] for k in (1, 2)]
        n = (e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0]); size = math.sqrt(sum(v * v for v in n)) or 1
        light = 0.74 + 0.26 * abs(n[2]) / size                                # flat tops are brighter than sides
        for y in range(max(0, math.floor(min(ay, by, cy))), min(H, math.ceil(max(ay, by, cy)) + 1)):
            lo, hi = row(ax, ay, bx, by, cx, cy, area, y + .5)
            for x in range(max(0, math.floor(lo)), min(W, math.ceil(hi) + 1)):
                X, Y = x + .5, y + .5
                b = ((X - ax) * (cy - ay) - (Y - ay) * (cx - ax)) / area; g = ((bx - ax) * (Y - ay) - (by - ay) * (X - ax)) / area; a = 1 - b - g
                if a < 0 or b < 0 or g < 0: continue
                d = a * az + b * bz + g * cz; i = y * W + x
                if d >= near[i]: continue
                r = px[int((a * au + b * bu + g * cu) * w) % w, int((a * av + b * bv + g * cv) * h) % h]
                if r[3] < 128: continue
                near[i] = d; col[4 * i:4 * i + 4] = bytes([int(r[0] * light), int(r[1] * light), int(r[2] * light), 255])
    big = Image.frombytes("RGBA", (W, H), bytes(col)); small = Image.new("RGBA", (x1 - x0, y1 - y0)); q, o = big.load(), small.load()
    for y in range(small.height):
        for x in range(small.width):
            four = [q[2 * x + i, 2 * y + j] for i in (0, 1) for j in (0, 1)]; four = [p for p in four if p[3]]
            if len(four) > 1: o[x, y] = tuple(sum(p[k] for p in four) // len(four) for k in range(3)) + (255,)
    return png(small, -x0, -y0)

def one(job):
    (tris, img, scale, lift, turn) = job; return draw(tris, img, scale, lift, turn)

def sprites(read, files):
    """The CardputerZero needs a second for each, so all its cores take part"""
    jobs, names = [], []
    for model, skin, scale, lift, frame, name in RENDER:
        tris = md3(read(model), frame); img = Image.open(io.BytesIO(read(skin))).convert("RGBA")
        for i, side in enumerate(SIDES): names.append(name + side); jobs.append((tris, img, scale, lift, math.radians(180 + 22.5 * i)))
    with multiprocessing.get_context("fork").Pool(min(4, os.cpu_count())) as pool: yield from zip(names, pool.imap(one, jobs, 2))
