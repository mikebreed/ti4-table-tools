#!/usr/bin/env python3
"""Decode a TI4 map string and answer adjacency and distance questions.

  ti4_map.py "19 28 44 ..."                        list the whole map
  ti4_map.py "19 28 44 ..." --near 26              what a system is adjacent to
  ti4_map.py "19 28 44 ..." --from Hacan --to 34   move value needed

Places: a tile number, a planet, Mecatol, Nexus, Home1..HomeN, or a --homes name.
Options that change the board:
  --homes "Hacan,Sol"     names, clockwise from the top (a home at the very top is first)
  --players N             needed only when the string fits several layouts
  --homes-at 23,27        positions of the homes, counting string entries from 1
  --nexus inactive|active wormhole nexus is in play (Prophecy of Kings)
  --worm 34=alpha,47=gamma   wormhole tokens on the board
  --te                    Thunder's Edge: gravity rift bonus once per ship
  --creuss                moving as the Ghosts of Creuss (alpha and beta connect)
  --ignore asteroid,supernova,nebula   anomalies this player's ships may pass through

String order: each ring from its top tile, clockwise, inner ring first.
Map data and layouts checked against https://github.com/KeeganW/ti4 and AsyncTI4.
"""
import argparse
import math
import re
import sys
from collections import deque

