from datetime import datetime
from enum import Enum

from sqlalchemy import JSON, DateTime, Enum as SqlEnum, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


class RunStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    FAILED_BUDGET = "failed_budget"


class Run(Base):
    __tablename__ = "Run"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    status: Mapped[RunStatus] = mapped_column(SqlEnum(RunStatus), default=RunStatus.QUEUED, nullable=False)
    input: Mapped[dict] = mapped_column(JSON, nullable=False)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    createdAt: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updatedAt: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    companies: Mapped[list["Company"]] = relationship(back_populates="run")


class Company(Base):
    __tablename__ = "Company"
    __table_args__ = (UniqueConstraint("runId", "domain", name="run_domain_unique"),)

    id: Mapped[str] = mapped_column(String, primary_key=True)
    runId: Mapped[str] = mapped_column(ForeignKey("Run.id"), nullable=False)
    name: Mapped[str] = mapped_column(String, nullable=False)
    domain: Mapped[str] = mapped_column(String, nullable=False)
    industry: Mapped[str | None] = mapped_column(String, nullable=True)
    sizeEstimate: Mapped[str | None] = mapped_column(String, nullable=True)
    rawDiscovery: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    createdAt: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updatedAt: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    run: Mapped["Run"] = relationship(back_populates="companies")
    leads: Mapped[list["Lead"]] = relationship(back_populates="company")


class Lead(Base):
    __tablename__ = "Lead"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    companyId: Mapped[str] = mapped_column(ForeignKey("Company.id"), nullable=False)
    qualification: Mapped[str | None] = mapped_column(String, nullable=True)
    score: Mapped[float | None] = mapped_column(Float, nullable=True)
    scoreBreakdown: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    accountSummary: Mapped[str | None] = mapped_column(Text, nullable=True)
    signals: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    targetRoles: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    outreach: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    confidenceNotes: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewNotes: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    rankOrder: Mapped[int | None] = mapped_column(Integer, nullable=True)
    createdAt: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updatedAt: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    company: Mapped["Company"] = relationship(back_populates="leads")
