"""Generador determinista del dataset de pedidos (R-029, R-030).

Un maestro JSONL de N documentos; los subconjuntos progresivos son sus PREFIJOS (los primeros n documentos),
por lo que están anidados y comparten distribución. Cada documento depende solo de (semilla, índice).
Importes en centavos enteros y escritos como literales decimales exactos (nunca float).

Contrato del esquema (SUPUESTO a confirmar con el docente/esquema antecedente):
  order_id, timestamp (ISO-8601 UTC, 'YYYY-MM-DDTHH:MM:SSZ'), customer{customer_id,country,city,geo{lat,lon}},
  items[{sku,category,qty,price}], payment{method,currency,subtotal,tax,final_total}, metadata{status,channel,schema_version}.
El estado de la orden ('completed', ...) se ubica en metadata.status. Geolocalización SINTÉTICA.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import random
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path
from typing import Iterator

GENERATOR_VERSION = "1"
SIZES = (1000, 5000, 10000, 25000, 50000)
COUNTRIES = ("MX", "US", "CA", "BR", "AR", "CO", "CL", "PE", "ES", "FR", "DE", "IT")
CATEGORIES = ("books", "electronics", "home", "toys", "sports", "beauty", "grocery", "fashion")
STATUSES = ("completed", "pending", "cancelled", "refunded")
STATUS_WEIGHTS = (70, 10, 10, 10)
CHANNELS = ("web", "mobile", "store")
METHODS = ("card", "cash", "transfer", "wallet")
ITEM_COUNTS = (1, 2, 3, 4, 5, 6)
ITEM_WEIGHTS = (15, 25, 25, 20, 10, 5)  # media = 3,00 ítems por pedido
N_CUSTOMERS, N_SKUS = 5000, 500
_BASE = dt.datetime(2025, 1, 1, tzinfo=dt.timezone.utc)
_SPAN_S = 365 * 86400


class Lit(str):
    """Literal numérico ya formateado (se escribe tal cual en el JSON)."""


def _money(cents: int) -> Lit:
    return Lit(f"{cents // 100}.{cents % 100:02d}")


def _coord(micro: int) -> Lit:  # décimas de milésima de grado, 4 decimales
    sign = "-" if micro < 0 else ""
    micro = abs(micro)
    return Lit(f"{sign}{micro // 10000}.{micro % 10000:04d}")


def generate_order(seed: int, i: int) -> dict:
    rng = random.Random(f"{seed}:{i}")
    country = rng.choice(COUNTRIES)
    ts = _BASE + dt.timedelta(seconds=rng.randrange(_SPAN_S))
    items, subtotal = [], 0
    for _ in range(rng.choices(ITEM_COUNTS, ITEM_WEIGHTS)[0]):
        sku = rng.randrange(N_SKUS)
        qty, cents = rng.randint(1, 5), rng.randint(100, 20000)
        subtotal += qty * cents
        items.append({"sku": f"SKU-{sku:04d}", "category": CATEGORIES[sku % len(CATEGORIES)], "qty": qty, "price": _money(cents)})
    tax = (subtotal * 16 + 50) // 100  # 16 %, redondeo half-up a centavos
    return {
        "order_id": f"ORD-{i:07d}",
        "timestamp": ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "customer": {"customer_id": f"C-{rng.randrange(N_CUSTOMERS):05d}", "country": country,
                     "city": f"{country}-{rng.randint(1, 5)}",
                     "geo": {"lat": _coord(rng.randint(-600000, 700000)), "lon": _coord(rng.randint(-1800000, 1800000))}},
        "items": items,
        "payment": {"method": rng.choice(METHODS), "currency": "USD", "subtotal": _money(subtotal),
                    "tax": _money(tax), "final_total": _money(subtotal + tax)},
        "metadata": {"status": rng.choices(STATUSES, STATUS_WEIGHTS)[0], "channel": rng.choice(CHANNELS), "schema_version": 1},
    }


def dumps(o) -> str:
    if isinstance(o, Lit):
        return str(o)
    if isinstance(o, str):
        return json.dumps(o, ensure_ascii=False)
    if isinstance(o, bool):
        return "true" if o else "false"
    if isinstance(o, int):
        return str(o)
    if isinstance(o, dict):
        return "{" + ",".join(f"{json.dumps(k)}:{dumps(v)}" for k, v in o.items()) + "}"
    if isinstance(o, list):
        return "[" + ",".join(dumps(v) for v in o) + "]"
    raise TypeError(type(o))


def build(path: Path, seed: int, n: int, sizes: tuple[int, ...] = SIZES) -> dict:
    """Escribe el maestro (modo exclusivo: no sobrescribe) y devuelve el manifiesto."""
    want = {s for s in sizes if s <= n}
    h, total_bytes, total_items = hashlib.sha256(), 0, 0
    countries, categories, status, prefixes = set(), set(), Counter(), {}
    ts_min = ts_max = None
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "xb") as f:
        for i in range(n):
            d = generate_order(seed, i)
            line = (dumps(d) + "\n").encode("utf-8")
            f.write(line)
            h.update(line)
            total_bytes += len(line)
            total_items += len(d["items"])
            countries.add(d["customer"]["country"])
            categories.update(it["category"] for it in d["items"])
            status[d["metadata"]["status"]] += 1
            t = d["timestamp"]
            ts_min, ts_max = (t if ts_min is None or t < ts_min else ts_min), (t if ts_max is None or t > ts_max else ts_max)
            if i + 1 in want:
                prefixes[str(i + 1)] = {"documents": i + 1, "items": total_items, "logical_bytes": total_bytes, "sha256": h.hexdigest()}
    return {"dataset_id": f"orders-s{seed}-g{GENERATOR_VERSION}", "generator_version": GENERATOR_VERSION, "seed": seed,
            "documents": n, "items": total_items, "logical_bytes": total_bytes, "sha256": h.hexdigest(),
            "file": path.name, "python": sys.version.split()[0], "countries": len(countries), "categories": len(categories),
            "status_counts": dict(status), "timestamp_min": ts_min, "timestamp_max": ts_max, "prefixes": prefixes}


def iter_lines(path: Path, n: int | None = None) -> Iterator[str]:
    with open(path, "r", encoding="utf-8", newline="") as f:
        for k, line in enumerate(f):
            if n is not None and k >= n:
                return
            yield line.rstrip("\n")


def iter_docs(path: Path, n: int | None = None) -> Iterator[dict]:
    for line in iter_lines(path, n):
        yield json.loads(line, parse_float=Decimal)


def verify(path: Path, manifest: dict) -> list[str]:
    """Recalcula el hash del maestro y de cada prefijo; devuelve la lista de discrepancias (vacía = coincide)."""
    problems, h, want = [], hashlib.sha256(), {int(k): v for k, v in manifest["prefixes"].items()}
    count = 0
    with open(path, "rb") as f:
        for line in f:
            h.update(line)
            count += 1
            if count in want and h.hexdigest() != want[count]["sha256"]:
                problems.append(f"prefijo {count}: hash distinto")
    if count != manifest["documents"]:
        problems.append(f"documentos {count} != {manifest['documents']}")
    if h.hexdigest() != manifest["sha256"]:
        problems.append("hash del maestro distinto")
    return problems
