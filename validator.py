"""Validasi rangkaian seri: 4 pemeriksaan berurutan."""


def validate(circuit):
    """Mengembalikan (valid, daftar_alasan)."""
    parts = list(circuit.components.values())
    sources = [c for c in parts if c.kind == "source"]
    resistors = [c for c in parts if c.kind == "resistor"]

    # Pemeriksaan 1: satu sumber, ada resistor, semua nilai > 0
    alasan = []
    if len(sources) == 0:
        alasan.append("Tidak ditemukan sumber tegangan.")
    elif len(sources) > 1:
        alasan.append("Sumber tegangan lebih dari satu.")
    if len(resistors) == 0:
        alasan.append("Tidak ada resistor.")
    for c in parts:
        if c.value <= 0:
            alasan.append(f"Nilai {c.label} harus lebih besar dari 0.")
    if alasan:
        return False, alasan

    net_of = circuit.build_nets()

    # Pemeriksaan 2: tidak ada hubung singkat (kedua kaki satu komponen di net yang sama)
    for c in parts:
        n1, n2 = [net_of[(c.cid, name)] for name in c.terminals()]
        if n1 == n2:
            alasan.append(f"{c.label}: kedua terminalnya di net yang sama (hubung singkat).")
    if alasan:
        return False, alasan

    # Pemeriksaan 3: setiap net harus tersambung ke tepat 2 terminal
    jumlah = {}
    for c in parts:
        for name in c.terminals():
            n = net_of[(c.cid, name)]
            jumlah[n] = jumlah.get(n, 0) + 1
    if any(k > 2 for k in jumlah.values()):
        alasan.append("Terdapat percabangan atau koneksi paralel.")
    if any(k < 2 for k in jumlah.values()):
        alasan.append("Rangkaian terbuka: ada terminal yang belum terhubung ke komponen lain.")
    if alasan:
        return False, alasan

    # Pemeriksaan 4: semua komponen berada dalam satu jalur tertutup (terhubung)
    dikunjungi = {net_of[(sources[0].cid, "pos")]}
    berubah = True
    while berubah:
        berubah = False
        for c in parts:
            n1, n2 = [net_of[(c.cid, name)] for name in c.terminals()]
            if (n1 in dikunjungi) != (n2 in dikunjungi):
                dikunjungi.update([n1, n2])
                berubah = True
    for c in parts:
        if net_of[(c.cid, c.terminals()[0])] not in dikunjungi:
            return False, ["Ada komponen yang tidak berada dalam satu jalur tertutup (rangkaian terpisah)."]
    return True, []
