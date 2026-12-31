# Personal Expense Tracker

A full-stack **Personal Expense Tracker** built with **FastAPI, PostgreSQL, SQLAlchemy, Alembic, Vanilla HTML/CSS/JS, Scikit-learn, and LangChain/LangGraph**.

Track daily expenses by category, explore spending trends and charts, export PDF reports, forecast month-end spending with a trained ML model, and chat with **FinMate AI** — a personalized assistant that understands English, Urdu, and Roman Urdu.

---

## Table of Contents

1. [Features](#features)
2. [Tech Stack](#tech-stack)
3. [Architecture & Project Structure](#architecture--project-structure)
4. [Database Schema & Migrations](#database-schema--migrations)
5. [API Endpoints](#api-endpoints)
6. [Machine Learning Forecasting](#machine-learning-forecasting)
7. [FinMate AI Chatbot](#finmate-ai-chatbot)
8. [Installation & Setup](#installation--setup)
9. [Running the Application](#running-the-application)
10. [Known Limitations & Code Audit](#known-limitations--code-audit)
11. [Roadmap](#roadmap)

---

## Features

| Feature | Status | Details |
|---|---|---|
| User Signup & Login | Implemented | Argon2 password hashing + JWT bearer auth |
| Default & Custom Categories | Implemented | 8 default categories auto-created per user; custom CRUD protected from deleting in-use categories |
| Expense CRUD | Implemented | Create, list, view, edit, delete with per-user isolation |
| Search, Date Filter & Sort | Implemented | Client-side search (title/description), date range filter, sort by date/amount |
| Interactive Charts | Implemented | Monthly overview bar chart, category doughnut chart, spending trend line chart, category horizontal bar chart, current-month forecast chart (Chart.js) |
| PDF Report Export | Implemented | Export expenses to `expenses-report.pdf` via jsPDF + AutoTable |
| Profile & Password Settings | Implemented | Update name/email and change password |
| Light / Dark / System Theme | Implemented | Saved in `localStorage` across pages (preserved on logout) |
| ML Month-End Spending Forecast | Implemented | Scikit-learn `LinearRegression` trained on historical daily snapshots |
| FinMate AI Chatbot | Implemented | Groq-powered agent (`openai/gpt-oss-20b`) with tool calling for summaries, listing, adding, updating, and confirmed deletion in English, Urdu & Roman Urdu |
| Multi-Agent + RAG Chatbot | Experimental / WIP | Graph-based router (`database` / `rag` / `both`) in `app/services/chat_bot/` (not yet wired into `app/main.py`) |

---

## Tech Stack

- **Backend:** Python 3.12+, FastAPI, SQLAlchemy 2, Alembic, Pydantic v2, Uvicorn
- **Database:** PostgreSQL (`psycopg` 3 driver); legacy SQLite backups remain in `app/`
- **Auth & Security:** `python-jose` (HS256 JWT), `argon2-cffi` (password hashing), `python-dotenv`
- **Machine Learning:** `pandas`, `scikit-learn`, `joblib`
- **AI / Chatbot:** `langchain`, `langchain-groq`, `langchain-openai`, `langchain-community`, `langgraph`, `pypdf`
- **Frontend:** HTML5, CSS3 (CSS variables for theming), Vanilla JavaScript, Chart.js, jsPDF + AutoTable

---

## Architecture & Project Structure

```text
expense-tracker/
├── app/
│   ├── main.py                      # App factory (create_app), CORS, exception handlers
│   ├── alembic.ini & alembic/       # Database migrations
│   ├── core/
│   │   ├── config.py                # Centralized Settings (env, CORS, TZ, paths)
│   │   ├── db.py                    # SQLAlchemy engine, SessionLocal, BASE, get_db
│   │   ├── exceptions.py            # Domain exceptions -> HTTP JSON handlers
│   │   ├── security.py              # Argon2 hashing + JWT create/verify
│   │   ├── jwt_helper.py            # Backward-compatible re-export wrapper
│   │   └── dependencies.py          # Bearer JWT get_current_user dependency
│   ├── models/                      # ORM entities (User, Category, Expense)
│   ├── schemas/                     # Pydantic DTOs + ApiResponse.ok(...) helper
│   ├── repositories/                # Data Access Layer (User/Category/ExpenseRepository)
│   ├── services/                    # Business Logic Layer
│   │   ├── auth_service.py          # Signup, login, profile, password rules
│   │   ├── category_service.py      # Category CRUD & protection rules
│   │   ├── expense_service.py       # Expense CRUD, ownership, period summaries
│   │   ├── prediction_service.py    # Lazy-loaded ML forecasting service
│   │   ├── finmate/                 # Modular active FinMate AI agent
│   │   │   ├── agent.py             # FinMateService facade & lazy agent creation
│   │   │   ├── pending_store.py     # Thread-safe TTL store for delete confirmations
│   │   │   ├── prompts.py           # Concise FinMate system prompt
│   │   │   └── tools.py             # LangChain tools backed by services/repos
│   │   └── chat_bot/                # Experimental multi-agent + RAG LangGraph workflow
│   ├── routers/                     # Thin HTTP controllers (~15–70 lines each)
│   └── migrate_sqlite_to_postgres.py
├── ml/
│   ├── data/processed/              # Generated CSV datasets
│   ├── models/current_month_model.pkl
│   └── scripts/                     # Modular training/backtest/prep scripts
├── frontend/
│   ├── *.html                       # Consistent nav, theme-aware pages
│   ├── css/
│   │   ├── style.css                # Clean responsive theme stylesheet
│   │   └── chatbot.css              # Extracted theme-aware FinMate widget styles
│   └── js/
│       ├── api.js                   # Shared API client, auth guard, 401 handler, formatters
│       ├── auth.js, login.js, signup.js
│       ├── dashboard.js, expenses.js, expense-charts.js
│       ├── categories.js, reports.js
│       └── settings.js, theme.js, chatbot.js
├── tests/
│   └── test_api.py                  # Unit + API integration tests (in-memory SQLite)
├── requirements.txt
├── CODE_AUDIT.md
└── README.md
```

---

## Database Schema & Migrations

The application uses **PostgreSQL** via SQLAlchemy (`DATABASE_URL` loaded from `.env`).

- **`users`**: `id`, `name`, `username` (unique), `email` (unique), `hashed_password`, `created_at`
- **`categories`**: `id`, `name`, `user_id` (FK → `users.id`), `is_default`
- **`expense`**: `id`, `title`, `description`, `show`, `amount`, `created_at`, `updated_at`, `user_id` (FK → `users.id`), `category_id` (FK → `categories.id`)

Default categories created on signup: `Food`, `Transport`, `Shopping`, `Bills`, `Health`, `Education`, `Entertainment`, `Other`.

> **Migration Warning:** Initial Alembic revision `c9ebdd8aaada` is currently empty (`pass`), and revision `f7f314bf7a8f` runs `DELETE FROM expense`. Do **not** run `alembic upgrade head` blindly on a database with existing data or an empty schema — see [`CODE_AUDIT.md`](CODE_AUDIT.md) for details.

---

## API Endpoints

All endpoints except `/`, `/auth/`, `/user/signup`, and `/user/login` require `Authorization: Bearer <token>`.

### Authentication & Users

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/auth/` | Authenticate and return JWT `access_token` + user |
| `POST` | `/user/signup` | Register user and create 8 default categories |
| `POST` | `/user/login` | Legacy login (returns user only, no JWT — see `CODE_AUDIT.md`) |
| `GET` | `/user/me` | Get authenticated user's profile |
| `PUT` | `/user/me` | Update name and email |
| `PUT` | `/user/change-password` | Change password |

### Categories

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/categories/` | List current user's categories |
| `POST` | `/categories/` | Create a custom category (case-insensitive unique check) |
| `PUT` | `/categories/{category_id}` | Rename a custom category (default categories protected) |
| `DELETE` | `/categories/{category_id}` | Delete an unused custom category |

### Expenses & ML Forecast

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/expenses/` | List all expenses for the current user |
| `POST` | `/expenses/` | Create a new expense |
| `GET` | `/expenses/{expense_id}` | Get a single expense by ID |
| `PUT` | `/expenses/{expense_id}` | Update an expense |
| `DELETE` | `/expenses/{expense_id}` | Delete an expense |
| `GET` | `/expenses/predictions/current-month` | Predict month-end total spending (requires previous-month history) |

### FinMate AI Chat

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/chat/` | Send a message to FinMate AI; returns `{status, reply, pending_deletion}` |
| `POST` | `/chat/confirm-delete` | Confirm or cancel a pending deletion (`{"confirmed": true \| false}`) |

Interactive OpenAPI docs: `http://127.0.0.1:8000/docs`

---

## Machine Learning Forecasting

The active model (`ml/models/current_month_model.pkl`) is a Scikit-learn `LinearRegression` model predicting final monthly spending from 6 features:

- `current_spending`
- `day_of_month`
- `days_remaining`
- `transaction_count`
- `average_daily_spending`
- `previous_month_spending`

It is trained on synthetic daily snapshots (days 5, 10, 15, 20, 25) generated from 6 test accounts across June–November 2026 (`ml/scripts/current_month_predictor.py`).

### ML Pipeline Scripts

Run from the project root with your virtual environment active:

```bash
python ml/scripts/generate_historical_data.py   # Seeds synthetic expenses for testuser3..8
python ml/scripts/prepare_monthly_data.py       # Extracts PostgreSQL data to CSV
python ml/scripts/inspect_monthly_data.py       # Inspects raw & monthly CSVs
python ml/scripts/build_monthly_features.py     # Builds lag/rolling features & splits
python ml/scripts/test_monthly_model.py         # Evaluates LR vs RandomForest on lag features
python ml/scripts/current_month_predictor.py    # Backtests & saves current_month_model.pkl
```

---

## FinMate AI Chatbot

- **Active Chatbot (`app/routers/chat.py`):** Uses LangChain `create_agent` + `ChatGroq` (`openai/gpt-oss-20b`) + `InMemorySaver` checkpointer keyed by `user-{id}`. Supports spending summaries (`current_month`, `previous_month`, `all_time`), listing expenses/categories, adding, updating, and two-step confirmed deletion (with 5-minute expiry and UI confirmation buttons in `frontend/js/chatbot.js`).
- **Experimental Multi-Agent + RAG (`app/services/chat_bot/`):** A LangGraph workflow that routes questions to a read-only database agent, a PDF RAG agent (`rag_guide.pdf` + `OpenAIEmbeddings`), or both in parallel, then combines answers. Not yet connected to `app/main.py`.

---

## Installation & Setup

### Prerequisites

- Python 3.12+
- PostgreSQL running locally or remotely
- Groq API key (required for `/chat/`)
- OpenAI API key (only required for the experimental RAG module in `app/services/chat_bot/`)

### 1. Clone & Create Virtual Environment

```bash
git clone <YOUR_REPOSITORY_URL>
cd expense-tracker
python3 -m venv venv
source venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

> **Important:** `requirements.txt` currently only captures core FastAPI/SQLAlchemy/Alembic dependencies. To run ML forecasting and FinMate AI in a fresh environment, also install:
> ```bash
> pip install pandas scikit-learn joblib langchain langchain-groq langchain-openai langchain-community langgraph pypdf
> ```
> Then regenerate `requirements.txt` with `pip freeze > requirements.txt` (see `CODE_AUDIT.md`).

### 3. Configure `.env`

Create a `.env` file in the project root (never commit it):

```env
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@localhost:5432/expense_tracker
GROQ_API_KEY=your_groq_api_key
OPENAI_API_KEY=your_openai_api_key

# Recommended (app/core/jwt_helper.py reads these with dev fallbacks)
SECRET_KEY=replace_with_a_long_random_secret
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

---

## Running the Application

### Start Backend (from `app/`)

```bash
source venv/bin/activate
cd app
python -m uvicorn main:app --reload
```

Backend URL: `http://127.0.0.1:8000`
Swagger Docs: `http://127.0.0.1:8000/docs`

### Run Automated Tests

```bash
source venv/bin/activate
python -m unittest discover -s tests -v
```

### Start Frontend (separate terminal)

```bash
cd frontend
python3 -m http.server 5500
```

Open: `http://127.0.0.1:5500`

*(CORS in `app/main.py` allows `http://127.0.0.1:5500`, `http://localhost:5500`, and `http://0.0.0.0:5500`.)*

---

## Known Limitations & Code Audit

A full end-to-end review of bugs, security issues, messy/lengthy files, missing dependencies, tracked junk files, and refactoring suggestions is documented in **[`CODE_AUDIT.md`](CODE_AUDIT.md)**.

Key highlights requiring follow-up:
- Add `SECRET_KEY` to `.env` and remove the dev fallback in `app/core/jwt_helper.py`.
- Refactor monolithic files (`app/routers/chat.py`, `frontend/js/expenses.js`, `ml/scripts/current_month_predictor.py`, `frontend/css/style.css`).
- Update `requirements.txt` to include ML and LangChain/LangGraph packages.
- Remove stray tracked files (`=`, `.venv`, `*.save`) and legacy SQLite backups if no longer needed.
- Fix Alembic baseline migration (`c9ebdd8aaada`) before deploying to fresh databases.
- Add automated tests (`pytest`) — currently no test suite exists.

---

## Roadmap

- Unify `app/routers/chat.py` and `app/services/chat_bot/` into a single modular AI service with persistent memory/pending confirmations.
- Extract shared frontend API helper (`api.js`) and remove hardcoded `http://127.0.0.1:8000`.
- Add backend pagination/filtering/aggregation endpoints for expenses & charts.
- Add automatic expense categorization and anomaly detection ML models.
- Add `pytest` unit/integration tests and Docker setup.
