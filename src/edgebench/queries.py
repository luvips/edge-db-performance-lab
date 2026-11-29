"""Q1 y Q2: implementación de referencia en Python y consultas por motor (R-031, R-032).

Q1  desanidar items, price > 50 (estricto), subtotal = qty*price, agrupar por (country, category): suma, promedio, conteo.
Q2  status='completed' y timestamp en [start, end) (intervalo semiabierto, UTC), ordenar final_total DESC con
    desempate order_id ASC (comparación binaria), Top-`limit`. Puede devolver menos filas si hay menos elegibles.
Ninguna consulta usa índices más allá de la clave (política del piloto) ni ORDER BY en Q1 (no es parte de la semántica).
Las fechas se comparan como cadenas ISO-8601 UTC de formato fijo, idéntico en ambos motores.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Iterable

PRICE_THRESHOLD = Decimal("50")


@dataclass(frozen=True)
class Q2Params:
    start: str
    end: str
    status: str = "completed"
    limit: int = 1000


def ref_q1(docs: Iterable[dict]) -> list[dict]:
    acc: dict[tuple[str, str], list] = {}
    for d in docs:
        country = d["customer"]["country"]
        for it in d["items"]:
            if it["price"] > PRICE_THRESHOLD:
                a = acc.setdefault((country, it["category"]), [Decimal(0), 0])
                a[0] += it["qty"] * it["price"]
                a[1] += 1
    return [{"country": k[0], "category": k[1], "total": v[0], "avg": v[0] / v[1], "n": v[1]} for k, v in sorted(acc.items())]


def ref_q2(docs: Iterable[dict], p: Q2Params) -> list[tuple[str, Decimal]]:
    rows = [(d["order_id"], d["payment"]["final_total"]) for d in docs
            if d["metadata"]["status"] == p.status and p.start <= d["timestamp"] < p.end]
    rows.sort(key=lambda r: (-r[1], r[0]))
    return rows[: p.limit]


PG_Q1 = """
SELECT o.doc->'customer'->>'country' AS country, i->>'category' AS category,
       SUM((i->>'qty')::int * (i->>'price')::numeric) AS total,
       AVG((i->>'qty')::int * (i->>'price')::numeric) AS avg,
       COUNT(*) AS n
FROM orders o CROSS JOIN LATERAL jsonb_array_elements(o.doc->'items') AS i
WHERE (i->>'price')::numeric > 50
GROUP BY 1, 2
"""

PG_Q2 = """
SELECT doc->>'order_id' AS order_id, (doc#>>'{payment,final_total}')::numeric AS final_total
FROM orders
WHERE doc#>>'{metadata,status}' = %(status)s AND doc->>'timestamp' >= %(start)s AND doc->>'timestamp' < %(end)s
ORDER BY (doc#>>'{payment,final_total}')::numeric DESC, (doc->>'order_id') COLLATE "C" ASC
LIMIT %(limit)s
"""


def mongo_q1() -> list[dict]:
    from bson.decimal128 import Decimal128
    sub = {"$multiply": ["$items.qty", "$items.price"]}
    return [
        {"$unwind": "$items"},
        {"$match": {"items.price": {"$gt": Decimal128("50")}}},
        {"$group": {"_id": {"country": "$customer.country", "category": "$items.category"},
                    "total": {"$sum": sub}, "avg": {"$avg": sub}, "n": {"$sum": 1}}},
    ]


def mongo_q2(p: Q2Params) -> list[dict]:
    return [
        {"$match": {"metadata.status": p.status, "timestamp": {"$gte": p.start, "$lt": p.end}}},
        {"$sort": {"payment.final_total": -1, "order_id": 1}},
        {"$limit": p.limit},
        {"$project": {"_id": 0, "order_id": 1, "final_total": "$payment.final_total"}},
    ]
