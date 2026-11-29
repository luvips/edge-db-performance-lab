# DEV-003 — Matriz reducida por límite de tiempo (2026-11-28)

## Qué se desvía
- Playbook v1.3: niveles candidatos 1000/5000/10000/25000/50000; mínimo 5 repeticiones válidas por celda final.
- Ejecutado: tamaños 10000 y 50000; consultas Q1 y Q2; 1 cliente.
  - 10000: 5 repeticiones por motor (cumple el mínimo).
  - 50000: 3 repeticiones por motor (NO cumple el mínimo; resultados exploratorios).
- No medidos: 1000, 5000, 25000; concurrencia >1; energía (sin medidor).

## Causa
Fecha de entrega del 2026-11-28 (23:50 supuestas). Cada repetición dura ~2.5–4 min (ventana de medición más reposo térmico) en una sola Pi.

## Otras desviaciones relacionadas (ya registradas en PLAN_reducido_2026-11-28.md)
- Criterio de >=1000 operaciones por ventana no cumplido (Q1: ~92 ops/60 s a 10k; ~47 ops/150 s a 50k).
- Protocolo corregido tras el piloto: cooldown_s=10 más espera de reposo térmico (<=46 C); corridas con cooldown 120 s se clasifican como PILOTO.
- Una sola placa sin disipador; fuente de 5 V por debajo de 2.5 A recomendados; MongoDB comunitario 7.3.4 (riesgo LSE); latencias incluyen Wi-Fi y túnel SSH.

## Tratamiento en el reporte
Celdas con n<5 se etiquetan "exploratorio". Los tamaños no medidos aparecen como "no medido"; cualquier valor modelado va en tabla aparte "estimado, no medido". Ningún valor se simula.

## Incidentes de ejecución (2026-11-28, etapa PostgreSQL a 50000)
- Tras Q1 r2 (21:42) el script del PC dejó de avanzar ~20 min sin error visible; la Pi estaba sana (41.9 C, throttled=0x0, uptime 3:32). Se interrumpió y se relanzó con -RepInicial 3.
- El primer relanzamiento abortó (puerto 5433 ocupado por el túnel SSH colgado) y SOBRESCRIBIÓ el texto de `B_pg_final_50000_salida.txt` (se perdió la narración de r1 y r2). Los datos de r1 y r2 siguen íntegros en results/raw/runs.csv y results/raw/runs/<run_id>/. El log posterior está en `B_pg_final_r3_50000_salida.txt`.
- Q1 a 50000 de PostgreSQL proviene de DOS sesiones (r1-r2 y r3-r5): el script recargó y revalidó el dataset entre ambas (estado de caché distinto). Q2 a 50000 proviene solo de la segunda sesión.
- MongoDB a 50000 quedó en n=3 por tiempo (no se reinstala MongoDB para r4-r5).

## Actualización 2026-11-29
Después de la entrega se midieron 5 000 y 25 000 documentos solo en PostgreSQL (n=3); ver DEV-004. La matriz de MongoDB sigue en 10 000 y 50 000.
