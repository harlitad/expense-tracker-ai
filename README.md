# Expense Tracker AI

AI-powered expense tracker with chat-based input. Users record expenses through natural language, AI parses it into structured data.

**Product for Indonesia**: Supports Indonesian language input and IDR currency by default.

## 🎯 Core Concept

- **Chat-first input**: Users chat freely, no forms needed
- **AI-assisted parsing**: AI extracts information from chat
- **User validation**: All data must be confirmed by user before saving
- **Expense list**: Source of truth for all expenses

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Setup Environment (Optional)

Copy `.env.example` to `.env` and fill in API key if you have one:

```bash
cp .env.example .env
```

**Note**: If you don't have an OpenAI API key, the app will automatically use mock parser for testing.

### 3. Run Server

```bash
uvicorn main:app --reload
```

Server will be running at `http://localhost:8000`

### 4. Test API

Open browser to `http://localhost:8000/docs` to see interactive API documentation (Swagger UI).

## 📡 API Endpoints

### 1. POST `/chat`
Send natural language chat, get draft expense.

**Note**: Sample messages use Indonesian language (product for Indonesia).

**Request:**
```json
{
  "message": "tadi sore kopi sama roti 45 ribu"
}
```

**Response:**
```json
{
  "id": 1,
  "raw_text": "tadi sore kopi sama roti 45 ribu",
  "parsed_payload": {
    "title": "Kopi & roti",
    "amount": 45000.0,
    "category": "Food",
    "occurred_at": "2024-01-15T17:00:00+07:00",
    "currency": "IDR"
  },
  "status": "pending",
  "created_at": "2024-01-15T18:00:00"
}
```

### 2. POST `/drafts/{draft_id}/confirm`
Confirm or cancel draft.

**Request:**
```json
{
  "confirmed": true,
  "corrections": null
}
```

Or with corrections (Indonesian):
```json
{
  "confirmed": true,
  "corrections": "sebenarnya 50 ribu, bukan 45"
}
```

### 3. GET `/expenses`
List all confirmed expenses.

**Query params (optional):**
- `month`: Filter by month (1-12)
- `year`: Filter by year

### 4. GET `/drafts`
List all draft expenses.

**Query params (optional):**
- `status_filter`: Filter by status (pending/confirmed/cancelled)

## 🧪 Testing with cURL

### 1. Chat expense (Indonesian sample)
```bash
curl -X POST "http://localhost:8000/chat" \
  -H "Content-Type: application/json" \
  -d '{"message": "tadi sore kopi sama roti 45 ribu"}'
```

### 2. Confirm draft
```bash
curl -X POST "http://localhost:8000/drafts/1/confirm" \
  -H "Content-Type: application/json" \
  -d '{"confirmed": true}'
```

### 3. List expenses
```bash
curl "http://localhost:8000/expenses"
```

## 📁 Project Structure

```
expense-tracker-ai/
├── main.py           # FastAPI app & endpoints
├── models.py         # Database models (SQLAlchemy)
├── schemas.py        # Pydantic schemas (request/response)
├── database.py       # Database setup & session
├── ai_parser.py      # AI parsing service
├── requirements.txt  # Dependencies
└── README.md        # Documentation
```

## 🔐 Core Principles

1. **AI never directly writes to database**: All data goes through draft first
2. **User confirmation required**: No expense is saved without confirmation
3. **Backend validation**: Backend validates AI output before saving

## 🛠️ Tech Stack

- **FastAPI**: Modern Python web framework
- **SQLAlchemy**: ORM for database
- **Pydantic**: Data validation
- **SQLite**: Default database (can switch to PostgreSQL)

## 📋 TODO / Future Improvements

### High Priority
- [ ] Add user authentication (multi-user support)
- [ ] Add expense editing/deletion endpoints
- [ ] Add expense statistics/analytics endpoint
- [ ] Improve mock parser accuracy for Indonesian language
- [ ] Add input validation (amount > 0, date validation, etc.)

### Medium Priority
- [ ] Add budget tracking feature
- [ ] Add expense filtering by category
- [ ] Add export functionality (CSV, JSON)
- [ ] Add unit tests
- [ ] Add API rate limiting
- [ ] Improve error messages and logging

### Low Priority
- [ ] Add expense search functionality
- [ ] Add recurring expenses support
- [ ] Add expense tags/labels
- [ ] Add expense attachments (receipts, photos)
- [ ] Add expense sharing/collaboration
- [ ] Add mobile app (React Native / Flutter)
- [ ] Add bank sync integration
- [ ] Add expense analytics dashboard

### Technical Debt
- [ ] Add comprehensive API documentation
- [ ] Add database migrations (Alembic)
- [ ] Add environment-based configuration
- [ ] Add Docker support
- [ ] Add CI/CD pipeline
- [ ] Add monitoring and logging (Sentry, etc.)
- [ ] Add API versioning

