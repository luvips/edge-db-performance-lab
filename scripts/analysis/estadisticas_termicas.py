"""Estadisticas termicas y de E/S por celda (protocolo FINAL), desde results/raw/runs.csv y la telemetria de cada corrida.
Salida: results/analysis/termico_microsd.csv. No inventa datos."""
import csv, json, pathlib, statistics as st, collections
root = pathlib.Path(__file__).resolve().parents[2]
runs = [r for r in csv.DictReader(open(root/"results/raw/runs.csv", encoding="utf-8"))
        if r["status"] == "completed" and r["result_validation"].startswith("pass")]
cells = collections.defaultdict(list)
muestras = 0
for r in runs:
    d = root/"results/raw/runs"/r["run_id"]
    try:
        cool = json.loads((d/"run.json").read_text(encoding="utf-8")).get("run_config", {}).get("cooldown_s")
    except Exception:
        continue
    if cool != 10: continue
    temps = []
    tel = d/"telemetry.csv"
    if tel.exists():
        for line in tel.read_text(encoding="utf-8").splitlines():
            if line.startswith("#") or line.startswith("seq"): continue
            p = line.split(",")
            try: temps.append(float(p[3])); muestras += 1
            except Exception: pass
    t0 = temps[0] if temps else None
    cells[(r["engine"].split("_")[0], r["query_id"], int(r["document_count"]))].append(dict(
        t0=t0, tmax=float(r["temperature_max_c"]), dT=(float(r["temperature_max_c"]) - t0) if t0 is not None else None,
        rd=float(r["io_read_bytes"]) / 1e6, wr=float(r["io_write_bytes"]) / 1e6, thr=r["throttling_flags"]))
out = root/"results/analysis/termico_microsd.csv"
with open(out, "w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["motor", "consulta", "documentos", "n", "t_inicio_min", "t_inicio_max", "tmax_mediana", "tmax_max", "dT_mediana", "dT_min", "dT_max", "lectura_MB_mediana", "escritura_MB_mediana", "escritura_MB_min", "escritura_MB_max"])
    for k in sorted(cells, key=lambda k: (k[1], k[2], k[0])):
        c = cells[k]; dts = [x["dT"] for x in c if x["dT"] is not None]; t0s = [x["t0"] for x in c if x["t0"] is not None]
        w.writerow([k[0], k[1], k[2], len(c), min(t0s), max(t0s), f"{st.median(x['tmax'] for x in c):.1f}", max(x["tmax"] for x in c),
                    f"{st.median(dts):.1f}", f"{min(dts):.1f}", f"{max(dts):.1f}", f"{st.median(x['rd'] for x in c):.2f}",
                    f"{st.median(x['wr'] for x in c):.2f}", f"{min(x['wr'] for x in c):.2f}", f"{max(x['wr'] for x in c):.2f}"])
thr = collections.Counter(x["thr"] for c in cells.values() for x in c)
print("corridas", sum(len(c) for c in cells.values()), "muestras de telemetria", muestras, "throttling", dict(thr))
print("t_inicio", min(x["t0"] for c in cells.values() for x in c if x["t0"]), max(x["t0"] for c in cells.values() for x in c if x["t0"]))
