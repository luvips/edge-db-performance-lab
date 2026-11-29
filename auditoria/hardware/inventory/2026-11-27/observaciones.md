# Observaciones del inventario G0 (2026-11-27)

Fuente: `raw_inventory.txt` en esta carpeta (SHA-256 `d4e30814a65c…`), salida de terminal pegada por la estudiante a las 05:42:40Z; el script inline coincide con `scripts/diagnostics/collect_inventory.sh` más dos líneas de `cloud-config.service`. Es una **única lectura en reposo**, no la línea base de 10 min (R-022). Las líneas citadas son las de ese archivo.

| Dato (R-022) | Observado | Línea |
|---|---|---|
| Kernel / arquitectura | 6.18.50+rpt-rpi-v8, aarch64, userland arm64 | 33, 37, 41, 45 |
| SO | Debian 13 (trixie), 13.7 — **no** Bookworm | 95–100 |
| CPU | Cortex-A53, 4 núcleos, escala 600–1000 MHz | 55, 64–65 |
| RAM | total 415 MiB, disponible 257 MiB (reposo) | 109 |
| Swap | solo zram0 415 MiB zstd, sin uso; sin swap en disco | 110, 115, 120 |
| microSD | `mmcblk0` 57,8 GiB; `/` 52 GB libres | 126–128, 136 |
| Temperatura SoC / frecuencia / flags | 37,6 °C; 800,084 MHz; `throttled=0x0` | 153, 157, 161 |
| Motores | sin procesos ni paquetes mongo/postgres | 219, 223 |

## Interpretación y límites
- **Tamaño de la tarjeta:** 62,1 GB (Windows, decimal) equivale a ≈57,8 GiB. Es coherente con `mmcblk0`; no identifica marca ni modelo (siguen sin registrar).
- **Compatibilidad MongoDB (S02):** los flags de CPU (`fp asimd evtstrm crc32 cpuid`) no incluyen extensiones de ARMv8.1+ como `atomics`. Es **consistente** con la documentación de MongoDB (ver `knowledge/references/sources.csv`), pero **no es una prueba de ejecución** ni un resultado de factibilidad.
- **PSI (S11):** `/proc/pressure/*` no existe en este kernel. La telemetría no podrá usar PSI sin un cambio de kernel o de parámetros de arranque, que requeriría decisión y registro (R-023).
- **RAM:** 415 MiB visibles, no 512 (el resto lo reserva el firmware/GPU). El presupuesto de memoria de los motores se calcula sobre ~257 MiB disponibles en reposo, sin contar caché de página.
- **Estado limpio:** sin MongoDB ni PostgreSQL instalados (línea base para G1, R-013).
- **`cloud-config.service`:** hoy figura exitoso (`status=0/SUCCESS`); el fallo mencionado en el documento de preparación **no se reprodujo** y el journal solo contiene un arranque con éxito. No se afirma causa.
- **Reloj:** los timestamps de `systemctl` muestran que `cloud-config` corrió "hace 1 mes 22 días" (2026-10-05) y `man-db`/`apt-daily` con esa fecha, aunque la tarjeta se regrabó hoy. Hipótesis **no verificada**: el reloj arrancó con la fecha de la imagen y luego se sincronizó. Relevante para R-048; comprobar `timedatectl` y cuándo ocurrió el salto.
- **Servicios/timers activos que pueden perturbar mediciones (R-023, R-041):** `bluetooth`, `avahi-daemon`, `cron`; timers `apt-daily*`, `dpkg-db-backup`, `logrotate`, `fstrim`, `rpi-zram-writeback`, `e2scrub_all`, `systemd-tmpfiles-clean`. No se modificó nada; decidir y registrar qué se deja activo antes de G3.
- `lsblk` muestra un `loop0` de 415 MiB sin explicación; no investigado.

## Aún sin registrar (para una segunda lectura)
Marca/modelo de la microSD, fuente y cable, temperatura ambiente, RTT/RSSI, `uptime`, direcciones de red, contenido de `config.txt`/`cmdline.txt` (para documentar el cambio de USB gadget), `timedatectl` y SHA-256 de la imagen. Añadidos a `scripts/diagnostics/collect_inventory.sh`; **sin ejecutar**.

## Segunda lectura (`raw_inventory_2.txt`, 05:46:32Z, SHA-256 `621f491bdf44…`)
Misma versión del script que la primera (no incluye los campos añadidos después). Mismo `boot_id` (sin reinicio entre lecturas). Diferencias en lecturas instantáneas: escalado de CPU 70 % → 60 %; `measure_clock arm` 800 MHz → 1000 MHz; RAM disponible 257 → 254 MiB; temperatura 37,6 °C y `throttled=0x0` en ambas. Muestran que la frecuencia varía en reposo (DVFS normal), por lo que **una lectura puntual de frecuencia no caracteriza el reposo**: de ahí la línea base de 10 min.

