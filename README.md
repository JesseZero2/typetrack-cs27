# 1. TypeTrack — CS-27

**Typing Speed and Accuracy Trainer**

ELEC4 Python Case Study Project  
Pangasinan State University  
BSIT IV — First Semester, SY 2026–2027  
Instructor: Carl Gustaf Patrik B. Ferrer  
Case Study: CS-27 — Typing Speed and Accuracy Trainer  
Reported Render URL: https://typetrack-cs27.onrender.com (runtime and deployed commit unverified)<br>
Local URL: `http://127.0.0.1:8000`

![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![Flask](https://img.shields.io/badge/Framework-Flask-green)
![Tests](https://img.shields.io/badge/Batch_3_full_suite-395_passed-brightgreen)
![Status](https://img.shields.io/badge/Status-In%20Development-yellow)

TypeTrack is a Python-based web application designed to help students improve typing speed and accuracy through practice exercises, timed tests, error analysis, progress tracking, and class leaderboards.

**Development checkpoint: December 4, 2026.** The backend foundation is implemented and locally tested (commit `978fdcd`). The full application is not yet complete. Planned features below follow the CS-27 System Design Blueprint v1.0, subject to group approval.

**Current finalization evidence (December 11):** Batch 3's full suite passed 395
tests. Batch 4 adds formatting, architecture/pipeline visualization and Python
frontend test-runner compliance, with 120 distinct focused tests passed. The full
412-test inventory has not been rerun. See [Batch 4 verification](docs/batch4-verification.md)
for scope, remaining browser checks and unverified production configuration.
The December 4 notes below retain historical foundation context.

## 2. Problem Statement, Objectives, and Intended Users

### Problem Statement
Many IT and computing students struggle to maintain both high typing speed (WPM) and accuracy when writing code or technical documentation under time pressure. TypeTrack aims to offer structured error diagnostics, classroom-level progress tracking, and vocabulary support for academic practice.

### Objectives
- Provide timed practice with curated passages (30, 60 or 120 seconds), plus comparable 60-second ranked tests.
- Compute server-side corrected WPM, keystroke accuracy and character error counts through a six-stage Python pipeline.
- Store and visualize individual progress trends, weak-key analytics and class leaderboards.
- Expose a REST-style API backed by SQLite locally and proposed PostgreSQL in production, with role-based access.

### Intended Users
- **Students (`student`):** Take timed tests, review character errors, look up unfamiliar words and track personal progress.
- **Instructors (`instructor`):** Manage classrooms and practice passages, monitor class performance and export authorized reports.

## 3. Features and Screenshots

### Development status
- [x] Requirements analysis and design baseline drafted
- [x] Flask foundation, nine database tables and migrations
- [x] Student registration, login/logout and instructor CLI provisioning
- [x] Role and ownership authorization; CSRF protection
- [x] Classroom creation, enrollment and member listing
- [x] Practice text CRUD, filtering, pagination and benchmark protection
- [x] Initial sample data, idempotent seeding and verification
- [x] Local authentication rate limiting and production configuration tests
- [x] Foundation automated tests (115 passed)
- [ ] Typing engine, real processing pipeline and dictionary integration
- [ ] Progress dashboard, charts, reports and class leaderboards
- [ ] Frontend, `/pipeline`, `/architecture` and `/compare` pages
- [ ] Full historical fixture seed, integration tests, reviewed PRs and deployment
- [ ] Presentation and defense

### Development evidence
| Feature | Screenshot |
|---|---|
| Database tables | [03_database_tables.png](docs/screenshots/03_database_tables.png) |
| Registration | [07_registered_student.png](docs/screenshots/07_registered_student.png) |
| Instructor provisioning | [16_instructor_account_created.png](docs/screenshots/16_instructor_account_created.png) |
| Classroom creation | [18_instructor_classroom_created.png](docs/screenshots/18_instructor_classroom_created.png) |
| Student enrollment | [19_live_student_enrollment.png](docs/screenshots/19_live_student_enrollment.png) |
| Classroom security | [20_live_classroom_security.png](docs/screenshots/20_live_classroom_security.png) |
| Passage creation | [22_practice_text_created.png](docs/screenshots/22_practice_text_created.png) |
| Passage modification | [23_practice_text_updated.png](docs/screenshots/23_practice_text_updated.png) |
| Passage authorization | [24_practice_text_security.png](docs/screenshots/24_practice_text_security.png) |
| Passage deletion | [25_practice_text_deleted.png](docs/screenshots/25_practice_text_deleted.png) |
| Fixed benchmarks | [26_fixed_benchmark_passages.png](docs/screenshots/26_fixed_benchmark_passages.png) |
| Seed verification | [27_seed_verification.png](docs/screenshots/27_seed_verification.png) |
| Security tests | [28_security_test_results.png](docs/screenshots/28_security_test_results.png) |
| Final foundation tests | [29_final_backend_test_results.png](docs/screenshots/29_final_backend_test_results.png) |
| Typing test workspace, dashboard, pipeline | Pending screenshots |

All current development evidence is in [docs/screenshots/](docs/screenshots/). These are backend development screenshots, not evidence of a completed graphical interface.

## 4. Tech Stack

| Layer | Technology | Status |
|---|---|---|
| Language and runtime | Python 3.11+ target; development uses 3.13.15 | Local verified |
| Web framework | Flask 3.1.3 | Implemented |
| Database | SQLite / proposed PostgreSQL | SQLite verified; PostgreSQL pending |
| ORM and migrations | Flask-SQLAlchemy 3.1.1, SQLAlchemy 2.1.9, Flask-Migrate 4.1.0, Alembic | Implemented |
| Authentication and security | Flask-Login, Flask-WTF, Werkzeug | Implemented foundation |
| Frontend | HTML5, CSS3, vanilla JavaScript, Jinja, Mermaid | Planned |
| Data visualization | Matplotlib | Planned |
| Testing | Python unittest and unittest.mock | Implemented foundation |
| External API | Free Dictionary API | Planned integration |
| Hosting | Render / Gunicorn and Neon PostgreSQL | Proposed; not deployed |

The installed package versions are recorded in [requirements.txt](requirements.txt). Run `python -m pip list` to inspect the environment. `mini-racer==0.14.1` is the test-only embedded JavaScript runtime used by Python unittest in place of Node.js; backend processing remains Python. The pinned packages were tested in the developer's environment; compatibility with every Python 3.11+ version and a fresh clone has not yet been independently verified. Production drivers and server packages are pending integration.

## 5. System Architecture

The live local route `/architecture` and standalone
[docs/architecture.html](docs/architecture.html) use one canonical HTML document.
It includes role/ownership boundaries, actual modules/tables, numbered workflows,
status legend, light/dark modes and phone layout. Local evidence does not prove
production operation. The reported Render URL is
[typetrack-cs27.onrender.com](https://typetrack-cs27.onrender.com); runtime,
production commit, sample counts and persistence remain unverified.

```mermaid
flowchart TB
    U["Users: Student and Instructor"] -->|HTTP locally / HTTPS in production| H["Flask locally; reported Render deployment unverified"]
    H --> FE["Jinja2 pages, HTML/CSS, browser ES modules"]
    FE -->|Same-origin JSON / session / CSRF; PNG and CSV| BE["Flask routes and Python services"]
    BE --> P["Six-stage Python PipelineRunner"]
    BE -->|SQLAlchemy queries| DB[("SQLite locally; PostgreSQL required in production mode")]
    P -->|Atomic result storage and logs| DB
    BE -->|HTTPS request, timeout, cache| EXT["Free Dictionary API"]
```

`classes.instructor_id` owns a class; `class_memberships` enrolls students.
`practice_texts.created_by` owns a passage. Active passages are a shared catalog,
not classroom assignments. Attempts optionally attach an authorized class;
class reports are owner-only and leaderboard access requires ownership or
membership. No classroom-passage assignment table or LMS scheduling is added.
Benchmarks are protected and ranked comparisons use immutable snapshots.

Member 3 reports setting only SECRET_KEY and DEMO_PASSWORD on Render. If
APP_ENV/DATABASE_URL are absent, `config.py` defaults to development and SQLite;
that production configuration is plausible but unverified. No deployment setting
was changed. Repository: [JesseZero2/typetrack-cs27](https://github.com/JesseZero2/typetrack-cs27).

## 6. Processing Pipeline

Implemented by the existing six `PipelineStage` subclasses and
`pipeline/run.py::PipelineRunner`. The same flowchart is in
[docs/pipeline.md](docs/pipeline.md); `/pipeline`, labeled
**Pipeline / Diagnostics**, displays the diagram and the latest authorized stored
run with actual stage status, counts, errors, runtime and timestamps.

```mermaid
flowchart LR
    A["1 Acquire: authorized submission"] --> B["2 Validate: types, sequence, timing"]
    B -->|valid| C["3 Clean: replay events and backspaces"]
    C --> D["4 Process: Python scores and eligibility"]
    D --> E["5 Store: atomic result and character errors"]
    E --> F["6 Serve: persisted JSON"]
    F --> G["Results, progress, PNG charts and class reports"]
    A -->|failure| X["Failed run and controlled error log"]
    B -->|invalid| X
    C -->|invalid stream| X
    D -->|failure| X
    E -->|failure and rollback| X
    F -->|failure after possible Store commit| X
    X --> Y["Stop; log later stages as skipped"]
    Q["Separate dictionary lookup"] --> K["Dictionary cache"]
    K -->|cache miss| API["Free Dictionary API over HTTPS"]
```

| Stage / module | Input | Output |
|---|---|---|
| Acquire - `pipeline/acquire.py` | Actor, request/fixture, attempt ID | Authorized context and immutable target |
| Validate - `pipeline/validate.py` | Context and event payload | Validated sequence, timing and boundaries, or a controlled error |
| Clean - `pipeline/clean.py` | Validated events | Replayed buffer, counts and grouped substitution errors; scored spaces preserved |
| Process - `pipeline/process.py` | Replay and elapsed time | WPM, accuracy and ranked eligibility calculated in Python |
| Store - `pipeline/store.py` | Scores and replay | Atomic completed result and grouped character errors |
| Serve - `pipeline/serve.py` | Persisted result | Safe result JSON used by the UI |

Failures stop the run; later stages are logged as skipped. Malformed streams are
rejected in full, never truncated into a successful result. Store failures roll
back results; a Serve failure can occur after Store committed, so the client
checks stored results before an explicit retry. Processing error counts differ
from incorrect typing keystrokes. Dictionary lookup is a separate cached API
branch, not a required scoring stage. There is no ML Model stage.

## 7. Course Topics Map

| Syllabus topic | Current code evidence |
|---|---|
| Basic elements, variables, data types, arithmetic | `scripts/seed.py` — `seed_memberships()` |
| Strings, selection and loops | `services/text_service.py` — `validate_text()`; `scripts/seed.py` — `seed_users()` |
| Lists, tuples and dictionaries | `scripts/seed.py` — `TOPICS`, `PASSAGE_TEMPLATES`; `routes/auth.py` — rate-limit buckets |
| Functions, modules and sets | `services/text_service.py` — `DIFFICULTIES`, `list_texts()`; `models/`, `routes/`, `services/` |
| Exceptions | `exceptions.py` — `ApiError`; `routes/auth.py` — `register_auth()` |
| OOP and inheritance | `models/user.py` — `User`; `models/practice_text.py` — `PracticeText`, `archive()`; SQLAlchemy model inheritance |
| Testing | `tests/` — unittest test cases |
| Git and GitHub | Feature branches, meaningful commits and planned reviewed PRs |

Full syllabus coverage is pending. File I/O, recursive report aggregation, course-specific protected/private attributes and polymorphic pipeline stages must be mapped to actual implemented functions, not merely proposed filenames. The final group must review all syllabus items against the instructor guide.

## 8. RESTful API

Current API base: `/api`. The table describes implemented endpoints; request/response examples show shapes and illustrative values, not additional live test evidence. JSON error format: `{"error":"message","code":"stable_code"}`.

| Method | Path | Request example | Success response example | Role |
|---|---|---|---|---|
| GET | `/api/health` | — | 200 `{"status":"ok","database":"connected"}` | Public |
| GET | `/api/auth/csrf` | — | 200 `{"csrf_token":"..."}` | Public |
| POST | `/api/users` | `{"full_name":"Demo Student","email":"demo@example.com","password":"<private>"}` | 201 `{"id":1,"full_name":"Demo Student","role":"student"}` | Public, student only |
| POST | `/api/auth/login` | `{"email":"demo@example.com","password":"<private>"}` | 200 `{"id":1,"full_name":"Demo Student","role":"student"}` | Public |
| POST | `/api/auth/logout` | `{}` | 204 empty | Authenticated |
| GET | `/api/me` | — | 200 `{"id":1,"full_name":"Demo Student","role":"student"}` | Authenticated |
| GET | `/api/classes` | — | 200 paginated `items` containing authorized classes | Authenticated |
| POST | `/api/classes` | `{"class_name":"Typing Class","section":"DEMO"}` | 201 class ID, name, section and private join code | Instructor |
| POST | `/api/class-memberships` | `{"join_code":"<private>"}` | 201 `{"id":61,"class_id":21,"student_id":1}` | Student |
| GET | `/api/classes/{id}/members` | — | 200 paginated `items` with student_id and full_name | Class owner |
| GET | `/api/practice-texts` | Query: `difficulty=beginner` | 200 paginated passage summaries | Authenticated |
| GET | `/api/practice-texts/{id}` | — | 200 id, title, content, difficulty, active and benchmark flags | Authorized user |
| POST | `/api/practice-texts` | `{"title":"Practice","content":"Regular typing practice improves accuracy.","difficulty":"beginner"}` | 201 passage summary and Location header | Instructor |
| PUT | `/api/practice-texts/{id}` | Same full fields as POST | 200 updated passage with content | Owner of non-benchmark |
| DELETE | `/api/practice-texts/{id}` | No body | 204 unused text deleted, or 200 `{"id":31,"is_active":false}` if referenced | Owner of non-benchmark |

- Use `Content-Type: application/json` for POST/PUT and `X-CSRFToken` on state-changing requests. Obtain a fresh CSRF token after login and keep the session cookie.
- Pagination returns `items`, `page`, `per_page`, `total`; defaults are 1 and 20, maximum page size 100.
- Practice text filters: `difficulty=beginner|intermediate|advanced`, `mode=practice|ranked`, `scope=all|owned` (owned for instructors; not combined with ranked). The ranked list contains active benchmarks.
- Expected errors include 400 invalid input/CSRF, 401 unauthenticated, 403 forbidden, 404 missing/inaccessible, 409 conflict, 413 oversized request, 415 incorrect content type, 429 throttled, and 503 database unavailable.
- Student progress, charts and class analytics/report contracts are documented below. Completed attempts must not be exposed to arbitrary user deletion.

### Student progress API (integrated endpoint)

`GET /api/me/progress` requires an authenticated, active student. Identity comes
only from the session; student IDs and all other unknown parameters are rejected.
Responses include `Cache-Control: no-store`. Errors use `{"error":"message","code":"stable_code"}`:
401 for missing/inactive authentication, 403 for instructors, 400 for invalid
queries, and 503 for database failures.

Optional filters: `mode=practice|ranked`,
`difficulty=beginner|intermediate|advanced`, and `from`/`to` as `YYYY-MM-DD`.
Dates apply to completion timestamps in UTC, including the entire `to` day
through `23:59:59.999999`; years 0001–9999 are supported without next-day overflow.
Omit unused filters. Duplicate parameters, invalid dates, reversed ranges and
empty filter values are rejected. Pagination uses positive ASCII decimal integers
without signs or leading zeroes: `page=1` by default (maximum 1000000),
`per_page=20` by default (maximum 100).

Example: `/api/me/progress?mode=practice&from=2026-12-01&to=2026-12-31&page=1&per_page=20`.

```json
{
  "summary": {
    "best_wpm": null,
    "average_accuracy": null,
    "total_attempts": 0,
    "wpm_change": null
  },
  "history": [],
  "pagination": {
    "page": 1, "per_page": 20, "total": 0,
    "total_pages": 0, "has_next": false, "has_prev": false
  }
}
```

Only the student's completed attempts contribute. Summary values cover the full
filtered set: best WPM is the maximum stored WPM; average accuracy is the
arithmetic mean of stored accuracies; total attempts is the count; WPM change is
latest minus earliest stored WPM, with attempt ID breaking timestamp ties.
Unavailable metrics are null, including WPM change with fewer than two results.
History is ordered by completion timestamp descending, then ID descending.
Each item contains `id`, UTC ISO `completed_at`, `mode`, `difficulty` (the saved
difficulty snapshot), numeric `wpm`/`accuracy`, and boolean `rank_eligible`/`is_demo`.
Out-of-range pages return empty history with the full summary and total preserved;
`has_prev` means `page > 1`, and `has_next` means `page < total_pages`.

This read-only endpoint supplies the existing student dashboard and progress
history. PNG charts and class analytics/report endpoints are described below. No schema,
scoring, ranking eligibility or pipeline rules are changed by progress queries.

### Analytics and reporting API (consolidated Batch 2)

The application now registers **29 REST operations under `/api`**, counting each
method/path pair and excluding automatic HEAD/OPTIONS, UI pages and static assets.
All seven resources below are GET requests with no request body. Every response
uses `Cache-Control: no-store`; JSON errors retain `error` and `code` fields.
Missing/inactive sessions receive 401, wrong roles 403, inaccessible classes 404,
invalid queries 400, and database failures before streaming begins 503.

| Method | Path | Description / query | Successful response | Required role |
|---|---|---|---|---|
| GET | `/api/me/charts/wpm.png` | Chronological WPM; progress filters without pagination | 200 `image/png` | Active student, own data |
| GET | `/api/me/charts/accuracy.png` | Chronological accuracy; same filters | 200 `image/png` | Active student, own data |
| GET | `/api/me/charts/errors.png` | Incorrect keystrokes per attempt; same filters | 200 `image/png` | Active student, own data |
| GET | `/api/classes/{id}/leaderboard` | `difficulty`, default `beginner` | 200 `{"benchmark":{...},"leaderboard":[]}` | Class owner or enrolled student |
| GET | `/api/classes/{id}/statistics` | Optional `difficulty` | 200 `{"summary":{...},"students":[]}` | Class owner |
| GET | `/api/classes/{id}/attempts` | Optional `student_id`, `difficulty`, `page`, `per_page` | 200 `{"attempts":[],"pagination":{...}}` | Class owner |
| GET | `/api/classes/{id}/report.csv` | Optional `student_id`, `difficulty`; all matching rows | 200 `text/csv`, attachment | Class owner |

Charts reuse progress `mode`, `difficulty`, `from`, and `to` semantics. They show
the latest **1000** matching completed attempts in chronological timestamp/ID
order, with labeled UTC completion times and metric units. Errors use the stored
`incorrect_chars` count, including corrected mistakes, **not grouped-error row
counts**. An empty matching dataset produces a valid labeled PNG. Rendering uses
800×400 in-memory Agg figures, a process-local rendering lock, and no pyplot or
public chart files. Chart pagination and student IDs are rejected.

Leaderboard results match exactly one active benchmark for the requested
difficulty. Missing benchmarks return 404 `benchmark_not_found`; multiple active
benchmarks return 409 `benchmark_ambiguous`. Candidates must be completed,
rank-eligible ranked attempts with the same benchmark key/revision, difficulty
snapshot and current pipeline scoring version, with a full 60-second duration.
One best attempt per student is selected by WPM descending, accuracy descending,
completion time ascending, then ID ascending. The same ordering assigns unique
sequential ranks. Rows contain `rank`, `student_id`, `full_name`, numeric `wpm`
and `accuracy`, and boolean `is_demo`. Benchmark metadata contains `benchmark_key`,
`benchmark_revision`, `difficulty`, `scoring_version`, and `duration_seconds`.
Stored eligible historical results remain candidates after membership changes;
only the owner or a currently enrolled student may retrieve the leaderboard.

Statistics summary fields are `student_count`, `attempt_count`, `mean_wpm`,
`mean_accuracy`, `wpm_variance`, and `accuracy_variance`. Means weight actual
completed attempts equally across both modes. Population variance is
`sum((value - mean)^2) / count`, accumulated with Decimal Welford updates in
Python rather than a database-specific variance function. No observations gives
null means/variances; one observation gives zero variance. Each student row has
`student_id`, `full_name`, `attempt_count`, `mean_wpm`, `mean_accuracy`, `is_demo`.
`student_count` counts current student memberships, including students without
results. Per-student rows include that roster plus historical contributors;
membership removal or account deactivation does not erase class-associated
history. Inactive historical accounts are included in statistics and reports.
Difficulty filtering does not remove zero-attempt students from the roster.

Attempt history uses the progress pagination contract/defaults/limits and sorts
by completion time descending, then ID descending. Both history and CSV apply
the same authorized class boundary, completed status, student and difficulty
filters. Student filtering never includes that student's other classes or
unassociated practice attempts. IDs must be positive ASCII decimal integers up
to 2147483647. Unknown/duplicate keys, empty filters, and unsafe integers are
rejected; CSV rejects pagination instead of silently exporting a partial page.

History rows and CSV columns are `id`, `student_id`, `full_name`, `completed_at`,
`mode`, `difficulty`, `wpm`, `accuracy`, `rank_eligible`, `is_demo`, `benchmark_key`,
`benchmark_revision`, `scoring_version`. Times are UTC ISO; JSON scores are
numbers and flags are booleans. Demo markers include either account or attempt
demo status. CSV exports all filtered rows as UTF-8, uses standard CSV quoting,
and prefixes spreadsheet formula/control-leading text with an apostrophe.
It streams database rows in batches of 500 and releases the cursor on completion
or early close. No emails, passwords, event streams or typed text are exported.

SQLite behavior is covered by focused unittest tests; PostgreSQL runtime and
hosted/browser integration remain unverified. Existing schemas and processing
semantics are preserved. Matplotlib and its required dependencies are pinned in
`requirements.txt` to the versions installed in the existing Python 3.13 environment.

## 9. External APIs

| API | Link | Purpose | API key |
|---|---|---|---|
| Free Dictionary API | https://dictionaryapi.dev/ | Word definitions for typing-related learning | No key planned; provider usage to be verified |

Status: pending Member 2 implementation. The `dictionary_cache` database model exists. Timeout, normalization, caching, throttling and graceful fallback need implementation and tests. ZenQuotes is not included in Blueprint v1.0's selected scope and would require group agreement before adding it. Payments: not applicable.

## 10. Installation and Run (Local)

Windows PowerShell, from a fresh clone:

```powershell
git clone https://github.com/JesseZero2/typetrack-cs27.git
cd typetrack-cs27
# Until the foundation PR is merged:
git switch feature/project-foundation
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip list
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
```

Put the generated random value in `SECRET_KEY` in the private `.env` file. Leave `APP_ENV=development` and `DATABASE_URL` blank for local SQLite. Choose a private demo password of 12–128 characters or enter it interactively when seeding. Do not overwrite an existing `.env` when updating a clone.

```powershell
python -m flask --app app db upgrade
python -m scripts.seed
python -m scripts.verify_seed
python -m unittest discover -s tests -v
python -m flask --app app run --port 8000
```

Open http://127.0.0.1:8000 and http://127.0.0.1:8000/api/health. Flask serves the integrated UI and REST API. Stop it with Ctrl+C. Existing pipeline CLI usage and offline maintenance protections are documented in [docs/pipeline.md](docs/pipeline.md).

## 11. Environment Variables

See [.env.example](.env.example). Store actual values privately.

| Variable | Purpose / local default |
|---|---|
| `APP_ENV` | `development`; use `production` only with appropriate hosting |
| `SECRET_KEY` | Required private random Flask session signing secret |
| `DATABASE_URL` | Empty for local SQLite (`sqlite:///typing_trainer.db`, in Flask instance directory); production requires PostgreSQL |
| `DEMO_PASSWORD` | Private seed-account password; blank prompts interactively in local development |
| `DICTIONARY_API_BASE_URL` | `https://api.dictionaryapi.dev/api/v2/entries/en` |

Do not commit `.env`, private database files, real passwords, join codes or session tokens. Existing seed account passwords are not replaced by reseeding.

## 12. Database Schema and Sample Data

### Database schema (nine tables)

```mermaid
erDiagram
    USERS ||--o{ CLASSES : owns
    USERS ||--o{ CLASS_MEMBERSHIPS : enrolls
    CLASSES ||--o{ CLASS_MEMBERSHIPS : includes
    USERS ||--o{ PRACTICE_TEXTS : creates
    USERS ||--o{ TYPING_ATTEMPTS : performs
    CLASSES o|--o{ TYPING_ATTEMPTS : associates
    PRACTICE_TEXTS ||--o{ TYPING_ATTEMPTS : references
    TYPING_ATTEMPTS ||--o{ CHARACTER_ERRORS : records
    USERS o|--o{ PIPELINE_RUNS : initiates
    TYPING_ATTEMPTS o|--o{ PIPELINE_RUNS : associates
    PIPELINE_RUNS ||--o{ PIPELINE_STAGE_LOGS : contains
    DICTIONARY_CACHE {
        string word PK
    }
```

Simplified logical ERD based on Blueprint v1.0, pages 9–12: not a full column-level schema. Models and migrations are the physical schema source of truth. Review the full ERD during integration.

| Table | Purpose | Verified foundation seed count |
|---|---|---:|
| `users` | Student and instructor accounts | 20 students + 20 instructors |
| `classes` | Instructor-owned classrooms | 20 |
| `class_memberships` | Enrollments | 60 |
| `practice_texts` | Passages and fixed benchmarks | 30 |
| `typing_attempts` | Assessments and immutable snapshots | Historical fixtures pending |
| `character_errors` | Expected/actual character counts | Historical fixtures pending |
| `pipeline_runs` | Pipeline execution records | Real fixture runs pending |
| `pipeline_stage_logs` | Per-stage evidence | Real fixture logs pending |
| `dictionary_cache` | Dictionary responses | Real lookups pending |

Counts describe the fictional seed subset, not all local records. Separate manually created demo users/classes may exist. Group historical data must be generated through the working engine, not invented database rows. Blueprint targets: 120 completed fixture attempts, at least 240 grouped error rows, 120 real pipeline runs and 720 stage logs. The dictionary cache is populated only through real lookups.

### Fixed benchmarks (included in the 30 passages)

| Difficulty | Key | Revision |
|---|---|---:|
| Beginner | `cs27-beginner` | 1 |
| Intermediate | `cs27-intermediate` | 1 |
| Advanced | `cs27-advanced` | 1 |

### Seed and test accounts

```powershell
python -m scripts.seed
python -m scripts.verify_seed
python -m scripts.provision_instructor
```

| Role | Example fictional seed account | Password |
|---|---|---|
| Student | `seed.student01@example.com` | Configured when seeding; shared privately |
| Instructor | `seed.instructor01@example.com` | Configured when seeding; shared privately |

Public registration cannot create instructors. Authorized maintainers use the provisioning CLI. Seed accounts are fictional and passwords are hashed. No actual passwords in this README.

## 13. Testing

```powershell
python -m unittest discover -s tests -v
python -m scripts.verify_seed
```

Verified December 4, 2026 at backend commit `978fdcd`:

- 115 automated tests passed, no failures or errors, in 94.113 seconds.
- 20/20 foundation seed verification checks passed.
- Local live authentication, classroom and practice text workflows exercised.
- Tests cover model constraints, registration, sessions, roles, ownership, CRUD, archiving, seeding, benchmark metadata, CSRF and authentication throttling/configuration.

![Final backend tests](docs/screenshots/29_final_backend_test_results.png)

See [test-results.txt](docs/test-results.txt) for the latest isolated regression output. Batch 3 adds focused frontend contract checks and disposable student/instructor API workflows; [frontend verification](docs/frontend-verification.md) records their boundaries and exact manual browser steps. Actual browser execution was blocked by the available computer-use permissions. Live external-provider, visual browser, and hosted PostgreSQL persistence verification remain separate from these tests. Configuration tests do not prove a live HTTPS/PostgreSQL deployment.

## 14. Deployment

Reported deployment: [typetrack-cs27.onrender.com](https://typetrack-cs27.onrender.com). Render access, deployed commit, runtime environment, database and persistence are unverified. Member 3 reports configuring only SECRET_KEY and DEMO_PASSWORD; without APP_ENV/DATABASE_URL, config.py defaults to development mode and SQLite. PostgreSQL is required in production mode, but no PostgreSQL deployment/runtime is claimed. The following deployment steps remain proposals pending verification.

- Planned build: install pinned dependencies, including the future production driver and Gunicorn.
- Planned start: apply migrations, run controlled repeatable seed, and serve the Flask application factory (e.g. `gunicorn 'app:create_app()'`). Final command and dependencies require testing.
- Set production environment and secrets privately; use HTTPS and a TLS database connection. Secure session cookies are configured for production.
- Authentication throttling is currently in-memory, per process and per IP (20 login and 10 registration requests per 60 seconds). Shared rate-limit storage and trusted proxy setup require review if appropriate for hosting.
- Free-tier sleep, quotas and local storage durability are not yet verified in this deployment. Record observed limits and restart persistence during integration.

Do not deploy with debug mode, local SQLite as persistent production storage, or public real credentials. Actual online verification and final deployment commands remain pending.

## 15. AI Slop vs. Engineered Comparison

The original comparison structure is retained below as an **evaluation plan**, not measured results. Preserve the actual unreviewed baseline before implementing improvements; compare the same UI and feature using matched screenshots and tests.

| Criterion | Baseline to inspect | Engineered target / evidence |
|---|---|---|
| Code structure | Monolithic or duplicated code | Modular models, routes, services, pipeline, templates and tests |
| Readability | Generic names or duplicated blocks | Clear names, docstrings and shared helpers |
| Validation | Unvalidated client input | Dedicated validation and rejected invalid cases |
| Error handling | Unhandled failures | Consistent JSON errors and friendly UI states |
| Security | Unsafe secret handling or queries | Private configuration, password hashes and authorized ORM operations |
| Accessibility | Labels, contrast and keyboard issues | Semantic HTML, labels, keyboard navigation |
| Responsiveness | Fixed-width layout | Desktop and mobile comparison |
| Performance | Repeated external calls | Cache and bounded network requests |
| Tests | Actual baseline test outcomes | Engineered test outcomes on matched cases |
| Documentation | Actual baseline documentation | Complete README and architecture page |

Actual baseline preservation, screenshots, measured comparison and `/compare` are pending. No invented before/after evidence.

## 16. AI Usage Disclosure

- ChatGPT assisted Member 1 with planning, code generation/guidance, debugging, test design, code review and documentation.
- The developer executed the local application and tests, collected screenshots, and managed Git commits.
- All members should review, test and understand contributed code. Add the actual AI tools and purposes used by Members 2 and 3 before final submission; do not list unconfirmed tools as used.

## 17. Contributors

| Name | GitHub username | Role |
|---|---|---|
| Member 1 — official name to confirm | [@JesseZero2](https://github.com/JesseZero2) | Backend/database foundation, auth, migrations, seeding and CRUD; deployment coordination |
| Member 2 — name to confirm | Username to confirm | Typing/scoring engine, pipeline, character error analysis, dictionary integration and tests |
| Jake Bernal | [@JakeBernal](https://github.com/JakeBernal) | Frontend UI/UX, architecture, analytics and testing/integration |

Member 1 branch: `feature/project-foundation`. Each member must use their own account, make meaningful commits, open their own PR and review another member's PR. Confirm official roster and workstream allocations before final submission.

This README combines Jake's documentation draft (main commit `ea9dfa7`) with verified backend evidence and the group design baseline. Remaining planned sections must be updated as implementation and integration evidence becomes available.
