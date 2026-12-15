# Source: Housing (tourist flats and neighborhood boundaries)

> Research report for the housing sources (`source_id`s `housing_airbnb` and `housing_registry`, see Decision 6). Checked against the live sites on 2026-12-06.
> Housing is not a single source: this report covers four candidates (A–D) plus a few rejected
> ones, and ends with a combined recommendation.

## Summary

- **source_id**: `housing_airbnb` (Inside Airbnb) and `housing_registry` (OpenRTA). The research used `housing` for both; they were split on 2026-12-11 (ADR 001).
- **Category**: housing
- **Verdict**: ⚠️ feasible with conditions
- **Reason for the verdict** (one sentence): Inside Airbnb (prices, CC BY 4.0, quarterly) plus the Junta de Andalucía tourism registry (official counts, CC BY 4.0, daily) plus Málaga City Council boundaries (CC BY 4.0, EPSG:4326 GeoJSON) cover everything §6.4 of the spec needs, but prices only exist as quarterly snapshots, with roughly one year of downloadable history, and one of the four snapshots has no prices at all.

### Recommendation

| Need (spec §6.4) | Source | Why |
|---|---|---|
| Median nightly price per area, over time | **A. Inside Airbnb**, `data/listings.csv.gz` | The only open source with prices per listing. Quarterly. |
| Count of tourist flats per area, over time | **B. OpenRTA** (official registry) as the main count, **per neighborhood only** (ADR 001); Inside Airbnb's active-listing count shown next to it | The official registry is complete for legal flats and updated daily. Airbnb only shows one platform. |
| Map polygons (`areas`) | **C. Málaga City Council**: `da_cartografiaDistritoMunicipal-4326.geojson` (11 districts) and `da_cartografiaBarrio-4326.geojson` (419 neighborhoods) | These are the official boundaries, already in WGS84. Inside Airbnb's own GeoJSON is the same 11 districts and is not needed. |
| Optional context | **D. INE** (tourist dwellings by census section, twice a year; IPVA rent index by census district, yearly) | Official cross-checks. Not needed for v1. |

What to build next (the collector wave):

1. `areas`: a seed script loads the 11 districts (`kind='district'`) and the 419 neighborhoods (`kind='neighborhood'`) from source C, with their official code in `external_id` (`ID_DISMUNI` / `ID_BARRIO`), and is run again by hand when the City Council publishes a new version. This is not collector code.
2. Inside Airbnb collector: one `RawSnapshot` per quarterly `listings.csv.gz`. The collector emits one `Observation` per listing with a usable price (category `tourist_night`, unit `EUR/night`). Per-area medians and counts are computed in SQL by joining `items.location` to `areas.geom`, instead of trusting the `neighbourhood_cleansed` column.
3. OpenRTA collector: download the full JSON dump (not the CSV, see below) on a weekly or monthly schedule, keep only `Vivienda de uso turístico` in `MÁLAGA` municipality, and store the count per neighborhood. A registered flat has no price, so these counts use their own contract, approved in [ADR 001](../adr/001-registered-flat-counts-contract.md): the collector (`source_id` `housing_registry`) implements `RegisteredFlatCountCollector` and returns `RegisteredFlatCount`s, stored in `registered_flat_counts` (migration 002). Counts are per neighborhood only, never per district.

## A. Inside Airbnb — Málaga

### Access

- **URL / endpoint**: listing page <https://insideairbnb.com/get-the-data/> (section "Malaga, Andalucía, Spain"). The files live under
  `https://data.insideairbnb.com/spain/andaluc%C3%ADa/malaga/<YYYY-MM-DD>/`:
  - `data/listings.csv.gz`: detailed listings (90 columns, about 5.3 MB). **Use this one.**
  - `visualisations/listings.csv`: summary (19 columns, about 2.7 MB). The price is rounded to whole euros.
  - `visualisations/neighbourhoods.geojson` and `neighbourhoods.csv`: the 11 Málaga **districts** (see Known issues).
  - `data/calendar.csv.gz` and `data/reviews.csv.gz` are not needed.
