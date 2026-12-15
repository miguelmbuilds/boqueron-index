# Wave 1 · FastAPI API

## Goal

Implement the public read-only API in `src/boqueron/api/` with FastAPI, serving every path of
`docs/api/openapi.yaml` exactly as it is. Data access goes behind a small repository interface:
tests use an in-memory fake; a PostgreSQL implementation is included but only checked by hand in
wave 1.

## Read first

- [README.md](README.md) (shared rules, contract adjustments and "Known gaps, wave 2").
- `CLAUDE.md` (all of it); `docs/spec.md` §3, §5 and §6.
- `docs/api/openapi.yaml` (all of it: this is the contract).
- `db/migrations/001_initial.sql`, `002_registered_flat_counts.sql` and
  `003_price_precision.sql` (`observations.price` is `NUMERIC(14, 6)`).
- `docs/adr/001-registered-flat-counts-contract.md` (Decision 7).
- `src/boqueron/core/models.py` (what each collector stores).
- The `extra` keys the collectors emit: R4 in [fuel.md](fuel.md), R5 in
  [electricity.md](electricity.md), R6 in [housing.md](housing.md), R6 in
  [groceries.md](groceries.md).
- `infra/docker-compose.yml`.

## Branch and worktree

Branch `feat/api`, in its own worktree created by the tech lead. Work only there.

## Allowed directories

- `src/boqueron/api/`
- `tests/api/` (to be created)
- `.env.example` (to be created; `.gitignore` already lets it through)
- `pyproject.toml`, `uv.lock` (only to add the allowed dependencies)

Everything else is off limits without asking.

## Contract

`docs/api/openapi.yaml`, read-only, every path, with these schemas:
- `GET /v1/summary` (`openapi.yaml:14-22`) → `Summary` (`:226-241`).
- `GET /v1/fuel/stations` (`:24-40`) → array of `Station` (`:176-188`); `fuel` is a required
  `FuelType` (`:172-174`), `radius_km` default 5, max 50; `limit` default 50, max 500.
- `GET /v1/fuel/stations/{station_id}/history` (`:42-56`) → `Series` (`:190-202`); 404.
- `GET /v1/electricity/prices` (`:58-94`) → 23–25 hours, `starts_at` with the **Madrid
  offset**; `date` defaults to today in Madrid; 404.
- `GET /v1/housing/areas` (`:96-125`) → GeoJSON, `application/geo+json`, `kind` default
  `neighborhood`.
- `GET /v1/housing/registered-flats` (`:127-143`) → `RegisteredFlatCounts` (`:204-224`),
  `application/geo+json`; 404.
- `GET /v1/groceries/basket` (`:145-163`) → array of `{chain, series}`.
- `Price` (`:167-170`): decimal **string** matching `^[0-9]+(\.[0-9]+)?$` (never a float, never
  exponent notation such as `1E+1`). Datetimes ISO 8601 UTC except `starts_at`.

The database schema it reads is migrations 001–003; the API never writes. The features in the
README's "Known gaps, wave 2" are not built.

## Where every field comes from

| Schema field | Source |
|---|---|
| `Station.id` / `.name` | `items.external_id` (`IDEESS`) / `items.name`, source `fuel` |
| `Station.brand` / `.address` | `items.extra->>'brand'` / `items.extra->>'address'`; omit when `""` |
| `Station.lat` / `.lon` | `items.location` |
| `Station.price` / `.updated_at` | latest `observations.price` / `observed_at` for that item, with `category` = the `fuel` query parameter |
| `Station.distance_km` | computed with PostGIS, only when `lat`/`lon` are sent |
| `Series.unit` / `points[].t` / `points[].price` | `observations.unit` / `observed_at` / `price` |
| electricity `hours[].starts_at` / `.price` | `observed_at` converted to Europe/Madrid / `price`, item `pvpc-2.0td-peninsula`, category `kwh` |
| electricity `hours[].cheap` | your rule (R7) |
| housing areas `listings` | number of `housing_airbnb` observations of the latest snapshot whose item location is inside the area (every room type; unpriced listings do not exist) |
| housing areas `median_price_night` | median `price` of those with `items.extra->>'room_type' = 'Entire home/apt'` and `0 < price ≤ 2000` (Decision 4 in `docs/sources/housing.md`); omit when there are none |
| housing areas `snapshot_date` | date of the latest `housing_airbnb` `observed_at` |
| registered flats `neighborhood_id` / `registered_flats` / `date` | `areas.external_id` / `registered_flat_counts.count` / `observed_on` |
| `name`, `geometry` of both housing endpoints | `areas.name`, `areas.geom` |
| basket `chain` / `series` | `items.extra->>'chain'` (`dia`, `aldi`, `eroski`) / your rule (R7) over the unit prices |
| `Summary.*` | your rule (R7) over `observations` |

