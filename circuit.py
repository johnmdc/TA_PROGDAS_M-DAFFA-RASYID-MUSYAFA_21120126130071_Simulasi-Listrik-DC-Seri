"""Struktur rangkaian: komponen, kabel, dan model konektivitas (graf)."""
import math
from components import Component, TERMINALS


def _seg_dist(px, py, a, b):
    (x1, y1), (x2, y2) = a, b
    dx, dy = x2 - x1, y2 - y1
    if dx == 0 and dy == 0:
        return math.hypot(px - x1, py - y1)
    t = max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


class Circuit:
    """Terminal = (component_id, nama_terminal). Kabel = pasangan dua terminal."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.components = {}
        self.wires = []
        self._count = {"source": 0, "resistor": 0, "ground": 0}
        self._next_id = 1

    # ---------- komponen ----------
    def add_component(self, kind, x, y):
        self._count[kind] += 1
        n = self._count[kind]
        label, value = {
            "source": (f"V{n}", 12.0),
            "resistor": (f"R{n}", 100.0),
            "ground": ("GND", 0.0),
        }[kind]
        c = Component(self._next_id, kind, x, y, 0, value, label)
        self.components[c.cid] = c
        self._next_id += 1
        return c

    def remove_component(self, cid):
        self.components.pop(cid, None)
        self.wires = [w for w in self.wires if w[0][0] != cid and w[1][0] != cid]

    # ---------- kabel ----------
    def add_wire(self, a, b):
        if a == b:
            return False, "Kabel tidak boleh menghubungkan terminal ke dirinya sendiri."
        for w in self.wires:
            if {w[0], w[1]} == {a, b}:
                return False, "Kabel antara kedua terminal itu sudah ada."
        self.wires.append((a, b))
        return True, "Kabel ditambahkan."

    def remove_wire(self, index):
        if 0 <= index < len(self.wires):
            del self.wires[index]

    def terminal_pos(self, key):
        return self.components[key[0]].terminal_pos(key[1])

    def wire_path(self, wire):
        (x1, y1), (x2, y2) = self.terminal_pos(wire[0]), self.terminal_pos(wire[1])
        if x1 == x2 or y1 == y2:
            return [(x1, y1), (x2, y2)]
        return [(x1, y1), (x2, y1), (x2, y2)]

    # ---------- hit testing ----------
    def terminal_at(self, x, y, radius=10):
        best, best_d = None, radius
        for c in self.components.values():
            for t in c.terminal_names():
                d = math.hypot(x - c.terminal_pos(t)[0], y - c.terminal_pos(t)[1])
                if d <= best_d:
                    best, best_d = (c.cid, t), d
        return best

    def component_at(self, x, y):
        for c in reversed(list(self.components.values())):
            if c.contains(x, y):
                return c.cid
        return None

    def wire_at(self, x, y, tol=6):
        for i, w in enumerate(self.wires):
            p = self.wire_path(w)
            if any(_seg_dist(x, y, p[k], p[k + 1]) <= tol for k in range(len(p) - 1)):
                return i
        return None

    # ---------- graf konektivitas ----------
    def wired_terminals(self):
        s = set()
        for a, b in self.wires:
            s.add(a)
            s.add(b)
        return s

    def build_nets(self):
        """Union-Find: tiap terminal = node graf, tiap kabel = edge penyatu.
        Mengembalikan {terminal: id_net}. Terminal satu net = satu titik listrik."""
        parent = {(c.cid, t): (c.cid, t) for c in self.components.values() for t in c.terminal_names()}

        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a

        for a, b in self.wires:
            if a in parent and b in parent:
                parent[find(a)] = find(b)
        return {k: find(k) for k in parent}
