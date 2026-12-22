# Official Data Source Adapter Plan

## Source governance registry

Register candidate sources through `POST /api/v1/sources` and inspect them with `GET /api/v1/sources`. Each entry records source category, landing URL, terms URL, access method, permitted-use note, redistribution flag and review notes. New registrations are always `pending_review`; registration is not legal approval, a licence, or permission to automate access. The current API intentionally has no public approval endpoint.

Allowed source categories: `exchange`, `issuer`, `registrar`, `licensed_vendor`, `other`.
Allowed access methods: `documented_api`, `official_download`, `manual`, `licensed_feed`.

## Sources identified

SEBI's market-data curation page links to NSE and BSE primary-market issue information and IPO performance resources. These are starting points for review, not blanket permission to automate collection or redistribute data.

- SEBI market-data curation: https://www.sebi.gov.in/Curation_Links_for_Securities_Market_Data.html
- NSE issue information: https://www.nseindia.com/market-data/issue-information
- NSE primary-market data portal: https://data.nseindia.com/primary-market
- BSE public issues: https://www.bseindia.com/publicissue.html

## Adapter rules

1. Prefer documented APIs, downloadable official files, or a licensed vendor feed.
2. Before enabling an automated adapter, record terms, permitted use, authentication, rate limits, caching/retention rules and redistribution rights.
3. Do not reverse engineer undocumented private endpoints, spoof browser sessions to defeat access controls, or evade rate limits.
4. Persist raw source reference, retrieval timestamp, publication timestamp, metric, unit, period and verification status.
5. Treat exchange data as official only when the source itself is an official exchange publication and the observation is traceable to it.
6. Never source or calculate GMP. The product does not use subscription/fundamental data as a GMP proxy.
7. Keep all newly registered sources pending review until a documented human compliance review occurs.

## Current status

No automated NSE/BSE adapter is enabled. The source registry is a governance catalogue only. The manual CSV ingestion path and PDF text-extraction endpoint remain the available acquisition methods. A future adapter must be implemented only after a supported, documented access method and use rights are established.