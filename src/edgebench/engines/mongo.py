from __future__ import annotations

import json
from decimal import Decimal
from typing import Iterable

from .. import queries


def to_bson(o):
    """Decimal -> Decimal128 (exactitud decimal); el resto se conserva."""
    from bson.decimal128 import Decimal128
    if isinstance(o, Decimal):
        return Decimal128(o)
    if isinstance(o, dict):
        return {k: to_bson(v) for k, v in o.items()}
    if isinstance(o, list):
        return [to_bson(v) for v in o]
    return o


class MongoEngine:
    name = "mongodb"

    def __init__(self, uri: str, timeout_ms: int | None = None, db: str = "edgebench"):
        self.uri, self.timeout_ms, self.db_name, self.client, self.coll = uri, timeout_ms, db, None, None

    def connect(self) -> None:
        from pymongo import MongoClient
        self.client = MongoClient(self.uri, serverSelectionTimeoutMS=10000)
        self.coll = self.client[self.db_name]["orders"]
        self.client.admin.command("ping")

    def close(self) -> None:
        if self.client:
            self.client.close()

    def version(self) -> str:
        return self.client.server_info()["version"]

    def reset(self) -> None:
        self.coll.drop()

    def load(self, lines: Iterable[str]) -> int:
        n, batch = 0, []
        for line in lines:
            d = to_bson(json.loads(line, parse_float=Decimal))
            d["_id"] = d["order_id"]
            batch.append(d)
            if len(batch) >= 500:
                self.coll.insert_many(batch, ordered=False)
                n, batch = n + len(batch), []
        if batch:
            self.coll.insert_many(batch, ordered=False)
            n += len(batch)
        return n

    def count(self) -> int:
        return self.coll.count_documents({})

    def storage_bytes(self) -> dict:
        try:  # forzar checkpoint: sin él, WiredTiger puede informar storageSize casi vacío tras una carga reciente
            self.client.admin.command("fsync")
        except Exception:  # noqa: BLE001  (medición auxiliar; su fallo no debe impedir la carga)
            pass
        s = self.client[self.db_name].command("collstats", "orders")
        return {"total_bytes": s["storageSize"] + s["totalIndexSize"], "data_bytes": s["storageSize"], "index_bytes": s["totalIndexSize"], "logical_bytes": s["size"]}

    def _kw(self) -> dict:
        return {"maxTimeMS": int(self.timeout_ms)} if self.timeout_ms else {}

    def q1(self) -> list[dict]:
        return [{"country": r["_id"]["country"], "category": r["_id"]["category"], "total": r["total"], "avg": r["avg"], "n": r["n"]}
                for r in self.coll.aggregate(queries.mongo_q1(), **self._kw())]

    def q2(self, p: queries.Q2Params) -> list[tuple]:
        return [(r["order_id"], r["final_total"]) for r in self.coll.aggregate(queries.mongo_q2(p), **self._kw())]
