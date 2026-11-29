# EDGE-DB Performance Lab — MongoDB vs. PostgreSQL (JSONB) en una Raspberry Pi Zero 2 W

Proyecto de la materia Bases de Datos en la Nube (UPCH). Autora: Luvia Magali Hidalgo Garcia. Caracteriza dos consultas documentales (Q1 y Q2) sobre MongoDB 7.3.4 (compilación comunitaria) y PostgreSQL 17.12 (JSONB) en una sola Raspberry Pi Zero 2 W **sin disipador**, con cliente, ejecutor y colector en un PC. Sigue el playbook v1.3 del profesor (preguntas de investigación M1 a M5).

## Estado
- **Entrega a tiempo:** 10 000 y 50 000 documentos, un cliente, ambos motores. n=5 por celda a 10 000 y en Q1 de PostgreSQL a 50 000; n=3 (exploratorio) en el resto. Reporte: `reporte/reporte.pdf` (fuente `reporte/reporte.tex`).
- **Entrega extemporánea:** matriz completa (1 000, 5 000, 10 000, 25 000 y 50 000 documentos; Q1 y Q2; MongoDB y PostgreSQL), n=5 en las 20 celdas, sin corridas excluidas. Ver `protocol/deviations/DEV-004_resultados_extemporaneos.md` y `reporte/adenda_extemporanea.pdf`.
- **No medido:** MongoDB a 1 000, 5 000 y 25 000, PostgreSQL a 1 000, concurrencia mayor que uno, energía y segunda placa con disipador. Nada se simuló: lo no medido está declarado como tal. Las estimaciones por cálculo están etiquetadas y contrastadas en `docs/validacion_estimaciones.md`.

## Estructura
| Ruta | Contenido |
|---|---|
| `src/edgebench/` | Código de las pruebas: generador del dataset, consultas Q1/Q2, validación, ejecutor, seguridad, telemetría, motores y EdgeScope (`ui/`, interfaz de solo lectura) |
| `tests/` | Pruebas unitarias (el fixture de telemetría está marcado como sintético) |
| `configs/`, `dataset/manifest.json` | Configuración del experimento y hashes del dataset (el `.jsonl` se regenera desde la semilla) |
| `scripts/` | Herramientas: PowerShell que ejecuta la estudiante, scripts de la Pi y `analysis/` (resumen con mediana e IQR, tablas y figuras) |
| `results/raw/` | Evidencia: CSV de corridas, `runs/<run_id>/` (telemetría, operaciones, `run.json`), G0, pilotos y logs de los motores. Los archivos `_INVALIDO` se conservan junto con `ERRATA_2026-11-28.md` |
| `results/analysis/` | Resumen por celda (mediana, IQR, n) |
| `protocol/deviations/` | Desviaciones declaradas (DEV-003, DEV-004) |
| `auditoria/` | Registro de intervenciones de IA y verificaciones, plan de factibilidad y evidencia de hardware. La revisión humana (R-064) está pendiente |
| `docs/` | Herramientas de IA usadas, prompts importantes y validación de estimaciones |
| `knowledge/` | Contexto y plan de investigación que guiaron la implementación |
| `reporte/` | Reporte entregado (LaTeX y PDF), adenda extemporánea y `reporte/completo/` (versión ampliada con las 20 celdas, n=5) |
| `.claude/agents/` | Plantilla genérica de agentes por especificaciones; no hay registro de que haya intervenido en los resultados |

## Reproducir
```powershell
python -m pytest tests
python scripts/analysis/resumen_corridas.py     # results/analysis/resumen_corridas.csv y .md
python scripts/analysis/generar_reporte.py      # tablas y figuras en reporte/
```
Medir de nuevo requiere la Pi, SSH por clave y los scripts de `scripts/` (la contraseña de PostgreSQL es desechable y se guarda fuera de Git, en `artifacts/`).

## Limitaciones principales
Una sola placa y una sola unidad por motor; un cliente; fuente de 1,55 A por debajo de los 2,5 A recomendados; microSD con especificaciones sin verificar; latencias que incluyen Wi-Fi y un túnel SSH; motores medidos en orden fijo; MongoDB comunitario con riesgo de instrucciones LSE; pocas operaciones por ventana en Q1 a 50 000 (41–47).
