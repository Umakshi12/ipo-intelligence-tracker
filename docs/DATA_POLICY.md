# Data Policy and Source Governance

## Preferred source hierarchy

1. **NSE and BSE**: official issue schedules, exchange-published bid/subscription information and listing notices, subject to permitted access and use.
2. **Issuer filings**: RHP/DRHP and offer documents for business, risk factors, financial statements and issue structure.
3. **Registrar to the issue**: allotment and application-status information, subject to permitted use.
4. **Licensed data providers**: market prices, peer data and historical data only within the applicable licence.

## Required provenance fields

Every stored observation should include entity/IPO identifier, metric and value, unit and period, source name and URL/document hash, publication time where known, retrieval timestamp, verification status and licence/permitted-use note.

## GMP exclusion

The product does not collect, estimate, publish, display or distribute GMP or related grey-market information. SEBI's November 23, 2026 press release describes GMP figures as unofficial, unverified and unregulated. Its December 16, 2026 advisory directs market infrastructure institutions, registered intermediaries and other regulated entities regarding publication and dissemination. The application will not use subscription/fundamental data as a proxy for GMP.

## Source adapters

Before enabling an automated source adapter, review its terms, rate limits, authentication, redistribution rights, retention rules and applicable Indian securities regulations. Prefer documented APIs, official downloadable files or licensed feeds. Do not reverse engineer undocumented private endpoints, evade rate limits, bypass access controls or scrape private messaging groups.

## Missing and conflicting data

Do not fill missing values with zero unless zero is the true reported value. Preserve nulls, show missing-data state and document conflict resolution. Never use post-listing information as a pre-listing feature.

## Document extraction

Extracted RHP/DRHP text and numeric candidates are unverified. Human review must confirm the metric, reporting period, standalone/consolidated basis, unit, sign and page context before a value is stored as an observation.
