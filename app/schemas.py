from pydantic import BaseModel, Field, ConfigDict
from typing import Literal

class IPOEstimateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    company_name: str = Field(min_length=1, max_length=160)
    issue_price: float = Field(gt=0, le=1_000_000)
    qib_subscription: float = Field(ge=0, le=1_000_000)
    nii_subscription: float = Field(ge=0, le=1_000_000)
    retail_subscription: float = Field(ge=0, le=1_000_000)
    revenue_growth_pct: float = Field(ge=-100, le=1000)
    pat_margin_pct: float = Field(ge=-100, le=100)
    debt_to_equity: float = Field(ge=0, le=1000)
    pe_premium_vs_peers_pct: float = Field(ge=-100, le=1000)
    market_sentiment: Literal[-2, -1, 0, 1, 2] = 0

class IPOEstimateResponse(BaseModel):
    company_name: str
    model_version: str
    score: float
    signal: str
    estimated_return_range_pct: list[float]
    illustrative_price_range: list[float]
    actual_gmp: None = None
    estimate_type: Literal["experimental_heuristic_scenario"] = "experimental_heuristic_scenario"
    limitations: list[str]
