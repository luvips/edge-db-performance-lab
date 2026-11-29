# Plan reducido por fecha limite de entrega (declarado ANTES de ver resultados de rendimiento)
Fecha: 2026-11-28 19:2x hora local. Entrega: 23:50 del mismo dia (lectura de la IA del "11:50 de hoy"; la estudiante debe confirmarla).
Motivo: el plan completo (5 tamanos x Q1/Q2 x >=5 repeticiones x 2 motores, ~9-10 h de Pi) no cabe en ~4.5 h. Es una DESVIACION del plan, y se declara en el reporte.

## Matriz reducida (1 cliente, un solo dispositivo)
- Tamanos: 10 000 y 50 000 documentos (no 1 000, 5 000 ni 25 000).
- Consultas: Q1 y Q2.
- Repeticiones: 3 por celda (no >=5). Con n=3 NO se afirman intervalos de confianza ni diferencias finas; solo tendencias y ordenes de magnitud, con la dispersion visible.
- Motores: MongoDB candidato B (7.3.4 alpha, de tercero) y PostgreSQL 17.12 JSONB, secuenciales, sin estar instalados a la vez.
- Parametros: los aceptados el 2026-11-28 19:05 (warmup 30 s, measure 60 s, cooldown 120 s, max_temp_c 75, stale_after_s 10); op_timeout_ms de piloto 10000.

## Regla sobre el piloto (fijada de antemano)
Las 3 repeticiones de Q1 y de Q2 a 10 000 documentos con MongoDB cuentan como las repeticiones FINALES de esa celda SOLO si las 6 terminan 'completed', superan la validacion funcional, cumplen >=1000 operaciones validas y NO se cambia ningun parametro. Si algo se cambia o falla alguna, el piloto queda como piloto, se reporta aparte y esa celda se repite. Para PostgreSQL se aplica la misma regla.

## Cronograma objetivo (hora local)
19:25-20:00 piloto MongoDB 10k | 20:00-20:15 revision | 20:15-21:00 MongoDB 50k | 21:00-21:45 cambio a PostgreSQL | 21:45-22:35 PostgreSQL 10k y 50k | 22:35-23:40 analisis y reporte (se redactan en paralelo mientras corre la Pi). Margen real: ~10 min.
Si un tramo se pasa, se recorta PostgreSQL 50k antes que ocultar o inventar datos; lo no medido se declara como NO MEDIDO.

## ENMIENDA 1 (2026-11-28 ~19:50, tras el piloto de MongoDB a 10 000; documentada ANTES de repetir)
Hallazgos del piloto (6 corridas 'completed', validacion pass, oom_killed false, throttled siempre 0x0, temp max 51.5-54.2 C):
1. Error de la IA: "cooldown_s" NO es un reposo. En runner.py es carga que continua tras la ventana (en operations.csv hay ~2x mas operaciones en cooldown que en medicion). Las corridas fueron seguidas, SIN descanso termico: la temperatura inicial subio de 45.1 C (Q1 r1) a 52.6 C (Q2 r1). Mi texto previo ("para que la temperatura vuelva cerca del reposo") era incorrecto.
2. Operaciones en la ventana de 60 s: Q1 = 92-93 (~641 ms/op), Q2 = 340-341 (~164 ms/op). NO se alcanzan las 1000 operaciones: p99 poco fiable. throughput_qps = ops/60 s esta cuantizado (92/60 = 1.5333 en las tres repeticiones de Q1); la variacion real esta en las latencias.
3. CPU media de la Pi 30 % (Q1) y 24 % (Q2) con 1 cliente: la Pi no esta saturada; parte de la latencia puede ser red/cliente (pendiente de revisar).
4. La deteccion 'rebooted' queda vacia: la telemetria se detiene antes de su linea final (duracion fija mayor que la corrida).
DECISIONES: (a) Estas 6 corridas son PILOTO, NO finales (regla fijada de antemano: no cumplen >=1000 ops ni condiciones termicas). Se reportan aparte. (b) Protocolo corregido: --cooldown-s 10 y reposo REAL sin carga entre corridas hasta <=46 C o tope de 150 s, con la temperatura registrada. Los valores de configs/experiment.json NO se editan; se sobrescriben por linea de comandos y quedan en run.json de cada corrida. (c) Se repite MongoDB 10 000 (measure 60 s) y se hace 50 000 con measure 150 s (Q1 a 50 000 sera ~5x mas lento). (d) El criterio de >=1000 operaciones NO se alcanzara con ningun tamano: se declara como DESVIACION; los percentiles altos se reportan con su n.

## ENMIENDA 1b (2026-11-28 ~20:30) - correccion de la IA sobre la CPU
En la Enmienda 1 (punto 3) y en el chat se dijo que la Pi "no esta saturada" por una CPU media de 24-30 %. Es una lectura ENGANOSA: ese porcentaje es el agregado de 4 nucleos (cpu_percent = 100*(1-idle/total) sobre la suma de nucleos). Un ~25 % equivale a UN nucleo al ~100 %. Con 1 cliente, Q1 (~29.7 %) y Q2 (~24.4 %) son COMPATIBLES con una consulta limitada por un solo nucleo, cosa que apoyaria la hipotesis S05 de knowledge/INVESTIGACION_EDGE_DB.md. NO esta demostrado: no se captura la CPU por nucleo, y la latencia tambien incluye Wi-Fi y tunel. Se retira la afirmacion "la Pi no esta saturada". Pendiente (opcional, cambia el instrumento): CPU por nucleo.
Q1 a 50 000 (3 corridas, measure 150 s): ~0.313 qps, p95 ~3.17 s, ~47 operaciones por ventana; ~4.8x el p95 de 10 000 con 5x los documentos (observacion con DOS puntos, no confirmacion de linealidad).

## ENMIENDA 2 (2026-11-28 ~20:45) - lo que exige el PDF del profesor (EDGE_DB_Playbook_Raspberry_Pi_Zero_2W.pdf, v1.3)
Leido por la IA: (1) las preguntas son M1-M5 (preguntas de investigacion, no hipotesis estadisticas); (2) los tamanos 1000..50000 son NIVELES CANDIDATOS y "no se exige que todos los motores completen todos los tamanos"; (3) REPETICIONES: "3 en piloto; minimo 5 repeticiones validas por celda final"; (4) reportar mediana, rango intercuartilico, numero de repeticiones y corridas fallidas, sin eliminar extremos sin causa; (5) el KPI de energia se excluye si no hay medidor; (6) la interpretacion debe identificar combinaciones viables, limite operativo, recurso que explica la degradacion y compromiso latencia-throughput-memoria-energia, sin concluir superioridad por una sola metrica; (7) el diseno original contempla DOS tarjetas (con y sin disipador); aqui solo la B sin disipador (DEV-001/002 segun las reglas de la estudiante).
CONSECUENCIAS: reducir tamanos es compatible con el playbook; reducir a 3 repeticiones en celdas finales NO lo es. Decision: las celdas finales a 10 000 documentos (ambos motores, Q1 y Q2) se completan a 5 repeticiones validas; las de 50 000 se hacen con las 3 repeticiones disponibles y se reportan como EXPLORATORIAS por debajo del minimo del playbook (desviacion declarada) salvo que sobre tiempo para llegar a 5. El resumen usa mediana e IQR.
