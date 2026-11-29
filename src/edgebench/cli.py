from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import sys
from pathlib import Path

from . import dataset, engines, evidence, experiment, queries, ssh, validate


def _repo(arg) -> Path:
    p = (arg or Path.cwd()).resolve()
    for d in [p, *p.parents]:
        if (d / "pyproject.toml").exists() and (d / "src" / "edgebench").exists():
            return d
    raise SystemExit("no se encontró el repositorio; usa --repo")


def _cfg(repo: Path, path: Path | None) -> dict:
    return json.loads((path or repo / "configs" / "experiment.json").read_text(encoding="utf-8"))


def _q2(cfg: dict) -> queries.Q2Params:
    q = cfg["q2"]
    return queries.Q2Params(q["start"], q["end"], q["status"], int(q["limit"]))


def _manifest(repo: Path, cfg: dict) -> dict:
    return json.loads((repo / cfg["dataset"]["manifest"]).read_text(encoding="utf-8"))


def _append(path: Path, row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.exists()
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(row))
        if new:
            w.writeheader()
        w.writerow(row)


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _reference(repo, cfg, size):
    docs = list(dataset.iter_docs(repo / cfg["dataset"]["file"], size))
    return queries.ref_q1(docs), queries.ref_q2(docs, _q2(cfg))


def _check(eng, ref1, ref2, p) -> dict:
    v1, v2 = validate.compare_q1(ref1, eng.q1()), validate.compare_q2(ref2, eng.q2(p), p.limit)
    return {"q1": v1, "q2": v2}


def cmd_dataset(a, repo, cfg):
    d = cfg["dataset"]
    path, man = repo / d["file"], repo / d["manifest"]
    if a.action == "generate":
        m = dataset.build(path, a.seed or d["seed"], a.documents or d["documents"], tuple(d["sizes"]))
        man.write_text(json.dumps(m, indent=2), encoding="utf-8")
        print(f"generado {path.name}: {m['documents']} docs, {m['items']} ítems, sha256={m['sha256'][:16]}…")
    else:
        problems = dataset.verify(path, json.loads(man.read_text(encoding="utf-8")))
        print("OK: hashes coinciden" if not problems else "DISCREPANCIAS: " + "; ".join(problems))
        return 0 if not problems else 1
    return 0


def _endpoint(key: str) -> str:
    """Host:puerto del motor al que se conecta el cliente (sin usuario/contraseña), para registrar DÓNDE se probó."""
    import os
    from urllib.parse import urlsplit
    raw = os.environ.get("EDGEBENCH_PG_DSN" if key == "postgres" else "EDGEBENCH_MONGO_URI", "")
    u = urlsplit(raw)
    return f"{u.hostname}:{u.port}" if u.hostname else "(variable de entorno no definida)"


def _load(a, repo, cfg):
    if not a.confirm_reset:
        raise SystemExit("esto BORRA y recrea la tabla/colección de datos del motor; añade --confirm-reset")
    m = _manifest(repo, cfg)
    pref = m["prefixes"][str(a.size)]
    eng = engines.connect(a.engine)
    eng.reset()
    n = eng.load(dataset.iter_lines(repo / cfg["dataset"]["file"], a.size))
    got = eng.count()
    st = eng.storage_bytes()
    _append(repo / "results" / "raw" / "loads.csv", {"utc": _now(), "engine": eng.name, "engine_version": eng.version(),
            "endpoint": _endpoint(a.engine), "dataset_id": m["dataset_id"], "dataset_prefix_sha256": pref["sha256"], "documents": a.size, "items": pref["items"],
            "logical_json_bytes": pref["logical_bytes"], "loaded": n, "counted": got, **{f"stored_{k}": v for k, v in st.items()}})
    print(f"cargados {n}, contados {got}, almacenado {st}")
    return eng, got == a.size


