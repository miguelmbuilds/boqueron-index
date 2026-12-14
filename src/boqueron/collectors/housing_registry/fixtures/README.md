# Tourism registry fixtures (`housing_registry`)

Real responses recorded on 2026-12-06 (see `docs/sources/housing.md`). Each file was trimmed to keep
the repository small and to remove personal data. Values in the records and features that were
kept are unchanged.

The two City Council boundary samples (`malaga_*_4326_sample.geojson`) are not registry
responses. They live here because the registry collector uses the neighborhood boundaries to
assign each registered flat to a neighborhood, and the `areas` seed script loads districts and
neighborhoods from the same files.

| File | Origin | Trimming |
|---|---|---|
| `openrta_vut_malaga_2026-12-06_sample.json` | `https://datos.juntadeandalucia.es/api/v0/openrta/all?format=json` (CC BY 4.0, Junta de Andalucía) | 20 of 12,603 Málaga `Vivienda de uso turístico` records (one without coordinates, one by rooms). Only 18 non-personal keys are kept. Dropped: holder, email, phone, mobile, cadastral reference, address and name. Indented for readability. |
| `malaga_districts_4326_sample.geojson` | `https://datosabiertos.malaga.eu/recursos/urbanismoEInfraestructura/planimetria/callejero/da_cartografiaDistritoMunicipal-4326.geojson` (CC BY 4.0, Ayuntamiento de Málaga) | 3 of 11 features (Centro, Este as the only MultiPolygon, and Ciudad Jardín with a padded name). `totalFeatures`, `numberMatched` and `numberReturned` are set to the new count. |
| `malaga_neighborhoods_4326_sample.geojson` | `…/callejero/da_cartografiaBarrio-4326.geojson` (CC BY 4.0, Ayuntamiento de Málaga) | 10 of 419 features (Centro and nearby). Counts are updated as above. |
