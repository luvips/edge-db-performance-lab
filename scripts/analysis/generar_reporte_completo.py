"""Genera las tablas y figuras de reporte/completo/ (matriz completa: 5 tamanos, n=5) desde
results/analysis/resumen_corridas.csv y results/analysis/termico_microsd.csv. Ejecutar antes estadisticas_termicas.py.
No inventa datos y no toca los archivos del reporte entregado."""
import csv, pathlib
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
root = pathlib.Path(__file__).resolve().parents[2]
out = root/"reporte/completo"; out.mkdir(exist_ok=True)
rows = [r for r in csv.DictReader(open(root/"results/analysis/resumen_corridas.csv", encoding="utf-8")) if r["protocolo"].startswith("FINAL")]
th = list(csv.DictReader(open(root/"results/analysis/termico_microsd.csv", encoding="utf-8")))
SZ = (1000, 5000, 10000, 25000, 50000)
M = {"mongodb": "MongoDB", "postgresql_jsonb": "PostgreSQL"}
def get(m, q, d):
    for r in rows:
        if r["motor"] == m and r["consulta"] == q and int(r["documentos"]) == d: return r
def gt(m, q, d):
    for r in th:
        if r["motor"] == m.split("_")[0] and r["consulta"] == q and int(r["documentos"]) == d: return r
def ds(d): return f"{d:,}".replace(",", r"\,")
def fm(x, nd=0): return f"{float(x):,.{nd}f}".replace(",", r"\,").replace(".", ",") if nd >= 0 else x
def tabla(nombre, cab, ncol, filas):
    L = [r"\begin{tabular}{" + ncol + r"}\toprule", cab + r"\\\midrule"]
    for q, bloque in filas:
        L += bloque; L.append(r"\midrule")
    L[-1] = r"\bottomrule\end{tabular}"
    (out/nombre).write_text("\n".join(L), encoding="utf-8")
Q = ("Q1", "Q2")
# latencia
F = []
for q in Q:
    b = []
    for d in SZ:
        for m in M:
            r = get(m, q, d)
            b.append(f"{q} & {M[m]} & {ds(d)} & {r['n']} & {fm(r['qps_mediana'],3)} & {fm(r['p50_ms_mediana'])} & {fm(r['p95_ms_mediana'])} & {fm(r['p95_ms_iqr'])} & {fm(r['p95_ms_min'])}--{fm(r['p95_ms_max'])}\\\\")
    F.append((q, b))
tabla("tabla_latencia.tex", r"Consulta & Motor & Docs & $n$ & qps (med.) & p50 ms & p95 ms (med.) & p95 IQR & p95 mín--máx", "llrrrrrrr", F)
# recursos
F = []
for q in Q:
    b = []
    for d in SZ:
        for m in M:
            r = get(m, q, d); t = gt(m, q, d)
            b.append(f"{q} & {M[m]} & {ds(d)} & {fm(r['temp_max_c_mediana'],1)} & {fm(r['cpu_media_pct_mediana'],1)} & {fm(r['mem_disp_min_mb_mediana'])} & {fm(r['rss_max_mb_mediana'])} & {fm(t['escritura_MB_mediana'],1)}\\\\")
    F.append((q, b))
tabla("tabla_recursos.tex", r"Consulta & Motor & Docs & Temp. máx °C & CPU media \% & RAM disp. mín MB & RSS máx MB & Escritura MB", "llrrrrrr", F)
# percentiles
F = []
for q in Q:
    b = []
    for d in SZ:
        for m in M:
            r = get(m, q, d)
            b.append(f"{q} & {M[m]} & {ds(d)} & {fm(r['p50_ms_mediana'])} & {fm(r['p95_ms_mediana'])} & {fm(r['p99_ms_mediana'])} & {fm(float(r['p95_ms_mediana'])/float(r['p50_ms_mediana']),2)} & {fm(r['ops_ventana_mediana'])}\\\\")
    F.append((q, b))
tabla("tabla_percentiles.tex", r"Consulta & Motor & Docs & p50 & p95 & p99 & p95/p50 & Ops/ventana", "llrrrrrr", F)
# escalado: ms por 1000 docs (p50) en cada tamano, y factor 1k->50k
b = []
F = []
for q in Q:
    b = []
    for m in M:
        v = [float(get(m, q, d)["p50_ms_mediana"]) for d in SZ]
        b.append(f"{q} & {M[m]} & " + " & ".join(fm(x/(d/1000)) for x, d in zip(v, SZ)) + f" & {fm(v[-1]/v[0],1)} & {fm(v[-1]/v[2],2)}\\\\")
    F.append((q, b))
