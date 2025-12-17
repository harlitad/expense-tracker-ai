from sqlalchemy import Column, Integer, String, Float, DateTime, Enum as SQLEnum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
from datetime import datetime
import enum

Base = declarative_base()


class DraftStatus(str, enum.Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"


class ExpenseDraft(Base):
    """Draft expense before user confirmation"""
    __tablename__ = "expense_drafts"

    id = Column(Integer, primary_key=True, index=True)
    raw_text = Column(String, nullable=False)  # Original chat from user
    parsed_payload = Column(String, nullable=False)  # JSON result from AI parsing
    status = Column(SQLEnum(DraftStatus), default=DraftStatus.PENDING, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class Expense(Base):
    """Final expense data that has been confirmed"""
    __tablename__ = "expenses"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    amount = Column(Float, nullable=False)
    category = Column(String, nullable=True)
    occurred_at = Column(DateTime(timezone=True), nullable=False)
    currency = Column(String, default="IDR", nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

