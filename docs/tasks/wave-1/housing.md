# Wave 1 · Housing collectors (Inside Airbnb + OpenRTA)

## Goal

Implement two collectors in one task: `housing_airbnb` turns a quarterly Inside Airbnb
`listings.csv.gz` into nightly-price `Observation`s, and `housing_registry` turns the OpenRTA
tourism-registry dump into one `RegisteredFlatCount` per Málaga neighborhood (ADR 001). Commit
the City Council neighborhood polygons once, as a data file the registry collector receives at
construction.

## Read first

- [README.md](README.md) (shared rules and the contract adjustments: they apply to this task).
- `CLAUDE.md` (all of it); `docs/spec.md` §3, §4 and §5.
- `src/boqueron/core/models.py` (the whole file) and `docs/adr/002-fetch-returns-a-list.md`.
- `docs/adr/001-registered-flat-counts-contract.md` (all of it, including "Consequences").
- `docs/sources/housing.md`: sections A, B and C, "Verification" and "Decisions" (including
  the notes of 2026-12-15). Section D (INE) is not used.
- `db/migrations/002_registered_flat_counts.sql` (why every neighborhood needs a row).
- Both fixture folders and their `README.md` files: `src/boqueron/collectors/housing_airbnb/fixtures/`
  and `src/boqueron/collectors/housing_registry/fixtures/`.

## Branch and worktree

Branch `feat/collector-housing`, in its own worktree created by the tech lead. Work only there.

## Allowed directories

- `src/boqueron/collectors/housing_airbnb/`, `src/boqueron/collectors/housing_registry/`
- `tests/collectors/housing_airbnb/`, `tests/collectors/housing_registry/` (to be created)
- `pyproject.toml`, `uv.lock` (only to add the allowed dependencies)
- `docs/sources/housing.md`, only to record facts you verified (never to change a decision)

Everything else is off limits without asking, including `src/boqueron/collectors/__init__.py`.

## Contract

- `housing_airbnb` implements `Collector` (`src/boqueron/core/models.py:104-117`) and returns
  `Observation`s (`models.py:47-69`).
- `housing_registry` implements `RegisteredFlatCountCollector` (`models.py:120-134`) and returns
  `RegisteredFlatCount`s (`models.py:72-101`), as decided in ADR 001 (Decision 3).
- In both, `fetch()` returns `list[RawSnapshot]`, **one snapshot per HTTP response**, and
  `parse(raw)` parses one snapshot (ADR 002). Line numbers are those of `main` before the
  contract adjustments; re-check them after.

## Requirements

### `housing_airbnb` (Inside Airbnb)

R1. `source_id` is `"housing_airbnb"` (ADR 001, Decision 4).

R2. `fetch()` finds the snapshot through the site's index as described in section A "Access"
(read `staticQueryHashes` from `https://insideairbnb.com/page-data/get-the-data/page-data.json`,
then the static query with `data.allData.datasets[]`, filter `link == "malaga"`), and downloads
`https://data.insideairbnb.com/spain/andaluc%C3%ADa/malaga/<YYYY-MM-DD>/data/listings.csv.gz`
unmodified. It returns one `RawSnapshot` per response (the index responses and the
`listings.csv.gz`); `parse()` returns `[]` for an index snapshot (tell them apart by URL).
Latest snapshot by default; an optional snapshot date at construction may select one of the
downloadable ones. Never scrape Airbnb itself.

R3. Mapping (section A "Useful fields"), one `Observation` per listing with a price:
`item_id` = `"airbnb:<id>"` (keep `id` as text; ids exceed float precision);
`item_name` = `"<room_type> · <property_type>"`, never the free-text `name`;
`category` = `"tourist_night"`; `unit` = `"EUR/night"`;
`price` = `Decimal(price_quote_price_per_night)`, else
`Decimal(price.lstrip("$").replace(",", ""))`; `location` = `Point(latitude, longitude)`.

R4. **Listings without a price are dropped** (decided 2026-12-15): if both price fields are
empty, emit nothing for that listing. A snapshot with no prices at all (2025-12-31) yields **no
observations**. Official counts come from OpenRTA (ADR 001), not from Airbnb.

R5. `observed_at` = **the snapshot `publishDate` at 00:00 UTC** (Decision 3), never
`last_scraped`. `parse()` must get it from the `RawSnapshot` alone (e.g. the `<YYYY-MM-DD>`
segment of `raw.url`).

R6. `extra` has **exactly these keys**, values as the stripped CSV strings (`""` when empty):
`room_type`, `property_type`, `accommodates`, `bedrooms`, `minimum_nights`, `availability_365`,
`number_of_reviews_ltm`, `estimated_occupancy_l365d`, `calculated_host_listings_count`,
`license`, `price_quote_checkin_date`, `price_quote_checkout_date`, and `snapshot_date`
(`YYYY-MM-DD`). Read columns by name from this whitelist: the real file has host names, ids,
URLs and free text that must never reach `extra`. The API reads `room_type`.

R7. Headline median filter (Decision 4, as updated on 2026-12-15): entire homes only
(`room_type == "Entire home/apt"`) with `0 < price ≤ 2000` EUR/night. It is applied
**downstream** (API/analytics), not here: the collector emits every priced listing, outliers
included.

