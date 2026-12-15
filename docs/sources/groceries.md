# Source: Groceries (supermarket basket)

> Feasibility report for `source_id: groceries`. Research done on 2026-12-06 with an honest
> User-Agent (`BoqueronIndex/0.1 (+https://github.com/devmcap/boqueron-index)`), a handful
> of requests per site, no logins, no accounts and no attempt to get past any protection.

## Summary

- **source_id**: `groceries` for this research. **Tech lead decision (2026-12-15)**: one
  collector per chain, with source ids `groceries_dia`, `groceries_aldi` and `groceries_eroski`
  (one `RawSnapshot` per page). Their fixtures stay in
  `src/boqueron/collectors/groceries/fixtures/`.
- **Category**: groceries
- **Verdict**: ⚠️ feasible with conditions for **Dia, Aldi and Eroski** (plus Lidl for
  weekly offers only); ❌ **Mercadona** excluded (prices only through its JSON API under `/api`,
  disallowed in robots.txt; tech lead decision of 2026-12-11, see below);
  ✅ INE provincial CPI for Málaga kept as the official complement and fallback.
- **Reason for the verdict** (one sentence): Dia, Aldi and Eroski serve prices, pack sizes and
  (Dia, Eroski) unit prices in public, robots-allowed pages that an honest client can read, and
  the tech lead has decided to accept the terms-of-use risk because the project is a
  non-commercial hobby/portfolio site; Mercadona only exposes prices through `/api`, which its
  robots.txt disallows, so it is not collected.

### Tech lead decision (2026-12-11): Mercadona excluded, robots.txt respected

The tech lead **reversed** the 2026-12-06 decision to collect Mercadona by ignoring its
robots.txt. Groceries collects **Dia, Aldi and Eroski** only (plus the optional Lidl offers
feed), and robots.txt is respected for every chain. Reason: Mercadona was the only source that
skipped an explicit restriction set by the site (`Disallow: /api`, the only path that serves its
prices), and the project is a public portfolio site. The Mercadona research below is kept as
history and is not used; adding Mercadona later would need its written permission.

### Tech lead decision (2026-12-06)

The project is **non-commercial** (a hobby and portfolio site, no ads, no revenue). On that
basis the tech lead asked to collect Mercadona, Eroski, Aldi, Lidl and Dia. This changes the
terms analysis only partly:

- **Lidl** (prohibits reproduction "con fines comerciales") – non-commercial use is outside the
  prohibition as written.