def cmd_engine(a, repo, cfg):
    if a.action == "load":
        eng, ok = _load(a, repo, cfg)
        return 0 if ok else 1
    eng = engines.connect(a.engine)
    ref1, ref2 = _reference(repo, cfg, a.size)
    res = _check(eng, ref1, ref2, _q2(cfg))
    for k, v in res.items():
        print(k.upper(), "PASS" if v else "FAIL", *v.errors[:5])
    _append(repo / "results" / "raw" / "validations.csv", {"utc": _now(), "engine": eng.name, "engine_version": eng.version(), "documents": a.size,
            "q1": "PASS" if res["q1"] else "FAIL", "q2": "PASS" if res["q2"] else "FAIL", "q2_rows": len(ref2),
            "errors": " | ".join(res["q1"].errors[:3] + res["q2"].errors[:3])})
    return 0 if all(res.values()) else 1


def cmd_feasibility(a, repo, cfg):
    label, _ = engines.NAMES[a.engine]
    after = a.after_restart  # persistencia: SIN recargar; el motor ya se reinició y debe conservar los documentos
    row = {"utc": _now(), "phase": "after_restart" if after else "initial", "engine": label, "endpoint": _endpoint(a.engine), "engine_version": "",
           "documents": a.size, "connect": "FAIL", "load": "FAIL", "q1": "FAIL", "q2": "FAIL", "notes": ""}
    try:
        if a.expect_version:  # evita validar (y BORRAR) un motor equivocado, p. ej. uno local del PC en lugar de la Pi
            got = engines.connect(a.engine).version()
            if not str(got).startswith(a.expect_version):
                row.update(engine_version=got, connect="FAIL",
                           notes=f"versión inesperada: el motor reporta {got} y se esperaba {a.expect_version}; no se cargó nada")
                _append(repo / "results" / "raw" / "feasibility.csv", row)
                print(row)
                return 1
        if after:
            eng = engines.connect(a.engine)
            ok = eng.count() == a.size
            row.update(connect="PASS", engine_version=eng.version(), load="PASS" if ok else "FAIL")
            if not ok:
                row["notes"] = f"tras reiniciar hay {eng.count()} documentos y se esperaban {a.size}"
        else:
            eng, ok = _load(a, repo, cfg)
            row.update(connect="PASS", engine_version=eng.version(), load="PASS" if ok else "FAIL")
        res = _check(eng, *_reference(repo, cfg, a.size), _q2(cfg))
        row.update(q1="PASS" if res["q1"] else "FAIL", q2="PASS" if res["q2"] else "FAIL",
                   notes=" | ".join(res["q1"].errors[:2] + res["q2"].errors[:2]))
    except Exception as e:  # incompatibilidad = resultado de factibilidad válido (R-014): se registra, no se sustituye
        row["notes"] = f"{type(e).__name__}: {e}"[:300]
    _append(repo / "results" / "raw" / "feasibility.csv", row)
    print(row)
    return 0 if all(row[k] == "PASS" for k in ("connect", "load", "q1", "q2")) else 1


