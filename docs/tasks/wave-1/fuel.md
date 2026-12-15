# Wave 1 · Fuel collector

## Goal

Implement the `fuel` collector: download the current prices of every fuel station in Málaga
province from the Ministry's REST API and turn them into `Observation`s, one per station and
fuel type. `parse()` is pure and tested with the recorded fixture.

## Read first

- [README.md](README.md) (shared rules: they apply to this task).
- `CLAUDE.md` (all of it).
- `docs/spec.md` §3, §4 and §5.
- `src/boqueron/core/models.py` (the whole file; it is short).
- `docs/sources/fuel.md`, all of it. "Access" and "Data" → "Useful fields" are the
  specification of this collector.
- `src/boqueron/collectors/fuel/fixtures/malaga_province_20261206.json` and how it was trimmed
  ("Verification" in `docs/sources/fuel.md`).
- `tests/core/test_models.py` for the test style.

## Branch and worktree

Branch `feat/collector-fuel`, in its own worktree created by the tech lead. Work only there.

## Allowed directories

- `src/boqueron/collectors/fuel/`
- `tests/collectors/fuel/` (to be created)
- `pyproject.toml`, `uv.lock` (only to add the allowed dependency)
- `docs/sources/fuel.md`, only to record facts you verified (never to change a decision)

Everything else is off limits without asking, including `src/boqueron/collectors/__init__.py`.

## Contract

- Implements `Collector` (`src/boqueron/core/models.py:104-117`): `source_id`, `fetch()` and
  `parse()`.
- `fetch()` returns `list[RawSnapshot]` (ADR 002, `docs/adr/002-fetch-returns-a-list.md`, see
  the README; `RawSnapshot` is `models.py:30-44`); `parse(raw)` parses one snapshot and returns
  `list[Observation]` (`models.py:47-69`), with `location` as a `Point` (`models.py:16-27`).
  Line numbers are those of `main` before the contract adjustments; re-check them after.
- The `category` values must be the `FuelType` values of the API contract
  (`docs/api/openapi.yaml:172-174`): `gasoline95`, `gasoline98`, `diesel`, `diesel_premium`,
  `lpg`.

## Requirements

R1. `source_id` is `"fuel"`.

R2. Use the **new domain**. The endpoint is exactly
`https://energia.serviciosmin.gob.es/ServiciosRESTCarburantes/PreciosCarburantes/EstacionesTerrestres/FiltroProvincia/29`
(Málaga province = `29`). The old host `sedeaplicaciones.minetur.gob.es` returns 503: never use
it. The base URL must be configurable: a module constant with the new domain, overridable
through the collector's constructor (no environment variable in this task).

R3. `fetch()` makes one `GET` with `Accept: application/json` and the honest User-Agent (shared
rule 7), and returns a **one-element list**: the body unmodified in a `RawSnapshot` with
`fetched_at` from the local clock in UTC. It raises on a non-2xx response (the service has occasional 503s; retries are
wave 2).

R4. Follow the report's field mapping ("Data" → "Useful fields" in `docs/sources/fuel.md`)
exactly:
- `item_id` = `IDEESS` as a string (e.g. `"7386"`).
- `item_name` built from `Rótulo` + `Dirección` (+ `Municipio`), stripped.
- One `Observation` per **non-empty** price field, with this mapping and no other:
  `Precio Gasolina 95 E5` → `gasoline95`, `Precio Gasolina 98 E5` → `gasoline98`,
  `Precio Gasoleo A` → `diesel`, `Precio Gasoleo Premium` → `diesel_premium`,
  `Precio Gases licuados del petróleo` → `lpg`. `Precio Gasolina 95 E5 Premium` and every other
  price field are **not** mapped.
- `price`: decimal comma to `Decimal` (`"1,605"` → `Decimal("1.605")`), never through `float`.
  An empty string means "not sold": emit nothing for it.
- `unit` = `"EUR/l"`.
- `observed_at` = top-level `Fecha` (`DD/MM/YYYY HH:MM:SS`, Europe/Madrid local time with no
  offset) converted to UTC with `zoneinfo`. Also accept the one-digit hour of history files
  (`0:00:00`). Every observation of one response gets the same `observed_at`.
- `location` = `Point(lat=Latitud, lon=Longitud (WGS84))`, comma decimals.
- `extra` has **exactly these keys** (decided 2026-12-15; the API reads `brand` and `address`
  for `Station`). Every value is the stripped source string; an empty source value stays `""`:

  | `extra` key | Source field |
  |---|---|
  | `brand` | `Rótulo` |
  | `address` | `Dirección` |
  | `postal_code` | `C.P.` |
  | `locality` | `Localidad` |
  | `municipality` | `Municipio` |
  | `municipality_id` | `IDMunicipio` |
  | `opening_hours` | `Horario` |
  | `road_side` | `Margen` |
  | `sale_type` | `Tipo Venta` |
  | `remission` | `Remisión` |
  | `bioethanol_pct` | `% BioEtanol` |
  | `methyl_ester_pct` | `% Éster metílico` |

R5. `.strip()` every string; look the JSON keys up exactly (they contain accents, spaces and
`%`).

R6. If `ResultadoConsulta` is not `"OK"` or the JSON is not the expected shape, `parse()`
raises a clear error; it never returns a partial list silently.

R7. No history backfill (`EstacionesTerrestresHist`) in this task.

## Tests

In `tests/collectors/fuel/` (unique file names, see the README), using only
`malaga_province_20261206.json`; no network:
- Number of observations per category equals the number of non-empty values of that field in
  the fixture; no observation for empty prices or unmapped products.
- One station checked field by field (e.g. `IDEESS` `6509`: `Decimal("1.559")` for
  `gasoline95`, `Decimal("1.794")` for `diesel`, `Point(36.668444, -4.548)`), and a station
  with no 95 E5 and no diesel price (`14794`, `NATURGY ANTEQUERA`) emits neither.
- `observed_at` is `2026-12-06T18:08:48Z` (from `Fecha` `06/12/2026 19:08:48`, CET), and a
  summer `Fecha` converts with `+02:00` (an in-test string is fine).
- Padded strings (`"BP "` at `IDEESS` `10078`) come out stripped (`extra["brand"] == "BP"`).
- Every observation's `extra` has exactly the 12 keys of R4.
- Every price is a `Decimal`; every category is one of the five.
- A bad `ResultadoConsulta` raises.
- Optional: `fetch()` with `httpx.MockTransport` sends the User-Agent, calls the new domain
  and returns a one-element list.

## Dependencies

May add: `httpx` (runtime). Nothing else.

## Out of scope

Registering the collector, scheduling, retries, de-duplication of unchanged prices, the
database, history backfill, other provinces, extra categories (`gasoline95_premium`, natural
gas, AdBlue…).

## Stop and ask if

- The live API no longer matches the report (fields, domain, format).
- Any requirement seems to need a change to `models.py` or another protected file.
- You think another product should be mapped, or the mapping above is wrong.

## Definition of done

- `uv run ruff check .`, `uv run ruff format --check .` and `uv run python -m pytest` pass.
- `uv.lock` is committed and up to date (`uv run --frozen` works).
- PR description: what was done; what was decided and why (including the `item_name`
  format, which the API shows as `Station.name`); what is left (e.g. registration and scheduling in wave 2).
