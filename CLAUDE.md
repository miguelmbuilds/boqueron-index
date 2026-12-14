# The Boquerón Index — Project rules

Read `docs/spec.md` before starting any task. It is the source of truth: if something is not covered there, stop and ask instead of inventing it.

## Contracts

These files are the boundaries between parallel tasks. They cannot change without the tech lead's approval:

- `src/boqueron/core/models.py` (collector contract)
- `db/migrations/` (published migrations are never edited; changes go in a new migration)
- `docs/api/openapi.yaml` (contract between the API and the website)

## Testing

- **No network in tests.** Parsers are tested with recorded responses in `src/boqueron/collectors/<source_id>/fixtures/`.
- CI runs `ruff check`, `ruff format --check` and `pytest` on every push and PR.

## Data sources

- **Respect data sources.** Check their terms of use and robots.txt, identify the client with an honest User-Agent, rate-limit requests and always prefer official APIs or open data.

## Commands

```bash
uv sync                                            # install dependencies
uv run python -m pytest                            # tests
uv run ruff check . && uv run ruff format .        # lint and format
docker compose -f infra/docker-compose.yml up -d   # local database (PostGIS)
```

## Layout

```
src/boqueron/core/          Shared contract (Observation, RawSnapshot, Collector)
src/boqueron/collectors/    One subpackage per source: <source_id>/{collector.py, fixtures/}
src/boqueron/pipeline/      Scheduling, retries and loading into the database
src/boqueron/api/           FastAPI, implements docs/api/openapi.yaml
web/                        Next.js
db/migrations/              Numbered SQL, applied in order
docs/                       Spec, API contract, source reports and ADRs
```

## Conventions

- Python 3.14, type hints on all public code.
- Prices are always `Decimal`; datetimes are always timezone-aware UTC.
- Relevant architecture decisions are recorded as ADRs in `docs/adr/NNN-title.md`.
