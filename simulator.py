"""Penghubung proses simulasi: validasi -> solver -> hasil siap tampil di GUI."""
from dataclasses import dataclass, field
import numpy as np

from components import fmt_si
from solver import solve
from validator import validate


@dataclass
class SimResult:
    valid: bool
    validation: object
    solution: object = None
    rows: list = field(default_factory=list)        # baris tabel
    per_comp: dict = field(default_factory=dict)    # cid -> (arus, tegangan)
    potentials: list = field(default_factory=list)  # [(nama node, V terhadap ground)]


class Simulator:
    def run(self, circuit):
        val = validate(circuit)                      # validasi SEBELUM perhitungan
        if not val.valid:
            return SimResult(False, val)

        src, res = val.source, val.resistors
        sol = solve(src.value, [r.value for r in res])

        rows = [(r.label, fmt_si(r.value, "Ω"), fmt_si(sol.current, "A"),
                 fmt_si(float(sol.voltages[i]), "V"), f"{sol.percents[i]:.2f} %")
                for i, r in enumerate(res)]
        rows.append(("TOTAL", fmt_si(sol.total_r, "Ω"), fmt_si(sol.current, "A"),
                     fmt_si(sol.v_sum, "V"), f"{sol.percents.sum():.2f} %"))

        per = {r.cid: (sol.current, float(sol.voltages[i])) for i, r in enumerate(res)}
        per[src.cid] = (sol.current, src.value)

        pots = []
        if val.ground_index is not None:
            node_v = src.value - np.concatenate(([0.0], np.cumsum(sol.voltages)))
            node_v = node_v - node_v[val.ground_index]
            names = [f"{src.label}(+)"] + [r.label for r in res] + [f"{src.label}(−)"]
            pots = [(f"{names[k]} – {names[k + 1]}", float(v)) for k, v in enumerate(node_v)]
        return SimResult(True, val, sol, rows, per, pots)
