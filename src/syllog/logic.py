"""CozoDB engine setup and the lateral-movement attack-path queries.

The query strings themselves live in :mod:`syllog._datalog`; this module just
opens an engine, inserts facts, and runs the query.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pycozo.client import Client

from syllog._datalog import (
    ATTACK_PATH_LENIENT,
    ATTACK_PATH_STRICT_USER,
    SCHEMA_DDL,
)
from syllog.schema import AuthOutcome, ConnectionAttempt


@dataclass(frozen=True, slots=True)
class AttackPath:
    """A multi-hop lateral-movement path proven by the recursive query."""

    source: str
    destination: str
    hops: int
    path: tuple[str, ...]
    user: str | None = None  # populated only by the strict-user query


@contextmanager
def open_db(db_path: Path | None = None) -> Iterator[Client]:
    """Yield a CozoDB client; in-memory by default, SQLite-backed if a path is given.

    Args:
        db_path: When ``None``, opens a transient in-memory database. When set,
            opens (or creates) a SQLite-backed file that persists across runs.

    Yields:
        A live :class:`pycozo.client.Client` — closed automatically on exit.

    Examples:
        >>> with open_db() as c:
        ...     c.run("?[a] := a = 1")["rows"]
        [[1]]
    """
    client = (
        Client("mem", "", dataframe=False)
        if db_path is None
        else Client("sqlite", str(db_path), dataframe=False)
    )
    try:
        yield client
    finally:
        client.close()


def ensure_schema(client: Client) -> None:
    """Idempotently create the ``connection`` relation.

    Cozo raises if a relation already exists, so we swallow that one error and
    re-raise everything else.
    """
    for stmt in SCHEMA_DDL:
        try:
            client.run(stmt)
        except Exception as exc:
            if "already exists" in str(exc).lower() or "conflicts" in str(exc).lower():
                continue
            raise


def insert_events(client: Client, events: Iterable[ConnectionAttempt]) -> int:
    """Insert :class:`ConnectionAttempt` rows into the ``connection`` relation.

    Args:
        client: A live Cozo client with the schema already created.
        events: Iterable of validated extraction results.

    Returns:
        Number of rows actually sent to Cozo.
    """
    rows = []
    seen: set[tuple[int, str, str, str]] = set()
    counter = 0
    for ev in events:
        ts = int(ev.timestamp.timestamp()) if ev.timestamp is not None else counter
        counter += 1
        key = (ts, ev.source, ev.destination, ev.username or "?")
        if key in seen:
            continue
        seen.add(key)
        rows.append(
            {
                "ts": ts,
                "src": ev.source,
                "dst": ev.destination,
                "user": ev.username or "?",
                "outcome": (ev.outcome or AuthOutcome.SUCCESS).value,
                "kind": ev.kind.value,
            }
        )
    if not rows:
        return 0
    client.put("connection", rows)
    return len(rows)


def find_attack_paths(
    client: Client,
    *,
    start: str | None = None,
    end: str | None = None,
    strict_user: bool = False,
) -> list[AttackPath]:
    """Run the recursive lateral-movement query and return verified paths.

    Args:
        client: Cozo client with the schema and facts already loaded.
        start: Optional endpoint to filter paths by their origin.
        end: Optional endpoint to filter paths by their final destination.
        strict_user: If True, every hop in a returned path is required to
            share the same username.

    Returns:
        Multi-hop (>= 2 hops) :class:`AttackPath` instances, ordered by hop
        count descending.
    """
    query = ATTACK_PATH_STRICT_USER if strict_user else ATTACK_PATH_LENIENT
    res = client.run(query)
    rows = res["rows"] if isinstance(res, dict) else res
    paths: list[AttackPath] = []
    for row in rows:
        if strict_user:
            src, dst, user, hops, path_list = row
        else:
            src, dst, hops, path_list = row
            user = None
        if start is not None and src != start:
            continue
        if end is not None and dst != end:
            continue
        paths.append(
            AttackPath(
                source=src,
                destination=dst,
                hops=int(hops),
                path=tuple(path_list),
                user=user,
            )
        )
    return paths
