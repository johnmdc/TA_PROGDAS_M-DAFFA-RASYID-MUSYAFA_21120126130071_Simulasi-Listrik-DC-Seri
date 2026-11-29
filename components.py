"""Definisi komponen listrik, geometri terminal, dan helper format nilai."""
import math
from dataclasses import dataclass

GRID = 20
KIND_NAMES = {"source": "Sumber Tegangan DC", "resistor": "Resistor", "ground": "Ground"}
UNITS = {"source": "V", "resistor": "Ω"}

# Posisi terminal (koordinat lokal, sebelum rotasi)
TERMINALS = {
    "source": {"neg": (-40, 0), "pos": (40, 0)},
    "resistor": {"a": (-40, 0), "b": (40, 0)},
    "ground": {"g": (0, 0)},
}
# Kotak hit-test lokal: (x0, y0, x1, y1)
BOXES = {
    "source": (-40, -20, 40, 20),
    "resistor": (-40, -16, 40, 16),
    "ground": (-18, -6, 18, 32),
}


@dataclass
class Component:
    cid: int
    kind: str          # "source" | "resistor" | "ground"
    x: float
    y: float
    rotation: int = 0  # 0, 90, 180, 270 (searah jarum jam)
    value: float = 0.0
    label: str = ""

    def terminal_names(self):
        return list(TERMINALS[self.kind])

    def to_world(self, lx, ly):
        r = self.rotation % 360
        if r == 90:
            lx, ly = -ly, lx
        elif r == 180:
            lx, ly = -lx, -ly
        elif r == 270:
            lx, ly = ly, -lx
        return self.x + lx, self.y + ly

    def to_local(self, wx, wy):
        dx, dy = wx - self.x, wy - self.y
        r = self.rotation % 360
        if r == 90:
            return dy, -dx
        if r == 180:
            return -dx, -dy
        if r == 270:
            return -dy, dx
        return dx, dy

    def terminal_pos(self, name):
        return self.to_world(*TERMINALS[self.kind][name])

    def contains(self, wx, wy):
        lx, ly = self.to_local(wx, wy)
        x0, y0, x1, y1 = BOXES[self.kind]
        return x0 <= lx <= x1 and y0 <= ly <= y1


def fmt_si(v, unit, digits=4):
    """Format angka dengan awalan SI: 1500 -> '1.5 kΩ'."""
    if v == 0:
        return f"0 {unit}"
    a = abs(v)
    for f, p in ((1e6, "M"), (1e3, "k"), (1, ""), (1e-3, "m"), (1e-6, "µ")):
        if a >= f:
            return f"{v / f:.{digits}g} {p}{unit}"
    return f"{v:.3g} {unit}"


def parse_value(text):
    """Parse input pengguna: '100', '2.2k', '1M', '4,7k', '12 V', '100 Ω'."""
    s = text.strip().replace(",", ".").replace("Ω", "").replace("ohm", "")
    s = s.replace("V", "").replace(" ", "")
    if not s:
        raise ValueError("Nilai kosong.")
    mult = 1.0
    if s[-1] in "kK":
        mult, s = 1e3, s[:-1]
    elif s[-1] == "M":
        mult, s = 1e6, s[:-1]
    v = float(s) * mult
    if not math.isfinite(v):
        raise ValueError("Nilai tidak valid.")
    return v
