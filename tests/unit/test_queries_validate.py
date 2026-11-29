"""Documentos SINTÉTICOS escritos a mano; resultados esperados calculados a mano (ver comentarios)."""
from decimal import Decimal as D

import pytest

from edgebench import queries, validate


def doc(oid, country, items, status, ts, final):
    return {"order_id": oid, "timestamp": ts, "customer": {"country": country}, "metadata": {"status": status},
            "payment": {"final_total": D(final)}, "items": [{"category": c, "qty": q, "price": D(p)} for c, q, p in items]}


DOCS = [
    doc("ORD-A", "MX", [("books", 2, "60.00"), ("books", 1, "50.00"), ("home", 5, "10.00")], "completed", "2025-03-15T10:00:00Z", "100.00"),
    doc("ORD-B", "MX", [("books", 1, "70.50")], "completed", "2025-04-01T00:00:00Z", "80.00"),
    doc("ORD-C", "US", [("toys", 3, "55.00")], "completed", "2025-07-01T00:00:00Z", "200.00"),   # fin exclusivo
    doc("ORD-D", "US", [("toys", 1, "60.01")], "pending", "2025-03-01T00:00:00Z", "90.00"),      # no completada
    doc("ORD-E", "US", [("sports", 2, "50.01")], "completed", "2025-03-01T00:00:00Z", "80.00"),  # inicio inclusivo, empata con B
]
P = queries.Q2Params("2025-03-01T00:00:00Z", "2025-07-01T00:00:00Z", "completed", 1000)


def test_q1_a_mano():
    # precio > 50 estricto: 50.00 excluido. (MX,books): 2*60 + 70.50 = 190.50, n=2, avg 95.25
    # (US,toys): 3*55 + 60.01 = 225.01, n=2, avg 112.505 ; (US,sports): 2*50.01 = 100.02, n=1
    got = {(r["country"], r["category"]): (r["total"], r["avg"], r["n"]) for r in queries.ref_q1(DOCS)}
    assert got == {("MX", "books"): (D("190.50"), D("95.25"), 2), ("US", "toys"): (D("225.01"), D("112.505"), 2),
                   ("US", "sports"): (D("100.02"), D("100.02"), 1)}


def test_q2_a_mano_con_desempate_y_limite():
    assert queries.ref_q2(DOCS, P) == [("ORD-A", D("100.00")), ("ORD-B", D("80.00")), ("ORD-E", D("80.00"))]
    assert queries.ref_q2(DOCS, queries.Q2Params(P.start, P.end, "completed", 2)) == [("ORD-A", D("100.00")), ("ORD-B", D("80.00"))]
    assert len(queries.ref_q2(DOCS, P)) < 1000  # menos elegibles que el límite: no se exigen 1000


class Dec128:  # imita bson.Decimal128 sin depender de pymongo
    def __init__(self, v): self.v = D(v)
    def to_decimal(self): return self.v


def test_compare_q1_acepta_equivalentes_y_rechaza_diferencias():
    ref = queries.ref_q1(DOCS)
    got = [{"country": r["country"], "category": r["category"], "total": Dec128(r["total"]), "avg": r["avg"] + D("1e-9"), "n": r["n"]} for r in ref]
    assert validate.compare_q1(ref, got)
    bad = [dict(x) for x in got]
    bad[0]["total"] = Dec128(bad[0]["total"].v + D("0.01"))
    assert not validate.compare_q1(ref, bad)
    assert not validate.compare_q1(ref, got[:-1])           # falta un grupo
    assert not validate.compare_q1(ref, got + [dict(got[0])])  # duplicado


def test_float_rechazado():
    ref = queries.ref_q1(DOCS)
    got = [{**r, "total": float(r["total"])} for r in ref]
    with pytest.raises(TypeError):
        validate.compare_q1(ref, got)


def test_compare_q2_orden_y_limite():
    ref = queries.ref_q2(DOCS, P)
    assert validate.compare_q2(ref, [(a, Dec128(b)) for a, b in ref])
    assert not validate.compare_q2(ref, [ref[0], ref[2], ref[1]])
    assert not validate.compare_q2(ref, ref[:-1])
    assert not validate.compare_q2(ref, ref, limit=2)
