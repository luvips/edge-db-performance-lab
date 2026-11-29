# EDGE-DB — Base de conocimiento e investigación técnica
Versión consolidada 0.3 | 2026-11-27

## 0. Alcance, fuentes y honestidad científica
Este archivo consolida la investigación desarrollada en la conversación para una única Raspberry Pi Zero 2 W sin disipador, escenario autorizado por el docente según el usuario. Fuente normativa primaria: PDF EDGE-DB v1.3 y mensaje de clase. Los enlaces públicos son referencias técnicas recopiladas durante la conversación; esta consolidación no constituye una nueva revisión íntegra de cada publicación ni una auditoría de cada repositorio. Comprobar URL, título, versión, autores, licencia y pasaje pertinente antes de marcar una afirmación como verificada en el repositorio. No hay resultados físicos propios. Las propuestas numéricas son candidatas, no mediciones. No usar citas de esta conversación como sustituto de referencias bibliográficas originales.

## 1. Objetivo y preguntas
Caracterizar rendimiento, estabilidad, huella de recursos y comportamiento térmico de MongoDB y PostgreSQL JSONB ejecutados secuencialmente sobre una Zero 2 W. M1: límite operativo por dataset y concurrencia; M2: escalamiento de P95/P99 y QPS; M3: asociación de CPU, RAM, almacenamiento, errores y desempeño; M4 adaptada: relación de temperatura, frecuencia y throttling con desempeño sin disipador; M5: energía por ejecución y 1000 documentos, solo si existe medición eléctrica adecuada. Una unidad física no permite estimar variabilidad entre dispositivos ni efecto causal de un disipador. Ver PDF pp.1–4.