**No collector provides** `areas` (`name`, `geom`, `external_id`): the wave 2 seed script fills
it from the GeoJSON committed by the housing task. In wave 1 the fake repository and the manual
check use hand-made areas.

## Requirements

R1. A FastAPI app built by an app factory that receives the repository, so tests inject the
fake. Read-only: only `GET`.

R2. **Repository interface**: a small `typing.Protocol` with the reads the endpoints need,
returning plain domain values (`Decimal` prices, UTC datetimes). Endpoints never contain SQL.

R3. **In-memory fake repository** for tests, filled with small, realistic data (e.g. values
from the collector fixtures).

R4. **PostgreSQL repository** with `psycopg`, SQL against migrations 001–003, following the
table above (PostGIS for distances and for joining `items.location` to `areas.geom`). CI has no
database in wave 1, so this SQL is tested in wave 2.

R5. **Configuration** from environment variables only (e.g. a database URL), documented in
`.env.example` with placeholders; no secrets in the repo.

R6. Contract behaviour: validation errors for missing `fuel`, out-of-range `radius_km`/`limit`
and bad dates; the documented 404s; stations sorted by ascending price (and by distance when
`lat`/`lon` are sent, with `distance_km` only then); electricity `starts_at` keeps the repeated
hour of 2026-10-25 distinct (`02:00:00+02:00`, then `02:00:00+01:00`); registered flats: one
feature per neighborhood including `registered_flats: 0`, `date` defaults to the latest date.
Prices keep every significant decimal (`0.23562` for electricity); choose and document how
trailing zeros of `NUMERIC(14, 6)` values are formatted.

R7. **Rules the contract leaves open** (decided 2026-12-15): propose the **simplest** rule for
each, document it in the code (docstring or comment) and list each one in the PR for the tech
lead. Do not stop to ask:
- the electricity `cheap` criterion ("Among the cheapest hours of the day");
- which `Summary.highlights` to produce and how;
- how a chain's basket is aggregated into one `Series` (items skipped per chain, mixed units);
- whether `radius_km` applies when `lat`/`lon` are absent;
- the defaults of `from`/`to` in the history and basket endpoints.

R8. **Manual check** (documented in the PR, and in a short `src/boqueron/api/README.md` if you
want): `docker compose -f infra/docker-compose.yml up -d` (migrations run only when the volume
is first created), insert a few sample rows by hand (optional SQL may live under `tests/api/`,
never in `db/migrations/`), set the environment variables, run the app with `uvicorn` and call
each endpoint.

## Tests

In `tests/api/` (unique file names, e.g. `test_api_fuel.py`), with FastAPI's `TestClient` and
the fake repository, no network and no database:
- Every path: status codes, content types, query validation and defaults, 404s.
- **Every response body is validated against its schema in `docs/api/openapi.yaml`**, loaded
  with `pyyaml` and checked with `jsonschema` (do not copy the schemas into the tests).
- DST: 23 and 25-hour electricity days; `Price` strings match the pattern; a neighborhood with
  0 flats is present; each R7 rule has a test.

## Dependencies

May add: `fastapi`, `uvicorn`, `psycopg[binary]` (runtime); `httpx` (only if `TestClient` needs
it), `pyyaml` and `jsonschema` in the **dev** group (decided 2026-12-15). Nothing else.

## Out of scope

Collectors, the pipeline, writing to the database, the `areas` seed script, the README's "Known
gaps, wave 2", CSV downloads (spec §6.6, not in the contract), authentication, deployment,
changing `openapi.yaml`.

## Stop and ask if

- Anything would require changing `openapi.yaml`, a migration or `models.py`.
- A schema field cannot be served from the sources in the table above.

## Definition of done

- `uv run ruff check .`, `uv run ruff format --check .` and `uv run python -m pytest` pass;
  `uv.lock` is committed and up to date.
- PR description: what was done; what was decided and why (repository interface, **each R7
  rule**, price formatting); the manual Postgres check steps and their result; what is left
  (SQL tests against a real database in wave 2).
