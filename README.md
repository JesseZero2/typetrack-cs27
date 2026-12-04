# TypeTrack — CS-27

## Typing Speed and Accuracy Trainer

ELEC4 Python Case Study Project  
Pangasinan State University  
BSIT IV — First Semester, SY 2026-2027  
Instructor: Carl Gustaf Patrik B. Ferrer  
Case Study: CS-27 — Typing Speed and Accuracy Trainer  
Live URL: `https://typetrack-cs27.onrender.com` *(to be updated upon deployment)*

![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![Flask](https://img.shields.io/badge/Framework-Flask-green)
![Tests](https://img.shields.io/badge/Tests-unittest-brightgreen)
![Status](https://img.shields.io/badge/Status-In%20Development-yellow)

## Project Overview

TypeTrack is a Python-based web application designed to help
students improve their typing speed and accuracy through
practice exercises, timed tests, error analysis, progress
tracking, and class leaderboards.

## Development Status

- [x] Requirements analysis
- [x] Preliminary system plan
- [x] System design blueprint
- [ ] Project foundation and database
- [ ] Python typing engine and pipeline
- [ ] REST API and external integration
- [ ] Frontend and UI/UX
- [ ] Testing and quality assurance
- [ ] Deployment and documentation
- [ ] Presentation and defense

---

## 1. Problem Statement, Objectives, and Intended Users

### Problem Statement
Many IT and computing students struggle to maintain both high typing speed (WPM) and high accuracy when writing code or technical documentation under time pressure. Existing free typing sites often lack structured error diagnostics, classroom-level progress tracking, and vocabulary/passage integration tailored to academic practice.

### Objectives
- Provide timed and untimed typing practice sessions using curated passages and external quote/dictionary APIs.
- Compute accurate typing metrics (gross WPM, net WPM, accuracy percentage, and character/keystroke error breakdowns) through a multi-stage Python data processing pipeline.
- Store and visualize individual progress trends, weak-key analytics, and class leaderboards.
- Expose a clean RESTful API backed by SQLite (local) / PostgreSQL (production) with role-based access for students and instructors.

### Intended Users
- **Students (`student`):** Take timed typing tests, review per-character error analysis, look up unfamiliar words, and track personal WPM/accuracy history.
- **Instructors (`instructor`):** Manage practice passages, monitor class-wide typing metrics, view student progress, and export performance summaries.

---

## 2. Features

- **Timed Typing Tests & Practice Modes:** 30s, 60s, and 120s tests plus custom passage practice.
- **Real-Time Metrics & Error Analysis:** Calculates Gross WPM, Net WPM, Accuracy %, and identifies most frequently mistyped characters/words.
- **Vocabulary Lookup & Practice Passages:** Integrates Free Dictionary API for word definitions/phonetics and ZenQuotes for fresh practice passages.
- **Progress Dashboard & Charts:** Visualizes WPM and accuracy trends over time using Matplotlib/charting endpoints.
- **Class Leaderboards:** Ranks student sessions by net WPM and accuracy.
- **Pipeline Monitor (`/pipeline`) & Architecture Page (`/architecture`):** Live view of the data processing pipeline stages and system architecture.
- **AI Slop vs. Engineered Comparison (`/compare`):** Side-by-side UI/UX and code quality comparison.

> *Screenshots will be added to `docs/screenshots/` as each module is completed.*

| Feature | Screenshot |
| :--- | :--- |
| Typing Test Workspace | `docs/screenshots/typing-test.png` *(pending)* |
| Student Progress Dashboard | `docs/screenshots/dashboard.png` *(pending)* |
| Pipeline & Analytics View | `docs/screenshots/pipeline.png` *(pending)* |

---

## 3. Tech Stack

### Planned Technology Stack

- Python 3.11 or newer
- Flask
- SQLAlchemy
- SQLite for local development
- PostgreSQL for proposed production deployment
- HTML, CSS, and JavaScript
- Matplotlib
- Python unittest
- Free Dictionary API

| Layer | Technology |
| :--- | :--- |
| **Language & Runtime** | Python 3.11+ |
| **Web Framework** | Flask |
| **Database** | SQLite (local development) / PostgreSQL (production) |
| **ORM / DB Access** | SQLAlchemy / `sqlite3` |
| **Frontend** | HTML5, CSS3, Vanilla JavaScript, Mermaid.js (CDN) |
| **Data & Visualization** | Matplotlib |
| **Testing** | Python built-in `unittest` + `unittest.mock` |
| **External APIs** | Free Dictionary API (`dictionaryapi.dev`), ZenQuotes API |
| **Hosting** | Render (or PythonAnywhere / Railway free tier) |

### Installed Python Modules (`pip list` / `pip freeze`)
*(To be updated with exact pinned versions from `pip freeze > requirements.txt` once the virtual environment is initialized.)*

```text
Flask
Flask-SQLAlchemy
SQLAlchemy
matplotlib
requests
python-dotenv
gunicorn
```

---

## 4. System Architecture

The full interactive System Architecture page is available in the repository at [`docs/architecture.html`](docs/architecture.html) and inside the running application at `/architecture`.

```mermaid
flowchart TB
    U["Users: Student & Instructor (Browser)"] -->|HTTPS / HTML & JSON| H["Hosting & Delivery (Render / Gunicorn)"]
    H --> FE["Frontend (Templates, CSS, JS, Mermaid)"]
    FE -->|REST API /api/*| BE["Backend (Flask App, Routes, Services, Pipeline)"]
    BE -->|SQL / ORM| DB[("Database (SQLite / PostgreSQL)")]
    BE -->|HTTPS GET / Cached| EXT["External APIs (Free Dictionary API, ZenQuotes)"]
```

---

## 5. Processing Pipeline

Every typing session submission and passage import passes through TypeTrack's ordered processing pipeline (`pipeline/run.py`):

```mermaid
flowchart LR
    A["1. Acquire: Typing submission + ZenQuotes / Dictionary API"] --> B["2. Validate: Types, required fields, bounds"]
    B -->|valid| C["3. Clean: Trim text, normalize whitespace, deduplicate"]
    B -->|invalid| X["Error Log (Custom Exceptions)"]
    C --> D["4. Process: Compute Gross/Net WPM, Accuracy, Error Map"]
    D --> E[("5. Store: SQLite / PostgreSQL + Pipeline Run Log")]
    E --> F["6. Serve & Visualize: REST API /api/sessions & Charts"]
```

| Stage | Module | Input | Output |
| :--- | :--- | :--- | :--- |
| **1. Acquire** | `pipeline/acquire.py` | Raw form/JSON submission, CSV passages, or ZenQuotes/Dictionary API response | Raw session/passage dictionaries |
| **2. Validate** | `pipeline/validate.py` | Raw dictionaries | Validated records (raises custom `ValidationError` / `InvalidSessionError` on bad types or out-of-range values) |
| **3. Clean** | `pipeline/clean.py` | Validated records | Normalized strings, unified timestamps, deduplicated entries using `set` |
| **4. Process** | `pipeline/process.py` | Cleaned session data | Computed Gross WPM, Net WPM, Accuracy %, and mistyped character counts |
| **5. Store** | `pipeline/store.py` | Processed domain objects | Persisted database rows + `pipeline_runs` log record |
| **6. Serve & Visualize** | `app.py` / `services/` | Stored database records | JSON API responses and Matplotlib/dashboard charts |

---

## 6. Course Topics Map

Each ELEC4 syllabus topic is implemented directly in working application code:

| Syllabus Topic | Where It Appears (File & Function / Class) |
| :--- | :--- |
| **Basic elements** (variables, data types, comments, arithmetic `+ - * / // % **`) | `pipeline/process.py` — `compute_typing_metrics()` (WPM, net WPM, accuracy calculations) |
| **Strings, numbers, selection (`if`/`elif`/`else`), loops (`for`/`while`, `break`/`continue`)** | `pipeline/validate.py` & `pipeline/clean.py` — `validate_session()`, `clean_passages()` |
| **Lists, tuples, dictionaries** | `services/analytics.py` — leaderboard records, key-error frequency maps, API payloads |
| **Functions, modules, sets** | `pipeline/` (one module per stage); `pipeline/clean.py` — `set` for duplicate passage/word checks |
| **Exceptions, file I/O, recursion** | `models/exceptions.py` (custom exceptions); `pipeline/acquire.py` (CSV/JSON I/O with `try/except/else/finally`); `services/analytics.py` — recursive streak/tree calculation |
| **OOP** (classes, objects, instance variables, methods, constructors, `_protected`, `__private`) | `models/user.py` (`User`), `models/session.py` (`TypingSession`), `models/passage.py` (`Passage`) |
| **Inheritance & polymorphism** | `pipeline/base.py` (`PipelineStage` base class) overridden by `AcquireStage`, `ValidateStage`, `CleanStage`, `ProcessStage`, `StoreStage` |
| **Git and GitHub** | Feature branches, pull requests, and commit history in this repository |

---

## 7. RESTful API

All endpoints return JSON and use a consistent error format: `{"error": "Descriptive error message"}`.

| Method | Path | Description | Request Body | Sample Response | Role |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/health` | Health check | — | `{"status": "ok"}` | Public |
| `POST` | `/api/auth/register` | Register a new user | `{"username": "jdoe", "password": "...", "role": "student"}` | `{"id": 21, "username": "jdoe", "role": "student"}` | Public |
| `POST` | `/api/auth/login` | Authenticate user | `{"username": "jdoe", "password": "..."}` | `{"message": "Logged in", "role": "student"}` | Public |
| `GET` | `/api/passages` | List practice passages | — | `[{"id": 1, "title": "Python Zen", "difficulty": "medium"}]` | Student / Instructor |
| `POST` | `/api/passages` | Create a new passage | `{"title": "...", "content": "...", "difficulty": "easy"}` | `{"id": 21, "title": "..."}` | Instructor |
| `GET` | `/api/sessions` | List typing sessions | — | `[{"id": 1, "wpm": 68.5, "accuracy": 96.4}]` | Student / Instructor |
| `POST` | `/api/sessions` | Submit a typing test result (runs pipeline) | `{"passage_id": 1, "typed_text": "...", "duration_sec": 60}` | `{"id": 21, "net_wpm": 64.0, "accuracy": 95.2}` | Student |
| `PUT` | `/api/passages/<id>` | Update a passage | `{"title": "Updated", "difficulty": "hard"}` | `{"id": 1, "title": "Updated"}` | Instructor |
| `DELETE` | `/api/sessions/<id>` | Delete a typing session | — | `204 No Content` | Student (owner) / Instructor |
| `GET` | `/api/dictionary/<word>` | Lookup word definition via external API | — | `{"word": "algorithm", "definition": "..."}` | Student / Instructor |
| `GET` | `/api/pipeline/runs` | View recent pipeline execution logs | — | `[{"stage": "process", "status": "done", "records_in": 1, "records_out": 1}]` | Student / Instructor |

---

## 8. External APIs

| API Name | Link | Purpose | API Key Required? |
| :--- | :--- | :--- | :--- |
| **Free Dictionary API** | https://dictionaryapi.dev/ | Fetch definitions, phonetics, and part-of-speech for unfamiliar words encountered during typing practice | No |
| **ZenQuotes API** | https://zenquotes.io/ | Fetch inspirational/literary quotes as dynamic typing practice passages | No |

- **Failure Handling & Caching:** All external API calls live in `services/` using `requests.get(..., timeout=5)` with `raise_for_status()` wrapped in `try/except requests.RequestException`. Responses are cached in memory/database to respect rate limits and return a friendly fallback message if the upstream API is unavailable.
- **Payments:** Not applicable (CS-27 does not collect payments).

---

## 9. Installation and Run (Local)

```bash
# 1. Clone the repository
git clone <repository-url>
cd typetrack-cs27

# 2. Create and activate virtual environment (Python 3.11+)
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# 3. Install dependencies and verify installed modules
pip install -r requirements.txt
pip list

# 4. Configure environment variables
cp .env.example .env

# 5. Seed the database with sample data
python -m scripts.seed

# 6. Run the processing pipeline manually (optional)
python -m pipeline.run

# 7. Run all unit tests
python -m unittest discover -s tests -v

# 8. Start the Flask development server
flask --app app run --debug
# (or: python app.py)
```

Open `http://127.0.0.1:5000` in your browser.

---

## 10. Environment Variables

Matches [`.env.example`](.env.example):

| Variable | Description | Example / Default |
| :--- | :--- | :--- |
| `SECRET_KEY` | Flask session signing secret | `change-me-in-production` |
| `DATABASE_URL` | SQLite or PostgreSQL connection URI | `sqlite:///instance/typetrack.db` |
| `DICTIONARY_API_BASE_URL` | Base URL for Free Dictionary API | `https://api.dictionaryapi.dev/api/v2/entries/en` |

> Never commit `.env` or real secrets to GitHub.

---

## 11. Database Setup and Sample Data

### Seed Command
```bash
python -m scripts.seed
```
Sample CSV passages are also stored in `data/raw/` (at least 20 rows). All user passwords are stored hashed.

### Sample Data Counts (Minimum 20 per Role & Main Table)

| Table / Role | Minimum Required | Planned Seed Count |
| :--- | :--- | :--- |
| Users — `student` | 20 | 20+ |
| Users — `instructor` | 20 | 20+ |
| `passages` | 20 | 20+ |
| `typing_sessions` | 20 | 20+ |
| `pipeline_runs` | 20 | 20+ |

### Test Login Accounts (Demo Only)
*(To be populated once `scripts/seed.py` is implemented.)*

| Role | Username | Password |
| :--- | :--- | :--- |
| Student | `student_demo` | *(see seed script)* |
| Instructor | `instructor_demo` | *(see seed script)* |

---

## 12. Testing

Run the full test suite using Python's built-in `unittest` module:

```bash
python -m unittest discover -s tests -v
```

### Coverage Plan
- **Pipeline stages:** Positive, negative, and boundary test cases for `acquire`, `validate`, `clean`, `process`, and `store`.
- **OOP & Inheritance:** Unit tests for domain models, protected/private attributes, and overridden `PipelineStage.run()` methods.
- **Custom Exceptions:** `assertRaises` checks for all custom exception classes.
- **REST API Endpoints:** `app.test_client()` tests verifying status codes (`200`, `201`, `204`, `400`, `401`, `404`) and JSON payloads.
- **External API Mocking:** `unittest.mock.patch` for Free Dictionary API and ZenQuotes calls (success and timeout/error fallback paths).

> *Test output (`docs/test-results.txt`) and screenshot will be added after implementation.*

---

## 13. Deployment

- **Platform:** Render (free tier) / PythonAnywhere
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `gunicorn app:app`
- **Environment:** Variables from `.env.example` configured in the hosting dashboard.
- **Free-Tier Notes:** Free web services sleep after inactivity (cold start ~30–60s) and have ephemeral local disks, so the app auto-seeds sample data on startup if the database is empty.

---

## 14. AI Slop vs. Engineered Comparison

| Criterion | AI Slop Version (`ai-slop/`) | Engineered Version (`main`) |
| :--- | :--- | :--- |
| **Code Structure** | Monolithic single-file script | Modular `models/`, `pipeline/`, `services/`, `templates/`, `tests/` |
| **Readability** | Generic names, duplicated blocks | PEP 8 naming, docstrings, shared helpers |
| **Validation** | Trust client JSON directly | Dedicated `ValidateStage` with custom exceptions |
| **Error Handling** | Unhandled 500 tracebacks | `try/except` with consistent JSON `{"error": ...}` and friendly UI states |
| **Security** | Hardcoded secrets / raw SQL strings | `.env` config, hashed passwords, parameterized queries |
| **Accessibility** | Low-contrast text, missing labels | Semantic HTML, ARIA labels, keyboard navigation |
| **Responsiveness** | Fixed-width desktop layout | Mobile-friendly responsive CSS |
| **Performance** | Uncached repeated external API calls | Cached dictionary/quote responses with 5s timeout |
| **Tests** | None | `unittest` suite with mocked external APIs |
| **Documentation** | None | Complete 17-section README, Mermaid diagrams, and `/architecture` page |

> *Before/after screenshots and test comparison results will be added to `/compare` and `docs/screenshots/`.*

---

## 15. AI Usage Disclosure

- **Tools Used:** *(List AI coding assistants and design skills used during development, e.g., Google Antigravity, Free Claude Code, UI/UX skills.)*
- **Purpose:** Boilerplate scaffolding, UI/UX critique and refinement, and documentation drafting. All generated code is reviewed, tested, and understood by every group member.

---

## 16. Contributors

To be updated with official group members.

| Name | GitHub Username | Role |
| :--- | :--- | :--- |
| Jake Bernal | [@JakeBernal](https://github.com/JakeBernal) | *Backend / Pipeline & Database (to be finalized)* |
| *Member 2* | `@username2` | *REST API & External API Integration* |
| *Member 3* | `@username3` | *Frontend UI/UX, Architecture & Testing* |
