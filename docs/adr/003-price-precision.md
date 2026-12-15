# 003. Prices are stored with 6 decimals

- Status: accepted
- Date: 2026-12-15

## Context

`observations.price` was `NUMERIC(12, 4)` (migration 001): up to 8 integer digits and 4
decimals. The electricity PVPC price comes in EUR/kWh with 5 decimals, so a price of
`0.23562` would be stored as `0.2356`. `Observation.price` is a `Decimal` (spec §4) precisely
to avoid rounding, and the database must not undo that.

## Decision

Migration `db/migrations/003_price_precision.sql` changes `observations.price` to
`NUMERIC(14, 6)`: the same 8 integer digits and 6 decimals. The `CHECK (price >= 0)`
constraint is unchanged. Migrations 001 and 002 are not edited.

## Alternatives considered

- **`NUMERIC(12, 5)`, the exact precision PVPC needs today.** Rejected: it leaves no margin for
  another source with one more decimal, and would force another migration.
- **Unconstrained `NUMERIC`.** Rejected: the column would accept any scale, so a parser bug
  that produced a long float-like value would be stored silently.

## Consequences

- PVPC prices are stored exactly. Sources with fewer decimals are unaffected.
- A collector must still not send more than 6 decimals: PostgreSQL would round them on insert.
- The API contract (`docs/api/openapi.yaml`) does not change: its `Price` schema is a decimal
  string with any number of decimals.
