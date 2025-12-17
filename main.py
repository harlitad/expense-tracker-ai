from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List
import json
from datetime import datetime

from database import get_db, init_db
from models import ExpenseDraft, Expense, DraftStatus
from schemas import (
    ChatRequest, 
    ExpenseDraftResponse, 
    ExpenseResponse, 
    ConfirmDraftRequest,
    ConfirmDraftResponse,
    ParsedExpense
)
from ai_parser import AIParser

# Initialize FastAPI app
app = FastAPI(
    title="Expense Tracker AI API",
    description="AI-powered expense tracker API with chat-based input",
    version="1.0.0"
)

# CORS middleware (for frontend testing later)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, replace with specific domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize AI parser
ai_parser = AIParser()


@app.on_event("startup")
async def startup_event():
    """Initialize database when application starts"""
    init_db()
    print("✅ Database initialized")


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "message": "Expense Tracker AI API",
        "status": "running",
        "version": "1.0.0"
    }


@app.post("/chat", response_model=ExpenseDraftResponse, status_code=status.HTTP_201_CREATED)
async def chat_expense(
    request: ChatRequest,
    db: Session = Depends(get_db)
):
    """
    Main endpoint: User sends natural language chat, AI parses it into draft expense.
    
    Flow:
    1. Receive message from user
    2. Send to AI for parsing
    3. Save as draft (status: pending)
    4. Return draft for user review
    """
    # Parse message with AI
    try:
        parsed_expense = ai_parser.parse_expense(request.message)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error parsing expense: {str(e)}"
        )
    
    # Save as draft
    draft = ExpenseDraft(
        raw_text=request.message,
        parsed_payload=json.dumps(parsed_expense.dict(), default=str),  # Convert datetime to string
        status=DraftStatus.PENDING
    )
    
    db.add(draft)
    db.commit()
    db.refresh(draft)
    
    # Return response with parsed payload
    response = ExpenseDraftResponse(
        id=draft.id,
        raw_text=draft.raw_text,
        parsed_payload=json.loads(draft.parsed_payload),
        status=draft.status,
        created_at=draft.created_at
    )
    
    return response


@app.post("/drafts/{draft_id}/confirm", response_model=ConfirmDraftResponse)
async def confirm_draft(
    draft_id: int,
    request: ConfirmDraftRequest,
    db: Session = Depends(get_db)
):
    """
    Confirm or cancel draft expense.
    
    Flow:
    1. If confirmed=True: Convert draft to final expense
    2. If confirmed=False: Mark draft as cancelled
    3. If corrections provided: Re-parse with AI
    """
    # Get draft
    draft = db.query(ExpenseDraft).filter(ExpenseDraft.id == draft_id).first()
    if not draft:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Draft not found"
        )
    
    if draft.status != DraftStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Draft already {draft.status.value}"
        )
    
    # If corrections provided, re-parse
    if request.corrections:
        try:
            parsed_expense = ai_parser.parse_expense(request.corrections)
            # Update draft with new data
            draft.parsed_payload = json.dumps(parsed_expense.dict(), default=str)
            draft.raw_text = request.corrections
            db.commit()
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error re-parsing: {str(e)}"
            )
    
    if request.confirmed:
        # Convert draft to final expense
        parsed_data = json.loads(draft.parsed_payload)
        
        # Parse datetime with various formats
        occurred_at_str = parsed_data["occurred_at"]
        if isinstance(occurred_at_str, str):
            # Handle ISO format with or without timezone
            if "Z" in occurred_at_str:
                occurred_at_str = occurred_at_str.replace("Z", "+00:00")
            occurred_at = datetime.fromisoformat(occurred_at_str)
        else:
            occurred_at = datetime.now()
        
        expense = Expense(
            title=parsed_data["title"],
            amount=parsed_data["amount"],
            category=parsed_data.get("category"),
            occurred_at=occurred_at,
            currency=parsed_data.get("currency", "IDR")
        )
        
        db.add(expense)
        draft.status = DraftStatus.CONFIRMED
        db.commit()
        db.refresh(expense)
        
        return ConfirmDraftResponse(
            expense=ExpenseResponse(
                id=expense.id,
                title=expense.title,
                amount=expense.amount,
                category=expense.category,
                occurred_at=expense.occurred_at,
                currency=expense.currency,
                created_at=expense.created_at
            )
        )
    else:
        # Cancel draft
        draft.status = DraftStatus.CANCELLED
        db.commit()
        return ConfirmDraftResponse(message="Draft cancelled")


@app.get("/drafts", response_model=List[ExpenseDraftResponse])
async def list_drafts(
    status_filter: DraftStatus = None,
    db: Session = Depends(get_db)
):
    """List all draft expenses (can filter by status)"""
    query = db.query(ExpenseDraft)
    
    if status_filter:
        query = query.filter(ExpenseDraft.status == status_filter)
    
    drafts = query.order_by(ExpenseDraft.created_at.desc()).all()
    
    return [
        ExpenseDraftResponse(
            id=draft.id,
            raw_text=draft.raw_text,
            parsed_payload=json.loads(draft.parsed_payload),
            status=draft.status,
            created_at=draft.created_at
        )
        for draft in drafts
    ]


@app.get("/expenses", response_model=List[ExpenseResponse])
async def list_expenses(
    month: int = None,
    year: int = None,
    db: Session = Depends(get_db)
):
    """
    List all confirmed expenses.
    Can filter by month and year (optional).
    """
    query = db.query(Expense)
    
    if year:
        query = query.filter(
            db.func.extract('year', Expense.occurred_at) == year
        )
    if month:
        query = query.filter(
            db.func.extract('month', Expense.occurred_at) == month
        )
    
    expenses = query.order_by(Expense.occurred_at.desc()).all()
    
    return [
        ExpenseResponse(
            id=expense.id,
            title=expense.title,
            amount=expense.amount,
            category=expense.category,
            occurred_at=expense.occurred_at,
            currency=expense.currency,
            created_at=expense.created_at
        )
        for expense in expenses
    ]


@app.get("/drafts/{draft_id}", response_model=ExpenseDraftResponse)
async def get_draft(
    draft_id: int,
    db: Session = Depends(get_db)
):
    """Get detail draft by ID"""
    draft = db.query(ExpenseDraft).filter(ExpenseDraft.id == draft_id).first()
    if not draft:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Draft not found"
        )
    
    return ExpenseDraftResponse(
        id=draft.id,
        raw_text=draft.raw_text,
        parsed_payload=json.loads(draft.parsed_payload),
        status=draft.status,
        created_at=draft.created_at
    )

