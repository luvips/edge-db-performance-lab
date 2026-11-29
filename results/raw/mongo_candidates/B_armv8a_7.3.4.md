# Candidato B: 123swk123/mongodb-armv8-a, release v7.3.4-alpha (comunitario, no oficial)
Evidencia DECLARADA (salidas pegadas por la estudiante desde la Pi). Parcial: se completa con la prueba funcional.

- Origen: https://github.com/123swk123/mongodb-armv8-a/releases/download/v7.3.4-alpha/mongodb-v7.3.4-aarch64.txz (HTTP 302 -> 200, 31,683,048 bytes)
- SHA-256 calculado localmente en la Pi (el autor NO publica hash): 8ba70dec79a1b332ecdfb4ab4e02e4980b8832706a1d189bfdc00c1f2290a897
- Binario: x/mongodb/bin/mongod, ELF 64-bit PIE aarch64, BuildID 32cf72152ab466e04bd388d0d9da325b826011c8, no stripped
- ldd: sin "not found" (usa libs del sistema; openSSLVersion reportado: OpenSSL 3.5.7)
- `mongod --version`: db version v7.3.4, allocator tcmalloc, exit=0. gitVersion reportado = "xxxxx" (la build no incrusta un commit verificable: procedencia débil).
- Configuración de compilación declarada por el autor: -march=armv8-a+crc -mtune=cortex-a53 (no verificada por nosotros).

Notas: v7.3.x es rama de desarrollo ("alpha"). Sin garantías de atómicas LSE (riesgo WT-9256, SERVER-72505).
ARRANQUE: PASS (solo --version). Pendiente: servidor, carga 1,000, Q1/Q2, persistencia, estabilidad.

## Resultados de factibilidad (2026-11-28, Pi Zero 2 W sin disipador, Wi-Fi + tunel SSH desde el PC)
Fuentes: ../feasibility.csv, ../loads.csv, B_feasibility_salida.txt, B_reinicio_salida.txt, B_escala_salida.txt.
Las salidas de scripts son evidencia capturada por scripts del repo desde el PC; las salidas de la Pi vienen de su ejecucion remota (no editadas).

| Nivel | Conexion | Carga | Q1 vs referencia Python | Q2 vs referencia Python | Notas |
|---|---|---|---|---|---|
| 1,000 | PASS | PASS | PASS | PASS | y PASS tras reinicio limpio de mongod (phase=after_restart) |
| 5,000 | PASS | PASS | PASS | PASS | |
| 10,000 | PASS | PASS | PASS | PASS | |
| 25,000 | PASS | PASS | PASS | PASS | |
| 50,000 | PASS | PASS | PASS | PASS | |

Estabilidad (monitor 5 s en la Pi durante 5k-50k, 21 muestras ~105 s): temp_max 41.3 C, MemAvailable minima 195,328 kB,
throttled siempre 0x0, mongod vivo en todas las muestras, sin parada de seguridad. Antes/despues: mismo boot_id
(6894969d-fd61-4a5f-ae1e-c9a6ccef5fa8) y mismo uptime -> sin reinicio de la Pi. dmesg (out of memory|oom-kill|killed process): sin lineas.

Criterios F-MDB-001: procedencia/ARM64 (con limitaciones) OK; arranque OK; conexion externa OK; carga OK; Q1 OK; Q2 OK;
sin reinicio/OOM observado OK; persistencia tras reinicio OK (verificada solo con 1,000 docs); logs: salidas en el PC,
pero mongod.log completo aun solo en la Pi (pendiente copiarlo).

LIMITACIONES (obligatorias en el reporte):
- Version de desarrollo "alpha" 7.3.4, compilada por un tercero; sin hash publicado del autor; gitVersion "xxxxx".
- Sin garantia de atomicas LSE (WT-9256, SERVER-72505): una prueba corta con 50k no la descarta.
- Los tiempos de los scripts incluyen red Wi-Fi + tunel + calculo de la referencia en el PC: NO son mediciones de rendimiento.
- Persistencia tras reinicio solo con 1,000 documentos; no con 50,000. Un solo cliente, sin carga sostenida, sin repeticiones.
- Ventana de monitor breve (~105 s). dmesg puede haber rotado eventos antiguos.
- Fila FAIL 07:39:08Z (nivel 5000) = fallo de infraestructura (ver ../ERRATA_2026-11-28.md), no del motor.