# tile: (planets as (name, resources, influence, trait, specialties), wormholes, anomalies)
TILES = {
    1: ([('Jord', 4, 2, '', '')], (), ()),
    2: ([('Moll Primus', 4, 1, '', '')], (), ()),
    3: ([('Darien', 4, 4, '', '')], (), ()),
    4: ([('Muaat', 4, 1, '', '')], (), ()),
    5: ([('Nestphar', 3, 2, '', '')], (), ()),
    6: ([('[0.0.0]', 5, 0, '', '')], (), ()),
    7: ([('Winnu', 3, 4, '', '')], (), ()),
    8: ([('Mordai II', 4, 0, '', '')], (), ()),
    9: ([('Maaluuk', 0, 2, '', ''), ('Druaa', 3, 1, '', '')], (), ()),
    10: ([('Arc Prime', 4, 0, '', ''), ('Wren Terra', 2, 1, '', '')], (), ()),
    11: ([('Lisis II', 1, 0, '', ''), ('Ragh', 2, 1, '', '')], (), ()),
    12: ([('Nar', 2, 3, '', ''), ('Jol', 1, 2, '', '')], (), ()),
    13: ([("Tren'lak", 1, 0, '', ''), ('Quinarra', 3, 1, '', '')], (), ()),
    14: ([('Archon Ren', 2, 3, '', ''), ('Archon Tau', 1, 1, '', '')], (), ()),
    15: ([('Retillion', 2, 3, '', ''), ('Shalloq', 1, 2, '', '')], (), ()),
    16: ([('Arretze', 2, 0, '', ''), ('Hercant', 1, 1, '', ''), ('Kamdorn', 0, 1, '', '')], (), ()),
    17: ([], ('delta',), ()),
    18: ([('Mecatol Rex', 1, 6, '', '')], (), ()),
    19: ([('Wellon', 1, 2, 'industrial', 'yellow')], (), ()),
    20: ([('Vefut II', 2, 2, 'hazardous', '')], (), ()),
    21: ([('Thibah', 1, 1, 'industrial', 'blue')], (), ()),
    22: ([("Tar'Mann", 1, 1, 'industrial', 'green')], (), ()),
    23: ([('Saudor', 2, 2, 'industrial', '')], (), ()),
    24: ([('Mehar Xull', 1, 3, 'hazardous', 'red')], (), ()),
    25: ([('Quann', 2, 1, 'cultural', '')], ('beta',), ()),
    26: ([('Lodor', 3, 1, 'cultural', '')], ('alpha',), ()),
    27: ([('New Albion', 1, 1, 'industrial', 'green'), ('Starpoint', 3, 1, 'hazardous', '')], (), ()),
    28: ([("Tequ'ran", 2, 0, 'hazardous', ''), ('Torkan', 0, 3, 'cultural', '')], (), ()),
    29: ([("Qucen'n", 1, 2, 'industrial', ''), ('Rarron', 0, 3, 'cultural', '')], (), ()),
    30: ([('Mellon', 0, 2, 'cultural', ''), ('Zohbat', 3, 1, 'hazardous', '')], (), ()),
    31: ([('Lazar', 1, 0, 'industrial', 'yellow'), ('Sakulag', 2, 1, 'hazardous', '')], (), ()),
    32: ([('Dal Bootha', 0, 2, 'cultural', ''), ('Xxehan', 1, 1, 'cultural', '')], (), ()),
    33: ([('Corneeq', 1, 2, 'cultural', ''), ('Resculon', 2, 0, 'cultural', '')], (), ()),
    34: ([('Centauri', 1, 3, 'cultural', ''), ('Gral', 1, 1, 'industrial', 'blue')], (), ()),
    35: ([('Bereg', 3, 1, 'hazardous', ''), ('Lirta IV', 2, 3, 'hazardous', '')], (), ()),
    36: ([('Arnor', 2, 1, 'industrial', ''), ('Lor', 1, 2, 'industrial', '')], (), ()),
    37: ([('Arinam', 1, 2, 'industrial', ''), ('Meer', 0, 4, 'hazardous', 'red')], (), ()),
    38: ([('Abyz', 3, 0, 'hazardous', ''), ('Fria', 2, 0, 'hazardous', '')], (), ()),
    39: ([], ('alpha',), ()),
    40: ([], ('beta',), ()),
    41: ([], (), ('gravity rift',)),
    42: ([], (), ('nebula',)),
    43: ([], (), ('supernova',)),
    44: ([], (), ('asteroid field',)),
    45: ([], (), ('asteroid field',)),
    46: ([], (), ()),
    47: ([], (), ()),
    48: ([], (), ()),
    49: ([], (), ()),
    50: ([], (), ()),
    52: ([('Ixth', 3, 5, '', '')], (), ()),
    53: ([('Arcturus', 4, 4, '', '')], (), ()),
    54: ([('Acheron', 4, 0, '', '')], (), ()),
    55: ([('Elysium', 4, 1, '', '')], (), ()),
    56: ([('The Dark', 3, 4, '', '')], (), ('nebula',)),
    57: ([('Naazir', 2, 1, '', ''), ('Rokha', 1, 2, '', '')], (), ()),
    58: ([('Valk', 2, 0, '', ''), ('Avar', 1, 1, '', ''), ('Ylir', 0, 2, '', '')], (), ()),
    59: ([('Archon Vail', 1, 3, 'hazardous', 'blue')], (), ()),
    60: ([('Perimeter', 2, 1, 'industrial', '')], (), ()),
    61: ([('Ang', 2, 0, 'industrial', 'red')], (), ()),
    62: ([('Sem-Lore', 3, 2, 'cultural', 'yellow')], (), ()),
    63: ([('Vorhal', 0, 2, 'cultural', 'green')], (), ()),
    64: ([('Atlas', 3, 1, 'hazardous', '')], ('beta',), ()),
    65: ([('Primor', 2, 1, 'cultural', 'legendary')], (), ()),
    66: ([("Hope's End", 3, 0, 'hazardous', 'legendary')], (), ()),
    67: ([('Cormund', 2, 0, 'hazardous', '')], (), ('gravity rift',)),
    68: ([('Everra', 3, 1, 'cultural', '')], (), ('nebula',)),
    69: ([('Accoen', 2, 3, 'industrial', ''), ('Jeol Ir', 2, 3, 'industrial', '')], (), ()),
    70: ([('Kraag', 2, 1, 'hazardous', ''), ('Siig', 0, 2, 'hazardous', '')], (), ()),
    71: ([("Ba'Kal", 3, 2, 'industrial', ''), ('Alio Prima', 1, 1, 'cultural', '')], (), ()),
    72: ([('Lisis', 2, 2, 'industrial', ''), ('Velnor', 2, 1, 'industrial', 'red')], (), ()),
    73: ([('Cealdri', 0, 2, 'cultural', 'yellow'), ('Xanhact', 0, 1, 'hazardous', '')], (), ()),
    74: ([('Vega Major', 2, 1, 'cultural', ''), ('Vega Minor', 1, 2, 'cultural', 'blue')], (), ()),
    75: ([('Loki', 1, 2, 'cultural', ''), ('Abaddon', 1, 0, 'cultural', ''), ('Ashtroth', 2, 0, 'hazardous', '')], (), ()),
    76: ([('Rigel I', 0, 1, 'hazardous', ''), ('Rigel II', 1, 2, 'industrial', ''), ('Rigel III', 1, 1, 'industrial', 'green')], (), ()),
    77: ([], (), ()),
    78: ([], (), ()),
    79: ([], ('alpha',), ('asteroid field',)),
    80: ([], (), ('supernova',)),
    92: ([('Ordinian', 0, 0, '', 'legendary'), ('Revelation', 1, 2, '', 'space-station')], (), ('nebula',)),
    93: ([('Mez Lo Orz Fei Zsha', 2, 1, '', ''), ('Rep Lo Orz Qet', 1, 3, '', '')], (), ()),
    94: ([], ('epsilon',), ()),
    95: ([('Ikatena', 4, 4, '', '')], (), ()),
    96: ([('Cronos', 2, 1, '', ''), ('Tallin', 1, 2, '', '')], (), ()),
    97: ([('Faunus', 1, 3, 'industrial', 'green,legendary')], (), ()),
    98: ([('Garbozia', 2, 1, 'hazardous', 'legendary')], (), ()),
    99: ([('Emelpar', 0, 2, 'cultural', 'legendary')], (), ()),
    100: ([('Tempesta', 1, 1, 'hazardous', 'blue,legendary')], (), ()),
    101: ([('Olergodt', 2, 1, 'cultural/hazardous', 'yellow,red')], (), ()),
    102: ([('Andeara', 1, 1, 'industrial', 'blue')], ('alpha',), ()),
    103: ([('Vira-Pics III', 2, 3, 'cultural/hazardous', '')], (), ()),
    104: ([('Lesab', 2, 1, 'hazardous/industrial', '')], (), ()),
    105: ([('New Terra', 1, 1, 'industrial', 'green'), ('Tinnes', 2, 1, 'hazardous/industrial', 'green')], (), ()),
    106: ([('Cresius', 0, 1, 'hazardous', ''), ('Lazul Rex', 2, 2, 'industrial/cultural', '')], (), ()),
    107: ([('Tiamat', 1, 2, 'cultural', 'yellow,yellow'), ('Hercalor', 1, 0, 'industrial', '')], (), ()),
    108: ([('Kostboth', 0, 1, 'cultural', ''), ('Capha', 3, 0, 'hazardous', '')], (), ()),
    109: ([('Bellatrix', 1, 2, 'cultural', ''), ('Tsion Station', 1, 1, '', 'space-station')], (), ()),
    110: ([('Horizon', 1, 2, 'cultural', ''), ("El'Nath", 2, 0, 'hazardous', ''), ('Luthien VI', 3, 1, 'hazardous', '')], (), ()),
    111: ([('Tarana', 1, 2, 'industrial/cultural', ''), ('Oluz Station', 1, 1, '', 'space-station')], (), ()),
    112: ([('Mecatol Rex', 1, 6, '', 'legendary')], (), ()),
    113: ([], ('beta',), ('gravity rift',)),
    114: ([], (), ('entropic scar',)),
    115: ([('Industrex', 2, 0, 'industrial', 'red,legendary')], (), ('asteroid field',)),
    116: ([('Lemox', 0, 3, 'industrial', '')], (), ('entropic scar',)),
    117: ([('The Watchtower', 1, 1, '', 'space-station')], (), ('gravity rift', 'asteroid field')),
}
HOME_TILES = {1: 'Sol', 2: 'Mentak', 3: 'Yin', 4: 'Muaat', 5: 'Arborec', 6: 'L1Z1X', 7: 'Winnu', 8: 'Nekro', 9: 'Naalu', 10: 'Letnev', 11: 'Saar', 12: 'Jol-Nar', 13: "Sardakk N'orr", 14: 'Xxcha', 15: 'Yssaril', 16: 'Hacan', 17: 'Ghosts of Creuss', 52: 'Mahact', 53: 'Nomad', 54: "Vuil'raith Cabal", 55: 'Titans of Ul', 56: 'Empyrean', 57: 'Naaz-Rokha', 58: 'Argent Flight', 92: 'Last Bastion', 93: 'Ral Nel Consortium', 94: 'Crimson Rebellion', 95: 'Deepwrought Scholarate', 96: 'Firmament / Obsidian'}
HYPERLANES = {
    '83A': [(1, 4)],
    '83B': [(0, 3), (0, 2), (3, 5)],
    '84A': [(2, 5)],
    '84B': [(0, 3), (0, 4), (1, 3)],
    '85A': [(1, 5)],
    '85B': [(0, 3), (0, 2), (3, 5)],
    '86A': [(1, 5)],
    '86B': [(0, 3), (0, 4), (1, 3)],
    '87A': [(0, 2), (2, 4), (2, 5)],
    '87B': [(0, 2), (0, 3)],
    '88A': [(0, 4), (1, 4), (2, 4)],
    '88B': [(0, 3), (0, 2), (3, 5)],
    '89A': [(0, 2), (0, 4), (2, 4)],
    '89B': [(0, 3), (0, 4)],
    '90A': [(1, 5), (2, 4)],
    '90B': [(0, 3), (0, 4)],
    '91A': [(0, 3), (0, 4), (1, 3)],
    '91B': [(0, 2), (0, 3)],
}
# (players, layout, home positions, empty positions, hyperlane positions)
LAYOUTS = [
    (2, 'normal', [22, 31], [11, 17, 19, 20, 24, 25, 26, 27, 28, 29], []),
    (2, 'trade wars', [25, 31], [7, 9, 13, 17, 19, 20, 21, 22, 23, 27, 28, 29], []),
    (3, 'normal', [22, 28, 34], [19, 20, 24, 25, 26, 30, 31, 32], []),
    (3, 'compact', [10, 14, 18], [], []),
    (3, 'manta', [25, 28, 31], [7, 8, 9, 17, 18, 19, 20, 21, 22, 23], []),
    (3, 'rex', [7, 11, 15], [21, 23, 27, 29, 33, 35], [1, 3, 5, 20, 24, 26, 30, 32, 36]),
    (3, 'warp', [19, 25, 31], [], [2, 4, 6, 8, 10, 12, 14, 16, 18, 21, 22, 23, 27, 28, 29, 33, 34, 35]),
    (3, 'large warp', [37, 45, 53], [], [2, 4, 6, 8, 10, 12, 14, 16, 18, 21, 22, 23, 27, 28, 29, 33, 34, 35, 39, 40, 42, 43, 47, 48, 50, 51, 55, 56, 58, 59]),
    (4, 'normal', [23, 27, 32, 36], [], []),
    (4, 'horizontal', [22, 25, 31, 34], [19, 20, 27, 28, 29], []),
    (4, 'vertical', [21, 26, 30, 35], [19, 22, 23, 24, 25, 28, 31, 32, 33, 34], []),
    (4, 'gaps', [21, 26, 30, 35], [1, 4, 19, 22, 23, 24, 25, 28, 31, 32, 33, 34], []),
    (4, 'warp', [21, 26, 30, 35], [19, 22, 23, 24, 25, 28, 31, 32, 33, 34], [1, 4]),
    (4, 'double warp', [22, 25, 31, 34], [1, 4, 19, 20, 27, 28, 29], [8, 12, 14, 18]),
    (4, 'mini warp', [23, 27, 32, 36], [], [8, 14, 25, 34]),
    (4, 'corner warp', [22, 25, 31, 34], [], [1, 4, 8, 12, 14, 18, 19, 20, 27, 28, 29, 36]),
    (4, 'large warp', [41, 45, 53, 57], [], [1, 4, 8, 12, 14, 18, 19, 20, 27, 28, 29, 36, 38, 39, 47, 48, 50, 51, 59, 60]),
    (5, 'normal', [21, 25, 28, 31, 35], [], []),
    (5, 'warp', [19, 22, 25, 31, 34], [], [4, 12, 14, 27, 28, 29]),
    (5, 'diamond', [21, 24, 28, 32, 35], [22, 25, 26, 30, 31, 34], []),
    (5, 'flat', [22, 25, 28, 31, 34], [19, 20, 21, 35, 36, 37, 38, 39, 40, 41, 45, 46, 47, 48, 49, 50, 51, 52, 53], []),
    (5, 'notch', [20, 24, 28, 32, 36], [7, 19], []),
    (5, 'approaching', [21, 24, 28, 32, 35], [22, 25, 26, 30, 31, 34], []),
    (5, 'large warp', [37, 41, 45, 53, 57], [], [4, 12, 14, 27, 28, 29, 47, 48, 50, 51]),
    (6, 'normal', [19, 22, 25, 28, 31, 34], [], []),
    (6, 'spiral', [20, 23, 26, 29, 32, 35], [], []),
    (6, 'large', [37, 41, 45, 49, 53, 57], [], []),
    (6, 'extraLarge', [61, 66, 71, 76, 81, 86], [], []),
    (7, 'normal', [37, 40, 43, 46, 52, 55, 58], [], [13, 27, 29, 48, 49, 50]),
    (7, 'warp', [22, 25, 37, 49, 52, 55, 58], [39, 40, 41, 42, 43, 44, 45, 46, 47, 53, 54, 57], [1, 4, 5, 20, 27, 33]),
    (8, 'normal', [37, 40, 43, 46, 49, 52, 55, 58], [], []),
    (8, 'warp', [37, 40, 43, 46, 49, 52, 55, 58], [41, 42, 45, 53, 54, 57], [1, 2, 4, 5, 24, 33]),
]
# Flat-top hexes, clockwise from north, as axial (q, r)
DIRS = [(0, -1), (1, -1), (1, 0), (0, 1), (-1, 1), (-1, 0)]
STOP = {"asteroid": "asteroid field", "supernova": "supernova", "nebula": "nebula"}
CREUSS, REBELLION = 17, 94


