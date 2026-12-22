# Official Data Source Adapter Plan

## Sources identified

SEBI's market-data curation page links to NSE and BSE primary-market issue information and IPO performance resources. The NSE Issue Information page exposes exchange bid data, including category-level demand information. These are suitable starting points for a source-review process, not blanket permission to automate collection or redistribute the data.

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
6. Never source or calculate GMP. SEBI's November 23, 2026 press release cautions that GMP is unofficial, unverified and unregulated. Its December 16, 2026 advisory gives further directions to market infrastructure institutions and regulated entities concerning publication and dissemination.

## Current status

No automated NSE/BSE adapter is enabled. The repository has a manual CSV ingestion path and a PDF text-extraction endpoint. An adapter will be implemented only after a supported, documented access method and use rights are established.
