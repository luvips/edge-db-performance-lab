# Herramientas de IA usadas

- **Asistente:** Claude Sonnet 5.5 (Anthropic), con acceso a shell sobre una copia montada del repositorio, búsqueda web, lectura de PDF y, al final, el navegador para editar el proyecto de Overleaf.
- **Para qué:** código de pruebas (`src/`, `tests/`), scripts de PowerShell y de la Pi (`scripts/`), análisis (`scripts/analysis`), EdgeScope, registros de G0 y de desviaciones, borradores del reporte y estimaciones por cálculo.
- **Qué no hizo:** no ejecutó nada en la Raspberry Pi (la estudiante corrió cada script y pegó la salida), no escribió contraseñas, no simuló datos y no dio la revisión humana (R-064). Esa revisión sigue a cargo de la estudiante.
- **Agentes y skills:** `.claude/agents/kfc/` es una plantilla genérica de flujo por especificaciones que está en el repositorio; la auditoría no registra que haya intervenido en los resultados. No hay skills propias versionadas. El entorno de la IA ofrece skills de documentos que no forman parte de este repositorio.
- **Registro:** `auditoria/ai_interventions.csv` y `auditoria/verifications.csv`.
