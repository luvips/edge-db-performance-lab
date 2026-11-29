# EDGE-DB — Contexto y plan de continuidad para Codex
Fecha: 2026-11-27 | Estado: preparación, sin corridas experimentales verificadas.

## Instrucción de entrada para Codex
Lee este archivo, INVESTIGACION_EDGE_DB.md y el PDF original EDGE-DB v1.3 antes de escribir código. Construye una implementación independiente, pequeña, reproducible y auditable. No clones código ni archivos del compañero. No inventes mediciones ni afirmes haber ejecutado comandos que no ejecutaste. Antes de modificar discos, identifica el dispositivo físico y pide confirmación del borrado. Registra prompts, modelos, cambios, verificaciones y revisión humana. Trabaja por etapas con criterios de aceptación.

## Contexto y evolución de la conversación
- Actividad de Bases de Datos en la Nube, IT2iD, Universidad Politécnica de Chiapas. Protocolo original: dos Raspberry Pi Zero 2 W, una con disipador y otra sin él, MongoDB y PostgreSQL JSONB.
- Se exploraron antecedentes de benchmarking, bases documentales, Edge Computing, memoria, temperatura y almacenamiento. Se descartó crear un motor NoSQL propio: no es el objetivo de la asignatura.
- El usuario confirmó que dispone de **una sola Raspberry Pi Zero 2 W sin disipador** y que el docente ya autorizó las modificaciones. Registrar DEV-001 y DEV-002 como aprobadas según declaración del usuario; fecha exacta y evidencia documental de autorización todavía no aportadas.
- Referencia de un compañero: https://github.com/LuisNafate/edge-db-raspberry-pi.git. Se mencionó un widget de monitoreo SSH (Paramiko); biblioteca gráfica exacta no confirmada. No utilizar ese repositorio como plantilla ni copiar código, resultados o archivos.
- Se propuso una interfaz externa independiente (PySide6 + pyqtgraph + AsyncSSH), opcional y subordinada al runner. La GUI puede mostrar en vivo la telemetría existente sin duplicar peticiones. No requiere conexión USB de datos: Wi-Fi y SSH son suficientes.
- HDMI mini tipo C sirve para diagnóstico local con monitor y teclado OTG; no es requisito de ejecución. Mantener montaje y HDMI constantes en las pruebas. Alimentar mediante fuente externa estable, puerto PWR IN; apagar correctamente antes de cambiar alimentación.
- La microSD fue utilizada por un compañero. Se adjuntó bootfs.zip, que solo representa la partición de arranque, no rootfs. Una revisión anterior indicó Raspberry Pi OS configurado en 64 bits y archivos de personalización de red; no demuestra qué motores están instalados. No incorporar ese ZIP al repositorio ni exponer credenciales. Confirmar hallazgos mediante inspección local si se necesitan.
- Se decidió reutilizar la microSD física con instalación limpia. **No se ha formateado ni instalado el nuevo OS desde este chat.** El usuario quería que ChatGPT controlara la laptop; no se obtuvo acceso local. Codex deberá comprobar sus permisos reales.

## Requisitos del profesor (fuente primaria: EDGE-DB v1.3 y mensaje de clase)
- Repositorio con proceso completo: agents, rules, skills, tools, prompts, CSV; invalidación por código clonado, resultados falsos o copias entre entregas.
- Reporte exploratorio, descriptivo y diagnóstico en LaTeX y PDF dentro de `reporte/`; documentar modelos de IA y auditar sus aportaciones. Evitar conclusiones genéricas. Primeras cuatro entregas conformes exentas de evaluación de contenidos de tercera unidad.
- Un motor instalado/activo a la vez. Runner, recolección y persistencia externa. Factibilidad antes de benchmark. Un motor incompatible es un resultado válido, no sustituirlo silenciosamente.
- Dataset lógico de pedidos: order_id, timestamp, customer con geolocalización, items, payment, metadata; promedio tres ítems; subconjuntos progresivos, semilla fija, misma distribución, manifiestos y SHA-256.
- Q1: desanidar items, filtrar price > 50, subtotal qty × price, agrupar por país y categoría, suma/promedio/conteo. Q2: pedidos completados en rango de fechas, ordenar payment.final_total descendente, Top-1000. Validar equivalencia.
- Tamaños candidatos 1k, 5k, 10k, 25k, 50k; concurrencia 1 inicialmente, luego 2 y 5 solo si estable; piloto 3 repeticiones, final mínimo 5 válidas por celda. Reposo basal ≥10 minutos. Warm-up, medición, cooldown definidos mediante piloto. Registrar fallos y checkpoints.
- KPI: throughput QPS, P50/P95/P99, CPU media/máxima, RSS máximo, memoria disponible mínima, I/O, temperatura, frecuencia, flags, OOM/reinicio, energía solo si medidor externo.

