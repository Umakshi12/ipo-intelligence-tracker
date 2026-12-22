from __future__ import annotations

from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.schemas import IPOEstimateRequest, IPOEstimateResponse
from app.scoring import estimate_listing_scenario
from app.database import Base, engine, get_db
from app.models import IPO, Observation
from app.data_service import create_ipo, add_observation, serialize_ipo
from app.import_service import import_ipo_csv
from app.backtest import run_backtest
from app.document_extraction import extract_pdf_document
from app.point_in_time import build_point_in_time_dataset, run_chronological_backtest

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

@app.post("/api/v1/import/csv")
async def import_csv(file: UploadFile = File(...), source_name: str = Form(...),
                     source_url: str | None = Form(default=None), db: Session = Depends(get_db)):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=415, detail="Upload a .csv file")
    raw = await file.read()
    if len(raw) > 2_000_000:
        raise HTTPException(status_code=413, detail="CSV must be 2 MB or smaller")
    try:
        ids = import_ipo_csv(db, raw.decode("utf-8-sig"), source_name, source_url)
    except (UnicodeDecodeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return {"imported_count": len(ids), "ipo_ids": ids,
            "verification_status": "user_entered",
            "note": "Imported values are not independently verified."}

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
