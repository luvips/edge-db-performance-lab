# Plan de factibilidad del entorno (etapa 0 → puertas G0 y G1)

Estado: **plan; nada ejecutado**. Fuentes: reglas R-013, R-014, R-020 a R-028; `knowledge/CONTEXTO_Y_PLAN_EDGE_DB.md` (Entorno e instalación).

## Bloqueos que requieren decisión o autorización humana (G0)
| # | Pendiente | Regla |
|---|---|---|
| B1 | Identificar físicamente la microSD y el disco en el PC; autorización específica de borrado | R-021 |
| B2 | **No verificable.** La estudiante declaró haber respaldado, pero el 2026-11-28 indicó que no dispone de ubicación ni hash. R-021 no puede darse por verificada; no se afirma infracción. |
| B3 | Evidencia/fecha de autorización docente de DEV-001 y DEV-002 | R-012 |
| B4 | **Parcial.** Imagen identificada por `/etc/rpi-issue` (referencia 2026-10-06; ver `hardware/evidence/versiones_declaradas_2026-11-27.md`). El archivo descargado no se conserva y el hash oficial no se localizó: **SHA-256 pendiente**. Imager 2.0.12 con SHA-256 comprobado (valor no registrado). |
| B5 | Medidor USB de potencia: ¿existe? Si no, energía = no disponible | R-049 |
| B6 | Límites de seguridad (temperatura, timeouts, espacio) definidos antes de pruebas finales | R-038 |

## Secuencia G0 (entorno)
1. Resolver B1–B4. Grabar imagen con Raspberry Pi Imager (reescribe toda la tarjeta); verificar y registrar hash.
2. Arrancar con fuente estable; acceso SSH con validación de huella; sin secretos en Git (R-026).
3. Ejecutar `scripts/diagnostics/collect_inventory.sh` por SSH y guardar las salidas originales en `hardware/inventory/<fecha>/`.
4. Línea base de reposo ≥ 10 min (R-022). Respaldar imagen limpia.

## Secuencia G1 (factibilidad por motor, uno a la vez)
Por motor y versión: arquitectura/binario → inicio → conexión externa → inserción → consulta → persistencia tras reinicio → apagado → memoria basal y bajo consulta → exportar logs/config → desinstalar/restaurar y verificar ausencia (R-013, R-028). Resultado PASS/FAIL con causa en `results/` (feasibility.csv, esquema por definir con el runner).

- **MongoDB:** los binarios oficiales ARM64 modernos requieren ARMv8.2-A; el Cortex-A53 no la cumple (S02, por reconfirmar en documentación vigente). El binario comunitario 7.0.40 es solo candidato (S03): verificar procedencia, licencia, hash, `file`, dependencias, ejecución sin root. Si no es viable, es un resultado de factibilidad: no se sustituye (R-014).
- **PostgreSQL:** versión del repositorio del OS limpio; `apt-cache policy postgresql`.

## Actualización 2026-11-27 — preparación de la microSD declarada por la estudiante
Evidencia: `hardware/evidence/EDGE-DB-microSD_declarado.md` (copia íntegra, SHA-256 `0f92f996e07e75db05341099c411cec38fe290d0c6b87e83542e9f2c99142f19`). Es un documento redactado con apoyo de otra herramienta de IA (AI-0004); describe acciones **declaradas, no verificadas por este repositorio**: no hay capturas, hashes de imagen ni salidas de comandos.

| # | Estado |
|---|---|
| B1 | **Declarado hecho:** microSD identificada como `bootfs (D:)`, 62,1 GB, distinta de `C:`; borrado confirmado en Imager. Sin evidencia fotográfica ni registro del modelo de la tarjeta. |
| B2 | **Declarado:** la estudiante afirma (2026-11-27) que sí hizo respaldo antes de borrar. **Sin evidencia en el repositorio**: faltan ubicación, fecha, tamaño y SHA-256 del respaldo, y quién lo autorizó. Mientras no conste, R-021 no puede darse por verificada; no se afirma infracción. La tarjeta ya fue regrabada, así que no es recuperable el estado previo salvo por ese respaldo. |
| B3 | Autorización confirmada por la estudiante en chat; fecha y evidencia pendientes. |
| B4 | **Parcial.** Imager 2.0.12 con SHA-256 comprobado (valor no registrado). Imagen: Raspberry Pi OS Lite 64 bits; la consola mostró **Debian GNU/Linux 13**, no Bookworm (el candidato de R-024). Identificada por `/etc/rpi-issue` (referencia 2026-10-06; ver `hardware/evidence/versiones_declaradas_2026-11-27.md`). Falta URL oficial y SHA-256 del archivo de imagen. |

