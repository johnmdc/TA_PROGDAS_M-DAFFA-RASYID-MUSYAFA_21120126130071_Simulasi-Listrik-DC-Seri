"""Perhitungan rangkaian seri: Hukum Ohm dan Kirchhoff (KVL) dengan NumPy."""
from dataclasses import dataclass
import numpy as np


@dataclass
class Solution:
    total_r: float
    current: float
    voltages: np.ndarray
    percents: np.ndarray
    v_sum: float
    kvl_ok: bool
    kvl_error: float
    power: float


def solve(v_source, resistances):
    r = np.asarray(resistances, dtype=float)
    if v_source < 0 or np.any(r <= 0):
        raise ValueError("Tegangan harus >= 0 dan semua resistansi harus > 0.")
    total = float(r.sum())                  # R_total = R1 + ... + Rn
    current = v_source / total              # I = V / R_total (sama di semua resistor)
    volts = current * r                     # Vn = I * Rn
    pct = volts / v_source * 100 if v_source > 0 else np.zeros_like(volts)
    v_sum = float(volts.sum())
    ok = bool(np.isclose(v_sum, v_source, rtol=1e-9, atol=1e-12))   # KVL
    return Solution(total, current, volts, pct, v_sum, ok, abs(v_source - v_sum), v_source * current)
