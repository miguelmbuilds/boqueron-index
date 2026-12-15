"""Tests for the registry-count contract (ADR 001)."""

from datetime import UTC, datetime, timedelta, timezone
from decimal import Decimal

import pytest

from boqueron.core.models import (
    Collector,
    RawSnapshot,
    RegisteredFlatCount,
    RegisteredFlatCountCollector,
)

SNAPSHOT_DATE = datetime(2026, 12, 6, 0, 0, tzinfo=UTC)


def make_count(**overrides):
    data = {
        "source_id": "housing_registry",
        "neighborhood_id": "1481",
        "count": 1234,
        "observed_at": SNAPSHOT_DATE,
    }
    data.update(overrides)
    return RegisteredFlatCount(**data)


class MinimalRegistryCollector:
    """Smallest class that satisfies the registry-count protocol."""

    source_id = "housing_registry"

    def fetch(self) -> list[RawSnapshot]:
        return [
            RawSnapshot(
                "housing_registry", "https://example.org/openrta.json", SNAPSHOT_DATE, b"[]"
            )
        ]

    def parse(self, raw: RawSnapshot) -> list[RegisteredFlatCount]:
        return [make_count(observed_at=raw.fetched_at)]


def test_valid_registered_flat_count():
    count = make_count()
    assert count.source_id == "housing_registry"
    assert count.neighborhood_id == "1481"
    assert count.count == 1234
    assert count.observed_at == SNAPSHOT_DATE


def test_zero_count_is_allowed():
    assert make_count(count=0).count == 0


def test_count_cannot_be_negative():
    with pytest.raises(ValueError):
        make_count(count=-1)


@pytest.mark.parametrize("value", [1234.0, Decimal("1234"), "1234", True, None])
def test_count_must_be_an_int(value):
    with pytest.raises(TypeError, match="count must be an int"):
        make_count(count=value)


@pytest.mark.parametrize("field", ["source_id", "neighborhood_id"])
def test_required_text_fields(field):
    with pytest.raises(ValueError):
        make_count(**{field: ""})


def test_neighborhood_id_must_be_a_string():
    # ID_BARRIO is a number in the City Council GeoJSON; areas.external_id is TEXT.
    with pytest.raises(TypeError, match="neighborhood_id must be a str"):
        make_count(neighborhood_id=1481)


def test_neighborhood_is_identified_by_code_not_by_name():
    data = {
        "source_id": "housing_registry",
        "neighborhood": "CENTRO HISTORICO",
        "count": 1,
        "observed_at": SNAPSHOT_DATE,
    }
    with pytest.raises(TypeError, match="unexpected keyword argument 'neighborhood'"):
        RegisteredFlatCount(**data)


def test_observed_at_must_be_utc():
    with pytest.raises(ValueError):
        make_count(observed_at=datetime(2026, 12, 6, 0, 0))
    with pytest.raises(ValueError):
        make_count(observed_at=SNAPSHOT_DATE.astimezone(timezone(timedelta(hours=1))))


def test_registered_flat_count_is_immutable():
    count = make_count()
    with pytest.raises(AttributeError):
        count.count = 1  # type: ignore[misc]


def test_minimal_registry_collector_satisfies_protocol():
    collector = MinimalRegistryCollector()
    assert isinstance(collector, RegisteredFlatCountCollector)
    counts = [count for raw in collector.fetch() for count in collector.parse(raw)]
    assert counts == [make_count()]


def test_isinstance_cannot_tell_the_two_protocols_apart():
    # Known limitation recorded in ADR 001: runtime_checkable protocols only check
    # that the methods exist, not their return types. The pipeline must use another
    # way (for example a separate registry) to know which kind of collector it runs.
    assert isinstance(MinimalRegistryCollector(), Collector)
