# Wave 1 · Electricity (PVPC) collector

## Goal

Implement the `electricity` collector: download one Madrid day of hourly PVPC 2.0TD prices from
Red Eléctrica's REData API and turn them into one `Observation` per hour of one fixed item,
handling the 23-hour and 25-hour DST days. `parse()` is pure and tested with the recorded
fixtures.

## Read first

- [README.md](README.md) (shared rules: they apply to this task).
- `CLAUDE.md` (all of it).
- `docs/spec.md` §3, §4 and §5.
- `src/boqueron/core/models.py` (the whole file).
- `docs/sources/electricity.md`, all of it, especially "Access", "Data" (mapping table,
  "15-minute periods", "Timestamps and DST", "Known issues") and "Open questions for the tech
  lead" (all three are decided).
- `docs/api/openapi.yaml:58-94` (`/v1/electricity/prices`): how the API will present this data.
- The fixtures in `src/boqueron/collectors/electricity/fixtures/`.

## Branch and worktree

Branch `feat/collector-electricity`, in its own worktree created by the tech lead. Work only
there.

## Allowed directories

- `src/boqueron/collectors/electricity/`
- `tests/collectors/electricity/` (to be created)
- `pyproject.toml`, `uv.lock` (only to add the allowed dependency)
- `docs/sources/electricity.md`, only to record facts you verified (never to change a decision)

Everything else is off limits without asking, including `src/boqueron/collectors/__init__.py`.

## Contract

- Implements `Collector` (`src/boqueron/core/models.py:104-117`).
- `fetch()` returns `list[RawSnapshot]` (ADR 002, `docs/adr/002-fetch-returns-a-list.md`, see
  the README; `RawSnapshot` is `models.py:30-44`); `parse(raw)` parses one snapshot and returns
  `list[Observation]` (`models.py:47-69`). Line numbers are those of `main` before the contract
  adjustments; re-check them after.
- Storage: `observations.price` is `NUMERIC(14, 6)` after migration
  `db/migrations/003_price_precision.sql`, so the 5-decimal EUR/kWh value is stored in full.

## Requirements

R1. `source_id` is `"electricity"`.

R2. **REData only** (`apidatos.ree.es`). No ESIOS and no token (decided 2026-12-06). The
endpoint is exactly
`https://apidatos.ree.es/en/datos/mercados/precios-mercados-tiempo-real?start_date=<YYYY-MM-DD>T00:00&end_date=<YYYY-MM-DD>T23:59&time_trunc=hour`.
`time_trunc=hour` is mandatory. Do not send `geo_limit`/`geo_ids`.

R3. One `fetch()` makes one request for one Madrid-local day and returns a **one-element
list**. The day is a constructor argument (the pipeline
in wave 2 decides whether it fetches today or tomorrow); choose and justify a default in the
PR. `fetch()` sends the honest User-Agent (shared rule 7), sets `fetched_at` from the local
clock in UTC (never from the HTTP `Date` header, which was seen off by one hour), and raises on
an HTTP error or an empty reply.

R4. Use only the series with `id == "1001"` (PVPC 2.0TD). Match by `id`, never by title. The
spot series (`id` `600`) is **not stored** (decided 2026-12-06); it stays in the raw snapshot.

R5. **One fixed item** (decided 2026-12-06): every observation has
- `item_id` = `"pvpc-2.0td-peninsula"`, `item_name` = `"PVPC 2.0TD (Peninsula)"`,
  `category` = `"kwh"`, `unit` = `"EUR/kWh"`, `location` = `None`;
- `price` = the EUR/MWh `value` divided by 1000, as a `Decimal` built from the JSON text
  (`json.loads(..., parse_float=Decimal)`), never from a float: `235.62` → `Decimal("0.23562")`,
  **all 5 decimals kept** (no rounding);
- `observed_at` = `datetime.fromisoformat(v["datetime"]).astimezone(UTC)`, the **start** of the
  delivery hour in UTC;
- `extra` has **exactly these keys** (strings): `{"zone": "peninsula", "tariff": "2.0TD",
  "price_eur_mwh": "235.62", "local_hour": "2026-12-06T00:00:00+01:00", "published_at":
  "<last-update>"}` with the values of each hour (`published_at` is the series'
  `last-update`). The API does not need any of them: it derives `starts_at` from `observed_at`.

R6. **DST.** Never assume 24 values. The number of PVPC values must be 23, 24 or 25 **and**
match the length of that Madrid day; all UTC instants must be unique. Otherwise `parse()`
raises.

R7. If the `1001` series is missing, prices are **not published yet**: this is not an error.
`parse()` returns an empty list.

R8. An error body (`{"errors": [...]}`) makes `parse()` raise with the `description` text (the
`detail` text is the same for every error).

R9. The `percentage` field means nothing: ignore it.

## Tests

In `tests/collectors/electricity/` (unique file names), no network, with the recorded
fixtures:
- `pvpc_20261206.json`: 24 observations; the first is `2026-12-05T23:00:00Z` with
  `Decimal("0.23562")` and `extra["price_eur_mwh"] == "235.62"`; `published_at` is
  `2026-12-05T20:46:48.000+01:00`.
- `pvpc_20260329_dst_start.json`: **23** observations, unique UTC instants, `01:00+01:00`
  followed by `03:00+02:00`.
- `pvpc_20261025_dst_end.json`: **25** observations, unique UTC instants, `02:00+02:00`
  followed by `02:00+01:00`.
- Missing `1001` series → `[]` (build it in the test by removing that series from a fixture).
- A wrong count for the day, an error body and duplicated instants raise (in-test inputs).
- Every price is a `Decimal`; no observation comes from series `600`.
- Optional: `fetch()` with `httpx.MockTransport` checks the URL, the User-Agent and the
  one-element list.

`esios_1001_20261206.json` is not used (ESIOS was rejected).

## Dependencies

May add: `httpx` (runtime). Nothing else (`zoneinfo` is in the standard library).

## Out of scope

ESIOS, the spot price, the monthly backfill (66 requests, see the report), registering the
collector, scheduling and retries, the database, the `cheap` flag of the API.

## Stop and ask if

- The live API no longer matches the report, or the PVPC series is not hourly any more.
- Any requirement seems to need a change to `models.py` or another protected file.
- You think a decision above (one fixed item, no spot price, no ESIOS) should change.

## Definition of done

- `uv run ruff check .`, `uv run ruff format --check .` and `uv run python -m pytest` pass.
- `uv.lock` is committed and up to date.
- PR description: what was done; what was decided and why (the default day of `fetch()`, how
  the day length is checked); what is left (registration, the 21:00/22:00 schedule and
  retries in wave 2).
