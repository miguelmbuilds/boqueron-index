# Wave 1 · Task briefs

Spec §7, "Weeks 1–2 · First parallel wave": six tasks, one agent each, all running in
parallel. Each agent works in its own git worktree and branch, and is told:
"Read `docs/tasks/wave-1/<task>.md` and do it." Every brief is self-contained, but every brief
also applies the [shared rules](#shared-rules) below.

## Before wave 1: contract adjustments

These were decided on 2026-12-15 and are merged **before** wave 1 starts (branch
`feat/contract-adjustments`). Every brief is written against them:

- **ADR 002** (`docs/adr/002-fetch-returns-a-list.md`): `fetch()` in both protocols returns
  `list[RawSnapshot]`, **one snapshot per HTTP response**; `parse(raw)` still parses **one**
  snapshot. A single-request source returns a one-element list.
- **Migration 003** (`db/migrations/003_price_precision.sql`): `observations.price` becomes
  `NUMERIC(14, 6)`, so EUR/kWh prices keep their 5 decimals.

If either file is not on `main` when you start, stop and ask.

## Tasks

| Task | Brief | Branch | Allowed directories |
|---|---|---|---|
| Fuel collector | [fuel.md](fuel.md) | `feat/collector-fuel` | `src/boqueron/collectors/fuel/`, `tests/collectors/fuel/`, `pyproject.toml`, `uv.lock` |
| Electricity (PVPC) collector | [electricity.md](electricity.md) | `feat/collector-electricity` | `src/boqueron/collectors/electricity/`, `tests/collectors/electricity/`, `pyproject.toml`, `uv.lock` |
| Housing collectors (Inside Airbnb + OpenRTA) | [housing.md](housing.md) | `feat/collector-housing` | `src/boqueron/collectors/housing_airbnb/`, `src/boqueron/collectors/housing_registry/`, `tests/collectors/housing_airbnb/`, `tests/collectors/housing_registry/`, `pyproject.toml`, `uv.lock` |
| Groceries collectors (Dia, Aldi, Eroski) | [groceries.md](groceries.md) | `feat/collector-groceries` | `src/boqueron/collectors/groceries/`, `tests/collectors/groceries/`, `pyproject.toml`, `uv.lock` |
| FastAPI API | [api.md](api.md) | `feat/api` | `src/boqueron/api/`, `tests/api/`, `.env.example`, `pyproject.toml`, `uv.lock` |
| Next.js website on mock data | [web.md](web.md) | `feat/web` | `web/`, `.github/workflows/ci.yml` (add the `web` job only) |

The `tests/...` folders do not exist yet; each task creates its own.

Each collector task may also edit its own source report (`docs/sources/fuel.md`,
`electricity.md`, `housing.md` or `groceries.md`), **only to record facts it verified**, never
to change a decision.

## Shared rules

1. **One task = one branch = one worktree = one PR.** Branch names: `feat/collector-fuel`,
   `feat/collector-electricity`, `feat/collector-housing`, `feat/collector-groceries`,
   `feat/api`, `feat/web`.
2. **Stay in the allowed directories.** If the spec or the brief does not cover something, stop
   and ask the tech lead; never invent.
3. **Contracts are protected.** `src/boqueron/core/models.py`, `db/migrations/` and
   `docs/api/openapi.yaml` cannot change in wave 1. If a task needs a change, stop and ask.
4. **Do not edit `src/boqueron/collectors/__init__.py`** (the `REGISTRY`). Registering
   collectors is wave 2 pipeline work, and editing it in parallel would conflict.
5. **Dependencies: only the packages the brief allows.** `pyproject.toml` and `uv.lock` will
   conflict between PRs. When that happens, the conflict is resolved by keeping both dependency
   lists and running `uv lock` again, never by hand-editing `uv.lock`. CI runs
   `uv run --frozen`, so `uv.lock` must be committed and up to date.
6. **No network in tests.** Parsers are tested with recorded fixtures in
   `src/boqueron/collectors/<source_id>/fixtures/` (groceries: see its brief).
7. **Respect data sources** (`CLAUDE.md`, "Data sources"): terms and robots.txt, the honest
   User-Agent `BoqueronIndex/0.1 (+https://github.com/miguelmbuilds/boqueron-index)`, rate
   limits, and no evasion of any protection. Never put an email address in a User-Agent.
8. **Types and values.** Prices are `Decimal`, datetimes are timezone-aware UTC, public code has
   type hints, Python 3.14.
9. **Every PR** includes tests and passes `uv run ruff check .`, `uv run ruff format --check .`
   and `uv run python -m pytest`. Its description says what was done, what was decided and
   why, and what is left. Keep PRs reviewable: about 400 changed lines excluding fixtures; split
   into commits if larger.
10. **Everything written in the repo is in English.**
11. **Collectors never write to the database.** Only the pipeline (wave 2) does.

## Practical notes for every Python task

These follow from the repository as it is today; they are not new decisions.

- **Never push and never open the PR without the tech lead's explicit approval.** Commit on
  your branch and prepare the PR description; the tech lead reviews and merges every PR.
- **Test file names must be unique across `tests/`.** The test folders have no `__init__.py`
  (see `tests/core/`), so pytest fails with "import file mismatch" when two folders contain a
  file with the same name. Prefix every test module with the task name, e.g.
  `tests/collectors/fuel/test_fuel_parse.py`, `tests/api/test_api_fuel.py`. Do not add
  `__init__.py` files under `tests/`.
- **Collector packages need an `__init__.py`.** Today `src/boqueron/collectors/<source_id>/`
  only holds `fixtures/`; create the package files inside your own allowed directory.
- **`fetch()` is the only code that touches the network**, and it is not exercised against the
  real site in tests. If you test it, use `httpx.MockTransport` (no network). Retries, backoff,
  scheduling, the `runs` table and alerts are wave 2 pipeline work: `fetch()` raises a clear
  exception on an HTTP error or a block, and does not loop.
- **`Observation.extra` keys are fixed by each brief.** The API reads them (`items.extra`), so
  emit exactly the keys your brief lists, with the stated types.
- **Source attribution** that the website must show is listed in each source report under
  "Terms" → "Required attribution".
- `uv run` creates `.venv/` in the worktree; it is git-ignored. Do not commit caches or scratch
  files (`git status --short` must show only your intended changes).

## Known gaps, wave 2

Spec §6 asks for features that `docs/api/openapi.yaml` cannot express today. They are
**deferred to wave 2 analytics** (spec §7 already places analytics there). In wave 1 the API and
the website implement the contract **as it is** and do not build, mock or invent these:

- **Electricity monthly trend**: `/v1/electricity/prices` returns one day.
- **Housing changes between snapshots**: `/v1/housing/areas` has no date parameter.
- **Shrinkflation**: no schema exposes pack sizes or shelf prices.
- **"Cheapest electricity hour today: 14:00"** in the home summary: `Summary.highlights[].value`
  is a `Price`, not an hour.
- **History of `extra` per observation**: `observations` has no `extra` column (only
  `items.extra`, one per item), so `shelf_price`, `pack_size` and `is_promo` would keep only
  their latest value. Shrinkflation needs that history: the pipeline task decides where it is
  stored. Collectors in wave 1 still emit these keys in `Observation.extra`.
- **Link to the source product next to every grocery price** (tech lead condition in
  `docs/sources/groceries.md`): `/v1/groceries/basket` returns aggregated series only, with no
  product `url`. Collectors in wave 1 still emit `extra.url`.