## Diseño definitivo aprobado y límites
Una sola Zero 2 W (512 MB nominales, Cortex-A53, microSD), sin disipador, un motor cada vez. Hasta 300 corridas finales candidatas (2 motores × 5 tamaños × 2 consultas × 3 concurrencias × 5 repeticiones). No es obligatorio completar combinaciones inviables. No se mide efecto causal del disipador ni variabilidad entre tarjetas. M4 reformulada: relación entre temperatura, frecuencia efectiva, throttling y desempeño bajo refrigeración natural. M1 factibilidad, M2 escalamiento, M3 recursos, M5 energía si existe medidor. Controlar orden de motores, condiciones ambientales, calentamiento, caché, red y almacenamiento. Repeticiones no equivalen a unidades físicas independientes.

## Entorno e instalación
PC Windows: Raspberry Pi Imager, Git, Python (3.12 candidato), VS Code, OpenSSH, MiKTeX o TeX Live. Entorno virtual y versiones fijadas. Dependencias candidatas: pymongo, psycopg[binary], asyncssh, numpy, pandas, scipy, matplotlib, pyyaml, pydantic, typer, pytest, pytest-asyncio, ruff. GUI opcional: PySide6, pyqtgraph. No instalar todo indiscriminadamente.

Raspberry: Raspberry Pi OS Lite ARM64; Bookworm Legacy candidato, no definitivo hasta comprobar bibliotecas del binario MongoDB. Hostname edge-db, usuario edgelab, Wi-Fi 2.4 GHz, país MX, SSH habilitado, zona horaria America/Mexico_City o UTC documentada. No almacenar secretos en Git.

