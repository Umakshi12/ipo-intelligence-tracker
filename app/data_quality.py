from __future__ import annotations

from collections import Counter, defaultdict
from sqlalchemy.orm import Session

from app.models import IPO, Observation


def build_data_quality_report(db: Session) -> dict:
    """Return deterministic quality diagnostics; never changes stored research data."""
    ipos = db.query(IPO).order_by(IPO.id.asc()).all()
    observations = db.query(Observation).order_by(Observation.id.asc()).all()

    duplicate_groups: dict[tuple, list[int]] = defaultdict(list)
    missing = Counter()
    for ipo in ipos:
        symbol = (ipo.symbol or "").strip().casefold()
        name = " ".join((ipo.company_name or "").casefold().split())
        # Prefer symbol when present; otherwise use normalized issuer + open date.
        key = ("symbol", symbol) if symbol else ("name_open_date", name, ipo.issue_open_date or "")
        duplicate_groups[key].append(ipo.id)
        for field in ("symbol", "issue_open_date", "issue_close_date", "listing_date", "listing_price"):
            if getattr(ipo, field) in (None, ""):
                missing[field] += 1

    duplicates = [
        {"identity": list(key), "ipo_ids": ids, "count": len(ids)}
        for key, ids in sorted(duplicate_groups.items(), key=lambda item: str(item[0]))
        if len(ids) > 1
    ]

    by_status = Counter(row.verification_status or "missing" for row in observations)
    missing_observation = Counter()
    for row in observations:
        for field in ("source_name", "published_at"):
            if getattr(row, field) in (None, ""):
                missing_observation[field] += 1

    return {
        "report_version": "1.0",
        "mutates_data": False,
        "ipo_count": len(ipos),
        "observation_count": len(observations),
        "duplicate_ipo_groups": duplicates,
        "missing_ipo_fields": {
            field: {"count": missing[field], "rate_pct": round(missing[field] / len(ipos) * 100, 2) if ipos else 0.0}
            for field in ("symbol", "issue_open_date", "issue_close_date", "listing_date", "listing_price")
        },
        "observation_verification_status_counts": dict(sorted(by_status.items())),
        "missing_observation_fields": dict(sorted(missing_observation.items())),
        "point_in_time_note": "Missing or timezone-free publication timestamps cannot establish historical availability. Retrospective imports retain server retrieval time and are not backdated.",
        "gmp_policy": "GMP is not collected, inferred, scored or reported.",
    }