- **Snapshot index**: the page is a Gatsby site. The full list of snapshots, including the archived ones that are hidden behind a "show archived data" button, is in the static query `https://insideairbnb.com/page-data/sq/d/3176684073.json` (`data.allData.datasets[]`, filter `link == "malaga"`). The hash changes when the site is rebuilt, so the collector should read the `staticQueryHashes` list from `https://insideairbnb.com/page-data/get-the-data/page-data.json` first.
- **Type**: open data (file download).
- **Authentication**: none.
- **Format**: CSV (gzip). Example (fixture, trimmed columns):
  ```
  id,last_scraped,neighbourhood_cleansed,latitude,longitude,property_type,room_type,...,price,price_quote_checkin_date,price_quote_checkout_date,price_quote_price_per_night,...,license
  330760,2026-09-29,Centro,36.729786,-4.413462,Private room in townhouse,Private room,...,$55.00,2026-10-04,2026-10-05,55.00,...,"...VFT/MA/12240"
  ```
- **How to filter to Málaga**: the dataset is already Málaga municipality only. All 9,505 listings of the 2026-09-28 snapshot fall inside the official city districts (checked with a point-in-polygon test).

### Terms

- **License**: CC BY 4.0. Verbatim from the get-the-data page: *"Inside Airbnb provides public access to quarterly datasets for cities and regions, covering approximately the last 12 months. These datasets are available to download and use under the Creative Commons Attribution 4.0 International (CC BY 4.0) licence."* and *"If you use our data, please credit Inside Airbnb as the source."*
- **robots.txt**: only `ia_archiver` is disallowed (`/get-the-data`). There are no rules for other agents.
- **Rate limits**: none published. We need 1–2 files per quarter.
- **Required attribution**: "Data: Inside Airbnb (insideairbnb.com), CC BY 4.0", with the snapshot date, on the housing page and in CSV downloads.
- **Important**: this is third-party data scraped from Airbnb. We download Inside Airbnb's published files. **We never scrape Airbnb ourselves** (CLAUDE.md rule 6).

### Data

- **Update frequency**: quarterly. Snapshots seen: 2025-12-31, 2026-03-31, 2026-06-30, 2026-09-28. The next one is expected around the end of December 2026.
- **Available history**: only the last 4 quarters can be downloaded. The 2025-09-30 path returns `403 Forbidden`. Older data needs an "archived data request" to Inside Airbnb. **Consequence: we must start archiving every snapshot ourselves (raw storage, spec §3) as soon as possible, or each quarter we wait loses one more snapshot.** The `Last-Modified` dates show that older snapshots were re-uploaded in July 2026, so a snapshot's files can change after publication.

  | Snapshot | Listings | Entire home/apt | With a price | Median price, entire home (EUR) |
  |---|---|---|---|---|
  | 2025-12-31 | 8,811 | 7,878 | **0** | — |
  | 2026-03-31 | 8,098 | 7,358 | 6,837 | 159 |
  | 2026-06-30 | 9,573 | 8,481 | 7,826 | 178 |
  | 2026-09-28 | 9,505 | 8,431 | 7,626 | 157 |

- **Useful fields → `Observation`** (one observation per listing per snapshot):

  | Observation | Value |
  |---|---|
  | `source_id` | `"housing_airbnb"` |
  | `item_id` | `"airbnb:<id>"` (the Airbnb listing id is stable across snapshots) |
  | `item_name` | `"<room_type> · <property_type>"`, never the free-text `name` |
  | `category` | `"tourist_night"` |
  | `price` | `Decimal(price_quote_price_per_night)`. If that is empty, use `Decimal(price.lstrip("$").replace(",", ""))`. Skip the listing if both are empty. |
  | `unit` | `"EUR/night"` (`price_quote_raw` has `"currency": "EUR"`; the `$` in `price` is only formatting) |
  | `observed_at` | the snapshot date (`publishDate`, UTC midnight). Do not use `last_scraped`, which varies by a day within one snapshot. The primary key `(item_id, category, observed_at)` then deduplicates reprocessing. |
  | `location` | `Point(latitude, longitude)` (WGS84, randomly shifted by up to ~150 m by Airbnb, so it is fine for neighborhood aggregation, not for exact addresses) |
  | `extra` | `room_type`, `property_type`, `accommodates`, `bedrooms`, `minimum_nights`, `availability_365`, `number_of_reviews_ltm`, `estimated_occupancy_l365d`, `calculated_host_listings_count`, `license`, `price_quote_checkin_date`, `price_quote_checkout_date`, `snapshot_date` |

  Count per area = number of items observed in that snapshot. Median per area = `percentile_cont(0.5)` over the observations, with filters (below).

