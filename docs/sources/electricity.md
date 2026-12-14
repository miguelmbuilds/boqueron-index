# Source: Red Eléctrica REData — PVPC hourly prices

> Report filled in by the research agent for each source. Copy this file to `docs/sources/<source_id>.md`.

## Summary

- **source_id**: `electricity`
- **Category**: electricity
- **Verdict**: ✅ feasible
- **Reason for the verdict** (one sentence): Red Eléctrica's REData API returns the official hourly PVPC 2.0TD price for any day from 2021-06-01 onwards as JSON, with no key, timezone-aware timestamps and correct 23/25-hour DST days; non-commercial reuse with attribution is allowed.

**Recommendation: REData (`apidatos.ree.es`) as the primary source; ESIOS as an optional fallback only.**
REData needs no token and returns exactly the same PVPC values as ESIOS indicator 1001 (checked for 2026-12-06: all 24 values identical, same `last-update`). ESIOS adds UTC timestamps and per-zone values, but those zones all carry the same PVPC 2.0TD price, and its documentation shows an `x-api-key` token that we would have to request and keep as a secret. REData covers everything the spec needs (today, tomorrow, monthly trend, backfill).

## Access

- **URL / endpoint**:

  ```
  GET https://apidatos.ree.es/en/datos/mercados/precios-mercados-tiempo-real
      ?start_date=2026-12-06T00:00
      &end_date=2026-12-06T23:59
      &time_trunc=hour
  ```

  - `start_date` / `end_date`: `YYYY-MM-DDTHH:MM`, interpreted as **Madrid local time** (the response timestamps start at `T00:00:00.000+01:00`). Ask for `T00:00`–`T23:59` to get one full local day.
  - `time_trunc`: **mandatory** (without it: `400 "Bad request. Argument missing: time_trunc."`). Only `hour` works for this widget; `day` is rejected (`"The peninsular geo_limit param does not allow the day time_trunc for this widget."`). REData has no 15-minute `time_trunc` value.
  - `/en/` vs `/es/` only changes series titles (`"Spot market price"` vs `"Precio mercado spot"`). Use `/en/` and match series by **`id`**, never by title.
  - `geo_limit` / `geo_ids` (optional): documented values are `peninsular` (8741), `canarias` (8742), `baleares` (8743), `ceuta` (8744), `melilla` (8745). The docs say that for a specific region "you must send all the above parameters" (`geo_trunc=electric_system&geo_limit=...&geo_ids=...`). **Not needed**: without them the response is the Peninsula (`"title":"Precios mercado peninsular en tiempo real"`). With `geo_limit=canarias&geo_ids=8742` the API returns the same PVPC values and the same title, so the filter seems to have no real effect on this widget. Málaga is in the Peninsula zone anyway.

- **Type**: official API (Red Eléctrica de España, the Spanish TSO).
- **Authentication**: none for REData. Only `GET` is allowed. CORS is open (`Access-Control-Allow-Origin: *`). There is an Imperva CDN in front that sets cookies; we can ignore them.
- **Format**: JSON (JSON:API-like). Minimal example, trimmed from `fixtures/pvpc_20261206.json`:

  ```json
  {
    "data": {"type": "Precios mercado peninsular en tiempo real", "id": "mer13",
             "attributes": {"last-update": "2026-12-05T20:46:48.000+01:00"}},
    "included": [
      {"type": "PVPC", "id": "1001",
       "attributes": {"title": "PVPC", "magnitude": "price",
                      "last-update": "2026-12-05T20:46:48.000+01:00",
                      "values": [
                        {"value": 235.62, "percentage": 0.4927, "datetime": "2026-12-06T00:00:00.000+01:00"},
                        {"value": 223.04, "percentage": 0.4883, "datetime": "2026-12-06T01:00:00.000+01:00"}
                      ]}},
      {"type": "Spot market price", "id": "600",
       "attributes": {"values": [{"value": 242.6, "datetime": "2026-12-06T00:00:00.000+01:00"}]}}
    ]
  }
  ```

  - Series `id: "1001"` = **PVPC 2.0TD** (the regulated tariff for households, ≤ 15 kW). This is the one we want.
  - Series `id: "600"` = day-ahead spot market price (OMIE). It is wholesale, not what a household pays. We can keep it in `extra` or ignore it.
  - `value` is in **EUR/MWh**. `percentage` is only that series' share of the sum of all series in the response and means nothing. Ignore it.