### `housing_registry` (OpenRTA)

R8. `source_id` is `"housing_registry"`.

R9. `fetch()` downloads the **JSON dump**
`https://datos.juntadeandalucia.es/api/v0/openrta/all?format=json` (302 to
`dataset-openrta.json`, about 333 MB), with `Accept-Encoding: gzip`, and returns a one-element
list (the final response after the redirect). Never the CSV dump (it is malformed) and never
`GET /search`. **Loading the whole dump in memory is acceptable in wave 1**; streaming is a
later optimisation.

R10. `parse()` keeps records with `objects_type_id == "Vivienda de uso turístico"` and
`municipalities == "MÁLAGA"` (`municipality_id == 4754`), and reads only `id`,
`registration_code`, `registration_date`, `group`, `tot_gen_places`, `tot_gen_ua`, `coord_x`,
`coord_y`, `postal_code` (no personal fields).

R11. **Polygons (decided 2026-12-15).** Commit the City Council neighborhood GeoJSON
`da_cartografiaBarrio-4326`
(`https://datosabiertos.malaga.eu/recursos/urbanismoEInfraestructura/planimetria/callejero/da_cartografiaBarrio-4326.geojson`)
**once**, byte for byte, at `src/boqueron/collectors/housing_registry/data/da_cartografiaBarrio-4326.geojson`
(to be created), with `src/boqueron/collectors/housing_registry/data/README.md` (to be created)
recording the URL, the download date, the `Last-Modified` header and the attribution "Fuente:
Ayuntamiento de Málaga — datosabiertos.malaga.eu, CC BY 4.0". Expected: 419 features with
`ID_BARRIO`, `Last-Modified` 2026-10-08. One request to the static `/recursos/` URL
(robots.txt disallows `/api/`, `Crawl-Delay: 10`). Do not trim, reproject or simplify it. The
wave 2 `areas` seed script will read the same file.

R12. **Dependency injection.** The collector receives the loaded neighborhood polygons at
construction (provide a small loader for the file in R11), so `parse()` stays pure and tests can
pass the 10-feature sample. `neighborhood_id` = `str(ID_BARRIO)`.

R13. `parse()` reprojects each flat's `coord_x`/`coord_y` (EPSG:25830, **decimal comma**) to
EPSG:4326 and does point-in-polygon against the neighborhoods (drop the polygons' Z values).
A flat is counted in at most one neighborhood; document the boundary rule you chose.

R14. **Every neighborhood gets a count, 0 included** (ADR 001, Decision 5): exactly one
`RegisteredFlatCount` per neighborhood passed in.

R15. Flats without coordinates or outside every polygon are **not counted**. `parse()` logs one
`WARNING` through `logging.getLogger(__name__)` with the number of flats counted, the number
without coordinates and the number outside every polygon (decided 2026-12-15).

R16. `observed_at` = **the UTC date of `raw.fetched_at` at 00:00** (decided 2026-12-15; ADR 001
calls it "the date of the registry state at 00:00 UTC").

## Tests

No network. In `tests/collectors/housing_airbnb/` and `tests/collectors/housing_registry/`
(unique file names, e.g. `test_housing_airbnb_parse.py`):
- Airbnb, with `insideairbnb_listings_2026-09-28_sample.csv` gzipped in memory: 50 rows, 15
  with no price, so **35** observations; listing `330760` maps field by field
  (`Decimal("55.00")`, `"Private room · Private room in townhouse"`); the `$110,700.00` outlier
  is still emitted; `observed_at` is `2026-09-28T00:00:00Z`; the `price` fallback (in-test row);
  a CSV with no prices gives `[]`; `extra` has exactly the R6 keys; an index snapshot gives `[]`.
- Registry, with `openrta_vut_malaga_2026-12-06_sample.json` and
  `malaga_neighborhoods_4326_sample.geojson`: exactly 10 counts (one per sample neighborhood),
  zeros included; counts add up to the flats inside the sample polygons; record `239531` (no
  coordinates) and flats outside the sample polygons are skipped and reported in the `WARNING`
  (`caplog`); `neighborhood_id` values are strings such as `"1870"`; `observed_at` is the
  `fetched_at` date at 00:00 UTC.
- The committed polygon file: 419 features, unique `ID_BARRIO`, loads with the loader.

## Dependencies

May add: `httpx`, `shapely`, `pyproj` (runtime). Nothing else.

## Out of scope

The `areas` seed script (wave 2), district counts of any kind, the districts GeoJSON, INE
(section D), per-area medians and counts (SQL, later), the Airbnb `license` cross-check,
`areas.parent_id`, streaming the OpenRTA dump, registering the collectors, scheduling, the
database.

## Stop and ask if

- The polygon file does not have 419 features or its `Last-Modified` is not 2026-10-08.
- The live sources no longer match the report, or a requirement needs a protected file.

## Definition of done

- `uv run ruff check .`, `uv run ruff format --check .` and `uv run python -m pytest` pass;
  `uv.lock` is committed and up to date.
- PR description: what was done; what was decided and why (boundary rule, size of the polygon
  file); what is left (seed script, registration, schedule, streaming the dump).
