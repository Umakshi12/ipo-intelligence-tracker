import hashlib
import json

from sqlalchemy.orm import Session

from app.models import DatasetSnapshot
from app.point_in_time import build_point_in_time_dataset


def create_dataset_snapshot(db: Session) -> dict:
    payload = build_point_in_time_dataset(db)
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    row = DatasetSnapshot(
        snapshot_hash=digest,
        schema_version="1.0",
        record_count=payload["record_count"],
        payload_json=canonical,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return serialize_snapshot(row)


def serialize_snapshot(row: DatasetSnapshot, include_payload: bool = False) -> dict:
    result = {
        "id": row.id, "snapshot_hash": row.snapshot_hash,
        "schema_version": row.schema_version, "record_count": row.record_count,
        "created_at": row.created_at.isoformat(),
    }
    if include_payload:
        result["dataset"] = json.loads(row.payload_json)
        actual_hash = hashlib.sha256(row.payload_json.encode("utf-8")).hexdigest()
        result["integrity_check"] = {
            "verified": actual_hash == row.snapshot_hash,
            "algorithm": "sha256",
        }
    return result


def get_snapshot(db: Session, snapshot_id: int) -> DatasetSnapshot | None:
    return db.get(DatasetSnapshot, snapshot_id)
