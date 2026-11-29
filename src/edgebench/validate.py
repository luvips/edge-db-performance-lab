"""Validación funcional de equivalencia contra la referencia en Python (R-033, R-034).

Q1: mismas claves; suma y conteo EXACTOS; promedio con tolerancia absoluta AVG_TOLERANCE (cada motor calcula la
división con distinta precisión; la suma y el conteo exactos ya fijan el valor). Q2: lista idéntica y en el mismo orden.
Los float se rechazan: perderían la exactitud decimal.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal

AVG_TOLERANCE = Decimal("0.000001")


@dataclass
class Validation:
    ok: bool
    errors: list[str] = field(default_factory=list)

    def __bool__(self) -> bool:
        return self.ok


def to_decimal(x) -> Decimal:
    if isinstance(x, Decimal):
        return x
    if hasattr(x, "to_decimal"):  # bson.Decimal128
        return x.to_decimal()
    if isinstance(x, bool) or isinstance(x, float):
        raise TypeError(f"valor no exacto ({type(x).__name__}); se esperaba Decimal")
    return Decimal(x)


def compare_q1(ref: list[dict], got: list[dict]) -> Validation:
    errs = []
    r = {(x["country"], x["category"]): x for x in ref}
    g = {(x["country"], x["category"]): x for x in got}
    if len(g) != len(got):
        errs.append("claves duplicadas en el resultado")
    for k in sorted(set(r) - set(g)):
        errs.append(f"falta el grupo {k}")
    for k in sorted(set(g) - set(r)):
        errs.append(f"grupo inesperado {k}")
    for k in sorted(set(r) & set(g)):
        a, b = r[k], g[k]
        if int(b["n"]) != a["n"]:
            errs.append(f"{k}: n {b['n']} != {a['n']}")
        if to_decimal(b["total"]) != a["total"]:
            errs.append(f"{k}: total {to_decimal(b['total'])} != {a['total']}")
        if abs(to_decimal(b["avg"]) - a["avg"]) > AVG_TOLERANCE:
            errs.append(f"{k}: avg {to_decimal(b['avg'])} !~ {a['avg']}")
    return Validation(not errs, errs[:20])


def compare_q2(ref: list[tuple], got: list[tuple], limit: int = 1000) -> Validation:
    errs = []
    got = [(str(a), to_decimal(b)) for a, b in got]
    if len(got) > limit:
        errs.append(f"más de {limit} filas")
    if len(got) != len(ref):
        errs.append(f"filas {len(got)} != {len(ref)}")
    for i, (x, y) in enumerate(zip(ref, got)):
        if x != y:
            errs.append(f"fila {i}: {y} != {x}")
            break
    return Validation(not errs, errs)
