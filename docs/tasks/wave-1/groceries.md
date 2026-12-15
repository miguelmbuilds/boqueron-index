# Wave 1 · Groceries collectors (Dia, Aldi, Eroski)

## Goal

Implement one collector **per chain**, `groceries_dia`, `groceries_aldi` and `groceries_eroski`,
for the fixed 26-item basket (store brand of each chain), emitting unit prices. The first step
is a polite verification, at each chain, that every basket item exists, recording real fixtures;
only then write the parsers.

## Read first

- [README.md](README.md) (shared rules and the contract adjustments: they apply to this task,
  rule 7 above all).
- `CLAUDE.md` (all of it); `docs/spec.md` §2, §4 and §6 item 5.
- `src/boqueron/core/models.py` (the whole file) and `docs/adr/002-fetch-returns-a-list.md`.
- `docs/sources/groceries.md`: "Summary" (the tech lead decisions and their conditions),
  "Verdict in one table" (Dia, Aldi and Eroski rows), "Recommendation" item 1, "Fixed basket
  (26 items)" (all of it), "Access", "Terms", "Data" (including the decision of 2026-12-15),
  "Verification" and "Open questions". The Mercadona, Lidl and INE parts are history or out of
  scope.
- `src/boqueron/collectors/groceries/fixtures/dia_20261206.html`, `aldi_20261206.html`,
  `eroski_20261206.html`.

## Branch and worktree

Branch `feat/collector-groceries`, in its own worktree created by the tech lead. Work only
there.

## Allowed directories

- `src/boqueron/collectors/groceries/`
- `tests/collectors/groceries/` (to be created)
- `pyproject.toml`, `uv.lock` (only to add the allowed dependencies)
- `docs/sources/groceries.md`, only to record facts you verified (never to change a decision)

Everything else is off limits without asking, including `src/boqueron/collectors/__init__.py`.

**Known deviation (approved 2026-12-15):** `CLAUDE.md` says fixtures live in
`collectors/<source_id>/fixtures/`, but the three source ids share one task and one directory:
all groceries fixtures stay in `src/boqueron/collectors/groceries/fixtures/`. The package
structure (proposed: one `groceries` package with three collector classes and shared helpers)
is your proposal; list it in the PR.

## Contract

Each collector implements `Collector` (`src/boqueron/core/models.py:104-117`): `fetch()` returns
`list[RawSnapshot]`, **one snapshot per page fetched** (ADR 002); `parse(raw)` parses one page
and returns `list[Observation]` (`models.py:47-69`) for the pinned products on it. Line numbers
are those of `main` before the contract adjustments; re-check them after.

## Requirements

R1. **Chains: Dia, Aldi and Eroski only.** Mercadona is excluded and robots.txt is respected
for every chain (tech lead decision of 2026-12-11). Lidl and INE CPI are not part of this task.
Source ids (decided 2026-12-15): `groceries_dia`, `groceries_aldi`, `groceries_eroski`.

