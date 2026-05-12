from __future__ import annotations

from collections.abc import Iterator

import pytest
from pycozo.client import Client

from syllog.logic import ensure_schema, open_db
from syllog.schema import AuthOutcome, ConnectionAttempt, EventKind


@pytest.fixture
def db() -> Iterator[Client]:
    """A fresh in-memory CozoDB client with the syllog schema applied."""
    with open_db() as client:
        ensure_schema(client)
        yield client


def make_ssh_event(src: str, dst: str, user: str = "u", success: bool = True) -> ConnectionAttempt:
    return ConnectionAttempt(
        kind=EventKind.SSH_LOGIN,
        source=src,
        destination=dst,
        username=user,
        outcome=AuthOutcome.SUCCESS if success else AuthOutcome.FAILURE,
        raw=f"{src}->{dst} {user} {'ok' if success else 'fail'}",
    )
