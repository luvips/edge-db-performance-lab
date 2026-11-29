"""Resumen de corridas medidas (solo lectura de results/raw/runs.csv y results/raw/runs/*/run.json).
No inventa nada: agrupa por protocolo (cooldown_s en run.json: 120 = PILOTO sin reposo, 10 = protocolo corregido FINAL),
motor, consulta y tamano; solo cuenta corridas 'completed' con validacion 'pass'; muestra n, media y rango (min-max) por celda.
Con n=3 NO se calculan intervalos de confianza. Salida: results/analysis/resumen_corridas.csv y .md
Uso: python scripts/analysis/resumen_corridas.py [--repo RUTA]"""
import argparse
import csv
import json
import statistics as st
from pathlib import Path

COLS = [("throughput_qps", "qps"), ("latency_p50_ms", "p50_ms"), ("latency_p95_ms", "p95_ms"), ("latency_p99_ms", "p99_ms"),
        ("ops_in_window", "ops_ventana"), ("temperature_max_c", "temp_max_c"), ("cpu_percent_mean", "cpu_media_pct"),
        ("available_memory_min_mb", "mem_disp_min_mb"), ("rss_max_mb", "rss_max_mb"), ("io_write_bytes", "escritura_bytes")]


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def iqr(v):
    """Rango intercuartilico (cuartiles por interpolacion lineal, metodo 'inclusive'). Con n pequeno es solo descriptivo."""
    q = st.quantiles(sorted(v), n=4, method="inclusive")
    return q[2] - q[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    a = ap.parse_args()
    raw = a.repo / "results" / "raw"
    rows = list(csv.DictReader(open(raw / "runs.csv", encoding="utf-8-sig")))
    cells, excluidas = {}, []
    for r in rows:
        cfgf = raw / "runs" / r["run_id"] / "run.json"
        cool = None
        if cfgf.exists():
            cool = json.loads(cfgf.read_text(encoding="utf-8")).get("run_config", {}).get("cooldown_s")
        proto = "PILOTO (cooldown 120 s, sin reposo)" if cool == 120 else ("FINAL (cooldown 10 s + reposo)" if cool == 10 else f"otro (cooldown {cool})")
        if r["status"] != "completed" or r["result_validation"] != "pass":
            excluidas.append((r["run_id"], r["status"], r["status_reason"], r["result_validation"]))
            continue
        cells.setdefault((proto, r["engine"], r["engine_version"], r["query_id"], int(r["document_count"])), []).append(r)
    out_rows = []
    for k in sorted(cells):
        rs = cells[k]
        d = {"protocolo": k[0], "motor": k[1], "version": k[2], "consulta": k[3], "documentos": k[4], "n": len(rs)}
        for src, name in COLS:
            v = [x for x in (num(r.get(src)) for r in rs) if x is not None]
            d[name + "_mediana"] = round(st.median(v), 3) if v else ""
            d[name + "_iqr"] = round(iqr(v), 3) if len(v) >= 2 else ""
            d[name + "_media"] = round(st.mean(v), 3) if v else ""
            d[name + "_min"] = round(min(v), 3) if v else ""
            d[name + "_max"] = round(max(v), 3) if v else ""
        out_rows.append(d)
    od = a.repo / "results" / "analysis"
    od.mkdir(parents=True, exist_ok=True)
    if out_rows:
        with open(od / "resumen_corridas.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(out_rows[0].keys()))
            w.writeheader()
            w.writerows(out_rows)
    md = ["# Resumen de corridas medidas", "", "Generado por scripts/analysis/resumen_corridas.py desde results/raw/runs.csv. Solo corridas completed con validacion pass.",
          "n = repeticiones validas. Se reporta mediana y rango intercuartilico [IQR] (como pide el playbook) mas min-max; con n pequeno el IQR es solo descriptivo y NO hay intervalos de confianza. ops_ventana = operaciones dentro de la ventana de medicion (p99 poco fiable con pocas).", ""]
    for proto in sorted({d["protocolo"] for d in out_rows}):
        md += [f"## {proto}", "", "| Motor | Consulta | Docs | n | qps mediana [IQR] | p50 ms mediana | p95 ms mediana [IQR] (min-max) | ops/ventana | temp max C | CPU media % | RAM disp. min MB |", "|---|---|---|---|---|---|---|---|---|---|---|"]
        for d in out_rows:
            if d["protocolo"] == proto:
                md.append(f"| {d['motor']} {d['version']} | {d['consulta']} | {d['documentos']} | {d['n']} | {d['qps_mediana']} [{d['qps_iqr']}] | {d['p50_ms_mediana']} | "
                          f"{d['p95_ms_mediana']} [{d['p95_ms_iqr']}] ({d['p95_ms_min']}-{d['p95_ms_max']}) | {d['ops_ventana_media']} | {d['temp_max_c_max']} | {d['cpu_media_pct_media']} | {d['mem_disp_min_mb_min']} |")
        md.append("")
    md += ["## Corridas excluidas (no completed o validacion no pass)", ""] + ([f"- {e}" for e in excluidas] or ["- ninguna"]) + [""]
    (od / "resumen_corridas.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


main()
