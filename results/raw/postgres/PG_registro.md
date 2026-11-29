# PostgreSQL JSONB en la Pi Zero 2 W - registro de instalacion (2026-11-28 ~16:53-17:10 local)
Fuente: PG_instalacion_salida.txt (salida capturada por scripts del repo; contiene ruido de terminal por un paginador abierto, ver abajo).

- Metodo: apt (Debian 13 trixie, arm64) con `--no-install-recommends postgresql`; 27.5 MB descargados.
- Paquetes instalados (dpkg): libpq5 17.12-0+deb13u1, postgresql 17+278+deb13u1, postgresql-17 17.12-0+deb13u1, postgresql-client-17 17.12-0+deb13u1,
  postgresql-client-common 278+deb13u1, postgresql-common 278+deb13u1, postgresql-common-dev 278+deb13u1. (Para `apt purge` al cerrar la etapa.)
- Cluster: 17/main, puerto 5432, online, datos /var/lib/postgresql/17/main, log /var/log/postgresql/postgresql-17-main.log. Servicio habilitado al arranque.
- Rol y BD: `edgebench` (LOGIN, contrasena DESECHABLE generada por el script; vive solo en artifacts/pg/dsn.txt, fuera de Git) y base `edgebench`.
- Ajustes aplicados (conf.d/edgebench.conf) y VERIFICADOS con SHOW: shared_buffers=64MB, work_mem=4MB, max_connections=20, listen_addresses=localhost.
  Tambien en el archivo: maintenance_work_mem=32MB (no verificado con SHOW). Valores INICIALES sugeridos por la IA, no validados: se ajustan con el piloto.
  Durabilidad intacta (fsync/synchronous_commit por defecto).
- Memoria de la Pi tras instalar: 415 MiB totales; ~131-156 MiB libres, 238-250 MiB disponibles (lectura puntual).
- Incidencia: la primera ejecucion abrio un paginador (less) en `psql SHOW` bajo `ssh -t`; la instalacion ya estaba completa. Se corrigio con PAGER=cat y psql -P pager=off.
  `sudo` de edgelab pide contrasena (no es NOPASSWD): el monitor no puede detener PostgreSQL por sudo -n (solo registra STOP_THROTTLE).
- sudo y la instalacion fueron autorizados explicitamente por la estudiante.

## Factibilidad escalada (2026-11-28 17:12-17:13 local, Wi-Fi + tunel SSH 127.0.0.1:5433 -> Pi:5432)
Fuentes: PG_escala_salida.txt, ../feasibility.csv, ../loads.csv. Version reportada por el motor: 17.12 (Debian 17.12-0+deb13u1).

| Nivel | Conexion | Carga (COPY) | Q1 vs referencia Python | Q2 vs referencia Python | Almacenado (total) |
|---|---|---|---|---|---|
| 1,000 | PASS | PASS | PASS | PASS | 0.9 MB |
| 5,000 | PASS | PASS | PASS | PASS | 4.7 MB |
| 10,000 | PASS | PASS | PASS | PASS | 9.1 MB |
| 25,000 | PASS | PASS | PASS | PASS | 22.1 MB |
| 50,000 | PASS | PASS | PASS | PASS | 43.4 MB |

Estabilidad (monitor 5 s, 26 muestras ~130 s): temp_max 42.4 C, MemAvailable minima 190,816 kB, throttled siempre 0x0, servicio vivo en todas las muestras,
sin STOP_THROTTLE. Mismo boot_id que antes (909a0cef-aa08-4af8-9b38-c38031c3761d): sin reinicio de la Pi durante la prueba. dmesg sin lineas de OOM.
Log de PostgreSQL: arranque normal, checkpoints normales, sin ERROR/FATAL en las ultimas lineas capturadas (no se reviso el log completo).

LIMITACIONES: los segundos que imprime el script incluyen red, tunel, ANALYZE y calculo de la referencia en el PC: NO son rendimiento.
Los tamanos almacenados no son comparables directamente con MongoDB (compresion y mecanismos distintos; no se concluye nada de ellos).
Factibilidad de 1 cliente, sin repeticiones ni carga sostenida. Ventana de monitor ~130 s. Falta: persistencia tras reinicio del cluster con 50,000.
ANALYZE se ejecuta tras la carga en PostgreSQL y no tiene equivalente en MongoDB (asimetria documentada, ver decisiones de indices).

