#!/usr/bin/env python3
"""Decode a base-game TI4 map string and answer adjacency and distance questions.

  ti4_map.py "19 28 44 ..."                       list the whole map
  ti4_map.py "19 28 44 ..." --near 26             neighbors of a tile
  ti4_map.py "19 28 44 ..." --from Hacan --to 34  move needed between two systems
  add --homes "Hacan,Sol,..."                     name homes, clockwise from the top

Places: a tile number, Mecatol, a planet name, Home1..HomeN, or a name from --homes.
String order: ring 1, 2, 3, each from the top tile going clockwise. 0 = home system.
"""
import argparse
import re
import sys
from collections import deque

# tile: (planets as (name, resources, influence, trait, tech specialty), wormhole, feature)
TILES = {
    18: ([("Mecatol Rex", 1, 6, None, None)], None, None),
    19: ([("Wellon", 1, 2, "industrial", "yellow")], None, None),
    20: ([("Vefut II", 2, 2, "hazardous", None)], None, None),
    21: ([("Thibah", 1, 1, "industrial", "blue")], None, None),
    22: ([("Tar'Mann", 1, 1, "industrial", "green")], None, None),
    23: ([("Saudor", 2, 2, "industrial", None)], None, None),
    24: ([("Mehar Xull", 1, 3, "hazardous", "red")], None, None),
    25: ([("Quann", 2, 1, "cultural", None)], "beta", None),
    26: ([("Lodor", 3, 1, "cultural", None)], "alpha", None),
    27: ([("New Albion", 1, 1, "industrial", "green"), ("Starpoint", 3, 1, "hazardous", None)], None, None),
    28: ([("Tequ'ran", 2, 0, "hazardous", None), ("Torkan", 0, 3, "cultural", None)], None, None),
    29: ([("Qucen'n", 1, 2, "industrial", None), ("Rarron", 0, 3, "cultural", None)], None, None),
    30: ([("Mellon", 0, 2, "cultural", None), ("Zohbat", 3, 1, "hazardous", None)], None, None),
    31: ([("Lazar", 1, 0, "industrial", "yellow"), ("Sakulag", 2, 1, "hazardous", None)], None, None),
    32: ([("Dal Bootha", 0, 2, "cultural", None), ("Xxehan", 1, 1, "cultural", None)], None, None),
    33: ([("Corneeq", 1, 2, "cultural", None), ("Resculon", 2, 0, "cultural", None)], None, None),
    34: ([("Centauri", 1, 3, "cultural", None), ("Gral", 1, 1, "industrial", "blue")], None, None),
    35: ([("Bereg", 3, 1, "hazardous", None), ("Lirta IV", 2, 3, "hazardous", None)], None, None),
    36: ([("Arnor", 2, 1, "industrial", None), ("Lor", 1, 2, "industrial", None)], None, None),
    37: ([("Arinam", 1, 2, "industrial", None), ("Meer", 0, 4, "hazardous", "red")], None, None),
    38: ([("Abyz", 3, 0, "hazardous", None), ("Fria", 2, 0, "hazardous", None)], None, None),
    39: ([], "alpha", None),
    40: ([], "beta", None),
    41: ([], None, "gravity rift"),
    42: ([], None, "nebula"),
    43: ([], None, "supernova"),
    44: ([], None, "asteroid field"),
    45: ([], None, "asteroid field"),
    46: ([], None, None), 47: ([], None, None), 48: ([], None, None),
    49: ([], None, None), 50: ([], None, None),
}
BLOCKED = {"supernova", "asteroid field"}
# Flat-top hexes, clockwise from north, as axial (q, r)
DIRS = [(0, -1), (1, -1), (1, 0), (0, 1), (-1, 1), (-1, 0)]


def fail(msg):
    sys.exit("ERROR: " + msg)


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def positions():
    """Yield (ring, index, (q, r)) in string order."""
    for ring in (1, 2, 3):
        q, r = 0, -ring
        i = 0
        for side in (2, 3, 4, 5, 0, 1):
            for _ in range(ring):
                i += 1
                yield ring, i, (q, r)
                q, r = q + DIRS[side][0], r + DIRS[side][1]


def decode(text, homes):
    tokens = re.sub(r"[{},]", " ", text).split()
    if not tokens or not all(t.lstrip("-").isdigit() for t in tokens):
        fail("expected only tile numbers. Hyperlane entries such as 83A are not supported.")
    nums = [int(t) for t in tokens]
    if len(nums) == 37 and nums[0] == 18:
        nums = nums[1:]
    if len(nums) != 36:
        fail(f"expected 36 tiles (3 rings, Mecatol Rex left out), got {len(nums)}.")
    bad = [n for n in nums if n != 0 and (n not in TILES or n == 18)]
    if bad:
        fail(f"not base-game map tiles: {bad}. Expansion tiles are not supported.")
    dupes = sorted({n for n in nums if n and nums.count(n) > 1})
    if dupes:
        fail(f"tiles appear more than once: {dupes}. Recheck the string.")
    count = nums.count(0)
    if homes and len(homes) != count:
        fail(f"{len(homes)} home names given but the map has {count} home systems.")
    board = {(0, 0): dict(id="18", tile=18, where="center")}
    h = 0
    for (ring, i, pos), n in zip(positions(), nums):
        where = f"ring {ring}, position {i}"
        if n == 0:
            h += 1
            board[pos] = dict(id=f"Home{h}", tile=0, where=where,
                              alias=homes[h - 1] if homes else None)
        else:
            board[pos] = dict(id=str(n), tile=n, where=where)
    return board


