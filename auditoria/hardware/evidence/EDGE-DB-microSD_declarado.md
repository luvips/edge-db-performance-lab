# EDGE-DB — Preparación de la microSD

## Estado al 27 de noviembre de 2026

Windows identificó bootfs (D:) como unidad extraíble. Imager la identificó como SDXC SCSI Disk Device, de 62,1 GB. Windows-SSD (C:) quedó fuera de la lista con la exclusión de unidades del sistema activada. La tarjeta apareció inicialmente como Solo lectura y después quedó disponible para escritura.

Se comprobó el SHA-256 del instalador oficial de Imager 2.0.12. Tras confirmar el borrado, Imager mostró «Escritura completa» para Raspberry Pi OS Lite (64 bits) y expulsó la microSD automáticamente. La pantalla final confirmó que se aplicaron las personalizaciones de nombre de equipo, localización, cuenta, Wi-Fi y SSH. En la configuración de SSH se observó autenticación por contraseña.

El primer arranque se verificó por HDMI. La consola mostró Debian GNU/Linux 13, el hostname edge-db y el aviso de inicio de sesión. La pantalla solo mostró direcciones locales de bucle invertido (127.0.1.1 y ::ffff:127.0.1.1). Windows no pudo resolver edge-db.local. El acceso por Wi-Fi quedó sin verificar. El acceso por SSH se comprobó posteriormente por USB.

## Imagen y compatibilidad

Seleccionar **Raspberry Pi Zero 2 W** y **Raspberry Pi OS Lite (64 bits)**. Raspberry Pi incluye el Zero 2 W entre los modelos compatibles con la edición de 64 bits. El Cortex-A53 es ARMv8-A y MongoDB 5.0 y posteriores requieren al menos ARMv8.2-A en ARM64. Por ello, esta placa puede ejecutar el sistema operativo y usar un servidor MongoDB remoto para EDGE-DB. [Raspberry Pi OS](https://www.raspberrypi.com/software/operating-systems/) · [Zero 2 W](https://www.raspberrypi.com/documentation/computers/zero.html) · [Requisitos de MongoDB](https://www.mongodb.com/docs/manual/administration/production-notes/#arm64)

## Grabación y verificación

1. Abrir [Raspberry Pi Imager](https://www.raspberrypi.com/software/raspberry-pi-os/) y seleccionar el dispositivo y la imagen anteriores.
2. En Administración de discos, identificar el disco físico que contiene `bootfs (D:)` y anotar su capacidad total. Compararlo con el disco que contiene `Windows-SSD (C:)` y cotejar modelo, letra y capacidad con la opción de almacenamiento de Imager.
3. Personalizar la imagen con el hostname `edge-db`, el usuario `edgelab` y SSH habilitado. Introducir localmente la contraseña de la cuenta y los datos de una red Wi-Fi de 2,4 GHz. Elegir el país donde se usará la Raspberry Pi y el método de autenticación SSH. [Documentación de Imager](https://www.raspberrypi.com/documentation/computers/imager.html)
4. Revisar en Imager el lector, la unidad y la capacidad seleccionados. Obtener confirmación para borrar ese medio antes de iniciar la escritura.
5. Esperar que Imager complete la escritura y su verificación. Expulsar la microSD e instalarla en la Raspberry Pi apagada.
6. Encender la Raspberry Pi y, desde la misma red, probar `ssh edgelab@edge-db.local`. En la sesión, comprobar `hostname` (debe devolver `edge-db`), `whoami` (`edgelab`), `uname -m` (`aarch64`) y `cat /etc/os-release`. Si el nombre local no resuelve, usar la dirección IP asignada por el router.

## Prueba de SSH por USB

El controlador Raspberry Pi USB RNDIS quedó instalado en Windows. Después de volver a preparar la microSD, la consola de edge-db mostró que arrancaron OpenSSH y rpi-usb-gadget-ics.service. También registró un fallo en cloud-config.service y completó la etapa final de cloud-init. En la prueba desde Windows no se detectó el adaptador RNDIS y la conexión a 10.12.194.1:22 agotó el tiempo. El enlace USB y el inicio de sesión se comprobaron en una prueba posterior.

En la revisión posterior Windows detectó Raspberry Pi USB Remote NDIS Network Device y obtuvo 10.12.194.9/28. La Pi respondió en 10.12.194.1:22 con OpenSSH 10.0p2 (Debian 13). El usuario confirmó que pudo iniciar sesión como edgelab desde Windows con el comando ssh edgelab@10.12.194.1.