- **Known issues**:
  - **The "neighbourhoods" are districts.** `neighbourhood_cleansed` and `neighbourhoods.geojson` contain Málaga's 11 municipal *districts* (Centro, Este, …), and `neighbourhood_group_cleansed` is empty. For neighborhood-level maps we must spatially join the coordinates to the City Council neighborhoods (source C). I checked that Inside Airbnb's district label matches the official district polygon for all 9,505 listings.
  - **The 2025-12-31 snapshot has no prices** (`price` is empty in all rows). Our price series therefore starts at 2026-03-31. Counts can still be used. (Superseded on 2026-12-15, Decision 4: listings without a price are dropped, so this snapshot yields no observations.)
  - About 10% of listings have no price in every snapshot (977 of 9,505 on 2026-09-28). These are usually unavailable listings.
  - **The price is a quote for a specific stay.** `price_quote_*` shows the check-in and check-out dates used, which vary per listing (a few nights in the following weeks). It is not a yearly average, it can be affected by minimum stays and seasonality, and it does not say whether cleaning fees are included. We will label it "advertised nightly price in the snapshot".
  - **Outliers**: the maximum is `$110,700.00` per night. Proposed filter: `0 < price ≤ 2000` and `room_type == "Entire home/apt"` for the headline median, with all room types still counted.
  - `license` is free text with HTML `<br />` tags. It mixes the national registration number (`ESFCTU…VUT/MA/…`), the regional one (`VUT/MA/NNNNN` or `VFT/MA/NNNNN`), "Exempt", or nothing (2,220 of 9,505). I cross-checked the regional number against OpenRTA (source B): 2,929 match a flat registered in Málaga city, 268 match one in another municipality, 2,796 are not in the current registry (withdrawn, mistyped or invented), and 341 numbers are used by more than one listing. This is a good "how many listings are not in the registry" metric, but the parsing is fuzzy and should be labelled as an estimate.
  - **Personal data**: the file contains host names, host ids, host profile and picture URLs, and free-text descriptions. The collector must drop them before storing `extra`. The raw snapshot will still contain them, so raw storage must not be public.

## B. Junta de Andalucía — Registro de Turismo de Andalucía (OpenRTA)

### Access

- **URL / endpoint**:
  - Catalogue entry: <https://www.juntadeandalucia.es/datosabiertos/portal/dataset/openrta>
  - Full dump, JSON (**use this one**): `https://datos.juntadeandalucia.es/api/v0/openrta/all?format=json`, which redirects (302) to `https://www.juntadeandalucia.es/ssdigitales/festa/download-pro/dataset-openrta.json` (about 333 MB, all of Andalucía, every type of tourism business).
  - Full dump, CSV: `…/all?format=csv` → `dataset-openrta.csv` (about 70 MB). **Do not use it** (see Known issues).
  - API: OpenAPI spec at `https://datos.juntadeandalucia.es/api/v0/openrta/openapi.json`. Useful endpoints: `GET /api/v0/openrta/search/lastUpdateData` → `{"date":"2026-12-06T03:23:14.000Z"}` and `GET /api/v0/openrta/count`.
