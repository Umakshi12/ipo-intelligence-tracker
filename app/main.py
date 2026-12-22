from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from app.schemas import IPOEstimateRequest, IPOEstimateResponse
from app.scoring import estimate_listing_scenario

app = FastAPI(
    title="IPO Intelligence Tracker API",
    version="0.1.0",
    description="IPO research and experimental listing-scenario estimates. Not actual GMP.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "ipo-intelligence-tracker-api", "version": "0.1.0"}

@app.post("/api/v1/estimate", response_model=IPOEstimateResponse)
def create_estimate(payload: IPOEstimateRequest) -> IPOEstimateResponse:
    return estimate_listing_scenario(payload)
