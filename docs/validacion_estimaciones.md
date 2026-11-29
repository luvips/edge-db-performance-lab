# Estimaciones por cálculo frente a mediciones posteriores (PostgreSQL, un cliente)

Antes de medir 5 000 y 25 000 documentos se estimaron por cálculo (Q1 proporcional al volumen; Q2 con una potencia ajustada a los puntos de 10 000 y 50 000). Después se midieron con n=3. Esta tabla compara ambas cosas; las estimaciones no se usan como resultados.

| Celda | p50 estimado (rango) | p50 medido | qps estimado | qps medido | p95 estimado | p95 medido |
|---|---|---|---|---|---|---|
| Q1, 5 000 | 317 (244–394) | 312 | 3,16 | 3,17 | 333 | 330 |
| Q1, 25 000 | 1 584 (1 221–1 970) | 1 609 | 0,63 | 0,61 | 1 660–2 300 | 1 653 |
| Q2, 5 000 | 74 (60–89) | 89 | 13,4 | 11,1 | 93 | 118 |
| Q2, 25 000 | 257 (206–308) | 247 | 3,89 | 3,99 | 320 | 279 |

- **Q1 se estimó muy bien** (errores de p50 de 2 % o menos): confirma un costo casi proporcional al volumen en 5 000 a 25 000 documentos.
- **Q2 a 5 000 se subestimó** (el p50 medido queda en el extremo superior del rango): hay costos fijos a tamaños pequeños que el modelo de potencia no captura.
- **El punto donde PostgreSQL empieza a escribir a disco en Q1 no está entre 10 000 y 25 000** (inferencia hecha con datos de un tercero, que no se confirmó). La escritura medida por corrida fue 4,8 MB (10 000), 18,7 MB (25 000) y 1 145 MB (50 000): el salto ocurre entre 25 000 y 50 000.
- MongoDB (1 000, 5 000 y 25 000) y PostgreSQL a 1 000 se midieron después con n=5 (ver `reporte/adenda_extemporanea.pdf`). Las cifras estimadas para esas celdas no se conservaron en el repositorio, por lo que no se contrastan aquí: los valores medidos sustituyen a cualquier estimación.
