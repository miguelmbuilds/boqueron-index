# The Boquerón Index — Specification v0.1

> Draft, 2026-12-06. This document is the source of truth for every agent: if something is not covered here, ask before inventing it.

## 1. What it is

The Boquerón Index (inspired by *The Economist*'s Big Mac Index) is a public website that collects real prices in Málaga every day, keeps their history and shows them with maps and charts to answer concrete questions:

- Where is the cheapest fuel near me today, and how has its price changed?
- Which hours are cheapest to run the washing machine today and tomorrow?
- How much does a tourist flat cost per neighborhood, and how many are there?
- How much has the shopping basket gone up, and which supermarket is cheapest?

There is no AI inside the product: AI is part of the development process (see §7).

## 2. Data sources

| Category | Planned source | Frequency | Risk |
|---|---|---|---|
| Fuel | Open REST API from the Spanish Ministry (prices per station, filterable by province; Málaga = 29) | Every 30–60 min | Low |
| Electricity | Red Eléctrica public API (REData) for hourly PVPC prices | Daily (next day's prices around 20:30 Madrid time) | Low |
| Housing / tourist rentals | Inside Airbnb dataset for Málaga + open data (Málaga City Council, Junta de Andalucía, INE) | Quarterly / monthly | Medium (snapshots, not daily series) |
| Groceries | Supermarket chains' websites and unofficial APIs | Daily | **High**: terms of use, blocking and format changes |

**Every source is verified in week 0** (URL, format, license and rate limits) and the result is recorded in `docs/sources/<source_id>.md`. Groceries is only included if its feasibility report is positive. Otherwise it is replaced by a smaller basket or by INE's provincial CPI data.

## 3. Architecture

```
src/boqueron/core/        Shared contract (§4)
src/boqueron/collectors/  One subpackage per source, all following the same contract
src/boqueron/pipeline/    Scheduling, retries and loading into the database
src/boqueron/api/         FastAPI: public read-only API (contract in docs/api/openapi.yaml)
web/                      Next.js: maps, charts and one page per category
db/migrations/            Numbered SQL schema migrations
infra/                    docker-compose for local development; deployment on GCP
docs/                     This spec, API contract, architecture decisions (ADRs) and source reports
```

- **Database**: PostgreSQL with PostGIS (maps of fuel stations and neighborhoods).
- **Scheduling**: locally, a scheduler in a container. In production, Cloud Run Jobs + Cloud Scheduler.
- **Raw data**: every original response is stored (local disk or Cloud Storage) before parsing, so it can be reprocessed if a parser changes.

## 4. Collector contract

This is what allows several agents to work in parallel without stepping on each other. Every collector implements (see `src/boqueron/core/models.py`):

```python
class Collector(Protocol):
    source_id: str  # "fuel", "electricity", ...

    def fetch(self) -> list[RawSnapshot]: ...  # downloads; one original response per request
    def parse(self, raw: RawSnapshot) -> list[Observation]: ...  # parses one snapshot
```

```python
@dataclass
class Observation:
    source_id: str
    item_id: str  # stable id: station, electricity tariff, listing, product
    item_name: str
    category: str  # "gasoline95", "diesel", "kwh", "tourist_night", ...
    price: Decimal
    unit: str  # "EUR/l", "EUR/kWh", "EUR/night", "EUR/kg"
    observed_at: datetime  # UTC
    location: Point | None
    extra: dict  # source-specific fields
```

Registry counts have no price, so they use a second contract (housing only, see `docs/adr/001-registered-flat-counts-contract.md`). Only the OpenRTA collector implements it; every priced source uses `Collector`:

```python
class RegisteredFlatCountCollector(Protocol):
    source_id: str  # "housing_registry"

    def fetch(self) -> list[RawSnapshot]: ...
    def parse(self, raw: RawSnapshot) -> list[RegisteredFlatCount]: ...


@dataclass
class RegisteredFlatCount:
    source_id: str
    neighborhood_id: str  # City Council code ID_BARRIO (never a district)
    count: int  # registered tourist flats, >= 0; 0 is emitted, never omitted
    observed_at: datetime  # UTC, date of the registry state at 00:00
```

Rules:
- `fetch` is the only part that touches the network. It may make several requests (for example one per category page) and returns one `RawSnapshot` per response; a single-request source returns a one-element list. The pipeline stores every snapshot, then calls `parse` on each one (see `docs/adr/002-fetch-returns-a-list.md`).
- `parse` is a pure function: it is tested with **recorded responses** in `collectors/<source_id>/fixtures/`, with no network access.
- No collector writes to the database. Only `pipeline/` does.

## 5. Data model (minimum)

- `sources`: source, URL and license.
- `items`: anything with a price (station, product, listing, electricity tariff), with its location.
- `observations`: `(item_id, category, price, unit, observed_at)`. The time series.
- `runs`: every collector run with its status, duration, record count and error.
- `areas`: Málaga districts and neighborhoods as polygons, with the City Council code (`external_id`).
- `registered_flat_counts`: `(area_id, observed_on, count)`. Registered tourist flats per neighborhood and date, from the tourism registry. Neighborhoods only, one count per date, including `0` (ADR 001).

## 6. Website features (by priority)

1. **Home**: daily summary ("Gasoline 95 in Málaga: X €/l, −2% this week"; "Cheapest electricity hour today: 14:00").
2. **Fuel**: map of stations with prices, fuel-type filter and the cheapest one near me, plus price history per station.
3. **Electricity**: today's and tomorrow's price curve with the cheapest hours highlighted, and the monthly trend.
4. **Housing**: neighborhood map of tourist flats (count and median price) and how it changes between snapshots.
5. **Groceries** (if feasible): evolution of a fixed basket, comparison between chains and shrinkflation detection (same price, smaller quantity). Shrinkflation detection only uses items with a fixed declared size; items sold by variable weight (loose produce, meat trays) are compared by unit price only.
6. **Public API**, documented, with CSV downloads.

## 7. How it is built: agent orchestration

**The tech lead (human)** writes the spec and the contracts, splits the work, reviews every PR and integrates.

**How the work is split**: each task runs in its own agent, git worktree and branch, and ends in one small PR with tests that the tech lead reviews. Project-specific rules for agents live in `CLAUDE.md`.

### Work waves

**Weeks 0–1 · Foundations** (tech lead, helped by an agent)
- Monorepo skeleton, CI, docker-compose, `CLAUDE.md`.
- Collector contract (§4), database schema (§5) and OpenAPI contract.
- In parallel, research on each source (one agent per source) → `docs/sources/*.md`.

**Weeks 1–2 · First parallel wave** (6 agents, one worktree each)
1. Fuel collector
2. Electricity (PVPC) collector
3. Housing collector (snapshot loading)
4. Groceries collector, or its replacement if not feasible
5. FastAPI API implementing the contract endpoints
6. Next.js website using mock data generated from the OpenAPI contract

**Weeks 2–3 · Second wave**
- Pipeline: scheduler, retries, `runs` logging and alerts when a source fails.
- Analytics: changes, minimums and maximums, shrinkflation detection.
- Website pages wired to the real API: map, curves and home page.
- A reviewer agent that checks every PR before the tech lead's review.

**Week 4 · Production and portfolio**
- Deployment on GCP, domain and basic monitoring.
- README with screenshots, architecture decisions and a "How I built it with agents" section.
- Technical blog post.

## 8. Out of scope (v1)

User accounts, notifications, mobile apps, provinces other than Málaga and price forecasting.

## 9. Open questions

- Domain name.

The fixed grocery basket was decided by the tech lead on 2026-12-14: see [Fixed basket](sources/groceries.md#fixed-basket-26-items) in `docs/sources/groceries.md`.
