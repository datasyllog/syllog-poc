from __future__ import annotations

from datetime import datetime
from ipaddress import IPv4Address

import pytest
from pydantic import ValidationError

from syllog.schema import (
    AuthOutcome,
    ConnectionAttempt,
    EventKind,
    ExtractionResult,
)


def test_minimal_construction():
    e = ConnectionAttempt(kind="ssh_login", source="10.0.0.5", destination="10.0.1.20")
    assert e.kind is EventKind.SSH_LOGIN
    assert e.source == "10.0.0.5"
    assert e.destination == "10.0.1.20"
    assert e.username is None
    assert e.outcome is None
    assert e.timestamp is None


def test_ipv4_object_is_normalised():
    e = ConnectionAttempt(
        kind="ssh_login",
        source=IPv4Address("10.0.0.5"),
        destination=IPv4Address("10.0.1.20"),
    )
    assert e.source == "10.0.0.5"
    assert e.destination == "10.0.1.20"


def test_canonicalises_leading_zero_ipv4():
    e = ConnectionAttempt(
        kind="ssh_login", source="10.0.0.1", destination="010.000.000.002"
    )
    # Strict IPv4 parsing rejects leading-zero octets, so the second falls
    # back to the raw hostname-style string. The first stays canonical.
    assert e.source == "10.0.0.1"
    assert e.destination == "010.000.000.002"


def test_hostname_passes_through():
    e = ConnectionAttempt(kind="ssh_login", source="C625", destination="web-01.dmz")
    assert e.source == "C625"
    assert e.destination == "web-01.dmz"


def test_rejects_endpoint_with_spaces():
    with pytest.raises(ValidationError):
        ConnectionAttempt(kind="ssh_login", source="bad host", destination="10.0.0.1")


def test_rejects_empty_endpoint():
    with pytest.raises(ValidationError):
        ConnectionAttempt(kind="ssh_login", source="", destination="10.0.0.1")


def test_rejects_overlong_endpoint():
    with pytest.raises(ValidationError):
        ConnectionAttempt(
            kind="ssh_login", source="a" * 65, destination="10.0.0.1"
        )


def test_outcome_enum_coercion():
    e = ConnectionAttempt(
        kind="ssh_login", source="a", destination="b", outcome="success"
    )
    assert e.outcome is AuthOutcome.SUCCESS


def test_timestamp_accepts_datetime():
    ts = datetime(2026, 5, 12, 21, 0, 0)
    e = ConnectionAttempt(kind="ssh_login", source="a", destination="b", timestamp=ts)
    assert e.timestamp == ts


def test_extraction_result_default_empty():
    r = ExtractionResult()
    assert r.events == []
    assert r.confidence == "medium"


def test_extraction_result_round_trip():
    r = ExtractionResult(
        events=[
            ConnectionAttempt(kind="ssh_login", source="a", destination="b"),
            ConnectionAttempt(kind="firewall", source="c", destination="d"),
        ],
        confidence="high",
    )
    dumped = r.model_dump_json()
    r2 = ExtractionResult.model_validate_json(dumped)
    assert r2 == r


def test_raw_field_not_in_repr():
    e = ConnectionAttempt(
        kind="ssh_login", source="a", destination="b", raw="some long log line"
    )
    assert "some long log line" not in repr(e)
