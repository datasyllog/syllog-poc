"""Typed schemas for log events extracted by the SLM.

The whole point of this module is that the LLM cannot return free-form text:
`instructor` validates against these Pydantic models, so the only data that
reaches the Datalog engine is data that survives strict validation.
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from ipaddress import AddressValueError, IPv4Address
from typing import Annotated, Literal

from pydantic import BaseModel, Field, field_validator

# An "endpoint" is either a stringified IPv4 (`10.0.0.5`) or a hostname/asset
# identifier (`C625`, `web-01.dmz`). Validating both as a single `str` column
# keeps the Cozo schema uniform across synthetic, BETH, and LANL data.
Endpoint = Annotated[
    str,
    Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_.\-:]+$"),
]


class EventKind(StrEnum):
    """The class of activity a log line represents.

    Only `SSH_LOGIN` participates in the lateral-movement query today;
    the others are recorded so the same relation can power future rules
    (sudo escalation, firewall pivots, etc.) without re-extracting.
    """

    SSH_LOGIN = "ssh_login"
    SUDO = "sudo"
    FIREWALL = "firewall"
    DHCP = "dhcp"
    OTHER = "other"


class AuthOutcome(StrEnum):
    """Success / failure for auth-bearing events."""

    SUCCESS = "success"
    FAILURE = "failure"


class ConnectionAttempt(BaseModel):
    """One observed network or auth event extracted from a raw log line.

    Attributes:
        timestamp: Wall-clock time of the event. ``None`` when the source
            log format omits the year (classic syslog) and we can't safely
            infer it.
        kind: Category of event; drives which Datalog rules consider it.
        source: Originating endpoint (IPv4 or hostname).
        destination: Target endpoint (IPv4 or hostname).
        username: Account involved in the event, if any.
        outcome: Success / failure for auth events; ``None`` for events
            that have no auth dimension (e.g. DHCP).
        raw: Original log line, retained for audit trail.

    Examples:
        >>> e = ConnectionAttempt(
        ...     kind="ssh_login",
        ...     source="10.0.0.5",
        ...     destination="10.0.1.20",
        ...     username="svc-deploy",
        ...     outcome="success",
        ...     raw="...",
        ... )
        >>> (e.kind.value, e.source, e.destination, e.outcome.value)
        ('ssh_login', '10.0.0.5', '10.0.1.20', 'success')
    """

    timestamp: datetime | None = None
    kind: EventKind
    source: Endpoint
    destination: Endpoint
    username: str | None = Field(default=None, max_length=64)
    outcome: AuthOutcome | None = None
    raw: str = Field(repr=False, default="")

    @field_validator("source", "destination", mode="before")
    @classmethod
    def _normalise_endpoint(cls, v: object) -> str:
        """Coerce IPv4 objects to dotted-quad strings, leave hostnames alone.

        Examples:
            >>> from ipaddress import IPv4Address
            >>> ConnectionAttempt._normalise_endpoint(IPv4Address('10.0.0.1'))
            '10.0.0.1'
            >>> ConnectionAttempt._normalise_endpoint('web-01')
            'web-01'
        """
        if isinstance(v, IPv4Address):
            return str(v)
        s = str(v).strip()
        # Try strict IPv4 parsing to canonicalise (e.g. '010.0.0.1' -> '10.0.0.1');
        # fall back to the hostname-style raw string on failure.
        try:
            return str(IPv4Address(s))
        except (AddressValueError, ValueError):
            return s


class ExtractionResult(BaseModel):
    """Wrapper the SLM is forced to return for each chunk of input.

    A wrapper (rather than a top-level ``list[ConnectionAttempt]``) gives the
    model a more predictable JSON-schema target — small models handle nested
    objects under a named key more reliably than bare arrays.

    Attributes:
        events: Zero or more extracted events. Empty means "nothing in this
            chunk looked like a parseable event."
        confidence: Coarse self-report from the model; only informational.

    Examples:
        >>> ExtractionResult().events
        []
        >>> ExtractionResult(events=[]).confidence
        'medium'
    """

    events: list[ConnectionAttempt] = Field(default_factory=list)
    confidence: Literal["low", "medium", "high"] = "medium"