def cmd_run(a, repo, cfg):
    run_cfg, lim = experiment.require_limits({"run": {**cfg["run"], **{k: v for k, v in {"clients": a.clients, "warmup_s": a.warmup_s, "measure_s": a.measure_s, "cooldown_s": a.cooldown_s}.items() if v is not None}},
                                              "limits": {**cfg["limits"], **{k: v for k, v in {"max_temp_c": a.max_temp_c, "stale_after_s": a.stale_after_s}.items() if v is not None}}})
    d = cfg["device"]
    host = a.host or d.get("host")
    if not host:
        raise SystemExit("falta --host")
    target = ssh.Target(host, a.user or d.get("user", "edgelab"), a.port or d.get("port", 22))
    m = _manifest(repo, cfg)
    label, proc = engines.NAMES[a.engine]
    timeout = a.op_timeout_ms or cfg["run"].get("op_timeout_ms")
    if not timeout:
        raise SystemExit("falta definir el timeout por operación (--op-timeout-ms o run.op_timeout_ms, R-038)")
    probe = engines.connect(a.engine, timeout_ms=timeout)
    if probe.count() != a.size:  # R-037: verificar dataset antes de medir
        raise SystemExit(f"el motor tiene {probe.count()} documentos y se pidieron {a.size}: ejecute 'engine load'")
    p, ref1, ref2 = _q2(cfg), *_reference(repo, cfg, a.size)
    if a.query == "Q1":
        query, validator = (lambda e: e.q1()), (lambda r: bool(validate.compare_q1(ref1, r)))
        pre = validate.compare_q1(ref1, probe.q1())
    else:
        query, validator = (lambda e: e.q2(p)), (lambda r: bool(validate.compare_q2(ref2, r, p.limit)))
        pre = validate.compare_q2(ref2, probe.q2(p), p.limit)
    if not pre:  # R-034: resultados incorrectos no son corridas válidas
        raise SystemExit("la validación funcional previa FALLÓ; no se mide: " + "; ".join(pre.errors[:3]))
    spec = experiment.RunSpec(label, probe.version(), proc, a.query, p, a.size, m["dataset_id"], m["prefixes"][str(a.size)]["sha256"],
                              run_cfg.clients, a.run_number, a.device_id)
    probe.close()
    row = experiment.execute_run(spec, run_cfg, lim, engine_factory=lambda: engines.connect(a.engine, timeout_ms=timeout), query=query,
                                 validator=validator, target=target, repo=repo, raw_dir=repo / "results" / "raw")
    print(f"{row['run_id']}: {row['status']} {row['status_reason']} | qps={row['throughput_qps']} p95={row['latency_p95_ms']} validación={row['result_validation']}")
    return 0 if row["status"] == "completed" else 1


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="edgebench")
    ap.add_argument("--repo", type=Path)
    ap.add_argument("--config", type=Path)
    sub = ap.add_subparsers(dest="group", required=True)
    d = sub.add_parser("dataset"); d.add_argument("action", choices=["generate", "verify"]); d.add_argument("--seed", type=int); d.add_argument("--documents", type=int)
    e = sub.add_parser("engine"); e.add_argument("action", choices=["load", "validate"]); e.add_argument("--engine", choices=list(engines.NAMES), required=True)
    e.add_argument("--size", type=int, required=True); e.add_argument("--confirm-reset", action="store_true")
    f = sub.add_parser("feasibility"); f.add_argument("--engine", choices=list(engines.NAMES), required=True); f.add_argument("--size", type=int, default=1000); f.add_argument("--confirm-reset", action="store_true")
    f.add_argument("--expect-version", help="prefijo de versión que DEBE reportar el motor (p. ej. 7.3.4); si no coincide, no carga nada")
    f.add_argument("--after-restart", action="store_true", help="tras reiniciar el motor: no recarga; verifica conteo, Q1 y Q2 (persistencia)")
    r = sub.add_parser("run"); r.add_argument("--engine", choices=list(engines.NAMES), required=True); r.add_argument("--query", choices=["Q1", "Q2"], required=True)
    r.add_argument("--size", type=int, required=True); r.add_argument("--run-number", type=int, required=True); r.add_argument("--device-id", required=True)
    for k in ("clients",):
        r.add_argument(f"--{k}", type=int)
    for k in ("warmup-s", "measure-s", "cooldown-s", "max-temp-c", "stale-after-s"):
        r.add_argument(f"--{k}", type=float)
    r.add_argument("--op-timeout-ms", type=int); r.add_argument("--host"); r.add_argument("--user"); r.add_argument("--port", type=int)
    return ap


def main(argv: list[str] | None = None) -> int:
    a = build_parser().parse_args(argv)
    repo = _repo(a.repo)
    cfg = _cfg(repo, a.config)
    try:
        return {"dataset": cmd_dataset, "engine": cmd_engine, "feasibility": cmd_feasibility, "run": cmd_run}[a.group](a, repo, cfg)
    except (experiment.ConfigError, FileExistsError, RuntimeError, ValueError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