- **How to filter to Málaga**: the default (Peninsula) zone covers Málaga. No province filter exists or is needed, because the PVPC price is the same for the whole Peninsula (and, today, the same in all five zones; see ESIOS below).

### ESIOS (alternative, evaluated)

```
GET https://api.esios.ree.es/indicators/1001?start_date=2026-12-06T00:00&end_date=2026-12-06T23:59
Accept: application/json; application/vnd.esios-api-v1+json
x-api-key: <personal token>
```

- Indicator 1001 = `"Término de facturación de energía activa del PVPC 2.0TD"`, unit `"Precio €/MWh"`, time `"Hora"`.
- It returns 24 values for **each** of the 5 zones (Península 8741, Canarias 8742, Baleares 8743, Ceuta 8744, Melilla 8745). Every value has `datetime` (local), `datetime_utc` and `geo_id`. On 2026-12-06 all five zones had identical values, and they matched REData exactly.
- **Token**: the documentation sends `x-api-key`. Tokens are requested personally via https://www.esios.ree.es/es/token (the form did not render for our fetcher, so the exact process is unverified). **Surprise:** our single request *without* a token returned `200` with full data, but the response came from CloudFront's cache (`X-Cache: Hit from cloudfront`, `Age: 169`). We should not rely on tokenless access: it may be a cache side effect.
- ESIOS supports `time_trunc=fifteen_minutes`, but indicator 1001 is hourly, so that does not help.
- No token was requested or used for this report.

| | REData | ESIOS |
|---|---|---|
| Auth | none | personal token (`x-api-key`) per docs |
| PVPC values | identical | identical |
| Timestamps | local with offset | local with offset + explicit UTC |
| Zones | Peninsula (filter has no visible effect) | 5 zones, same values today |
| Max range | 744 hours per request | not documented |
| Extra data | spot price in the same call | ~2,000 indicators |
| Terms | ree.es legal notice (non-commercial) | ESIOS terms not verified |

## Terms

- **License or terms of use**: the REData pages fall under the ree.es legal notice, https://www.ree.es/en/legal-notice-privacy-policy (section 5.1). Verbatim:
  > "users may view and obtain a personal temporary copy of the content ... publish them on their website or create company or academic content, as long as it is for information only, and not for commercial purposes."

  > "Mention the Company clearly and explicitly as the source of the information and data." and "Mention the date of the latest update of the information and data."

  Outside those uses, reuse "is strictly prohibited" unless "expressly authorised in writing by the owner". The Boquerón Index is a non-commercial, informational public site, so it fits. **If the project ever becomes commercial (ads, paid API), we need written permission from REE.** The notice is generic for the website and does not mention the API specifically. The ESIOS terms page did not render, so ESIOS terms are unverified.
- **robots.txt**: `apidatos.ree.es/robots.txt` returns 404 (no robots file for the API host). `www.ree.es/robots.txt` only disallows search and filter paths. `api.esios.ree.es/robots.txt` returns 403. None of them restrict the API endpoints.
- **Rate limits**: none documented for REData. The only hard limit found is **744 hours per request** (`"Request out of range. Max limit at hour level: 744 hours."`), so at most one 31-day month per call. We will make about 2 requests per day, plus a one-off backfill of about 67 monthly requests. Space them out (for example 1 request every few seconds) and send `User-Agent: BoqueronIndex/0.1 (+https://github.com/miguelmbuilds/boqueron-index)`.
- **Required attribution**: name Red Eléctrica as the source and show the date of the latest update. Suggested footer on the electricity page: "Source: Red Eléctrica (REData API), PVPC 2.0TD. Last updated: {last-update}". The `last-update` field in the response gives the date.

## Data

