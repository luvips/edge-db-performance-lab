# G0 - Registro de entorno y baseline en reposo (G0 CERRADO CON RESERVAS, 2026-11-28 19:05)

Fecha: 2026-11-28 (hora local America/Mexico_City). Pi sin motores instalados. Cada dato indica su origen: MEDIDO (script, con archivo), DECLARADO (lo afirma la estudiante, sin instrumento) o PENDIENTE.

## 1. Entorno fisico
| Elemento | Valor | Origen |
|---|---|---|
| Placa | Raspberry Pi Zero 2 W, una sola unidad, SIN disipador | DECLARADO |
| microSD | ADATA Premier 64 GB, Clase 10, UHS-I, A1, V10, modelo AUSDX64GUICL10A1-RA1 segun captura de pantalla del ANUNCIO de la tienda que la estudiante envio como "esta es la microsd" (no es foto de la tarjeta fisica: confirmar contra su etiqueta). Capacidad vista por el sistema: 57 GB (lsblk) | DECLARADO + MEDIDO |
| Imagen | Raspberry Pi OS Lite 64 bits, grabada con Raspberry Pi Imager (declarado). El inventario muestra "Raspberry Pi reference 2026-10-06", pi-gen b2cd98a9ee08a31ef7d0110ed09f2492bbd972ec, stage2 (= Lite), Debian 13 trixie, kernel 6.18.50+rpt-rpi-v8. No se guardo el hash del archivo de imagen | DECLARADO + MEDIDO |
| Alimentacion usada en las corridas | Samsung EP-TA50JWS, salida 5.0 V CC 1.55 A, entrada 100-240 V 0.3 A (modelo leido de una foto con sombra: CONFIRMAR) | DECLARADO (etiqueta) |
| Cable | micro-USB, ~30 cm, el original del cargador Samsung | DECLARADO |
| Fuente inicial (solo primer baseline) | LG STA-U12MR, salida 5.1 V CC 0.7 A, serie RE240003247 (foto desenfocada: CONFIRMAR). Cable de unos audifonos JBL, sin marca | DECLARADO (etiqueta) |
| Temperatura ambiente | 21 C, sensacion 21 C, app del clima a las 18:37 locales. Es temperatura exterior de la ciudad, no del cuarto; sin termometro | DECLARADO |
| Red de benchmark | Wi-Fi 192.168.100.16; cable USB de datos DESCONECTADO (10.12.194.1 no responde en ambas corridas) | MEDIDO |
| Respaldo | Copia de archivos en una carpeta del laptop; NO es imagen completa de la microSD | DECLARADO |

Alimentacion: Raspberry Pi recomienda 5 V / 2.5 A para la Zero 2 W. Ninguna de las dos fuentes lo alcanza (0.7 A y 1.55 A). Una medicion independiente (cnx-software) vio picos de 1.35-1.46 A, por lo que 1.55 A cubre ese pico con poco margen y 0.7 A no lo cubre. La Zero no expone la entrada de 5 V, asi que throttled=0x0 NO prueba que la alimentacion sea suficiente. Se elige la Samsung; queda como LIMITACION en el reporte.

## 1b. Especificaciones nominales de la microSD (SIN VERIFICAR)
Origen: texto de otro asistente de IA que la estudiante pego (2026-11-28 19:03). La IA de esta sesion intento abrir la hoja tecnica de ADATA (URL que ese texto cita) y la descarga fallo, asi que NO se verifico contra el fabricante. Lo que dice ese texto: microSDXC, UHS-I, U1, C10, V10, A1; lectura secuencial maxima 100 MB/s, escritura secuencial maxima 25 MB/s; minimos de clase 10 MB/s de escritura sostenida y, por A1, 1500 IOPS de lectura y 500 de escritura aleatoria; operacion de -25 a 85 C; resistencia a escrituras prolongadas NO cuantificada. Son valores nominales del fabricante en sus condiciones de prueba, NO mediciones en la Pi. La estudiante debe abrir la hoja oficial y contrastarlos. Medicion real de la microSD: pendiente (decision abierta si se hace con fio; ver conversacion).

## 2. Congelado de servicios (reversible: sudo bash pi_freeze.sh undo)
Deshabilitados: apt-daily.timer, apt-daily-upgrade.timer, fstrim.timer, man-db.timer, e2scrub_all.timer, dpkg-db-backup.timer, bluetooth.service, avahi-daemon.service/.socket. Borrado el usuario postgres (residuo de la prueba). Estado previo: G0_congelado.txt. Tras reiniciar con la nueva fuente el congelado persistio (G0_inventario.txt). Servicios restantes: cron, dbus, getty, NetworkManager, rpi-usb-gadget-ics, ssh, journald, logind, timedated, timesyncd, udevd, user@1000. Sin paquetes, procesos ni usuario de motores. systemd-timesyncd activo y sincronizado por NTP en la Pi; sin RTC.