## Persistencia tras reinicio del cluster con 50,000 documentos (2026-11-28 17:25-17:27 local)
Fuentes: PG_reinicio_50000_salida.txt, ../feasibility.csv (fila 23:26:43Z, phase=after_restart, 50000: PASS en conexion, conteo, Q1 y Q2).
Reinicio: `sudo systemctl restart postgresql@17-main` (cierre limpio gestionado por systemd/pg_ctl). La Pi NO se reinicio (boot_id 909a0cef-aa08-4af8-9b38-c38031c3761d antes y despues).
Estabilidad: temp 36.5-39.7 C, throttled 0x0 en todas las lecturas, dmesg sin OOM. MemAvailable 250-261 MB (lectura puntual).
Nota de proceso: el primer intento de este script se corto por un aviso de ssh -t tratado como error por PowerShell (corregido con -q); el reinicio de ese intento SI ocurrio.
LIMITES: solo reinicio limpio; NO se probo corte de alimentacion (no se repite deliberadamente: riesgo para la microSD). Log completo de PostgreSQL aun en la Pi (por copiar antes de purgar).

## Cierre de la etapa PostgreSQL (2026-11-28 17:33-17:36 local)
Fuentes: PG_limpieza_salida.txt, PG_main.log, PG_feas_monitor.csv.
- Cluster detenido (systemctl stop): sin procesos postgres tras detener. Log y monitor copiados al PC; hash del paquete igual en la Pi y el PC (5b66ae0dcafb94a277b4b98eccfd56c2d6083154dd3c27f398e4f3372dea7d7e).
- PG_main.log: 75 lineas, 0 entradas ERROR/FATAL/PANIC. SHA-256 3bea31d0b5c8787c608e79a1c77d8481d4224fe2a1ea4e9f48e89623adad5539.
- PG_feas_monitor.csv SHA-256 ab3a4ee47696a6895183b3e994ba4b84af1049f5dfef79ff489fad4996474d45.
- apt purge de los 7 paquetes instalados (libpq5, postgresql, postgresql-17, postgresql-client-17, postgresql-client-common, postgresql-common, postgresql-common-dev).
  dpkg aviso que /var/lib/postgresql y /etc/postgresql no estaban vacios; se borraron con rm -rf de esas 3 rutas exactas (/var/lib, /etc, /var/log de postgresql) tras verificar el hash de la copia.
- Verificacion: sin procesos, puerto 5432 libre, sin paquetes postgresql/libpq, directorios inexistentes, ~/trials inexistente. / 57G, 2.5G usados (antes 2.3G).
- RESTOS: unidad systemd `system-postgresql.slice` (active, vacia; desaparece al reiniciar); usuario del sistema `postgres` (uid 102, grupos postgres y ssl-cert).
- Paquetes huerfanos simulados por `apt-get -s autoremove` (NO eliminados): libipc-run-perl, libio-pty-perl, libjson-perl, libllvm19, libxslt1.1, libz3-4, ssl-cert.
  Pendiente: comparar con /var/log/apt/history.log para saber cuales instalo PostgreSQL y purgar solo esos.

## Purga de dependencias huerfanas (2026-11-28 ~17:41-17:43 local)
Fuente: PG_apt_history.txt. /var/log/apt/history.log mostro que el comando `apt-get install -y -q --no-install-recommends postgresql` (17:00:34) instalo,
ademas de los 7 paquetes de PostgreSQL, 7 dependencias AUTOMATICAS: ssl-cert, libllvm19, libjson-perl, libz3-4, libipc-run-perl, libxslt1.1, libio-pty-perl.
Coinciden con la simulacion `apt-get -s autoremove` (que no proponia nada mas). Se purgaron SOLO esos 7 con `apt-get purge` (sin autoremove).
Resultado: verificacion `sin_restos`, `apt-get -s autoremove` = 0 candidatos, / 57G con 2.3G usados (igual que antes de instalar PostgreSQL).
Nota: el comando se ejecuto dos veces (la 2a vio "not installed, so not removed" para los 7): sin efecto adicional.
RESTOS que siguen: usuario del sistema `postgres` (uid 102) y la unidad `system-postgresql.slice` (vacia; desaparece al reiniciar). Pendiente decision de la estudiante sobre el usuario.
