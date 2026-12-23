import csv
import math
from datetime import date, datetime
from io import StringIO

from sqlalchemy.orm import Session

from app.models import IPO, Observation

REQUIRED = {"company_name", "issue_price"}
IPO_FIELDS = {"symbol", "issue_open_date", "issue_close_date", "listing_date", "listing_price"}
METRICS = {
    "qib_subscription", "nii_subscription", "retail_subscription",
    "revenue_growth_pct", "pat_margin_pct", "debt_to_equity",
    "pe_premium_vs_peers_pct", "revenue", "pat", "ebitda",
    "total_assets", "borrowings", "net_worth",
}
OPTIONAL = IPO_FIELDS | METRICS | {"published_at"}
MAX_ROWS = 5000


def _number(value: str, field: str, line: int, *, positive: bool = False) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"Invalid number for {field} on CSV line {line}") from None
    if not math.isfinite(number) or (positive and number <= 0):
        raise ValueError(f"Invalid number for {field} on CSV line {line}")
    return number


def _iso_date(value: str, field: str, line: int) -> str:
    try:
        return date.fromisoformat(value[:10]).isoformat()
    except (TypeError, ValueError):
        raise ValueError(f"Expected YYYY-MM-DD for {field} on CSV line {line}") from None


def _iso_timestamp(value: str, line: int) -> str:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError):
        raise ValueError(f"Invalid ISO-8601 published_at on CSV line {line}") from None
    if parsed.tzinfo is None:
        raise ValueError(f"published_at must include a timezone on CSV line {line}")
    return parsed.isoformat()


def import_ipo_csv(db: Session, content: str, source_name: str, source_url: str | None,
                   file_name: str = "upload.csv", content_sha256: str | None = None,
                   file_bytes: int | None = None):
    """Import a validated file and its provenance manifest in one transaction."""
    import hashlib
    import json
    from app.models import ImportBatch

    if not source_name or not source_name.strip():
        raise ValueError("source_name is required")
    raw = content.encode("utf-8")
    digest = content_sha256 or hashlib.sha256(raw).hexdigest()
    size = file_bytes if file_bytes is not None else len(raw)
    reader = csv.DictReader(StringIO(content))
    if not reader.fieldnames or not REQUIRED.issubset(set(reader.fieldnames)):
        raise ValueError("CSV must include company_name and issue_price columns")
    unknown = set(reader.fieldnames) - REQUIRED - OPTIONAL
    if unknown:
        raise ValueError("Unsupported CSV columns: " + ", ".join(sorted(unknown)))
    prepared = []
    for line, row in enumerate(reader, start=2):
        if line > MAX_ROWS + 1:
            raise ValueError(f"CSV cannot exceed {MAX_ROWS} data rows")
        name, raw_price = (row.get("company_name") or "").strip(), (row.get("issue_price") or "").strip()
        if not name or not raw_price:
            raise ValueError(f"Missing required value on CSV line {line}")
        ipo_data = {"company_name": name, "issue_price": _number(raw_price, "issue_price", line, positive=True)}
        if row.get("symbol"):
            ipo_data["symbol"] = row["symbol"].strip()
        for key_name in ("issue_open_date", "issue_close_date", "listing_date"):
            if row.get(key_name):
                ipo_data[key_name] = _iso_date(row[key_name].strip(), key_name, line)
        if row.get("listing_price"):
            ipo_data["listing_price"] = _number(row["listing_price"], "listing_price", line, positive=True)
        published_at = _iso_timestamp(row["published_at"].strip(), line) if row.get("published_at") else None
        observations = []
        for metric in sorted(METRICS):
            raw_value = row.get(metric)
            if raw_value not in (None, ""):
                observations.append({
                    "metric": metric, "value": _number(raw_value, metric, line),
                    "unit": "x" if "subscription" in metric or metric in {"debt_to_equity", "pe_premium_vs_peers_pct"} else "",
                    "source_name": source_name.strip(), "source_url": source_url,
                    "published_at": published_at, "verification_status": "user_entered",
                })
        prepared.append((ipo_data, observations))
    if not prepared:
        raise ValueError("CSV contains no data rows")
    created_ids, observation_ids = [], []
    try:
        batch = ImportBatch(
            file_name=(file_name or "upload.csv")[:255], content_sha256=digest,
            file_bytes=size, source_name=source_name.strip(), source_url=source_url,
            row_count=len(prepared), observation_count=sum(len(obs) for _, obs in prepared),
            imported_ipo_ids_json="[]", imported_observation_ids_json="[]",
            verification_status="user_entered",
        )
        db.add(batch)
        db.flush()
        for ipo_data, observations in prepared:
            ipo = IPO(**ipo_data)
            db.add(ipo)
            db.flush()
            created_ids.append(ipo.id)
            for observation in observations:
                record = Observation(ipo_id=ipo.id, **observation)
                db.add(record)
                db.flush()
                observation_ids.append(record.id)
        batch.imported_ipo_ids_json = json.dumps(created_ids)
        batch.imported_observation_ids_json = json.dumps(observation_ids)
        db.commit()
        return {"ipo_ids": created_ids, "batch_id": batch.id,
                "content_sha256": digest, "row_count": len(prepared),
                "observation_count": len(observation_ids)}
    except Exception:
        db.rollback()
        raise

