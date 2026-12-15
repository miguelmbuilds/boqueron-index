# Wave 1 · Next.js website on mock data

## Goal

Build the public website in `web/` with Next.js and TypeScript: the pages of spec §6 (home,
fuel, electricity, housing with the registered-flats neighborhood map, groceries), built
**only** against mock data generated from `docs/api/openapi.yaml`. No real API calls; wiring to
the real API is wave 2.

## Read first

- [README.md](README.md) (shared rules and "Known gaps, wave 2": they apply to this task).
- `CLAUDE.md`; `docs/spec.md` §1, §6 and §7.
- `docs/api/openapi.yaml` (all of it: the only data source of this task).
- `docs/adr/001-registered-flat-counts-contract.md` (why registered flats are per neighborhood
  only).
- "Terms" → "Required attribution" in `docs/sources/fuel.md`, `electricity.md`, `housing.md`
  (sections A, B and C) and `groceries.md`; plus the display notes listed in R5.
- `.github/workflows/ci.yml` (the existing `backend` job).

## Branch and worktree

Branch `feat/web`, in its own worktree created by the tech lead. Work only there.

## Allowed directories

- `web/` (today it only holds `.gitkeep`)
- `.github/workflows/ci.yml`: **add the `web` job only**; the `backend` job must not change.

Everything else is off limits without asking. Reading other files (e.g. fixtures) is fine.

## Contract

`docs/api/openapi.yaml`: every request the site would make is one of its paths
(`openapi.yaml:14-163`) and every response has its schemas (`:165-241`). `Price` values are
decimal strings (`:167-170`); electricity `starts_at` keeps the Madrid offset and a day has 23,
24 or 25 hours (`:58-94`); housing responses are GeoJSON (`:96-143`).

## Requirements

R1. Next.js app in `web/`, TypeScript.

R2. **Types generated from the contract**, never written by hand, with a script in
`web/package.json` that regenerates them from `../docs/api/openapi.yaml`; CI should fail if the
committed types are out of date.

R3. **Mock data generated from the contract** (schema-valid responses for every path, with
realistic Málaga values). All data access goes through one module, so wave 2 swaps mocks for
the real API in one place. No real network calls to the API or to any data source.

R4. **Pages (spec §6, by priority)**, built from the contract **as it is**; the features in
the README's "Known gaps, wave 2" (electricity monthly trend, housing changes between
snapshots, shrinkflation, the cheapest hour on the home page) are deferred to wave 2 and are
not built, mocked or invented:
1. Home: daily summary from `/v1/summary`.
2. Fuel: map of stations with prices, fuel-type filter, the cheapest one near me, and price
   history per station.
3. Electricity: today's and tomorrow's price curve with the cheap hours highlighted (the
   `cheap` flag); 23- and 25-hour days render correctly.
4. Housing: neighborhood map of tourist flats (count and median price), **plus the
   registered-flats neighborhood map** from
   `/v1/housing/registered-flats` (neighborhoods only, no district totals; `0` is shown as zero,
   not as "no data").
5. Groceries: evolution of the fixed basket and comparison between chains (the basket is
   built from unit prices, EUR/kg, EUR/l or EUR/dozen).

R5. **Display notes from the source reports**: attribution with the update date on each page
(wording in each report's "Required attribution"; never imply endorsement); electricity prices
exclude the power term, electricity tax and VAT; the Airbnb price is the "advertised nightly
price in the snapshot"; groceries are "online prices in Spain, chains present in Málaga".

R6. **Map geometry for mocks**: the contract only says `geometry: object`. You may copy the
committed samples `src/boqueron/collectors/housing_registry/fixtures/malaga_neighborhoods_4326_sample.geojson`
and `malaga_districts_4326_sample.geojson` into `web/` with their CC BY 4.0 attribution
("Fuente: Ayuntamiento de Málaga — datosabiertos.malaga.eu, CC BY 4.0").

R7. **Design rules of the tech lead (verbatim)**:

> no generic "AI-made" UI — never colored left-edge accent stripes on cards/rows/toasts, no
> gradient hero blobs, no generic glassmorphism, no emoji-heavy UI, no identical rounded card
> stacks, no childish or casual fonts; distinctive, crafted design.

R8. **Your choices, justified in the PR**: map library, chart library and mock tooling (one
paragraph each: why it, what it costs in bundle size and licence, alternatives rejected).
Node dependencies are free within `web/`; commit the lockfile.

R9. **CI**: add a `web` job to `.github/workflows/ci.yml` that installs from the lockfile and
runs lint, typecheck and build/test, following the style of the existing job (pinned
versions). Do not touch the `backend` job.

## Tests

Inside `web/`: tests for the logic that is not markup (price-string formatting without float
rounding, hour labels on 23- and 25-hour days, picking the cheapest station, mocks validating
against the contract). Lint, typecheck and build run in the `web` CI job. No network.

## Dependencies

Node dependencies are free within `web/`. No Python dependencies.

## Out of scope

Calling the real API or any data source, the backend, changing `openapi.yaml`, the README's
"Known gaps, wave 2", CSV downloads, deployment and domain, user accounts and notifications
(spec §8).

## Stop and ask if

- The contract cannot express something a page needs that is not already listed in "Known
  gaps, wave 2": do not invent fields or endpoints; ask.
- A CI change outside the new `web` job seems necessary.
- You want to use real data files beyond the samples in R6.

## Definition of done

- The `web` job passes (lint, typecheck, build/test); `uv run ruff check .`,
  `uv run ruff format --check .` and `uv run python -m pytest` still pass.
- PR description: what was done; screenshots of every page; the justified choices of R8; what
  is left (wiring to the real API in wave 2). Keep it reviewable: split into commits (setup,
  generated types and mocks, one commit per page).