- **Aldi** (use "siempre con fines privados", no commercial use) and **Dia** (no copying "con
  fines públicos o comerciales", per snippet) – the non-commercial part is met; a *public*
  website still sits uneasily with "privados"/"públicos". Risk accepted by the tech lead.
- **Eroski** forbids "crear nuevos productos o servicios derivados de la información obtenida"
  regardless of commercial purpose. Risk accepted by the tech lead; it is the clearest conflict.
- **Mercadona** – prices are only served by `tienda.mercadona.es/api/...`, which robots.txt
  disallows (`Disallow: /api`), and its legal pages could not be read (403). The tech lead
  decided to **ignore robots.txt for Mercadona and accept the robots.txt/terms risk**. See
  [Mercadona access](#mercadona-access). **Reversed on 2026-12-11**: Mercadona is not
  collected (see the decision above).

Conditions that apply to every included chain (tech lead decisions of 2026-12-06):

- **Frequency: one run a day per chain.** Tech lead decision of 2026-12-11, replacing the
  earlier decision of one run every ~15 minutes: prices change at most once a day, so more
  frequent runs only add load and legal risk. Each run fetches the chain's basket pages once:

  | Chain | Pages per run | Requests per day | Approx. transfer per day |
  |---|---|---|---|
  | Dia | ~22 category pages | ~22 | ~3.8 MB (171 KB/page) |
  | Aldi | up to 26 product pages | up to 26 | up to ~4.8 MB (184 KB/page) |
  | Eroski | ~22 category pages | ~22 | ~29 MB (1.3 MB/page) |

  These are **estimates**, updated on 2026-12-14 for the 26-item
  [basket](#fixed-basket-26-items): fresh produce, meat, beer and cola add category pages.
  They assume about 22 distinct category pages at Dia and Eroski (a few items share one page,
  e.g. the two oils, the two fruits, tomato and onion), one product page per item at Aldi
  (fewer if Aldi has no store-brand version of an item) and the fixture sizes. The fresh, meat
  and drinks categories were not fetched, so neither the page counts nor the page sizes are
  verified.
- **Jitter**: start each run at a random offset (e.g. 0–5 minutes) instead of on an exact
  clock mark, and space the requests within a run (a few seconds apart, in a
  shuffled order), so the load does not arrive as a synchronised burst.
- **Backoff and alerting on errors**: on timeouts or 5xx responses, retry with exponential
  backoff a small number of times; if a run still fails, record it in `runs` and raise an alert.
- **On any 403, challenge or captcha** the collector stops that run, backs off (skips the
  chain for an increasing period), records the failure in `runs` and alerts. It does **not**
  try to get past the protection: no header or fingerprint spoofing, no rotating IPs or
  proxies, no captcha solving, no headless-browser tricks, no cookie or postcode tricks.
  Evasion is out of scope for this project's agents; a blocked chain falls back to INE CPI
  until a human decides what to do.
- **Honest User-Agent** (`BoqueronIndex/0.1 (+https://github.com/miguelmbuilds/boqueron-index)`).
- **Respect robots.txt**: only fetch paths the chain's robots.txt allows (tech lead decision
  of 2026-12-11).
- **Link to the source**: the site shows the chain name and a link to the source product
  page next to every price (confirmed by the tech lead), so every `Observation.extra` must
  carry the product `url`.
- **De-duplication**: prices typically change at most once a day and often only weekly
  (promotions start and end on day boundaries), so many daily observations repeat the
  previous one. Store a new observation only when the price (or pack size, unit price or promo flag)
  changes, and keep the last-seen time in the run log; or leave the decision to the pipeline,
  which must then de-duplicate before loading. Either way the series should not hold a run
  of identical rows for a product whose price has not changed. For variable-weight items
  (`extra.variable_weight` true, see [Data](#data)) only the unit price and the promo flag
  count: a different approximate tray weight is not a pack size change.
- Remove a chain on request.

### Verdict in one table

| Chain | Online prices for Málaga | How prices are served | robots.txt (relevant paths) | Terms on reuse / automation | Anti-bot observed | Unit price + pack size | Risk | Include? |
|---|---|---|---|---|---|---|---|---|
| **Mercadona** | **No for Málaga**: the online shop rejects 29001, 29004 and 29010 ("This zip code is outside of our working area"); Granada 18001 → warehouse `3968`, Sevilla 41001 → `svq1` | Unofficial public JSON API behind a JS single-page app: `/api/categories/`, `/api/categories/<id>/`, `/api/products/<id>/`, warehouse chosen with `?wh=<warehouse>` (see [Mercadona access](#mercadona-access)). Product pages return a 2 KB shell with no price | `Disallow: /api`, `Disallow: /` (only `/`, `/product`, `/sitemap.xml` allowed) | Not readable: `info.mercadona.es` legal pages return 403 to automated clients | Akamai Bot Manager cookies (`_abck`, `bm_sz`) set, but the API answered 200 to an honest UA with no cookies | **Yes**: `unit_price`, `reference_price` + `reference_format` (EUR/L, EUR/kg, EUR/dozen), `unit_size` + `size_format`, pack info, EAN in product detail | High | ❌ **excluded**: prices only via `/api`, disallowed by robots.txt (tech lead decision of 2026-12-11) |
| **Carrefour** | Yes, depends on postcode/store (`/supermercado/CambioCentro`) | HTML + internal JSON (`/cloud-api/...`) | Catalogue pages allowed; `/supermercado/ajax/*`, `/buscador/`, `/browse/*`, sort/filter params disallowed | Not readable: `/aviso-legal/mas-info` returns 403 | **Cloudflare challenge: 403 on `/supermercado` for an honest UA** | Yes (`€/kg`, `€/l`) | High | ❌ blocked (not requested) |
| **Dia** | Yes; assortment adapts to postcode ("¿Sabes que podemos adaptar nuestro surtido a tu código postal?"), default prices shown without one | Server-side rendered category pages (`/<section>/<category>/c/L<id>`) with embedded JSON per product: `object_id`, `display_name`, `prices.price`, `prices.price_per_unit`, `prices.measure_unit`, `prices.is_promo_price`, `prices.strikethrough_price` | Category and product (`/p/<id>`) pages allowed; `/products/`, `*/search?*`, `*?filters=*`, `*?sort=*`, `*/pag-*` (beyond page 5) and `/l/aviso-legal` disallowed | Per search-engine snippet of `dia.es/l/aviso-legal`: "queda prohibido modificar, copiar, reproducir…" content for public or commercial purposes without written authorisation | Akamai Bot Manager cookies, but pages served (200) | **Yes** (e.g. "Leche semidesnatada Dia Láctea 1 L", `price` 0.83, `price_per_unit` 0.83, `LITRO`) | Medium | ⚠️ **include** – best source |
| **Lidl** | Only for products in the current weekly leaflet (national prices); ~944 food product pages in the sitemap, most without a current price | Nuxt SSR payload (serialized, not plain JSON) with `price`, `packaging` ("1l / l"), `startDate`/`endDate` of the offer; JSON-LD `Offer` has no price | Product pages `/p/<slug>/p<id>` allowed | Clause 3: "Quedan expresamente prohibidas la reproducción, la distribución y la comunicación pública de la totalidad o parte de los contenidos de esta página web, con fines comerciales sin la autorización de LIDL" | Myra Cloud (served 200) | Partly (`packaging` text) | Medium | ⚠️ **offers only**: cannot price a fixed basket |
| **Aldi** | National "Península" prices, no postcode, no online shop | Product pages `/producto/<slug>-<id>.html` with schema.org JSON-LD `Product` → `offers.price`, plus embedded JSON with `salesUnit` ("1 l unidad") and `currentPrice.priceValue` with `validFrom`/`validUntil` | Product pages allowed; product sitemap lists 3,070 products | Clause 3.4: "El uso de esta página web será siempre con fines privados … no podrá, de ningún modo explotarse, reproducirse, distribuirse, modificarse o usarse con fines comerciales"; clause 5.2: contents "no podrán ser descargados, copiados, reproducidos, distribuidos … sin el previo consentimiento por escrito de ALDI" | None observed (200) | Pack size yes (`salesUnit`); unit price must be computed | Medium | ⚠️ **include** – one request per product |
| **Eroski** | Online shop prices for a default store; Eroski has very few stores in Málaga, so prices are not local | Server-rendered HTML category pages (`/es/supermercado/<id>-<slug>/...`), price as text ("Ahora 1,45 €") and unit price as text ("1 LITRO A 0,97 €"); no embedded JSON | Category pages allowed and listed in the sitemap; `*/?zipCode`, `*/search/results/?q=`, `/*?filter=` disallowed | Clause 6: "no puede copiar, modificar, distribuir, transmitir, reproducir, publicar, ceder, vender … crear nuevos productos o servicios derivados de la información obtenida"; "Únicamente queda autorizada la visualización y carga para el uso personal y no comercial del usuario" | reCAPTCHA Enterprise WAF script in the page (`captchaWaf`, `waf=session`), not triggered; pages are heavy (1.3 MB) | **Yes** (text) | High | ⚠️ **include with caution** – terms conflict, fragile HTML |
| **Alcampo** | Unclear: "elegir tu tienda" requires a delivery location; full catalogue partly behind login | Ocado-style SPA with JSON state; prices empty in the server-rendered page | Catalogue allowed; `/basket`, `/delivery`, `/checkout`, `sortBy` disallowed | Clause 4.1: use only "para su exclusivo uso personal y sin ningún fin comercial, no pudiendo, en consecuencia, distribuir, modificar, transmitir, reenviar o usar en forma alguna dichos contenidos"; clause 6.5: "no puede copiar, … publicar, ceder, vender … crear nuevos productos o servicios derivados de la información obtenida" | CloudFront; captcha strings in page | Yes (unitPrice field) | High | ❌ not requested |
| **Covirán** | No: catalogue ("1279 productos encontrados") without prices; no online shop found | HTML | `/api/` disallowed | Section 6: reproduction and distribution "expresamente prohibidas" without Covirán's authorisation | None observed | No prices | n/a | ❌ no data |
| **Supersol** | Could not verify | n/a | `www.supersol.es` failed: TLS certificate is for another host (`av2391873.avantys.com`) | n/a | n/a | n/a | n/a | ❌ no usable site |
| **El Corte Inglés Supermercado** | Probably (store/postcode based) | Unknown | **Even `robots.txt` returns 403** | Not readable (403) | **Akamai: 403 "Access Denied" for every request** | Unknown | High | ❌ blocked |

Terms quotes for Lidl, Aldi, Eroski, Alcampo and Covirán come from the pages listed in
[Terms](#terms); Mercadona, Carrefour and El Corte Inglés legal pages could not be read by an
automated client and must be read by a human (see [Open questions](#open-questions)).

## Recommendation

1. **Collect Dia, Aldi and Eroski once a day (with jitter)** for the 26-item
   [basket](#fixed-basket-26-items) below, under the conditions in the tech lead decision
   (backoff, `runs` record and alert on errors or blocks; no evasion; `extra.url` on every
   observation; de-duplicate unchanged prices). Suggested approach per chain for the next wave
   (page counts are estimates, see the conditions above):
   - **Dia**: fetch ~22 category pages (fruit, vegetables, meat, milk, eggs, oils, rice, pasta,
     drinks, …) per run (~22 requests a day) and read the embedded product JSON; pin one
     `object_id` per basket item. Best data quality (price, unit price, unit, promo flag).
   - **Aldi**: fetch up to 26 pinned product pages per run (up to 26 requests a day) and read
     the JSON-LD `offers.price` plus `salesUnit`; compute EUR/kg or EUR/l from `salesUnit`. Aldi
     publishes `validFrom`/`validUntil`, so most runs will see an unchanged price.
   - **Eroski**: fetch ~22 category pages per run (~22 requests, ~29 MB a day because pages
     are 1.3 MB) and parse the product tiles (name, "Ahora X €", "1 LITRO A Y €"). Most fragile
     parser and the heaviest load; it is the first candidate for a lower frequency if the
     volume becomes a problem. Back off and alert on the first captcha.
   - Dia's robots.txt disallows pagination beyond `pag-5`; the category pages of the original
     packaged staples should not need more. The fresh produce, meat and drinks categories added
     on 2026-12-14 were not checked.
2. **Lidl**: optional "offers of the week" feed, not part of the basket, because prices exist only
   for leaflet items with a start/end date.
3. **Mercadona: not included** (tech lead decision of 2026-12-11). Its prices are only reachable
   through `/api`, disallowed in robots.txt, and going through `/api` anyway would break the
   "Respect data sources" rule in `CLAUDE.md`. The gap is accepted; only Mercadona's written
   permission would allow adding it.
4. **Keep INE provincial CPI for Málaga** as the official, monthly "how much has food gone up in
   Málaga" line and as the fallback if a chain blocks us or asks us to stop.
5. **Caveat on "Málaga"**: none of the included chains was asked for a Málaga postcode. Aldi and
   Lidl publish national (peninsula) prices; Dia shows default prices without a postcode; Eroski
   shows its default online store. The site should say "online prices in Spain, chains present
   in Málaga" rather than "prices in Málaga shops".

### Complement and fallback: INE CPI, Málaga province

- **Endpoint**: `https://servicios.ine.es/wstempus/js/ES/DATOS_SERIE/{COD}?nult=13&tip=AM`
- **Type**: official API (open data), no key, JSON.
- **Since January 2026 the CPI uses ECOICOP v2 (base 2025 = 100)**. The old tables (e.g. 50918,
  ECOICOP v1, base 2021) stop at December 2025. Use the new tables:
  - Table **76141** – provincial indices, general and ECOICOP v2 groups.
  - Table **76142** – provincial indices of ECOICOP v2 **subgroups** (finest level per province).
- **Series for Málaga (province code 29)**:

  | COD | Name | Use |
  |---|---|---|
  | `IPC313868` | Málaga. Alimentos. Índice (subgroup 01.1) | Main "basket" line |
  | `IPC313867` | Málaga. Alimentos. Variación anual | Headline yearly change |
  | `IPC307316` | Málaga. Alimentos y bebidas no alcohólicas. Índice (group 01) | Secondary line |
  | `IPC307315` | Málaga. Alimentos y bebidas no alcohólicas. Variación anual | |
  | `IPC313872` | Málaga. Bebidas no alcohólicas. Índice (subgroup 01.2) | |
  | `IPC307312` | Málaga. Índice general. Índice | Comparison with overall inflation |

- **Granularity limit**: per province INE publishes groups and subgroups only; product-level
  indices (bread, milk, eggs, oil…) exist only nationally. So the fallback cannot show
  individual products for Málaga.
- **Frequency**: monthly, published mid-month for the previous month (latest value on
  2026-12-06: October 2026, `IPC313868` = 103.527). A daily collector would just re-read the
  same value; schedule it daily or weekly and de-duplicate by period.
- **Example response** (trimmed from the fixture):

  ```json
  {"COD":"IPC313868", "Nombre":"Málaga. Alimentos. Índice. ", "T3_Unidad":"Índice",
   "MetaData":[{"Id":30,"T3_Variable":"Provincias","Nombre":"Málaga","Codigo":"29"},
               {"Id":304105,"T3_Variable":"Subgrupos ECOICOP","Nombre":"Alimentos","Codigo":"01.1"},
               {"Id":83,"T3_Variable":"Índices y Tasas","Nombre":"Índice","Codigo":"0"}],
   "Data":[{"Fecha":"2026-10-01T00:00:00.000+02:00","T3_TipoDato":"Definitivo",
            "T3_Periodo":"M10","Anyo":2026,"Valor":103.527}]}
  ```

- **Mapping to `Observation`**:
  - `item_id`: the series code, e.g. `ine:IPC313868`.
  - `item_name`: `Nombre`, trimmed.
  - `category`: `cpi_food` (subgroup 01.1), `cpi_food_beverages` (group 01), `cpi_general`.
  - `price`: `Decimal(str(Valor))`. **This is an index, not euros**; `unit`: `index_2025=100`
    for indices and `percent` for rates. The spec lists units such as `EUR/kg`; whether an index
    is acceptable in `Observation.price`/`unit` is a contract question for the tech lead.
  - `observed_at`: first day of the period in Madrid time converted to UTC (`Fecha` carries the
    offset, e.g. `+02:00`), i.e. a month-start timestamp, not the publication time.
  - `location`: `None` (province-level); `extra`: `{"province_code": "29", "ecoicop": "01.1",
    "data_type": "Definitivo" | "Provisional", "period": "M10", "year": 2026}`.
- **Known issues**: the latest month may be `Provisional` and later revised; base and
  classification changed in 2026 (series codes changed), so a future base change will again
  break codes; `T3_Escala` is a blank string; the API can be slow (table 76142 is ~4 MB, so
  always request single series, never whole tables).

## Fixed basket (26 items)

Approved by the tech lead on 2026-12-14; it replaces the earlier basket proposal of
2026-12-06. Each item is defined by a **generic description + target pack size**; per chain
we pin one SKU, the chain's store brand, and always compare by **price per unit** (EUR/kg,
EUR/l, EUR/dozen). Pack size is stored so shrinkflation is visible (same shelf price, smaller
`pack_size`) for the items where detection applies (see [Data](#data)).

### Tech lead decision (2026-12-14): basket criteria

- **Store brand only.** Each item is the chain's own store-brand version. If a chain has no
  store-brand version of an item, that item is not collected for that chain.
- **Loose fresh produce is included**: produce sold loose (by weight) is compared in EUR/kg.
- **Fresh meat trays are included**, compared in EUR/kg.
- **Shrinkflation only on fixed declared sizes.** Items sold by variable weight are compared
  by unit price but are **excluded from shrinkflation detection**; only items with a fixed
  declared size are used for it (column "Shrinkflation" below).
- **Cola, beer, sugar and flour** are included by tech lead choice, even though sugar and
  flour weigh little in the consumption data.

### How it was chosen

A research pass ranked the foods Spanish households buy most, by volume and by spend, using:

- MAPA, *Informe del Consumo Alimentario en España 2025*:
  <https://www.mapa.gob.es/es/dam/jcr:7da7119e-864a-4ec1-a362-60f0e5bedbf7/Informe%20consumo%20alimentario%202025%20linea.bc1b2c7bf2b472b3d07edb47ee2fea2b.pdf>
- Mercasa, *Alimentación en España 2025*, per-product tables with 2024 data from the MAPA
  household panel (figures marked **[M]** below):
  <https://www.mercasa.es/wp-content/uploads/2025/12/Mercasa_Alimentacion-en-Espana_2025_v2.pdf>
- INE, CPI 2026 weights of the ECOICOP subclasses, table 76159 (figures marked **[INE]**):
  <https://www.ine.es/jaxiT3/Tabla.htm?t=76159>

Per-product figures are for 2024, per person and year; the 2025 totals in the MAPA report
show the same structure. There is no Málaga-level consumption data: the finest level is
Andalucía, which buys more soft drinks and beer than the national average.

### Items

| item_id | Product definition (store brand) | Comparison unit | Shrinkflation | Evidence (per person and year, 2024) |
|---|---|---|---|---|
| `bananas` | Plátano de Canarias or banana, loose | EUR/kg | no | 13.0 kg; first fruit by spend (EUR 22.6) [M] |
| `oranges` | Table oranges, loose or mesh bag | EUR/kg | no | 10.6 kg (16.4 kg with mandarins) [M]; seasonal |
| `tomatoes` | Tomatoes, loose | EUR/kg | no | 11.8 kg; first vegetable [M]; very seasonal |
| `onions` | Onions, loose or mesh bag | EUR/kg | no | 6.0 kg [M] |
| `potatoes` | Washed potatoes, 3–5 kg bag | EUR/kg | no | 17.6 kg [M] |
| `chicken_breast` | Chicken breast fillets, tray | EUR/kg | no | Chicken 12.5 kg, first meat [M] |
| `pork_loin` | Pork loin fillets, tray | EUR/kg | no | Pork 9.3 kg, EUR 70.7 [M] |
| `beef_minced` | Minced 100% beef, fixed-weight tray (~400 g) | EUR/kg | yes | Beef 3.9 kg, EUR 49.0 [M] |
| `ham_cooked` | Sliced cooked ham, 200–250 g | EUR/kg | yes | Processed meat 10.3 kg, EUR 118.1 [M] |
| `tuna_natural` | Light tuna in brine (al natural), pack of 3 cans | EUR/kg (drained weight) | yes | 2.0 kg; 47% of canned fish [M] |
| `milk_semi` | Semi-skimmed UHT milk, 1 l | EUR/l | yes | 28.7 l; first by volume [M] |
| `eggs_l` | Eggs, class L, dozen | EUR/dozen | yes | 142.6 eggs [M] |
| `yogurt_plain` | Natural yogurt, 4 × 125 g | EUR/kg | yes | Yogurt 8.9 kg [M] |
| `cheese_semicured` | Semi-cured cheese, sliced pack | EUR/kg | yes | 2.3 kg; first cheese by spend [M] |
| `rice_round` | Round rice, 1 kg | EUR/kg | yes | 3.8 kg [M] |
| `pasta_macaroni` | Macaroni, 500 g | EUR/kg | yes | Pasta 4.3 kg [M] |
| `chickpeas_cooked` | Cooked chickpeas, jar ~400 g | EUR/kg (drained weight) | yes | 1.4 kg; first legume [M] |
| `bread_sliced` | White sliced bread, 450–500 g | EUR/kg | yes | Industrial bread 5.9 kg [M] |
| `olive_oil_evoo` | Extra virgin olive oil, 1 l | EUR/l | yes | 2.2 l, EUR 19.3 [M] |
| `sunflower_oil` | Sunflower oil, 1 l | EUR/l | yes | 3.5 l [M] |
| `water_still` | Still mineral water, 1.5 l bottle | EUR/l | yes | 63.3 l [M] |
| `cola` | Cola soft drink, 2 l | EUR/l | yes | Soft drinks 34.7 l [M]; Andalucía above average |
| `beer_lager` | Lager beer, 33 cl cans (pack) | EUR/l | yes | 18.8 l [M]; Andalucía above average |
| `coffee_ground` | Ground natural coffee, 250 g | EUR/kg | yes | 0.8 kg [M]; 4.6‰ of the CPI [INE] |
| `sugar_white` | White sugar, 1 kg | EUR/kg | yes | 2.5 kg [M]; tech lead choice |
| `flour_wheat` | Wheat flour, 1 kg | EUR/kg | yes | 0.27‰ of the CPI [INE]; tech lead choice |

Notes:

- **Shrinkflation detection** uses an observation only when its item is marked "yes" above
  and its `extra.variable_weight` is `false` (see [Data](#data)). Items marked "no" are loose
  produce, produce bags and meat trays; they are compared by unit price only.
- **Bananas**: each chain pins either plátano de Canarias or banana; the pinned product's
  name (`item_name`) shows which one, and a comparison between chains must say it.
- **Minced beef**: 100% beef only. A chain whose store brand only sells a pork and beef mix is
  skipped for this item.
- **Drained weight** (tuna, chickpeas): the unit price and `pack_size` use the drained weight,
  not the net weight.
- **Seasonal items** (oranges, tomatoes): their prices move with the season, so the
  comparison between chains is the robust use; changes over time are partly seasonal.
- **Store brands** of the included chains: Dia (e.g. Dia Láctea), Aldi (e.g. Milsani) and
  Eroski (Eroski), as seen in the fixtures.
- **Stable ids**: ids from the 2026-12-06 proposal are kept where the item is the same.
  `bread_loaf` became `bread_sliced` (the loose loaf is left out, so "loaf" would mislead)
  and `cheese_mild` became `cheese_semicured` (now a sliced pack instead of a wedge). Nothing
  has been collected yet, so no series breaks.
- The same basket `item_id`s can label the national INE subclasses (e.g. milk, eggs, olive
  oil) if the project later shows national product-level CPI as context.

### Considered and left out

- **Apple**: the variety differs between chains.
- **Whole milk**: overlaps semi-skimmed milk.
- **Crushed tomato**: only indirect evidence of consumption.
- **Melon and watermelon**: seasonal and sold by piece.
- **Fresh fish**.
- **Bread loaf** (loose *barra*): no declared weight.

### Proposals for tech lead review

Choices made while recording the basket, taking the simplest option; pending tech lead review:

1. **Store brand for unbranded fresh items**: loose produce and meat trays usually carry no
   brand, so the chain's own unbranded product counts as its store-brand version.
2. **Where the shrinkflation flag lives**: the analytics task needs the "Shrinkflation"
   column of the table above as data (e.g. a constant next to the groceries collector), in
   addition to `extra.variable_weight`. Where it lives is left to the collector task.
3. **Mineral water** is pinned as still water in a 1.5 l bottle (single bottle, not a pack),
   keeping the existing `water_still` id.
4. **Tuna**: decided by the tech lead on 2026-12-14: always light tuna in brine (al
   natural), never in oil. A chain without a store-brand tuna in brine skips this item.
5. **Renamed ids** `bread_sliced` and `cheese_semicured` (see the notes above).
6. **De-duplication of variable-weight items**: a change in the approximate tray weight alone
   does not create a new observation (see the conditions above).
7. **Pages per run**: the new estimates above are not verified with real pages.

## Access

- **URL / endpoint**:
  - Mercadona (not used: disallowed by robots.txt, tech lead decision of 2026-12-11):
    `https://tienda.mercadona.es/api/categories/<id>/?lang=es&wh=<warehouse>`
    (see [Mercadona access](#mercadona-access)).
  - Dia: `https://www.dia.es/<section>/<category>/c/L<id>` (e.g. `/huevos-leche-y-mantequilla/leche/c/L2051`).
  - Aldi: `https://www.aldi.es/producto/<slug>-<id>.html` (e.g. `/producto/leche-semidesnatada-80500.html`).
  - Eroski: `https://supermercado.eroski.es/es/supermercado/<id>-<slug>/...` (e.g. `.../2059808-leche-semidesnatada/`).
  - Lidl: `https://www.lidl.es/p/<slug>/p<id>` (offers only).
  - INE: `https://servicios.ine.es/wstempus/js/ES/DATOS_SERIE/{COD}`.
  - Page URLs for each chain are listed in its sitemap (Dia `/sitemap.xml`, Aldi
    `/sitemaps/.aldi-nord-sitemap-products.xml`, Eroski `/sitemap.xml`, Lidl
    `/p/export/ES/es/product_sitemap.xml.gz`).
- **Type**: retailers: public HTML pages (Dia and Aldi embed JSON; Eroski is plain HTML; Lidl a
  Nuxt payload). No official API or open data from any chain. INE: official API (open data).
- **Authentication**: retailers: none needed to browse, but several gate the catalogue behind
  postcode/store selection (Mercadona, Carrefour, Alcampo) and Alcampo partly behind login.
  INE: no key.
- **Format**: Dia embeds JSON in SSR HTML; Mercadona and Alcampo are JS apps fed by JSON
  APIs; INE returns JSON (also CSV/PC-Axis).
- **How to filter to Málaga**: retailers: postcode (e.g. 29001 for the city centre) or chosen
  store; Mercadona maps the postcode to a warehouse (Málaga postcodes are outside its online
  shop; the Granada warehouse `3968` is the nearest one found), Dia adapts assortment by postcode. INE: province code `29` (series codes
  above already fix it).

### Mercadona access

> **Not used.** This research was done after the 2026-12-06 decision to ignore
> `Disallow: /api` for Mercadona. That decision was reversed on 2026-12-11 and Mercadona is not
> collected (see the [tech lead decision](#tech-lead-decision-2026-12-11-mercadona-excluded-robotstxt-respected)).
> It is kept as history only.

On 2026-12-06 the tech lead decided to ignore `Disallow: /api` for Mercadona and accepted the
robots.txt and terms-of-use risk (its legal pages could not be read). Everything below was observed with the
honest User-Agent, no cookies, no login and a few seconds between requests; every request got
200 and no challenge or captcha.

- **Endpoints** (all `GET`, JSON, no authentication):
  - `https://tienda.mercadona.es/api/categories/?lang=es` – tree of 26 top-level categories, each
    with its subcategories (`id`, `name`). Example: 6 "Huevos, leche y mantequilla" → 72 "Leche y
    bebidas vegetales", 77 "Huevos", 75 "Mantequilla y margarina".
  - `https://tienda.mercadona.es/api/categories/<id>/?lang=es&wh=<warehouse>` – one subcategory
    with its sections (`categories[]`) and every product in them (`products[]`). 77 "Huevos" is
    13 KB (12 products); 72 "Leche y bebidas vegetales" is 132 KB.
  - `https://tienda.mercadona.es/api/products/<id>/?lang=es&wh=<warehouse>` – product detail
    (3 KB): the same `price_instructions` plus `ean`, `brand`, `origin`, `details`, `photos`,
    `nutrition_information`.
- **Warehouse**: the query parameter `wh` selects the warehouse. The postcode is mapped with
  `PUT https://tienda.mercadona.es/api/postal-codes/actions/change-pc/` and body
  `{"new_postal_code": "<pc>"}`; the warehouse comes back in the `x-customer-wh` response header.
  Observed: 46001 → `vlc1`, 41001 → `svq1`, 18001 (Granada) → `3968`. **Málaga is not served**:
  29001, 29004 and 29010 return 404 `{"error_msg":"This zip code is outside of our working
  area"}`. Proposal: use `wh=3968` (Granada, the nearest served warehouse found) as the Málaga
  proxy and record it in `extra.warehouse`. The 12 egg products had identical prices with
  `wh=3968`, `wh=svq1` and no `wh`, which suggests Mercadona prices are close to national; this
  is one category only, not verified across the basket.
- **Fields** (`products[]` items; `price_instructions` holds all prices as decimal strings):
  - `id` → `extra.sku`; `display_name` + `packaging` → `item_name` (e.g. "Leche entera
    Hacendado" + "Brik"); `share_url` → `extra.url`.
  - `price_instructions.unit_price` → `price` (shelf price in EUR, e.g. "0.96").
  - `price_instructions.reference_price` + `reference_format` → `extra.unit_price` and `unit`
    (`L` → `EUR/l`, `kg` → `EUR/kg`, `dc`/`dz` → `EUR/dozen`). Use `reference_price`, not
    `bulk_price`: `bulk_price` is rounded and, for eggs, is per egg (24 eggs at 5.25 →
    `bulk_price` 0.22, `reference_price` 2.625 per dozen).
  - `price_instructions.unit_size` + `size_format` (`l`, `kg`, `ud`) → `extra.pack_size`;
    `is_pack`, `pack_size`, `total_units` describe multipacks (e.g. Pack-6 of 1 l: `unit_size`
    6.0, `pack_size` 1.0, `total_units` 6); `approx_size` flags variable weight.
  - `price_instructions.previous_unit_price` / `price_decreased` → `extra.is_promo` and the
    previous price; `tax_percentage` → `extra`.
  - `ean` (product detail only) → `extra.ean`; useful to pin basket SKUs.
- **Collection plan** (dropped on 2026-12-11, never implemented): one request per basket subcategory per day (about 10 requests, since
  several basket items share a subcategory), `wh=3968`, honest User-Agent, no cookies; stop on
  any 403, challenge or captcha.

## Terms

- **License or terms of use**:
  - Lidl – <https://www.lidl.es/c/aviso-legal/s10075786> (version 2022-09-23), clause 3:
    "Quedan expresamente prohibidas la reproducción, la distribución y la comunicación pública de
    la totalidad o parte de los contenidos de esta página web, con fines comerciales sin la
    autorización de LIDL." No clause about robots or automated access.
  - Aldi – <https://www.aldi.es/nota-legal.html>, clause 3.4: "El uso de esta página web será
    siempre con fines privados" and it "no podrá, de ningún modo explotarse, reproducirse,
    distribuirse, modificarse o usarse con fines comerciales"; clause 5.2: "Los contenidos de
    estos Web Sites no podrán ser descargados, copiados, reproducidos, distribuidos … sin el
    previo consentimiento por escrito de ALDI". Clause 9: "los precios mostrados son válidos
    para la península (España)".
  - Eroski – <https://www.eroski.es/terminos-y-condiciones-de-uso/>, clause 6: "no puede copiar,
    modificar, distribuir, transmitir, reproducir, publicar, ceder, vender … crear nuevos
    productos o servicios derivados de la información obtenida" and "Únicamente queda autorizada
    la visualización y carga para el uso personal y no comercial del usuario"; clause 1:
    "Cualquier utilización distinta a la autorizada está expresamente prohibida."
  - Alcampo – <https://www.compraonline.alcampo.es/content/aviso-legal>, clause 4.1: "siempre
    que sea para su exclusivo uso personal y sin ningún fin comercial, no pudiendo, en
    consecuencia, distribuir, modificar, transmitir, reenviar o usar en forma alguna dichos
    contenidos"; clause 6.5 repeats the "crear nuevos productos o servicios derivados de la
    información obtenida" prohibition. Prices are listed among "contenidos de acceso público".
  - Covirán – <https://www.coviran.es/legal>, section 6: reproduction and distribution of content
    "expresamente prohibidas" without Covirán's authorisation.
  - Dia – <https://www.dia.es/l/aviso-legal> (not fetched: disallowed in robots.txt; text from a
    search-engine snippet, to be confirmed by a human): "Quedan reservados todos los derechos de
    Propiedad Intelectual e Industrial sobre los contenidos y/o servicios y, en particular, queda
    prohibido modificar, copiar, reproducir…".
  - Mercadona, Carrefour, El Corte Inglés: **legal pages returned 403** to automated clients;
    not verified.
  - Legal background (not legal advice): prices are facts, but EU/Spanish law protects
    databases against repeated, systematic extraction of even insubstantial parts
    (Directive 96/9/EC art. 7(5); Spanish LPI art. 133), and terms of use can bind as a contract
    where database rights do not apply (CJEU C-30/14 *Ryanair v PR Aviation*). Frequent
    automated collection for a public comparison site is exactly the pattern those rules
    target. This is one reason collection runs once a day: frequent sampling would make the
    extraction more "repeated and systematic".
  - **INE (fallback)**: statistical information is reusable under **CC BY 4.0**, with attribution
    ("Elaboración propia con datos extraídos del sitio web del INE: www.ine.es") and the date of
    last update; it must not suggest INE endorses the project. See
    <https://ine.es/dyngs/AYU/index.htm?cid=125>.
- **robots.txt**: fetched on 2026-12-06 for every chain; relevant rules are in the table.
  INE: `servicios.ine.es/robots.txt` is 404 (no rules); `www.ine.es/robots.txt` only disallows
  `/cgi-bin/`, `/buscar/` and test/admin paths.
- **Rate limits**: no chain publishes one. INE publishes none; be polite (single series per call,
  at most a few calls per day).
- **Required attribution**: INE as above.

## Data

- **Update frequency**: retailers: prices change at most daily, often weekly (promotions);
  collected once a day and de-duplicated (see the tech lead decision). INE: monthly.
- **Available history**: retailers: none (current price only). INE: series start in 2002
  (ECOICOP v2 back-cast); `nult=N` returns the last N periods.
- **Useful fields** and mapping to `Observation` (INE: see its section).
  **Tech lead decision (2026-12-15)**, replacing the earlier mapping, in which `price` was the
  shelf price while `unit` was the comparison unit (so a 3-can tuna pack had a price that was
  not per kg). For all chains:
  - `item_id` is `<chain>:<basket item_id>` (e.g. `dia:milk_semi`) and `category` is the basket
    item id.
  - **`price` is the unit price in the comparison unit** and `unit` is that comparison unit
    from the [basket](#fixed-basket-26-items) (`EUR/kg`, `EUR/l`, `EUR/dozen`), so they match.
  - `observed_at` is the snapshot's `fetched_at`.
  - `extra` keeps exactly `chain`, `sku`, `shelf_price` (what you pay at the till, a `Decimal`
    as a string), `pack_size` (declared quantity in the comparison unit's base, e.g. kg, l or
    dozen, a `Decimal` as a string), `is_promo`, `url` and `variable_weight`.
  - Rationale: chains are compared and the index is built per kg/l (like the CPI, which counts
    shrinkflation as inflation); the shelf price is still shown to users; shrinkflation is the
    same `shelf_price` with a smaller `pack_size`.

  `extra.variable_weight` (bool) says whether the pinned product is sold by variable weight
  (loose produce priced per kg, meat trays with an approximate weight): `true` makes
  shrinkflation detection skip the observation, and only `false` (a fixed declared size)
  makes it eligible. For variable-weight items `pack_size` is the approximate weight the chain
  shows, or null, and the comparison uses `price` (the unit price) only. For tuna and chickpeas
  `pack_size` and `price` use the drained weight.
  - **Mercadona** (not collected, kept as history): JSON fields, see
    [Mercadona access](#mercadona-access) (`unit_price` → `price`, `reference_price` +
    `reference_format` → `extra.unit_price` and `unit`).
  - **Dia**: `object_id` → `extra.sku`; `display_name` → `item_name` (pack size is in the name,
    e.g. "1 L", "pack 6 x 1 L", "300 g", so it has to be parsed); `prices.price` →
    `extra.shelf_price`; `prices.price_per_unit` + `prices.measure_unit` (`KILO`, `LITRO`…) →
    `price` when the measure matches the comparison unit; `prices.is_promo_price` →
    `extra.is_promo` (`prices.strikethrough_price` is not kept).
  - **Aldi**: JSON-LD `Product.sku` → `extra.sku`; `name` + `brand.name` → `item_name`;
    `offers.price` → `extra.shelf_price`; embedded `salesUnit` ("1 l unidad") →
    `extra.pack_size`; `price` computed as `shelf_price / pack_size`;
    `currentPrice.validFrom`/`validUntil` (Unix seconds) are not kept.
  - **Eroski**: product tile text: name ("Leche semidesnatada EROSKI, botella 1,5 litros"),
    "Ahora 1,45 €" → `extra.shelf_price`, "1 LITRO A 0,97 €" → `price`; decimal comma.
  - **Lidl** (offers): `price` 4.89, `packaging` "1l / l", `startDate`/`endDate` of the offer;
    values sit in a Nuxt serialized array, referenced by index, so the parser must resolve
    indices rather than read keys.
- **Known issues**: retailer prices are postcode/store dependent and promotions change the
  shown price; INE is an index with monthly lag and provisional values.

## Other sources checked

| Source | What it offers | Usable? |
|---|---|---|
| OCU supermarket study (<https://www.ocu.org/consumo-familia/supermercados/informe/cadenas-mas-baratas>, 2026-09-25) | Yearly chain price index, 244-product basket, >101,000 prices; Málaga not broken out | No: HTML article, no dataset, no reuse licence; cite as context only |
| OCU price observatory (old page) | Quarterly 2018–2019, 8 cities, not Málaga | No |
| MAPA "Precios semanales origen – mayorista" (<https://www.mapa.gob.es/es/alimentacion/temas/observatorio-cadena>) | 34 fresh products, weekly XLSX, national | Optional context; licence not confirmed |
| Junta de Andalucía prices observatory | Regional observatory linked from MAPA | Not checked (open question) |
| datos.gob.es request "Precios diarios actualizados de los supermercados" | A citizen request (2023) assigned to the now-defunct Ministry of Consumer Affairs | No dataset published |
| Zenodo record 4675690 | One-off CSV of Dia prices (2021-04-09), CC BY 4.0 | Historical curiosity only |
| Academic work (e.g. UB bachelor thesis 2024 on a scraped CPI from Carrefour/Dia/Mercadona) | Methodology, not data | No |
| Commercial scrapers (Apify actors, etc.) | Scraped data resold | No: same legal problem, laundered |

## Verification

- Date: 2026-12-06. All requests with `curl -A "BoqueronIndex/0.1 (+https://github.com/devmcap/boqueron-index)"`,
  1–2 s between requests, one request per page:
  - `robots.txt` of `tienda.mercadona.es`, `www.mercadona.es`, `www.carrefour.es`, `www.dia.es`,
    `www.lidl.es`, `www.aldi.es`, `supermercado.eroski.es`, `www.compraonline.alcampo.es`,
    `www.coviran.es`, `www.supersol.es` (TLS failure), `www.elcorteingles.es` (403).
  - One GET of each home/supermarket page to record status and anti-bot headers
    (`server: cloudflare` + challenge page at Carrefour; `AkamaiGHost` 403 at El Corte Inglés;
    `_abck`/`bm_sz` cookies at Mercadona and Dia).
  - INE: `TABLAS_OPERACION/IPC` (to find the ECOICOP v2 provincial tables), then
    `DATOS_SERIE/IPC313868?nult=13&tip=AM` and `DATOS_SERIE/IPC307316?nult=13&tip=AM`.
  - Second round, after the tech lead decision: the sitemaps of Mercadona, Dia, Eroski, Aldi
    (index + products) and Lidl (index + products), then **one page per chain**: Mercadona
    `/product/10381/leche-semidesnatada-hacendado-pack-6` (200, 2 KB shell, no price), Dia
    `/huevos-leche-y-mantequilla/leche/c/L2051`, Eroski
    `.../2059807-leche-batidos-y-bebidas-vegetales/2059808-leche-semidesnatada/`, Aldi
    `/producto/leche-semidesnatada-80500.html`, Lidl `/p/aceite-de-oliva-virgen-extra/p11035332`.
    All returned 200; no challenge or captcha was triggered.
  - Third round, Mercadona API after the 2026-12-06 tech lead decision (reversed on 2026-12-11; 4 s between requests, no
    cookies sent): `GET /api/categories/?lang=es`; `PUT
    /api/postal-codes/actions/change-pc/` for 29001, 29004, 29010 (404, outside working area),
    46001, 41001 and 18001 (200, `x-customer-wh` header); `GET /api/postal-codes/29001/` (404,
    not an endpoint); `GET /api/categories/77/?lang=es` with `wh=3968`, `wh=svq1` and no `wh`;
    `GET /api/categories/72/?lang=es&wh=3968`; `GET /api/products/10380/?lang=es&wh=3968`.
    13 requests in total, all answered without a challenge or captcha.
- Fixtures (real responses, unmodified):
  - `src/boqueron/collectors/groceries/fixtures/dia_20261206.html` – milk category (171 KB).
  - `src/boqueron/collectors/groceries/fixtures/aldi_20261206.html` – Milsani semi-skimmed milk 1 l, 0.83 EUR (184 KB).
  - `src/boqueron/collectors/groceries/fixtures/eroski_20261206.html` – semi-skimmed milk category (1.3 MB; the site's pages are this heavy).
  - `src/boqueron/collectors/groceries/fixtures/lidl_20261206.html` – extra virgin olive oil weekly offer, 4.89 EUR, 2026-12-14 to 2026-12-20 (412 KB).
  - `src/boqueron/collectors/groceries/fixtures/ine_ipc313868_malaga_food_20261206.json`
  - `src/boqueron/collectors/groceries/fixtures/ine_ipc307316_malaga_food_bev_20261206.json`
  - `src/boqueron/collectors/groceries/fixtures/mercadona_20261206.json` – category 77
    "Huevos" from warehouse `3968` (Granada, nearest to Málaga), 12 products, e.g. 12 large
    eggs 3.05 EUR (13 KB). Research record only: Mercadona is not collected (2026-12-11).

## Open questions

1. **Index in `Observation`**: the fallback yields an index (base 2025 = 100), not a price in
   euros. Is `unit="index_2025=100"` acceptable in the contract, or should CPI live under a
   different category/source_id (e.g. `cpi`)?
2. **Mercadona warehouse for Málaga**: closed on 2026-12-11, Mercadona is not collected. Asking
   the included chains (Dia, Aldi, Eroski) for written permission would still remove the terms
   risks accepted above.
3. **Human review of terms**: Mercadona, Carrefour and El Corte Inglés legal pages returned 403
   to automated clients, and Dia's is disallowed in robots.txt. A human should read them in a
   browser and paste the relevant clauses into this report.
4. **Supersol**: the domain serves a certificate for another host; its current ownership and
   whether it still trades under that name in Málaga were not verified.
5. **Junta de Andalucía observatory**: may have regional consumer prices for fresh products;
   worth a follow-up research task.
6. **Postcode**: no included chain was queried with a Málaga postcode. Dia's default prices may
   differ from Málaga's; checking that would mean setting a postcode, which the next wave should
   only do through the site's normal, robots-allowed flow.
7. ~~**Fixture size**: the Eroski fixture is 1.3 MB. Keep it raw (current choice) or store it
   gzipped and decompress in tests?~~ **Decided (2026-12-15)**: a fixture page larger than 1 MB
   may be stored gzip-compressed; the tests decompress it.
8. **Fresh and variable-weight items**: no chain was fetched for loose produce, meat trays,
   beer or cola. How each chain shows them (price per kg or per tray with an approximate
   weight, pack sizes of beer cans) and whether each chain has a store-brand version must be
   checked with recorded fixtures in the collector task.
