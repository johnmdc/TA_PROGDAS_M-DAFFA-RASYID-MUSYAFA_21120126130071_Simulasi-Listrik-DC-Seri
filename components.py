"""Komponen listrik: posisi 'kaki' (terminal) tiap komponen."""

# Posisi terminal relatif terhadap titik tengah komponen (x ke kanan, y ke bawah)
TERMINALS = {
    "source":   {"neg": (-40, 0), "pos": (40, 0)},
    "resistor": {"a": (-40, 0), "b": (40, 0)},
}

class Component:
    def __init__(self, cid, kind, x, y, value, label):
        self.cid = cid        # nomor unik komponen
        self.kind = kind      # "source" atau "resistor"
        self.x = x            # posisi tengah di layar
        self.y = y
        self.value = value    # tegangan (V) atau resistansi (ohm)
        self.label = label    # nama, misalnya R1

    def terminals(self):
        return list(TERMINALS[self.kind])

    def terminal_pos(self, name):
        dx, dy = TERMINALS[self.kind][name]
        return self.x + dx, self.y + dy

    def contains(self, px, py):
        return abs(px - self.x) <= 40 and abs(py - self.y) <= 20
