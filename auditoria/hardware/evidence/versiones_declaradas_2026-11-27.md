# Versiones declaradas por la estudiante (2026-11-27)

Fuente: mensaje de la estudiante en chat (preservado en `.agents/prompts/P-0002_confirmaciones_y_resumen_microSD.md`, parte 2). Estado: **declarado, no verificado** por este repositorio (sin salidas de comandos ni capturas). Se sustituirá por evidencia en el inventario G0.

| Componente | Versión declarada | Ubicación |
|---|---|---|
| Raspberry Pi OS Lite 64 bits | Debian GNU/Linux 13 (Trixie) | microSD de la Pi Zero 2 W |
| Raspberry Pi Imager | 2.0.12 | Laptop con Windows |
| Raspberry Pi USB RNDIS Driver | 1.0.0 según Windows; instalador publicado como v1.0.6 | Laptop con Windows |
| OpenSSH server | 10.0p2 Debian-7+deb13u4 | Pi (`edge-db`) |
| `rpi-usb-gadget` | versión del paquete sin comprobar | Pi |

Pendientes de G0 (R-024): versión exacta de la imagen (fecha/build), URL oficial y SHA-256 de la imagen; kernel y firmware; versión del paquete `rpi-usb-gadget`. La discrepancia de versión del driver RNDIS (1.0.0 vs v1.0.6) es esperable por distintas fuentes de numeración, pero no está confirmada.

## Actualización: salida pegada de la Pi (2026-11-27)
Fuente: `hardware/inventory/2026-11-27/versiones_basicas_pegado.txt` (transcripción literal; es salida de terminal pegada en chat, no un archivo capturado por script).

| Dato | Valor observado en la salida pegada |
|---|---|
| Imagen (`/etc/rpi-issue`) | Raspberry Pi reference 2026-10-06, pi-gen commit `b2cd98a9ee08a31ef7d0110ed09f2492bbd972ec`, stage2 |
| Kernel (`uname -r`) | 6.18.50+rpt-rpi-v8 |
| Firmware (`vcgencmd version`) | Sep 14 2026 14:50:41, version a86983925695a7e |
| `rpi-usb-gadget` | 1.0.6, arm64, estado `ii` (instalado) según salida pegada posterior |

Sigue pendiente (R-024): URL oficial y SHA-256 del archivo de imagen descargado (la fecha de referencia 2026-10-06 identifica la imagen, pero no sustituye el hash). `/etc/rpi-issue` no confirma por sí mismo que la imagen sea la oficial; solo describe cómo se generó.
