import csv
import json
import threading
import time
from pathlib import Path

import pytest

from edgebench import experiment, safety, schema, ssh
from edgebench.queries import Q2Params
from edgebench.runner import RunConfig, run_closed_loop

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "telemetry_SINTETICA.csv"
REPO = Path(__file__).resolve().parents[2]


class FakeEngine:
    def close(self): pass


def test_carga_cerrada_fases_y_primer_resultado():
    r = run_closed_loop(FakeEngine, lambda e: [1, 2, 3], RunConfig(2, 0.05, 0.2, 0.05))
    phases = {o.phase for o in r.ops}
    assert {"warmup", "measure", "cooldown"} <= phases
    assert all(o.ok and o.rows == 3 for o in r.ops) and len(r.first_results) == 2
    assert r.window_end_ns - r.window_start_ns >= 0.2e9 and not r.stopped_early
    assert sum(1 for o in r.ops if o.client == 0) > 0 and sum(1 for o in r.ops if o.client == 1) > 0


def test_errores_se_registran_no_se_ocultan():
    def bad(e): raise RuntimeError("timeout simulado")
    r = run_closed_loop(FakeEngine, bad, RunConfig(1, 0.02, 0.1, 0.02))
    assert r.ops and all(not o.ok and "timeout simulado" in o.error for o in r.ops) and r.first_results == []


def test_conexion_fallida_queda_registrada():
    def no_conn(): raise OSError("sin ruta")
    r = run_closed_loop(no_conn, lambda e: [], RunConfig(1, 0.02, 0.05, 0.0))
    assert r.ops and "connect: OSError" in r.ops[0].error


def test_parada_anticipada():
    stop = threading.Event()
    threading.Timer(0.1, stop.set).start()
    t0 = time.monotonic()
    r = run_closed_loop(FakeEngine, lambda e: [1], RunConfig(1, 0.05, 5.0, 5.0), stop=stop, stop_reason=lambda: "motivo")
    assert time.monotonic() - t0 < 2 and r.stopped_early == "motivo"


def test_require_limits():
    with pytest.raises(experiment.ConfigError) as e:
        experiment.require_limits({"run": {"clients": 1}, "limits": {}})
    assert "warmup_s" in str(e.value) and "max_temp_c" in str(e.value)
    cfg, lim = experiment.require_limits({"run": {"clients": 1, "warmup_s": 1, "measure_s": 2, "cooldown_s": 3},
                                          "limits": {"max_temp_c": 70, "stale_after_s": 10}})
    assert cfg.measure_s == 2.0 and lim.max_temp_c == 70.0


class FakeCollector:
    """Sustituye al proceso SSH: escribe la telemetría SINTÉTICA del fixture (sin tocar ninguna Pi)."""
    hot = False

    def __init__(self, target, script, out, duration_s, proc):
        self.out = out

    def start(self):
        txt = FIX.read_text()
        self.out.write_text(txt.replace("42.5", "80.0") if FakeCollector.hot else txt, encoding="utf-8")

    def stop(self): pass


def _spec():
    return experiment.RunSpec("mongodb", "x.y", "mongod", "Q2", Q2Params("a", "b"), 1000, "ds", "hash", 1, 1, "UNIDAD-TEST")


def _go(tmp_path, hot, validator):
    FakeCollector.hot = hot
    return experiment.execute_run(_spec(), RunConfig(1, 0.05, 0.3, 0.05), safety.Limits(70.0, 30.0), engine_factory=FakeEngine,
                                  query=lambda e: [("o", 1)], validator=validator, target=ssh.Target("192.0.2.1"), repo=REPO,
                                  raw_dir=tmp_path, collector_cls=FakeCollector, oom=lambda t, s: (0, ""), monitor_poll_s=0.05, settle_s=0)


def test_corrida_completa_simulada(tmp_path):
    row = _go(tmp_path, False, lambda r: True)
    assert row["status"] == "completed" and row["result_validation"] == "pass" and row["oom_killed"] == "false"
    assert set(row) == set(schema.ALL_RUN_COLUMNS)
    assert row["thermal_condition"] == "no_heatsink" and row["temperature_max_c"] == 42.5 and row["rebooted"] == "false"
    assert row["power_w_mean"] == "" and "power_w_mean" in json.loads(row["na_reasons"])   # no se inventa energía (R-049)
    assert float(row["throughput_qps"]) > 0
    d = tmp_path / "runs" / row["run_id"]
    assert (d / "operations.csv").exists() and (d / "telemetry.csv").exists() and (d / "run.json").exists()
    assert list(csv.DictReader(open(tmp_path / "runs.csv", encoding="utf-8")))[0]["run_id"] == row["run_id"]


def test_validacion_fallida_se_registra(tmp_path):
    assert _go(tmp_path, False, lambda r: False)["result_validation"] == "fail"


def test_temperatura_interrumpe_y_conserva_evidencia(tmp_path):
    row = _go(tmp_path, True, lambda r: True)
    assert row["status"] == "interrupted" and "temperatura" in row["status_reason"]
    assert (tmp_path / "runs" / row["run_id"] / "operations.csv").exists()


def test_nunca_reutiliza_corrida(tmp_path, monkeypatch):
    monkeypatch.setattr("edgebench.evidence.utc_stamp", lambda: "FIJO")
    _go(tmp_path, False, lambda r: True)
    with pytest.raises(FileExistsError):
        _go(tmp_path, False, lambda r: True)


def test_cli_feasibility_after_restart_no_recarga(tmp_path, monkeypatch):
    """Con un motor falso: tras reiniciar NO se llama a reset/load y se registra la fase."""
    import argparse
    from edgebench import cli, engines, queries as q
    calls = []

    class Eng:
        name = "fake"
        def version(self): return "0"
        def count(self): return 3
        def reset(self): calls.append("reset")
        def load(self, it): calls.append("load")

    monkeypatch.setattr(engines, "connect", lambda *a, **k: Eng())
    monkeypatch.setattr(cli, "_reference", lambda *a, **k: ([], []))
    monkeypatch.setattr(cli, "_q2", lambda cfg: q.Q2Params("a", "b"))
    monkeypatch.setattr(cli, "_check", lambda *a, **k: {"q1": type("R", (), {"__bool__": lambda s: True, "errors": []})(),
                                                          "q2": type("R", (), {"__bool__": lambda s: True, "errors": []})()})
    args = argparse.Namespace(engine="mongo", size=3, confirm_reset=False, after_restart=True, expect_version=None)
    assert cli.cmd_feasibility(args, tmp_path, {}) == 0 and calls == []
    assert "after_restart" in (tmp_path / "results" / "raw" / "feasibility.csv").read_text()


def test_feasibility_version_inesperada_no_carga_nada(tmp_path, monkeypatch):
    import argparse
    from edgebench import cli, engines
    calls = []

    class Eng:
        name = "fake"
        def version(self): return "8.2.6"
        def reset(self): calls.append("reset")

    monkeypatch.setattr(engines, "connect", lambda *a, **k: Eng())
    args = argparse.Namespace(engine="mongo", size=3, confirm_reset=True, after_restart=False, expect_version="7.3.4")
    assert cli.cmd_feasibility(args, tmp_path, {}) == 1 and calls == []
    assert "versión inesperada" in (tmp_path / "results" / "raw" / "feasibility.csv").read_text(encoding="utf-8")
