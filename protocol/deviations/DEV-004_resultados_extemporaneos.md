# DEV-004 — Resultados posteriores a la entrega (entrega extemporánea)

Estado: ABIERTA. Redactada por IA (Claude) a petición de la estudiante; requiere revisión humana (R-064).

## Hecho
El reporte principal se entregó dentro del plazo (28 de noviembre, 23:50) con 10 000 y 50 000 documentos. Después de la fecha de entrega se completó, con el mismo protocolo final (cooldown 10 s más reposo térmico, un cliente), la matriz del playbook: 1 000, 5 000, 10 000, 25 000 y 50 000 documentos, Q1 y Q2, en MongoDB 7.3.4 y PostgreSQL 17.12. Resultado: **n=5 repeticiones válidas en las 20 celdas**, sin corridas excluidas (`results/analysis/resumen_corridas.md`).

Ventanas de medición: 60 s (1 000, 5 000 y 10 000), 120 s (25 000) y 150 s (50 000).

Estos resultados **no forman parte del reporte entregado a tiempo**. Se documentan aquí y en `reporte/adenda_extemporanea.pdf`.

## Qué se midió después de la entrega
- Celdas nuevas: MongoDB a 1 000, 5 000 y 25 000; PostgreSQL a 1 000.
- Celdas completadas a n=5: MongoDB a 50 000 (r4–r5); PostgreSQL a 5 000 y 25 000 (r4–r5) y Q2 a 50 000 (r1–r2, ahora n=5 en total).
- Sin cambios: MongoDB a 10 000, PostgreSQL a 10 000 y Q1 a 50 000 (ya tenían n=5 en el reporte entregado).

## Condiciones y diferencias con el reporte entregado
- **Sesiones distintas.** Los motores se desinstalaron y reinstalaron en la misma placa entre sesiones (un solo motor a la vez). MongoDB a 50 000, y PostgreSQL a 5 000, 25 000 y Q2 a 50 000, combinan repeticiones de dos sesiones. No se descarta un efecto de sesión; los IQR son pequeños.
- **Ejecución automática.** Las corridas finales las orquestó `scripts/experimento_completo.ps1` (instalar, medir, limpiar, por motor), con la contraseña de sudo solo en memoria.
- **Incidente 2026-11-29.** La primera ejecución se detuvo cuando una llamada ssh sin tiempo máximo se quedó esperando (probable suspensión del PC o corte de Wi-Fi); el límite de tiempo del paso la mató horas después. No se perdió ni alteró ningún dato: las corridas registradas estaban `completed`, no hubo ninguna parcial, y se reanudó con `-Preset Reanudar`. Se añadió `ConnectTimeout` y `ServerAlive*` a las llamadas ssh.
- **Temperatura.** El máximo absoluto de todo el experimento pasó a 56,4 °C (PostgreSQL, Q1, 25 000), frente a los 55,3 °C citados en el reporte entregado; sin *throttling*.
- **Escritura a la microSD.** PostgreSQL Q1: 0,2 MB (5 000), 4,8 MB (10 000), 55 MB (25 000) y 1 145 MB (50 000) por corrida; MongoDB entre 1,2 y 2,9 MB en todos los tamaños. Con n=5, la cifra de 25 000 (55 MB) sustituye a la de n=3 (18,7 MB).
- Misma placa sin disipador, misma fuente y misma red.

## Qué sigue sin medirse
Concurrencia mayor que uno, energía y segunda placa con disipador.
