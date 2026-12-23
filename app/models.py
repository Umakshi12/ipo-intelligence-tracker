from datetime import datetime, timezone
from sqlalchemy import String, Float, DateTime, ForeignKey, Text, Integer, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class IPO(Base):
    __tablename__ = 'ipos'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_name: Mapped[str] = mapped_column(String(160), index=True)
    symbol: Mapped[str | None] = mapped_column(String(40), nullable=True, index=True)
    issue_price: Mapped[float] = mapped_column(Float)
    issue_open_date: Mapped[str | None] = mapped_column(String(20), nullable=True)
    issue_close_date: Mapped[str | None] = mapped_column(String(20), nullable=True)
    listing_date: Mapped[str | None] = mapped_column(String(20), nullable=True)
    listing_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    observations: Mapped[list['Observation']] = relationship(back_populates='ipo', cascade='all, delete-orphan')


class Observation(Base):
    __tablename__ = 'observations'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ipo_id: Mapped[int] = mapped_column(ForeignKey('ipos.id'), index=True)
    metric: Mapped[str] = mapped_column(String(80), index=True)
    value: Mapped[float] = mapped_column(Float)
    unit: Mapped[str] = mapped_column(String(40), default='')
    period: Mapped[str | None] = mapped_column(String(40), nullable=True)
    source_name: Mapped[str] = mapped_column(String(120))
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    published_at: Mapped[str | None] = mapped_column(String(40), nullable=True)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    verification_status: Mapped[str] = mapped_column(String(30), default='user_entered')
    ipo: Mapped[IPO] = relationship(back_populates='observations')


class SourceRegistry(Base):
    __tablename__ = 'source_registry'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_name: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    source_type: Mapped[str] = mapped_column(String(40))
    base_url: Mapped[str] = mapped_column(Text)
    terms_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    access_method: Mapped[str] = mapped_column(String(40))
    permitted_use: Mapped[str] = mapped_column(Text)
    redistribution_allowed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    review_status: Mapped[str] = mapped_column(String(30), default='pending_review')
    reviewed_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)


class DatasetSnapshot(Base):
    __tablename__ = 'dataset_snapshots'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    snapshot_hash: Mapped[str] = mapped_column(String(64), index=True)
    schema_version: Mapped[str] = mapped_column(String(20), default='1.0')
    record_count: Mapped[int] = mapped_column(Integer)
    payload_json: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)


class BacktestRun(Base):
    __tablename__ = 'backtest_runs'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    snapshot_id: Mapped[int] = mapped_column(ForeignKey('dataset_snapshots.id'), index=True)
    method: Mapped[str] = mapped_column(String(80))
    config_json: Mapped[str] = mapped_column(Text)
    results_json: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)


class ImportBatch(Base):
    """Append-only manifest for one CSV ingestion transaction."""
    __tablename__ = "import_batches"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    file_name: Mapped[str] = mapped_column(String(255))
    content_sha256: Mapped[str] = mapped_column(String(64), index=True)
    file_bytes: Mapped[int] = mapped_column(Integer)
    source_name: Mapped[str] = mapped_column(String(160))
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    row_count: Mapped[int] = mapped_column(Integer)
    observation_count: Mapped[int] = mapped_column(Integer)
    imported_ipo_ids_json: Mapped[str] = mapped_column(Text)
    imported_observation_ids_json: Mapped[str] = mapped_column(Text)
    verification_status: Mapped[str] = mapped_column(String(30), default="user_entered")
    imported_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)


class SourceDocument(Base):
    """Original uploaded source PDF, retained as bytes with provenance metadata."""
    __tablename__ = "source_documents"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    file_name: Mapped[str] = mapped_column(String(255))
    content_type: Mapped[str] = mapped_column(String(100), default="application/pdf")
    content_sha256: Mapped[str] = mapped_column(String(64), index=True)
    file_bytes: Mapped[int] = mapped_column(Integer)
    content: Mapped[bytes] = mapped_column(__import__("sqlalchemy").LargeBinary)
    source_name: Mapped[str] = mapped_column(String(160))
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    verification_status: Mapped[str] = mapped_column(String(30), default="unverified")


class ObservationSourceDocument(Base):
    """Evidence link from an observation to a source document and page reference."""
    __tablename__ = "observation_source_documents"
    observation_id: Mapped[int] = mapped_column(ForeignKey("observations.id"), primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("source_documents.id"), primary_key=True)
    page_reference: Mapped[str] = mapped_column(String(120), default="")
    reviewer_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    linked_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)


class SourceDocumentReview(Base):
    """Append-only human review assertion; reviewer identity is not authenticated yet."""
    __tablename__ = "source_document_reviews"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("source_documents.id"), index=True)
    reviewer_label: Mapped[str] = mapped_column(String(120))
    outcome: Mapped[str] = mapped_column(String(40))
    notes: Mapped[str] = mapped_column(Text)
    reviewed_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