## Tercera lectura (`raw_inventory_3.txt`, 05:48:33Z, SHA-256 `663c000ff4f1…`)
Campos que faltaban. Citas por línea del archivo `raw_inventory_3.txt` salvo indicación.

| Dato | Observado |
|---|---|
| Imagen | `/etc/rpi-issue`: referencia 2026-10-06, pi-gen `b2cd98a9…` (igual que la salida anterior) |
| Reloj | `System clock synchronized: yes`, NTP activo, **sin RTC**, zona America/Mexico_City |
| Uptime | 1 h 05 min al momento de la lectura; **2 sesiones de usuario** abiertas |
| Red | `usb0` 10.12.194.1/28 y `wlan0` 192.168.100.16/24 **activas a la vez**; `wlan0` también tiene una dirección IPv6 global |
| microSD (sysfs) | `name: SD`, `manfid: 0x00001d`, `oemid: 0x4144`, fecha de fabricación 03/2026, serial `0xe91014de` |
| `config.txt` | `[all] dtoverlay=dwc2,dr_mode=peripheral` (USB gadget); `arm_boost=1`; overlays de audio/cámara/KMS por defecto |
| `cmdline.txt` | `ds=nocloud;i=rpi-imager-…` (semilla cloud-init de Imager), regdom MX; sin parámetros `psi=` |

### Interpretación y límites
- **Reloj (R-048):** la Pi lleva 1 h 05 min encendida, pero `systemctl` mostraba `cloud-config` iniciado el 2026-10-05. Confirma que el reloj arrancó con la fecha de la imagen y se saltó ~53 días al sincronizar por NTP (inferencia sólida a partir de ambos datos). Los logs previos a la sincronización tienen marcas de tiempo erróneas; para duraciones usar relojes monotónicos.
- **microSD:** el ID de fabricante 0x1d suele corresponder a ADATA y el OEM `0x4144` es "AD" en ASCII: **inferencia**, a confirmar con la etiqueta física. `name: SD` no es el modelo comercial. Capacidad ≈ 57,8 GiB (64 GB nominales probables). Falta registrar la etiqueta física, su clase (A1/A2, U1/U3) y verificar si es la misma tarjeta que se respaldó.
- **Cambio de configuración documentado:** `dtoverlay=dwc2,dr_mode=peripheral` en `[all]` es el USB gadget. Es el único cambio reconocible respecto de un `config.txt` por defecto de Raspberry Pi OS; no se puede afirmar nada más porque no hay copia del archivo original.
- **Frecuencia / R-025:** `arm_boost=1` figura en la configuración por defecto de Raspberry Pi OS. La frecuencia máxima observada es 1000 MHz (`lscpu`, nominal del Zero 2 W) y `Frequency boost: disabled`: no hay indicio de overclock, pero la verificación definitiva requiere comprobar que no hay `arm_freq`/`over_voltage` (no aparecen en el archivo).
- **Dos interfaces de red activas** (USB y Wi-Fi): la ruta de la telemetría y de las consultas debe fijarse y registrarse; con ambas activas el tráfico puede salir por cualquiera (R-041, R-048).
- **PSI:** `cmdline.txt` no contiene `psi=`, así que la ausencia de `/proc/pressure` se debe a la configuración del kernel o a su valor por defecto. Pendiente comprobar `zcat /proc/config.gz | grep PSI`.
- **Privacidad antes de publicar el repositorio (R-026):** esta lectura contiene el prefijo IPv6 global de la red doméstica, la IP local y el número de serie de la microSD. No son credenciales, pero identifican la red y el dispositivo. Los archivos originales no se editan (evidencia); revisar si deben redactarse o mantenerse en un repositorio privado antes de cualquier publicación.

## Línea base de reposo B-001 (`idle_baseline.csv`, 05:50:48Z–06:01:35Z)
Archivo capturado por el PC (SSH + `Out-File`), SHA-256 `dfa0b27f1469…`; formato UTF-8 con BOM y CRLF (se conserva; el script de resumen lo lee). Resumen reproducible: `idle_baseline_resumen.txt`, generado por `scripts/diagnostics/summarize_idle_baseline.py`.

