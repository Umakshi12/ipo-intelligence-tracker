from __future__ import annotations

from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy.orm import Session
import json
import hashlib
from app.schemas import IPOEstimateRequest, IPOEstimateResponse
from app.scoring import estimate_listing_scenario
from app.database import Base, engine, get_db
from app.models import IPO, Observation, SourceRegistry, DatasetSnapshot, BacktestRun, ImportBatch
from app.data_service import create_ipo, add_observation, serialize_ipo
from app.import_service import import_ipo_csv, preview_ipo_csv
from app.backtest import run_backtest
from app.document_extraction import extract_pdf_document
from app.point_in_time import build_point_in_time_dataset, run_chronological_backtest
from app.source_registry import register_source, serialize_source
from app.dataset_versions import create_dataset_snapshot, serialize_snapshot, get_snapshot
from app.rolling_backtest import run_rolling_backtest
from app.data_quality import build_data_quality_report

Base.metadata.create_all(bind=engine)

app = FastAPI(title="IPO Intelligence Tracker API", version="0.3.0",
              description="IPO research and experimental listing scenarios. Not actual GMP.")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"],
                   allow_credentials=True, allow_methods=["GET", "POST"], allow_headers=["*"])

class IPOCreate(BaseModel):
    company_name: str = Field(min_length=1, max_length=160)
    issue_price: float = Field(gt=0)
    symbol: str | None = None
    issue_open_date: str | None = None
    issue_close_date: str | None = None
    listing_date: str | None = None
    listing_price: float | None = Field(default=None, gt=0)

class ObservationCreate(BaseModel):
    metric: str
    value: float
    unit: str = ""
    period: str | None = None
    source_name: str
    source_url: str | None = None
    published_at: str | None = None
    verification_status: str = "user_entered"

class SourceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source_name: str = Field(min_length=2, max_length=160)
    source_type: str
    base_url: str = Field(min_length=8, max_length=2000)
    terms_url: str | None = None
    access_method: str
    permitted_use: str = Field(min_length=5, max_length=2000)
    redistribution_allowed: bool | None = None
    notes: str | None = None

@app.get("/health")
def health():
    return {"status": "ok", "service": "ipo-intelligence-tracker-api", "version": "0.3.0"}

@app.post("/api/v1/estimate", response_model=IPOEstimateResponse)
def create_estimate(payload: IPOEstimateRequest):
    return estimate_listing_scenario(payload)

@app.get("/api/v1/ipos")
def list_ipos(db: Session = Depends(get_db)):
    return [serialize_ipo(x) for x in db.query(IPO).order_by(IPO.id.desc()).all()]

@app.post("/api/v1/ipos")
def create_ipo_record(payload: IPOCreate, db: Session = Depends(get_db)):
    row = create_ipo(db, payload.model_dump(exclude_none=True))
    return serialize_ipo(row)

@app.get("/api/v1/ipos/{ipo_id}/observations")
def list_observations(ipo_id: int, db: Session = Depends(get_db)):
    if not db.get(IPO, ipo_id):
        raise HTTPException(status_code=404, detail="IPO not found")
    rows = db.query(Observation).filter(Observation.ipo_id == ipo_id).order_by(Observation.retrieved_at.desc()).all()
    return [{"id": x.id, "metric": x.metric, "value": x.value, "unit": x.unit,
             "period": x.period, "source_name": x.source_name, "source_url": x.source_url,
             "published_at": x.published_at, "retrieved_at": x.retrieved_at.isoformat(),
             "verification_status": x.verification_status} for x in rows]

