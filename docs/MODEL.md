# Experimental Model Specification

## Name and status

Heuristic baseline v0.1. Status: **implemented for software demonstration; not trained, calibrated or validated**.

## Intended output

An illustrative listing-return scenario range and corresponding price range based on issue price. It is not actual GMP, a market quote, a probability or a guaranteed prediction.

## Inputs and weights

| Feature | Weight | Transformation |
|---|---:|---|
| QIB subscription | 25% | log-scaled, clipped |
| NII subscription | 10% | log-scaled, clipped |
| Retail subscription | 5% | log-scaled, clipped |
| Revenue growth | 15% | normalized and clipped |
| PAT margin | 10% | normalized and clipped |
| Debt/equity | 10% | inverse leverage heuristic |
| P/E premium vs peers | 15% | inverse relative valuation |
| Broad market sentiment | 10% | ordinal input from -2 to +2 |

The weighted score is mapped to a capped illustrative midpoint return, with a fixed +/-8 percentage-point scenario width (subject to caps).

## Critical limitations

- Weights and transformations are judgement-based examples, not learned from historical outcomes.
- Fixed scenario width is not a statistical confidence interval.
- Subscription data changes through the issue window and must be timestamped.
- Sector, anchor allocation, offer-for-sale mix, market volatility, liquidity and other factors are not fully represented.
- This model cannot infer an unobserved grey-market price.

## Production gate

Do not market this as predictive until the validation plan is completed and independently reviewed.