def fail(msg):
    sys.exit("ERROR: " + msg)


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def positions():
    """Yield (ring, place in ring, (q, r)) in string order."""
    ring = 0
    while True:
        ring += 1
        q, r, i = 0, -ring, 0
        for side in (2, 3, 4, 5, 0, 1):
            for _ in range(ring):
                i += 1
                yield ring, i, (q, r)
                q, r = q + DIRS[side][0], r + DIRS[side][1]


def angle(pos):
    x, y = 1.5 * pos[0], math.sqrt(3) * (pos[1] + pos[0] / 2)
    return round(math.degrees(math.atan2(x, -y)) % 360, 6)


def pick_homes(entries, players, homes_at):
    """Decide which entries are homes. A 0 can be a home or an empty gap."""
    zero = {i for i, e in enumerate(entries, 1) if e == 0}
    known = {i for i, e in enumerate(entries, 1) if e in HOME_TILES}
    if homes_at:
        bad = [i for i in homes_at if i not in zero | known]
        if bad:
            fail(f"--homes-at positions {bad} are not 0 or a home tile.")
        return set(homes_at) | known, None
    hyper = {i for i, e in enumerate(entries, 1) if isinstance(e, tuple)}
    fits = {}
    for n, name, homes, gaps, lanes in LAYOUTS:
        if (players in (None, n) and set(homes) <= zero | known and known <= set(homes)
                and zero <= set(homes) | set(gaps) and hyper == set(lanes)):
            fits.setdefault(tuple(homes), f"{n} players, {name} layout")
    if len(fits) == 1:
        homes, label = next(iter(fits.items()))
        return set(homes), label
    if not fits and len(zero | known) == (players or len(zero | known)) <= 8:
        return zero | known, "no standard layout matched; every 0 was read as a home"
    if fits:
        options = "; ".join(f"{v}: --homes-at {','.join(map(str, k))}" for k, v in fits.items())
        fail("a 0 can be a home or an empty space, and several layouts fit. Use --players, "
             "or one of: " + options)
    fail(f"cannot tell homes from empty spaces. The string has 0 at {sorted(zero)}. "
         "Use --homes-at with the home positions.")