1. Confirmar permiso para borrar datos previos y respaldar lo necesario con autorización del propietario. Identificar disco por capacidad y particiones. Raspberry Pi Imager reescribe la tarjeta completa; no formatear únicamente bootfs.
2. Grabar imagen oficial y verificar; registrar URL, versión y SHA-256. Arrancar con fuente estable; conectar `ssh edgelab@edge-db.local` (o IP del router).
3. Actualizar y fijar versiones antes de medir. Instalar herramientas mínimas: openssh-server, ca-certificates, curl, file, jq, procps, sysstat, fio, iperf3, lsof, time; htop y stress-ng opcionales, no ejecutar durante benchmark. Verificar vcgencmd. Registrar servicios y timers. No cambiar swap/zram sin justificación.
4. Inventario: uname -a, uname -m, getconf LONG_BIT, dpkg --print-architecture, lscpu, /etc/os-release, free -h, swapon --show, zramctl, lsblk, df -h, vcgencmd version/measure_temp/measure_clock arm/get_throttled, /proc/pressure/*; guardar salidas originales. Registrar fuente, microSD, montaje, temperatura ambiente. Reposo ≥10 min.
5. Respaldar imagen base limpia. MongoDB oficial moderno ARM64 requiere ARMv8.2-A, Cortex-A53 no cumple. Investigar compilación comunitaria (7.0.40 fue candidato mencionado, no fijado ni probado); comprobar release, procedencia, checksum, file, dependencias y ejecución sin root. No instalar bibliotecas antiguas a ciegas. PostgreSQL: apt-cache policy postgresql; instalar desde repositorio del OS en entorno limpio. Probar inicio, inserción, Q1/Q2, persistencia tras reinicio, apagado y memoria basal. Restringir acceso a LAN autenticada.
6. Restaurar imagen base entre motores o aplicar procedimiento documentado de desinstalación y limpieza. Respaldar datos antes. Evitar coexistencia. Controlar orden mediante bloques temporales cuando sea viable; si no, reportar confusión por orden.

## Arquitectura y plan de implementación
- CLI externa como prioridad; módulos de inventario, adaptadores de motor, generador determinista, validador independiente, runner, colector SSH, control térmico, almacén de evidencias, checkpoints y análisis.
- GUI opcional PySide6/pyqtgraph muestra CPU, RAM, temperatura, frecuencia, flags, I/O y estado; desconexión/reconexión y datos obsoletos explícitos. Durante benchmark solo consume flujo del colector; no realiza consultas adicionales. Sin cifras sintéticas en resultados reales.
- Fase 0: crear base de conocimiento, registros de fuentes/supuestos, desviaciones y auditoría.
- Fase 1: entorno limpio, inventario y línea base.
- Fase 2: factibilidad aislada de motores; registrar incompatibilidad si ocurre.
- Fase 3: contrato de dataset y Q1/Q2; validador Python con casos manuales, precisión decimal, desempate order_id.
- Fase 4: runner y telemetría externa; estados completed/interrupted/failed, recuperación y pruebas unitarias.
- Fase 5: piloto, 3 repeticiones; fijar políticas de índices, memoria, temperatura, caché, timeouts, duración, muestreo y criterios de parada.
- Fase 6: benchmark final, mínimo 5 válidas por celda viable, conservar todos los intentos.
- Fase 7: diagnóstico separado con EXPLAIN; análisis y reporte reproducible.

## Estructura propuesta
```
EDGE-DB/
  AGENTS.md  README.md  .gitignore  requirements-lock.txt
  agents/ rules/ skills/ tools/ prompts/ audit/
  knowledge/ (fuentes, antecedentes, hardware, motores, metodología)
  protocol/ (original, assumptions.csv, deviations/, decisions/, config.yaml)
  hardware/ dataset/ workloads/ runner/ telemetry/ validation/ tests/
  analysis/ results/{raw,processed,incidents,figures}/
  reporte/{main.tex,references.bib,sections,figures,reporte.pdf}
```
El PDF original usa `report/`; el mensaje de clase especifica `reporte/`, conservar esta última y documentar la decisión. No ignorar globalmente logs experimentales. Excluir .venv, secretos, claves privadas y credenciales.

## Contrato CSV obligatorio (PDF p.4)
```
run_id,timestamp_start,device_id,thermal_condition,os_version,kernel_version,engine,engine_version,dataset_id,dataset_hash,document_count,query_id,concurrency,run_number,throughput_qps,latency_p50_ms,latency_p95_ms,latency_p99_ms,cpu_percent_mean,cpu_percent_max,rss_max_mb,available_memory_min_mb,io_read_bytes,io_write_bytes,temperature_max_c,cpu_frequency_mean_mhz,throttling_flags,power_w_mean,energy_wh,energy_j_per_1000_docs,error_count,oom_killed,rebooted,result_validation,status
```
Complementar con operations.csv (latencias individuales), telemetry.csv (muestras temporales), incidents.csv, feasibility.csv, datasets.csv, power.csv si aplica; config_hash, git_commit, boot_id, PSS, PSI, temperaturas inicial/ambiental/final, cantidad de operaciones, timeouts y cooldown. thermal_condition=no_heatsink; valores no medidos nulos con motivo, nunca cero inventado.

## Auditoría y criterios de aceptación
Registrar interaction_id, timestamp, proveedor/modelo real, prompt/respuesta, fuentes, archivos afectados, verificación, pruebas, revisión humana, commit y estado. Esta conversación usó GPT-6.2 (según identificación del asistente); registrar como investigación asistida, pendiente de revisión humana. Los agentes son roles documentados, no se requiere desplegar múltiples sistemas autónomos. Proteger resultados crudos, almacenar hashes y generar figuras a partir de scripts. Ninguna conclusión sin evidencia identificable.

## Próxima acción concreta
Preparar microSD limpia y verificar SSH; no declarar la instalación realizada hasta obtener evidencia. Antes de grabar, confirmar físicamente cuál disco es la microSD. Después, caracterizar y demostrar factibilidad de MongoDB antes de fijar OS y versiones definitivas. No empezar las corridas finales todavía.
