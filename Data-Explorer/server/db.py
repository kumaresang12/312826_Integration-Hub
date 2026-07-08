"""Read-only Postgres introspection + data access for the Data Explorer.

Safety model:
  * Only schemas in ``settings.allowed_schemas`` are ever reachable.
  * Table/column identifiers are validated against live catalog introspection
    (they must actually exist) before being interpolated, then quoted.
  * The DB session is pinned to READ ONLY + a statement timeout, so even a bug
    cannot mutate data or hang the pool.
"""
from __future__ import annotations

import datetime as _dt
import decimal
import ipaddress
import json
import logging
import uuid
from typing import Any, Optional

import asyncpg

from .config import settings

logger = logging.getLogger(__name__)

_pool: Optional[asyncpg.Pool] = None


async def _init_conn(conn: asyncpg.Connection) -> None:
    # Every pooled connection is read-only with a bounded statement timeout.
    await conn.execute("SET default_transaction_read_only = on")
    await conn.execute(
        f"SET statement_timeout = {int(settings.db_command_timeout) * 1000}"
    )


async def init_db() -> None:
    global _pool
    logger.info("connecting data-explorer pool (read-only)")
    _pool = await asyncpg.create_pool(
        dsn=settings.db_dsn,
        min_size=1,
        max_size=settings.db_pool_max,
        command_timeout=settings.db_command_timeout,
        init=_init_conn,
    )
    logger.info("data-explorer pool ready; schemas=%s", settings.allowed_schemas)


async def shutdown_db() -> None:
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None


def _pool_required() -> asyncpg.Pool:
    if _pool is None:
        raise RuntimeError("data explorer db not initialised")
    return _pool


def _quote_ident(ident: str) -> str:
    return '"' + ident.replace('"', '""') + '"'


def _json_safe(value: Any) -> Any:
    """Convert a DB value into something json.dumps can serialise."""
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, (_dt.datetime, _dt.date, _dt.time)):
        return value.isoformat()
    if isinstance(value, _dt.timedelta):
        return str(value)
    if isinstance(value, decimal.Decimal):
        return float(value)
    if isinstance(value, uuid.UUID):
        return str(value)
    if isinstance(value, (bytes, bytearray, memoryview)):
        return "0x" + bytes(value).hex()
    if isinstance(value, (ipaddress.IPv4Address, ipaddress.IPv6Address,
                          ipaddress.IPv4Network, ipaddress.IPv6Network)):
        return str(value)
    if isinstance(value, (list, tuple)):
        return [_json_safe(v) for v in value]
    if isinstance(value, dict):
        return {k: _json_safe(v) for k, v in value.items()}
    # asyncpg returns json/jsonb as str already; try to keep structure.
    return str(value)


# ── Catalog introspection ─────────────────────────────────────────────────

async def list_schemas() -> list[dict[str, Any]]:
    """Allowed schemas that actually exist, with table counts."""
    pool = _pool_required()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT n.nspname AS schema,
                   count(c.oid) FILTER (WHERE c.relkind IN ('r','p','v','m')) AS table_count
            FROM pg_namespace n
            LEFT JOIN pg_class c ON c.relnamespace = n.oid
            WHERE n.nspname = ANY($1::text[])
            GROUP BY n.nspname
            ORDER BY n.nspname
            """,
            settings.allowed_schemas,
        )
    return [{"schema": r["schema"], "table_count": int(r["table_count"] or 0)} for r in rows]


async def list_tables(schema: str) -> list[dict[str, Any]]:
    _require_schema(schema)
    pool = _pool_required()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT c.relname AS name,
                   c.relkind AS kind,
                   GREATEST(c.reltuples, 0)::bigint AS est_rows,
                   obj_description(c.oid) AS comment
            FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = $1 AND c.relkind IN ('r','p','v','m')
            ORDER BY c.relname
            """,
            schema,
        )
    kind_map = {"r": "table", "p": "partitioned", "v": "view", "m": "matview"}
    return [
        {
            "name": r["name"],
            "kind": kind_map.get(r["kind"], r["kind"]),
            "est_rows": int(r["est_rows"] or 0),
            "comment": r["comment"],
        }
        for r in rows
    ]


async def get_columns(schema: str, table: str) -> list[dict[str, Any]]:
    await _require_table(schema, table)
    pool = _pool_required()
    async with pool.acquire() as conn:
        cols = await conn.fetch(
            """
            SELECT a.attnum AS ordinal,
                   a.attname AS name,
                   pg_catalog.format_type(a.atttypid, a.atttypmod) AS data_type,
                   a.attnotnull AS not_null,
                   pg_get_expr(ad.adbin, ad.adrelid) AS default_expr
            FROM pg_attribute a
            LEFT JOIN pg_attrdef ad ON ad.adrelid = a.attrelid AND ad.adnum = a.attnum
            WHERE a.attrelid = format('%I.%I', $1::text, $2::text)::regclass
              AND a.attnum > 0 AND NOT a.attisdropped
            ORDER BY a.attnum
            """,
            schema, table,
        )
        pk_cols = await _primary_key_columns(conn, schema, table)
        fk_rows = await conn.fetch(
            """
            SELECT att.attname AS col,
                   fns.nspname AS ref_schema,
                   fcl.relname AS ref_table,
                   fatt.attname AS ref_col
            FROM pg_constraint con
            JOIN pg_class cl ON cl.oid = con.conrelid
            JOIN pg_namespace ns ON ns.oid = cl.relnamespace
            JOIN pg_class fcl ON fcl.oid = con.confrelid
            JOIN pg_namespace fns ON fns.oid = fcl.relnamespace
            JOIN unnest(con.conkey)  WITH ORDINALITY AS ck(attnum, ord) ON true
            JOIN unnest(con.confkey) WITH ORDINALITY AS fk(attnum, ord) ON fk.ord = ck.ord
            JOIN pg_attribute att  ON att.attrelid = con.conrelid  AND att.attnum = ck.attnum
            JOIN pg_attribute fatt ON fatt.attrelid = con.confrelid AND fatt.attnum = fk.attnum
            WHERE con.contype = 'f' AND ns.nspname = $1 AND cl.relname = $2
            """,
            schema, table,
        )
    fk_map: dict[str, dict[str, str]] = {}
    for r in fk_rows:
        fk_map[r["col"]] = {
            "ref_schema": r["ref_schema"],
            "ref_table": r["ref_table"],
            "ref_col": r["ref_col"],
        }
    out = []
    for c in cols:
        name = c["name"]
        out.append({
            "ordinal": c["ordinal"],
            "name": name,
            "data_type": c["data_type"],
            "not_null": bool(c["not_null"]),
            "default": c["default_expr"],
            "is_pk": name in pk_cols,
            "fk": fk_map.get(name),
        })
    return out


