import tkinter as tk
from tkinter import messagebox

from circuit import Circuit
from solver import run


class App:
    def __init__(self, root):
        self.root = root
        root.title("Simulator Rangkaian DC Seri")
        root.geometry("1100x700")

        self.circuit = Circuit()
        self.tool = None        # komponen yang akan ditaruh di klik berikutnya
        self.selected = None    # id komponen yang dipilih
        self.first = None       # terminal pertama saat membuat kabel
        self.geser = False      # True jika sedang menyeret komponen
        self.hasil = None       # hasil simulasi terakhir

        self.buat_tampilan()
        self.gambar()

    # ---------------- tampilan ----------------
    def buat_tampilan(self):
        # sidebar kiri: pilih komponen
        kiri = tk.Frame(self.root, width=160, bg="#eeeeee")
        kiri.pack(side="left", fill="y")
        tk.Label(kiri, text="KOMPONEN", bg="#eeeeee").pack(pady=8)
        for teks, jenis in (("Sumber DC", "source"), ("Resistor", "resistor")):
            tk.Button(kiri, text=teks, command=lambda j=jenis: self.pilih_alat(j)).pack(fill="x", padx=8, pady=3)
        tk.Button(kiri, text="SIMULATE", bg="#2563eb", fg="white",
                  command=self.simulasi).pack(fill="x", padx=8, pady=(25, 3))
        tk.Button(kiri, text="Reset", command=self.reset).pack(fill="x", padx=8, pady=3)
        tk.Label(kiri, justify="left", bg="#eeeeee", text=(
            "Cara pakai:\n1. Pilih komponen,\n   klik di area kerja.\n2. Klik terminal (titik)\n   lalu terminal lain\n   untuk membuat kabel.\n"
            "3. Seret komponen\n   untuk memindahkan.\n4. Klik kanan: hapus\n   komponen / kabel.")).pack(pady=15, padx=8)

        # panel kanan: properti komponen terpilih
        kanan = tk.Frame(self.root, width=200, bg="#eeeeee")
        kanan.pack(side="right", fill="y")
        tk.Label(kanan, text="PROPERTI", bg="#eeeeee").pack(pady=8)
        self.var_nama = tk.StringVar()
        self.var_nilai = tk.StringVar()
        tk.Label(kanan, text="Nama", bg="#eeeeee").pack()
        tk.Entry(kanan, textvariable=self.var_nama).pack(padx=10)
        tk.Label(kanan, text="Nilai (V atau ohm)", bg="#eeeeee").pack(pady=(10, 0))
        tk.Entry(kanan, textvariable=self.var_nilai).pack(padx=10)
        tk.Button(kanan, text="Terapkan", command=self.terapkan).pack(fill="x", padx=10, pady=(12, 3))

        # bawah: hasil analisis
        self.teks = tk.Text(self.root, height=11, font=("Consolas", 10))
        self.teks.pack(side="bottom", fill="x")

        # tengah: area kerja
        self.cv = tk.Canvas(self.root, bg="white")
        self.cv.pack(fill="both", expand=True)
        self.cv.bind("<Button-1>", self.klik)
        self.cv.bind("<B1-Motion>", self.seret)
        self.cv.bind("<Button-3>", self.hapus_di)

    # ---------------- aksi pengguna ----------------
    def pilih_alat(self, jenis):
        self.tool = jenis

    def klik(self, e):
        self.geser = False
        if self.tool:                                   # menaruh komponen baru
            c = self.circuit.add_component(self.tool, e.x, e.y)
            self.tool = None
            self.pilih(c.cid)
            self.hasil = None
        else:
            t = self.circuit.terminal_at(e.x, e.y)
            if t:                                       # membuat kabel: klik dua terminal
                if self.first is None:
                    self.first = t
                else:
                    if t != self.first:
                        ok, pesan = self.circuit.add_wire(self.first, t)
                        if ok:
                            self.hasil = None
                        else:
                            messagebox.showinfo("Kabel", pesan)
                    self.first = None
            else:                                       # memilih komponen
                cid = self.circuit.component_at(e.x, e.y)
                self.pilih(cid)
                self.geser = cid is not None
        self.gambar()

    def seret(self, e):
        if self.geser and self.selected:
            c = self.circuit.components[self.selected]
            c.x, c.y = e.x, e.y
            self.gambar()

    def hapus_di(self, e):
        cid = self.circuit.component_at(e.x, e.y)
        if cid:
            self.circuit.remove_component(cid)
            self.pilih(None)
        else:
            i = self.circuit.wire_at(e.x, e.y)
            if i is None:
                return
            del self.circuit.wires[i]
        self.hasil = None
        self.gambar()

    def pilih(self, cid):
        self.selected = cid
        c = self.circuit.components.get(cid)
        self.var_nama.set(c.label if c else "")
        self.var_nilai.set(f"{c.value:g}" if c else "")

    def terapkan(self):
        c = self.circuit.components.get(self.selected)
        if not c:
            return
        try:
            nilai = float(self.var_nilai.get().replace(",", "."))
        except ValueError:
            messagebox.showerror("Salah", "Nilai harus berupa angka.")
            return
        if nilai <= 0:
            messagebox.showerror("Salah", "Nilai tidak boleh negatif atau nol.")
            return
        c.value = nilai
        c.label = self.var_nama.get().strip() or c.label
        self.hasil = None
        self.gambar()

    def reset(self):
        if messagebox.askyesno("Reset", "Hapus semua komponen dan kabel?"):
            self.circuit.reset()
            self.pilih(None)
            self.hasil = None
            self.teks.delete("1.0", "end")
            self.gambar()

    def simulasi(self):
        self.hasil = h = run(self.circuit)
        t = self.teks
        t.delete("1.0", "end")
        if not h["valid"]:
            t.insert("end", "INVALID CIRCUIT: Rangkaian bukan rangkaian seri atau terdapat koneksi yang tidak valid.\n\n")
            for a in h["alasan"]:
                t.insert("end", f"- {a}\n")
        else:
            t.insert("end", "STATUS: VALID (rangkaian seri)\n\n")
            t.insert("end", f"Tegangan sumber : {h['tegangan_sumber']:g} V\n")
            t.insert("end", f"Total resistansi: {h['r_total']:g} ohm\n")
            t.insert("end", f"Arus total      : {h['arus']:g} A\n\n")
            t.insert("end", "Komponen  Resistansi  Arus       Tegangan   Persen\n")
            jumlah_v = 0
            for r in h["resistor"]:
                v = h["v_resistor"][r.cid]
                jumlah_v += v
                persen = v / h["tegangan_sumber"] * 100
                t.insert("end", f"{r.label:<10}{r.value:<12g}{h['arus']:<11.4g}{v:<11.4g}{persen:.1f}%\n")
            hasil_kvl = "TERPENUHI" if h["kvl"] else "TIDAK TERPENUHI"
            t.insert("end", f"\nKVL: V sumber = {h['tegangan_sumber']:g} V, jumlah V resistor = {jumlah_v:g} V -> {hasil_kvl}\n")
        self.gambar()

    # ---------------- menggambar ----------------
    def gambar(self):
        cv = self.cv
        cv.delete("all")
        for a, b in self.circuit.wires:                 # kabel = garis lurus
            cv.create_line(*self.circuit.terminal_pos(a), *self.circuit.terminal_pos(b), width=2)
        for c in self.circuit.components.values():
            self.gambar_komponen(c)
        for c in self.circuit.components.values():      # titik terminal
            for name in c.terminals():
                x, y = c.terminal_pos(name)
                warna = "orange" if (c.cid, name) == self.first else "black"
                cv.create_oval(x - 4, y - 4, x + 4, y + 4, fill=warna)

    def gambar_komponen(self, c):
        cv, x, y = self.cv, c.x, c.y
        warna = "blue" if c.cid == self.selected else "black"
        if c.kind == "source":                          # simbol baterai
            cv.create_line(x - 40, y, x - 5, y, fill=warna, width=2)
            cv.create_line(x + 5, y, x + 40, y, fill=warna, width=2)
            cv.create_line(x - 5, y - 10, x - 5, y + 10, fill=warna, width=4)
            cv.create_line(x + 5, y - 18, x + 5, y + 18, fill=warna, width=2)
            cv.create_text(x + 28, y - 12, text="+")
            teks_nilai = f"{c.value:g} V"
        else:                                           # simbol resistor (zigzag)
            cv.create_line(x - 40, y, x - 25, y, x - 20, y - 10, x - 10, y + 10, x, y - 10,
                           x + 10, y + 10, x + 20, y - 10, x + 25, y, x + 40, y, fill=warna, width=2)
            teks_nilai = f"{c.value:g} ohm"
        cv.create_text(x, y - 30, text=c.label, font=("Arial", 10, "bold"))
        cv.create_text(x, y + 30, text=teks_nilai)

        # hasil simulasi ditampilkan di dekat komponen
        h = self.hasil
        if h and h["valid"]:
            teks = f"I={h['arus']:.4g} A"
            if c.kind == "resistor":
                teks += f"\nV={h['v_resistor'][c.cid]:.4g} V"
            cv.create_text(x, y + 52, fill="green", text=teks)


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
