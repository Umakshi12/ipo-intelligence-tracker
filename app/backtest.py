from sqlalchemy.orm import Session
from app.models import IPO

def run_backtest(db: Session) -> dict:
    rows = db.query(IPO).filter(IPO.listing_price.is_not(None), IPO.issue_price > 0).all()
    if not rows:
        return {'sample_size': 0, 'message': 'No IPOs with both issue_price and listing_price. Import historical outcomes first.'}
    returns = [((r.listing_price / r.issue_price) - 1) * 100 for r in rows]
    absolute = [abs(x) for x in returns]
    direction = sum(1 for x in returns if (x > 0) == (0 > 0)) / len(returns)
    return {'sample_size': len(rows), 'mean_listing_return_pct': round(sum(returns)/len(returns), 2),
            'median_listing_return_pct': round(sorted(returns)[len(returns)//2], 2),
            'mean_absolute_return_pct': round(sum(absolute)/len(absolute), 2),
            'positive_listing_share_pct': round(sum(1 for x in returns if x > 0)/len(returns)*100, 2),
            'note': 'Descriptive historical outcomes only; not a model backtest or forecast accuracy metric.'}
