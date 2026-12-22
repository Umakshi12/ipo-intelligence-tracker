from datetime import datetime, timezone
from urllib.parse import urlparse

from sqlalchemy.orm import Session

from app.models import SourceRegistry

SOURCE_TYPES = {"exchange", "issuer", "registrar", "licensed_vendor", "other"}
ACCESS_METHODS = {"documented_api", "official_download", "manual", "licensed_feed"}
REVIEW_STATUSES = {"pending_review", "approved", "rejected"}


def _valid_http_url(value: str | None, field: str, required: bool = False):
    if not value:
        if required:
            raise ValueError(f"{field} is required")
        return
    parsed = urlparse(value)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError(f"{field} must be an http(s) URL")


def register_source(db: Session, payload: dict) -> SourceRegistry:
    if payload["source_type"] not in SOURCE_TYPES:
        raise ValueError("Unsupported source_type")
    if payload["access_method"] not in ACCESS_METHODS:
        raise ValueError("Unsupported access_method")
    _valid_http_url(payload.get("base_url"), "base_url", required=True)
    _valid_http_url(payload.get("terms_url"), "terms_url")
    if db.query(SourceRegistry).filter(SourceRegistry.source_name == payload["source_name"]).first():
        raise ValueError("A source with this source_name already exists")
    # Registration never grants approval or permission to automate/redistribute.
    row = SourceRegistry(**payload, review_status="pending_review")
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def serialize_source(row: SourceRegistry) -> dict:
    return {
        "id": row.id, "source_name": row.source_name, "source_type": row.source_type,
        "base_url": row.base_url, "terms_url": row.terms_url,
        "access_method": row.access_method, "permitted_use": row.permitted_use,
        "redistribution_allowed": row.redistribution_allowed,
        "review_status": row.review_status, "reviewed_by": row.reviewed_by,
        "reviewed_at": row.reviewed_at.isoformat() if row.reviewed_at else None,
        "notes": row.notes, "created_at": row.created_at.isoformat(),
    }