async def _primary_key_columns(conn: asyncpg.Connection, schema: str, table: str) -> set[str]:
    rows = await conn.fetch(
        """
        SELECT a.attname AS name
        FROM pg_index i
        JOIN pg_attribute a ON a.attrelid = i.indrelid AND a.attnum = ANY(i.indkey)
        WHERE i.indrelid = format('%I.%I', $1::text, $2::text)::regclass
          AND i.indisprimary
        """,
        schema, table,
    )
    return {r["name"] for r in rows}


async def get_relationships(schemas: Optional[list[str]] = None) -> dict[str, Any]:
    """All FK edges among the given (allowed) schemas — powers the ER diagram."""
    target = [s for s in (schemas or settings.allowed_schemas) if s in settings.allowed_schemas]
    if not target:
        target = settings.allowed_schemas
    pool = _pool_required()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT con.conname AS name,
                   ns.nspname  AS src_schema, cl.relname  AS src_table,  att.attname  AS src_col,
                   fns.nspname AS tgt_schema, fcl.relname AS tgt_table, fatt.attname AS tgt_col
            FROM pg_constraint con
            JOIN pg_class cl ON cl.oid = con.conrelid
            JOIN pg_namespace ns ON ns.oid = cl.relnamespace
            JOIN pg_class fcl ON fcl.oid = con.confrelid
            JOIN pg_namespace fns ON fns.oid = fcl.relnamespace
            JOIN unnest(con.conkey)  WITH ORDINALITY AS ck(attnum, ord) ON true
            JOIN unnest(con.confkey) WITH ORDINALITY AS fk(attnum, ord) ON fk.ord = ck.ord
            JOIN pg_attribute att  ON att.attrelid = con.conrelid  AND att.attnum = ck.attnum
            JOIN pg_attribute fatt ON fatt.attrelid = con.confrelid AND fatt.attnum = fk.attnum
            WHERE con.contype = 'f'
              AND ns.nspname = ANY($1::text[])
            ORDER BY ns.nspname, cl.relname, con.conname
            """,
            target,
        )
    edges = [
        {
            "name": r["name"],
            "source": {"schema": r["src_schema"], "table": r["src_table"], "column": r["src_col"]},
            "target": {"schema": r["tgt_schema"], "table": r["tgt_table"], "column": r["tgt_col"]},
        }
        for r in rows
    ]
    # Also gather participating tables + their PKs so the diagram can list keys.
    nodes: dict[str, dict[str, Any]] = {}
    async with pool.acquire() as conn:
        for schema in target:
            for t in await list_tables(schema):
                if t["kind"] not in ("table", "partitioned"):
                    continue
                key = f"{schema}.{t['name']}"
                pk = await _primary_key_columns(conn, schema, t["name"])
                nodes[key] = {"schema": schema, "table": t["name"], "pk": sorted(pk)}
    return {"schemas": target, "nodes": list(nodes.values()), "edges": edges}


async def get_rows(
    schema: str, table: str, *, limit: int, offset: int
) -> dict[str, Any]:
    await _require_table(schema, table)
    limit = max(1, min(int(limit), settings.max_row_limit))
    offset = max(0, int(offset))
    ident = f"{_quote_ident(schema)}.{_quote_ident(table)}"
    pool = _pool_required()
    async with pool.acquire() as conn:
        pk = await _primary_key_columns(conn, schema, table)
        order = ""
        if pk:
            order = " ORDER BY " + ", ".join(_quote_ident(c) for c in sorted(pk))
        rows = await conn.fetch(
            f"SELECT * FROM {ident}{order} LIMIT $1 OFFSET $2", limit, offset
        )
        columns = list(rows[0].keys()) if rows else [c["name"] for c in await get_columns(schema, table)]
    data = [{k: _json_safe(v) for k, v in r.items()} for r in rows]
    return {
        "schema": schema,
        "table": table,
        "columns": columns,
        "rows": data,
        "limit": limit,
        "offset": offset,
        "returned": len(data),
    }


# ── validation helpers ─────────────────────────────────────────────────────

def _require_schema(schema: str) -> None:
    if schema not in settings.allowed_schemas:
        raise PermissionError(f"schema {schema!r} is not exposed by the explorer")


async def _require_table(schema: str, table: str) -> None:
    _require_schema(schema)
    names = {t["name"] for t in await list_tables(schema)}
    if table not in names:
        raise LookupError(f"table {schema}.{table} not found")
