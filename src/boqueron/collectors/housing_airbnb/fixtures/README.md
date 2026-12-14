# Inside Airbnb fixtures (`housing_airbnb`)

Real responses recorded on 2026-12-06 (see `docs/sources/housing.md`). Each file was trimmed to keep
the repository small and to remove personal data. Values in the rows and features that were kept
are unchanged.

| File | Origin | Trimming |
|---|---|---|
| `insideairbnb_listings_2026-09-28_sample.csv` | `https://data.insideairbnb.com/spain/andaluc%C3%ADa/malaga/2026-09-28/data/listings.csv.gz` (CC BY 4.0, Inside Airbnb) | 50 of 9,505 rows (fixed random seed, 3 per district plus edge cases: no price, outliers, every room type, empty and "Exempt" licenses). Only 19 of 90 columns are kept. Dropped: host names, ids and URLs, picture URLs, free-text name, description and reviews. Uncompressed. |
| `insideairbnb_neighbourhoods_2026-09-28.csv` | `…/2026-09-28/visualisations/neighbourhoods.csv` | None (complete file). |
| `insideairbnb_neighbourhoods_2026-09-28_sample.geojson` | `…/2026-09-28/visualisations/neighbourhoods.geojson` | 2 of 11 features (Centro, Churriana). |
