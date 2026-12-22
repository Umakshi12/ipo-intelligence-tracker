from sqlalchemy.orm import Session
from app.models import IPO, Observation
from datetime import datetime, timezone

ALLOWED_STATUS = {'official', 'licensed', 'user_entered', 'unverified'}

def create_ipo(db: Session, payload: dict) -> IPO:
    row = IPO(**payload)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row

def add_observation(db: Session, ipo_id: int, payload: dict) -> Observation:
    if payload.get('verification_status', 'user_entered') not in ALLOWED_STATUS:
        raise ValueError('Unsupported verification_status')
    row = Observation(ipo_id=ipo_id, **payload)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row

def serialize_ipo(row: IPO) -> dict:
    return {'id': row.id, 'company_name': row.company_name, 'symbol': row.symbol,
            'issue_price': row.issue_price, 'issue_open_date': row.issue_open_date,
            'issue_close_date': row.issue_close_date, 'listing_date': row.listing_date,
            'listing_price': row.listing_price, 'created_at': row.created_at.isoformat()}