- **Type**: official open data (download plus API).
- **Authentication**: none.
- **Format**: JSON array of flat objects (72 keys). Example (fixture, personal fields removed):
  ```json
  {"id": 26618, "registration_code": "VUT/MA/00610", "registration_date": "20160601",
   "objects_type_id": "Vivienda de uso turístico", "group": "Completa",
   "municipalities": "MÁLAGA", "municipality_id": 4754, "postal_code": "29003",
   "coord_x": "371162,56", "coord_y": "4062903,09", "srid": "25830",
   "tot_gen_places": 4.0, "tot_gen_ua": 2.0}
  ```
- **How to filter to Málaga**: `objects_type_id == "Vivienda de uso turístico"` and `municipalities == "MÁLAGA"` (`municipality_id == 4754`). On 2026-12-06 this gives **12,603 registered tourist flats** (11,880 whole-flat, 715 by rooms). For comparison, Inside Airbnb shows 9,505 listings.

### Terms

- **License**: CC BY 4.0. The catalogue page says "Licencia: Reconocimiento 4.0 Internacional (CC BY 4.0)" and links to <http://creativecommons.org/licenses/by/4.0/deed.es_ES>.
- **robots.txt**: `www.juntadeandalucia.es/robots.txt` does not disallow `/datosabiertos/` or `/ssdigitales/`. `datos.juntadeandalucia.es/robots.txt` returns HTTP 400 (it does not exist).
- **Rate limits**: none published. The dump is large, so download it at most once a week, compressed if possible (`Accept-Encoding: gzip`).
- **Required attribution**: "Fuente: Registro de Turismo de Andalucía (OpenRTA), Junta de Andalucía, CC BY 4.0".

### Data

