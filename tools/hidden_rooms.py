"""Extermination Day keeps soldiers in rooms outside the level, from where they teleport in once they hear you: often
behind you. Here a few of each room stand at the place where they would have arrived, from the start, and the rest go."""
import math, struct

PEOPLE = {3004, 9, 65, 84, 3001, 3002, 58, 3003, 69, 3005, 3006, 16, 7, 64, 66, 67, 68, 71}
SPOTS = {14, 9001, 9044}                                         # a teleport destination, map spots
STAY, CROWD, APART, WIDE, STEP, TALL = 6, 16, 80, 28, 24, 60      # people per place and per room; map units

def settle(parts):
    """parts: the lumps of one level by name. Returns its new THINGS, and what was done."""
    V = [struct.unpack_from("<hh", parts["VERTEXES"], i) for i in range(0, len(parts["VERTEXES"]) - 3, 4)]
    S = [struct.unpack_from("<h", parts["SIDEDEFS"], i + 28)[0] for i in range(0, len(parts["SIDEDEFS"]) - 29, 30)]
    F = [struct.unpack_from("<hh", parts["SECTORS"], i) for i in range(0, len(parts["SECTORS"]) - 25, 26)]
    T = [list(struct.unpack_from("<HhhhHHHB5B", parts["THINGS"], i)) for i in range(0, len(parts["THINGS"]) - 19, 20)]
    L, doors = [], {}
    for i in range(0, len(parts["LINEDEFS"]) - 15, 16):
        a, b, flags, special, tid, *_, front, back = struct.unpack_from("<HHHB5BHH", parts["LINEDEFS"], i)
        if front >= len(S): continue
        one, two = S[front], S[back] if back < len(S) else None
        wall = two is None or flags & 1 or abs(F[one][0] - F[two][0]) > STEP or min(F[one][1], F[two][1]) - max(F[one][0], F[two][0]) < TALL
        L.append((*V[a], *V[b], one, two, wall))
        if special == 70 and tid and ((flags >> 10) & 7 == 2 or flags & 0x2000): doors.setdefault(tid, set()).update({one, two} - {None})

    def sector(x, y):                                            # from the nearest line to the east
        best = (1e9, None)
        for x1, y1, x2, y2, one, two, _ in L:
            if (y1 > y) == (y2 > y): continue
            at = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < at < best[0]: best = (at, one if y2 < y1 else two)        # a line's front is on its right
        return best[1]
    def gap(px, py, x1, y1, x2, y2):
        dx, dy = x2 - x1, y2 - y1; t = max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / ((dx * dx + dy * dy) or 1)))
        return math.hypot(px - x1 - t * dx, py - y1 - t * dy)
    def clear(ax, ay, bx, by):                                   # can somebody walk straight from a to b, and stand there?
        side = lambda x1, y1, x2, y2, x, y: (x2 - x1) * (y - y1) - (y2 - y1) * (x - x1) > 0
        for x1, y1, x2, y2, _, _, wall in L:
            if not wall: continue
            if gap(bx, by, x1, y1, x2, y2) < WIDE: return False
            if side(ax, ay, bx, by, x1, y1) != side(ax, ay, bx, by, x2, y2) and side(x1, y1, x2, y2, ax, ay) != side(x1, y1, x2, y2, bx, by): return False
        return True

    near = {}
    for *_, one, two, wall in L:                                 # through shut doors too: a script opens them
        if two is not None and abs(F[one][0] - F[two][0]) <= STEP: near.setdefault(one, set()).add(two); near.setdefault(two, set()).add(one)
    def room(some):                                              # all that one floor leads to
        seen, todo = set(some), list(some)
        while todo: more = near.get(todo.pop(), set()) - seen; seen |= more; todo += more
        return seen

    gone, moved, rooms, homes = set(), 0, {}, {}
    start = next((sector(t[1], t[2]) for t in T if t[5] == 1), None)
    home = {i: sector(t[1], t[2]) for i, t in enumerate(T) if t[5] in PEOPLE}
    for tid, some in doors.items(): rooms.setdefault(frozenset(room(some)), []).append(tid)
    for all_of_it, tids in rooms.items():                        # one room can have several ways out: share its people
        if start in all_of_it: continue
        inside = [i for i, at in home.items() if at in all_of_it]
        inside.sort(key=lambda i: -bin(T[i][6] & 7).count("1"))  # first those who are there on every skill
        for k, tid in enumerate(tids): homes[tid] = inside[k::len(tids)], min(STAY, CROWD // len(tids))
    begin = next(((t[1], t[2]) for t in T if t[5] == 1), (0, 0))
    for tid, (who, most) in homes.items():
        spot = next((t for t in T if t[0] == tid and t[5] in SPOTS), None)
        if not spot or not who: continue
        gone |= set(who); taken = []
        if math.dist(begin, spot[1:3]) < 900: continue            # not in your face as you start
        for ring in range(1, 7):
            for k in range(6 * ring):
                x, y = (round(spot[j] + ring * 72 * f(k * math.pi / 3 / ring)) for j, f in ((1, math.cos), (2, math.sin)))
                if len(taken) < min(most, len(who)) and all(math.hypot(x - a, y - b) >= APART for a, b in taken) and clear(spot[1], spot[2], x, y): taken.append((x, y))
        for i, (x, y) in zip(who, taken): T[i][1:3] = x, y; T[i][4] = (spot[4] + 60 * (i % 5) - 120) % 360; gone.discard(i); moved += 1
    return b"".join(struct.pack("<HhhhHHHB5B", *t) for i, t in enumerate(T) if i not in gone), (moved, len(gone))