## Cierre de F-MDB-001 (candidato B) - logs
mongod.log completo copiado al PC: B_mongod.log (391 lineas, SHA-256 9a1a9326a6fde5c2a3e657ee2da36ed9ffb96ef10947a4339605f6f12e106a3d).
Revision: 0 entradas de severidad E/F; unica senal = SIGTERM del apagado limpio (--shutdown) a las 01:32:24 (hora de la Pi, UTC-6).
Estado: 9/9 criterios cumplidos con las LIMITACIONES de arriba (version alpha de tercero, sin hash del autor, riesgo LSE,
persistencia verificada solo a 1,000 docs, ventana de monitor ~105 s).

## Persistencia con 50,000 documentos (2026-11-28 16:35 local)
Fuente: B_reinicio_50000_salida.txt, ../feasibility.csv (fila 22:36:21Z, phase=after_restart, 50000: PASS en conexion, conteo, Q1 y Q2).
ATENCION - lo que realmente se probo: la Pi se habia REINICIADO entre sesiones (boot_id 6894969d... -> 909a0cef..., uptime desde
2026-11-28 16:30:59, ~5 min antes de la prueba). Al empezar no habia mongod corriendo, asi que el script NO ejecuto el apagado
limpio (pgrep sin resultados rompio la cadena &&; corregido). Se arranco mongod en frio sobre el mismo dbpath y los 50,000 documentos
estaban integros; Q1/Q2 coincidieron con la referencia sin recargar.
Verificado: persistencia tras reinicio de la Pi + arranque en frio. NO verificado con 50,000: apagado limpio (--shutdown) de mongod.
Pendiente de la estudiante: como se apago la Pi (shutdown/poweroff = cierre limpio; corte de alimentacion = brusco). Dato declarado, no medido.
Estabilidad: temp 39.2-40.2 C, throttled 0x0 antes/despues, dmesg sin lineas de OOM; MemAvailable 202-269 MB.
Dato declarado por la estudiante: la Pi se apago QUITANDO LA ALIMENTACION (corte brusco, sin shutdown). No hay evidencia directa de que mongod estuviera inactivo (sin escrituras) en ese instante; se asume reposo porque la ultima carga termino horas antes. No verificado.
=> Con 50,000 documentos, mongod recupero tras un corte de alimentacion y conservo el conteo exacto y respuestas equivalentes (Q1/Q2).
LIMITES de esa afirmacion: un solo corte, con la base en reposo (no durante una carga de escritura); no prueba integridad bajo escritura
concurrente ni descarta dano en la microSD en otros cortes. No repetir cortes bruscos deliberados: riesgo para la microSD (R: no inducir condiciones inseguras).

## Cierre de la etapa MongoDB candidato B (2026-11-28 16:46-16:48 local)
Evidencia de apoyo: B_limpieza_salida.txt, B_mongod_final.log, B_feas_monitor.csv.
- CORROBORACION por log del corte de alimentacion: mongod.log (16:35:23.876) registra "Detected unclean shutdown - Lock file is not empty" y
  "Recovering data from the last clean checkpoint", seguido de recuperacion de WiredTiger (txn-recover). Coincide con el dato declarado.
- APAGADO LIMPIO con 50,000 documentos cargados: "Killing process with pid: 1124" -> log "Now exiting" / "Shutting down" exitCode 0 (16:47:25).
  Queda cerrado el punto "apagado limpio no verificado con 50,000". NO se verifico la REAPERTURA tras ese apagado limpio (el tarball y los datos se borraron despues).
- Log final: 536 lineas, 0 entradas E/F. SHA-256 B_mongod_final.log = 190561ca93d314ea95bf1e1a174f19f547d573f952f2be23e09af44ee848e49d
- B_feas_monitor.csv: 21 muestras, SHA-256 4393da59caae70414c459dae7ec2926e27168bfc4524d7e99995b737de6eb173.
- Paquete de evidencia (Pi->PC) SHA-256 6e60d5ea5700fae61f8f58d4971ac52ff913fc60cca40feea5ab955c38e1fa95, coincide en ambos extremos.
- Binario conservado en el PC: artifacts/mongo-B/mongodb-v7.3.4-aarch64.txz, SHA-256 8ba70dec79a1b332ecdfb4ab4e02e4980b8832706a1d189bfdc00c1f2290a897 (= el calculado en la Pi). Fuera de Git.
- LIMPIEZA de la Pi verificada: sin procesos mongo, ~/trials borrado, puerto 27017 libre, sin unidades systemd ni paquetes dpkg de mongo; / 57G, 2.3G usados.
Estado: la Pi queda sin motor instalado, lista para la etapa PostgreSQL.
