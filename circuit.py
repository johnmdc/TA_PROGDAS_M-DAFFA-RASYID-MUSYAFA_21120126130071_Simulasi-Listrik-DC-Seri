"""Menyimpan komponen dan kabel, serta membentuk 'net' dengan Union-Find."""
import math
from components import Component

PREFIX = {"source": "V", "resistor": "R"}
DEFAULT = {"source": 12, "resistor": 10}


class Circuit:
    def __init__(self):
        self.reset()

    def reset(self):
        self.components = {}   # cid -> Component
        self.wires = []        # daftar kabel: (terminal1, terminal2)
        self.jumlah = {"source": 0, "resistor": 0}
        self.next_id = 1
        

    def add_component(self, kind, x, y):
        self.jumlah[kind] += 1
        label = f"{PREFIX[kind]}{self.jumlah[kind]}"
        c = Component(self.next_id, kind, x, y, DEFAULT[kind], label)
        self.components[c.cid] = c
        self.next_id += 1
        return c

    def remove_component(self, cid):
        del self.components[cid]
        # kabel yang menempel pada komponen ini ikut dihapus
        self.wires = [w for w in self.wires if w[0][0] != cid and w[1][0] != cid]

    def add_wire(self, t1, t2):
        """Terminal ditulis (cid, nama_terminal). Mengembalikan (berhasil, pesan)."""
        if (t1, t2) in self.wires or (t2, t1) in self.wires:
            return False, "Kabel itu sudah ada."
        self.wires.append((t1, t2))
        return True, ""

    def terminal_pos(self, t):
        return self.components[t[0]].terminal_pos(t[1])

    # ----- mencari objek di posisi mouse -----
    def terminal_at(self, x, y):
        for c in self.components.values():
            for name in c.terminals():
                tx, ty = c.terminal_pos(name)
                if math.hypot(x - tx, y - ty) <= 10:
                    return (c.cid, name)
        return None

    def component_at(self, x, y):
        for c in self.components.values():
            if c.contains(x, y):
                return c.cid
        return None

    def wire_at(self, x, y):
        for i, (a, b) in enumerate(self.wires):
            x1, y1 = self.terminal_pos(a)
            x2, y2 = self.terminal_pos(b)
            # titik ada di garis jika jarak ke kedua ujung ~ panjang garis
            if math.hypot(x - x1, y - y1) + math.hypot(x - x2, y - y2) - math.hypot(x2 - x1, y2 - y1) < 3:
                return i
        return None

    # ----- Union-Find: terminal yang tersambung kabel = satu net -----
    def build_nets(self):
        induk = {}
        for c in self.components.values():
            for name in c.terminals():
                induk[(c.cid, name)] = (c.cid, name)    # awalnya induk dirinya sendiri

        def cari(a):                                     # find (dengan path compression)
            if induk[a] != a:
                induk[a] = cari(induk[a])
            return induk[a]

        for a, b in self.wires:                          # union: gabungkan dua terminal
            induk[cari(a)] = cari(b)

        return {t: cari(t) for t in induk}               # terminal -> nomor net

