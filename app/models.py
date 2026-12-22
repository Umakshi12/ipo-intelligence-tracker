from datetime import datetime, timezone
from sqlalchemy import String, Float, DateTime, ForeignKey, Text, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base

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
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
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
    retrieved_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    verification_status: Mapped[str] = mapped_column(String(30), default='user_entered')
    ipo: Mapped[IPO] = relationship(back_populates='observations')
