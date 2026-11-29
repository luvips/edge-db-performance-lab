"""EdgeScope: ventana Tkinter compacta (sin dependencias). Vista de solo lectura; no escribe ni modifica CSV.

Modos: (1) --file CSV  = monitor experimental: lee el CSV que ya recolecta el runner (cero carga extra en la Pi).
       (2) --live HOST = monitor en vivo: abre su propio flujo SSH en memoria; NO usar durante una corrida oficial.
Los valores ausentes se muestran como '--'. Si no llegan muestras nuevas, se marca SIN DATOS RECIENTES.
El umbral -stale es solo de visualizacion; no es un limite de seguridad del experimento."""
from __future__ import annotations

import argparse
import time
from pathlib import Path

from .. import ssh
from . import model

BG, FG, DIM, OK, BAD, WARN = "#14181f", "#e6e9ef", "#8a93a3", "#4cc38a", "#ff5c5c", "#f0b429"
SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "telemetry.sh"


def fmt(v, spec: str, unit: str = "") -> str:
    return "--" if v is None else format(v, spec) + unit


class App:
    def __init__(self, root, source, stale_s: float, tempaviso: float | None):
        import tkinter as tk
        self.tk, self.root, self.source, self.stale_s, self.tempaviso = tk, root, source, stale_s, tempaviso
        self.fresh, self.mode = model.Freshness(), "Sin conexion"
        root.title("EdgeScope - EDGE-DB Performance Lab")
        root.configure(bg=BG)
        root.resizable(False, False)
        self.v = {k: tk.StringVar(value="--") for k in ("cpu", "mem", "temp", "clk", "rd", "wr", "eng", "up", "thr", "state")}
        top = tk.Frame(root, bg=BG)
        top.pack(fill="x", padx=10, pady=(8, 2))
        tk.Label(top, text="EdgeScope", bg=BG, fg=FG, font=("Segoe UI", 13, "bold")).pack(side="left")
        self.lbl_state = tk.Label(top, textvariable=self.v["state"], bg=BG, fg=DIM, font=("Segoe UI", 9, "bold"))
        self.lbl_state.pack(side="right")
        grid = tk.Frame(root, bg=BG)
        grid.pack(padx=10, pady=4)
        for i, (k, t, u) in enumerate([("cpu", "Procesador", "%"), ("mem", "RAM disponible", "MB"), ("temp", "Temperatura", "C"), ("clk", "Frecuencia CPU", "MHz")]):
            f = tk.Frame(grid, bg="#1d232d", padx=10, pady=6)
            f.grid(row=i // 2, column=i % 2, padx=4, pady=4, sticky="nsew")
            tk.Label(f, text=t, bg="#1d232d", fg=DIM, font=("Segoe UI", 8)).pack(anchor="w")
            tk.Label(f, textvariable=self.v[k], bg="#1d232d", fg=FG, font=("Segoe UI", 18, "bold"), width=9, anchor="w").pack(anchor="w")
            tk.Label(f, text=u, bg="#1d232d", fg=DIM, font=("Segoe UI", 8)).pack(anchor="w")
        tk.Label(root, text="Historial termico (ultimos 60 s)", bg=BG, fg=DIM, font=("Segoe UI", 8)).pack(anchor="w", padx=14)
        self.cv = tk.Canvas(root, width=380, height=100, bg="#1d232d", highlightthickness=0)
        self.cv.pack(padx=10, pady=2)
        rows = tk.Frame(root, bg=BG)
        rows.pack(fill="x", padx=14, pady=4)
        self.lbl_thr = None
        for i, (k, t) in enumerate([("rd", "Lectura microSD (KB/s)"), ("wr", "Escritura microSD (KB/s)"), ("eng", "Motor"), ("thr", "Limitacion actual"), ("up", "Tiempo de actividad")]):
            tk.Label(rows, text=t, bg=BG, fg=DIM, font=("Segoe UI", 9)).grid(row=i, column=0, sticky="w")
            lb = tk.Label(rows, textvariable=self.v[k], bg=BG, fg=FG, font=("Segoe UI", 9, "bold"), anchor="e", width=34)
            lb.grid(row=i, column=1, sticky="e")
            if k == "thr":
                self.lbl_thr = lb
        tk.Label(root, text=model.NOTE_5V, bg=BG, fg=DIM, font=("Segoe UI", 7), wraplength=380, justify="left").pack(padx=14, pady=(2, 4))
        bar = tk.Frame(root, bg=BG)
        bar.pack(fill="x", padx=10, pady=(0, 8))
        self.top = tk.BooleanVar(value=False)
        tk.Checkbutton(bar, text="Siempre visible", variable=self.top, command=lambda: root.attributes("-topmost", self.top.get()),
                       bg=BG, fg=FG, selectcolor=BG, activebackground=BG, activeforeground=FG, font=("Segoe UI", 8)).pack(side="left")
        tk.Button(bar, text="Abrir CSV...", command=self.open_csv, font=("Segoe UI", 8)).pack(side="right", padx=2)
        tk.Button(bar, text="En vivo (SSH)", command=self.go_live, font=("Segoe UI", 8)).pack(side="right", padx=2)
        self.live_host = None
        self.tick()

    def set_source(self, source, mode: str) -> None:
        if self.source:
            self.source.stop()
        self.source, self.mode, self.fresh = source, mode, model.Freshness()

    def open_csv(self) -> None:
        from tkinter import filedialog
        p = filedialog.askopenfilename(filetypes=[("CSV de telemetria", "*.csv")])
        if p:
            self.set_source(model.FileSource(Path(p)), "Monitor experimental: " + Path(p).name)

    def go_live(self) -> None:
        from tkinter import messagebox, simpledialog
        host = self.live_host or simpledialog.askstring("En vivo", "Direccion de la Pi:", initialvalue="192.168.100.16")
        if not host:
            return
        if not messagebox.askyesno("En vivo", "Abre un flujo SSH adicional contra la Pi.\nUsalo SOLO si NO hay una corrida oficial en curso.\nContinuar?"):
            return
        self.live_host = host
        self.set_source(model.LiveSource(ssh.Target(host), SCRIPT), "En vivo (SSH propio, no es evidencia)")

    def tick(self) -> None:
        now = time.monotonic()
        rows = self.source.rows() if self.source else []
        snap = model.snapshot(rows)
        self.fresh.update(None if snap is None else (snap.seq, snap.utc, len(rows)), now)
        age = self.fresh.age(now)
        err = getattr(self.source, "error", None)
        if self.source is None:
            txt, col = "Sin conexion", DIM
        elif err:
            txt, col = "ERROR: " + err, BAD
        elif snap is None or age is None:
            txt, col = "Esperando muestras...", WARN
        elif age > self.stale_s:
            txt, col = f"SIN DATOS RECIENTES (hace {age:.0f} s)", BAD
        else:
            txt, col = self.mode, OK
        if model.rebooted(rows):
            txt, col = "REINICIO DETECTADO | " + txt, BAD
        self.v["state"].set(txt)
        self.lbl_state.configure(fg=col)
        stale = snap is None or age is None or age > self.stale_s
        if snap is None or stale:  # no se muestran valores viejos como actuales
            for k in ("cpu", "mem", "temp", "clk", "rd", "wr", "eng", "up", "thr"):
                self.v[k].set("--")
        else:
            self.v["cpu"].set(fmt(snap.cpu_pct, ".1f"))
            self.v["mem"].set(fmt(snap.mem_available_mb, ".0f"))
            self.v["temp"].set(fmt(snap.temp_c, ".1f"))
            self.v["clk"].set(fmt(snap.clock_mhz, ".0f"))
            self.v["rd"].set(fmt(snap.io_read_kbs, ".1f"))
            self.v["wr"].set(fmt(snap.io_write_kbs, ".1f"))
            self.v["eng"].set(snap.engine)
            self.v["up"].set("--" if snap.uptime_s is None else f"{int(snap.uptime_s // 3600)}h {int(snap.uptime_s % 3600 // 60)}m")
            d = model.decode_throttled(snap.throttled)
            self.v["thr"].set("sin dato" if d["now"] is None else ("; ".join(d["now"]) if d["now"] else "ninguna"))
            self.lbl_thr.configure(fg=BAD if d["now"] else FG)
        self.draw(model.history(rows) if not stale else [])
        self.root.after(1000, self.tick)

    def draw(self, vals) -> None:
        c = self.cv
        c.delete("all")
        pts = [(i, v) for i, v in enumerate(vals) if v is not None]
        if len(pts) < 2:
            c.create_text(190, 50, text="sin datos", fill=DIM)
            return
        lo, hi = min(v for _, v in pts), max(v for _, v in pts)
        lo, hi = lo - 1, max(hi + 1, lo + 5)
        n = max(len(vals) - 1, 1)
        xy = [(8 + 364 * i / n, 90 - 80 * (v - lo) / (hi - lo)) for i, v in pts]
        c.create_line(*[q for p in xy for q in p], fill=WARN if (self.tempaviso and pts[-1][1] >= self.tempaviso) else OK, width=2)
        c.create_text(6, 8, text=f"{hi:.0f}", fill=DIM, anchor="w", font=("Segoe UI", 7))
        c.create_text(6, 92, text=f"{lo:.0f}", fill=DIM, anchor="w", font=("Segoe UI", 7))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="edgescope", description=__doc__.split("\n")[0])
    ap.add_argument("--file", help="CSV de telemetria que ya se esta escribiendo")
    ap.add_argument("--live", metavar="HOST", help="flujo SSH propio (NO durante corridas oficiales)")
    ap.add_argument("--user", default="edgelab")
    ap.add_argument("--stale", type=float, default=3.0, help="segundos sin muestra nueva para marcar SIN DATOS (solo visual)")
    ap.add_argument("--temp-aviso", type=float, default=None, help="pinta la grafica en amarillo desde esta temperatura (solo visual)")
    a = ap.parse_args(argv)
    try:
        import tkinter as tk
    except ImportError:
        print("Falta tkinter (viene con el instalador de Python para Windows; marca 'tcl/tk' al instalar).")
        return 2
    root = tk.Tk()
    src = model.FileSource(Path(a.file)) if a.file else None
    app = App(root, src, a.stale, a.temp_aviso)
    if a.file:
        app.mode = "Monitor experimental: " + Path(a.file).name
    if a.live:
        app.set_source(model.LiveSource(ssh.Target(a.live, a.user), SCRIPT), "En vivo (SSH propio, no es evidencia)")
    root.mainloop()
    if app.source:
        app.source.stop()
    return 0
