"""Adaptadores de motor. Los controladores (psycopg, pymongo) se importan solo al conectar.

Credenciales: variables de entorno EDGEBENCH_PG_DSN / EDGEBENCH_MONGO_URI (nunca en archivos del repositorio, R-026).
Política de índices del piloto: solo la clave (PRIMARY KEY / _id); sin índices de aceleración (R-035).
"""
from __future__ import annotations

import os

NAMES = {"postgres": ("postgresql_jsonb", "postgres"), "mongo": ("mongodb", "mongod")}  # clave CLI -> (etiqueta CSV, proceso)


def connect(key: str, *, timeout_ms: int | None = None):
    if key == "postgres":
        from .postgres import PostgresEngine
        dsn = os.environ.get("EDGEBENCH_PG_DSN")
        if not dsn:
            raise RuntimeError("defina EDGEBENCH_PG_DSN (p. ej. 'host=IP dbname=edgebench user=... password=...')")
        e = PostgresEngine(dsn, timeout_ms)
    elif key == "mongo":
        from .mongo import MongoEngine
        uri = os.environ.get("EDGEBENCH_MONGO_URI")
        if not uri:
            raise RuntimeError("defina EDGEBENCH_MONGO_URI (p. ej. 'mongodb://usuario:clave@IP:27017/')")
        e = MongoEngine(uri, timeout_ms)
    else:
        raise ValueError(f"motor desconocido: {key}")
    e.connect()
    return e