class Board:
    def __init__(self, text, args):
        entries = []
        for tok in re.sub(r"[{},]", " ", text).split():
            m = re.fullmatch(r"((?:8[3-9]|9[01])[ABab])-?([0-5]?)", tok)
            if m:
                entries.append((m.group(1).upper(), int(m.group(2) or 0)))
            elif re.fullmatch(r"-?\d+", tok):
                entries.append(max(int(tok), 0))
            else:
                fail(f"'{tok}' is not an official tile. Fan-made tiles are not supported.")
        if entries and entries[0] in (18, 112):
            entries = entries[1:]
        if len(entries) < 18:
            fail(f"only {len(entries)} tiles found; the string looks cut off.")
        unknown = sorted({e for e in entries if isinstance(e, int) and e and e not in TILES})
        if unknown:
            fail(f"unknown tile numbers: {unknown}.")
        if 18 in entries or 112 in entries:
            fail("Mecatol Rex is not in the center. That layout is not supported.")
        ints = [e for e in entries if isinstance(e, int) and e]
        dupes = sorted({e for e in ints if ints.count(e) > 1})
        if dupes:
            fail(f"tiles appear more than once: {dupes}. Recheck the string.")

        home_idx, self.layout = pick_homes(entries, args.players, args.homes_at)
        self.cells = {(0, 0): dict(id="18", tile=18, where="center", home=False)}
        self.lanes = {}
        homes = []
        for idx, (e, (ring, i, pos)) in enumerate(zip(entries, positions()), 1):
            if isinstance(e, tuple):
                self.lanes[pos] = e
            elif idx in home_idx:
                homes.append(pos)
                self.cells[pos] = dict(id="", tile=e, where=f"ring {ring}, position {i}", home=True)
            elif e:
                self.cells[pos] = dict(id=str(e), tile=e, where=f"ring {ring}, position {i}", home=False)
        homes.sort(key=angle)
        names = [h.strip() for h in args.homes.split(",") if h.strip()]
        if names and len(names) != len(homes):
            fail(f"{len(names)} names in --homes, but the map has {len(homes)} homes.")
        for n, pos in enumerate(homes, 1):
            c = self.cells[pos]
            c["id"] = f"Home{n}"
            c["alias"] = names[n - 1] if names else HOME_TILES.get(c["tile"])
            a = norm(c["alias"] or "")
            gate = None
            if c["tile"] == CREUSS or "creuss" in a or a in ("ghosts", "ghost"):
                gate = ("delta", "Creuss 4/2")
            elif c["tile"] == REBELLION or "rebellion" in a or "crimson" in a:
                gate = ("epsilon", "Ahk Creuxx 4/2")
            if gate:
                c["gate"] = gate[0]
                self.cells[("home", n)] = dict(id=f"Home{n}-planet", tile=0, home=False, extra=gate[0],
                                               where="off the map", text=f"{gate[1]}, {gate[0]} wormhole")
        if args.nexus:
            worms = ("gamma",) if args.nexus == "inactive" else ("alpha", "beta", "gamma")
            self.cells["nexus"] = dict(id="Nexus", tile=0, home=False, where="off the map", worms=worms,
                                       text=f"Mallice, {args.nexus} side, {'+'.join(worms)} wormhole")
        self.tokens = {}
        for item in filter(None, args.worm.split(",")):
            place, _, kind = item.partition("=")
            kind = kind.strip().lower()
            if kind not in ("alpha", "beta", "gamma", "delta", "epsilon"):
                fail(f"--worm needs place=alpha, beta, gamma, delta or epsilon, not '{item}'.")
            self.tokens.setdefault(self.find(place), set()).add(kind)
        self.creuss = args.creuss
        self.te = args.te
        self.ignore = set()
        for k in filter(None, args.ignore.split(",")):
            if k.strip() not in STOP:
                fail(f"--ignore accepts {', '.join(STOP)}.")
            self.ignore.add(STOP[k.strip()])

    def worms(self, pos):
        c = self.cells[pos]
        out = set(c.get("worms", ())) | self.tokens.get(pos, set())
        if c.get("extra"):
            out.add(c["extra"])
        if c.get("gate"):
            out.add(c["gate"])
        elif c["tile"]:
            out |= set(TILES[c["tile"]][1])
        return out

    def anomalies(self, pos):
        t = self.cells[pos]["tile"]
        return set(TILES[t][2]) if t else set()

    def follow(self, lane, came_from, seen):
        """Systems reached through a hyperlane tile from a neighboring space."""
        if lane in seen:
            return []
        seen.add(lane)
        tile, turn = self.lanes[lane]
        side = DIRS.index((came_from[0] - lane[0], came_from[1] - lane[1]))
        out = []
        for a, b in HYPERLANES[tile]:
            a, b = (a + turn) % 6, (b + turn) % 6
            if side not in (a, b):
                continue
            d = DIRS[b if side == a else a]
            nxt = (lane[0] + d[0], lane[1] + d[1])
            if nxt in self.lanes:
                out += self.follow(nxt, lane, seen)
            elif nxt in self.cells:
                out.append(nxt)
        return out

    def near(self, pos):
        out = {}
        if isinstance(pos[0], int):
            for d in DIRS:
                p = (pos[0] + d[0], pos[1] + d[1])
                if p in self.cells:
                    out[p] = "touching"
                elif p in self.lanes:
                    for q in self.follow(p, pos, set()):
                        if q != pos:
                            out.setdefault(q, "hyperlane")
        mine = self.worms(pos)
        for p in self.cells:
            if p == pos:
                continue
            theirs = self.worms(p)
            shared = mine & theirs
            if shared:
                out.setdefault(p, f"{sorted(shared)[0]} wormhole")
            elif self.creuss and mine & {"alpha", "beta"} and theirs & {"alpha", "beta"}:
                out.setdefault(p, "alpha-beta, Creuss only")
        return out

    def find(self, name):
        k = norm(name)
        for pos, c in self.cells.items():
            names = [c["id"], c.get("alias") or ""]
            if c["tile"]:
                names += [str(c["tile"])] + [p[0] for p in TILES[c["tile"]][0]]
            if c["tile"] == 18:
                names += ["Mecatol", "112"]
            if k and k in [norm(n) for n in names if n]:
                return pos
        fail(f"'{name}' is not on this map.")

    def label(self, pos):
        return self.cells[pos].get("alias") or self.cells[pos]["id"]

    def describe(self, pos):
        c = self.cells[pos]
        parts = []
        if c["home"]:
            parts.append("home system")
        if c.get("text"):
            parts.append(c["text"])
        if c.get("gate"):
            parts.append(f"gate tile, {c['gate']} wormhole; the home planet is off the map")
        elif c["tile"]:
            planets, worms, anoms = TILES[c["tile"]]
            for name, res, inf, trait, spec in planets:
                bits = [s for s in spec.split(",") if s]
                text = f"{name} {res}/{inf}" + (f" {trait}" if trait else "")
                techs = [b for b in bits if b not in ("legendary", "space-station")]
                if techs:
                    text += f", {'+'.join(techs)} specialty"
                if "legendary" in bits:
                    text += ", LEGENDARY"
                if "space-station" in bits:
                    text += ", space station (not a planet)"
                parts.append(text)
            parts += [f"{w} wormhole" for w in worms] + [a.upper() for a in anoms]
        parts += [f"{w} wormhole token" for w in sorted(self.tokens.get(pos, ()))]
        head = c["id"] + (f" ({c['alias']})" if c.get("alias") else "")
        return f"{head}: " + ("; ".join(parts) or "empty space")

    def route(self, a, b, use_rifts):
        """Lowest move value needed, and the path. Leaving a gravity rift gives +1 move."""
        walls = {"asteroid field", "supernova"} - self.ignore
        start = (a, False)
        best, prev, todo = {start: 0}, {start: None}, deque([start])
        while todo:
            state = todo.popleft()
            pos, used = state
            rift = "gravity rift" in self.anomalies(pos)
            for p in self.near(pos):
                an = self.anomalies(p)
                if an & walls or ("nebula" in an - self.ignore and p != b):
                    continue
                if not use_rifts and "gravity rift" in an and p != b:
                    continue
                bonus = rift and (use_rifts or pos == a) and not (self.te and used)
                nxt = (p, used or bonus)
                cost = best[state] + (0 if bonus else 1)
                if cost < best.get(nxt, 10 ** 6):
                    best[nxt], prev[nxt] = cost, state
                    (todo.appendleft if bonus else todo.append)(nxt)
        ends = [s for s in ((b, False), (b, True)) if s in best]
        if not ends:
            return None
        end = min(ends, key=best.get)
        path, s = [], end
        while s:
            path.append(s[0])
            s = prev[s]
        return best[end], path[::-1]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("map")
    ap.add_argument("--homes", default="")
    ap.add_argument("--players", type=int)
    ap.add_argument("--homes-at", type=lambda s: [int(x) for x in s.split(",")])
    ap.add_argument("--nexus", choices=["inactive", "active"])
    ap.add_argument("--worm", default="")
    ap.add_argument("--te", action="store_true")
    ap.add_argument("--creuss", action="store_true")
    ap.add_argument("--ignore", default="")
    ap.add_argument("--near")
    ap.add_argument("--from", dest="src")
    ap.add_argument("--to", dest="dst")
    a = ap.parse_args()
    b = Board(a.map, a)

    if a.near:
        pos = b.find(a.near)
        print(b.describe(pos))
        for p, how in b.near(pos).items():
            print(f"  {how}: {b.describe(p)}")
        return
    if a.src or a.dst:
        if not (a.src and a.dst):
            fail("use --from and --to together.")
        s, t = b.find(a.src), b.find(a.dst)
        if s == t:
            fail("those are the same system.")
        wall = b.anomalies(t) & ({"asteroid field", "supernova"} - b.ignore)
        if wall:
            print(f"No: ships cannot move into this system ({', '.join(wall)}).")
            return
        plain, risky = b.route(s, t, False), b.route(s, t, True)
        if plain:
            print(f"Move needed: {max(plain[0], 1)}")
            print("  Route: " + " > ".join(b.label(p) for p in plain[1]))
            if "gravity rift" in b.anomalies(s):
                print("  Starts in a gravity rift: its +1 is included, and each ship rolls as it leaves.")
        else:
            print("No legal route that avoids passing through a gravity rift.")
        if risky and (not plain or max(risky[0], 1) < max(plain[0], 1)):
            print(f"Through a gravity rift: move {max(risky[0], 1)}, and each ship rolls for every rift it leaves.")
            print("  Route: " + " > ".join(b.label(p) for p in risky[1]))
        if "nebula" in b.anomalies(s):
            print("Note: ships starting in a nebula have move 1 before bonuses.")
        print("Not checked: other players' ships, command tokens, The Fracture, and abilities.")
        return

    n = sum(c["home"] for c in b.cells.values())
    print(f"{n} home systems" + (f" ({b.layout})" if b.layout else "") + ". Values are resources/influence.")
    tiles = [c["tile"] for c in b.cells.values()]
    used = [name for name, lo, hi in (("Prophecy of Kings", 52, 91), ("Thunder's Edge", 92, 128))
            if any(lo <= t <= hi for t in tiles)]
    if b.lanes:
        print(f"{len(b.lanes)} hyperlane tiles join the systems on either side; they are not systems.")
    print("Expansion tiles: " + (", ".join(used) or "none"))
    for pos, c in b.cells.items():
        print(f"  {c['where']}: {b.describe(pos)}")


if __name__ == "__main__":
    main()
