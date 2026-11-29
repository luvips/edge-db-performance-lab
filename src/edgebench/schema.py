"""Contrato CSV del protocolo EDGE-DB v1.3 (anexo A). Los nombres no se reemplazan; solo se amplían."""

RUN_COLUMNS = [
    "run_id", "timestamp_start", "device_id", "thermal_condition", "os_version", "kernel_version", "engine",
    "engine_version", "dataset_id", "dataset_hash", "document_count", "query_id", "concurrency", "run_number",
    "throughput_qps", "latency_p50_ms", "latency_p95_ms", "latency_p99_ms", "cpu_percent_mean", "cpu_percent_max",
    "rss_max_mb", "available_memory_min_mb", "io_read_bytes", "io_write_bytes", "temperature_max_c",
    "cpu_frequency_mean_mhz", "throttling_flags", "power_w_mean", "energy_wh", "energy_j_per_1000_docs",
    "error_count", "oom_killed", "rebooted", "result_validation", "status",
]
# Ampliaciones documentadas (R-046: un valor ausente es vacío + motivo, nunca cero inventado).
EXTRA_COLUMNS = ["ops_in_window", "ops_total", "window_s", "config_hash", "git_commit", "boot_id", "status_reason", "na_reasons"]
ALL_RUN_COLUMNS = RUN_COLUMNS + EXTRA_COLUMNS

OPERATION_COLUMNS = ["op_idx", "client", "phase", "start_ns", "end_ns", "latency_ms", "ok", "rows", "in_window", "error"]
STATUSES = ("completed", "interrupted", "failed")
