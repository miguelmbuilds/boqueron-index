"""Collect current provincial prices from the Ministry's fuel API."""

import json
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo

import httpx

from boqueron.core.models import Observation, Point, RawSnapshot

BASE_URL = "https://energia.serviciosmin.gob.es/ServiciosRESTCarburantes/PreciosCarburantes"
USER_AGENT = "BoqueronIndex/0.1 (+https://github.com/miguelmbuilds/boqueron-index)"

PRICE_FIELDS = {
    "gasoline95": "Precio Gasolina 95 E5",
    "gasoline98": "Precio Gasolina 98 E5",
    "diesel": "Precio Gasoleo A",
    "diesel_premium": "Precio Gasoleo Premium",
    "lpg": "Precio Gases licuados del petróleo",
}
EXTRA_FIELDS = {
    "brand": "Rótulo",
    "address": "Dirección",
    "postal_code": "C.P.",
    "locality": "Localidad",
    "municipality": "Municipio",
    "municipality_id": "IDMunicipio",
    "opening_hours": "Horario",
    "road_side": "Margen",
    "sale_type": "Tipo Venta",
    "remission": "Remisión",
    "bioethanol_pct": "% BioEtanol",
    "methyl_ester_pct": "% Éster metílico",
}


def _text(record: dict, key: str) -> str:
    value = record.get(key)
    if not isinstance(value, str):
        raise ValueError(f"Expected a string for {key!r}")
    return value.strip()


def _station_prices(station: dict, observed_at: datetime) -> list[Observation]:
    station_id = _text(station, "IDEESS")
    extra = {key: _text(station, field) for key, field in EXTRA_FIELDS.items()}
    name = " — ".join(filter(None, (extra["brand"], extra["address"])))
    if extra["municipality"]:
        name = f"{name} ({extra['municipality']})".strip()
    point = Point(
        lat=float(_text(station, "Latitud").replace(",", ".")),
        lon=float(_text(station, "Longitud (WGS84)").replace(",", ".")),
    )

    observations = []
    for category, field in PRICE_FIELDS.items():
        value = _text(station, field)
        if not value:
            continue
        try:
            price = Decimal(value.replace(",", "."))
        except InvalidOperation as exc:
            raise ValueError(f"Invalid price in {field!r}: {value!r}") from exc
        if not price.is_finite():
            raise ValueError(f"Non-finite price in {field!r}: {value!r}")
        observations.append(
            Observation(
                source_id=FuelCollector.source_id,
                item_id=station_id,
                item_name=name,
                category=category,
                price=price,
                unit="EUR/l",
                observed_at=observed_at,
                location=point,
                extra=extra.copy(),
            )
        )
    return observations


class FuelCollector:
    source_id = "fuel"

    def __init__(
        self, base_url: str = BASE_URL, *, transport: httpx.BaseTransport | None = None
    ) -> None:
        self._url = f"{base_url.rstrip('/')}/EstacionesTerrestres/FiltroProvincia/29"
        self._transport = transport

    def fetch(self) -> list[RawSnapshot]:
        with httpx.Client(transport=self._transport) as client:
            response = client.get(
                self._url, headers={"Accept": "application/json", "User-Agent": USER_AGENT}
            )
            response.raise_for_status()
            return [
                RawSnapshot(
                    source_id=self.source_id,
                    url=str(response.url),
                    fetched_at=datetime.now(UTC),
                    content=response.content,
                    content_type=response.headers.get("Content-Type", "application/json"),
                )
            ]

    def parse(self, raw: RawSnapshot) -> list[Observation]:
        payload = json.loads(raw.content)
        if not isinstance(payload, dict):
            raise ValueError("Expected a fuel response object")
        result = _text(payload, "ResultadoConsulta")
        if result != "OK":
            raise ValueError(f"Unexpected ResultadoConsulta: {result!r}")
        stations = payload.get("ListaEESSPrecio")
        if not isinstance(stations, list):
            raise ValueError("Expected ListaEESSPrecio to be a list")
        fecha = _text(payload, "Fecha")
        try:
            local = datetime.strptime(fecha, "%d/%m/%Y %H:%M:%S")
        except ValueError as exc:
            raise ValueError(f"Invalid Fecha: {fecha!r}") from exc
        observed_at = local.replace(tzinfo=ZoneInfo("Europe/Madrid")).astimezone(UTC)
        observations = []
        for index, station in enumerate(stations):
            if not isinstance(station, dict):
                raise ValueError(f"Expected an object at ListaEESSPrecio[{index}]")
            try:
                observations.extend(_station_prices(station, observed_at))
            except ValueError as exc:
                raise ValueError(f"Invalid station at ListaEESSPrecio[{index}]: {exc}") from exc
        return observations
