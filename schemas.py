from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional
from models import DraftStatus


# Schema for chat request from user
class ChatRequest(BaseModel):
    message: str = Field(..., description="Natural language message from user")


# Schema for parsed expense from AI
class ParsedExpense(BaseModel):
    title: str = Field(..., description="Title/description of expense")
    amount: float = Field(..., description="Expense amount")
    category: Optional[str] = Field(None, description="Expense category")
    occurred_at: datetime = Field(..., description="When the expense occurred")
    currency: str = Field(default="IDR", description="Currency")


# Schema for draft expense response
class ExpenseDraftResponse(BaseModel):
    id: int
    raw_text: str
    parsed_payload: dict  # Parsed JSON
    status: DraftStatus
    created_at: datetime

    class Config:
        from_attributes = True


# Schema for final expense response
class ExpenseResponse(BaseModel):
    id: int
    title: str
    amount: float
    category: Optional[str]
    occurred_at: datetime
    currency: str
    created_at: datetime

    class Config:
        from_attributes = True


# Schema for draft confirmation request
class ConfirmDraftRequest(BaseModel):
    confirmed: bool = Field(..., description="True to confirm, False to cancel")
    corrections: Optional[str] = Field(None, description="Corrections if any (optional)")


# Schema for confirm draft response (can be expense or message)
class ConfirmDraftResponse(BaseModel):
    message: Optional[str] = None
    expense: Optional[ExpenseResponse] = None

