# 002. `fetch()` returns one raw snapshot per response

- Status: accepted
- Date: 2026-12-15

## Context

The collector contract (spec §4) declared `fetch(self) -> RawSnapshot`: one call, one original
response. Several sources need more than one request to get all their data:

- **Groceries**: about 22 category pages per supermarket chain.
- **Electricity**: the PVPC backfill needs about 67 monthly requests.

Single-request sources (fuel, the OpenRTA registry) are not affected. Every original response
is stored before parsing so it can be reprocessed if a parser changes (spec §3), and
`RawSnapshot` carries the `url` and `fetched_at` of that response. No collector exists yet, so
the contract can change now at no cost.

## Decision

1. **Both protocols change.** In `Collector` and `RegisteredFlatCountCollector`
   (`src/boqueron/core/models.py`), `fetch(self) -> RawSnapshot` becomes
   `fetch(self) -> list[RawSnapshot]`. This amends point 3 of ADR 001, which described the
   registry protocol with the old `fetch() -> RawSnapshot`.
2. **One snapshot per HTTP response.** `fetch` makes as many requests as the source needs and
   returns one `RawSnapshot` per response, each with its own URL and fetch time. A
   single-request source returns a one-element list. `fetch` is still the only part of a
   collector that touches the network.
3. **`parse` is unchanged.** `parse(raw: RawSnapshot)` parses one snapshot and stays pure.
4. **Pipeline order.** The pipeline stores every snapshot, then calls `parse` on each one.

## Alternatives considered

- **Keep `fetch() -> RawSnapshot` and pack every page into one archive (for example a zip).**
  Rejected: the raw store would hold opaque bundles, each page would lose its own URL and
  fetch time, and a single page could not be stored or reprocessed on its own.

## Consequences

- **The signature is not checked at runtime.** `@runtime_checkable` only checks that `fetch`
  and `parse` exist (ADR 001), so a collector that still returns a single `RawSnapshot` passes
  `isinstance()`. The new signature is enforced by type checking and review; the tests pin the
  declared annotations in `core/models.py`.
- **Any stored page can be reprocessed alone**, because `parse` takes one snapshot.
- **Open point for the pipeline task.** `runs.raw_path` (migration 001) holds one path per run,
  but a run now produces several snapshots. The pipeline task decides how to record them (for
  example `raw_path` as a per-run prefix, or a new table in a new migration).
- **Open point for each multi-request collector.** What happens when one request fails
  half-way (fail the whole run, or return the pages fetched so far) is decided in the pipeline
  and collector tasks. Rate limiting between requests belongs inside `fetch`.
- `fetch` keeps every response in memory until it returns. This is fine at the expected sizes
  (tens of pages per run).
