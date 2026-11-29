# Candidato A: MongoDB Community 4.4.29 oficial (arm64)
Fecha: 2026-11-28 (hora local, Pi sin RTC; la hora de la Pi viene de NTP). Evidencia DECLARADA: salidas pegadas por la estudiante desde la Pi; no capturadas por código.

- Origen: https://fastdl.mongodb.org/linux/mongodb-linux-aarch64-ubuntu2004-4.4.29.tgz (HTTP 200, 70,204,313 bytes)
- SHA-256 publicado por MongoDB (archivo .sha256) = calculado en la Pi: fa1c6f8758aba1624d3f3b2f7cc2e99b14e682fac9495c42c9a3c50c8a8697f5 (sha256sum -c: OK)
- Binario: ELF 64-bit aarch64, dinámico, BuildID abb2e3882d8cd21c8dc121ca5e82f04ba4fe895b
- Dependencia: libssl.so.1.1 / libcrypto.so.1.1 ausentes en Debian 13. Se extrajeron SIN instalar, en carpeta temporal, de
  libssl1.1_1.1.1w-0+deb11u8_arm64.deb (archive.debian.org/debian-security), SHA-256 0fba4e602e499c97c4b623bd56295115667c312ff583221a71b476dd6983a5e0
  = SHA256 del índice Packages.xz de bullseye-security para la misma versión.
- Con las bibliotecas resueltas (ldd sin "not found"): `mongod --version` -> "Illegal instruction", exit=132.
- dmesg (filtro undefined|illegal|sigill): sin líneas.

RESULTADO: FAIL (incompatibilidad de instrucciones; no es dependencia faltante). No se sustituye silenciosamente (R-014): se pasa al candidato B por la regla de selección acordada.
Limitaciones: no se identificó la instrucción exacta; el archivo .sha256 y las carpetas del intento se borraron al limpiar (los hashes quedan aquí).