def preview_ipo_csv(db: Session, content: str, source_name: str, source_url: str | None,\n                    content_sha256: str | None = None, file_bytes: int | None = None):
    """Validate and summarize a CSV import without writing to the database."""
    import hashlib

    raw = content.encode("utf-8")
    if len(raw) > 2_000_000:
        raise ValueError("CSV must be 2 MB or smaller")
    if not source_name or not source_name.strip():
        raise ValueError("source_name is required")
    reader = csv.DictReader(StringIO(content))
    if not reader.fieldnames or not REQUIRED.issubset(set(reader.fieldnames)):
        raise ValueError("CSV must include company_name and issue_price columns")
    unknown = set(reader.fieldnames) - REQUIRED - OPTIONAL
    if unknown:
        raise ValueError("Unsupported CSV columns: " + ", ".join(sorted(unknown)))

    rows = []
    for line, row in enumerate(reader, start=2):
        if line > MAX_ROWS + 1:
            raise ValueError(f"CSV cannot exceed {MAX_ROWS} data rows")
        name = (row.get("company_name") or "").strip()
        if not name:
            raise ValueError(f"Missing required value on CSV line {line}")
        price = _number((row.get("issue_price") or "").strip(), "issue_price", line, positive=True)
        symbol = (row.get("symbol") or "").strip()
        opening = _iso_date(row["issue_open_date"].strip(), "issue_open_date", line) if row.get("issue_open_date") else ""
        if row.get("issue_close_date"):
            _iso_date(row["issue_close_date"].strip(), "issue_close_date", line)
        if row.get("listing_date"):
            _iso_date(row["listing_date"].strip(), "listing_date", line)
        if row.get("listing_price"):
            _number(row["listing_price"], "listing_price", line, positive=True)
        if row.get("published_at"):
            _iso_timestamp(row["published_at"].strip(), line)
        obs_count = 0
        for metric in METRICS:
            if row.get(metric) not in (None, ""):
                _number(row[metric], metric, line)
                obs_count += 1
        rows.append({"line": line, "name": name, "symbol": symbol, "opening": opening,
                     "price": price, "observations": obs_count})
    if not rows:
        raise ValueError("CSV contains no data rows")

    def key(row):
        if row["symbol"]:
            return ("symbol", row["symbol"].casefold(), row["opening"])
        return ("name", " ".join(row["name"].casefold().split()), row["opening"])

    from collections import Counter
    counts = Counter(key(row) for row in rows)
    within_file = [
        {"csv_line": row["line"], "company_name": row["name"], "symbol": row["symbol"] or None,
         "issue_open_date": row["opening"] or None,
         "reason": "Duplicate identity candidate within uploaded file"}
        for row in rows if counts[key(row)] > 1
    ]
    existing = db.query(IPO).all()
    existing_keys = set()
    for ipo in existing:
        existing_keys.add(key({"name": ipo.company_name, "symbol": ipo.symbol or "",
                               "opening": ipo.issue_open_date or ""}))
    existing_matches = [
        {"csv_line": row["line"], "company_name": row["name"], "symbol": row["symbol"] or None,
         "issue_open_date": row["opening"] or None,
         "reason": "Possible match to an existing IPO record; review before import"}
        for row in rows if key(row) in existing_keys
    ]
    return {
        "valid": True, "dry_run": True,
        "sha256": hashlib.sha256(raw).hexdigest(),
        "file_bytes": len(raw), "row_count": len(rows),
        "observation_count": sum(row["observations"] for row in rows),
        "duplicate_candidates_within_file": within_file,
        "possible_existing_record_matches": existing_matches,
        "verification_status_on_import": "user_entered",
        "writes_performed": False,
        "notes": ["Duplicate candidates are warnings only; no rows are merged or discarded.",
                  "A successful preview does not independently verify source data.",
                  "retrieved_at is assigned by the server only during actual import."]
    }
