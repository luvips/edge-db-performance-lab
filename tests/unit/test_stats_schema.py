from edgebench import schema, stats
from edgebench.stats import Op

ANEXO_A = ("run_id,timestamp_start,device_id,thermal_condition,os_version,kernel_version,engine,engine_version,dataset_id,dataset_hash,"
           "document_count,query_id,concurrency,run_number,throughput_qps,latency_p50_ms,latency_p95_ms,latency_p99_ms,cpu_percent_mean,"
           "cpu_percent_max,rss_max_mb,available_memory_min_mb,io_read_bytes,io_write_bytes,temperature_max_c,cpu_frequency_mean_mhz,"
           "throttling_flags,power_w_mean,energy_wh,energy_j_per_1000_docs,error_count,oom_killed,rebooted,result_validation,status")


def test_columnas_del_protocolo_intactas():
    assert ",".join(schema.RUN_COLUMNS) == ANEXO_A and len(schema.RUN_COLUMNS) == 35
    assert schema.ALL_RUN_COLUMNS[:35] == schema.RUN_COLUMNS


def test_percentil_lineal():
    v = [1.0, 2.0, 3.0, 4.0, 5.0]
    assert stats.percentile(v, 50) == 3.0
    assert abs(stats.percentile(v, 95) - 4.8) < 1e-12 and abs(stats.percentile(v, 99) - 4.96) < 1e-12
    assert stats.percentile([7.0], 99) == 7.0 and stats.percentile([], 50) is None


def test_ventana():
    s = 10**9
    ops = [Op(0, 0, "warmup", 0, s // 2, True, 1),                       # antes de la ventana
           Op(1, 0, "measure", 2 * s, 2 * s + 100_000_000, True, 1),     # 100 ms
           Op(2, 0, "measure", 3 * s, 3 * s + 200_000_000, True, 1),     # 200 ms
           Op(3, 0, "measure", 4 * s, 4 * s + 300_000_000, True, 1),     # 300 ms
           Op(4, 0, "measure", 5 * s, 5 * s + 1, False, 0, "boom"),      # fallo dentro
           Op(5, 0, "measure", 11 * s - 10**8, 11 * s + 10**8, True, 1)] # cruza el final
    r = stats.summarize_window(ops, s, 11 * s)
    assert r["window_s"] == 10 and r["ops_in_window"] == 3 and r["ops_total"] == 6
    assert abs(r["throughput_qps"] - 0.3) < 1e-12 and r["latency_p50_ms"] == 200.0
    assert r["error_count"] == 1