## 3. Baseline en reposo B-002 (600 muestras a ~1 Hz, intervalo medio 1.072 s, max 1.08 s; Pi en reposo, sin trafico)
| | Fuente LG (0.7 A) | Fuente Samsung (1.55 A) |
|---|---|---|
| Archivo | B-002_idle_baseline_fuenteLG.csv | B-002_idle_baseline.csv |
| SHA-256 | 6ade3f93d8c61c62b8b29a8d25353826fc50c63ca37d338daea0c182b6ed5b74 | 9f78be013aaf677dad187293af1c3d048e20a5136ba7a66cea2b93c500a01a0d |
| Uptime al empezar | 5409 s | 522 s (arranque reciente) |
| Temperatura min / mediana / max | 40.8 / 41.9 / 42.4 C | 38.6 / 40.2 / 41.3 C |
| Frecuencia CPU | 600 MHz - 1 GHz | 600 MHz - 1 GHz |
| throttled | siempre 0x0 | siempre 0x0 |
| RAM disponible | 277-282 MB | 267-274 MB |
| CPU ocupada media / max | 2.14 / 2.78 % | 2.15 / 5.98 % |
| Escritura a microSD | 64 sectores (32 KB) | 96 sectores (48 KB) |
Las diferencias entre las dos corridas (menor temperatura, menos RAM libre, pico de CPU) NO se atribuyen a la fuente: cambian tambien el tiempo desde el arranque y el momento. Solo se documentan.
Gobernador de CPU: por defecto (la frecuencia varia 600 MHz - 1 GHz). No se fijo. Propuesta: dejarlo por defecto y leer su nombre (cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor) en el inventario; ACEPTACION de la estudiante PENDIENTE.

## 4. Red (laptop -> Pi por Wi-Fi, 100 pings, resolucion 1 ms)
Corrida LG: 0 perdidos, min 2, p50 3, p95 12, max 54 ms (segun G0_salida_fuenteLG.txt y la salida en consola). Corrida Samsung: 0 perdidos, min 2, p50 3, p95 10.25, max 44 ms (segun G0_salida.txt).

## 5. Reloj
Pi: sincronizada por NTP. Laptop: al correr los scripts de G0 (ambas corridas) figuraba "Local CMOS Clock", sin sincronizar (G0_reloj_laptop*.txt), asi que las marcas del laptop de esas corridas NO son comparables con las de la Pi. A las 18:56 locales la estudiante inicio el servicio w32time, lo configuro con time.windows.com y pool.ntp.org y sincronizo: capa 5, origen time.windows.com, ultima sincronizacion 18:56:29, demora de raiz 0.045 s, DISPERSION DE RAIZ 8.17 s (alta justo despues de arrancar el servicio; debe bajar). Evidencia: G0_reloj_laptop_sincronizado.txt (salida pegada por la estudiante, DECLARADO). PENDIENTE: volver a consultar w32tm /query /status tras unos minutos para confirmar que la dispersion bajo, y medir el desfase laptop-Pi antes de las corridas.

## 6. Pendiente para cerrar G0
1. Reloj del laptop: sincronizado (ver 5); falta confirmar que la dispersion de raiz baje y medir el desfase contra la Pi.
2. Confirmar la microSD (el dato viene de un anuncio) y los modelos de las dos fuentes contra sus etiquetas fisicas.
3. Decidir el gobernador de CPU (dejar por defecto o fijarlo).
4. Limites del piloto propuestos y escritos en configs/experiment.json (max_temp_c 75, stale_after_s 10, warmup 30, measure 60, cooldown 120); falta que la estudiante los ACEPTE. Ver G0_limites_propuestos.md.

## 7. Cierre
2026-11-28 19:05 hora local: la estudiante ACEPTO los limites provisionales del piloto (max_temp_c 75, stale_after_s 10, warmup_s 30, measure_s 60, cooldown_s 120; op_timeout_ms sigue null) y dejo el gobernador de CPU por defecto (recomendacion de la IA; su nombre exacto aun no se leyo). G0 se da por cerrado CON RESERVAS que NO bloquean el piloto pero deben resolverse antes del reporte: (a) volver a consultar w32tm /query /status y confirmar que la dispersion de raiz bajo; (b) contrastar la microSD y las dos fuentes con sus etiquetas fisicas (los datos vienen de un anuncio y de fotos con sombra); (c) leer y registrar el gobernador de CPU; (d) alimentacion por debajo de 2.5 A: limitacion permanente del reporte; (e) tiempos del piloto sin medir (30/60/120 s): se revisan con el piloto.
