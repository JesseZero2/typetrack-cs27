# 1. TypeTrack — CS-27

**Typing Speed and Accuracy Trainer** — timed practice, comparable ranked tests,
character-error analysis and classroom reporting, calculated in Python.

ELEC 4 Python Programming · Pangasinan State University · BSIT IV · SY 2026–2027.
Instructor: **Carl Gustaf Patrik B. Ferrer**. Defense: **December 12, 2026**.

Reported live URL: [typetrack-cs27.onrender.com](https://typetrack-cs27.onrender.com)
(runtime, deployed commit and production database unverified).
Repository: [JesseZero2/typetrack-cs27](https://github.com/JesseZero2/typetrack-cs27).
Local: `http://127.0.0.1:8000`.

![Python](https://img.shields.io/badge/Python-local_3.13.15-blue)
![Tests](https://img.shields.io/badge/Batch_3_full_suite-395_passed-brightgreen)

**December 12 finalization:** the typing engine, all 29 API operations, analytics,
charts, instructor reporting, architecture and live pipeline diagnostics are
implemented locally. Batch 3's full regression passed 395 tests; Batch 4 passed
120 distinct focused tests and collected 412 tests. Batch 5 focused evidence is
in [docs/batch5-verification.md](docs/batch5-verification.md). Jake’s specified frontend commit `c606583` is now locally integrated with the
verified functional corrections; Batch 6 full results are recorded below. The
merge is pending Jesse’s review/commit; nothing has been deployed here. No production functionality or complete academic readiness is implied.
AI baseline generation, matched screenshots and production verification remain pending.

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

## 3. Features with Screenshots

Implemented locally:

- Student registration, role-aware sessions, CSRF and ownership checks.
- Instructor classrooms, student enrollment and paginated rosters.
- Shared active practice passages; instructor-owned CRUD and protected benchmarks.
- Practice (30/60/120 seconds), ranked 60-second tests, backend scores and error analysis.
- Six-stage processing with persisted stage logs and failure handling.
- Student progress, filtered PNG charts, class rankings, statistics and CSV reports.
- Free Dictionary API lookup with bounded requests, normalization and caching.
- `/architecture`, `/pipeline` and `/compare` evidence pages.

Local automated evidence does not establish every visual/browser workflow.
Jake’s logo, keycap texture/model and start confirmation are integrated locally;
current visual identity and existing contributions are preserved. Actual browser
and production verification remain pending.

### Preserved development evidence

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
| Preserved pipeline execution image (commit `ba5aabe`) | [40_pipeline_execution.png](docs/screenshots/40_pipeline_execution.png) |
| Current integrated dashboard and matched comparison screenshots | Pending capture after UI integration |

All current development evidence is in [docs/screenshots/](docs/screenshots/). The original foundation screenshots are backend development evidence; the separately preserved pipeline image was added in commit `ba5aabe`. They do not establish complete current UI or production verification.


The preserved [pipeline execution image](docs/screenshots/40_pipeline_execution.png)
and [frontend verification](docs/frontend-verification.md) retain their own scope/date; it is not a new Batch 5 browser run. Matched desktop/phone
comparison screenshots and current integrated dashboard screenshots remain pending.

## 4. Tech Stack and Installed Python Modules

| Layer | Actual implementation | Verification boundary |
|---|---|---|
| Language | Python 3.13.15 locally; guide requires 3.11+ | Fresh Linux/Python compatibility pending |
| Web | Flask 3.1.3, Jinja2, REST JSON | Local unittest and isolated fixtures |
| Database | SQLAlchemy, SQLite locally; psycopg/PostgreSQL required by production mode | PostgreSQL runtime unverified |
| Security | Flask-Login, Flask-WTF/CSRF, Werkzeug hashes, role/owner services | Local automated checks |
| Frontend | HTML, CSS, vanilla browser ES modules; model-viewer homepage keyboard | Existing Member 3 implementation; visual integration pending |
| Charts | Matplotlib Agg, in-memory figures, no pyplot state | Local PNG tests |
| External service | Free Dictionary API via requests | Mocked provider tests; live availability not asserted |
| Tests | Python unittest/mock; mini-racer 0.14.1 embeds V8 for frontend assertions | No Node.js test runner; not a production feature |
| Hosting | Reported Render/Gunicorn; GitHub source | Access, branch, commit, persistence unverified |

Declared installed modules (exact pins in [requirements.txt](requirements.txt)):

```text
alembic==1.20.1
blinker==1.9.0
click==8.5.1
dnspython==2.9.2
email-validator==2.4.0
Flask==3.1.3
Flask-Login==0.6.3
Flask-Migrate==4.1.0
Flask-SQLAlchemy==3.1.1
Flask-WTF==1.3.0
idna==3.20
itsdangerous==2.2.0
Jinja2==3.1.6
Mako==1.4.3
MarkupSafe==3.0.4
python-dotenv==1.2.4
SQLAlchemy==2.1.9
typing_extensions==4.16.0
Werkzeug==3.1.9
WTForms==3.3.2
requests==2.34.2
certifi==2026.11.20
charset_normalizer==3.5.3
urllib3==2.8.0
gunicorn==27.0.1
psycopg[binary]==3.3.10

matplotlib==3.11.2
contourpy==1.3.3
cycler==0.12.1
fonttools==4.69.1
kiwisolver==1.5.1
numpy==2.3.5
packaging==26.4
pillow==13.0.0
pyparsing==3.3.3
python-dateutil==4.0.0
tzdata==2026.6
mini-racer==0.14.1 # Python unittest frontend verification; no Node.js runner
```

Installed metadata matched these declared distributions on December 12; psycopg's
binary extra also installs `psycopg-binary==3.3.10`. Bootstrap `pip==26.2.1` is
not an application dependency. Gunicorn and psycopg pins now reflect installed
versions; no dependency was installed in Batch 5. MiniRacer is Python-driven
verification infrastructure, even though it is in the shared requirements file.
Do not infer Linux wheel availability, Gunicorn operation on Windows, PostgreSQL
runtime or Python 3.11 support for every pinned release from this Windows install.
Batch 6 must verify a fresh supported Linux/Python environment and `pip check`.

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

Evidence is working application or maintenance functionality, not tests or dead
standalone demonstrations. Original implementations are retained where sufficient.

| Required topic | Actual source and function/class | Real purpose |
|---|---|---|
| Variables, data types and comments | [services/scoring.py](services/scoring.py) — `calculate_scores` | Named integer counts and Decimal scores; explanatory validation comments. |
| Input handling | [routes/auth.py](routes/auth.py); [pipeline/cli.py](pipeline/cli.py) — `require_json; select_fixture` | Validated browser JSON and interactive CLI input converted to a fixture selection. |
| Arithmetic + and - | [services/class_analytics_service.py](services/class_analytics_service.py) — `PopulationStatistics.add` | Increment count and compute Welford deltas without rounding intermediate values. |
| Arithmetic * and / | [services/scoring.py](services/scoring.py) — `calculate_scores` | Convert milliseconds to minutes and compute corrected WPM/accuracy. |
| Arithmetic // and % | [services/time_format.py](services/time_format.py); [pipeline/cli.py](pipeline/cli.py) — `format_duration; display_execution` | Whole minutes and remaining seconds for actual CLI output; validation also floors elapsed milliseconds. |
| Arithmetic ** | [services/analytics_filters.py](services/analytics_filters.py) — `MAX_RECORD_ID; parse_record_id` | 2 ** 31 - 1 expresses the portable signed SQL INTEGER ID bound; same accepted range as before. |
| Strings, numbers and string methods | [services/dictionary_service.py](services/dictionary_service.py); [services/auth_service.py](services/auth_service.py) — `normalize_word; clean_text; normalize_email` | Validate, lowercase, strip and bound real lookup/account input. |
| Selection: if, if-else, if-elif-else | [services/scoring.py](services/scoring.py); [scripts/seed_history.py](scripts/seed_history.py) — `calculate_scores; main` | Empty/nonempty scoring branch; explicit if/elif/else selects apply, verify or read-only preflight. |
| Loops: while, for, break and continue | [pipeline/clean.py](pipeline/clean.py) — `replay_events` | Replay event order, stop at elapsed boundary and process valid corrections/backspaces. |
| Lists, tuples and dictionaries | [pipeline/clean.py](pipeline/clean.py); [pipeline/run.py](pipeline/run.py) — `replay_events; PipelineRunner.execute` | Event lists, expected/actual error-pair tuple keys, result/context dictionaries. |
| Functions and modules | [routes/attempts.py](routes/attempts.py); [services/scoring.py](services/scoring.py) — `put_attempt; calculate_scores` | Route delegates through pipeline modules to the shared scoring function. |
| Sets | [services/text_service.py](services/text_service.py); [pipeline/clean.py](pipeline/clean.py) — `validate_text; replay_events` | Reject unsupported fields and track seen event sequences. |
| Exceptions and custom exception classes | [exceptions.py](exceptions.py); [pipeline/validate.py](pipeline/validate.py) — `ApiError; ValidationError; AttemptConflict` | Controlled REST errors and distinct invalid/conflicting submission outcomes. |
| File input/output | [pipeline/cli.py](pipeline/cli.py); [services/comparison_service.py](services/comparison_service.py) — `read_fixture; write_result; get_comparison_evidence` | Read bounded fixture JSON, write processed JSON and read the live comparison evidence document. |
| try/except/else/finally | [scripts/seed.py](scripts/seed.py) — `main` | Real maintenance command reports failure or successful counts and always releases the DB session; not run this batch. |
| Recursion | [services/dictionary_service.py](services/dictionary_service.py) — `iter_definition_records` | Runtime provider normalization traverses entry → meanings → definitions, bounded to the actual two-key schema. |
| Classes and objects | [pipeline/run.py](pipeline/run.py); [models/user.py](models/user.py) — `PipelineRunner; User` | Runner/stage objects process submissions; persisted User objects authenticate sessions. |
| Instance variables and methods | [pipeline/run.py](pipeline/run.py) — `PipelineRunner.__init__; execute` | Each runner owns stage objects and dispatches its execution method. |
| Constructors | [pipeline/base.py](pipeline/base.py); [pipeline/process.py](pipeline/process.py) — `PipelineStage.__init__; ProcessStage.__init__` | Construct stage identity and scoring configuration used in real submissions. |
| Protected and private attributes | [pipeline/base.py](pipeline/base.py) — `PipelineStage._name; PipelineStage.__config; config` | Protected name convention and name-mangled configuration; property returns a copy. |
| Inheritance | [pipeline/base.py](pipeline/base.py); [pipeline/process.py](pipeline/process.py) — `PipelineStage; ProcessStage` | All six processing classes implement the abstract stage interface. |
| Polymorphism | [pipeline/run.py](pipeline/run.py) — `PipelineRunner.execute` | Calls stage.run(context) on Acquire/Validate/Clean/Process/Store/Serve objects through one interface. |
| Git and GitHub | `git log` and [GitHub repository](https://github.com/JesseZero2/typetrack-cs27) — `Original member commits and integration commits` | Existing authorship preserved; contribution graph and reviewed PR evidence require separate GitHub verification. |

Recursion runs on an uncached `GET /api/dictionary/{word}` through
`lookup_word → fetch_provider → normalize_provider_payload → iter_definition_records`.
Each recursive step consumes one allowed path key; `path == ()` is the leaf/base
case. Invalid branches yield nothing. Only the two schema keys and their suffixes
are allowed (at most three stack frames); caller-supplied deeper paths fail.
Cycles cannot extend this depth. Empty/malformed payloads retain existing
controlled failure behavior. The cache policy, definition order/deduplication,
three-definition limit and 1,000-character limit are preserved.

## 8. RESTful API

Exactly **29 registered method/path operations** under `/api`, excluding automatic
HEAD/OPTIONS, UI and static routes. `{id}` denotes Flask's integer path converter.
Examples below are sanitized response excerpts/shapes, not real account data or
live-production evidence. Scores are JSON numbers; private results use no-store.

| Method | Path | Description | Body or query parameters | Sample success response | Required role/access |
|---|---|---|---|---|---|
| GET | `/api/health` | Database health | None | `200 {"status":"ok","database":"connected"}` | Public |
| GET | `/api/auth/csrf` | Obtain CSRF token | None | `200 {"csrf_token":"<token>"}` | Public |
| POST | `/api/users` | Register student | JSON full_name, email, password | `201 {"id":1,"full_name":"Demo Student","role":"student"}` | Public; student role only |
| POST | `/api/auth/login` | Start session | JSON email, password | `200 {"id":1,"role":"student"}` | Public |
| POST | `/api/auth/logout` | End session | JSON {} | `204 empty` | Authenticated |
| GET | `/api/me` | Current account | None | `200 {"id":1,"role":"student"}` | Authenticated |
| GET | `/api/classes` | Authorized classes | page, per_page | `200 {"items":[],"page":1,"per_page":20,"total":0}` | Active student/instructor; enrolled/owned |
| POST | `/api/classes` | Create class | JSON class_name, section | `201 {"id":1,"class_name":"Demo","section":"A","join_code":"<private>"}` | Instructor |
| POST | `/api/class-memberships` | Enroll | JSON join_code | `201 {"id":1,"class_id":1,"student_id":1}` | Student |
| GET | `/api/classes/{id}/members` | Roster | page, per_page | `200 {"items":[],"page":1,"per_page":20,"total":0}` | Class owner |
| GET | `/api/practice-texts` | List passage summaries | page, per_page, difficulty, mode, scope | `200 {"items":[],"page":1,"per_page":20,"total":0}` | Authenticated; visibility enforced |
| GET | `/api/practice-texts/{id}` | Passage content | None | `200 {"id":1,"title":"Demo","content":"Regular typing practice improves accuracy.","difficulty":"beginner"}` | Authenticated; active catalog or owner |
| POST | `/api/practice-texts` | Create custom passage | JSON title, content, difficulty | `201 {"id":31,"title":"Demo","difficulty":"beginner"}` | Instructor |
| PUT | `/api/practice-texts/{id}` | Edit custom passage | JSON title, content, difficulty | `200 {"id":31,"title":"Updated","content":"Regular typing practice improves accuracy."}` | Owner; non-benchmark |
| DELETE | `/api/practice-texts/{id}` | Delete unused or archive referenced | None | `204 empty or 200 {"id":31,"is_active":false}` | Owner; non-benchmark |
| POST | `/api/attempts` | Start attempt, server target/timer | JSON mode, difficulty, duration_seconds; text_id for practice, class_id required ranked | `201 {"id":1,"target_text":"...","mode":"ranked","duration_seconds":60,"difficulty":"beginner","started_at":"2026-12-12T00:00:00+00:00","deadline_at":"2026-12-12T00:01:00+00:00"}` | Student; authorized class/passage |
| PUT | `/api/attempts/{id}` | Submit through six stages | JSON events: [{"seq":1,"t_ms":10,"type":"char","char":"a"}]; backspace omits char | `200 {"id":1,"status":"completed","wpm":40.0,"accuracy":100.0,"errors":[]}` | Owning student; current ranked membership |
| GET | `/api/attempts/{id}` | Result or lifecycle status | None | `200 {"id":1,"status":"completed","wpm":40.0,"accuracy":100.0,"errors":[]}` | Own student; class owner sees completed associated results |
| DELETE | `/api/attempts/{id}` | Cancel unfinished owned attempt | None | `204 empty` | Owning student; completed deletion forbidden |
| GET | `/api/me/progress` | Own summary/history | mode, difficulty, from, to, page, per_page | `200 {"summary":{"best_wpm":null,"average_accuracy":null,"total_attempts":0,"wpm_change":null},"history":[],"pagination":{"page":1,"per_page":20,"total":0,"total_pages":0,"has_next":false,"has_prev":false}}` | Active student |
| GET | `/api/me/charts/wpm.png` | Chronological WPM | mode, difficulty, from, to | `200 image/png; PNG even when empty` | Active student; own data |
| GET | `/api/me/charts/accuracy.png` | Chronological accuracy | mode, difficulty, from, to | `200 image/png` | Active student; own data |
| GET | `/api/me/charts/errors.png` | Actual incorrect keystrokes | mode, difficulty, from, to | `200 image/png` | Active student; own data |
| GET | `/api/classes/{id}/leaderboard` | Comparable ranked results | difficulty (default beginner) | `200 {"benchmark":{"benchmark_key":"cs27-beginner","benchmark_revision":1,"difficulty":"beginner","scoring_version":"v1","duration_seconds":60},"leaderboard":[]}` | Class owner or enrolled student |
| GET | `/api/classes/{id}/statistics` | Attempt-weighted means/variance | difficulty | `200 {"summary":{"student_count":0,"attempt_count":0,"mean_wpm":null,"mean_accuracy":null,"wpm_variance":null,"accuracy_variance":null},"students":[]}` | Class owner |
| GET | `/api/classes/{id}/attempts` | Completed class history | student_id, difficulty, page, per_page | `200 {"attempts":[],"pagination":{"page":1,"per_page":20,"total":0,"total_pages":0,"has_next":false,"has_prev":false}}` | Class owner |
| GET | `/api/classes/{id}/report.csv` | Complete filtered export | student_id, difficulty; no pagination | `200 text/csv attachment; header plus filtered rows` | Class owner |
| GET | `/api/dictionary/{word}` | Definition lookup/cache | Path: 1–64 ASCII letters; no API key | `200 {"word":"hello","phonetic":null,"definitions":[{"part_of_speech":"noun","definition":"A greeting."}],"cached":false,"stale":false,"source":"Free Dictionary API"}` | Active student/instructor |
| GET | `/api/pipeline/runs/latest` | Latest authorized run | None | `200 {"id":1,"status":"done","origin":"web","started_at":"2026-12-12T00:00:00+00:00","finished_at":"2026-12-12T00:00:01+00:00","error_code":null,"error_message":null,"stages":[]}` | Student own actor logs; instructor own or owned-class completed attempt logs |

- Pipeline run statuses are `running|done|failed`; stage statuses are `done|failed|skipped`. The table gives response excerpts; the live diagnostics page uses all six actual stored stage records.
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
The seven analytics/report resources are GET requests with no request body. Every response
uses `Cache-Control: no-store`; JSON errors retain `error` and `code` fields.
Missing/inactive sessions receive 401, wrong roles 403, inaccessible classes 404,
invalid queries 400, and database failures before streaming begins 503.

Charts reuse progress `mode`, `difficulty`, `from`, and `to` semantics. They show
the latest **1000** matching completed attempts in chronological timestamp/ID
order, with completion times displayed in Philippine Time (PHT, UTC+08:00) and metric units. Errors use the stored
`incorrect_chars` count, including corrected mistakes, **not grouped-error row
counts**. An empty matching dataset produces a valid labeled PNG. Rendering uses
8 × 4.5 inch in-memory Agg figures at 140 dpi (1120 × 630 pixels), a process-local rendering lock, and no pyplot or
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

| API | Link | Purpose | Key required |
|---|---|---|---|
| Free Dictionary API | [dictionaryapi.dev](https://dictionaryapi.dev/) | Word definitions and phonetics | No |
| Datamuse API | [datamuse.com/api](https://www.datamuse.com/api/) | Exact-word definitions during primary access failures/outages | No until February 1, 2027; then required |

`routes/dictionary.py` delegates to `services/dictionary_service.py`. Only the
fixed HTTPS English endpoint is accepted; words are 1–64 ASCII letters. Requests
have connect/read timeouts (5/10 seconds per provider), redirects disabled, response checks and
bounded normalized definitions. Successful results cache for 24 hours; not-found
results for one hour. Account/IP throttling applies. Supported provider failures
may use a stale successful cache entry; otherwise a controlled 503 is returned.
Unknown words return a controlled 404. Attribution is retained. Provider calls
are mocked in automated tests; Batch 5 does not claim a live provider test.
The dictionary is independent of scoring, and failure does not fabricate scores.
Free Dictionary API remains primary. One Datamuse request is allowed for primary
HTTP 401/403, 429, 5xx, connection failures or timeouts; primary 404 and malformed
responses do not trigger it. Only exact matches with real definitions are used,
and the successful provider's attribution is displayed and cached. Datamuse
supplies definitions from Wiktionary and WordNet. Its current allowance is
100,000 requests/day without a key until February 1, 2027; keys will then be
required. Provider contact for customer-facing use/traffic estimates and key
integration before that date remain operator follow-ups. See
[dictionary API documentation](docs/dictionary.md) for terms and failure policy.
Actual Render connectivity remains pending until tested after deployment.
No payment service or machine-learning model is integrated or required for CS-27.

## 10. Installation and Run Commands

Windows PowerShell, **fresh clone/new disposable database only**:

```powershell
git clone https://github.com/JesseZero2/typetrack-cs27.git
cd typetrack-cs27
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip list
python -m pip check
# Fresh clone only: never overwrite existing private configuration.
Copy-Item .env.example .env
```

Set a private random `SECRET_KEY` in `.env` using a local password/secret manager.
Keep `APP_ENV=development`; blank `DATABASE_URL` uses local SQLite. Never paste
secrets into committed documentation or logs. Install Python 3.13 matching the
verified local environment; other versions/platforms need fresh-install checks.

For a **new, empty database**, apply migrations and optionally create fictional
sample accounts. These commands write data; do not rerun them on preserved
populated databases as part of verification:

```powershell
python -m flask --app app:create_app db upgrade
python -m scripts.seed
python -m scripts.verify_seed
python app.py
```

Open `http://127.0.0.1:8000/`; stop with Ctrl+C. Seeding prompts privately for a
12–128 character demo password locally if `DEMO_PASSWORD` is absent. Authorized
maintainers can provision an instructor with `python -m scripts.provision_instructor`.
Do not expose the development server publicly.

The real pipeline CLI accepts `--fixture` and `--interactive` (not `--offline`):

```powershell
python -m pipeline.run --help
python -m pipeline.run --fixture typing_demo.json
python -m pipeline.run --interactive
```

The last two commands write attempts, logs and `data/processed/` JSON. Use only an
**offline, separately provisioned disposable development SQLite database inside
the workspace**, with fictional seeded accounts and benchmarks; the CLI rejects
production, non-SQLite and in-memory databases. Never point it at the preserved
historical database just to demonstrate it. [docs/pipeline.md](docs/pipeline.md)
explains fixture input/output and maintenance protections.

## 11. Environment Variables

See [.env.example](.env.example). Store actual values privately.

| Variable | Purpose / local default |
|---|---|
| `APP_ENV` | `development`; use `production` only with appropriate hosting |
| `SECRET_KEY` | Required private random Flask session signing secret |
| `DATABASE_URL` | Empty for local SQLite (`sqlite:///typing_trainer.db`, in Flask instance directory); production requires PostgreSQL; postgres/postgresql aliases normalize to installed psycopg 3 |
| `DEMO_PASSWORD` | Private seed-account password; blank prompts interactively in local development |
| `DICTIONARY_API_BASE_URL` | `https://api.dictionaryapi.dev/api/v2/entries/en` |

Do not commit `.env`, private database files, real passwords, join codes or session tokens. Existing seed account passwords are not replaced by reseeding.

## 12. Database Setup, Schema and Sample Data

### Nine-table schema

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

This logical ERD follows the actual foreign keys in [models/](models/); models
and [migrations/](migrations/) are the physical source of truth. `users` is shared
by both roles. A class has one instructor and memberships link its students.
Passages have instructor creators, while active practice content is a shared
catalog, not a classroom assignment system. Attempts snapshot their passage,
difficulty, benchmark revision and scoring version, optionally attach a class,
and own grouped character errors. Pipeline runs optionally reference an actor
and attempt and contain ordered stage logs. Dictionary cache is keyed by word.

Local SQLite is the default. `APP_ENV=production` requires a PostgreSQL URL in
`config.py`; PostgreSQL queries/runtime, production engine and persistence remain
unverified. No schema, migration or sample record was changed in Batch 5.

### Read-only local checkpoint: December 12, 2026

| Table | Purpose | Actual local count |
|---|---|---:|
| `users` | Accounts | 42: 21 students and 21 instructors; 20 demo users per role |
| `classes` | Instructor-owned classrooms | 21 |
| `class_memberships` | Student enrollments | 61 |
| `practice_texts` | Custom passages and benchmarks | 30 |
| `typing_attempts` | Completed historical results and snapshots | 120 |
| `character_errors` | Grouped expected/actual substitutions | 314 |
| `pipeline_runs` | Historical processing executions | 120 |
| `pipeline_stage_logs` | Six stages per historical run | 720 |
| `dictionary_cache` | Cached real provider lookups | **0** |

Counts were obtained with a read-only SQLite connection, not fabricated inserts.
Previously verified historical breakdown: 60 practice / 60 ranked, 56 eligible /
4 ineligible ranked attempts and 40 attempts per difficulty. Production counts
are unknown. The instructor requires **20 sample users per role and 20 records
per main table in the live database**. Local domain counts satisfy the numeric minimum. Dictionary cache is supporting,
expiring provider state, not a table to fill with meaningless duplicates; confirm
this main-table classification with the instructor. All live-data counts remain
unverified.
Do not manufacture cached responses to make a count pass.

### Sample setup on a new database only

After migration, `python -m scripts.seed` creates fictional foundation data
idempotently; `python -m scripts.verify_seed` checks it. The existing populated
DB has previously passed 20/20 foundation checks and historical verification.
Historical generation supports `python -m scripts.seed_history --apply --offline`
on an authorized offline development SQLite fixture database; it writes through
the working pipeline. `python -m scripts.seed_history --verify` is the read-only
verification mode. These commands were inspected, not executed in Batch 5.
Do not reseed, reset or migrate the preserved database or backups.

| Role | Fictional demo identifier | Password handling |
|---|---|---|
| Student | `seed.student01@example.com` | Configure privately through DEMO_PASSWORD or development prompt |
| Instructor | `seed.instructor01@example.com` | Same private process; never publish passwords |

`DEMO_PASSWORD` creates new accounts; reseeding does not overwrite existing
passwords. Production seeding requires the private variable, not a prompt. Public
registration always creates students. Benchmark keys are `cs27-beginner`,
`cs27-intermediate` and `cs27-advanced`, revision 1 in the local fixture checkpoint;
they are read-only in instructor CRUD. Never mix revisions in class rankings.

## 13. Testing

All orchestration/assertions use **Python unittest**. MiniRacer embeds JavaScript
for actual frontend module execution with a DOM double; it is not a browser.
External requests are mocked. Tests create isolated in-memory or temporary SQLite
databases; never use production or populated development data for write tests.

In a separate PowerShell process, with the existing venv activated:

```powershell
$env:PYTHON_DOTENV_DISABLED='1'
$env:APP_ENV='development'
$env:DATABASE_URL='sqlite:///:memory:'
$env:SECRET_KEY='test-only-secret'
python -B -m unittest tests.test_batch5_dictionary tests.test_batch5_frontend tests.test_comparison tests.test_academic_docs -v
python -m pip check
# Batch 6 only, after remaining changes and UI integration:
python -B -m unittest discover -s tests -v
```

These values are scoped to that process; do not overwrite `.env` or persistent
user environment settings. A discovery count alone is not a passing test run.
The baseline comparison test explicitly skips until genuine source and a safe
adapter exist; it must not be counted as a passed baseline case.

| Evidence | Actual recorded scope |
|---|---|
| [Batch 3 full output](docs/test-results-batch3.txt) | 395 passed, no failures/errors; retained unchanged |
| [Batch 4 focused output](docs/batch4-test-results.txt) | 120 distinct focused tests passed; 412 collected inventory |
| [Batch 6 full output](docs/test-results.txt) | 454 executed: 453 passed, one pending-baseline skip, zero failures/errors; 389.414s; exit 0; [verification](docs/batch6-verification.md) |
| [Batch 5 focused output](docs/batch5-test-results.txt) | New/affected tests only; exact totals/exit codes in report |
| [Frontend verification](docs/frontend-verification.md) | Earlier workflow/browser evidence and current limitations |

![Preserved foundation test evidence](docs/screenshots/29_final_backend_test_results.png)

The 115-test December 4 foundation evidence and 20/20 sample checks remain valid
historical checkpoints, not the current full-suite total. Batch 5 performs no new
manual screenshot capture, actual browser automation or production verification.

## 14. Deployment and Readiness

Reported URL: [typetrack-cs27.onrender.com](https://typetrack-cs27.onrender.com).
The repository includes Gunicorn/psycopg dependencies and production configuration,
but Render access, connected branch, deployed commit, runtime mode, actual engine,
production data and restart persistence are **unverified**. Jake reports setting
only `SECRET_KEY` and `DEMO_PASSWORD`; missing APP_ENV/DATABASE_URL would default
to development/SQLite. This is a configuration risk, not an observed production fact.

Intended delivery: local development → GitHub → Render → reported live URL.
Production requires private `APP_ENV=production`, a suitable secret and PostgreSQL
configuration. Build installs requirements; a proposed Linux start command is
`gunicorn 'app:create_app()'`. Fresh-install compatibility and actual configured
commands must be checked before deployment. Database migrations/seeding are
separate controlled operations with backups and approval, never unconditional
verification steps against populated data. No Render settings were changed here.

Batch 6 locally integrates Jake’s UI and runs the expanded full suite. The
[deployment handoff](docs/deployment.md) records exact Render settings and a
guarded, separate PostgreSQL runtime procedure. Still verify Linux/Gunicorn and
PostgreSQL runtime, inspect
production settings privately, verify HTTPS/session/CSRF and persistence, and
confirm live sample counts. Do not publish database URLs or account credentials.
Authentication throttling remains process-local; inspect worker/proxy behavior
before making production security claims. Render free-tier limits remain unmeasured.

## 15. AI Slop versus Engineered Comparison

**Generation and screenshot evidence pending.** A narrow provenance check found
no verified saved one-shot prompt/raw baseline in the relevant history or files;
Jesse also confirmed no verified baseline. No teammate contribution is labeled
AI Slop. A newly generated controlled experiment is prepared in
[ai-slop/README.md](ai-slop/README.md), not represented as the historical first UI.
The exact single prompt and shared scoring inputs/expectations are preserved;
no baseline output, baseline execution or measured baseline result exists yet.

The public local [Compare page](https://typetrack-cs27.onrender.com/compare) (reported deployment; current content unverified there) renders static disclosure data from
[docs/comparison.json](docs/comparison.json). It does not serve baseline source.
The same table can support defense slides after actual evidence is supplied.

| Criterion | Baseline evidence | Engineered evidence / limitation |
|---|---|---|
| Code structure | Pending generated source inspection. | Routes, services, models and six pipeline stages are separate modules; routes/attempts.py and pipeline/run.py. |
| Readability | Pending source inspection. | Named scoring inputs and shared presentation helpers; services/scoring.py and typetrack_ui/static/js/format.js. Human review remains necessary. |
| Validation | Pending common scoring cases. | calculate_scores rejects non-integers, booleans, inconsistent counts and nonpositive time; pipeline validates event sequence and timing. |
| Error handling | Pending normal and malformed inputs. | ApiError JSON codes, explicit empty states and failed/skipped pipeline logs; exceptions.py and pipeline/run.py. |
| Security | Pending isolated source review; never connected to real data. | Flask-Login, CSRF and ownership checks; services/authorization.py and routes/auth.py. Production configuration remains unverified. |
| Accessibility | Pending generated UI and manual checks. | Labels, table headings and textual chart descriptions exist. Keyboard, contrast and assistive-technology review remains pending. |
| Responsiveness | Pending matched desktop/phone screenshots. | Responsive styles exist; Jake’s specified design is integrated locally; matching screenshots and actual browser review remain pending. |
| Performance | Unmeasured; no claim of inferiority. | Bounded chart rendering and dictionary caching exist. No comparative timing or load benchmark has been performed. |
| Tests | Not run: genuine baseline generation pending. | Python unittest covers scoring and workflows. Shared cases are in ai-slop/scoring-cases.json; actual focused results are recorded separately. |
| Documentation | Pending original output inspection. | 17-section README, API contracts, architecture document and pipeline guide; production and screenshot gaps are explicitly recorded. |

The common feature is `calculate_scores`: same integer counts, formulas, invalid
inputs and expected outputs in [scoring-cases.json](ai-slop/scoring-cases.json).
Five valid and nine invalid inputs are exercised against the existing engineered
scorer. The pending baseline test is a skip, not an invented failure or pass.
Once generated, preserve the first response unchanged and use a separate adapter
only for interface mapping. Run untrusted output in a disposable environment
without credentials, network or access to application databases; never deploy it.

Required pending screenshots: baseline and engineered **desktop 1440 × 900**, and
baseline and engineered **phone 390 × 844**, matching scenario, viewport and zoom.
All four evidence slots are visibly pending; no fake image paths are emitted.
Capture them manually after Jake's new UI is integrated. No comparative speed,
accessibility or visual superiority claim is made without inspection/measurement.

## 16. AI Usage Disclosure

- Existing project documentation records ChatGPT assistance to Jesse/Member 1
  for planning, generation/guidance, debugging, test design, review and documentation.
- OpenAI Codex assisted the finalization work: analytics/report APIs, integration
  corrections, presentation helpers, architecture/pipeline documentation,
  Python-driven tests and Batch 5 academic documentation/recursion. Generated
  changes were checked with actual focused tests and are left for team review.
- MiniRacer is a test runtime, not an AI generator. No independent comparison
  baseline generation occurred in Batch 5; its provenance remains pending.
- Do not infer specific AI tools used by John or Jake from their code. They must
  confirm their own tools/purposes before final disclosure. Preserve authorship
  and original commits. Team members must understand and explain their work.

## 17. Contributors

| Name | GitHub username | Original role and contribution |
|---|---|---|
| Jesse | [@JesseZero2](https://github.com/JesseZero2) | Member 1 — backend foundation, database/auth/classroom/passage services and integration |
| John Nicole Adolfo | [@adolfojohn29-blip](https://github.com/adolfojohn29-blip) | Member 2 — typing engine, scoring, six-stage pipeline, dictionary integration, historical fixtures and tests |
| Jake Bernal | [@JakeBernal](https://github.com/JakeBernal) | Member 3 — frontend design/UI and initial deployment configuration; latest specified UI integrated locally in Batch 6 |

John's handle was confirmed by Jesse on December 12. Jake's handle is retained
from existing team documentation; local author alias `jek` alone does not prove
GitHub account linkage. Local Git history preserves all original contributions;
GitHub contributor graph, each member's PR and review evidence remain to be verified.
No commits, branch changes, merges, pushes or deployment occurred in Batch 5.

This README retains Jake's documentation draft lineage (`ea9dfa7`), original
foundation evidence and John's pipeline documentation while updating stale status
claims. Latest working branch at Batch 5 start: `fix/system-finalization`,
HEAD `8d5dac4`. Do not integrate independent UI changes by overwriting verified
request, authorization, scoring or presentation corrections.