- **Update frequency**: once a day. The next day's PVPC appears at about **20:15–20:50 Madrid time** (`Europe/Madrid`). REE's PVPC page says "We publish every day, at 8.15 p.m., the hourly electricity tariffs". The `last-update` stamps observed in the API are later: `20:46:48` (for 2026-12-06), `20:46:09` (2026-11-30), `20:46:05` (2026-10-25), `20:46:32` (2026-03-29), `20:19:18` (2021-06-01). Before publication, a request for tomorrow returns only the spot series (id 600, published around 14:30–15:00) and **no PVPC series**. The collector must treat a missing `1001` series as "not published yet", not as an error. **Suggested schedule**: run at 21:00 and 22:00 Madrid time for tomorrow, with retries, plus one early-morning run for today as a safety net.
  _Tomorrow check (2026-12-07)_: not observed live; see the Verification section.
- **Available history**:
  - PVPC (id 1001) is available from **2021-06-01**, the start of the 2.0TD tariff. On 2021-05-31 and earlier (checked 2014-04-01), the response only has the spot series. Older PVPC tariffs (2.0A, 2.0DHA...) are not in this widget. ESIOS has them under other indicators if ever needed.
  - **Backfill**: loop month by month with `time_trunc=hour`, `start_date=YYYY-MM-01T00:00`, `end_date=<last day>T23:59` (720–744 values per call, verified for November 2026: 720 values). From 2021-06 to 2026-11 that is 66 requests.
- **Useful fields** and how they map to `Observation`:

  | Observation | Value |
  |---|---|
  | `source_id` | `"electricity"` |
  | `item_id` | **Decided (2026-12-06): one fixed item `"pvpc-2.0td-peninsula"`**, with one observation per delivery hour (the hour is identified by `observed_at`). Today's curve, tomorrow's curve and the monthly trend are all queries over this one series. |
  | `item_name` | `"PVPC 2.0TD (Peninsula)"` |
  | `category` | `"kwh"` |
  | `price` | `Decimal(str(value)) / 1000` → EUR/kWh (235.62 EUR/MWh → `0.23562`). Build the `Decimal` from the JSON text, never from a float. With `json.loads(..., parse_float=Decimal)` it is exact. |
  | `unit` | `"EUR/kWh"` |
  | `observed_at` | `datetime.fromisoformat(v["datetime"]).astimezone(UTC)`: the **start** of the delivery hour in UTC |
  | `location` | `None` (zone-wide price) |
  | `extra` | `{"zone": "peninsula", "tariff": "2.0TD", "price_eur_mwh": "235.62", "local_hour": "2026-12-06T00:00:00+01:00", "published_at": "<last-update>"}` |

- **15-minute periods**: the market now uses 15-minute periods. In REData that shows in the **spot series (id 600), which returns 96 values per day even with `time_trunc=hour`** (92 / 100 on DST days). It returned 24 on 2021-06-01 and already 96 on 2025-06-01, 2025-09-01, 2025-09-30 and 2025-10-01. We did not bisect the exact switch date, so the spot history mixes hourly and quarter-hourly granularity, and a parser must not assume either. **PVPC (id 1001) is still hourly**: 24 values per day in REData, and ESIOS describes indicator 1001 with time unit `"Hora"`. So the PVPC collector stays hourly. If the spot price is stored in `extra`, it must be averaged per hour or kept as four quarter-hour values; it must not be read as hourly.
- **Timestamps and DST**: each `datetime` is Madrid local time **with its UTC offset** (`+01:00` in winter, `+02:00` in summer). The offset is enough to convert to UTC, so no tz database lookup is needed. Verified:
  - 2026-03-29 (DST start): **23** values, `01:00+01:00` is followed by `03:00+02:00`, and all 23 UTC instants are unique.
  - 2026-10-25 (DST end): **25** values, `02:00+02:00` then `02:00+01:00`, and all 25 UTC instants are unique.
  - The parser must not assume 24 values. It should check that the count is 23, 24 or 25 and matches the local day length.