| Métrica (reposo, 600 muestras, mismo `boot_id`, sin reinicio) | Valor |
|---|---|
| Duración efectiva | 645,6 s (intervalo mediano 1,08 s, no 1 s: ~0,93 Hz) |
| Temperatura SoC | mín 36,5 · mediana 37,6 · media 37,60 · máx 38,6 °C |
| Frecuencia ARM | 600 MHz en 548 de 600 muestras (91 %); 700 MHz ~6 %; 1000 MHz en 6 muestras |
| `get_throttled` | `0x0` en las 600 muestras |
| MemAvailable | 257 632 – 263 552 kB (mediana 260 848) |
| Swap (zram) libre | constante: sin uso |
| CPU ocupada global | media 2,47 % · máx por muestra 4,8 % · p95 2,8 % |
| iowait (delta total) | 4 jiffies |

### Qué sí y qué no demuestra
- Cumple la duración mínima de R-022 (≥ 10 min) y no hay huecos ni vacíos.
- **No es una línea base "limpia" de la Pi:** la CPU ocupada incluye al propio muestreador (~7 procesos por segundo; delta de `system` 5 023 jiffies frente a 1 269 de `user`). Su overhead **no se midió**; no se puede separar de la actividad del sistema.
- **Configuración sin confirmar:** la medición empezó (23:50 local) justo después de proponer los cambios de servicios y no hay evidencia de que se aplicaran. Debe tomarse como línea base de la configuración **por defecto**. Si se desactivan servicios o timers, repetirla.
- Un pico de 4,8 % a las 06:00:18Z ocurre ~18 s después de la hora programada de `dpkg-db-backup.timer` (00:00:00 CST). Coincidencia sugerente, **no verificada**.
- 1000 MHz en reposo y 600 MHz la mayor parte del tiempo es escalado dinámico normal; sin carga no dice nada sobre throttling térmico. `0x0` también cubre el historial desde el arranque (bits históricos).
- Temperatura ambiente **declarada por la estudiante: 24 °C** (00:13 local) junto con "sensación 19 °C". Falta la fuente: si es un termómetro junto a la Pi o una aplicación del clima exterior. La "sensación térmica" es un valor aparente del clima, no se usa. R-040 requiere la temperatura ambiente del lugar de la Pi; ΔT = SoC − ambiente (≈ 13,6 °C con 37,6 °C) solo es válido si 24 °C se midió en ese lugar.

## Respuestas de la estudiante (2026-11-28 00:15 local)
- **Servicios:** no se apagó ninguno. B-001 corresponde a la configuración por defecto (cierra la reserva sobre "configuración sin confirmar").
- **Ambiente:** los 24 °C proceden de una **aplicación del clima**, no de un termómetro junto a la Pi. Se trata de una estimación regional, no de una medición en el punto de montaje: **no cumple R-040**. En el CSV de resultados debe constar como "no medida localmente" (nulo con motivo, R-046) salvo que se mida con termómetro junto al dispositivo.
- **Ruta de red:** Wi-Fi (ver ADR-0002).
- **Respaldo de la microSD e imagen:** la estudiante respondió **"no"** a si dispone de la ubicación/hash del respaldo y del hash de la imagen. El respaldo, aunque se declaró hecho, **no es verificable** desde este repositorio; el contenido previo de la tarjeta no es recuperable por este medio. No se afirma infracción de R-021: se documenta que no puede darse por verificada.
- **Hash oficial de la imagen:** la búsqueda web realizada (2026-11-28) no encontró el hash publicado de la versión de referencia 2026-10-06; queda pendiente. Si se necesita para R-024, la alternativa es regrabar con una imagen descargada, con hash comprobado antes de grabar, lo que requeriría nueva autorización de borrado (R-021).

## Wi-Fi (salida pegada por la estudiante, 2026-11-28 ~00:20; no guardada como archivo)
- `nmcli` en la Pi: red de 2,4 GHz conectada (SSID omitido aquí por privacidad), **señal 66** (escala 0-100 de NetworkManager, no es dBm) y **tasa 130 Mbit/s** (tasa de enlace negociada, no rendimiento real).
- **RTT sin medir:** los `ping` se ejecutaron dentro de la propia Pi (resolvían a sí misma) y fallaron por errores de sintaxis; no hay medición válida. Debe hacerse desde la laptop.
- Temperatura ambiente: la estudiante no tiene termómetro; sin medición local (ver ADR-0002).

## Alimentación (declarada, 2026-11-28 00:29)
La Pi se alimenta por **PWR IN**. Falta registrar modelo y capacidad (V/A) de la fuente y del cable (R-022). El `get_throttled=0x0` observado no demuestra por sí solo alimentación estable bajo carga.