def describe(c):
    if c["tile"] == 0:
        return f"{c['id']}" + (f" ({c['alias']})" if c.get("alias") else "") + ": home system"
    planets, worm, feat = TILES[c["tile"]]
    parts = [f"{n} {res}/{inf}" + (f" {tr}" if tr else "") + (f", {sp} specialty" if sp else "")
             for n, res, inf, tr, sp in planets]
    if worm:
        parts.append(f"{worm} wormhole")
    if feat:
        parts.append(feat.upper())
    return f"{c['id']}: " + ("; ".join(parts) or "empty space")


def find(board, name):
    k = norm(name)
    for pos, c in board.items():
        names = [c["id"], c.get("alias") or ""]
        if c["tile"]:
            names += [p[0] for p in TILES[c["tile"]][0]]
        if c["tile"] == 18:
            names.append("Mecatol")
        if k and k in [norm(n) for n in names if n]:
            return pos
    fail(f"'{name}' is not on this map.")


def neighbors(board, pos):
    """Return {pos: 'touching' or 'alpha wormhole' or 'beta wormhole'}."""
    out = {}
    for d in DIRS:
        p = (pos[0] + d[0], pos[1] + d[1])
        if p in board:
            out[p] = "touching"
    t = board[pos]["tile"]
    worm = TILES[t][1] if t else None
    if worm:
        for p, c in board.items():
            if p != pos and c["tile"] and TILES[c["tile"]][1] == worm:
                out.setdefault(p, f"{worm} wormhole")
    return out


def feature(board, pos):
    t = board[pos]["tile"]
    return TILES[t][2] if t else None


def route(board, a, b, avoid=()):
    """Shortest legal path. A nebula can only be the start or the destination."""
    if feature(board, b) in BLOCKED:
        return None
    prev, todo = {a: None}, deque([a])
    while todo:
        cur = todo.popleft()
        if cur == b:
            path = []
            while cur is not None:
                path.append(cur)
                cur = prev[cur]
            return path[::-1]
        for p in neighbors(board, cur):
            f = feature(board, p)
            if p in prev or p in avoid or f in BLOCKED or (f == "nebula" and p != b):
                continue
            prev[p] = cur
            todo.append(p)
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("map")
    ap.add_argument("--homes", default="")
    ap.add_argument("--near")
    ap.add_argument("--from", dest="src")
    ap.add_argument("--to", dest="dst")
    a = ap.parse_args()
    board = decode(a.map, [h.strip() for h in a.homes.split(",") if h.strip()])

    if a.near:
        pos = find(board, a.near)
        print(describe(board[pos]))
        for p, how in neighbors(board, pos).items():
            print(f"  {how}: {describe(board[p])}")
        return
    if a.src or a.dst:
        if not (a.src and a.dst):
            fail("use --from and --to together.")
        s, t = find(board, a.src), find(board, a.dst)
        if s == t:
            fail("those are the same system.")

        def label(p):
            return board[p].get("alias") or board[p]["id"]

        if feature(board, t) in BLOCKED:
            print(f"No: ships cannot move into a {feature(board, t)}.")
            return
        rifts = [p for p in board if feature(board, p) == "gravity rift"]
        direct = route(board, s, t, avoid=[r for r in rifts if r not in (s, t)])
        if direct:
            if s in rifts:
                print(f"Distance: {len(direct) - 1}. Starting in the gravity rift gives +1 move, "
                      "and each ship rolls as it leaves.")
            else:
                print(f"Move needed: {len(direct) - 1}")
            print("  Route: " + " > ".join(label(p) for p in direct))
        else:
            print("No legal route that avoids the gravity rift.")
        for r in rifts:
            if r in (s, t):
                continue
            one, two = route(board, s, r), route(board, r, t)
            if one and two:
                steps = len(one) + len(two) - 2
                if not direct or steps - 1 < len(direct) - 1:
                    print(f"Through the gravity rift: move {steps - 1}, and each ship rolls for the rift.")
                    print("  Route: " + " > ".join(label(p) for p in one + two[1:]))
        if feature(board, s) == "nebula":
            print("Note: ships starting in a nebula have move 1 before bonuses.")
        print("Not checked: other players' ships, command tokens, and abilities.")
        return

    print(f"{sum(c['tile'] == 0 for c in board.values())} home systems. Values are resources/influence.")
    print("Positions run clockwise from the top tile of each ring.")
    for c in board.values():
        print(f"  {c['where']}: {describe(c)}")


if __name__ == "__main__":
    main()