tabla("tabla_escalado.tex", r"Consulta & Motor & 1\,000 & 5\,000 & 10\,000 & 25\,000 & 50\,000 & p50 $\times$ (1k$\to$50k, 50$\times$ vol.) & p50 $\times$ (10k$\to$50k, 5$\times$ vol.)", "llrrrrrrr", F)
# calentamiento
F = []
for q in Q:
    b = []
    for d in SZ:
        for m in M:
            t = gt(m, q, d)
            b.append(f"{q} & {M[m]} & {ds(d)} & {fm(t['t_inicio_min'],1)}--{fm(t['t_inicio_max'],1)} & {fm(t['tmax_mediana'],1)} & {fm(t['tmax_max'],1)} & {fm(t['dT_mediana'],1)} & {fm(t['dT_min'],1)}--{fm(t['dT_max'],1)}\\\\")
    F.append((q, b))
tabla("tabla_calentamiento.tex", r"Consulta & Motor & Docs & T inicio °C & T máx med. & T máx abs. & $\Delta$T med. & $\Delta$T mín--máx", "llrrrrrr", F)
# microSD
F = []
for q in Q:
    b = []
    for d in SZ:
        for m in M:
            t = gt(m, q, d)
            b.append(f"{q} & {M[m]} & {ds(d)} & {fm(t['lectura_MB_mediana'],1)} & {fm(t['escritura_MB_mediana'],1)} & {fm(t['escritura_MB_min'],1)}--{fm(t['escritura_MB_max'],1)}\\\\")
    F.append((q, b))
tabla("tabla_microsd.tex", r"Consulta & Motor & Docs & Lectura MB (med.) & Escritura MB (med.) & Escritura mín--máx", "llrrrr", F)
# reposo vs carga
tmax = max(float(r["tmax_max"]) for r in th); memmin = min(float(r["mem_disp_min_mb_min"]) for r in rows)
cp = [float(r["cpu_media_pct_mediana"]) for r in rows]
c = lambda x, nd=1: f"{x:.{nd}f}".replace(".", ",")
(out/"tabla_reposo_carga.tex").write_text("\n".join([r"\begin{tabular}{lrr}\toprule", r"Variable & Reposo (600 s, sin motores) & Bajo carga (corridas finales)\\\midrule",
    "Temperatura (°C) & 38,6--41,3 & máx. " + c(tmax) + r"\\", "CPU ocupada media (\\%) & 2,2 & " + c(min(cp)) + "--" + c(max(cp)) + r"\\",
    "RAM disponible (MB) & 267--274 & mín. " + c(memmin, 0) + r"\\", r"\textit{throttling} & 0x0 & sin eventos\\",
    "Margen al límite de 85 °C & $\\approx$44 & $\\approx$" + c(85 - tmax, 0) + r"\\", r"\bottomrule\end{tabular}"]), encoding="utf-8")
# figuras
ser = [("mongodb", "Q1", "o-"), ("postgresql_jsonb", "Q1", "s-"), ("mongodb", "Q2", "o--"), ("postgresql_jsonb", "Q2", "s--")]
fig, ax = plt.subplots(1, 2, figsize=(8, 3.2))
for i, q in enumerate(Q):
    for m, mk in (("mongodb", "o-"), ("postgresql_jsonb", "s--")):
        ys = [float(get(m, q, d)["p95_ms_mediana"]) for d in SZ]
        lo = [y - float(get(m, q, d)["p95_ms_min"]) for y, d in zip(ys, SZ)]; hi = [float(get(m, q, d)["p95_ms_max"]) - y for y, d in zip(ys, SZ)]
        ax[i].errorbar(SZ, ys, yerr=[lo, hi], fmt=mk, capsize=3, label=M[m])
    ax[i].set_xscale("log"); ax[i].set_yscale("log"); ax[i].set_title(q); ax[i].set_xlabel("documentos"); ax[i].set_ylabel("p95 (ms)"); ax[i].set_xticks(SZ); ax[i].set_xticklabels(["1k", "5k", "10k", "25k", "50k"]); ax[i].legend()
plt.tight_layout(); plt.savefig(out/"fig_p95.pdf"); plt.close()
fig, ax = plt.subplots(1, 2, figsize=(8, 3.2))
for m, q, mk in ser:
    ax[0].plot(SZ, [max(float(gt(m, q, d)["escritura_MB_mediana"]), 0.1) for d in SZ], mk, label=f"{M[m]} {q}")
    ax[1].plot(SZ, [float(gt(m, q, d)["dT_mediana"]) for d in SZ], mk, label=f"{M[m]} {q}")
ax[0].set_yscale("log"); ax[0].set_ylabel("escritura a la microSD (MB/corrida)"); ax[1].set_ylabel("calentamiento en la corrida (°C)")
for a in ax: a.set_xscale("log"); a.set_xlabel("documentos"); a.set_xticks(SZ); a.set_xticklabels(["1k", "5k", "10k", "25k", "50k"])
ax[0].legend(fontsize=7)
plt.tight_layout(); plt.savefig(out/"fig_comp.pdf"); plt.close()
print("ok", len(rows), "celdas; tmax", tmax, "memmin", memmin)
