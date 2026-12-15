"""Shared contract for every collector.

This module is the boundary between the collectors and the rest of the system.
Changing it affects every agent working in parallel: any modification needs the
tech lead's approval (see CLAUDE.md).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Any, Protocol, runtime_checkable


@dataclass(frozen=True, slots=True)
class Point:
    """WGS84 coordinates (the ones any GPS or Google Maps uses)."""

    lat: float
    lon: float

    def __post_init__(self) -> None:
        if not -90 <= self.lat <= 90:
            raise ValueError(f"Latitude out of range: {self.lat}")
        if not -180 <= self.lon <= 180:
            raise ValueError(f"Longitude out of range: {self.lon}")


@dataclass(frozen=True, slots=True)
class RawSnapshot:
    """Original response from a source, exactly as it arrived.

    It is always stored before parsing, so it can be reprocessed if the parser changes.
    """

    source_id: str
    url: str
    fetched_at: datetime
    content: bytes
    content_type: str = "application/json"

    def __post_init__(self) -> None:
        _require_utc(self.fetched_at, "fetched_at")


@dataclass(frozen=True, slots=True)
class Observation:
    """A price observed for one item at a specific moment."""

    source_id: str
    item_id: str
    item_name: str
    category: str
    price: Decimal
    unit: str
    observed_at: datetime
    location: Point | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _require_utc(self.observed_at, "observed_at")
        if not isinstance(self.price, Decimal):
            raise TypeError("price must be a Decimal, never a float (avoids rounding errors)")
        if self.price < 0:
            raise ValueError(f"Negative price: {self.price}")
        for name in ("source_id", "item_id", "category", "unit"):
            if not getattr(self, name):
                raise ValueError(f"{name} cannot be empty")


@dataclass(frozen=True, slots=True)
class RegisteredFlatCount:
    """Number of tourist flats in the official registry for one neighborhood on one date.

    A registered flat has no price, so it cannot be an `Observation`. This model is for
    housing only and is always per neighborhood (never per district): see ADR 001.

    - `neighborhood_id` is the City Council's official neighborhood code (`ID_BARRIO`),
      as a string. The pipeline maps it to `areas.id` through `areas.external_id`.
    - `observed_at` is the date of the registry state at 00:00 UTC.
    - A collector emits one count for every neighborhood, with `count = 0` when it has
      no registered flats, so "0 flats" and "no data" can be told apart.
    """

    source_id: str
    neighborhood_id: str
    count: int
    observed_at: datetime

    def __post_init__(self) -> None:
        _require_utc(self.observed_at, "observed_at")
        if not isinstance(self.count, int) or isinstance(self.count, bool):
            raise TypeError("count must be an int")
        if self.count < 0:
            raise ValueError(f"Negative count: {self.count}")
        if not isinstance(self.neighborhood_id, str):
            raise TypeError("neighborhood_id must be a str (the ID_BARRIO code as text)")
        for name in ("source_id", "neighborhood_id"):
            if not getattr(self, name):
                raise ValueError(f"{name} cannot be empty")


@runtime_checkable
class Collector(Protocol):
    """What every data source implements.

    - `fetch` is the only part that touches the network. It may make several requests
      (for example one per category page) and returns one `RawSnapshot` per response,
      so each page keeps its own URL and fetch time. A single-request source returns a
      one-element list. See ADR 002.
    - The pipeline stores every snapshot, then calls `parse` on each one.
    - `parse` is pure: same input, same output. It parses one snapshot and is tested
      with recorded fixtures.
    - No collector writes to the database; that is the pipeline's job.
    """

    source_id: str

    def fetch(self) -> list[RawSnapshot]: ...

    def parse(self, raw: RawSnapshot) -> list[Observation]: ...


@runtime_checkable
class RegisteredFlatCountCollector(Protocol):
    """What a tourism-registry source implements (only OpenRTA today, see ADR 001).

    Same rules as `Collector` (`fetch` returns one `RawSnapshot` per response, and
    `parse` parses one snapshot), but `parse` returns per-neighborhood counts instead of
    prices. Warning: `isinstance()` only checks that `fetch` and `parse` exist, not what
    they return, so it cannot tell this protocol apart from `Collector`. The pipeline
    must know the kind of each collector some other way (for example a separate registry).
    """

    source_id: str

    def fetch(self) -> list[RawSnapshot]: ...

    def parse(self, raw: RawSnapshot) -> list[RegisteredFlatCount]: ...


def _require_utc(value: datetime, name: str) -> None:
    if value.tzinfo is None or value.utcoffset() is None or value.utcoffset().total_seconds() != 0:
        raise ValueError(f"{name} must be a timezone-aware UTC datetime")
