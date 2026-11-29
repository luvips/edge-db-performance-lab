from pathlib import Path

from edgebench import telemetry
from edgebench.ui import model

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "telemetry_SINTETICA.csv"


def rows():
    return telemetry.read_samples(FIX)


def test_snapshot_calculado_a_mano():
    s = model.snapshot(rows())
    # cpu: tramo 2 = 100*(1-50/100)=50 ; io: 100 sectores*512/1024/1 s = 50 KB/s lectura, 300 -> 150 KB/s escritura
    assert s.seq == 2 and s.temp_c == 41.0 and s.clock_mhz == 1000.0 and s.throttled == 0
    assert s.cpu_pct == 50.0 and s.io_read_kbs == 50.0 and s.io_write_kbs == 150.0
    assert round(s.mem_available_mb, 3) == round(195000 / 1024, 3) and s.engine == "activo (15 MB RSS)"


def test_sin_muestras_y_una_sola_muestra_no_inventan():
    assert model.snapshot([]) is None
    s = model.snapshot(rows()[:1])
    assert s.cpu_pct is None and s.io_read_kbs is None and s.io_write_kbs is None  # sin tramo previo: ausente, no 0


def test_valores_ausentes_son_none():
    r = rows()
    r[-1]["temp_c"], r[-1]["throttled"], r[-1]["engine_rss_kb"] = "", "", ""
    s = model.snapshot(r)
    assert s.temp_c is None and s.throttled is None and s.engine == "no indicado"
    assert model.decode_throttled(None) == {"now": None, "history": None}


def test_motor_sin_proceso():
    r = rows()
    r[-1]["engine_rss_kb"] = "0"
    assert model.snapshot(r).engine == "sin proceso del motor"


def test_throttled_bits():
    d = model.decode_throttled(0x50005)  # bits 0,2 actuales y 16,18 historicos
    assert d["now"] == ["bajo voltaje de entrada", "limitacion activa (throttled)"] and len(d["history"]) == 2
    assert model.decode_throttled(0x10000)["now"] == [] and model.decode_throttled(0)["history"] == []


def test_reinicio_por_uptime():
    r = rows()
    assert model.rebooted(r) is False
    r[-1]["uptime_s"] = "0.5"
    assert model.rebooted(r) is True


def test_frescura_usa_reloj_local_no_marcas_de_tiempo():
    f = model.Freshness()
    assert f.age(10.0) is None
    f.update(("a", 1), 10.0)
    assert f.age(12.5) == 2.5
    f.update(("a", 1), 14.0)  # misma muestra: la edad sigue creciendo
    assert f.age(15.0) == 5.0
    f.update(("b", 2), 15.0)  # muestra nueva: se reinicia
    assert f.age(15.5) == 0.5


def test_historial_y_filesource(tmp_path):
    assert model.history(rows(), n=2) == [42.5, 41.0]
    p = tmp_path / "t.csv"
    p.write_text(FIX.read_text(), encoding="utf-8")
    src = model.FileSource(p)
    assert len(src.rows()) == 3 and src.error is None
    assert model.FileSource(tmp_path / "no_existe.csv").rows() == []
