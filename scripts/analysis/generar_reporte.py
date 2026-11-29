"""Genera reporte/tablas.tex y reporte/fig_*.pdf desde results/analysis/resumen_corridas.csv.
No inventa datos: una celda sin corridas se imprime como 'no medido'."""
import csv, pathlib, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = pathlib.Path(__file__).resolve().parents[2]
rows = [r for r in csv.DictReader(open(root/"results/analysis/resumen_corridas.csv", encoding="utf-8"))
        if r["protocolo"].startswith("FINAL")]
out = root/"reporte"; out.mkdir(exist_ok=True)
M = {"mongodb": "MongoDB 7.3.4", "postgresql_jsonb": "PostgreSQL 17.12 JSONB"}
def get(m, q, d):
    for r in rows:
        if r["motor"] == m and r["consulta"] == q and int(r["documentos"]) == d: return r
def f(r, k, nd=1):
    return "no medido" if r is None else f"{float(r[k]):.{nd}f}"
def cell(r, k, nd=1):
    return "no medido" if r is None else f"{float(r[k]):.{nd}f}"
def rango(r, a, b, nd=0):
    return "--" if r is None else f"{float(r[a]):.{nd}f}--{float(r[b]):.{nd}f}"
def nrep(r):
    if r is None: return "--"
    n = int(r["n"]); return f"{n}" + ("" if n >= 5 else r" (expl.)")

T = []
T.append(r"\begin{tabular}{llrrrrrrr}\toprule")
T.append(r"Consulta & Motor & Docs & $n$ & qps (med.) & p50 ms & p95 ms (med.) & p95 IQR & p95 mín--máx\\\midrule")
for q in ("Q1", "Q2"):
    for d in (10000, 50000):
        for m in M:
            r = get(m, q, d)
            T.append(f"{q} & {M[m].split()[0]} & {d} & {nrep(r)} & {cell(r,'qps_mediana',3)} & {cell(r,'p50_ms_mediana',0)} & {cell(r,'p95_ms_mediana',0)} & {cell(r,'p95_ms_iqr',0)} & {rango(r,'p95_ms_min','p95_ms_max')}\\\\")
    T.append(r"\midrule")
T[-1] = r"\bottomrule\end{tabular}"
(out/"tabla_latencia.tex").write_text("\n".join(T), encoding="utf-8")

R = []
R.append(r"\begin{tabular}{llrrrrrr}\toprule")
R.append(r"Consulta & Motor & Docs & Temp. máx °C & CPU media \% & RAM disp. mín MB & RSS máx MB & Escritura KB\\\midrule")
for q in ("Q1", "Q2"):
    for d in (10000, 50000):
        for m in M:
            r = get(m, q, d)
            esc = "no medido" if r is None else f"{float(r['escritura_bytes_mediana'])/1024:.0f}"
            R.append(f"{q} & {M[m].split()[0]} & {d} & {cell(r,'temp_max_c_mediana')} & {cell(r,'cpu_media_pct_mediana')} & {cell(r,'mem_disp_min_mb_mediana',0)} & {cell(r,'rss_max_mb_mediana',0)} & {esc}\\\\")
    R.append(r"\midrule")
R[-1] = r"\bottomrule\end{tabular}"
(out/"tabla_recursos.tex").write_text("\n".join(R), encoding="utf-8")

fig, ax = plt.subplots(1, 2, figsize=(8, 3.2))
for i, q in enumerate(("Q1", "Q2")):
    for m, mk in zip(M, ("o-", "s--")):
        xs, ys, lo, hi = [], [], [], []
        for d in (10000, 50000):
            r = get(m, q, d)
            if r:
                xs.append(d); y = float(r["p95_ms_mediana"]); ys.append(y)
                lo.append(y - float(r["p95_ms_min"])); hi.append(float(r["p95_ms_max"]) - y)
        if xs: ax[i].errorbar(xs, ys, yerr=[lo, hi], fmt=mk, capsize=3, label=M[m].split()[0])
    ax[i].set_title(q); ax[i].set_xlabel("documentos"); ax[i].set_ylabel("p95 (ms), mediana y mín--máx")
    ax[i].set_xticks([10000, 50000]); ax[i].legend()
plt.tight_layout(); plt.savefig(out/"fig_p95.pdf")

fig, ax = plt.subplots(figsize=(4.5, 3.2))
for q, mk in (("Q1", "o"), ("Q2", "s")):
    for m, c in zip(M, ("C0", "C1")):
        for d in (10000, 50000):
            r = get(m, q, d)
            if r: ax.scatter(float(r["temp_max_c_mediana"]), float(r["qps_mediana"]), marker=mk, color=c)
ax.set_xlabel("temperatura máx. (°C)"); ax.set_ylabel("qps (mediana)"); ax.set_title("Throughput vs. temperatura")
plt.tight_layout(); plt.savefig(out/"fig_qps_temp.pdf")
print("ok", len(rows), "celdas FINAL")
