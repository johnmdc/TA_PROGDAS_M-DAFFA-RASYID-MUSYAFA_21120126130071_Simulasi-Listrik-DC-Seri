"""Validasi topologi rangkaian seri berbasis teori graf.

Model graf:
  * Terminal komponen = node awal, kabel menyatukan terminal menjadi 'net' (titik listrik).
  * Sumber & resistor = edge yang menghubungkan dua net.
Rangkaian seri valid <=> graf net-komponen adalah SATU siklus sederhana:
  setiap net berderajat tepat 2, graf terhubung, dan tepat satu sumber DC.
"""
import math
from collections import defaultdict
from dataclasses import dataclass, field
from itertools import combinations

INVALID_MSG = "INVALID CIRCUIT: Rangkaian bukan rangkaian seri atau terdapat koneksi yang tidak valid."


@dataclass
class ValidationResult:
    valid: bool
    reasons: list = field(default_factory=list)
    source: object = None
    resistors: list = field(default_factory=list)   # berurutan dari terminal (+) sumber
    nets_seq: list = field(default_factory=list)    # net: [+sumber, antar-R..., -sumber]
    ground_index: object = None


def validate(circuit):
    reasons = []
    comps = list(circuit.components.values())
    sources = [c for c in comps if c.kind == "source"]
    resistors = [c for c in comps if c.kind == "resistor"]
    grounds = [c for c in comps if c.kind == "ground"]
    elems = sources + resistors

    if not sources:
        reasons.append("Tidak ditemukan sumber tegangan DC.")
    elif len(sources) > 1:
        reasons.append(f"Terdapat {len(sources)} sumber tegangan; rangkaian seri ini hanya boleh memiliki satu sumber DC.")
    if not resistors:
        reasons.append("Tidak ada resistor pada rangkaian.")
    for c in elems:
        if not math.isfinite(c.value) or c.value <= 0:
            what = "tegangan sumber" if c.kind == "source" else "resistansi"
            reasons.append(f"{c.label}: {what} harus lebih besar dari 0.")
    if not elems:
        return ValidationResult(False, reasons)

    net_of = circuit.build_nets()
    wired = circuit.wired_terminals()

    # 1. Terminal mengambang
    floating = False
    for c in elems:
        for t in c.terminal_names():
            if (c.cid, t) not in wired:
                floating = True
                reasons.append(f"{c.label}: terminal '{t}' tidak terhubung (komponen terputus / rangkaian terbuka).")

    # 2. Derajat tiap net
    net_elems = defaultdict(list)
    for c in elems:
        for t in c.terminal_names():
            net_elems[net_of[(c.cid, t)]].append(c)
    pair = {c.cid: frozenset(net_of[(c.cid, t)] for t in c.terminal_names()) for c in elems}

    for c in elems:
        if len(pair[c.cid]) == 1 and all((c.cid, t) in wired for t in c.terminal_names()):
            reasons.append(f"{c.label}: kedua terminalnya berada pada node yang sama (hubung singkat).")

    if any(len(v) > 2 for v in net_elems.values()):
        reasons.append("Terdapat percabangan (satu node terhubung ke lebih dari 2 komponen).")
        if any(len(pair[a.cid]) == 2 and pair[a.cid] == pair[b.cid] for a, b in combinations(elems, 2)):
            reasons.append("Terdapat koneksi paralel (dua komponen berbagi kedua node yang sama).")
    if not floating and any(len(v) == 1 for v in net_elems.values()):
        reasons.append("Rangkaian terbuka: ada node yang hanya terhubung ke satu komponen.")

    if reasons:
        return ValidationResult(False, reasons)

    # 3. Telusuri satu jalur tertutup mulai dari terminal (+) sumber
    src = sources[0]
    start, end = net_of[(src.cid, "pos")], net_of[(src.cid, "neg")]
    order, nets_seq, cur, prev = [], [start], start, src
    for _ in range(len(elems) + 2):
        nxt = [c for c in net_elems[cur] if c is not prev]
        c = nxt[0]
        if c is src:
            break
        order.append(c)
        a, b = tuple(pair[c.cid])
        cur = b if a == cur else a
        nets_seq.append(cur)
        prev = c

    if len(order) != len(resistors) or nets_seq[-1] != end:
        return ValidationResult(False, ["Tidak semua komponen berada dalam satu jalur tertutup yang sama (rangkaian terpisah)."])

    gnets = {net_of[(g.cid, "g")] for g in grounds}
    gidx = next((i for i, n in enumerate(nets_seq) if n in gnets), None)
    return ValidationResult(True, [], src, order, nets_seq, gidx)
