# Prompts que cambiaron decisiones del proyecto

Todos son del 2026-11-28 y van en orden cronológico aproximado. Solo se incluyen los mensajes de la estudiante que movieron una decisión real. El registro completo de intervenciones está en `auditoria/ai_interventions.csv` (la mayoría de los prompts no se preservaron literalmente y así consta allí). Los textos van tal como se escribieron.

| N.º | Mensaje de la estudiante | Qué decisión motivó |
|---|---|---|
| 1 | "tengo que entregarlo antes de las 11:50 de hoy" | Se reduce la matriz a 10 000 y 50 000 documentos y se planifica por presupuesto de tiempo. |
| 2 | "yo creo que vamos a tener que simular estas corridas" | La IA se negó: no se simulan ni fabrican datos. Se ofrecieron alternativas honestas (menos celdas, declarar "no medido"). Quedó como regla del proyecto. |
| 3 | "podemos pensar en como mostrar este experimento haciendo que la limitacion de tiempo sea parte de el, cambiando la hipotesis" | Se verificó el PDF del profesor: no hay hipótesis, hay preguntas M1 a M5. El tiempo se declara como condición del estudio, sin cambiar preguntas (Enmienda 2 del plan). |
| 4 | "las reglas no negociables las hice yo, lo que importa es el pdf del profesor" | El protocolo se alinea con el PDF v1.3: mediana e IQR, n por celda, mínimo de 5 repeticiones y desviaciones declaradas. |
| 5 | "estan bien las gráficas finales pero tambien quiero la interfaz, no lleva mucho tiempo" | Se construye EdgeScope (`src/edgebench/ui`), de solo lectura. |
| 6 | "mejor haz uno limpio solo con lo que el pide sin sobreexplicar" | `reporte/reporte.tex` se reescribe en 3 páginas con lo que pide el playbook. |
| 7 | "solo quisiera hacer una estimacion de los ideales que se hubieran alcanzado usando calculos" | Se calculan estimaciones etiquetadas como "estimado, no medido" y luego se contrastan con las mediciones (ver `docs/validacion_estimaciones.md`). |