- **Known issues**:
  - The `geo_limit`/`geo_ids` filter seems to be ignored by this widget (the title stays "peninsular"). It is harmless for us, but do not use it to tell zones apart.
  - Including `geo_limit` changes the set of series returned (with `geo_limit=canarias` only PVPC came back) and the meaningless `percentage` values.
  - Series titles depend on the language prefix. Match by `id` (`"1001"`).
  - Occasionally the API returned an empty reply (`curl: (52) Empty reply from server`) and worked on retry. Errors come back as `{"errors":[{"status":"400",...,"detail":"The requested data is currently unavailable. Please try again later.","description":"..."}]}`. The `detail` text is the same for every error, so read `description`.
  - PVPC values in EUR/MWh already include tolls and charges (the full energy term of the 2.0TD bill, matching ESIOS indicator 1001). They exclude the power term, electricity tax and VAT. The website should state this.
  - The `Date` response header from REData's CDN did not match the local UTC clock in one response (off by one hour). Do not use the HTTP `Date` header as `fetched_at`; use the local clock.

## Verification

- Checked on **2026-12-06** with `curl` and a short Python script, sending `User-Agent: BoqueronIndex/0.1 (+https://github.com/devmcap/boqueron-index)`. In total about 30 requests to REData (including the polling for tomorrow's prices) and 1 to ESIOS (no token).

  ```bash
  UA="BoqueronIndex/0.1 (+https://github.com/devmcap/boqueron-index)"
  B="https://apidatos.ree.es/en/datos/mercados/precios-mercados-tiempo-real"
  curl -sS -A "$UA" "$B?start_date=2026-12-06T00:00&end_date=2026-12-06T23:59&time_trunc=hour"   # 24 PVPC values
  curl -sS -A "$UA" "$B?start_date=2026-10-25T00:00&end_date=2026-10-25T23:59&time_trunc=hour"   # 25 values (DST end)
  curl -sS -A "$UA" "$B?start_date=2026-03-29T00:00&end_date=2026-03-29T23:59&time_trunc=hour"   # 23 values (DST start)
  curl -sS -A "$UA" "$B?start_date=2021-06-01T00:00&end_date=2021-06-01T23:59&time_trunc=hour"   # first day with PVPC
  curl -sS -A "$UA" "$B?start_date=2021-05-31T00:00&end_date=2021-05-31T23:59&time_trunc=hour"   # spot only, no PVPC
  curl -sS -A "$UA" "$B?start_date=2026-11-01T00:00&end_date=2026-11-30T23:59&time_trunc=hour"   # 720 PVPC values
  curl -sS -A "$UA" "$B?start_date=2026-09-01T00:00&end_date=2026-11-30T23:59&time_trunc=hour"   # 400: max 744 hours
  curl -sS -A "$UA" -H "Accept: application/json; application/vnd.esios-api-v1+json" \
       "https://api.esios.ree.es/indicators/1001?start_date=2026-12-06T00:00&end_date=2026-12-06T23:59"
  ```

- Tomorrow's prices (2026-12-07): at 19:10 Madrid time the response for 2026-12-07 had the spot series (`last-update` 14:52) but no PVPC series. Polling was stopped before publication, so the publication time was not observed live; the times above come from `last-update` fields and REE's PVPC page.
- Real responses saved as fixtures in `src/boqueron/collectors/electricity/fixtures/` (raw bytes, unmodified):
  - `pvpc_20261206.json`: REData, normal winter day, 24 hourly PVPC values + 96 quarter-hour spot values.
  - `pvpc_20261025_dst_end.json`: REData, DST end, 25 PVPC values + 100 spot values.
  - `pvpc_20260329_dst_start.json`: REData, DST start, 23 PVPC values + 92 spot values.
  - `esios_1001_20261206.json`: ESIOS indicator 1001 for the same day (5 zones × 24 values), for comparison and as a fallback-parser fixture.

## Open questions for the tech lead

1. ~~`item_id` design~~ **Decided (2026-12-06): one fixed item `pvpc-2.0td-peninsula` with one observation per hour.** Note: spec §5 lists "hour" as an example of an item; the tech lead may want to update that wording.
2. ~~Store the spot price?~~ **Decided (2026-12-06): no, out of scope for v1.** Only PVPC is stored as observations. The spot series stays available in the stored raw responses (`RawSnapshot`) if it is ever needed.
3. ~~Do we want an ESIOS token as a fallback?~~ **Decided (2026-12-06): no.** No token will be requested until there is an actual need for one.
