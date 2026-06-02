# 💸 Spendly — Personal Expense Tracker

## Stack
- **Backend**: FastAPI + SQLite (via Python's built-in `sqlite3`)
- **Frontend**: Vanilla HTML/CSS/JS (zero dependencies, no framework)

## Project Structure
```
expense-tracker/
├── app.py              # FastAPI backend (REST API + serves frontend)
├── requirements.txt
├── expenses.db         # SQLite DB (auto-created on first run)
└── templates/
    └── index.html      # Full frontend SPA
```

## Setup & Run

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the server
uvicorn app:app --reload --port 5000

# 3. Open in browser
http://localhost:5000
```

## API Endpoints

| Method | Endpoint                  | Description                          |
|--------|---------------------------|--------------------------------------|
| GET    | `/api/expenses`           | List all (supports ?search, ?category, ?month) |
| POST   | `/api/expenses`           | Create a new expense                 |
| PUT    | `/api/expenses/{id}`      | Update an expense                    |
| DELETE | `/api/expenses/{id}`      | Delete an expense                    |
| GET    | `/api/summary?month=YYYY-MM` | Monthly category breakdown        |
| GET    | `/api/months`             | List all months with data            |
| GET    | `/api/categories`         | List all categories                  |
| GET    | `/docs`                   | Auto-generated Swagger UI (FastAPI!) |

## Features
- Add expenses: title, amount, category, date, note
- Edit / Delete with modal UI
- Filter by search, category, month
- Monthly summary with category breakdown + progress bars
- Input validation via Pydantic models
- Auto Swagger docs at `/docs`
