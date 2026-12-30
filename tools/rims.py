#!/usr/bin/env python3
"""Rims for the canyons of Extermination Day.

A canyon's outer cliff went up to the sky's own height, some 500 units, with a flat top. In front of it lies a strip without
height that hides what is behind it, so from the road a far cliff stood over the hills like a slab, cut off upright, and the
cut moved as you drove by. Here each corner of such a cliff gets a top of its own, a little over the hills around it.

The engine reads them from the lump BZRIMS (p_setup.cpp): level, the line's two ends, the height of the top at each.
"""
import collections, math, random, struct
ROCK = ("CLIFF02", "ROCK4")                      # the start of the texture's name
NEAR, OVER, LEAST = 520, 56, 150                 # hills this close count; so far over them; and so high over your feet
name = lambda b: b.split(b"\0")[0].decode("latin1").upper()

def rims(level, parts):
    V = [struct.unpack_from("<hh", parts["VERTEXES"], i) for i in range(0, len(parts["VERTEXES"]) - 3, 4)]
    S = [struct.unpack_from("<hh8s8s", parts["SECTORS"], i) for i in range(0, len(parts["SECTORS"]) - 25, 26)]
    side = [(name(parts["SIDEDEFS"][i + 20:i + 28]), struct.unpack_from("<H", parts["SIDEDEFS"], i + 28)[0]) for i in range(0, len(parts["SIDEDEFS"]) - 29, 30)]
    sky = [name(s[3]) == "F_SKY1" and s[1] > s[0] for s in S]
    ground, cliffs = {}, []                      # the highest ground at each corner; the cliffs
    for i in range(0, len(parts["LINEDEFS"]) - 15, 16):
        a, b = struct.unpack_from("<HH", parts["LINEDEFS"], i); r, l = struct.unpack_from("<HH", parts["LINEDEFS"], i + 12)
        for k in (r, l):
            if k != 65535 and sky[side[k][1]]:
                for v in (a, b): ground[v] = max(ground.get(v, -32768), S[side[k][1]][0])
        if l == 65535 and r != 65535 and side[r][0].startswith(ROCK) and sky[side[r][1]] and S[side[r][1]][1] - S[side[r][1]][0] > LEAST:
            cliffs.append((a, b, side[r][1]))
    if not cliffs: return []
    cells = collections.defaultdict(list)
    for v, z in ground.items(): cells[V[v][0] // NEAR, V[v][1] // NEAR].append((V[v], z))
    dice, top, joined = random.Random(level), {}, collections.defaultdict(set)
    for a, b, s in cliffs:
        joined[a].add(b); joined[b].add(a)
        for v in (a, b):
            x, y = V[v]; least = S[s][0] + LEAST
            if v not in top:
                hills = [z for i in (-1, 0, 1) for j in (-1, 0, 1) for (p, q), z in cells[x // NEAR + i, y // NEAR + j] if math.hypot(p - x, q - y) < NEAR]
                top[v] = max(hills) + OVER + dice.randint(-28, 28)
            top[v] = max(top[v], least)
    for _ in range(2): top = {v: (2 * z + sum(top[w] for w in joined[v])) / (2 + len(joined[v])) for v, z in top.items()}      # no steps from corner to corner
    return [f"{level} {V[a][0]} {V[a][1]} {V[b][0]} {V[b][1]} {min(top[a], S[s][1]):.0f} {min(top[b], S[s][1]):.0f}" for a, b, s in cliffs]
