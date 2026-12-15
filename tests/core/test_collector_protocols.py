"""Tests for the collector protocols: `fetch` returns a list of snapshots (ADR 002).

`@runtime_checkable` only checks that `fetch` and `parse` exist, never what they return
or accept. The signatures (`fetch() -> list[RawSnapshot]`, `parse(raw: RawSnapshot)`)
are enforced by type checking and review, not at runtime: the `isinstance()` checks below
only prove that the method names match, and the annotation checks pin the declared
contract in `core/models.py`.
"""

import typing
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from boqueron.core.models import (
    Collector,
    Observation,
    RawSnapshot,
    RegisteredFlatCount,
    RegisteredFlatCountCollector,
)

NOW = datetime(2026, 12, 15, 10, 0, tzinfo=UTC)
PAGE_URLS = [
    "https://example.org/categories/1",
    "https://example.org/categories/2",
    "https://example.org/categories/3",
]


def make_page(url: str, minute: int = 0, source_id: str = "groceries") -> RawSnapshot:
    return RawSnapshot(source_id, url, NOW + timedelta(minutes=minute), b"{}")


class SingleRequestCollector:
    """A source answered by one request (fuel): `fetch` returns a one-element list."""

    source_id = "fuel"

    def fetch(self) -> list[RawSnapshot]:
        return [make_page("https://example.org/fuel.json", source_id="fuel")]

    def parse(self, raw: RawSnapshot) -> list[Observation]:
        return [
            Observation(
                source_id="fuel",
                item_id="station-1234",
                item_name="Test station",
                category="gasoline95",
                price=Decimal("1.539"),
                unit="EUR/l",
                observed_at=raw.fetched_at,
            )
        ]


class MultiPageCollector:
    """A source that needs several requests (one per category page)."""

    source_id = "groceries"

    def fetch(self) -> list[RawSnapshot]:
        return [make_page(url, minute) for minute, url in enumerate(PAGE_URLS)]

    def parse(self, raw: RawSnapshot) -> list[Observation]:
        return [
            Observation(
                source_id="groceries",
                item_id=f"product-from-{raw.url}",
                item_name="Test product",
                category="olive_oil",
                price=Decimal("8.95"),
                unit="EUR/l",
                observed_at=raw.fetched_at,
            )
        ]


class MultiPageRegistryCollector:
    """A registry source that needs several requests."""

    source_id = "housing_registry"

    def fetch(self) -> list[RawSnapshot]:
        return [make_page(url, minute, "housing_registry") for minute, url in enumerate(PAGE_URLS)]

    def parse(self, raw: RawSnapshot) -> list[RegisteredFlatCount]:
        return [
            RegisteredFlatCount(
                source_id="housing_registry",
                neighborhood_id=raw.url.rsplit("/", 1)[-1],
                count=0,
                observed_at=NOW.replace(hour=0),
            )
        ]


@pytest.mark.parametrize("protocol", [Collector, RegisteredFlatCountCollector])
def test_fetch_is_declared_to_return_a_list_of_snapshots(protocol):
    assert typing.get_type_hints(protocol.fetch)["return"] == list[RawSnapshot]


@pytest.mark.parametrize("protocol", [Collector, RegisteredFlatCountCollector])
def test_parse_is_declared_to_take_a_single_snapshot(protocol):
    assert typing.get_type_hints(protocol.parse)["raw"] is RawSnapshot


def test_single_request_collector_returns_a_one_element_list():
    collector = SingleRequestCollector()
    assert isinstance(collector, Collector)
    snapshots = collector.fetch()
    assert len(snapshots) == 1
    assert len(collector.parse(snapshots[0])) == 1


def test_multi_page_collector_satisfies_collector():
    collector = MultiPageCollector()
    assert isinstance(collector, Collector)
    snapshots = collector.fetch()
    # One snapshot per response: each page keeps its own URL and fetch time.
    assert [raw.url for raw in snapshots] == PAGE_URLS
    assert len({raw.fetched_at for raw in snapshots}) == len(PAGE_URLS)
    observations = [obs for raw in snapshots for obs in collector.parse(raw)]
    assert [obs.item_id for obs in observations] == [f"product-from-{url}" for url in PAGE_URLS]


def test_multi_page_collector_satisfies_registered_flat_count_collector():
    collector = MultiPageRegistryCollector()
    assert isinstance(collector, RegisteredFlatCountCollector)
    snapshots = collector.fetch()
    assert [raw.url for raw in snapshots] == PAGE_URLS
    counts = [count for raw in snapshots for count in collector.parse(raw)]
    assert [count.neighborhood_id for count in counts] == ["1", "2", "3"]


def test_parse_takes_a_single_snapshot():
    # Any stored page can be reprocessed on its own, without the rest of the run.
    collector = MultiPageCollector()
    second_page = collector.fetch()[1]
    observations = collector.parse(second_page)
    assert [obs.item_id for obs in observations] == [f"product-from-{PAGE_URLS[1]}"]
    assert observations[0].observed_at == second_page.fetched_at
