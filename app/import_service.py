import csv
from io import StringIO
from sqlalchemy.orm import Session
from app.data_service import create_ipo, add_observation

REQUIRED = {'company_name', 'issue_price'}
OPTIONAL = {'symbol', 'issue_open_date', 'issue_close_date', 'listing_date', 'listing_price',
            'qib_subscription', 'nii_subscription', 'retail_subscription', 'revenue_growth_pct',
            'pat_margin_pct', 'debt_to_equity', 'pe_premium_vs_peers_pct'}

def import_ipo_csv(db: Session, content: str, source_name: str, source_url: str | None):
    reader = csv.DictReader(StringIO(content))
    if not reader.fieldnames or not REQUIRED.issubset(set(reader.fieldnames)):
        raise ValueError('CSV must include company_name and issue_price columns')
    created = []
    for line, row in enumerate(reader, start=2):
        if not row.get('company_name') or not row.get('issue_price'):
            raise ValueError(f'Missing required value on CSV line {line}')
        ipo_data = {'company_name': row['company_name'].strip(), 'issue_price': float(row['issue_price'])}
        for key in ('symbol','issue_open_date','issue_close_date','listing_date'):
            if row.get(key): ipo_data[key] = row[key].strip()
        if row.get('listing_price'): ipo_data['listing_price'] = float(row['listing_price'])
        ipo = create_ipo(db, ipo_data)
        for metric in OPTIONAL - REQUIRED - {'symbol','issue_open_date','issue_close_date','listing_date','listing_price'}:
            if row.get(metric) not in (None, ''):
                add_observation(db, ipo.id, {'metric': metric, 'value': float(row[metric]),
                    'unit': 'x' if 'subscription' in metric else '%', 'source_name': source_name,
                    'source_url': source_url, 'verification_status': 'user_entered'})
        created.append(ipo.id)
    return created
