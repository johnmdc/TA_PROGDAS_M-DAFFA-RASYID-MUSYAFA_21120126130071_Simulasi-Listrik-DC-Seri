"""Validasi + perhitungan rangkaian seri (Hukum Ohm dan KVL)."""
from validator import validate


def solve(tegangan, daftar_r):
    r_total = sum(daftar_r)                  # R_total = R1 + R2 + ... + Rn
    arus = tegangan / r_total                # I = V / R_total
    v = [arus * r for r in daftar_r]         # Vn = I x Rn
    kvl = abs(tegangan - sum(v)) < 1e-9      # V_sumber = V1 + V2 + ... + Vn ?
    return r_total, arus, v, kvl


def run(circuit):
    """Dipanggil GUI: validasi dulu, baru hitung."""
    valid, alasan = validate(circuit)
    if not valid:
        return {"valid": False, "alasan": alasan}

    comps = list(circuit.components.values())
    sumber = [c for c in comps if c.kind == "source"][0]
    resistor = [c for c in comps if c.kind == "resistor"]

    r_total, arus, v, kvl = solve(sumber.value, [r.value for r in resistor])
    return {
        "valid": True,
        "tegangan_sumber": sumber.value,
        "r_total": r_total,
        "arus": arus,
        "kvl": kvl,
        "resistor": resistor,
        "v_resistor": {r.cid: v[i] for i, r in enumerate(resistor)},
    }
