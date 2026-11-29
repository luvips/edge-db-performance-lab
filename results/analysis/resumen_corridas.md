# Resumen de corridas medidas

Generado por scripts/analysis/resumen_corridas.py desde results/raw/runs.csv. Solo corridas completed con validacion pass.
n = repeticiones validas. Se reporta mediana y rango intercuartilico [IQR] (como pide el playbook) mas min-max; con n pequeno el IQR es solo descriptivo y NO hay intervalos de confianza. ops_ventana = operaciones dentro de la ventana de medicion (p99 poco fiable con pocas).

## FINAL (cooldown 10 s + reposo)

| Motor | Consulta | Docs | n | qps mediana [IQR] | p50 ms mediana | p95 ms mediana [IQR] (min-max) | ops/ventana | temp max C | CPU media % | RAM disp. min MB |
|---|---|---|---|---|---|---|---|---|---|---|
| mongodb 7.3.4 | Q1 | 10000 | 5 | 1.533 [0.017] | 642.624 | 673.441 [14.971] (653.431-678.526) | 91.8 | 51.5 | 28.998 | 134.93 |
| mongodb 7.3.4 | Q1 | 50000 | 3 | 0.313 [0.0] | 3143.291 | 3172.852 [7.261] (3159.965-3174.486) | 47.0 | 52.6 | 28.557 | 140.035 |
| mongodb 7.3.4 | Q2 | 10000 | 5 | 5.933 [0.35] | 161.738 | 205.035 [37.542] (198.646-270.682) | 349.0 | 50.5 | 23.829 | 135.863 |
| mongodb 7.3.4 | Q2 | 50000 | 3 | 1.833 [0.043] | 529.166 | 649.076 [37.487] (616.612-691.585) | 271.333 | 52.6 | 25.918 | 137.918 |
| postgresql_jsonb 17.12 (Debian 17.12-0+deb13u1) | Q1 | 5000 | 3 | 3.166 [0.017] | 312.065 | 330.245 [6.987] (329.32-343.294) | 190.0 | 50.5 | 26.515 | 213.051 |
| postgresql_jsonb 17.12 (Debian 17.12-0+deb13u1) | Q1 | 10000 | 5 | 1.6 [0.017] | 610.52 | 640.944 [7.133] (633.599-672.847) | 96.4 | 52.1 | 31.722 | 224.141 |
| postgresql_jsonb 17.12 (Debian 17.12-0+deb13u1) | Q1 | 25000 | 3 | 0.608 [0.004] | 1608.522 | 1653.304 [2.944] (1651.261-1657.149) | 72.667 | 53.7 | 34.852 | 179.277 |
| postgresql_jsonb 17.12 (Debian 17.12-0+deb13u1) | Q1 | 50000 | 5 | 0.273 [0.007] | 3282.81 | 4639.876 [370.877] (3986.753-4752.541) | 41.4 | 55.3 | 32.65 | 175.191 |
| postgresql_jsonb 17.12 (Debian 17.12-0+deb13u1) | Q2 | 5000 | 3 | 11.1 [0.15] | 88.953 | 117.94 [2.074] (115.718-119.865) | 670.667 | 48.9 | 18.918 | 213.055 |
| postgresql_jsonb 17.12 (Debian 17.12-0+deb13u1) | Q2 | 10000 | 5 | 7.583 [0.017] | 126.885 | 159.883 [11.864] (146.152-186.236) | 453.2 | 49.9 | 22.888 | 231.617 |
| postgresql_jsonb 17.12 (Debian 17.12-0+deb13u1) | Q2 | 25000 | 3 | 3.992 [0.021] | 246.773 | 279.051 [2.22] (276.785-281.224) | 478.0 | 51.0 | 25.964 | 213.703 |
| postgresql_jsonb 17.12 (Debian 17.12-0+deb13u1) | Q2 | 50000 | 3 | 2.26 [0.013] | 438.191 | 473.797 [6.304] (465.387-477.995) | 339.0 | 51.5 | 27.453 | 215.527 |

## PILOTO (cooldown 120 s, sin reposo)

| Motor | Consulta | Docs | n | qps mediana [IQR] | p50 ms mediana | p95 ms mediana [IQR] (min-max) | ops/ventana | temp max C | CPU media % | RAM disp. min MB |
|---|---|---|---|---|---|---|---|---|---|---|
| mongodb 7.3.4 | Q1 | 10000 | 3 | 1.533 [0.0] | 642.443 | 662.923 [7.86] (657.279-672.999) | 92.0 | 54.2 | 29.853 | 183.492 |
| mongodb 7.3.4 | Q2 | 10000 | 3 | 5.667 [0.042] | 163.583 | 233.663 [7.705] (220.676-236.085) | 341.667 | 53.7 | 24.448 | 182.004 |

## Corridas excluidas (no completed o validacion no pass)

- ninguna
