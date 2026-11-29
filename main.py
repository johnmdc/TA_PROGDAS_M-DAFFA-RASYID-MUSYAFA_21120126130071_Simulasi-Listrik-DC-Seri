"""DC Series Circuit Simulator - GUI (Tkinter). Jalankan: python main.py"""
import math
import tkinter as tk
from tkinter import messagebox, ttk

from circuit import Circuit
from components import GRID, KIND_NAMES, UNITS, fmt_si, parse_value
from simulator import Simulator
from validator import INVALID_MSG

BG, PANEL, BORDER = "#f3f5f9", "#ffffff", "#dde2ea"
INK, MUTED, ACCENT = "#1f2937", "#6b7280", "#2563eb"
OKC, BAD, WARN = "#15803d", "#dc2626", "#d97706"
FONT = ("Segoe UI", 10)
FONT_B = ("Segoe UI", 10, "bold")


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("DC Series Circuit Simulator")
        w, h = min(1280, self.winfo_screenwidth() - 40), min(820, self.winfo_screenheight() - 90)
        self.geometry(f"{w}x{h}+10+10")
        self.minsize(900, 560)
        self.configure(bg=BG)

        self.circuit, self.sim = Circuit(), Simulator()
        self.tool = "select"
        self.selected = None            # ("c", cid) atau ("w", index)
        self.pending = self.wire_start = self.hover = self.drag = None
        self.cursor, self.press_xy, self.result = (0, 0), (0, 0), None

        self._style()
        self._build_ui()
        self._bind_keys()
        self.show_idle()
        self.redraw()

    # ------------------------------------------------------------ UI
    def _style(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure("Treeview", rowheight=26, font=FONT, background=PANEL, fieldbackground=PANEL, borderwidth=0)
        s.configure("Treeview.Heading", font=FONT_B, background="#eef1f6", foreground=INK, relief="flat")
        s.configure("TEntry", padding=5)

    def _btn(self, parent, text, cmd, primary=False):
        b = tk.Button(parent, text=text, command=cmd, font=FONT_B if primary else FONT, relief="flat", cursor="hand2",
                      bg=ACCENT if primary else "#eef1f6", fg="white" if primary else INK,
                      activebackground="#1d4ed8" if primary else "#e1e6ef", bd=0, padx=10, pady=8, anchor="w")
        return b

    def _build_ui(self):
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        # Sidebar kiri
        sb = tk.Frame(self, bg=PANEL, width=215, highlightbackground=BORDER, highlightthickness=1)
        sb.grid(row=0, column=0, sticky="ns")
        sb.pack_propagate(False)
        self._btn(sb, "↺  Reset Rangkaian", self.reset_all).pack(side="bottom", fill="x", padx=12, pady=(3, 14))
        self._btn(sb, "▶  SIMULATE", self.simulate, primary=True).pack(side="bottom", fill="x", padx=12, pady=3)
        tk.Label(sb, text="⚡ DC Series Simulator", font=("Segoe UI", 12, "bold"), bg=PANEL, fg=INK).pack(anchor="w", padx=14, pady=(14, 2))
        tk.Label(sb, text="Rangkai sendiri, lalu simulasikan", font=("Segoe UI", 9), bg=PANEL, fg=MUTED).pack(anchor="w", padx=14, pady=(0, 12))

        tk.Label(sb, text="KOMPONEN", font=("Segoe UI", 8, "bold"), bg=PANEL, fg=MUTED).pack(anchor="w", padx=14)
        self.tool_btns = {}
        for key, text in (("select", "🖱  Pilih / Pindah"), ("add_source", "🔋  Sumber DC"),
                          ("add_resistor", "▭  Resistor"), ("add_ground", "⏚  Ground")):
            b = self._btn(sb, text, lambda k=key: self.set_tool(k))
            b.pack(fill="x", padx=12, pady=3)
            self.tool_btns[key] = b

        tk.Label(sb, text=("KABEL\nTarik dari satu terminal (titik\nkecil di ujung komponen) ke\nterminal lain, atau klik dua\nterminal berurutan.\n\n"
                           "Klik kanan / Delete: hapus\nR: putar 90°   Esc: batal"),
                 justify="left", font=("Segoe UI", 9), bg=PANEL, fg=MUTED).pack(anchor="w", padx=14, pady=14)


        # Workspace tengah
        mid = tk.Frame(self, bg=BG)
        mid.grid(row=0, column=1, sticky="nsew", padx=8, pady=8)
        mid.rowconfigure(1, weight=1)
        mid.columnconfigure(0, weight=1)
        bar = tk.Frame(mid, bg=BG)
        bar.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        self._btn(bar, "▶  SIMULATE", self.simulate, primary=True).pack(side="left")
        self._btn(bar, "↺  Reset", self.reset_all).pack(side="left", padx=8)
        self.cv = tk.Canvas(mid, bg="white", highlightbackground=BORDER, highlightthickness=1)
        self.cv.grid(row=1, column=0, sticky="nsew")
        self.status = tk.StringVar(value="Pilih komponen di kiri lalu klik di workspace untuk menempatkannya.")
        tk.Label(mid, textvariable=self.status, anchor="w", bg=BG, fg=MUTED, font=("Segoe UI", 9)).grid(row=2, column=0, sticky="ew", pady=(4, 0))
        for ev, fn in (("<Button-1>", self.on_press), ("<B1-Motion>", self.on_drag), ("<ButtonRelease-1>", self.on_release),
                       ("<Motion>", self.on_motion), ("<Button-3>", self.on_right), ("<Configure>", lambda e: self.redraw())):
            self.cv.bind(ev, fn)

        # Panel properti kanan
        rp = tk.Frame(self, bg=PANEL, width=240, highlightbackground=BORDER, highlightthickness=1)
        rp.grid(row=0, column=2, sticky="ns")
        rp.pack_propagate(False)
        tk.Label(rp, text="PROPERTI", font=("Segoe UI", 8, "bold"), bg=PANEL, fg=MUTED).pack(anchor="w", padx=14, pady=(14, 6))
        self.lbl_type = tk.Label(rp, text="", font=("Segoe UI", 11, "bold"), bg=PANEL, fg=INK)
        self.lbl_type.pack(anchor="w", padx=14)
        self.var_name, self.var_value = tk.StringVar(), tk.StringVar()
        tk.Label(rp, text="Nama", bg=PANEL, fg=MUTED, font=FONT).pack(anchor="w", padx=14, pady=(12, 0))
        self.ent_name = ttk.Entry(rp, textvariable=self.var_name)
        self.ent_name.pack(fill="x", padx=14)
        self.lbl_val = tk.Label(rp, text="Nilai", bg=PANEL, fg=MUTED, font=FONT)
        self.lbl_val.pack(anchor="w", padx=14, pady=(10, 0))
        self.ent_val = ttk.Entry(rp, textvariable=self.var_value)
        self.ent_val.pack(fill="x", padx=14)
        tk.Label(rp, text="Boleh pakai k / M, mis. 4.7k", bg=PANEL, fg=MUTED, font=("Segoe UI", 8)).pack(anchor="w", padx=14)
        for e in (self.ent_name, self.ent_val):
            e.bind("<Return>", lambda ev: self.apply_props())
        self.btn_apply = self._btn(rp, "✔  Terapkan", self.apply_props, primary=True)
        self.btn_rot = self._btn(rp, "⟳  Putar 90°", self.rotate_selected)
        self.btn_del = self._btn(rp, "🗑  Hapus", self.delete_selected)
        for b in (self.btn_apply, self.btn_rot, self.btn_del):
            b.pack(fill="x", padx=14, pady=(10, 0))

        # Panel hasil bawah
        bt = tk.Frame(self, bg=PANEL, height=220, highlightbackground=BORDER, highlightthickness=1)
        bt.grid(row=1, column=0, columnspan=3, sticky="ew")
        bt.pack_propagate(False)
        cols = ("Komponen", "Resistansi", "Arus", "Tegangan", "% Tegangan")
        self.tree = ttk.Treeview(bt, columns=cols, show="headings", height=7)
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=105, anchor="center")
        self.tree.pack(side="left", fill="y", padx=(10, 6), pady=10)
        self.txt = tk.Text(bt, font=("Consolas", 10), bg="#fafbfd", relief="flat", wrap="word", padx=10, pady=8, state="disabled")
        self.txt.pack(side="left", fill="both", expand=True, padx=(0, 10), pady=10)
        self.txt.tag_configure("ok", foreground=OKC, font=("Consolas", 11, "bold"))
        self.txt.tag_configure("bad", foreground=BAD, font=("Consolas", 11, "bold"))
        self.txt.tag_configure("h", font=("Consolas", 10, "bold"))
        self.set_tool("select")
        self.refresh_props()

    def _bind_keys(self):
        def guard(fn):
            def h(e):
                if isinstance(self.focus_get(), (tk.Entry, ttk.Entry)):
                    return
                fn()
            return h
        self.bind("<Delete>", guard(self.delete_selected))
        self.bind("<r>", guard(self.rotate_selected))
        self.bind("<Escape>", lambda e: self.cancel())

    # ------------------------------------------------------------ state
    def set_tool(self, tool):
        self.tool = tool
        self.pending = self.wire_start = None
        for k, b in self.tool_btns.items():
            b.configure(bg=ACCENT if k == tool else "#eef1f6", fg="white" if k == tool else INK)
        if tool != "select":
            self.say(f"Klik di workspace untuk menempatkan {KIND_NAMES[tool[4:]]}.")
        self.redraw()

    def say(self, msg):
        self.status.set(msg)

    def cancel(self):
        self.set_tool("select")
        self.selected = None
        self.refresh_props()

    def invalidate(self):
        """Dipanggil saat topologi/nilai berubah: hasil lama tidak berlaku lagi."""
        if self.result is not None:
            self.result = None
            self.show_idle()

    def pick(self, x, y):
        cid = self.circuit.component_at(x, y)
        if cid:
            return ("c", cid)
        w = self.circuit.wire_at(x, y)
        return ("w", w) if w is not None else None

    # ------------------------------------------------------------ mouse
    def on_press(self, e):
        x, y = e.x, e.y
        self.cv.focus_set()
        if self.tool.startswith("add_"):
            c = self.circuit.add_component(self.tool[4:], round(x / GRID) * GRID, round(y / GRID) * GRID)
            self.invalidate()
            self.selected = ("c", c.cid)
            self.set_tool("select")
            self.refresh_props()
            return
        t = self.circuit.terminal_at(x, y)
        if self.pending:
            if t and t != self.pending:
                self.try_wire(self.pending, t)
            self.pending = None
            self.redraw()
            return
        if t:
            self.wire_start, self.press_xy, self.cursor = t, (x, y), (x, y)
            return
        self.selected = self.pick(x, y)
        if self.selected and self.selected[0] == "c":
            c = self.circuit.components[self.selected[1]]
            self.drag = (c.cid, x - c.x, y - c.y)
        self.refresh_props()
        self.redraw()

    def on_drag(self, e):
        self.cursor = (e.x, e.y)
        if self.drag:
            cid, ox, oy = self.drag
            c = self.circuit.components[cid]
            c.x, c.y = round((e.x - ox) / GRID) * GRID, round((e.y - oy) / GRID) * GRID
        self.redraw()

    def on_release(self, e):
        if self.wire_start:
            t = self.circuit.terminal_at(e.x, e.y)
            moved = math.hypot(e.x - self.press_xy[0], e.y - self.press_xy[1]) > 6
            if t and t != self.wire_start:
                self.try_wire(self.wire_start, t)
            elif not moved:
                self.pending = self.wire_start
                self.say("Klik terminal tujuan untuk menyelesaikan kabel (Esc untuk batal).")
            self.wire_start = None
        self.drag = None
        self.redraw()

    def on_motion(self, e):
        self.cursor = (e.x, e.y)
        h = self.circuit.terminal_at(e.x, e.y)
        if h != self.hover or self.pending:
            self.hover = h
            self.redraw()

    def on_right(self, e):
        self.selected = self.pick(e.x, e.y)
        self.refresh_props()
        self.delete_selected()

    def try_wire(self, a, b):
        ok, msg = self.circuit.add_wire(a, b)
        self.say(msg)
        if ok:
            self.invalidate()
            self.selected = None
            self.refresh_props()

    # ------------------------------------------------------------ edit
    def delete_selected(self):
        if not self.selected:
            return
        kind, ref = self.selected
        if kind == "c":
            self.circuit.remove_component(ref)
        else:
            self.circuit.remove_wire(ref)
        self.selected = None
        self.invalidate()
        self.refresh_props()
        self.redraw()

    def rotate_selected(self):
        if self.selected and self.selected[0] == "c":
            c = self.circuit.components[self.selected[1]]
            c.rotation = (c.rotation + 90) % 360
            self.redraw()

    def reset_all(self):
        if messagebox.askyesno("Reset", "Hapus seluruh komponen dan kabel?"):
            self.circuit.reset()
            self.selected = None
            self.result = None
            self.set_tool("select")
            self.show_idle()
            self.refresh_props()
            self.say("Rangkaian di-reset.")

    def refresh_props(self):
        sel = self.selected
        comp = self.circuit.components.get(sel[1]) if sel and sel[0] == "c" else None
        for e in (self.ent_name, self.ent_val):
            e.configure(state="normal")
        self.var_name.set("")
        self.var_value.set("")
        if comp:
            self.lbl_type.configure(text=KIND_NAMES[comp.kind])
            self.var_name.set(comp.label)
            has_val = comp.kind in UNITS
            if has_val:
                self.var_value.set(f"{comp.value:g}")
                self.lbl_val.configure(text=f"Nilai ({UNITS[comp.kind]})")
            else:
                self.lbl_val.configure(text="Nilai (tidak ada)")
                self.ent_val.configure(state="disabled")
            self.btn_apply.configure(state="normal")
            self.btn_rot.configure(state="normal")
            self.btn_del.configure(text="🗑  Hapus Komponen", state="normal")
        else:
            self.lbl_type.configure(text="Kabel" if sel else "Tidak ada pilihan")
            self.lbl_val.configure(text="Nilai")
            for e in (self.ent_name, self.ent_val):
                e.configure(state="disabled")
            self.btn_apply.configure(state="disabled")
            self.btn_rot.configure(state="disabled")
            self.btn_del.configure(text="🗑  Hapus Kabel" if sel else "🗑  Hapus", state="normal" if sel else "disabled")

    def apply_props(self):
        if not (self.selected and self.selected[0] == "c"):
            return
        c = self.circuit.components[self.selected[1]]
        if c.kind in UNITS:
            try:
                v = parse_value(self.var_value.get())
            except ValueError:
                messagebox.showerror("Input tidak valid", "Masukkan angka yang valid, mis. 100, 4.7k, 12.")
                return
            if v < 0:
                messagebox.showerror("Input tidak valid", "Nilai tidak boleh negatif.")
                return
            if v == 0:
                msg = "Resistansi tidak boleh 0 Ω." if c.kind == "resistor" else "Tegangan sumber harus lebih besar dari 0 V."
                messagebox.showerror("Input tidak valid", msg)
                return
            if v != c.value:
                c.value = v
                self.invalidate()
        c.label = self.var_name.get().strip() or c.label
        self.redraw()

    # ------------------------------------------------------------ simulate
    def simulate(self):
        self.result = self.sim.run(self.circuit)
        self.tree.delete(*self.tree.get_children())
        r = self.result
        self.txt.configure(state="normal")
        self.txt.delete("1.0", "end")
        if not r.valid:
            self.txt.insert("end", INVALID_MSG + "\n\n", "bad")
            self.txt.insert("end", "Alasan:\n", "h")
            for reason in r.validation.reasons:
                self.txt.insert("end", f"  • {reason}\n")
            self.say("Simulasi gagal: rangkaian tidak valid.")
        else:
            s, v = r.solution, r.validation
            for i, row in enumerate(r.rows):
                self.tree.insert("", "end", values=row, tags=("total",) if row[0] == "TOTAL" else ())
            self.tree.tag_configure("total", font=FONT_B, background="#eef6ff")
            self.txt.insert("end", "STATUS: VALID — rangkaian seri\n\n", "ok")
            lines = [("Tegangan sumber", fmt_si(v.source.value, "V")), ("Total resistansi", fmt_si(s.total_r, "Ω")),
                     ("Arus total (I)", fmt_si(s.current, "A")), ("Daya sumber", fmt_si(s.power, "W"))]
            for k, val in lines:
                self.txt.insert("end", f"{k:<18}: {val}\n")
            self.txt.insert("end", f"\nArus tiap resistor : I = {fmt_si(s.current, 'A')} (sama di semua, rangkaian seri)\n")
            self.txt.insert("end", "\nVerifikasi KVL (Kirchhoff II)\n", "h")
            self.txt.insert("end", f"  V_source = ΣV  →  {fmt_si(v.source.value, 'V')} = {fmt_si(s.v_sum, 'V')}   "
                                   f"{'TERPENUHI ✔' if s.kvl_ok else 'TIDAK TERPENUHI ✘'}  (selisih {s.kvl_error:.2e} V)\n")
            if r.potentials:
                self.txt.insert("end", "\nPotensial node terhadap Ground\n", "h")
                for name, pv in r.potentials:
                    self.txt.insert("end", f"  {name:<22}: {fmt_si(pv, 'V')}\n")
            self.say("Simulasi berhasil. Nilai arus & tegangan ditampilkan pada skema.")
        self.txt.configure(state="disabled")
        self.redraw()

    def show_idle(self):
        self.tree.delete(*self.tree.get_children())
        self.txt.configure(state="normal")
        self.txt.delete("1.0", "end")
        self.txt.insert("end", "Belum ada hasil simulasi.\n\nRangkai komponen di workspace, hubungkan dengan kabel,\n"
                               "lalu tekan SIMULATE. Rangkaian akan divalidasi sebagai\nrangkaian seri sebelum dihitung.")
        self.txt.configure(state="disabled")

    # ------------------------------------------------------------ drawing
    def redraw(self):
        cv = self.cv
        cv.delete("all")
        w, h = cv.winfo_width(), cv.winfo_height()
        for gx in range(0, w, GRID):
            for gy in range(0, h, GRID):
                cv.create_rectangle(gx, gy, gx + 1, gy + 1, fill="#cbd2dd", outline="")
        if not self.circuit.components:
            cv.create_text(w / 2, h / 2, text="Workspace kosong\nTambahkan komponen dari sidebar kiri",
                           fill=MUTED, font=("Segoe UI", 12), justify="center")
        ok = self.result is not None and self.result.valid
        base = OKC if ok else INK

        for i, wire in enumerate(self.circuit.wires):
            sel = self.selected == ("w", i)
            pts = [v for p in self.circuit.wire_path(wire) for v in p]
            cv.create_line(*pts, fill=ACCENT if sel else base, width=4 if sel else 2, capstyle="round", joinstyle="round")
        for c in self.circuit.components.values():
            self.draw_component(c, ACCENT if self.selected == ("c", c.cid) else base)

        wired = self.circuit.wired_terminals()
        for c in self.circuit.components.values():
            for t in c.terminal_names():
                x, y = c.terminal_pos(t)
                key = (c.cid, t)
                if key in (self.pending, self.wire_start):
                    col, r = ACCENT, 6
                elif key == self.hover:
                    col, r = ACCENT, 6
                else:
                    col, r = (base if key in wired else WARN), 4
                cv.create_oval(x - r, y - r, x + r, y + r, fill=col if key in wired or r > 4 else "white", outline=col, width=2)

        start = self.pending or self.wire_start
        if start and start[0] in self.circuit.components:
            x, y = self.circuit.terminal_pos(start)
            cv.create_line(x, y, *self.cursor, fill=ACCENT, dash=(5, 3), width=2)

    def draw_component(self, c, col):
        cv = self.cv

        def line(pts, width=2):
            cv.create_line(*[v for p in pts for v in c.to_world(*p)], fill=col, width=width, capstyle="round", joinstyle="round")

        per = self.result.per_comp.get(c.cid) if self.result else None
        horiz = c.rotation % 180 == 0
        cx, cy = c.x, c.y
        if c.kind == "source":
            line([(-40, 0), (-5, 0)]); line([(5, 0), (40, 0)])
            line([(-5, -9), (-5, 9)], 4); line([(5, -17), (5, 17)], 3)
            for sign, lx in (("+", 26), ("−", -26)):
                cv.create_text(*c.to_world(lx, -13), text=sign, fill=col, font=FONT_B)
            value = fmt_si(c.value, "V")
            res = f"I = {fmt_si(per[0], 'A')}" if per else ""
        elif c.kind == "resistor":
            line([(-40, 0), (-25, 0), (-20, -10), (-10, 10), (0, -10), (10, 10), (20, -10), (25, 0), (40, 0)])
            value = fmt_si(c.value, "Ω")
            res = f"I = {fmt_si(per[0], 'A')}\nV = {fmt_si(per[1], 'V')}" if per else ""
        else:  # ground
            line([(0, 0), (0, 14)]); line([(-14, 14), (14, 14)]); line([(-9, 20), (9, 20)]); line([(-4, 26), (4, 26)])
            gx, gy = c.to_world(24, 14)
            cv.create_text(gx, gy, text=c.label, anchor="w", fill=MUTED, font=FONT)
            return

        if horiz:
            cv.create_text(cx, cy - 30, text=c.label, fill=INK, font=FONT_B, anchor="s")
            cv.create_text(cx, cy + 26, text=value, fill=MUTED, font=FONT, anchor="n")
            if res:
                cv.create_text(cx, cy + 44, text=res, fill=OKC, font=("Segoe UI", 9, "bold"), anchor="n", justify="center")
        else:
            cv.create_text(cx + 30, cy - 16, text=c.label, fill=INK, font=FONT_B, anchor="w")
            cv.create_text(cx + 30, cy, text=value, fill=MUTED, font=FONT, anchor="w")
            if res:
                cv.create_text(cx + 30, cy + 14, text=res, fill=OKC, font=("Segoe UI", 9, "bold"), anchor="nw")


if __name__ == "__main__":
    App().mainloop()