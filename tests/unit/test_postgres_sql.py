"""Valida PG_Q1/PG_Q2 contra la referencia Python usando un PostgreSQL de PRUEBA local (pgserver) con datos SINTÉTICOS.
Se omite si pgserver/psycopg no están instalados. No prueba MongoDB ni nada sobre la Pi."""
import json
import tempfile

import pytest

pgserver = pytest.importorskip("pgserver")
psycopg = pytest.importorskip("psycopg")

from edgebench import dataset, queries, validate  # noqa: E402

P = queries.Q2Params("2025-03-01T00:00:00Z", "2025-07-01T00:00:00Z", "completed", 1000)


def test_sql_equivale_a_referencia():
    from decimal import Decimal
    lines = list(dataset.iter_lines_gen(5, 1500)) if hasattr(dataset, "iter_lines_gen") else [dataset.dumps(dataset.generate_order(5, i)) for i in range(1500)]
    docs = [json.loads(l, parse_float=Decimal) for l in lines]
    with tempfile.TemporaryDirectory() as d:
        srv = pgserver.get_server(d, cleanup_mode="stop")
        with psycopg.connect(srv.get_uri()) as c:
            c.execute("CREATE TABLE orders(order_id text PRIMARY KEY, doc jsonb)")
            for l, dd in zip(lines, docs):
                c.execute("INSERT INTO orders VALUES (%s,%s::jsonb)", (dd["order_id"], l))
            c.execute("ANALYZE orders")
            q1 = c.execute(queries.PG_Q1).fetchall()
            q2 = c.execute(queries.PG_Q2, {"start": P.start, "end": P.end, "status": P.status, "limit": P.limit}).fetchall()
    assert q1 and q2
    r1 = validate.compare_q1(queries.ref_q1(docs), [{"country": a, "category": b, "total": t, "avg": v, "n": n} for a, b, t, v, n in q1])
    assert r1, getattr(r1, "detail", r1)
    r2 = validate.compare_q2(queries.ref_q2(docs, P), [(a, b) for a, b in q2], limit=P.limit)
    assert r2, getattr(r2, "detail", r2)
