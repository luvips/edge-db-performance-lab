# DEV-004 — Resultados posteriores a la entrega (entrega extemporánea)

Estado: ABIERTA. Redactada por IA (Claude) a petición de la estudiante; requiere revisión humana (R-064).

## Hecho
El reporte principal se entregó dentro del plazo con 10 000 y 50 000 documentos. Terminada la entrega se midieron, con el mismo protocolo final (cooldown 10 s más reposo térmico, un cliente, n=3 por celda) y solo en PostgreSQL 17.12:
- 5 000 documentos (ventana de 60 s): Q1 y Q2.
- 25 000 documentos (ventana de 120 s): Q1 y Q2.

Esos resultados **no forman parte del reporte entregado a tiempo**. Se documentan aquí y en `reporte/adenda_extemporanea.pdf` como entrega extemporánea.

## Qué sigue sin medirse
- MongoDB a 1 000, 5 000 y 25 000 documentos, y PostgreSQL a 1 000: no se midieron. Cambiar de motor exige desinstalar uno e instalar el otro en la única placa.
- Concurrencia mayor que uno, energía y segunda placa con disipador.

## Condiciones
n=3 (por debajo del mínimo de 5 del playbook): exploratorio. Misma placa sin disipador, misma fuente y misma red que en el reporte principal. No se simuló ni se estimó nada que se presente como medido; las estimaciones previas están en `docs/validacion_estimaciones.md`, etiquetadas como tales.