- **Update frequency**: daily (catalogue: "Frecuencia de actualización: Diario"). The dump's `Last-Modified` header was 2026-12-06 12:22 UTC.
- **Available history**: **none**. The dump is the current state of the registry. Withdrawn flats disappear, so the stock on a past date cannot be rebuilt from `registration_date`. Our own history starts with our first download, so we should store the raw dump each time (or at least the filtered Málaga subset).
- **Useful fields**: `id` (registry record id), `registration_code`, `registration_date` (`YYYYMMDD`), `group` (Completa / Por habitaciones), `tot_gen_places` (beds), `tot_gen_ua` (rooms), `coord_x`/`coord_y` (**EPSG:25830, ETRS89 / UTM 30N, with a decimal comma**), `postal_code`.
- **Mapping**: this is a count, not a price, so it does not fit `Observation` (`price` and `unit` are required). It goes in its own model, `RegisteredFlatCount`: one count per neighborhood (identified by `ID_BARRIO`) and date, for every neighborhood, with `count = 0` when it has no registered flats ([ADR 001](../adr/001-registered-flat-counts-contract.md)). A reprojected point-in-polygon check against source C put 12,491 of the 12,602 geolocated flats inside a city neighborhood. By district (research evidence only: counts are stored and shown per neighborhood, never per district, per ADR 001): Centro 7,376, Carretera de Cádiz 1,515, Este 1,421, Cruz de Humilladero 764, Bailén-Miraflores 509, Teatinos-Universidad 245, Churriana 233, Palma-Palmilla 215, Ciudad Jardín 100, Puerto de la Torre 78, Campanillas 35. The other 111 fall outside every polygon (coordinates are probably wrong).
- **Known issues**:
  - **The CSV dump is malformed.** The header has 72 columns, but 139,249 of 179,299 rows have 92 pipe-separated fields, so columns shift. Parsing it naively finds only 2,613 Málaga flats instead of 12,603. The JSON dump is consistent (1,463 records carry 20 extra keys, but each key is named, so it parses fine).
  - **The `GET /search` endpoint is unusable for us.** Every parameter is required (use `-` for "any"), and it rejects any accented enum value (`Vivienda de uso turístico`, `MÁLAGA`) with HTTP 422, whether it is sent as UTF-8 or Latin-1. The POST variant was not tested. Downloading the dump and filtering it locally is simpler and only one request.
  - **Personal data**: the dump includes `holder` (the owner's name), `email`, `phone`, `mobile`, `catastral_ref`, full addresses, and in some shifted records email addresses in the wrong column. The collector must keep only the fields listed above. The fixture has them removed.
  - The legal name in Andalucía is now *vivienda con fines turísticos* (VFT), but the registry still labels the type "Vivienda de uso turístico" and new codes still use `VUT/MA/`. Airbnb listings quote both `VUT/MA/…` and `VFT/MA/…`.

## C. Málaga City Council — district and neighborhood boundaries

### Access

- **URL / endpoint**:
  - Neighborhoods: <https://datosabiertos.malaga.eu/dataset/sistema-de-informacion-cartografica-barrio> → `https://datosabiertos.malaga.eu/recursos/urbanismoEInfraestructura/planimetria/callejero/da_cartografiaBarrio-4326.geojson`
  - Municipal districts: <https://datosabiertos.malaga.eu/dataset/sistema-de-informacion-cartografica-distrito-municipal> → `…/callejero/da_cartografiaDistritoMunicipal-4326.geojson`
  - Each one is also published in EPSG:25830 (`-25830.*`) and as CSV, GML, KML and zipped shapefile.
  - Related, not needed: census districts, postal districts, health districts, and the street-to-neighborhood table `tramos_calle_BarrioDismuni.csv`. The many "Planos de distrito/barrios" datasets are PDFs only.
- **Type**: open data (static file download, generated by a WFS export).
- **Authentication**: none.
- **Format**: GeoJSON FeatureCollection, `crs = urn:ogc:def:crs:EPSG::4326`, UTF-8. The coordinates are **3D** (`[lon, lat, ~0]`) and must be forced to 2D (`ST_Force2D`) before inserting into `GEOGRAPHY(MULTIPOLYGON, 4326)`. Most features are `Polygon` and need `ST_Multi`.
  - Districts: 11 features, properties `{"ID_DISMUNI": 110, "NUMERO": 1, "NOMBRE": "CENTRO"}`.
  - Neighborhoods: 419 features, properties `{"ID_BARRIO": 1481, "NUMBARRIO": 307, "NOMBARRIO": "CAÑADA DE CEUTA               ", "NOMCOMUNBAR": "…"}`.
- **How to filter to Málaga**: these files only cover Málaga municipality.

### Terms

- **License**: CC BY 4.0 ("Creative Commons Atribución/Reconocimiento 4.0 Licencia Pública Internacional — CC BY 4.0" on both dataset pages). Note that some older PDF plan datasets on the same portal use CC BY-SA 3.0 ES; we do not use those.
- **robots.txt**: `Disallow: /api/`, `Crawl-Delay: 10`. **The CKAN API is disallowed for crawlers**, so the collector must download the static `/recursos/...` URLs above (which are allowed) and wait at least 10 s between requests. During this research I made one CKAN `package_search` call before reading robots.txt; after that I only used HTML pages and static files.
- **Rate limits**: Crawl-Delay 10 s.
- **Required attribution**: "Fuente: Ayuntamiento de Málaga — datosabiertos.malaga.eu, CC BY 4.0".

### Data

- **Update frequency**: not stated. Both files had `Last-Modified: 2026-10-08` and a WFS `timeStamp` of 2026-10-08. Boundaries change rarely, so a manual or yearly refresh is enough.
- **Available history**: the vector layers only show the current version. Old versions exist as PDFs (2022, 2023, 2025) and a 2011 KMZ.
- **Mapping to `areas`**:

  | `areas` column | District file | Neighborhood file |
  |---|---|---|
  | `kind` | `'district'` | `'neighborhood'` |
  | `name` | `NOMBRE.strip()` (e.g. `CENTRO`; consider title-casing for display) | `NOMBARRIO.strip()` |
  | `external_id` (migration 002) | `str(ID_DISMUNI)` | `str(ID_BARRIO)` |
  | `geom` | `ST_Multi(ST_Force2D(geom))` | same |

- **Known issues**:
  - Names are upper case and **padded with trailing spaces** (`"CIUDAD JARDIN "`). Accents are inconsistent (`CIUDAD JARDÍN` neighborhood vs `CIUDAD JARDIN ` district).
  - **The neighborhood layer has no district field.** Neighborhood → district must come from a spatial join (centroid in polygon) or from `tramos_calle_BarrioDismuni.csv`. The `areas` table has no `parent_id`, so this relation is not stored today. A check on 2026-12-11 found 5 neighborhoods split between two districts (for example La Trinidad, Centro 53.2% / Bailén-Miraflores 46.8%), so district totals cannot be derived exactly from neighborhoods (see ADR 001).
  - 419 neighborhoods include industrial estates, the airport and "DSMO" (scattered rural) areas. Most will have zero tourist flats: 282 neighborhoods contain at least one Airbnb listing and 287 at least one registered flat. After `.strip()`, names are unique within each kind (checked), so `UNIQUE (kind, name)` holds today. The loader should still assert it.

## D. Optional — official statistics (INE, Ministry)

| Dataset | Geographic level for Málaga | Frequency / latest | Format | Verdict |
|---|---|---|---|---|
| INE experimental "Medición del número de viviendas turísticas" ([page](https://www.ine.es/experimental/viv_turistica/experimental_viv_turistica.htm), [tables](https://www.ine.es/experimental/viv_turistica/exp_viv_turistica_tablas.htm)) | Municipality (jaxiT3 tables 39363–39366, Tempus API) and **district / census section** (table 5, one xlsx per period, e.g. `exp_viv_turistica_tabla5_MAY2026.xlsx`, 4.4 MB) | Twice a year (May and November since late 2024; previously February and August). Periods AGO2020 → MAY2026. | xlsx, JSON API | ✅ Useful official cross-check of counts (scraped from 3 platforms and deduplicated), with history back to 2020. Census districts and sections ≠ municipal districts and neighborhoods. Not for v1. |
| INE IPVA rent price index, table 59061 "Índices por distritos de municipios capitales de provincia" (`servicios.ine.es/wstempus/js/ES/DATOS_TABLA/59061`) | Málaga "distrito 01…11" (**census** districts) | Yearly, latest 2024 | JSON API | ⚠️ It is an index (base 2015) and yearly change, not EUR. It is long-term rent, not tourist. Optional context only. |
| MIVAU SERPAVI (state rent reference index) | Census section (map viewer) | Yearly, with a lag of about 2 years | The `/serpavi` page returned 404 on 2026-12-06. Bulk download not confirmed. | ❌ Not verified; skip for v1. |
| National Single Rental Registry (Registro Único de Arrendamientos, 2025) | — | — | No open dataset found | ❌ No open data. Its numbers only appear inside Airbnb's `license` field. |
| Málaga City Council IPRA (own rent index by district and neighborhood) | District / neighborhood | Occasional PDF studies | PDF | ❌ Not machine-readable. |

## Verification

- Date of the checks: **2026-12-06**. User-Agent: `BoqueronIndex/0.1 (+https://github.com/devmcap/boqueron-index)`.
- Requests made (all `curl -sSL -A "$UA"`, plus local Python analysis on the downloaded files):
  - Inside Airbnb: `get-the-data/`, `robots.txt`, `page-data/get-the-data/page-data.json` and its 3 static queries, `HEAD` on 4 archived snapshot URLs, `visualisations/listings.csv` for the 4 snapshots, and `data/listings.csv.gz`, `neighbourhoods.geojson` and `neighbourhoods.csv` for 2026-09-28.
  - Málaga: home page, `robots.txt`, 1 CKAN `package_search` (before reading robots.txt), 2 dataset search pages, 2 dataset pages, and 2 GeoJSON files, with ≥10 s between requests after reading robots.txt.
  - Junta: `robots.txt`, catalogue page, `openapi.json`, `lastUpdateData`, `count`, 2 `option-values` calls, a few failed `search` calls (HTTP 422), the CSV dump and the JSON dump.
  - INE: experimental pages (3), Tempus `SERIES_TABLA/39364`, `DATOS_TABLA/59061?nult=1`, and a `HEAD` on one xlsx.
- Real responses saved as fixtures, one folder per source id (see the `README.md` in each folder for how each file was trimmed):
  - `src/boqueron/collectors/housing_airbnb/fixtures/`:
    - `insideairbnb_listings_2026-09-28_sample.csv`: 50 real rows from `data/listings.csv.gz` with the 19 columns we would use. It includes rows with no price, extreme-price outliers, every room type, empty and "Exempt" licenses, and 3 rows per district.
    - `insideairbnb_neighbourhoods_2026-09-28.csv` (complete) and `insideairbnb_neighbourhoods_2026-09-28_sample.geojson` (2 of 11 features).
  - `src/boqueron/collectors/housing_registry/fixtures/` (the City Council boundary samples live here because the registry collector uses them to assign flats to neighborhoods; the `areas` seed script loads the same files):
    - `openrta_vut_malaga_2026-12-06_sample.json`: 20 Málaga tourist-flat records, including one without coordinates and one rented by rooms, keeping only non-personal fields.
    - `malaga_districts_4326_sample.geojson`: 3 of 11 districts (Centro, Este as the only `MultiPolygon`, and Ciudad Jardín with a trailing space in its name).
    - `malaga_neighborhoods_4326_sample.geojson`: 10 of 419 neighborhoods, all in Centro or around it.

## Decisions (tech lead, 2026-12-06)

1. **Registry counts get their own model.** OpenRTA counts will not be stored as fake-priced `Observation`s. Designed and approved on 2026-12-11 in [ADR 001](../adr/001-registered-flat-counts-contract.md): a housing-only `RegisteredFlatCount` model and a second collector protocol in `core/models.py`, the `registered_flat_counts` table (migration 002) and `GET /v1/housing/registered-flats`. Counts are per neighborhood only (there is no district level), the neighborhood is identified by its `ID_BARRIO` code, and every neighborhood gets a count on each date (`0` when it has no registered flats).
2. **`areas` is loaded by a seed script**, not by a migration. The script downloads the City Council GeoJSON files (source C) and fills `areas`, including `external_id` (2026-12-11, ADR 001). It runs by hand and again when the boundaries change.
3. **`observed_at` for Inside Airbnb is the snapshot `publishDate` at 00:00 UTC.**
4. **Headline median filter**: entire homes only (`room_type == "Entire home/apt"`) with `0 < price ≤ 2000` EUR/night. ~~Every listing still counts towards the number of listings.~~ **Updated 2026-12-15**: listings without a price are dropped (no `Observation`), so a snapshot with no prices (2025-12-31) yields no observations, and the Airbnb listing count per area only covers priced listings (every room type). Official counts of tourist flats come from OpenRTA ([ADR 001](../adr/001-registered-flat-counts-contract.md)).
5. **No request for archived Inside Airbnb data.** History starts with the snapshots that can be downloaded today (prices from 2026-03-31) and grows one quarter at a time, as long as every raw snapshot is stored.
6. **Distinct source ids (2026-12-11, ADR 001)**: Inside Airbnb is `housing_airbnb` and OpenRTA is `housing_registry`.
7. **OpenRTA collector details (2026-12-15)**, the open point left by ADR 001:
   - The City Council neighborhood GeoJSON (`da_cartografiaBarrio-4326`, source C) is committed once, unmodified, in `src/boqueron/collectors/housing_registry/data/`, with a README recording its URL, download date, `Last-Modified` and the CC BY 4.0 attribution. The collector receives the loaded polygons at construction, so `parse()` stays pure; the wave 2 `areas` seed script reads the same file.
   - Flats without coordinates or outside every polygon are not counted; `parse()` logs one `WARNING` with the number of flats counted and skipped.
   - `observed_at` is the UTC date of the snapshot's `fetched_at` at 00:00.
   - Loading the whole ~333 MB JSON dump in memory is acceptable for now; streaming is a later optimisation.

## Open questions

1. Should `areas` get a `parent_id` (neighborhood → district)? This needs a new migration. (The stable `external_id` was added in migration 002, see ADR 001.)
