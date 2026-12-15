import json
from collections import Counter
from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

import httpx
import pytest

from boqueron.collectors.fuel.collector import FuelCollector
from boqueron.core.models import Observation, Point, RawSnapshot

FIXTURE = (
    Path(__file__).resolve().parents[3]
    / "src/boqueron/collectors/fuel/fixtures/malaga_province_20261206.json"
)
ENDPOINT = (
    "https://energia.serviciosmin.gob.es/ServiciosRESTCarburantes/PreciosCarburantes/"
    "EstacionesTerrestres/FiltroProvincia/29"
)
OBSERVED = datetime(2026, 12, 6, 18, 8, 48, tzinfo=UTC)


@pytest.fixture
def raw() -> RawSnapshot:
    return RawSnapshot("fuel", ENDPOINT, datetime(2026, 12, 7, tzinfo=UTC), FIXTURE.read_bytes())


def test_fixture_emits_exactly_the_prices_sold(raw):
    fields = {
        "gasoline95": "Precio Gasolina 95 E5",
        "gasoline98": "Precio Gasolina 98 E5",
        "diesel": "Precio Gasoleo A",
        "diesel_premium": "Precio Gasoleo Premium",
        "lpg": "Precio Gases licuados del petróleo",
    }
    stations = json.loads(raw.content)["ListaEESSPrecio"]
    expected = Counter(
        (station["IDEESS"], category, Decimal(value.replace(",", ".")))
        for station in stations
        for category, field in fields.items()
        if (value := station[field].strip())
    )
    observations = FuelCollector().parse(raw)
    assert Counter((o.item_id, o.category, o.price) for o in observations) == expected
    assert not any(
        o.item_id == "14794" and o.category in {"gasoline95", "diesel"} for o in observations
    )
    for o in observations:
        assert isinstance(o.price, Decimal)
        assert o.observed_at == OBSERVED
        assert o.extra.keys() == {
            "brand",
            "address",
            "postal_code",
            "locality",
            "municipality",
            "municipality_id",
            "opening_hours",
            "road_side",
            "sale_type",
            "remission",
            "bioethanol_pct",
            "methyl_ester_pct",
        }
        assert all(value == value.strip() for value in o.extra.values())
    assert {o.extra["brand"] for o in observations if o.item_id == "10078"} == {"BP"}


def test_station_fields(raw):
    observations = [o for o in FuelCollector().parse(raw) if o.item_id == "6509"]
    expected = Observation(
        "fuel",
        "6509",
        "CEPSA — CARRETERA MA-404 KM. 23 (Alhaurín de la Torre)",
        "gasoline95",
        Decimal("1.559"),
        "EUR/l",
        OBSERVED,
        Point(36.668444, -4.548),
        {
            "brand": "CEPSA",
            "address": "CARRETERA MA-404 KM. 23",
            "postal_code": "29130",
            "locality": "ALHAURIN DE LA TORRE",
            "municipality": "Alhaurín de la Torre",
            "municipality_id": "4461",
            "opening_hours": "L-D: 06:00-22:00",
            "road_side": "D",
            "sale_type": "P",
            "remission": "OM",
            "bioethanol_pct": "0,0",
            "methyl_ester_pct": "0,0",
        },
    )
    assert expected in observations
    assert replace(expected, category="diesel", price=Decimal("1.794")) in observations


def test_summer_midnight_and_empty_metadata(raw):
    payload = json.loads(raw.content)
    payload["Fecha"] = " 06/07/2026 0:00:00 "
    payload["ListaEESSPrecio"][0]["Margen"] = " "
    observations = FuelCollector().parse(replace(raw, content=json.dumps(payload).encode()))
    assert {o.observed_at for o in observations} == {datetime(2026, 7, 5, 22, tzinfo=UTC)}
    assert observations[0].extra["road_side"] == ""


@pytest.mark.parametrize(
    ("key", "value"), [("ResultadoConsulta", "ERROR"), ("ListaEESSPrecio", {})]
)
def test_bad_envelope_raises(raw, key, value):
    payload = json.loads(raw.content) | {key: value}
    with pytest.raises(ValueError, match=key):
        FuelCollector().parse(replace(raw, content=json.dumps(payload).encode()))


def test_bad_station_after_valid_stations_raises(raw):
    payload = json.loads(raw.content)
    del payload["ListaEESSPrecio"][-1]["Precio Gasoleo A"]
    with pytest.raises(ValueError, match="Precio Gasoleo A"):
        FuelCollector().parse(replace(raw, content=json.dumps(payload).encode()))


def test_fetch_preserves_response(raw):
    requests = []

    def respond(request):
        requests.append(request)
        return httpx.Response(
            200, content=raw.content, headers={"Content-Type": "application/json"}
        )

    before = datetime.now(UTC)
    collector = FuelCollector(transport=httpx.MockTransport(respond))
    result = collector.fetch()
    assert isinstance(result, list) and len(result) == 1
    snapshot = result[0]
    assert collector.source_id == "fuel"
    assert before <= snapshot.fetched_at <= datetime.now(UTC)
    assert snapshot == RawSnapshot("fuel", ENDPOINT, snapshot.fetched_at, raw.content)
    (request,) = requests
    assert request.method == "GET" and str(request.url) == ENDPOINT
    assert request.headers["Accept"] == "application/json"
    assert (
        request.headers["User-Agent"]
        == "BoqueronIndex/0.1 (+https://github.com/miguelmbuilds/boqueron-index)"
    )


@pytest.mark.parametrize("status", [302, 503])
def test_fetch_raises_without_retry_or_redirect(status):
    urls = []

    def respond(request):
        urls.append(str(request.url))
        return httpx.Response(status, headers={"Location": "https://example.org/elsewhere"})

    collector = FuelCollector(
        base_url="https://example.org/api/", transport=httpx.MockTransport(respond)
    )
    with pytest.raises(httpx.HTTPStatusError) as error:
        collector.fetch()
    assert error.value.response.status_code == status
    assert urls == ["https://example.org/api/EstacionesTerrestres/FiltroProvincia/29"]