### Hallazgos que requieren decisión o registro
1. **MongoDB remoto: no adoptado.** El documento sugiere usar un servidor MongoDB remoto. Eso contradice R-014 y el protocolo (no sustituir el motor ni usar un servicio remoto; el motor debe correr en la Raspberry). Operación afectada: la factibilidad de MongoDB. Hasta que se pruebe el binario comunitario (S03) o se documente un FAIL real, no hay resultado de factibilidad. Que el binario oficial no soporte el Cortex-A53 está respaldado por documentación (ver `knowledge/references/sources.csv`), pero no equivale a un FAIL medido de MongoDB en esta unidad.
2. **Debian 13 (Trixie)** cambia las bibliotecas disponibles para el binario comunitario: reevaluar la compatibilidad (S15) antes de fijar el OS.
3. **USB Gadget (RNDIS) activado** en la Pi: es un cambio de configuración (arranque/módulos) que debe constar en el inventario, y define la ruta de red de pruebas. El benchmark y la telemetría deben decidir y registrar si usan USB o Wi-Fi (R-048); no mezclar. El Wi-Fi sigue **sin verificar**.
4. **Incidencia declarada:** fallo de `cloud-config.service` en el arranque tras repreparar la tarjeta. Sin log guardado: capturarlo en el primer inventario (G0).
5. **SSH con contraseña:** aceptable para la fase de preparación; validar la huella del host y evaluar clave pública antes del benchmark (R-026). No guardar credenciales en el repositorio.
6. Alimentación: confirmar si la Pi se alimenta por PWR IN estable mientras el puerto de datos se usa para USB (R-022, R-025).

## Actualización 2026-11-27 (G0, inventario)
Inventario inicial recibido: `hardware/inventory/2026-11-27/raw_inventory.txt`; interpretación y límites en `observaciones.md` de la misma carpeta. Sigue **sin cumplirse G0**: faltan respaldo/autorización documentada, hash de la imagen, microSD (marca/modelo), fuente, temperatura ambiente, red/RTT y línea base de reposo ≥ 10 min. Hallazgos que cambian el plan: SO Debian 13 (no Bookworm), PSI no disponible, 415 MiB de RAM visibles.

### Estado G0 tras la tercera lectura (2026-11-27)
- Cubierto con salida de terminal pegada: OS, kernel, firmware, CPU, RAM, swap/zram, almacenamiento, servicios y timers, reloj/NTP, red, identificadores de la microSD, `config.txt`, `cmdline.txt`.
- **Pendiente:** línea base de reposo ≥ 10 min; temperatura ambiente; fuente y cable; marca/modelo/clase de la microSD (etiqueta física); SHA-256 de la imagen; evidencia del respaldo; decisión de servicios/timers; ruta de red única (USB o Wi-Fi); medidor de potencia.
- La línea base debe medirse **después** de congelar la configuración de servicios y de red.

### Línea base B-001 (2026-11-27)
Recibida y analizada (`hardware/inventory/2026-11-27/`). Cumple duración y continuidad; **no cierra G0**: configuración de servicios no confirmada, overhead del muestreador sin medir, ambiente sin fuente, respaldo e hash de imagen sin evidencia. Ver `observaciones.md`.

### Decisiones del 2026-11-28
Ver `protocol/decisions/ADR-0002-entorno-g0.md`: ruta de red Wi-Fi; ningún servicio modificado; ambiente de 24 °C procedente de app del clima (no cumple R-040).

### Automatización (2026-11-28)
Los pasos de G0 (congelación de servicios, inventario, línea base, RTT) se ejecutan con `python -m edgebench g0 …` (ver `protocol/decisions/ADR-0003-automatizacion-g0.md`). Implementación **probada solo con SSH simulado**; la primera ejecución real sobre la Pi está pendiente.
