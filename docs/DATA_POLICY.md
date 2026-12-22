# Data Policy and Source Governance

## Preferred source hierarchy

1. **NSE and BSE**: issue schedules, exchange-published bid/subscription information and listing notices.
2. **Issuer filings**: RHP/DRHP and offer documents for business, risk factors, financial statements and issue structure.
3. **Registrar to the issue**: allotment and application-status information.
4. **Licensed data providers**: market prices, peer data and historical data only within the applicable licence.

## Required provenance fields

Every stored observation should include:
- entity / IPO identifier
- metric name and value
- unit and period (where applicable)
- source name and source URL or document identifier
- source publication time, if known
- retrieval timestamp (UTC)
- verification status: official, licensed, user-entered, or unverified
- licence / permitted-use note

## GMP handling

GMP is an informal grey-market premium, not an exchange-published market statistic. Public subscription data and issuer financials do not reveal actual grey-market trades. The application therefore:
- does not derive or label any output as actual GMP;
- does not scrape private messaging groups or bypass access controls;
- may support a separately labelled third-party quote field only if a lawful, permissioned provider is identified and the source, timestamp and verification limitations are displayed;
- must not redistribute data where provider terms or applicable rules prohibit it.

## Missing and conflicting data

Do not fill missing values with zero unless zero is the true reported value. Preserve nulls, show a missing-data state and document conflict resolution. Never use post-listing information as a pre-listing feature.

## Review before production

Before enabling a source adapter, review its terms, rate limits, authentication, redistribution rights, retention rules and applicable Indian securities regulations. Obtain qualified legal/compliance review where needed.
