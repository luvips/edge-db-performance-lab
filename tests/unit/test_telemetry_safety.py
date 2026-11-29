import shutil
import threading
import time
from pathlib import Path

from edgebench import safety, telemetry

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "telemetry_SINTETICA.csv"


def test_resumen_calculado_a_mano():
    r, na = telemetry.summarize(FIX)
    # CPU: tramo 1 = 100*(1-50/100)=50 ; tramo 2 = 50 -> media 50, máx 50. Frecuencia media (600+1000+1000)/3 MHz.
    assert r["temperature_max_c"] == 42.5 and r["cpu_frequency_mean_mhz"] == round((600 + 1000 + 1000) / 3, 3)
    assert r["cpu_percent_mean"] == 50.0 and r["cpu_percent_max"] == 50.0
    assert r["available_memory_min_mb"] == round(190000 / 1024, 3) and r["rss_max_mb"] == 20.0
    assert r["io_read_bytes"] == 200 * 512 and r["io_write_bytes"] == 600 * 512
    assert r["throttling_flags"] == "first=0x0;last=0x0;or=0x10000"
    assert r["rebooted"] == "false" and r["kernel_version"] == "6.0.0-test" and r["os_version"] == "Test OS 1"
    assert na == {}


def test_reinicio_y_truncado(tmp_path):
    p = tmp_path / "t.csv"
    p.write_text(FIX.read_text().replace("boot_id=aaaa\n", "boot_id=bbbb\n").replace("os=Test_OS_1", "os=Test_OS_1"), encoding="utf-8")
    assert telemetry.summarize(p)[0]["rebooted"] == "true"
    p.write_text("\n".join(l for l in FIX.read_text().splitlines() if not l.startswith("# end")), encoding="utf-8")
    r, na = telemetry.summarize(p)
    assert r["rebooted"] == "" and "rebooted" in na


def test_latest_sample_ignora_linea_parcial(tmp_path):
    p = tmp_path / "t.csv"
    txt = "\n".join(l for l in FIX.read_text().splitlines() if not l.startswith("# end"))
    p.write_text(txt + "\n3,t3,4.0,50.", encoding="utf-8")  # última línea cortada
    assert telemetry.latest_sample(p)["seq"] == "2"


LIM = safety.Limits(max_temp_c=70.0, stale_after_s=10.0)


def test_limites():
    base = {"temp_c": "40.0", "throttled": "0x0"}
    assert safety.check_sample(base, LIM, age_s=1) == ""
    assert "temperatura" in safety.check_sample({**base, "temp_c": "70.0"}, LIM)
    assert "bajo voltaje" in safety.check_sample({**base, "throttled": "0x1"}, LIM)
    assert safety.check_sample({**base, "throttled": "0x50000"}, LIM) == ""      # solo bits históricos: no detiene
    assert "sin avance" in safety.check_sample(base, LIM, age_s=11)
    assert safety.check_sample({**base, "throttled": "xx"}, LIM)                  # ilegible -> se detiene


def test_monitor_detiene(tmp_path):
    p = tmp_path / "t.csv"
    shutil.copy(FIX, p)
    text = p.read_text().replace("42.5", "75.0")
    p.write_text(text, encoding="utf-8")
    stop = threading.Event()
    m = safety.Monitor(p, LIM, stop, poll_s=0.05)
    m.start()
    assert stop.wait(2) and "temperatura" in m.reason
    m.finish()
