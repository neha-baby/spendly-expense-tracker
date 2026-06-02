from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field, validator
from typing import Optional
import sqlite3, os
from datetime import datetime, date

app = FastAPI(title="Expense Tracker API", version="1.0.0")

DB = "expenses.db"

# ─── DATABASE ────────────────────────────────────────────────────────────────

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                title     TEXT    NOT NULL,
                amount    REAL    NOT NULL,
                category  TEXT    NOT NULL,
                date      TEXT    NOT NULL,
                note      TEXT    DEFAULT '',
                created   TEXT    DEFAULT (datetime('now'))
            )
        """)
        db.commit()

init_db()

# ─── PYDANTIC SCHEMAS ─────────────────────────────────────────────────────────

CATEGORIES = ["Food", "Transport", "Shopping", "Health", "Entertainment", "Utilities", "Education", "Other"]

class ExpenseIn(BaseModel):
    title:    str            = Field(..., min_length=1, max_length=100)
    amount:   float          = Field(..., gt=0)
    category: str
    date:     str            # ISO date string: YYYY-MM-DD
    note:     Optional[str]  = ""

    @validator("category")
    def valid_category(cls, v):
        if v not in CATEGORIES:
            raise ValueError(f"Category must be one of {CATEGORIES}")
        return v

    @validator("date")
    def valid_date(cls, v):
        try:
            datetime.strptime(v, "%Y-%m-%d")
        except ValueError:
            raise ValueError("Date must be in YYYY-MM-DD format")
        return v

class ExpenseOut(ExpenseIn):
    id:      int
    created: str

# ─── ROUTES ──────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
def root():
    with open("templates/index.html", encoding="utf-8") as f:
        return f.read()

@app.get("/api/expenses", response_model=list[ExpenseOut])
def list_expenses(
    category: Optional[str] = Query(None),
    month:    Optional[str] = Query(None, description="YYYY-MM"),
    search:   Optional[str] = Query(None)
):
    query  = "SELECT * FROM expenses WHERE 1=1"
    params = []

    if category:
        query += " AND category = ?"
        params.append(category)
    if month:
        query += " AND strftime('%Y-%m', date) = ?"
        params.append(month)
    if search:
        query += " AND (title LIKE ? OR note LIKE ?)"
        params += [f"%{search}%", f"%{search}%"]

    query += " ORDER BY date DESC, created DESC"

    with get_db() as db:
        rows = db.execute(query, params).fetchall()
    return [dict(r) for r in rows]

@app.post("/api/expenses", response_model=ExpenseOut, status_code=201)
def create_expense(payload: ExpenseIn):
    with get_db() as db:
        cur = db.execute(
            "INSERT INTO expenses (title, amount, category, date, note) VALUES (?,?,?,?,?)",
            (payload.title.strip(), payload.amount, payload.category, payload.date, payload.note or "")
        )
        db.commit()
        row = db.execute("SELECT * FROM expenses WHERE id=?", (cur.lastrowid,)).fetchone()
    return dict(row)

@app.put("/api/expenses/{eid}", response_model=ExpenseOut)
def update_expense(eid: int, payload: ExpenseIn):
    with get_db() as db:
        existing = db.execute("SELECT * FROM expenses WHERE id=?", (eid,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Expense not found")
        db.execute(
            "UPDATE expenses SET title=?, amount=?, category=?, date=?, note=? WHERE id=?",
            (payload.title.strip(), payload.amount, payload.category, payload.date, payload.note or "", eid)
        )
        db.commit()
        row = db.execute("SELECT * FROM expenses WHERE id=?", (eid,)).fetchone()
    return dict(row)

@app.delete("/api/expenses/{eid}")
def delete_expense(eid: int):
    with get_db() as db:
        existing = db.execute("SELECT id FROM expenses WHERE id=?", (eid,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Expense not found")
        db.execute("DELETE FROM expenses WHERE id=?", (eid,))
        db.commit()
    return {"deleted": eid}

@app.get("/api/summary")
def monthly_summary(month: str = Query(default=None, description="YYYY-MM")):
    if not month:
        month = datetime.today().strftime("%Y-%m")
    with get_db() as db:
        breakdown = db.execute("""
            SELECT category, COUNT(*) AS count, SUM(amount) AS total
            FROM expenses
            WHERE strftime('%Y-%m', date) = ?
            GROUP BY category ORDER BY total DESC
        """, (month,)).fetchall()
        grand = db.execute("""
            SELECT SUM(amount) AS total, COUNT(*) AS count
            FROM expenses WHERE strftime('%Y-%m', date) = ?
        """, (month,)).fetchone()
    return {
        "month":     month,
        "total":     round(grand["total"] or 0, 2),
        "count":     grand["count"] or 0,
        "breakdown": [dict(r) for r in breakdown]
    }

@app.get("/api/months")
def available_months():
    with get_db() as db:
        rows = db.execute("""
            SELECT DISTINCT strftime('%Y-%m', date) AS month
            FROM expenses ORDER BY month DESC
        """).fetchall()
    return [r["month"] for r in rows]

@app.get("/api/categories")
def get_categories():
    return CATEGORIES