@app.post("/api/v1/ipos/{ipo_id}/observations")
def create_observation(ipo_id: int, payload: ObservationCreate, db: Session = Depends(get_db)):
    if not db.get(IPO, ipo_id):
        raise HTTPException(status_code=404, detail="IPO not found")
    try:
        row = add_observation(db, ipo_id, payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return {"id": row.id, "ipo_id": row.ipo_id, "metric": row.metric,
            "value": row.value, "verification_status": row.verification_status}

@app.post("/api/v1/import/csv/preview")
async def preview_csv_import(file: UploadFile = File(...), source_name: str = Form(...),
                             source_url: str | None = Form(default=None), db: Session = Depends(get_db)):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=415, detail="Upload a .csv file")
    raw = await file.read(2_000_001)
    if len(raw) > 2_000_000:
        raise HTTPException(status_code=413, detail="CSV must be 2 MB or smaller")
    try:
        return preview_ipo_csv(db, raw.decode("utf-8-sig"), source_name, source_url,\n                               hashlib.sha256(raw).hexdigest(), len(raw))
    except (UnicodeDecodeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@app.post("/api/v1/import/csv")
async def import_csv(file: UploadFile = File(...), source_name: str = Form(...),
                     source_url: str | None = Form(default=None), db: Session = Depends(get_db)):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=415, detail="Upload a .csv file")
    raw = await file.read()
    if len(raw) > 2_000_000:
        raise HTTPException(status_code=413, detail="CSV must be 2 MB or smaller")
    try:
        result = import_ipo_csv(db, raw.decode("utf-8-sig"), source_name, source_url,
                                file.filename, hashlib.sha256(raw).hexdigest(), len(raw))
    except (UnicodeDecodeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return {"imported_count": len(result["ipo_ids"]), **result,
            "verification_status": "user_entered",
            "note": "Imported values are not independently verified; see import batch manifest for file provenance."}


@app.get("/api/v1/import/batches")
def list_import_batches(db: Session = Depends(get_db)):
    rows = db.query(ImportBatch).order_by(ImportBatch.id.desc()).limit(100).all()
    return [{
        "id": row.id, "file_name": row.file_name, "content_sha256": row.content_sha256,
        "file_bytes": row.file_bytes, "source_name": row.source_name, "source_url": row.source_url,
        "row_count": row.row_count, "observation_count": row.observation_count,
        "verification_status": row.verification_status, "imported_at": row.imported_at.isoformat(),
    } for row in rows]


@app.get("/api/v1/import/batches/{batch_id}")
def get_import_batch(batch_id: int, db: Session = Depends(get_db)):
    row = db.get(ImportBatch, batch_id)
    if not row:
        raise HTTPException(status_code=404, detail="Import batch not found")
    return {
        "id": row.id, "file_name": row.file_name, "content_sha256": row.content_sha256,
        "file_bytes": row.file_bytes, "source_name": row.source_name, "source_url": row.source_url,
        "row_count": row.row_count, "observation_count": row.observation_count,
        "imported_ipo_ids": json.loads(row.imported_ipo_ids_json),
        "imported_observation_ids": json.loads(row.imported_observation_ids_json),
        "verification_status": row.verification_status, "imported_at": row.imported_at.isoformat(),
    }


@app.post("/api/v1/documents/extract")
async def extract_offer_document(file: UploadFile = File(...),
                                 source_url: str | None = Form(default=None)):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=415, detail="Upload an RHP/DRHP .pdf file")
    raw = await file.read(15_000_001)
    if len(raw) > 15_000_000:
        raise HTTPException(status_code=413, detail="PDF must be 15 MB or smaller")
    try:
        return extract_pdf_document(file.filename, raw, source_url)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

@app.get("/api/v1/backtest/summary")
def backtest_summary(db: Session = Depends(get_db)):
    return run_backtest(db)


@app.get("/api/v1/dataset/quality")
def dataset_quality_report(db: Session = Depends(get_db)):
    """Return read-only quality diagnostics for stored historical IPO data."""
    return build_data_quality_report(db)

@app.get("/api/v1/dataset/point-in-time")
def point_in_time_dataset(db: Session = Depends(get_db)):
    """Return only records with source publication and retrieval before issue open."""
    return build_point_in_time_dataset(db)

@app.get("/api/v1/backtest/point-in-time")
def point_in_time_backtest(train_fraction: float = 0.7, db: Session = Depends(get_db)):
    try:
        return run_chronological_backtest(db, train_fraction)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

@app.get("/api/v1/sources")
def list_sources(db: Session = Depends(get_db)):
    rows = db.query(SourceRegistry).order_by(SourceRegistry.id.desc()).all()
    return [serialize_source(row) for row in rows]

@app.post("/api/v1/sources", status_code=201)
def create_source(payload: SourceCreate, db: Session = Depends(get_db)):
    try:
        row = register_source(db, payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return serialize_source(row)

@app.post("/api/v1/datasets/snapshots", status_code=201)
def create_snapshot(db: Session = Depends(get_db)):
    return create_dataset_snapshot(db)

@app.get("/api/v1/datasets/snapshots")
def list_snapshots(db: Session = Depends(get_db)):
    rows = db.query(DatasetSnapshot).order_by(DatasetSnapshot.id.desc()).limit(100).all()
    return [serialize_snapshot(row) for row in rows]

@app.get("/api/v1/datasets/snapshots/{snapshot_id}")
def read_snapshot(snapshot_id: int, db: Session = Depends(get_db)):
    row = get_snapshot(db, snapshot_id)
    if not row:
        raise HTTPException(status_code=404, detail="Dataset snapshot not found")
    return serialize_snapshot(row, include_payload=True)

@app.post("/api/v1/backtest/rolling")
def rolling_backtest(min_train_size: int = 3, db: Session = Depends(get_db)):
    try:
        return run_rolling_backtest(db, min_train_size)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

@app.get("/api/v1/backtest/runs")
def list_backtest_runs(db: Session = Depends(get_db)):
    rows = db.query(BacktestRun).order_by(BacktestRun.id.desc()).limit(100).all()
    return [{
        "id": row.id, "snapshot_id": row.snapshot_id, "method": row.method,
        "config": json.loads(row.config_json), "results": json.loads(row.results_json),
        "created_at": row.created_at.isoformat(),
    } for row in rows]