## 2. Estado del arte y proyectos similares
| Referencia | Conocimiento aprovechable | Limitación |
|---|---|---|
| [Scalable Data Management in Dataspaces: Benchmarking MongoDB Sharding](https://doi.org/10.1109/BigData62323.2024.10825893) | MongoDB en Raspberry Pi, benchmarking y escalabilidad | Clúster, no Zero 2 W ni comparación directa con JSONB |
| [MongoDB Edge Benchmark Dataset](https://doi.org/10.5281/zenodo.15522093) | Artefactos y datos reproducibles; relacionado con el estudio anterior | No constituye réplica independiente |
| [Resource Utilization of Distributed Databases in Edge–Cloud Environment](https://ieeexplore.ieee.org/abstract/document/10012453) | Recursos, energía y comunicaciones | Arquitecturas y cargas diferentes |
| [Comparative Analysis of Time Series Databases in the Context of Edge Computing](https://pmc.ncbi.nlm.nih.gov/articles/PMC7302557/) | Bases de datos en dispositivos limitados | Series temporales, no Q1/Q2 |
| [Comparative Read Performance Analysis of PostgreSQL and MongoDB in E-Commerce](https://doi.org/10.3390/bdcc10020066) | Comparación de filtrado y análisis documental | Revisar metodología y metadatos antes de citar |
| [MongoDB vs PostgreSQL, estudio espaciotemporal](https://doi.org/10.1007/s10707-020-00407-w) | Equivalencia funcional y rendimiento | PostGIS y cargas distintas |
| [YCSB: Benchmarking Cloud Serving Systems](https://doi.org/10.1145/1807128.1807152) | Separación de cliente, cargas y métricas | CRUD estándar no reemplaza agregaciones obligatorias |
| [Kalibera y Jones, Rigorous Benchmarking in Reasonable Time](https://kar.kent.ac.uk/33611/) | Repeticiones y fuentes de variabilidad | Adaptar al diseño físico disponible |
| [Tell-Tale Tail Latencies](https://arxiv.org/abs/2107.11607) | Distorsión de percentiles por metodología de carga | Confirmar título y versión antes de citar |
| [NIST diseño experimental](https://www.itl.nist.gov/div898/handbook/pri/pri.htm) | Bloques temporales, control de factores | Una sola unidad no permite bloquear por dispositivo |
| [ACM SIGMOD reproducibilidad](https://reproducibility.sigmodconf.hosting.acm.org/) | Trazabilidad de artefactos | Adaptar criterios a la asignatura |

### Repositorios independientes
- [ClickBench](https://github.com/ClickHouse/ClickBench) y [JSONBench](https://github.com/ClickHouse/JSONBench): cargas analíticas JSON y adaptadores. Comprobar ubicación actual del benchmark.
- [Franck Pachot jsonbench](https://github.com/FranckPachot/jsonbench): huella de CPU y almacenamiento documental.
- [zeNightshade JSONBench](https://github.com/zeNightshade/JSONBench): plantillas de consultas documentales; verificar motores soportados.
- [EnterpriseDB pg_nosql_benchmark](https://github.com/EnterpriseDB/pg_nosql_benchmark): antecedente histórico BSON vs JSONB; versiones antiguas.
- [RPi Benchmarking](https://github.com/RPi-Benchmarking/9-nodes-cluster): artefactos de clúster Raspberry.
- [MongoDB Raspberry Pi binaries](https://github.com/themattman/mongodb-raspberrypi-binaries): compilaciones comunitarias, procedencia y compatibilidad por validar.
- [sbc-bench](https://github.com/ThomasKaiser/sbc-bench): caracterización SBC.
- [Raspberry Pi Utils](https://github.com/raspberrypi/utils): herramientas oficiales.
- [YCSB](https://github.com/brianfrankcooper/YCSB), [fio](https://github.com/axboe/fio), [iperf3](https://github.com/esnet/iperf), [HdrHistogram](https://github.com/HdrHistogram/HdrHistogram): metodología, almacenamiento, red y latencias.
- [EmbedDB](https://github.com/ubco-db/EmbedDB), [TinyDB](https://github.com/msiemens/tinydb), [Go-YCSB](https://github.com/pingcap/go-ycsb): antecedentes secundarios, no sustitutos de motores.
- Repositorio del compañero Luis Nafate: https://github.com/LuisNafate/edge-db-raspberry-pi.git. Solo contexto de la asignatura, no fuente de implementación ni evidencia propia.

Registrar commit, licencia, fecha de consulta y decisiones derivadas de cada referencia. No afirmar novedad mundial: la búsqueda conversacional no identificó una réplica exacta, pero no fue una revisión sistemática exhaustiva.

## 3. Hardware y compatibilidad
Raspberry Pi Zero 2 W: RP3A0, Cortex-A53 de cuatro núcleos, 1 GHz nominal, 512 MB nominales, microSD, Wi-Fi 2.4 GHz. Fuentes: [Zero](https://www.raspberrypi.com/documentation/computers/zero.html), [hardware](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html), [OS](https://www.raspberrypi.com/documentation/computers/os.html), [Imager](https://www.raspberrypi.com/software/). ARM64 no implica ARMv8.2-A: las distribuciones oficiales modernas de MongoDB ARM64 requieren extensiones ausentes en Cortex-A53. Consultar [Production Notes 7.0](https://www.mongodb.com/docs/v7.0/administration/production-notes/). Un binario comunitario 7.0.40 fue mencionado como candidato, sin validación física. Comprobar release, arquitectura objetivo, bibliotecas, procedencia, hash, ejecución, persistencia, memoria y seguridad. No ejecutar como root; no exponer públicamente. Bookworm Lite ARM64 es candidato, comprobar dependencias antes de fijar imagen. No sustituir MongoDB sin autorización; incompatibilidad es resultado válido.

### Inventario
OS e imagen/hash, kernel, firmware, arquitectura kernel y espacio de usuario, modelo, frecuencia, RAM realmente disponible, swap/zram, microSD marca/modelo/capacidad, fuente/cable, montaje, HDMI, ambiente, red/RSSI/RTT, servicios/timers. Línea basal ≥10 min. Guardar outputs originales de uname, lscpu, free, swapon, lsblk, df, vcgencmd, /proc. Misma unidad y microSD para ambas etapas. No overclock ni desactivar protecciones.

## 4. Motores y memoria
MongoDB almacena BSON y usa WiredTiger; PostgreSQL almacena JSONB y ejecuta SQL. [WiredTiger](https://www.mongodb.com/docs/manual/core/wiredtiger/), [configuración MongoDB](https://www.mongodb.com/docs/manual/reference/configuration-options/): caché mínima documentada cercana a 0.256 GB (ver versión exacta); capacidad de caché no equivale a RSS ocupado ni memoria total del motor. La RAM se comparte con kernel, cachés, conexiones y estructuras de ejecución.

[PostgreSQL recursos](https://www.postgresql.org/docs/16/runtime-config-resource.html): shared_buffers, work_mem por operación y sesión, hash_mem_multiplier, maintenance_work_mem, max_connections, max_parallel_workers_per_gather, temp_file_limit, effective_cache_size (estimación, no reserva). Candidatos de piloto: shared_buffers=64MB, work_mem=2MB, maintenance_work_mem=16MB, max_connections=10, fsync=on. Paralelismo 0 fue propuesto inicialmente pero puede sesgar comparación; probar y justificar antes de fijar. No igualar artificialmente caché WiredTiger a shared_buffers. Igual presupuesto físico, configuraciones documentadas y congeladas, persistencia comparable.

### Factibilidad
Por motor y versión: arquitectura/binario, inicio, conexión externa, inserción, consulta, Q1/Q2, persistencia tras reinicio, reposo, apagado, logs y memoria. Registrar PASS/FAIL y causa; aislar mediante restauración de imagen común o desinstalación verificada. No mantener ambos instalados simultáneamente durante corrida. No medir antes de validar consultas.

## 5. Dataset y equivalencia
PDF p.2: order_id, timestamp, customer con geolocalización, items, payment, metadata; antecedente 500k documentos, tres niveles de anidamiento, promedio tres ítems. Generar maestro de 50k, semilla fija, subconjuntos 1k/5k/10k/25k/50k, verificar distribución comparable. Registrar generador/versiones, hash SHA-256, documentos, ítems, tamaños lógico y físico, cardinalidad países/categorías, selectividad, estados y fechas. IDs deterministas únicos, UTC, fechas de filtro idénticas, geolocalización sintética, evitar claves duplicadas. Contrato final pendiente del esquema antecedente si el profesor lo proporciona.

Precios: decimal exacto candidato (BSON Decimal128, PostgreSQL numeric y Python Decimal); evitar conversión inadvertida a float. Definir precisión/redondeo especialmente AVG. [JSON types](https://www.postgresql.org/docs/16/datatype-json.html), [JSON functions](https://www.postgresql.org/docs/16/functions-json.html), [BSON types](https://www.mongodb.com/docs/manual/reference/bson-types/).

Q1: desanidar items ($unwind / jsonb_array_elements), filtrar price > 50 ($match / WHERE), calcular qty*price, agrupar país/categoría ($group / GROUP BY), suma/promedio/conteo de subtotales e ítems. Posible CPU y memoria; cardinalidad/selectividad y plan afectan costo.

Q2: filtrar completed y rango fechas, ordenar payment.final_total descendente, Top-1000 ($sort/$limit / ORDER BY/LIMIT). Desempate order_id único, misma proyección y orden. Puede devolver menos de 1000 si no existen suficientes elegibles. MongoDB puede fusionar sort+limit; PostgreSQL puede usar top-N o índices. No asumir spill ni ordenamiento completo. [Pipeline optimization](https://www.mongodb.com/docs/v7.0/core/aggregation-pipeline-optimization/), [limits](https://www.mongodb.com/docs/v7.0/core/aggregation-pipeline-limits/), [sort](https://www.mongodb.com/docs/manual/reference/operator/aggregation/sort/).

Validador independiente Python, casos pequeños comprobados manualmente, normalización de tipos y orden, comparación exacta de conteos/IDs, tolerancia decimal justificada. No comparar hashes textuales de BSON/JSONB sin normalización. Mantener política de índices explícita: piloto sin índices específicos de aceleración salvo estructurales, registrar índices y tamaño; pruebas optimizadas solo como diagnóstico adicional autorizado. Validar toda salida y conservar discrepancias.

## 6. Térmica natural: antecedentes y método
- [André Jacobs, Temperature and Power Consumption](https://www.andrejacobs.org/b24/electronics/raspberry-pi-zero-2-w-temperature-and-power-consumption/): antecedente independiente de medición térmica y potencia sin refrigeración adicional.
- [Thomas Kaiser, Quick Review](https://github.com/ThomasKaiser/Knowledge/blob/master/articles/Quick_Review_of_RPi_Zero_2_W.md): carga sostenida y frecuencia/temperatura; resultados dependen del montaje.
- [CNX Software, benchmarks and thermal performance](https://www.cnx-software.com/2021/10/29/raspberry-pi-zero-2-w-mini-review-benchmarks-and-thermal-performance/): antecedente de cargas donde no necesariamente se observa throttling.
- [Slides and Thermals](https://scruss.com/blog/2021/11/12/raspberry-pi-zero-2-w-slides-and-thermals/): comportamiento según núcleos y modos de ejecución.

La documentación general de Raspberry Pi describe limitaciones térmicas cerca de 80–85 °C en ciertas plataformas; confirmar comportamiento de firmware y modelo exactos, no usar como objetivo ni inducir sobretemperatura. La falta de disipador no garantiza throttling. Temperatura es variable observada, no tratamiento experimental. Registrar ambiente, SoC inicial/media/máxima/final, ΔT=SoC−ambiente, frecuencia media/mínima, flags inicial/durante/final, cooldown y montaje. Controlar orientación, flujo de aire, fuente y temperatura inicial mediante ventana definida por piloto. Una reducción de frecuencia también puede ser DVFS normal o bajo voltaje. No atribuir causa térmica sin evidencia.

`vcgencmd get_throttled`: bits actuales 0 bajo voltaje, 1 frecuencia limitada, 2 throttling, 3 límite térmico suave; históricos 16–19 correspondientes. No atribuir un bit histórico ya activo a la corrida actual. Consultar [vcgencmd](https://github.com/raspberrypi/utils) y documentación OS. Detener ante condiciones inseguras, bajo voltaje persistente, OOM, corrupción, reinicio, pérdida persistente de conexión. Fijar límites y timeouts antes de fase final. Cooldown por recuperación térmica, no un tiempo universal.

## 7. Telemetría e instrumentación
| Métrica | Fuente primaria | Precaución |
|---|---|---|
| CPU global y núcleo | /proc/stat | Deltas de contadores; normalización 0–100 global o 100 por núcleo |
| CPU motor | /proc/PID/stat | Incluir procesos/hilos pertinentes |
| Memoria disponible | /proc/meminfo | MemAvailable, no solo free |
| RSS | /proc/PID/status | Suma puede duplicar páginas compartidas |
| PSS | /proc/PID/smaps_rollup | Complemento; medir costo de lectura |
| Swap | /proc/vmstat y /proc/swaps | Deltas y configuración registrada |
| PSI | /proc/pressure/{cpu,memory,io} | Comprobar disponibilidad; presión no equivale a utilización |
| I/O | /proc/diskstats | Deltas por dispositivo, evitar doble conteo de particiones; sectores según ABI |
| Temperatura/frecuencia/flags | vcgencmd | Muestreo instantáneo; no detecta todos los picos |
| Reinicio | /proc/sys/kernel/random/boot_id | Comparar antes/después |
| OOM | journalctl/kernel logs | Conservar evidencia, permisos adecuados |
| RTT | ping/red | No equivale a latencia del motor |

Fuentes: [procfs](https://docs.kernel.org/filesystems/proc.html), [PSI](https://docs.kernel.org/accounting/psi.html), [I/O stats](https://docs.kernel.org/admin-guide/iostats.html). Colector externo con SSH persistente y lecturas agrupadas. Muestreo inicial candidato 1 Hz, comparar sin instrumentación/básica/ampliada y medir overhead. Conservar tiempo monotónico y UTC, sincronización de relojes y lag de muestras. GUI consume telemetría ya capturada, nunca doble colector durante benchmark. No instalar escritorio, Prometheus/Grafana, agentes IA o servidor VS Code permanente en Pi.

## 8. microSD y red
[fio](https://fio.readthedocs.io/en/latest/fio_doc.html): caracterizar lectura/escritura secuencial y aleatoria 4KiB, latencia e IOPS sobre archivo temporal controlado; nunca disco/partición cruda del OS. Separar pruebas de benchmark; conservar espacio libre y registrar caché, tamaño, direct I/O y parámetros. Bytes de Linux no miden desgaste físico NAND. [iperf3](https://github.com/esnet/iperf): capacidad TCP en prueba separada; ping RTT/pérdida, RSSI, mismo AP, no tráfico intenso simultáneo. Latencia cliente incluye red, ejecución, transferencia, decodificación. No llamarla tiempo interno del motor. Usar reloj monotónico en PC; NTP/chrony para correlación, no calcular duraciones restando relojes de distintos equipos sin control.

## 9. Diseño y protocolo
Factores: motor (2), dataset (5 candidatos), Q1/Q2, concurrencia 1/2/5, 5 repeticiones mínimas válidas por celda; 300 corridas máximas candidatas, más piloto (3) y factibilidad/diagnóstico. Una Raspberry y ausencia de disipador constantes. Sesiones/orden temporal son fuentes de variación; alternar bloques de motor si viable con restauración limpia; si se ejecuta todo un motor antes del otro, documentar confusión por fecha/orden. Escalar progresivamente por seguridad, detener niveles inviables con motivo, no eliminar intentos fallidos. No convertir número de consultas dentro de una corrida en réplicas independientes.

Secuencia: preflight de hardware, versión/config/hash/dataset, condición térmica y red; iniciar colector; warm-up; ventana de medición; validación; persistencia externa; checkpoint; cooldown. Fijar duraciones por piloto. Definir caché caliente como condición principal candidata; reiniciar motor no limpia automáticamente caché del OS. Pruebas frías separadas y claramente documentadas. Modelo cerrado de carga: cada cliente envía nueva consulta tras finalizar anterior, número fijo de clientes. No interpretarlo como tasa abierta independiente; reconocer limitaciones de latencia bajo sobrecarga. Timeouts y errores registrados; política de operaciones pendientes al cerrar ventana definida previamente.

## 10. KPIs y estadística
- Latencia individual en ms = (fin monotónico − inicio monotónico) × 1000 si reloj en segundos, hasta recuperar resultado completo; no solo cursor.
- QPS = consultas exitosas completadas en ventana / duración de ventana en segundos. Definir tratamiento de solicitudes que atraviesan límites de ventana y conservar errores/timeouts aparte.
- P50/P95/P99 por corrida a partir de operaciones individuales, documentar método de cuantiles y n. No promediar percentiles como percentil global. Mediana e IQR de resultados por corrida; número de repeticiones y fallos. P99 con pocas observaciones es incierto. No ocultar valores extremos. Intervalos de confianza si el diseño y n lo justifican; no pseudorreplicación.
- CPU media/máxima, RSS máximo, MemAvailable mínimo, PSS/PSI complementarios, bytes I/O, temperatura máxima, frecuencia media/mínima, flags, OOM, reboot. Documentar MB vs MiB y unidades. CSV obligatorio en plan compañero de este archivo; operaciones y telemetría por separado, join run_id.
- Energía únicamente con medidor USB externo documentado (modelo, precisión, muestreo). E[J]=integral P[W] dt[s]; E[Wh]=E[J]/3600. Incremental=E[J]−P_idle[W]×T[s]. E1000[J]=1000×E[J]/N; definir N (documentos examinados, procesados, elegibles o tamaño lógico por consulta) antes de comparar y distinguir ítems Q1. Si sin medidor, null con motivo, no estimación disfrazada de medición.

## 11. Análisis en tres niveles
**Exploratorio:** revisar esquema y completitud, duplicados, hashes, fallos, distribuciones de latencia, outliers, series temperatura/frecuencia/RAM/I/O/PSI, mapas de factibilidad. No descartar automáticamente datos extremos.

**Descriptivo:** mediana/IQR, n válido y fallido por celda, P95/P99 frente a volumen, QPS frente a concurrencia, memoria y recursos por consulta, temperatura y frecuencia, diferencias porcentuales con denominador claro. Comparar únicamente celdas funcionalmente equivalentes; no declarar ganador por una métrica.

**Diagnóstico:** contrastar mecanismos con evidencia temporal y planes. CPU global baja puede ocultar núcleo saturado; RAM baja + Memory PSI/swap puede sugerir presión; I/O PSI + temporales puede indicar spill; frecuencia reducida + temperatura/flags y CPU activa puede sugerir limitación térmica; bajo voltaje y RTT variable son explicaciones alternativas. Correlación no prueba causalidad. Ejecutar diagnósticos separados para evitar overhead: PostgreSQL `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)` y MongoDB `db.orders.explain("executionStats").aggregate([...])`; revisar planes, docs examinados, índices, sort, archivos temporales. [PostgreSQL EXPLAIN](https://www.postgresql.org/docs/16/sql-explain.html), [monitoring](https://www.postgresql.org/docs/16/monitoring-stats.html), [MongoDB explain](https://www.mongodb.com/docs/manual/reference/explain-results/). Cada conclusión debe indicar escenario, magnitud observada, dispersión, evidencia, explicaciones alternativas y límite de generalización. No incluir ejemplos sintéticos en resultados reales.

## 12. Registro de supuestos e hipótesis
| ID | Afirmación | Estado / comprobación |
|---|---|---|
| S01 | Una Pi sin disipador | Confirmado por usuario y autorizado según su declaración |
| S02 | MongoDB moderno oficial compatible con Cortex-A53 | Contrario a requisitos documentados; reconfirmar versión |
| S03 | Binario comunitario funciona | Pendiente de factibilidad física |
| S04 | PostgreSQL estable con 512 MB | Pendiente de piloto |
| S05 | Q1 CPU-bound | Hipótesis, CPU por núcleo, plan, PSI |
| S06 | Q2 genera spill | No garantizado, plan y temporales |
| S07 | 50k documentos y cinco clientes viables | Pendiente de escalamiento |
| S08 | 1 Hz tiene overhead aceptable | Pendiente comparación A/B |
| S09 | Temperatura limita frecuencia y rendimiento | Hipótesis, flags y explicaciones alternativas |
| S10 | Fuente estable | Pendiente flags y registros |
| S11 | PSI disponible | Pendiente kernel |
| S12 | Existe medidor de potencia | No confirmado |
| S13 | Equivalencia Q1/Q2 | Pendiente validador |
| S14 | Cooldown y caché controlables | Pendiente piloto |
| S15 | OS Bookworm compatible con compilación | Pendiente dependencias |

## 13. Software y conocimiento para agentes
En PC: Python 3.12 candidato, Git, PyMongo, Psycopg 3, AsyncSSH, NumPy, Pandas/Polars, SciPy, Matplotlib, Pytest, Pydantic, YAML, Typer; GUI opcional PySide6+PyQtGraph. [PyMongo](https://pymongo.readthedocs.io/), [Psycopg](https://www.psycopg.org/psycopg3/docs/), [AsyncSSH](https://asyncssh.readthedocs.io/), [Qt](https://doc.qt.io/qtforpython-6/), [PyQtGraph](https://www.pyqtgraph.org/). Versiones fijadas tras pruebas; usar solo dependencias necesarias. LaTeX/BibTeX en PC. Separar configuración, adaptadores, runner, colector, validador, evidencias, análisis y GUI. Registro de fuentes en knowledge/sources.yaml; afirmaciones en claims_registry.csv; decisiones ADR con alternativas y evidencia; supuestos en protocol/assumptions.csv. Roles de investigación, hardware, bases, dataset, workloads, runner, telemetría, térmica, validación, estadística y auditoría. Skills documentadas con entradas, pasos, salidas, controles y fuentes. Rules: no falsificar, no copiar, no alterar raw, no desactivar protección, no declarar compatibilidad sin prueba, no ocultar fallos, no divulgar secretos.

## 14. Criterios de trazabilidad y entrega
Requisito → fuente → decisión → configuración/hash/commit → run_id → mediciones/logs originales → script de transformación → figura/tabla → conclusión. Guardar estados completed/interrupted/failed, checkpoints y evidencia parcial. Registrar toda intervención IA: proveedor/modelo, prompt, respuesta, fuentes, archivos, prueba, revisión humana y commit. El profesor exige reporte LaTeX y PDF en carpeta reporte, análisis de tres niveles, proceso completo y modelos de IA. No fabricar CSV, datos térmicos ni resultados de factibilidad. No copiar archivos del compañero; no subir bootfs ni credenciales. Desviaciones de una unidad y sin disipador aprobadas según usuario, adjuntar evidencia cuando exista.

## 15. Próximas decisiones pendientes
Verificar microSD y permiso de borrado; comprobar imagen oficial y binario comunitario compatible; instalar OS limpio, SSH y herramientas; registrar inventario y línea basal; medir factibilidad; fijar versiones y contrato de datos; probar equivalencia; desarrollar runner y colector; piloto y configuración final; ejecutar y analizar. La GUI es complementaria. Ninguna instalación ni corrida se considera completada por este documento.
