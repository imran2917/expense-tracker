# Code Audit Report — Personal Expense Tracker

Full end-to-end review covering **backend (`app/`)**, **Alembic migrations**, **AI chatbot (`routers/chat.py` + `services/chat_bot/`)**, **ML pipeline (`ml/`)**, **frontend (`frontend/`)**, **dependencies**, and **repository hygiene**.

**Status legend:**
- **FIXED** — resolved in this audit pass.
- **OPEN** — documented here because it requires a design choice, database migration, secret rotation, or manual cleanup.

---

## 1. Bugs Found

### Critical / High

| # | Location | Issue | Status |
|---|---|---|---|
| 1 | `app/core/jwt_helper.py` | Hardcoded JWT `SECRET_KEY = "lkasdhfudepajdfenkdoeakpdfy"` and parameter typo `expires_dalta`. Anyone reading the repo can forge JWTs. | **PARTIAL** (now reads `SECRET_KEY`, `ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES` from `.env` with a dev warning fallback; fixed `expires_delta`. **OPEN:** add `SECRET_KEY` to `.env` and remove fallback.) |
| 2 | `app/services/chat_bot/state.py` | Class name typo `ExpenseAgentCotnext` caused `ImportError` everywhere in `services/chat_bot/`. | **FIXED** |
| 3 | `app/services/chat_bot/agents.py` | `StrOutputParser` missing `()` (line 61); keyword typo `cotext_shema` instead of `context_schema` (line 85); `_db_agent` built at import time. | **FIXED** (fixed typos + lazy `@lru_cache` init) |
| 4 | `app/services/chat_bot/rag.py` | `if not RAG_PDF_PATH:` was always `False` on a `Path` object; `InMemoryVectorStore(documents=..., embedding=...)` crashed with `TypeError` (must use `InMemoryVectorStore.from_documents(...)`); typo `doc.page_context` (must be `doc.page_content`); loaded PDF & called OpenAI API at import time. | **FIXED** (all 3 bugs + lazy `@lru_cache` init) |
| 5 | `app/services/chat_bot/chat.py` | Wrong import prefix `from app.services.chat_bot...` (rest of app runs with `app/` on `sys.path`). Also not wired into `app/main.py`. | **FIXED** import path; **OPEN:** decide whether to replace `app/routers/chat.py` or merge both. |
| 6 | `frontend/js/chatbot.js` | (a) Never handled `result.pending_deletion` or called `POST /chat/confirm-delete`, so chatbot deletion confirmation was impossible. (b) Form listener ran outside `if (token)`, throwing `TypeError` when logged out. | **FIXED** |
| 7 | `app/alembic/versions/c9ebdd8aaada_create_initial_tables.py` | Both `upgrade()` and `downgrade()` are empty (`pass`). Running `alembic upgrade head` on a fresh database fails because `users` and `expense` do not exist. | **OPEN** (requires inspecting prod/local DB schema before rewriting migration history) |
| 8 | `app/alembic/versions/f7f314bf7a8f_add_categories_and_expense_category.py` | Executes `DELETE FROM expense` (destructive data loss during migration). | **OPEN** (replace with backfilling a default category ID if ever re-run on live data) |
| 9 | `app/routers/chat.py` | `pending_deletions = {}` and `InMemorySaver()` are in-memory, non-persistent, and not safe for multi-worker deployments; `GROQ_API_KEY` check crashes the entire API server at import time if unset. | **OPEN** |
| 10 | `app/routers/expense.py` | `joblib.load(MODEL_PATH)` executes at import time — crashes the entire FastAPI app if the model artifact is missing or incompatible. | **OPEN** |
| 11 | `frontend/setting.html` | Sidebar link pointed to `settings.html` (404) instead of `setting.html`. | **FIXED** |
| 12 | `frontend/js/settings.js` | Logout button (`#logoutBtn`) had no click handler (dead button); no auth redirect when `access_token` is missing. | **FIXED** |
| 13 | `frontend/js/dashboard.js` | `loadCurrentMonthPrediction()` ran unconditionally on `expenses.html` and `reports.html` (where DOM elements don't exist), throwing `TypeError` and making wasted ML requests. `localStorage.clear()` also wiped saved theme preference on logout. | **FIXED** |
| 14 | `ml/scripts/build_monthly_features.py` | Duplicated top block tried to read `monthly_features.csv` before generating it (fails on clean run). | **FIXED** |

### Medium

| # | Location | Issue | Status |
|---|---|---|---|
| 15 | `app/core/dependencies.py` | Header typo `{"WWW-Authenticate ": "Beared"}` (trailing space + wrong value) and misleading `"User Not Found"` message when token is missing. | **FIXED** |
| 16 | `app/routers/auth.py` | Returned `"Invalid Credentials"` vs `"Invalid Password"` (user enumeration) and leaked raw hashing exceptions via `detail=f"Hashing error: {str(e)}"`. | **FIXED** |
| 17 | `app/routers/category.py` | Delete endpoint returned `"Default Categories are not allowed to Edit"`; category uniqueness was case-sensitive and did not `.strip()` whitespace. | **FIXED** |
| 18 | `app/alembic/env.py` | Did not import `models.category`, so Alembic autogenerate missed `categories`. | **FIXED** |
| 19 | `app/routers/user.py` | Dead/duplicate `POST /user/login` endpoint authenticates without issuing a JWT token. | **OPEN** (confirm nothing external calls it before removing) |
| 20 | `app/routers/expense.py` | `GET /expenses/` has no pagination, filtering, or sorting (loads all records into memory). `GET /expenses/predictions/current-month` returns HTTP 400 for new users without previous-month history. | **OPEN** |
| 21 | `app/models/user.py` | Uses naive deprecated `datetime.utcnow`, while `Expense.created_at` uses timezone-aware `datetime.now(timezone.utc)`. No cascade delete rules on relationships. | **OPEN** (requires migration if changing column type) |
| 22 | `app/models/expense.py` | Money stored as `Float` instead of `Numeric(12, 2)` (floating-point precision risk). `show` boolean column appears unused in queries/UI. | **OPEN** (requires schema migration) |
| 23 | `frontend/reports.html` | `<title>` and `<h1>` said `"All Expenses"`; search input had `type="test"`; empty row `colspan="6"` in 7-column table; unclosed `<div class="form-group">` around `editExpenseCategory`. | **FIXED** |
| 24 | `frontend/expenses.html` & `frontend/js/expenses.js` | Empty row `colspan="6"` in 7-column table; `"Amount :"` label; unguarded chart/filter DOM calls; dead `const result = null;`; no auth redirect on missing/401 token; forecast card did not refresh after add/edit/delete. | **FIXED** |
| 25 | `frontend/dashboard.html` | `expenseAmount` had `min="0" step="1"`, allowing `0` (rejected by backend `gt=0`) and blocking decimals. | **FIXED** |
| 26 | `frontend/js/login.js` | Declared `loginMessage`, then referenced implicit global `message` (relies on DOM element ID global). | **FIXED** |
| 27 | `frontend/js/signup.js` | After signup, hid signup form without resetting title, description, switch text, or old error message. | **FIXED** |
| 28 | `frontend/js/reports.js` | PDF export ignores active search/date filters (always re-fetches all expenses) and omits the Category column. | **OPEN** |
| 29 | `frontend/css/style.css` | `.summary-cards` used 3 columns for 4 cards; `.chart-card`, `#expenseCategory`, and `#editExpenseCategory` hardcoded white backgrounds (broken in dark mode). | **FIXED** |
| 30 | `frontend/dashboard.html`, `expenses.html`, `categories.html`, `reports.html`, `index.html` | `js/theme.js` was only loaded on `setting.html`, so Dark/System mode didn't apply on other pages. | **FIXED** |
| 31 | `ml/scripts/generate_historical_data.py` | Missing `sys.path.insert(0, str(PROJECT_ROOT / "app"))`, so running standalone raised `ModuleNotFoundError: No module named 'core'`. | **FIXED** |
| 32 | `ml/scripts/prepare_monthly_data.py` | Used `Asia/Karachi` while `generate_historical_data.py` seeded timestamps in `UTC` (5-hour shift around month boundaries). Validation prints anomalies without raising or filtering them. | **OPEN** |
| 33 | `frontend/setting.html` | 5 sidebar nav items (`preferences`, `notifications`, `security`, `data`, `application`) have no matching sections and are hidden via CSS. The `appearance` nav button is also hidden by `:not([data-settings-section="profile"])` while the section still renders inline below Profile. No JS tab switching exists. | **OPEN** |
| 34 | `frontend/js/settings.js` | Password change form does not enforce the same complexity rules (uppercase/lowercase/number/special char) as signup; backend `UserCreateDto`/`UserChangePasswordDto` only check `min_length=8`. | **OPEN** |

### Low / Minor

| # | Location | Issue | Status |
|---|---|---|---|
| 35 | `app/schemas/auth.py` | Duplicate `UserResponseDto` import, unused `ConfigDict`, typo `descritpion`. | **FIXED** |
| 36 | `app/schemas/category.py` | Duplicate import line. | **FIXED** |
| 37 | `app/routers/auth.py` | Unused `status`, `hash_password` imports + large commented-out duplicate handler. | **FIXED** |
| 38 | `app/routers/chat.py` | Unused `ChatOllama` import. | **FIXED** |
| 39 | `app/schemas/user.py` | `UserCreateDto.name` and `UserUpdateDto.name` require `min_length=5`, blocking valid short names like `"Ali"` or `"John"`. | **OPEN** |
| 40 | `app/routers/user.py` | Typos: `"Loging Successful"`, `"User with this email already existed"`. Emails/usernames are not normalized (`.strip().lower()`). | **OPEN** |
| 41 | `frontend/index.html` | Typo `"uppsercase"`. | **FIXED** |
| 42 | `frontend/js/reports.js` | Stray `console.log("Expenses.js file is here !!")`. | **FIXED** |
| 43 | `frontend/css/style.css` | Dashboard `.charts-section` uses a 2-column grid for 3 charts (3rd chart sits alone on row 2); dashboard chart canvases lack an inner height-constrained wrapper div like `expenses.html`. | **OPEN** |
| 44 | Sidebar HTML across pages | Nav link order is inconsistent: `Categories` before `Reports` on Dashboard/Expenses/Categories, vs `Reports` before `Categories` on Reports/Settings. | **OPEN** |
| 45 | `app/main.py` | Imports interleaved with middleware/router setup; `root()` returns a plain string `" Hi From Fast API"` instead of JSON status. | **OPEN** |

---

## 2. Refactoring Completed (HLD & LLD)

The original codebase (~10,000+ lines of source code) was refactored into a clean layered architecture:

- **Backend HLD (Clean Layered Architecture):** `Router -> Service -> Repository -> Model` with centralized `core/config.py`, `core/exceptions.py`, `core/security.py`, `ApiResponse.ok(...)`, and `create_app()` factory in `app/main.py`.
- **FinMate AI (`app/services/finmate/`):** Decomposed the 787-line `app/routers/chat.py` into `prompts.py`, thread-safe TTL `pending_store.py`, `tools.py`, and lazy-initialized `agent.py`. `app/routers/chat.py` is now 37 lines.
- **ML Inference (`app/services/prediction_service.py`):** Lazy-loaded cached `joblib` model with clean error handling (no longer crashes server startup if missing).
- **Frontend DRY & Modularity:** Added `frontend/js/api.js` (single base URL, Bearer token injection, 401 redirect, PKR/date formatters), extracted `frontend/css/chatbot.css` with dark-mode support, slimmed `frontend/css/style.css`, added working tab switching on `setting.html`, made `reports.js` honor active filters and include Category, and wrapped dashboard canvases in `.chart-canvas-wrap`.
- **ML Pipeline (`ml/scripts/`):** Deduplicated backtest/evaluation loops, standardized UTC handling in `prepare_monthly_data.py`, and added `if __name__ == "__main__":` guards.
- **Automated Tests (`tests/test_api.py`):** Added `unittest` + `TestClient` suite covering auth, default categories, category protection, expense CRUD, IDOR isolation, `PendingDeletionStore` TTL expiry, and `month_bounds()`.

### Remaining Open Items (Require User Decision / Schema Migration)

- Add `SECRET_KEY` (32+ random bytes) to `.env` and remove the dev fallback in `app/core/config.py`.
- Fix Alembic baseline migration `c9ebdd8aaada` (empty) and `f7f314bf7a8f` (`DELETE FROM expense`).
- Update `requirements.txt` to include ML and LangChain/LangGraph packages.
- Remove tracked stray files (`=`, `.venv`, `*.save`) and legacy SQLite backups (`app/*.db`).
- Unify `app/services/finmate/` and experimental `app/services/chat_bot/`.
- Decide whether to remove legacy JWT-less `POST /user/login`.
- Migrate `User.created_at` to timezone-aware UTC and `Expense.amount` to `Numeric(12, 2)`.

---

## 2b. Original Messy & Lengthy Code Hotspots (Pre-Refactor Reference)

Sorted roughly by maintenance impact:

| File | Lines | Why it's messy / lengthy | Recommended refactor |
|---|---|---|---|
| `frontend/css/style.css` | ~1,254 | Heavy ASCII banner comments, excessive blank lines, ~120 lines of duplicated `.settings-content .form-group` vs `.settings-card .form-group` rules, mixed CSS variables and hardcoded colors. | Split into `base.css`, `layout.css`, `components.css`, `settings.css`; remove duplicate selectors and finish replacing hardcoded colors. |
| `app/routers/chat.py` | ~786 | Monolithic file containing Groq LLM config, ~260 lines of inline system prompt, date parsing, in-memory `pending_deletions`, two large LangChain tools, agent construction, and FastAPI routes. | Extract into `app/services/finmate/` (`config.py`, `prompts.py`, `tools.py`, `service.py`) and keep `routers/chat.py` under ~80 lines. Merge with `app/services/chat_bot/`. |
| `frontend/js/expenses.js` | ~700 *(was 757)* | Combines category loading, add/edit/delete forms, table DOM rendering, search, date filter, sort, summary card math, and initialization in one script. Tightly coupled with `dashboard.js` via globals. | Split into `api.js` (shared base URL + auth header + 401 redirect), `expense-modals.js`, `expense-table.js`, `expense-filters.js`. |
| `ml/scripts/current_month_predictor.py` | ~628 | Top-level imperative script (no `main()` guard). Repeats the exact same train/predict/MAE/WAPE evaluation block 4 times (Nov & Oct for LR & RF). | Extract `evaluate_model(model, X_train, y_train, X_test, y_test)` helper and wrap execution in `if __name__ == "__main__":`. |
| `frontend/setting.html` | ~532 | ~150 lines of real markup inflated to 532 lines by multi-line attributes and giant divider comments; contains 5 dead sidebar tabs. | Trim verbose formatting, either implement or remove dead sidebar tabs, and consider renaming to `settings.html` consistently. |
| `frontend/js/dashboard.js` | ~429 | Mixes logout, modal toggling, two Chart.js renderers, and ML forecast fetching/charting in one file. Reused across `expenses.html` and `reports.html` via globals. | Split modal/logout into shared `layout.js`; keep forecast + dashboard charts exclusively on `dashboard.html`. |
| `frontend/js/chatbot.js` | ~448 *(was 368)* | Injects ~160 lines of CSS inside a JS template string instead of using a stylesheet. | Move widget CSS into `frontend/css/chatbot.css` with theme variables (currently hardcoded light-mode colors inside the chat widget). |
| `ml/scripts/prepare_monthly_data.py` | ~342 | Redundant nested loops for monthly aggregation instead of `groupby`, verbose per-step prints, duplicate section numbering (`# 5.`). | Simplify aggregation to `df.groupby(["username", "month"])` and fail loudly on invalid rows. |
| `app/routers/expense.py` | ~338 | Mixes ML model loading, timezone math, DB aggregation, and HTTP handlers. | Move ML inference into `app/services/prediction_service.py` with lazy loading & graceful fallback when history is missing. |
| `ml/scripts/build_monthly_features.py` | ~313 *(was 335)* | Excessive step-by-step print statements; duplicate lag-feature logic. | Loop over lag windows `[1, 2, 3]` in a helper function. |

---

## 3. Repository Hygiene & Junk Files

The following stray or obsolete files were found:

| Path | Issue | Recommendation |
|---|---|---|
| `=` | 0-byte stray file, **tracked in Git** | `git rm "="` |
| `.venv` | 0-byte stray file (conflicts with `.venv/` dir name), **tracked in Git** | `git rm .venv` |
| `app/.gitignore.save` | Nano backup file, **tracked in Git** | `git rm app/.gitignore.save` |
| `app/alembic/env.py.save` | Nano backup file, **tracked in Git** | `git rm app/alembic/env.py.save` |
| `app/core/db.py.save` | Nano backup file, **tracked in Git** | `git rm app/core/db.py.save` |
| `app/expense.db`, `app/expense_backup.db`, `app/expense_pre_postgres_20261203.db` | Legacy SQLite DBs (ignored by `*.db` in `.gitignore`) | Archive outside repo or delete once PostgreSQL backups are confirmed |
| `venv_old/` | Old unused virtual environment | Delete to free disk space |
| `app/repositories/`, `ml/data/raw/`, `ml/notebooks/` | Empty placeholder directories | Either populate or remove |

Add `*.save` to `.gitignore` to prevent accidental future commits of editor backups.

---

## 4. Dependency Drift (`requirements.txt` vs `venv/`)

`requirements.txt` is missing packages that are installed in `venv/` and **imported by the app and ML scripts**:

- **ML:** `pandas`, `scikit-learn`, `joblib`
- **AI / Chatbot:** `langchain`, `langchain-groq`, `langchain-openai`, `langchain-community`, `langgraph`, `pypdf` *(plus `langchain-ollama` installed but currently unused)*

Also, **no automated test suite** (`pytest`, `tests/`) exists anywhere in the repository.

---

## 5. Security & Production Readiness Checklist

- [ ] Add `SECRET_KEY` (32+ random bytes) to `.env` and remove the fallback in `app/core/jwt_helper.py`.
- [ ] Add rate limiting to `/auth/`, `/user/signup`, and `/chat/`.
- [ ] Restrict CORS origins via environment variable instead of hardcoded `localhost:5500`.
- [ ] Replace hardcoded `http://127.0.0.1:8000` across 6 JS files with a single configurable `API_BASE_URL`.
- [ ] Consider `HttpOnly` cookies instead of `localStorage` for JWT storage in production.
- [ ] Enforce password complexity rules on the backend (currently frontend-only on signup).
- [ ] Replace synthetic 18-row ML training data (`train_data.csv`: 12 rows, `test_data.csv`: 6 rows) with sufficient real/diverse history before relying on forecast accuracy.
- [ ] Verify PostgreSQL unique constraints & indexes (`categories(user_id, lower(name))`, `expense(user_id, created_at)`).
- [ ] Remove duplicate/legacy `POST /user/login` endpoint.
- [ ] Add `pytest` tests for auth, user isolation (IDOR checks), category protection, expense CRUD, and chat deletion confirmation.