R2. **First step (decided 2026-12-15): verify the basket before writing the collectors.** At
each chain, only on robots.txt-allowed pages (read each chain's robots.txt first) and with a
handful of honest requests (one request per page, a few seconds apart), check that each of the
26 basket items exists as **store brand**, and record real responses as fixtures as you go.
Write down the pinned product (SKU, URL, pack size) per chain and item. **STOP and ask the tech
lead before writing the collectors** if an item is missing at a chain or if a category needs Dia
pages beyond `pag-5` (Dia's robots.txt disallows `*/pag-*` beyond page 5).

R3. **On any 403, challenge or captcha: stop that chain** (no more requests to it) and report.
Never evade: no header or fingerprint spoofing, no rotating IPs or proxies, no captcha solving,
no headless-browser tricks, no cookie or postcode tricks. Do not set a postcode (open question
6 of the report; ask if you think one is needed).

R4. **Basket**: exactly the 26 `item_id`s of "Fixed basket (26 items)" → "Items", with their
comparison units. Store brand only; a chain without a store-brand version skips that item.
Tuna is always light tuna in brine (`tuna_natural`), never in oil. Minced beef
(`beef_minced`) is 100% beef only; a chain whose store brand only sells a pork and beef mix is
skipped for this item. Tuna and chickpeas use the **drained** weight. Proposals 1–7 under
"Proposals for tech lead review" are applied as written; list the ones you relied on in the PR.

R5. **Mapping** (decided 2026-12-15, "Data" in the report): `item_id` =
`<chain>:<basket item_id>` (e.g. `dia:milk_semi`), `category` = the basket item id, `unit` =
the comparison unit (`EUR/kg`, `EUR/l`, `EUR/dozen`), **`price` = the unit price in that
comparison unit**, and `observed_at` = the snapshot's `fetched_at`.

R6. `extra` has **exactly these keys**:

| Key | Type | Meaning |
|---|---|---|
| `chain` | str | `"dia"`, `"aldi"` or `"eroski"` (the API groups the basket by it) |
| `sku` | str | the chain's product id |
| `shelf_price` | str | what you pay at the till, a `Decimal` as string (e.g. `"0.83"`) |
| `pack_size` | str or null | declared quantity in the comparison unit's base (kg, l or dozen), a `Decimal` as string; drained weight for tuna and chickpeas; for variable-weight items the approximate weight shown, or null |
| `is_promo` | bool | promotional price |
| `url` | str | the product page (the site links to it next to every price) |
| `variable_weight` | bool | `true` for loose produce and meat trays with an approximate weight, `false` for a fixed declared size |

Shrinkflation (wave 2) = same `shelf_price`, smaller `pack_size`, only for items whose
"Shrinkflation" column is "yes" and `variable_weight` is `false`. That column must exist as
data next to the collectors (Proposal 2), e.g. a constant per `item_id`.

R7. **Per chain** (report "Data" and "Recommendation"):
- **Dia**: category pages `/<section>/<category>/c/L<id>`; **prefer the embedded product JSON**
  (`object_id`, `display_name`, `prices.price` → `shelf_price`, `prices.price_per_unit` +
  `prices.measure_unit` → `price` when the measure matches the comparison unit,
  `prices.is_promo_price`); pin one `object_id` per item; pack size is parsed from
  `display_name`. One page may hold several basket items.
- **Aldi**: pinned product pages `/producto/<slug>-<id>.html`; **prefer the embedded JSON**
  (JSON-LD `Product`: `sku`, `name`, `brand.name`, `offers.price` → `shelf_price`; embedded
  `salesUnit` → `pack_size`); compute `price` = `shelf_price / pack_size`.
- **Eroski**: category pages `/es/supermercado/<id>-<slug>/...` with no embedded JSON: **parse
  the HTML** product tiles ("Ahora 1,45 €" → `shelf_price`, "1 LITRO A 0,97 €" → `price`),
  decimal comma.
- Computed unit prices: state the rounding you use in the PR (the database keeps 6 decimals).

R8. **Load**: one run a day per chain, with jitter (the start offset belongs to the wave 2
scheduler). Inside `fetch()`, request the chain's pages in a shuffled order, a few seconds
apart, with the honest User-Agent; raise on a 5xx/timeout (retries are wave 2) and stop the
chain at once on a block (R3), raising a clear exception.

R9. `parse()` emits the current prices only. De-duplication of unchanged prices across runs
needs state, so it is pipeline work (wave 2).

R10. **Fixtures**: commit only the pages the tests need. A page larger than 1 MB (Eroski pages
are ~1.3 MB) may be stored gzip-compressed (`.html.gz`); the tests decompress it before building
the `RawSnapshot` (decided 2026-12-15).

## Tests

In `tests/collectors/groceries/` (unique file names, e.g. `test_groceries_dia.py`), no network,
only recorded fixtures: for each chain, at least one fixed-size item (e.g. semi-skimmed milk
from the existing fixtures), one loose-produce item and one meat tray when recorded, checked
field by field (`price` as unit price, `unit`, every `extra` key of R6); drained weight for tuna
or chickpeas; `observed_at == raw.fetched_at`; a skipped item emits nothing; a captcha or 403
page makes the chain stop (in-test input or `httpx.MockTransport`); a gzipped fixture loads.

## Dependencies

May add: `httpx` and **one** HTML parser, `beautifulsoup4` (runtime). Nothing else.

## Out of scope

Mercadona, Lidl offers, INE CPI, Carrefour and the other excluded chains, postcodes,
shrinkflation detection itself (wave 2 analytics), de-duplication, registering the collectors,
scheduling, the database.

## Stop and ask if

- R2: an item is missing at a chain, or a Dia category needs pages beyond `pag-5`.
- Any 403, challenge or captcha (R3).
- A chain shows no unit price and no usable pack size for an item, so `price` cannot be
  computed in the comparison unit.

## Definition of done

- `uv run ruff check .`, `uv run ruff format --check .` and `uv run python -m pytest` pass;
  `uv.lock` is committed and up to date.
- PR description: the verification table (chain × item → pinned product or "skipped, why"),
  requests made and their dates; the package structure; what was decided and why; what is left.
