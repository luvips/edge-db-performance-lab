from __future__ import annotations

import json
from typing import Iterable

from .. import queries


class PostgresEngine:
    name = "postgresql_jsonb"

    def __init__(self, dsn: str, timeout_ms: int | None = None):
        self.dsn, self.timeout_ms, self.conn = dsn, timeout_ms, None

    def connect(self) -> None:
        import psycopg
        self.conn = psycopg.connect(self.dsn, autocommit=True)
        if self.timeout_ms:
            self.conn.execute(f"SET statement_timeout = {int(self.timeout_ms)}")

    def close(self) -> None:
        if self.conn:
            self.conn.close()

    def version(self) -> str:
        return self.conn.execute("SHOW server_version").fetchone()[0]

    def reset(self) -> None:
        self.conn.execute("DROP TABLE IF EXISTS orders")
        self.conn.execute("CREATE TABLE orders (order_id text PRIMARY KEY, doc jsonb NOT NULL)")

    def load(self, lines: Iterable[str]) -> int:
        n = 0
        with self.conn.cursor() as cur, cur.copy("COPY orders (order_id, doc) FROM STDIN") as cp:
            for line in lines:
                cp.write_row((json.loads(line)["order_id"], line))
                n += 1
        self.conn.execute("ANALYZE orders")  # estadísticas del planificador; MongoDB no tiene equivalente (documentado)
        return n

    def count(self) -> int:
        return self.conn.execute("SELECT count(*) FROM orders").fetchone()[0]

    def storage_bytes(self) -> dict:
        t, d, i = self.conn.execute("SELECT pg_total_relation_size('orders'), pg_relation_size('orders'), pg_indexes_size('orders')").fetchone()
        return {"total_bytes": t, "data_bytes": d, "index_bytes": i}

    def q1(self) -> list[dict]:
        rows = self.conn.execute(queries.PG_Q1).fetchall()
        return [{"country": r[0], "category": r[1], "total": r[2], "avg": r[3], "n": r[4]} for r in rows]

    def q2(self, p: queries.Q2Params) -> list[tuple]:
        rows = self.conn.execute(queries.PG_Q2, {"status": p.status, "start": p.start, "end": p.end, "limit": p.limit}).fetchall()
        return [(r[0], r[1]) for r in rows]
